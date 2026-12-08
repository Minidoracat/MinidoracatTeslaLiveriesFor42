-- World spawns for the official liveries. The base rows go in at file top level like the main MOD's
-- shared/MinidoracatTesla/Spawns.lua; the sandbox multipliers (sandbox-options.txt, one per class) go on in
-- OnInitGlobalModData: SandboxVars only holds the save's or server's values after SandboxOptions.load()
-- (IsoWorld.java:1909), the event fires later from GlobalModData.init() (IsoWorld.java:2022), and this shared file
-- registers before VehicleSpawnControl's server file (MVSC_Server.lua:375), so its snapshot sees the scaled weights.
-- Guard from the livery author guide (section 4): an older Tesla Collection without the livery framework, or one
-- without that car, spawns none of them (it would spawn an empty shell or a car that is not a Tesla).
-- Weights sit next to the vanilla cars of the same job (VehicleZoneDefinition.lua): police specials are
-- CarLightsPolice 60 and PickUpVanLightsPolice 35; taxis are 5 in parking stalls and 10 at the airport shuttle;
-- the camo pickups are 1 in farm zones; the main MOD's Cybertruck is 2 in "good" and its Cybercab 1 in parking stalls;
-- the airport service lot has vanilla's airport security pickup at 20 and its Mobile Mechanics van at 10; the fire
-- station's two pickups are 50 each, the hospital's ambulance van 100; the sports lot is CarLuxury and SportsCar at 50.
-- The police liveries go in "police" like the vanilla ones, so each one spawns at any town's station (12 x 5 = 60
-- next to vanilla's 100 there); Airport Security goes in the airport service lot with vanilla's security pickup; the
-- fire command car and the ambulance go in "fire" and "ambulance" at 10 (about one in eleven there).
-- Zones are ones the map or a vehicle story actually rolls: the story-only tables at the end of
-- VehicleZoneDefinition.lua (trades, delivery, professional, middleClass, struggling) never spawn anything, and
-- "evacuee" is never rolled either: the stories pass "Evacuee" as the car's loot table (RVSDeadEnd.java:106).
require "MinidoracatTesla/API"

local Z = VehicleZoneDistribution
local API = MinidoracatTeslaAPI
if not (Z and API and (API.LIVERY_API or 0) >= 1) then return end

local rows = {}

-- class picks the sandbox option that scales the row: MinidoracatTeslaLiveriesFor42.<class>SpawnMultiplier.
-- An optional dist (...) is another zone table of the same shape (the main MOD's semiSpawns); none is the world's
-- zones. Kept in ... because Kahlua leaves a fixed parameter the caller left out holding stale stack values.
local function add(class, zone, base, id, chance, ...)
    local dist = ...
    local z = (dist or Z)[zone]
    if z and z.vehicles and API.baseOf(base) then
        local key = "Base.MinidoracatTeslaLiveriesFor42_" .. id
        z.vehicles[key] = { index = -1, spawnChance = chance }
        rows[#rows + 1] = { class = class, zone = zone, key = key, dist = dist }
    end
end

add("Military", "good", "MinidoracatTesla_Cybertruck", "Cybertruck_UrbanCamo", 1)
add("Military", "farm", "MinidoracatTesla_Cybertruck", "Cybertruck_UrbanCamo", 1)
add("Police", "police", "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceBlackWhite", 5)
add("Service", "parkingstall", "MinidoracatTesla_Model3", "Model3_Taxi", 1)
add("Service", "airportshuttle", "MinidoracatTesla_Model3", "Model3_Taxi", 3)
add("Service", "parkingstall", "MinidoracatTesla_ModelY", "ModelY_Robotaxi", 1)

for _, p in ipairs({
    { "MinidoracatTesla_Model3", "Model3_PoliceStateTrooper" },
    { "MinidoracatTesla_Model3", "Model3_PoliceWhiteBlue" },
    { "MinidoracatTesla_Model3", "Model3_PoliceHiVis" },
    { "MinidoracatTesla_Model3", "Model3_PoliceSilverChecker" },
    { "MinidoracatTesla_ModelY", "ModelY_PoliceBlackWhite" },
    { "MinidoracatTesla_ModelY", "ModelY_PoliceStripes" },
    { "MinidoracatTesla_ModelX", "ModelX_PoliceChecker" },
    { "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceStealth" },
    { "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceRedGold" },
    { "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceWhiteGreen" },
}) do
    add("Police", "police", p[1], p[2], 5)
end
add("Police", "airportservice", "MinidoracatTesla_ModelY", "ModelY_PoliceWhiteOrange", 5)
add("Military", "farm", "MinidoracatTesla_Cybertruck", "Cybertruck_ReconGreen", 1)
add("Military", "trailerpark", "MinidoracatTesla_Cybertruck", "Cybertruck_ReconGreen", 1)
add("Military", "junkyard", "MinidoracatTesla_Cybertruck", "Cybertruck_RustWrap", 1)
add("Military", "bad", "MinidoracatTesla_Cybertruck", "Cybertruck_RustWrap", 1)
add("Service", "airportservice", "MinidoracatTesla_ModelS", "ModelS_MobileMechanics", 5)
add("Service", "parkingstall", "MinidoracatTesla_ModelY", "ModelY_SkyBlueRide", 1)
add("Showcase", "airportservice", "MinidoracatTesla_ModelX", "ModelX_CrewTransport", 5)
add("Showcase", "good", "MinidoracatTesla_Cybertruck", "Cybertruck_GraffitiCamo", 1)
-- third batch
add("Police", "police", "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceTactical", 5)
add("Military", "farm", "MinidoracatTesla_Cybertruck", "Cybertruck_DesertOverland", 1)
add("Military", "trailerpark", "MinidoracatTesla_Cybertruck", "Cybertruck_DesertOverland", 1)
add("Service", "fire", "MinidoracatTesla_Model3", "Model3_FireCommand", 10)
add("Service", "ambulance", "MinidoracatTesla_ModelX", "ModelX_Ambulance", 10)
add("Showcase", "good", "MinidoracatTesla_ModelX", "ModelX_Signature", 1)
add("Showcase", "sport", "MinidoracatTesla_Roadster", "Roadster_Starman", 1)
add("Showcase", "good", "MinidoracatTesla_ModelS", "ModelS_Signature", 1)
add("Showcase", "racecar", "MinidoracatTesla_ModelS", "ModelS_PikesPeak", 10)
add("Showcase", "sport", "MinidoracatTesla_ModelS", "ModelS_PikesPeak", 1)
-- fourth batch
add("Military", "junkyard", "MinidoracatTesla_Cybertruck", "Cybertruck_ArmorPlated", 1)
add("Military", "farm", "MinidoracatTesla_Cybertruck", "Cybertruck_ArmorPlated", 1)
-- The Semi and its trailer never spawn from the map's zones: the main MOD places them in parking lots long enough for
-- a Semi, rolling its semiSpawns table by weight (stock 100 each). A main MOD without that table spawns no Semi
-- livery; the rows above still go in.
if API.semiSpawns then
    add("Service", "semi", "MinidoracatTesla_Semi", "Semi_FoodDelivery", 10, API.semiSpawns)
    add("Showcase", "semi", "MinidoracatTesla_Semi", "Semi_FleetRed", 10, API.semiSpawns)
    add("Service", "trailer", "MinidoracatTesla_SemiTrailer", "SemiTrailer_FoodDelivery", 10, API.semiSpawns)
end

-- Scales the rows as every mod's file-level code left them: a pack row another mod re-weighted keeps its weight at
-- 1 and gets that weight scaled otherwise, its index stays, and a row it deleted stays deleted. The engine fires this
-- once per Lua state (only from IsoWorld.init(); Lua is rebuilt on quitting to the menu and on joining a server), so
-- the scaling never compounds. 0 takes the row out: a zero-weight row is still picked when the roll falls past every
-- other weight (IsoChunk.java:1316-1330). VehicleType caches the zones on first use (VehicleType.java:135), so the
-- cache is dropped in case anything read it before this ran.
Events.OnInitGlobalModData.Add(function()
    local s = SandboxVars and SandboxVars.MinidoracatTeslaLiveriesFor42
    for _, r in ipairs(rows) do
        local m = tonumber(s and s[r.class .. "SpawnMultiplier"]) or 1
        local d = (r.dist or VehicleZoneDistribution)[r.zone]
        local v = d and d.vehicles
        local row = v and v[r.key]
        if row and m ~= 1 then
            if m > 0 then row.spawnChance = row.spawnChance * m else v[r.key] = nil end
        end
    end
    VehicleType.Reset()
end)
