-- The pack's own parts (scripts/vehicles/MinidoracatTeslaLiveriesFor42_Parts.txt): S7's wing and splitter, M5's roof
-- LED bar, S3's spacesuit dummy, M6's bull bar and plating. No item, setAllModelsVisible false: the engine never shows or hides them
-- (VehiclePart.java:148-162), so the init shows the model, then the main MOD puts the car's window glass back last
-- (a translucent pane drawn before the part would hide it; MinidoracatTeslaAPI.glassLast, absent on an older main MOD:
-- the part still shows). Our own init names, so the main MOD's kit code (Upgrades.lua A.sync) never moves them; a main
-- MOD with outerKit runs them again when the outer protection kit goes on or off (M6's bull bar gives way to it), one
-- with roofRack when the Cybertruck's roof rack goes on or off (M6's bed rack gives way to the bed-style rack).
require "MinidoracatTesla/API"

MinidoracatTeslaLiveriesFor42 = MinidoracatTeslaLiveriesFor42 or {}
local M = MinidoracatTeslaLiveriesFor42
M.Init, M.Create = M.Init or {}, M.Create or {}

local STARMAN = "TeslaLiveryStarman"

local function glassLast(vehicle)
    local api = MinidoracatTeslaAPI
    if api and api.glassLast then api.glassLast(vehicle) end
end

-- every load, both sides (VehiclePart.java:955-972 for an admin repair too)
function M.Init.Part(vehicle, part)
    part:setModelVisible("Default", true)
    glassLast(vehicle)
end

-- M5: the LED face is a second model on the main MOD's car shader, lit with the headlights (uv cell 17). A main MOD
-- without SHADER_API (0.17.0 and older) has no cell 17, so the face stays hidden there and the bar's shell shows.
function M.Init.LedBar(vehicle, part)
    local api = MinidoracatTeslaAPI
    part:setModelVisible("Lamp", api ~= nil and (api.SHADER_API or 0) >= 1)
    M.Init.Part(vehicle, part)
end

-- M6: the bull bar and its lamp face (a second model on the car shader, as M5's) give way to the main MOD's outer
-- protection kit (api.outerKit); a main MOD without outerKit keeps the bar on, overlapping the kit.
function M.Init.BullBar(vehicle, part)
    local api = MinidoracatTeslaAPI
    local show = not (api and api.outerKit and api.outerKit(vehicle)) -- older main MOD: stays on, overlaps the outer kit
    part:setModelVisible("Default", show)
    part:setModelVisible("Lamp", show and api ~= nil and (api.SHADER_API or 0) >= 1)
    glassLast(vehicle)
end

-- M6: the bed's chase rack and whip antennas (model Rack) give way to the main MOD's bed-style roof rack, which fills
-- the same space; the wheel arch plates (Default) stay. A main MOD without roofRack (0.23.0 and older) keeps the rack
-- on, overlapping it: reading the rack's item here instead would follow it only at load, as that main MOD reruns no
-- init when a rack goes on or off.
function M.Init.Plating(vehicle, part)
    local api = MinidoracatTeslaAPI
    part:setModelVisible("Rack", not (api and api.roofRack and api.roofRack(vehicle) == "RoofRackBed"))
    M.Init.Part(vehicle, part)
end

-- S3: the dummy sits in the driver's seat, so it gives way to a real driver. Each client works it out from the
-- seats it already syncs (the main MOD's RemoteSeat.lua reads other players' seats the same way); the server always
-- shows it and keeps no state. setModelVisible again with the same value does nothing (BaseVehicle.java:1719-1763), so
-- the tick just sets what it wants; a model that comes back lands after the glass, so the glass goes last again then.
-- OnTick runs only while a Starman car is loaded on this client.
M.watched = {}              -- vehicle id -> the dummy shown on the last tick
local watching = 0
local function wanted(v) return v:getCharacter(0) == nil and v:isSeatInstalled(0) end
local function tick()
    for vid, shown in pairs(M.watched) do
        local v = getVehicleById(vid)
        local part = v and v:getPartById(STARMAN)
        if not part then    -- unloaded, or the id is another car now
            M.watched[vid] = nil
            watching = watching - 1
        else
            local want = wanted(v)
            part:setModelVisible("Default", want)
            if want and not shown then glassLast(v) end
            M.watched[vid] = want
        end
    end
    if watching == 0 then Events.OnTick.Remove(tick) end
end
M.tick = tick

-- also rerun on a loaded car (the main MOD's packInits after the outer kit goes on or off, an admin repair): with
-- someone at the wheel the dummy goes again in this same call, so no frame shows it
function M.Init.Starman(vehicle, part)
    M.Init.Part(vehicle, part)
    if isServer() then return end
    local want = wanted(vehicle)
    if not want then part:setModelVisible("Default", false) end
    local vid = vehicle:getId()
    if M.watched[vid] == nil then
        watching = watching + 1
        if watching == 1 then Events.OnTick.Add(tick) end
    end
    M.watched[vid] = want
end

-- S3 spawns with its soft top down. create runs once per car (VehicleParts.java:240-241; `created` is saved,
-- VehiclePart.java:543, 609) after the SoftTop part's own create shut it (parts go in script order, ours last), on
-- the server or in SP before any client has the car, so no swing to play: the open state goes out with the car.
-- A player who shuts it keeps it shut across saves; an admin repair does not run create again.
function M.Create.Starman(vehicle, part)
    if isClient() then return end
    local top = vehicle:getPartById("SoftTop")
    local door = top and top:getInventoryItem() and top:getDoor()
    if door then door:setOpen(true) end
end
