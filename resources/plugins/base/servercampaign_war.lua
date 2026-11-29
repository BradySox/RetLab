-- RetLab server campaign war script (§133 step 2).
--
-- Runs the war on a persistent server from the laydown RetLab exports
-- (RETLAB_SERVER_LAYDOWN, written by game/servercampaign/). One MOOSE CHIEF per
-- side; an OPSZONE per airfield and FOB; an AIRWING per airfield from the
-- campaign's squadrons; a BRIGADE of endless faction armor at each front base.
-- Design note: docs/dev/design/retlab-server-campaign-notes.md.
--
-- Constraints a reader could undo by accident:
--  * Escorts are added after the CHIEF assigns a mission: CHIEF target missions
--    skip COMMANDER's escort recruiting, so a strike would otherwise go alone.
--  * The attack-flight cap counts air missions only. MOOSE's "Total" limit also
--    counts ground pushes, CAP, tanker and AWACS (Brady's pick: 6 attack flights).
--  * Lua 5.1, no os/io. Every MOOSE call runs inside pcall so one bad squadron
--    or zone never stops the rest of the war from starting.

local LOG = "RetLab server campaign: "
local L = RETLAB_SERVER_LAYDOWN

local ATTACK_FLIGHT_LIMIT = 6
local ESCORTED = { STRIKE = true, BOMBING = true, BAI = true, CAS = true, CASENHANCED = true, SEAD = true }
local ATTACK = {
  STRIKE = true, BOMBING = true, BAI = true, CAS = true, CASENHANCED = true,
  SEAD = true, GROUNDATTACK = true, BOMBRUNWAY = true, INTERCEPT = true,
}
local CAP_ALT_FT, CAP_KT, CAP_LEG_NM, CAP_RADIUS_M = 25000, 350, 20, 18520
local TANKER_ALT_FT, TANKER_KT, TANKER_LEG_NM = 22000, 280, 30
local AWACS_ALT_FT, AWACS_KT, AWACS_LEG_NM = 30000, 320, 30
local FRONT_PRIORITY, REAR_PRIORITY = 10, 50

local function log(msg)
  env.info(LOG .. msg)
end

local function try(what, fn)
  local ok, err = pcall(fn)
  if not ok then
    log("failed " .. what .. ": " .. tostring(err))
  end
  return ok
end

local function side_number(side)
  if side == "blue" then
    return coalition.side.BLUE
  elseif side == "red" then
    return coalition.side.RED
  end
  return coalition.side.NEUTRAL
end

-- AUFTRAG.Type values for the keys the laydown carries; unknown keys are dropped.
local function mission_types(keys)
  local types = {}
  for _, key in ipairs(keys or {}) do
    local t = AUFTRAG.Type[key]
    if t then
      table.insert(types, t)
    end
  end
  return types
end

local function is_type(mission_type, set)
  for key, _ in pairs(set) do
    if AUFTRAG.Type[key] == mission_type then
      return true
    end
  end
  return false
end

local function active_attack_flights(chief)
  local n = 0
  for _, mission in pairs(chief.commander.missionqueue or {}) do
    if is_type(mission.type, ATTACK) and not mission:IsOver() then
      n = n + 1
    end
  end
  return n
end

local function build_air_wing(chief, wing)
  local airwing = AIRWING:New(wing.warehouse, "Air Wing " .. wing.base)
  airwing:SetTakeoffHot()
  airwing:SetDespawnAfterLanding()
  for _, sq in ipairs(wing.squadrons) do
    try("squadron " .. sq.name, function()
      local squadron = SQUADRON:New(sq.template, sq.groups, sq.name)
      squadron:SetGrouping(sq.grouping)
      squadron:AddMissionCapability(mission_types(sq.missions), 80)
      airwing:AddSquadron(squadron)
      for _, payload in ipairs(sq.payloads) do
        airwing:NewPayload(payload.template, -1, mission_types(payload.missions), 80)
      end
    end)
  end
  chief:AddAirwing(airwing)
end

local function build_brigade(chief, brigade)
  local legion = BRIGADE:New(brigade.warehouse, "Brigade " .. brigade.base)
  for i, template in ipairs(brigade.platoons) do
    try("platoon " .. template .. " at " .. brigade.base, function()
      -- Endless faction armor (Brady's pick): the platoon never runs out.
      local platoon = PLATOON:New(template, 99, brigade.base .. " platoon " .. i)
      platoon:AddMissionCapability({
        AUFTRAG.Type.ONGUARD, AUFTRAG.Type.ARMOREDGUARD,
        AUFTRAG.Type.CAPTUREZONE, AUFTRAG.Type.GROUNDATTACK,
      }, 80)
      legion:AddPlatoon(platoon)
    end)
  end
  chief:AddBrigade(legion)
end

local function add_stations(chief, side, stations)
  if not stations then
    return
  end
  for i, cap in ipairs(stations.cap or {}) do
    try(side .. " CAP " .. i, function()
      local zone = ZONE_RADIUS:New(side .. " CAP " .. i, { x = cap.x, y = cap.y }, CAP_RADIUS_M)
      chief:AddCapZone(zone, CAP_ALT_FT, CAP_KT, cap.heading, CAP_LEG_NM)
    end)
  end
  local tanker = stations.tanker
  if tanker then
    try(side .. " tanker", function()
      local zone = ZONE_RADIUS:New(side .. " tanker", { x = tanker.x, y = tanker.y }, CAP_RADIUS_M)
      chief:AddTankerZone(zone, TANKER_ALT_FT, TANKER_KT, tanker.heading, TANKER_LEG_NM)
    end)
  end
  local awacs = stations.awacs
  if awacs then
    try(side .. " AWACS", function()
      local zone = ZONE_RADIUS:New(side .. " AWACS", { x = awacs.x, y = awacs.y }, CAP_RADIUS_M)
      chief:AddAwacsZone(zone, AWACS_ALT_FT, AWACS_KT, awacs.heading, AWACS_LEG_NM)
    end)
  end
end

local function front_bases()
  local owner = {}
  for _, base in ipairs(L.bases) do
    owner[base.name] = base.side
  end
  local front = {}
  for _, link in ipairs(L.links or {}) do
    local a, b = link[1], link[2]
    if owner[a] ~= owner[b] then
      front[a] = true
      front[b] = true
    end
  end
  return front
end

local function build_chief(side, opszones, front)
  local agents = SET_GROUP:New():FilterCoalitions(side):FilterCategories({ "ground", "plane" }):FilterStart()
  local chief = CHIEF:New(side_number(side), agents, "RetLab " .. side)
  chief:SetStrategy(CHIEF.Strategy.TOTALWAR)
  chief:SetTacticalOverviewOff()

  for name, opszone in pairs(opszones) do
    try(side .. " zone " .. name, function()
      local occupied = chief:CreateResource(AUFTRAG.Type.CASENHANCED, 1, 1)
      chief:AddToResource(occupied, AUFTRAG.Type.ONGUARD, 1, 2)
      local empty = chief:CreateResource(AUFTRAG.Type.ONGUARD, 1, 1)
      local prio = front[name] and FRONT_PRIORITY or REAR_PRIORITY
      chief:AddStrategicZone(opszone, prio, nil, occupied, empty)
    end)
  end

  for _, wing in ipairs(L.airwings or {}) do
    if wing.side == side then
      try("air wing " .. wing.base, function()
        build_air_wing(chief, wing)
      end)
    end
  end
  for _, brigade in ipairs(L.brigades or {}) do
    if brigade.side == side then
      try("brigade " .. brigade.base, function()
        build_brigade(chief, brigade)
      end)
    end
  end
  add_stations(chief, side, (L.stations or {})[side])

  function chief:_CheckMissionLimit(MissionType)
    if not is_type(MissionType, ATTACK) then
      return true
    end
    return active_attack_flights(self) < ATTACK_FLIGHT_LIMIT
  end

  function chief:OnAfterMissionAssign(From, Event, To, Mission, Legions)
    if not is_type(Mission.type, ESCORTED) or Mission.retlabEscorted then
      return
    end
    Mission.retlabEscorted = true
    try("escort for " .. tostring(Mission.name), function()
      Mission:SetRequiredEscorts(1, 2)
      self.commander:RecruitAssetsForEscort(Mission, Mission.assets or {})
    end)
  end

  chief:__Start(1)
  return chief
end

local function start()
  if type(L) ~= "table" or type(L.bases) ~= "table" then
    log("no laydown; nothing to run")
    return
  end
  if type(CHIEF) ~= "table" or type(AIRWING) ~= "table" then
    log("MOOSE Ops classes missing; nothing to run")
    return
  end
  local opszones = {}
  for _, base in ipairs(L.bases) do
    if base.zone then
      try("OPSZONE " .. base.zone, function()
        local zone = ZONE:FindByName(base.zone)
        if zone then
          local opszone = OPSZONE:New(zone, side_number(base.side))
          opszone:SetDrawZone(true)
          opszones[base.name] = opszone
        else
          log("zone missing: " .. base.zone)
        end
      end)
    end
  end
  local front = front_bases()
  RETLAB_SERVER_CHIEFS = {}
  for _, side in ipairs({ "blue", "red" }) do
    try(side .. " chief", function()
      RETLAB_SERVER_CHIEFS[side] = build_chief(side, opszones, front)
    end)
  end
  log("war started")
end

start()
