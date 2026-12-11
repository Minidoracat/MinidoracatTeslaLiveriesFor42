--[[
煙霧測試骨架：用假的 PZ 全域載入**真正的** MOD Lua，跑行為情境並斷言結果。

    lua scripts/smoke_harness.lua        （repo 根目錄執行；標準 Lua 5.3 以上：用到 math.type 與 read("a")）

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
        scripts[name] = { model = body:match("carModelName%s*=%s*([%w_]+)"), skins = skins }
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

-- 生成表：用假的生成區、API 與 Events 跑真的 Spawns.lua，回傳 { [區名] = { ["Base.<id>"] = spawnChance } }（觸發沙盒事件前）、
-- 有沒有丟錯、Spawns.lua 問過但不存在的區（拼錯或大小寫不對：引擎轉小寫查表，VehicleType.java:160,173，那一列就靜默不生成）、
-- 以及它註冊在 OnInitGlobalModData 的函式。preset 是先放進區裡的假原版車（{ [區名] = { [鍵] = 機率 } }）。
-- 原版會生車的小寫鍵：地圖停車區與車輛故事會抽的（引擎轉小寫查表）。故意不列：
-- VehicleZoneDefinition.lua 結尾的 trades、delivery、professional、struggling，以及 evacuee（只是表，沒有任何程式抽；
-- 故事傳的 "Evacuee" 是車內戰利品表 specificContainer，不是生成區：RVSDeadEnd.java:106、RandomizedWorldBase.java:298-309）；
-- luxuryDealership、middleClass（含大寫、引擎查不到）；business2–12（指向 business 同一張表，要用就寫 business）。
local ZONES = { "parkingstall", "trailerpark", "bad", "medium", "good", "sport", "junkyard", "trafficjamw", "trafficjame",
    "trafficjamn", "trafficjams", "police", "prison", "fire", "ranger", "mccoy", "carpenter", "postal", "spiffo", "ambulance",
    "radio", "fossoil", "scarlet", "massgenfac", "transit", "kyheralds", "lectromax", "knoxdisti", "advertising",
    "airportshuttle", "airportservice", "farm", "business", "network3", "normalburnt", "specialburnt", "racecar" }
-- 主 MOD 的 semiSpawns（0.19.0 起）：Semi 與拖車不走地圖的區，它在夠長的 parkingstall 停車場照這張表的權重抽車；
-- 快照裡記成 "semiSpawns.<區>"，原廠那兩列（STOCK）不算進快照
local SEMI_STOCK = { semi = "Base.MinidoracatTesla_Semi", trailer = "Base.MinidoracatTesla_SemiTrailer" }
local STOCK = { [SEMI_STOCK.semi] = true, [SEMI_STOCK.trailer] = true }
local function snapshot()
    local out = {}
    local function scan(prefix, dist)
        for z, def in pairs(dist) do
            for k, v in pairs(def.vehicles) do
                if not STOCK[k] then
                    out[prefix .. z] = out[prefix .. z] or {}
                    out[prefix .. z][k] = v.spawnChance
                end
            end
        end
    end
    scan("", VehicleZoneDistribution)
    scan("semiSpawns.", MinidoracatTeslaAPI.semiSpawns or {})
    return out
end
local function zoneOf(z)
    local s = z:match("^semiSpawns%.(.+)$")
    if s then return MinidoracatTeslaAPI.semiSpawns[s] end
    return VehicleZoneDistribution[z]
end
local resets = 0            -- Spawns.lua 清 VehicleType 快取的次數
local function runSpawns(liveryApi, hasBase, preset, noSemi)
    local missing = {}
    VehicleZoneDistribution = setmetatable({}, { __index = function(_, k) missing[k] = true end })
    for _, z in ipairs(ZONES) do VehicleZoneDistribution[z] = { vehicles = {} } end
    for z, list in pairs(preset or {}) do
        for k, chance in pairs(list) do VehicleZoneDistribution[z].vehicles[k] = { index = -1, spawnChance = chance } end
    end
    local semi
    if not noSemi then
        semi = {}
        for z, k in pairs(SEMI_STOCK) do semi[z] = { vehicles = { [k] = { spawnChance = 100 } } } end
    end
    MinidoracatTeslaAPI = {
        LIVERY_API = liveryApi,
        baseOf = function(name) return hasBase(name) and ("Base." .. name) or nil end,
        semiSpawns = semi,
    }
    local handlers = {}
    Events = { OnInitGlobalModData = { Add = function(fn) handlers[#handlers + 1] = fn end } }
    VehicleType = { Reset = function() resets = resets + 1 end }
    local ok, err = pcall(dofile, ROOT .. "/lua/shared/" .. MOD_ID .. "/Spawns.lua")
    return snapshot(), ok, err, missing, handlers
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
local bases = {} -- 主 MOD 只認得登記檔用到的原車；拼錯的 base 在遊戲裡 baseOf 回 nil、整列不生成
for _, def in ipairs(defs) do bases[def.base] = true end
local spawned, ok, err, missing = runSpawns(1, function(name) return bases[name] end)
check(ok, "Spawns.lua 跑完" .. (ok and "" or "：" .. tostring(err)))
check(next(missing) == nil, "生成區名稱都存在（小寫）" .. (next(missing) and "：問了 " .. next(missing) or ""))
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

print("情境三：反面：舊版主 MOD、缺那台車時不生成（沙盒事件跑過之後也一樣）")
local none, okNone, errNone, _, noneHandlers = runSpawns(nil, function() return true end)
check(okNone and next(none) == nil and #noneHandlers == 0,
    "主 MOD 沒有外觀框架（LIVERY_API 不存在）時一台都不生成、不掛沙盒事件、不丟錯"
    .. (okNone and "" or "：" .. tostring(errNone)))
for gone in pairs(bases) do
    local _, okGone, errGone, _, goneHandlers = runSpawns(1, function(name) return bases[name] and name ~= gone end)
    SandboxVars = nil
    for _, h in ipairs(goneHandlers) do h() end
    local rows = snapshot()
    local left, seenBase = false, {}
    for _, list in pairs(rows) do
        for key in pairs(list) do
            local def = ids[key:match("^Base%.(.+)$")]
            if def then
                seenBase[def.base] = true
                if def.base == gone then left = true end
            end
        end
    end
    local othersAll = true
    for b in pairs(bases) do if b ~= gone and not seenBase[b] then othersAll = false end end
    check(okGone and not left and othersAll, "主 MOD 沒有 " .. gone .. " 時只少生它的外觀"
        .. (okGone and "" or "：" .. tostring(errGone)))
end

local function liveryRows(t)  -- 外觀列數：Semi 系與其他
    local semi, other = 0, 0
    for _, list in pairs(t) do
        for key in pairs(list) do
            local def = ids[key:match("^Base%.(.+)$")]
            if def and def.base:find("^MinidoracatTesla_Semi") then semi = semi + 1 elseif def then other = other + 1 end
        end
    end
    return semi, other
end
local allSemi, allOther = liveryRows(spawned)
local noSemi, okNoSemi, errNoSemi = runSpawns(1, function(name) return bases[name] end, nil, true)
local leftSemi, leftOther = liveryRows(noSemi)
check(okNoSemi and allSemi > 0 and leftSemi == 0 and leftOther == allOther,
    "主 MOD 沒有 semiSpawns（0.19.0 以前）時 Semi 外觀不生成、其他 " .. allOther .. " 列照加、不丟錯"
    .. (okNoSemi and "" or "：" .. tostring(errNoSemi)))
for zone, list in pairs(spawned) do
    local s = zone:match("^semiSpawns%.(.+)$")
    for key in pairs(list) do
        local def = ids[key:match("^Base%.(.+)$")]
        local want = s and SEMI_STOCK[s]
        check(not s or (def and want and "Base." .. def.base == want),
            zone .. " 的 " .. key .. " 原車和那一區的原廠車相同（主 MOD 只收 baseOf 對得上的列）")
    end
end

print("情境四：沙盒倍率在 OnInitGlobalModData 套，每類一個選項（sandbox-options.txt）")
local options = {}
for name, body in readAll(ROOT .. "/sandbox-options.txt"):gmatch("option%s+" .. MOD_ID .. "%.(%w+)%s*(%b{})") do
    options[name] = true
    check(body:match("type%s*=%s*double") and body:match("min%s*=%s*0%.0,") and body:match("max%s*=%s*10%.0,")
        and body:match("default%s*=%s*1%.0,") and body:match("page%s*=%s*" .. MOD_ID .. ",")
        and body:match("translation%s*=%s*" .. MOD_ID .. "_" .. name .. ","),
        name .. " 是 double、0～10、預設 1，在本 MOD 的沙盒頁，翻譯鍵對得上")
end
check(next(options) ~= nil, "sandbox-options.txt 有選項")
check(readAll(ROOT .. "/sandbox-options.txt"):match("^VERSION%s*=%s*1,"), "sandbox-options.txt 開頭是 VERSION = 1,（少了整頁選項都不載）")
local VANILLA = {}          -- 每個區先放一台假原版車
for _, z in ipairs(ZONES) do VANILLA[z] = { ["Base.Vanilla_" .. z] = 10 } end
-- 跑 Spawns.lua、把 SandboxVars 設成 values、觸發事件一次（引擎每個 Lua 狀態只觸發一次）；回傳觸發前（基準）與觸發後的表
local function fire(values)
    local base, okFire, errFire, _, handlers = runSpawns(1, function(name) return bases[name] end, VANILLA)
    if not (okFire and #handlers == 1) then
        check(false, "Spawns.lua 掛了 1 個 OnInitGlobalModData" .. (okFire and "（掛了 " .. #handlers .. " 個）" or "：" .. tostring(errFire)))
    end
    SandboxVars = values
    local before = resets
    for _, h in ipairs(handlers) do h() end
    check(resets - before == 1, "套用後清一次 VehicleType 快取")
    return base, snapshot()
end
local function rows(t)
    local out = {}
    for zone, list in pairs(t) do
        for key, chance in pairs(list) do
            if key:find("^Base%." .. MOD_ID .. "_") then out[zone .. " " .. key] = chance end
        end
    end
    return out
end
local function sameRows(a, b)
    for k, v in pairs(a) do if b[k] ~= v then return false end end
    for k in pairs(b) do if a[k] == nil then return false end end
    return true
end
local function vars(over)
    local t = {}
    for name in pairs(options) do t[name] = 1 end
    for k, v in pairs(over or {}) do t[k] = v end
    return { [MOD_ID] = t }
end

for label, values in pairs({ ["沒有 SandboxVars"] = false, ["SandboxVars 沒有本 MOD 的區塊"] = {},
                             ["本 MOD 的區塊是空的"] = { [MOD_ID] = {} }, ["全部 1"] = vars() }) do
    local base, after = fire(values or nil)
    check(sameRows(rows(base), rows(after)), label .. "時和基準逐列相同")
end

local base0 = rows((fire(vars())))
local owner = {}            -- 列 → 控制它的選項
for name in pairs(options) do
    local _, after = fire(vars({ [name] = 2 }))
    local a, n = rows(after), 0
    for k, v in pairs(base0) do
        if a[k] == v * 2 then
            check(owner[k] == nil, k .. " 只被一個選項控制（" .. tostring(owner[k]) .. "、" .. name .. "）")
            owner[k] = name
            n = n + 1
        else
            check(a[k] == v, k .. " 在 " .. name .. "=2 時不變或加倍")
        end
    end
    check(n > 0, name .. " 控制 " .. n .. " 列（沒控制任何一列的選項在沙盒頁上是空轉的）")
end
local ownerOfId = {}
for k in pairs(base0) do
    check(owner[k] ~= nil, k .. " 有選項控制")
    local id = k:match(" (.+)$")
    check(ownerOfId[id] == nil or ownerOfId[id] == owner[k], id .. " 在每個區都由同一個選項控制")
    ownerOfId[id] = owner[k]
end

for name in pairs(options) do
    local _, zero = fire(vars({ [name] = 0 }))
    local _, half = fire(vars({ [name] = 0.5 }))
    local z, h, okZero, okHalf = rows(zero), rows(half), true, true
    for k, v in pairs(base0) do
        if owner[k] == name then
            if z[k] ~= nil then okZero = false end
            if h[k] ~= v * 0.5 then okHalf = false end
        elseif z[k] ~= v or h[k] ~= v then okZero, okHalf = false, false end
    end
    check(okZero, name .. "=0 時那一類的列整列拿掉（不是留 0：引擎抽到最後會落在 0 的那列），其他列不變")
    check(okHalf, name .. "=0.5 時那一類減半，其他列不變")
    local vanillaLeft = true
    for z in pairs(VANILLA) do
        if not (zero[z] and zero[z]["Base.Vanilla_" .. z] == 10) then vanillaLeft = false end
    end
    check(vanillaLeft, name .. "=0 時每個區的原版車都還在")
end

local k0 = next(base0)
local z0, key0 = k0:match("^(%S+) (.+)$")
local _, _, _, _, others = runSpawns(1, function(name) return bases[name] end, VANILLA)
zoneOf(z0).vehicles[key0] = nil
SandboxVars = vars({ [owner[k0]] = 2 })
for _, h in ipairs(others) do h() end
check(zoneOf(z0).vehicles[key0] == nil, "別的 MOD 在事件前刪掉的列（" .. k0 .. "）不會被放回去")

for _, m in ipairs({ 1, 2 }) do
    local _, _, _, _, rew = runSpawns(1, function(name) return bases[name] end, VANILLA)
    local row0 = zoneOf(z0).vehicles[key0]
    row0.spawnChance, row0.index = 0.25, 3
    SandboxVars = vars({ [owner[k0]] = m })
    for _, h in ipairs(rew) do h() end
    check(zoneOf(z0).vehicles[key0] == row0 and row0.spawnChance == 0.25 * m and row0.index == 3,
        "別的 MOD 在事件前改過權重與 index 的列（" .. k0 .. "），倍率 " .. m .. " 時是它的權重 × " .. m .. "、index 照留")
end

local read = {}
local spy = setmetatable({}, { __index = function(_, k) read[k] = true; return 1 end })
fire({ [MOD_ID] = spy })
for k in pairs(read) do check(options[k], "Spawns.lua 讀的 " .. k .. " 在 sandbox-options.txt 裡") end
check(next(read) ~= nil, "Spawns.lua 有讀沙盒選項")

print("情境五：檢查本身抓得到違規（植入壞的登記）")
local bad = { api = 1, id = MOD_ID .. "_Cybertruck_BurntTest", base = "MinidoracatTesla_Cybertruck", name = "X",
              colors = { { h = 1.2, s = 0.5, v = 0.5 } } }
local p = problems(bad)
check(#p >= 3, "壞登記被抓到 " .. #p .. " 項：" .. table.concat(p, "、"))

print("情境六：自帶零件的範本、模型、貼圖、Lua 函式對得上")
-- 範本檔（MinidoracatTeslaLiveriesFor42_Parts.txt）每個零件：範本名以 MOD id 開頭、零件 id 以 TeslaLivery 開頭（主 MOD
-- bake.js 只放行這種）、nodisplay、setAllModelsVisible = false、沒有物品與區域（沒得拆裝修）、model Default 有 file
local function partTemplates(txt)
    local out = {}
    for tname, body in txt:gmatch("template%s+vehicle%s+([%w_]+)%s*(%b{})") do
        local pid, pbody = body:match("part%s+([%w_]+)%s*(%b{})")
        pbody = pbody or ""
        local lua = pbody:match("%f[%w]lua%s*(%b{})") or ""
        local file = (pbody:match("model%s+Default%s*(%b{})") or ""):match("file%s*=%s*([%w_]+)")
        local lamp = (pbody:match("model%s+Lamp%s*(%b{})") or ""):match("file%s*=%s*([%w_]+)")
        local rack = (pbody:match("model%s+Rack%s*(%b{})") or ""):match("file%s*=%s*([%w_]+)")
        local p = {}
        if not tname:match("^" .. MOD_ID .. "_") then p[#p + 1] = "範本名不是 " .. MOD_ID .. "_ 開頭" end
        if not (pid and pid:match("^TeslaLivery")) then p[#p + 1] = "零件 id 不是 TeslaLivery 開頭" end
        if not pbody:match("category%s*=%s*nodisplay%s*,") then p[#p + 1] = "沒有 category = nodisplay" end
        if not pbody:match("setAllModelsVisible%s*=%s*false%s*,") then p[#p + 1] = "沒有 setAllModelsVisible = false" end
        if pbody:match("itemType") or pbody:match("area%s*=") then p[#p + 1] = "有 itemType 或 area" end
        if not file then p[#p + 1] = "model Default 沒有 file" end
        out[tname] = { part = pid, file = file, lamp = lamp, rack = rack, init = lua:match("init%s*=%s*([%w_%.]+)"),
                       create = lua:match("create%s*=%s*([%w_%.]+)"), problems = p }
    end
    return out
end
local templates = partTemplates(readAll(ROOT .. "/scripts/vehicles/" .. MOD_ID .. "_Parts.txt"))
local models = {}
for name, body in readAll(ROOT .. "/scripts/models/" .. MOD_ID .. "_models.txt"):gmatch("model%s+([%w_]+)%s*(%b{})") do
    models[name] = { mesh = body:match("mesh%s*=%s*([%w_/]+)"), texture = body:match("texture%s*=%s*([%w_/]+)"),
                     uvShader = body:match("shader%s*=%s*vehiclewheel%s*,") ~= nil,
                     carShader = body:match("shader%s*=%s*MinidoracatTesla_vehicle%s*,") ~= nil }
end
local function exists(rel)
    local f = io.open(ROOT .. "/" .. rel, "rb")
    if f then f:close() end
    return f ~= nil
end

-- 載入真的 Parts.lua：假的事件、兩端判斷、車與主 MOD API；回傳 OnTick 上掛著的函式表
local ticks
local function loadParts(side, api)
    ticks = {}
    Events = { OnTick = { Add = function(fn) ticks[fn] = true end, Remove = function(fn) ticks[fn] = nil end } }
    isServer = function() return side == "server" end
    isClient = function() return side == "client" end
    MinidoracatTeslaAPI = api
    MinidoracatTeslaLiveriesFor42 = nil
    dofile(ROOT .. "/lua/shared/" .. MOD_ID .. "/Parts.lua")
    return MinidoracatTeslaLiveriesFor42
end
local function resolve(path)
    local v = _G
    for k in (path or ""):gmatch("[^%.]+") do v = type(v) == "table" and v[k] or nil end
    return v
end
local cars = {}
getVehicleById = function(id) return cars[id] end
local function fakeCar(id)
    local car = { id = id, parts = {}, seat = true, glass = 0 }
    function car:getId() return self.id end
    function car:getCharacter(i) if i == 0 then return self.driver end end
    function car:isSeatInstalled(i) return i == 0 and self.seat end
    function car:getPartById(pid) return self.parts[pid] end
    cars[id] = car
    return car
end
local function fakePart(car, pid)
    local part = { id = pid }
    function part:setModelVisible(m, v)
        self.model, self.shown = m, v
        self.vis = self.vis or {}
        self.vis[m] = v
    end
    car.parts[pid] = part
    return part
end
local function glassApi() return { glassLast = function(v) v.glass = v.glass + 1 end } end

local M = loadParts("client", glassApi())
for tname, t in pairs(templates) do
    check(#t.problems == 0, tname .. " 範本合格" .. (#t.problems > 0 and "：" .. table.concat(t.problems, "、") or ""))
    local m = models[t.file or ""]
    check(m ~= nil and m.uvShader, tname .. " 的 file 對得到 model 腳本，shader 是 vehiclewheel")
    check(m ~= nil and exists("models_X/" .. (m.mesh or "?") .. ".fbx") and exists("textures/" .. (m.texture or "?") .. ".png"),
        tname .. " 的網格與貼圖檔都在")
    if t.lamp then      -- 燈面：主 MOD 車輛 shader 讀車身貼圖，model 不能寫 texture
        local l = models[t.lamp]
        check(l ~= nil and l.carShader and l.texture == nil and exists("models_X/" .. (l.mesh or "?") .. ".fbx"),
            tname .. " 的燈面 " .. t.lamp .. "：shader MinidoracatTesla_vehicle、沒寫 texture、網格檔在")
    end
    if t.rack then      -- M6 門型架：和 Default 同一張調色盤
        local r = models[t.rack]
        check(r ~= nil and r.uvShader and exists("models_X/" .. (r.mesh or "?") .. ".fbx") and exists("textures/" .. (r.texture or "?") .. ".png"),
            tname .. " 的 Rack " .. t.rack .. "：shader vehiclewheel、網格與貼圖檔都在")
    end
    check(not tostring(t.init):match("%.Init%.Plating$") or t.rack ~= nil,
        tname .. " 的 init 是 Init.Plating 就要有 model Rack（沒有的話 setModelVisible 靜默不做，門型架整組消失）")
    check(type(resolve(t.init)) == "function", tname .. " 的 init " .. tostring(t.init) .. " 在 Parts.lua 裡")
    check(t.create == nil or type(resolve(t.create)) == "function", tname .. " 的 create 在 Parts.lua 裡")
end
check(next(templates) ~= nil, "範本檔有範本")
-- 車輛腳本裡用到的自帶零件：範本與零件 id 都存在
for name, body in readAll(ROOT .. "/scripts/vehicles/" .. MOD_ID .. ".txt"):gmatch("vehicle%s+([%w_]+)%s*(%b{})") do
    for tname, pid in body:gmatch("template%s*=%s*(" .. MOD_ID .. "_[%w_]+)/part/([%w_]+)") do
        check(templates[tname] and templates[tname].part == pid, name .. " 用的 " .. tname .. "/part/" .. pid .. " 存在")
    end
end

print("情境七：Parts.lua 的行為（假車）")
local led = fakeCar(1)
local ledPart = fakePart(led, "TeslaLiveryLedBar")
M.Init.Part(led, ledPart)
check(ledPart.model == "Default" and ledPart.shown == true and led.glass == 1, "一般零件 init：顯示模型、玻璃排到最後一次")
check(next(ticks) == nil, "一般零件不掛 OnTick")

for _, case in ipairs({ { api = 1, lamp = true, label = "主 MOD 有 SHADER_API" },
                        { api = nil, lamp = false, label = "主 MOD 沒有 SHADER_API（0.17.0）" } }) do
    local a = glassApi()
    a.SHADER_API = case.api
    M = loadParts("client", a)
    local c = fakeCar(2)
    local p = fakePart(c, "TeslaLiveryLedBar")
    M.Init.LedBar(c, p)
    check(p.vis.Default == true and p.vis.Lamp == case.lamp and c.glass == 1,
        "燈條 init，" .. case.label .. "：外殼顯示、燈面" .. (case.lamp and "顯示" or "藏起") .. "、玻璃排到最後")
end
M = loadParts("client", nil)
local nl = fakePart(fakeCar(3), "TeslaLiveryLedBar")
check(pcall(M.Init.LedBar, cars[3], nl) and nl.vis.Lamp == false and nl.vis.Default == true, "燈條 init，沒有 MinidoracatTeslaAPI：不丟錯、燈面藏起")
for _, case in ipairs({ { shader = 1, kit = nil, def = true, lamp = true, label = "主 MOD 沒有 outerKit（0.18.0）" },
                        { shader = 1, kit = false, def = true, lamp = true, label = "沒裝外側防護件" },
                        { shader = 1, kit = true, def = false, lamp = false, label = "裝了外側防護件" },
                        { shader = nil, kit = false, def = true, lamp = false, label = "主 MOD 沒有 SHADER_API" } }) do
    local a, c = glassApi(), fakeCar(4)
    a.SHADER_API = case.shader
    if case.kit ~= nil then a.outerKit = function(v) return v == c and case.kit end end
    M = loadParts("client", a)
    local p = fakePart(c, "TeslaLiveryBullBar")
    M.Init.BullBar(c, p)
    check(p.vis.Default == case.def and p.vis.Lamp == case.lamp and c.glass == 1, "保桿 init，" .. case.label .. "：保桿"
        .. (case.def and "顯示" or "藏起") .. "、燈面" .. (case.lamp and "顯示" or "藏起") .. "、玻璃排到最後")
end
M = loadParts("client", nil)
local nb = fakePart(fakeCar(5), "TeslaLiveryBullBar")
check(pcall(M.Init.BullBar, cars[5], nb) and nb.vis.Default == true and nb.vis.Lamp == false,
    "保桿 init，沒有 MinidoracatTeslaAPI：不丟錯、保桿顯示、燈面藏起")
-- M6 門型架：主 MOD 的 roofRack 回車斗架才藏 Rack，輪拱板一直在；同一個零件 init 重跑（裝拆車頂架）跟著變
for _, case in ipairs({ { look = nil, rack = true, label = "主 MOD 沒有 roofRack（0.22.0 以下）" },
                        { look = false, rack = true, label = "沒裝車頂架" },
                        { look = "RoofRack", rack = true, label = "鋼管籃" },
                        { look = "RoofRackDeck", rack = true, label = "平台" },
                        { look = "RoofRackBed", rack = false, label = "車斗架" } }) do
    local a, c = glassApi(), fakeCar(6)
    if case.look ~= nil then a.roofRack = function(v) return v == c and case.look or nil end end
    M = loadParts("server", a)
    local p = fakePart(c, "TeslaLiveryPlating")
    M.Init.Plating(c, p)
    check(p.vis.Default == true and p.vis.Rack == case.rack and c.glass == 1, "裝甲 init，" .. case.label .. "：輪拱板顯示、門型架"
        .. (case.rack and "顯示" or "藏起") .. "、玻璃排到最後")
end
do
    local look, a, c = "RoofRackBed", glassApi(), fakeCar(7)
    a.roofRack = function() return look end
    M = loadParts("server", a)
    local p = fakePart(c, "TeslaLiveryPlating")
    M.Init.Plating(c, p)
    look = nil      -- 車斗架拆下：主 MOD 重跑 init
    M.Init.Plating(c, p)
    check(p.vis.Rack == true and p.vis.Default == true and c.glass == 2, "裝甲 init，車斗架拆下後重跑：門型架回來、玻璃再排一次")
end
M = loadParts("client", nil)
local np = fakePart(fakeCar(8), "TeslaLiveryPlating")
check(pcall(M.Init.Plating, cars[8], np) and np.vis.Default == true and np.vis.Rack == true,
    "裝甲 init，沒有 MinidoracatTeslaAPI：不丟錯、輪拱板與門型架都顯示")
cars[2], cars[3], cars[4], cars[5], cars[6], cars[7], cars[8] = nil, nil, nil, nil, nil, nil, nil
M = loadParts("client", glassApi())

local s1, s2 = fakeCar(11), fakeCar(12)
local d1, d2 = fakePart(s1, "TeslaLiveryStarman"), fakePart(s2, "TeslaLiveryStarman")
M.Init.Starman(s1, d1)
M.Init.Starman(s2, d2)
M.Init.Starman(s1, d1)      -- 管理員修車：同一台再 init 一次
local n = 0
for _ in pairs(ticks) do n = n + 1 end
check(n == 1 and ticks[M.tick], "兩台假人車、重複 init：只掛一個 OnTick")
s1.driver = {}
local g1, g2 = s1.glass, s2.glass
M.tick()
check(d1.shown == false and d2.shown == true, "駕駛座有人的那台藏假人，另一台照顯示")
check(s1.glass == g1 and s2.glass == g2, "沒有從藏變顯示：不排玻璃")
s1.driver = nil
M.tick()
check(d1.shown == true and s1.glass == g1 + 1, "駕駛下車：假人回來，玻璃排到最後一次")
M.tick()
check(s1.glass == g1 + 1, "一直沒人坐：不再排玻璃")
s1.seat = false
M.tick()
check(d1.shown == false, "駕駛座椅拆掉：假人不浮空")
cars[11], cars[12] = nil, nil
M.tick()
check(next(ticks) == nil and next(M.watched) == nil, "兩台都卸載：OnTick 拿掉、清單清空")
local s3 = fakeCar(13)
s3.driver = {}
local d3 = fakePart(s3, "TeslaLiveryStarman")
M.Init.Starman(s3, d3)     -- packInits 重跑（裝卸外側套件、管理員修車）時駕駛座有人
check(d3.shown == false, "init 時駕駛座有人：同一次呼叫就藏起，不閃一幀")
local g3 = s3.glass
s3.driver = nil
M.tick()
check(d3.shown == true and s3.glass == g3 + 1, "那台的駕駛下車：假人回來，玻璃排到最後")
cars[13] = nil
M.tick()
check(next(ticks) == nil and next(M.watched) == nil, "卸載後 OnTick 拿掉")

M = loadParts("server", glassApi())
local sv = fakeCar(21)
local svPart = fakePart(sv, "TeslaLiveryStarman")
M.Init.Starman(sv, svPart)
check(svPart.shown == true and next(ticks) == nil, "伺服器：假人顯示、不掛 OnTick")

for label, api in pairs({ ["主 MOD 沒有 glassLast"] = {}, ["沒有 MinidoracatTeslaAPI"] = false }) do
    M = loadParts("client", api or nil)
    local c = fakeCar(31)
    local cp = fakePart(c, "TeslaLiveryStarman")
    local okInit = pcall(M.Init.Starman, c, cp)
    c.driver = {}
    local okTick = pcall(M.tick)
    c.driver = nil
    local okBack = pcall(M.tick)
    check(okInit and okTick and okBack and cp.shown == true, label .. "：init 與藏、顯示都不丟錯")
    cars[31] = nil
    M.tick()
end

-- 生成時放下軟頂：只在伺服器（或單機）、軟頂有物品時
local function topCar(item)
    local c = fakeCar(41)
    local door = { open = false }
    function door:setOpen(v) self.open = v end
    local top = fakePart(c, "SoftTop")
    function top:getInventoryItem() return item end
    function top:getDoor() return door end
    return c, door
end
for _, case in ipairs({ { side = "server", item = {}, open = true, label = "伺服器、軟頂在：放下" },
                        { side = "sp", item = {}, open = true, label = "單機、軟頂在：放下" },
                        { side = "client", item = {}, open = false, label = "客戶端：不動（車的開關由伺服器送）" },
                        { side = "server", item = nil, open = false, label = "軟頂被拆了：不動" } }) do
    M = loadParts(case.side, glassApi())
    local c, door = topCar(case.item)
    local ok = pcall(M.Create.Starman, c, nil)
    check(ok and door.open == case.open, "create：" .. case.label)
end
M = loadParts("server", glassApi())
check(pcall(M.Create.Starman, fakeCar(42), nil), "create：車沒有 SoftTop 零件也不丟錯")

print("情境八：零件檢查本身抓得到違規（植入壞的範本）")
local badT = partTemplates([[template vehicle Other_LedBar_Cybertruck { part LedBar { category = Lights, itemType = Base.X,
    model Default { file = X, } lua { init = X.Init, } } }]])["Other_LedBar_Cybertruck"]
check(badT and #badT.problems >= 4, "壞範本被抓到 " .. (badT and #badT.problems or 0) .. " 項："
    .. (badT and table.concat(badT.problems, "、") or ""))

print()
if failures > 0 then
    print(failures .. " 項失敗")
    os.exit(1)
end
print("全部通過")
