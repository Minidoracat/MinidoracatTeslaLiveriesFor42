-- World spawns for the official liveries. The base rows go in at file top level like the main MOD's
-- shared/MinidoracatTesla/Spawns.lua; the sandbox multipliers (sandbox-options.txt, one per class) go on in
-- OnInitGlobalModData: SandboxVars only holds the save's or server's values after SandboxOptions.load()
-- (IsoWorld.java:1909), the event fires later from GlobalModData.init() (IsoWorld.java:2022), and this shared file
-- registers before VehicleSpawnControl's server file (MVSC_Server.lua:375), so its snapshot sees the scaled weights.
-- Guard from the livery author guide (section 4): an older Tesla Collection without the livery framework, or one
-- without that car, spawns none of them (it would spawn an empty shell or a car that is not a Tesla).
-- Weights sit next to the vanilla cars of the same job (VehicleZoneDefinition.lua): police specials are
-- CarLightsPolice 60 and PickUpVanLightsPolice 35; taxis are 5 in parking stalls and 10 at the airport shuttle;
-- the camo pickups are 1 in farm zones; the main MOD's Cybertruck is 2 in "good" and its Cybercab 1 in parking stalls.
-- Every police livery goes in "police" like the vanilla ones, so each one spawns at any town's station (12 x 5 = 60
-- next to vanilla's 100 there). Airport Security too: vanilla's airport security pickup also comes out of police-zone
-- rolls, swapped in near the airport (ProfessionVehicles.lua:104).
-- Zones are ones the map or a vehicle story actually rolls: the story-only tables at the end of
-- VehicleZoneDefinition.lua (trades, delivery, professional, middleClass, struggling) never spawn anything.
require "MinidoracatTesla/API"

local Z = VehicleZoneDistribution
local API = MinidoracatTeslaAPI
if not (Z and API and (API.LIVERY_API or 0) >= 1) then return end

local rows = {}

-- class picks the sandbox option that scales the row: MinidoracatTeslaLiveriesFor42.<class>SpawnMultiplier
local function add(class, zone, base, id, chance)
    local z = Z[zone]
    if z and z.vehicles and API.baseOf(base) then
        local key = "Base.MinidoracatTeslaLiveriesFor42_" .. id
        z.vehicles[key] = { index = -1, spawnChance = chance }
        rows[#rows + 1] = { class = class, zone = zone, key = key, chance = chance }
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
    { "MinidoracatTesla_ModelY", "ModelY_PoliceWhiteOrange" },
    { "MinidoracatTesla_ModelY", "ModelY_PoliceStripes" },
    { "MinidoracatTesla_ModelX", "ModelX_PoliceChecker" },
    { "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceStealth" },
    { "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceRedGold" },
    { "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceWhiteGreen" },
}) do
    add("Police", "police", p[1], p[2], 5)
end
add("Military", "farm", "MinidoracatTesla_Cybertruck", "Cybertruck_ReconGreen", 1)
add("Military", "trailerpark", "MinidoracatTesla_Cybertruck", "Cybertruck_ReconGreen", 1)
add("Military", "junkyard", "MinidoracatTesla_Cybertruck", "Cybertruck_RustWrap", 1)
add("Military", "bad", "MinidoracatTesla_Cybertruck", "Cybertruck_RustWrap", 1)
add("Service", "airportservice", "MinidoracatTesla_ModelS", "ModelS_MobileMechanics", 1)
add("Service", "parkingstall", "MinidoracatTesla_ModelY", "ModelY_SkyBlueRide", 1)
add("Showcase", "airportservice", "MinidoracatTesla_ModelX", "ModelX_CrewTransport", 1)
add("Showcase", "good", "MinidoracatTesla_Cybertruck", "Cybertruck_GraffitiCamo", 1)

-- Rewrites every row from its base weight, so firing twice never compounds. Only rows still in the zone table
-- (or ones this handler removed) are touched: a row another mod deleted or a zone table it replaced stays as it
-- left it. 0 removes the row: a zero-weight row is still picked when the roll falls past every other weight
-- (IsoChunk.java:1316-1330). VehicleType caches the zones on first use (VehicleType.java:135), so the cache is
-- dropped in case anything read it before this ran.
Events.OnInitGlobalModData.Add(function()
    local s = SandboxVars and SandboxVars.MinidoracatTeslaLiveriesFor42
    for _, r in ipairs(rows) do
        local m = tonumber(s and s[r.class .. "SpawnMultiplier"]) or 1
        local z = VehicleZoneDistribution[r.zone]
        local v = z and z.vehicles
        if v and (v[r.key] or r.removed) then
            v[r.key] = m > 0 and { index = -1, spawnChance = r.chance * m } or nil
            r.removed = not (m > 0)
        end
    end
    VehicleType.Reset()
end)
