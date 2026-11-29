-- RetLab server campaign war script (§133).
--
-- Runs the war on a persistent server from the laydown RetLab exports
-- (RETLAB_SERVER_LAYDOWN, written by game/servercampaign/). One MOOSE CHIEF per
-- side; an OPSZONE per airfield and FOB; an AIRWING per airfield from the
-- campaign's squadrons; a BRIGADE of endless faction armor at each front base.
-- The war is saved every 5 minutes and restored at the next start.
-- Design note: docs/dev/design/retlab-server-campaign-notes.md.
--
-- Constraints a reader could undo by accident:
--  * Escorts are added after the CHIEF assigns a mission: CHIEF target missions
--    skip COMMANDER's escort recruiting, so a strike would otherwise go alone.
--  * The attack-flight cap counts air missions only. MOOSE's "Total" limit also
--    counts ground pushes, CAP, tanker and AWACS (Brady's pick: 6 attack flights).
--  * Lua 5.1. io and lfs exist only on a de-sanitized server; without them the
--    war runs and is not saved. Every MOOSE call runs inside pcall so one bad
--    squadron or zone never stops the rest of the war from starting.

local LOG = "RetLab server campaign: "
local L = RETLAB_SERVER_LAYDOWN

local ATTACK_FLIGHT_LIMIT = 6
local SAVE_INTERVAL_S = 300
local ESCORTED = { STRIKE = true, BOMBING = true, BAI = true, CAS = true, CASENHANCED = true, SEAD = true }
local ATTACK = {
  STRIKE = true, BOMBING = true, BAI = true, CAS = true, CASENHANCED = true,
  SEAD = true, GROUNDATTACK = true, BOMBRUNWAY = true, INTERCEPT = true,
}
local CAP_ALT_FT, CAP_KT, CAP_LEG_NM, CAP_RADIUS_M = 25000, 350, 20, 18520
local TANKER_ALT_FT, TANKER_KT, TANKER_LEG_NM = 22000, 280, 30
local AWACS_ALT_FT, AWACS_KT, AWACS_LEG_NM = 30000, 320, 30
local FRONT_PRIORITY, REAR_PRIORITY = 10, 50

-- Everything the war knows at run time; RETLAB_SERVER for the F10 debugger.
local S = {
  chiefs = {},
  airwings = { blue = {}, red = {} },
  squadrons = {},
  opszones = {},
  bases = {},
  base_by_zone = {},
  owners = {},
  started = false,
}
RETLAB_SERVER = S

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

local function side_name(number)
  if number == coalition.side.BLUE then
    return "blue"
  elseif number == coalition.side.RED then
    return "red"
  end
  return "neutral"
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

---------------------------------------------------------------------------
-- Save file
---------------------------------------------------------------------------

local function save_path()
  if type(lfs) ~= "table" or type(io) ~= "table" or not L.save_name then
    return nil
  end
  local saves = lfs.writedir() .. "Missions/Saves"
  lfs.mkdir(saves)
  lfs.mkdir(saves .. "/RetLab Server")
  return saves .. "/RetLab Server/" .. L.save_name .. ".lua"
end

local function serialize(value, indent)
  indent = indent or ""
  local kind = type(value)
  if kind == "string" then
    return string.format("%q", value)
  elseif kind == "number" or kind == "boolean" then
    return tostring(value)
  elseif kind ~= "table" then
    return "nil"
  end
  local inner = indent .. "  "
  local parts = {}
  local keys = {}
  for k, _ in pairs(value) do
    table.insert(keys, k)
  end
  table.sort(keys, function(a, b)
    return tostring(a) < tostring(b)
  end)
  for _, k in ipairs(keys) do
    local key
    if type(k) == "number" then
      key = "[" .. k .. "]"
    else
      key = "[" .. string.format("%q", tostring(k)) .. "]"
    end
    table.insert(parts, inner .. key .. " = " .. serialize(value[k], inner))
  end
  if #parts == 0 then
    return "{}"
  end
  return "{\n" .. table.concat(parts, ",\n") .. "\n" .. indent .. "}"
end

local function read_save(path)
  local file = io.open(path, "r")
  if not file then
    return nil
  end
  local text = file:read("*a")
  file:close()
  local chunk = loadstring("return " .. text)
  if not chunk then
    log("save file unreadable, starting fresh: " .. path)
    return nil
  end
  setfenv(chunk, {})
  local ok, saved = pcall(chunk)
  if not ok or type(saved) ~= "table" then
    log("save file unreadable, starting fresh: " .. path)
    return nil
  end
  return saved
end

local function object_alive(name, is_static)
  if is_static then
    local obj = StaticObject.getByName(name)
    return obj ~= nil and obj:isExist()
  end
  local unit = Unit.getByName(name)
  return unit ~= nil and unit:isExist()
end

local function destroy_object(name, is_static)
  local obj
  if is_static then
    obj = StaticObject.getByName(name)
  else
    obj = Unit.getByName(name)
  end
  if obj ~= nil and obj:isExist() then
    obj:destroy()
  end
end

local function each_laydown_unit(fn)
  for _, base in ipairs(L.bases) do
    for _, group in ipairs(base.groups or {}) do
      for _, unit in ipairs(group.units or {}) do
        fn(unit, group.static)
      end
    end
  end
end

local function snapshot()
  local owners = {}
  for name, opszone in pairs(S.opszones) do
    owners[name] = side_name(opszone:GetOwner())
  end
  local squadrons = {}
  for name, entry in pairs(S.squadrons) do
    local assets = 0
    if entry.cohort then
      assets = entry.cohort:CountAssets()
    end
    squadrons[name] = { base = entry.base, assets = assets }
  end
  local dead = {}
  each_laydown_unit(function(unit, is_static)
    if not object_alive(unit, is_static) then
      table.insert(dead, unit)
    end
  end)
  return { save_name = L.save_name, owners = owners, squadrons = squadrons, dead = dead }
end

local function write_save()
  local path = save_path()
  if not path then
    return
  end
  local file = io.open(path, "w")
  if not file then
    log("cannot write the save file: " .. path)
    return
  end
  file:write(serialize(snapshot()))
  file:close()
end

local function restore_dead(saved)
  local statics = {}
  each_laydown_unit(function(unit, is_static)
    statics[unit] = is_static
  end)
  for _, unit in ipairs(saved.dead or {}) do
    try("remove " .. unit, function()
      destroy_object(unit, statics[unit])
    end)
  end
end

---------------------------------------------------------------------------
-- Legions
---------------------------------------------------------------------------

local function set_airbase_owner(base, side)
  if base.airbase then
    try("airbase owner " .. base.name, function()
      local airbase = Airbase.getByName(base.airbase)
      if airbase then
        airbase:setCoalition(side_number(side))
      end
    end)
  end
end

-- The warehouse static a side's air wing at this base hangs on. The laydown's own
-- for the base's first owner; a captured field gets one at its cleared depot spot.
local function warehouse_for(side, base_name)
  for _, wing in ipairs(L.airwings or {}) do
    if wing.base == base_name and wing.side == side then
      return wing.warehouse
    end
  end
  local spot = (L.depots or {})[base_name]
  local country = (L.countries or {})[side]
  if not spot or not country then
    return nil
  end
  local name = "Air Wing " .. base_name .. " " .. side
  if StaticObject.getByName(name) == nil then
    coalition.addStaticObject(country, {
      name = name,
      type = L.depot_type or "Container brown",
      category = "Fortifications",
      x = spot.x,
      y = spot.y,
      heading = 0,
      hidden = true,
    })
  end
  return name
end

local function airwing_at(side, base_name)
  local existing = S.airwings[side][base_name]
  if existing then
    return existing
  end
  local warehouse = warehouse_for(side, base_name)
  if not warehouse then
    log("no warehouse for " .. side .. " at " .. base_name)
    return nil
  end
  local airwing = AIRWING:New(warehouse, "Air Wing " .. base_name .. " " .. side)
  airwing:SetTakeoffHot()
  airwing:SetDespawnAfterLanding()
  S.chiefs[side]:AddAirwing(airwing)
  if S.started then
    airwing:__Start(1)
  end
  S.airwings[side][base_name] = airwing
  return airwing
end

local function add_payloads(airwing, spec)
  for _, payload in ipairs(spec.payloads) do
    airwing:NewPayload(payload.template, -1, mission_types(payload.missions), 80)
  end
end

local function build_squadron(side, spec, base_name, assets)
  local airwing = airwing_at(side, base_name)
  if not airwing then
    return
  end
  local squadron = SQUADRON:New(spec.template, assets, spec.name)
  squadron:SetGrouping(spec.grouping)
  squadron:AddMissionCapability(mission_types(spec.missions), 80)
  airwing:AddSquadron(squadron)
  add_payloads(airwing, spec)
  S.squadrons[spec.name] = { side = side, base = base_name, spec = spec, cohort = squadron }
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

local function distance(a, b)
  return math.sqrt((a.x - b.x) ^ 2 + (a.y - b.y) ^ 2)
end

-- Brady's pick: the capturing side's nearest squadron moves in with its jets left.
local function move_nearest_squadron(side, base)
  local best, best_d
  for _, entry in pairs(S.squadrons) do
    local home = S.bases[entry.base]
    if entry.side == side and entry.base ~= base.name and entry.spec.grouping == 2
        and home and S.owners[entry.base] == side
        and entry.cohort and entry.cohort:CountAssets() > 0 then
      local d = distance(home, base)
      if not best_d or d < best_d then
        best, best_d = entry, d
      end
    end
  end
  if not best then
    return
  end
  local new_wing = airwing_at(side, base.name)
  local old_wing = S.airwings[side][best.base]
  if not new_wing or not old_wing then
    return
  end
  add_payloads(new_wing, best.spec)
  old_wing:RelocateCohort(best.cohort, new_wing)
  log(best.spec.name .. " moves from " .. best.base .. " to " .. base.name)
  best.base = base.name
end

---------------------------------------------------------------------------
-- Chiefs
---------------------------------------------------------------------------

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
  local front = {}
  for _, link in ipairs(L.links or {}) do
    local a, b = link[1], link[2]
    if S.owners[a] ~= S.owners[b] then
      front[a] = true
      front[b] = true
    end
  end
  return front
end

local function build_chief(side, front)
  local agents = SET_GROUP:New():FilterCoalitions(side):FilterCategories({ "ground", "plane" }):FilterStart()
  local chief = CHIEF:New(side_number(side), agents, "RetLab " .. side)
  chief:SetStrategy(CHIEF.Strategy.TOTALWAR)
  chief:SetTacticalOverviewOff()

  for name, opszone in pairs(S.opszones) do
    try(side .. " zone " .. name, function()
      local occupied = chief:CreateResource(AUFTRAG.Type.CASENHANCED, 1, 1)
      chief:AddToResource(occupied, AUFTRAG.Type.ONGUARD, 1, 2)
      local empty = chief:CreateResource(AUFTRAG.Type.ONGUARD, 1, 1)
      local prio = front[name] and FRONT_PRIORITY or REAR_PRIORITY
      chief:AddStrategicZone(opszone, prio, nil, occupied, empty)
    end)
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

  function chief:OnAfterZoneCaptured(From, Event, To, OpsZone)
    local base = S.base_by_zone[OpsZone:GetName()]
    if not base then
      return
    end
    S.owners[base.name] = side
    log(side .. " captured " .. base.name)
    set_airbase_owner(base, side)
    if base.kind == "airfield" then
      try("move a squadron to " .. base.name, function()
        move_nearest_squadron(side, base)
      end)
    end
  end

  S.chiefs[side] = chief
  return chief
end

---------------------------------------------------------------------------
-- Start
---------------------------------------------------------------------------

local LABEL_ID_BASE = 913300

local function label_base(base)
  if not (trigger and trigger.action and trigger.action.textToAll) or not base.x then
    return
  end
  LABEL_ID_BASE = LABEL_ID_BASE + 1
  trigger.action.textToAll(-1, LABEL_ID_BASE, { x = base.x, y = 0, z = base.y },
    { 1, 1, 1, 1 }, { 0, 0, 0, 0.4 }, 14, true, base.name)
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

  local path = save_path()
  local saved = path and read_save(path) or nil
  if saved then
    log("restoring the war from " .. path)
    try("restore dead units", function()
      restore_dead(saved)
    end)
  elseif not path then
    log("no io/lfs (sanitized server): the war will not be saved")
  end
  local saved_owners = saved and saved.owners or {}
  local saved_squadrons = saved and saved.squadrons or {}

  for _, base in ipairs(L.bases) do
    S.bases[base.name] = base
    S.owners[base.name] = saved_owners[base.name] or base.side
    if S.owners[base.name] ~= base.side then
      set_airbase_owner(base, S.owners[base.name])
    end
    if base.zone then
      S.base_by_zone[base.zone] = base
      try("OPSZONE " .. base.zone, function()
        local zone = ZONE:FindByName(base.zone)
        if zone then
          local opszone = OPSZONE:New(zone, side_number(S.owners[base.name]))
          -- Map drawings, not MOOSE's debug F10 marker (Brady's call, first test).
          opszone:SetDrawZone(true)
          opszone:SetMarkZone(false)
          label_base(base)
          S.opszones[base.name] = opszone
        else
          log("zone missing: " .. base.zone)
        end
      end)
    end
  end

  local front = front_bases()
  for _, side in ipairs({ "blue", "red" }) do
    try(side .. " chief", function()
      build_chief(side, front)
    end)
  end

  for _, wing in ipairs(L.airwings or {}) do
    for _, spec in ipairs(wing.squadrons) do
      local was = saved_squadrons[spec.name]
      local base_name = was and was.base or wing.base
      local assets = was and was.assets or spec.groups
      if assets > 0 and S.owners[base_name] == wing.side and S.chiefs[wing.side] then
        try("squadron " .. spec.name, function()
          build_squadron(wing.side, spec, base_name, assets)
        end)
      end
    end
  end
  for _, brigade in ipairs(L.brigades or {}) do
    if S.owners[brigade.base] == brigade.side and S.chiefs[brigade.side] then
      try("brigade " .. brigade.base, function()
        build_brigade(S.chiefs[brigade.side], brigade)
      end)
    end
  end

  for _, chief in pairs(S.chiefs) do
    chief:__Start(1)
  end
  S.started = true

  if path then
    timer.scheduleFunction(function(_, time)
      try("save", write_save)
      return time + SAVE_INTERVAL_S
    end, nil, timer.getTime() + SAVE_INTERVAL_S)
    world.addEventHandler({
      onEvent = function(_, event)
        if event.id == world.event.S_EVENT_MISSION_END then
          try("save", write_save)
        end
      end,
    })
  end
  RETLAB_SERVER_CHIEFS = S.chiefs
  log("war started")
end

start()
