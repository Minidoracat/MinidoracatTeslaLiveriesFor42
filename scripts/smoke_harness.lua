--[[
煙霧測試骨架：用假的 PZ 全域載入**真正的** MOD Lua，跑行為情境並斷言結果。

    lua scripts/smoke_harness.lua        （repo 根目錄執行；標準 Lua 5.x 即可）

為什麼需要（兩類 luac -p 抓不到的錯誤，皆為正式服實際事故）：
- 改函式簽章漏改呼叫點：語法完全合法，要等該路徑真的執行才炸
  （實例：hotspotKey 兩參數改三參數，刪除成功後的 log 聚合路徑必崩）
- 邏輯回歸：安全把關（範圍／阻隔／保護規則）被改壞時，「執行到並斷言」是唯一防線

限制（必須誠實面對）：這是標準 Lua，不是遊戲的 Kahlua。
- 標準 Lua 有 next/xpcall，Kahlua 沒有——本 harness **測不出**誤用，
  那由 scripts/verify_mod.py 的靜態掃描負責（發版前兩者都要跑）
- Kahlua 專屬行為（table.sort 遞迴深度、Java instance field 不暴露、rawget 呼叫形式、
  每個 table 都是 LinkedHashMap 的記憶體成本）只能靠反編譯查證與實機測試

寫情境的原則：
- 情境要「執行到會炸的路徑」——刪除後的收尾、跨 tick 的第二輪、聚合輸出，都是重災區
- 安全邊界要有**反面**斷言（範圍外／被阻隔／受保護的對象必須存活），不是只測 happy path
- 新防線寫完先「植入違規證明它會抓」再信任它——測不出來的測試等於沒有測試
]]

-- 本 MOD 只有兩個 Lua：工具產的登記檔 Liveries.lua、手寫的生成表 Spawns.lua。這裡檢查兩者和車輛腳本、貼圖對得上，
-- 規則照主 MOD 的作者指南（docs/livery/README_ZH.md）與拒絕碼：不合的登記遊戲會拒絕，車就不是特斯拉。
local ROOT = "MOD/MinidoracatTeslaLiveriesFor42/Contents/mods/MinidoracatTeslaLiveriesFor42/42/media"
local MOD_ID = "MinidoracatTeslaLiveriesFor42"

local function readAll(path)
    local f = assert(io.open(path, "rb"), "讀不到 " .. path)
    local s = f:read("a")
    f:close()
    return s
end

local failures = 0
local function check(ok, label)
    if ok then print("  PASS  " .. label)
    else failures = failures + 1; print("  FAIL  " .. label) end
end

-- 車輛腳本：每台車的 carModelName、skin 數
local scripts = {}
do
    local txt = readAll(ROOT .. "/scripts/vehicles/" .. MOD_ID .. ".txt")
    for name, body in txt:gmatch("vehicle%s+([%w_]+)%s*(%b{})") do
        local skins = 0
        for _ in body:gmatch("%f[%w]skin%s*{") do skins = skins + 1 end
        scripts[name] = { model = body:match("carModelName%s*=%s*([%w_]+)"), skins = skins,
                          lightbar = body:find("MinidoracatTesla_Lightbar_", 1, true) ~= nil }
    end
end

-- 一筆登記的問題清單（空的＝合格）
local function problems(def)
    local p = {}
    local id = type(def.id) == "string" and def.id or ""
    if id:sub(1, #MOD_ID + 1) ~= MOD_ID .. "_" then p[#p + 1] = "id 不是 " .. MOD_ID .. "_ 開頭" end
    local low = id:lower()
    if low:find("burnt", 1, true) or low:find("smashed", 1, true) then p[#p + 1] = "id 含 burnt／smashed" end
    local trailer = type(def.base) == "string" and def.base:find("Trailer", 1, true) ~= nil
    if (id:find("Trailer", 1, true) ~= nil) ~= trailer then p[#p + 1] = "Trailer 只能用在拖車外觀" end
    if def.api ~= 1 then p[#p + 1] = "api 不是 1" end
    if type(def.name) ~= "string" or def.name == "" or def.name:find("[\128-\255]") then p[#p + 1] = "name 要是非空的 ASCII" end
    local s = scripts[id]
    if not s then
        p[#p + 1] = "車輛腳本裡沒有這台車"
    else
        if s.model ~= def.base then p[#p + 1] = "carModelName 和 base 不同" end
        if type(def.colors) ~= "table" or #def.colors ~= s.skins then p[#p + 1] = "colors 筆數不等於 skin 數" end
    end
    for _, c in ipairs(type(def.colors) == "table" and def.colors or {}) do
        if not (c.h >= 0 and c.h <= 0.999 and c.s >= 0 and c.s <= 1 and c.v >= 0 and c.v <= 1) then
            p[#p + 1] = "colors 超出範圍"
        end
    end
    return p
end

-- 生成表：用假的生成區與 API 跑真的 Spawns.lua，回傳 { [區名] = { ["Base.<id>"] = spawnChance } }
local ZONES = { "good", "farm", "police", "parkingstall", "airportshuttle", "fire", "ambulance", "spiffo", "fossoil" }
local function runSpawns(liveryApi, hasBase)
    VehicleZoneDistribution = {}
    for _, z in ipairs(ZONES) do VehicleZoneDistribution[z] = { vehicles = {} } end
    MinidoracatTeslaAPI = {
        LIVERY_API = liveryApi,
        baseOf = function(name) return hasBase(name) and ("Base." .. name) or nil end,
    }
    local ok, err = pcall(dofile, ROOT .. "/lua/shared/" .. MOD_ID .. "/Spawns.lua")
    local out = {}
    for z, def in pairs(VehicleZoneDistribution) do
        for k, v in pairs(def.vehicles) do
            out[z] = out[z] or {}
            out[z][k] = v.spawnChance
        end
    end
    return out, ok, err
end

function require(name)
    if name ~= "MinidoracatTesla/API" then error("require 找不到: " .. name) end
end

-- ===== 情境 =====
print("情境一：登記檔每一筆都合格，而且和車輛腳本、貼圖一對一")
MinidoracatTeslaLiveries = nil
dofile(ROOT .. "/lua/shared/" .. MOD_ID .. "/Liveries.lua")
local defs, ids, seen = MinidoracatTeslaLiveries or {}, {}, {}
check(#defs > 0, "登記了 " .. #defs .. " 款")
for _, def in ipairs(defs) do
    local p = problems(def)
    check(#p == 0, def.id .. (#p == 0 and "" or "：" .. table.concat(p, "、")))
    check(not seen[def.id:lower()], def.id .. " 沒有重複（不分大小寫）")
    seen[def.id:lower()] = true
    ids[def.id] = def
    local tex = io.open(ROOT .. "/textures/Vehicles/" .. def.id .. ".png", "rb")
    check(tex ~= nil, def.id .. " 有貼圖")
    if tex then tex:close() end
end
local scriptCount = 0
for name in pairs(scripts) do
    scriptCount = scriptCount + 1
    check(ids[name] ~= nil, name .. " 有登記（沒登記的車不是特斯拉）")
end
check(scriptCount == #defs, "車輛腳本 " .. scriptCount .. " 台＝登記 " .. #defs .. " 款")

print("情境二：生成表只生成登記過的外觀，每款至少一個生成區")
local spawned, ok, err = runSpawns(1, function() return true end)
check(ok, "Spawns.lua 跑完" .. (ok and "" or "：" .. tostring(err)))
local reach = {}
for zone, list in pairs(spawned) do
    for key, chance in pairs(list) do
        local id = key:match("^Base%.(.+)$")
        check(id and ids[id] ~= nil, zone .. " 的 " .. key .. " 是登記過的外觀")
        check(math.type(chance) == "integer" and chance >= 1, zone .. " 的 " .. key .. " 機率是正整數")
        if id then reach[id] = true end
    end
end
for id in pairs(ids) do check(reach[id], id .. " 會在世界上生成") end

print("情境三：反面：舊版主 MOD、缺那台車時不生成")
local none = runSpawns(nil, function() return true end)
check(next(none) == nil, "主 MOD 沒有外觀框架（LIVERY_API 不存在）時一台都不生成")
local noCt = runSpawns(1, function(name) return name ~= "MinidoracatTesla_Cybertruck" end)
local ctLeft, others = false, false
for _, list in pairs(noCt) do
    for key in pairs(list) do
        local def = ids[key:match("^Base%.(.+)$")]
        if def and def.base == "MinidoracatTesla_Cybertruck" then ctLeft = true else others = true end
    end
end
check(not ctLeft and others, "主 MOD 沒有 Cybertruck 時只少生 Cybertruck 的外觀")

print("情境四：檢查本身抓得到違規（植入壞的登記）")
local bad = { api = 1, id = MOD_ID .. "_Cybertruck_BurntTest", base = "MinidoracatTesla_Cybertruck", name = "X",
              colors = { { h = 1.2, s = 0.5, v = 0.5 } } }
local p = problems(bad)
check(#p >= 3, "壞登記被抓到 " .. #p .. " 項：" .. table.concat(p, "、"))

print()
if failures > 0 then
    print(failures .. " 項失敗")
    os.exit(1)
end
print("全部通過")
