-- World spawns for the official liveries, at file top level like the main MOD's shared/MinidoracatTesla/Spawns.lua:
-- VehicleSpawnControl snapshots VehicleZoneDistribution on OnInitGlobalModData, so later edits are lost.
-- Guard from the livery author guide (section 4): an older Tesla Collection without the livery framework, or one
-- without that car, spawns none of them (it would spawn an empty shell or a car that is not a Tesla).
-- Weights sit next to the vanilla cars of the same job (VehicleZoneDefinition.lua): police specials are
-- CarLightsPolice 60 and PickUpVanLightsPolice 35; taxis are 5 in parking stalls and 10 at the airport shuttle;
-- the camo pickups are 1 in farm zones; the main MOD's Cybertruck is 2 in "good" and its Cybercab 1 in parking stalls.
require "MinidoracatTesla/API"

local Z = VehicleZoneDistribution
local API = MinidoracatTeslaAPI
if not (Z and API and (API.LIVERY_API or 0) >= 1) then return end

local function add(zone, base, id, chance)
    local z = Z[zone]
    if z and z.vehicles and API.baseOf(base) then
        z.vehicles["Base.MinidoracatTeslaLiveriesFor42_" .. id] = { index = -1, spawnChance = chance }
    end
end

add("good", "MinidoracatTesla_Cybertruck", "Cybertruck_UrbanCamo", 1)
add("farm", "MinidoracatTesla_Cybertruck", "Cybertruck_UrbanCamo", 1)
add("police", "MinidoracatTesla_Cybertruck", "Cybertruck_PoliceBlackWhite", 5)
add("parkingstall", "MinidoracatTesla_Model3", "Model3_Taxi", 1)
add("airportshuttle", "MinidoracatTesla_Model3", "Model3_Taxi", 3)
add("parkingstall", "MinidoracatTesla_ModelY", "ModelY_Robotaxi", 1)
