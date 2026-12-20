-- Warsaw Pact GCI for red QRA (§1, setting opfor_qra_warsaw_pact_gci). Once
-- EASYGCICAP has launched a red alert jet on an intercept, MOOSE's REDGCI
-- (new in 2.10.0) flies it: radar off on the vectors, an approach from below,
-- weapons held until a nose-on or tail shot; two jets on one raid fly as a
-- REDGCI2v2 pair (pincer, high-low, trail). Docs: docs/dev/retlab-features.md §1.
--
-- Constraints a reader could undo by accident:
--  * Silent. REDGCI talks Russian through SRS on 251 and 125-129.5 MHz, with
--    subtitles and an on-screen fallback. RetLab cut its voice bots on
--    2026-12-06, so every call is dropped here, for every REDGCI in the mission.
--  * Ops keeps the books. EASYGCICAP still picks base, jets and raid size. The
--    leash, low fuel or a dead target end the AUFTRAG, which stops the
--    controller; a controller that ends first cancels the flight's mission, so
--    Ops flies it home and returns the jet to the squadron.
--  * REDGCIDISPATCHER is not used: standing CAP orbits and endless respawns.

intercept_redgci = intercept_redgci or {}

local PAIR_WAIT_S = 10     -- one raid's jets spawn together; wait this long to pair them
local WATCH_INTERVAL = 10  -- the REDGCI tick

local function log(msg)
    env.info("DCSRetribution|Intercept|RedGCI: " .. msg)
end

local function guarded(fn, ...)
    local ok, err = pcall(fn, ...)
    if not ok then
        env.error("DCSRetribution|Intercept|RedGCI: " .. tostring(err))
    end
end

local function after(seconds, fn)
    timer.scheduleFunction(function()
        guarded(fn)
    end, nil, timer.getTime() + seconds)
end

-- Silence every REDGCI. _InitSRS would build MSRS objects, _Transmit speaks
-- or prints, _TransmitPilot speaks the pilot's acknowledgements.
local function silence()
    local gci = REDGCI
    if gci == nil or gci._retlab_silenced then return end
    function gci:_InitSRS()
        self._msrs = nil
        self._srs_queue = nil
        self._pilot_msrs = nil
        self._pilot_queue = nil
    end
    function gci:_Transmit() end
    function gci:_TransmitPilot() end
    function gci:_ReturnChannelCall() end
    function gci:_SetupF10Menu() end
    gci._retlab_silenced = true
end

local function mission_target_name(mission)
    local ok, obj = pcall(function() return mission:GetObjective() end)
    if ok and obj and obj.GetName then
        return obj:GetName()
    end
    return nil
end

local function flight_alive(flight)
    local ok, alive = pcall(function() return flight:IsAlive() end)
    return ok and alive
end

-- True when Ops has taken this flight off the intercept: mission over, the
-- flight's part of it done or cancelled, or the flight already going home.
local function ops_released(flight, mission)
    if mission:IsOver() then return true end
    if not flight_alive(flight) then return true end
    local ok, returning = pcall(function() return flight:IsReturning() end)
    if ok and returning then return true end
    local ok2, status = pcall(function() return mission:GetGroupStatus(flight) end)
    return ok2 and (status == "done" or status == "cancelled")
end

local handovers = {}
local watching = false

local function watch()
    local still = {}
    for _, h in ipairs(handovers) do
        local running = 0
        for i, flight in ipairs(h.flights) do
            local sub = h.subs[i]
            if sub and sub:Is("Running") then
                if ops_released(flight, h.mission) then
                    sub:Stop()
                else
                    running = running + 1
                end
            elseif sub and not h.handed_back[i] then
                -- The controller ended on its own (splash, escape, bingo, abort).
                h.handed_back[i] = true
                if not ops_released(flight, h.mission) then
                    flight:MissionCancel(h.mission)
                end
            end
        end
        if running > 0 then
            still[#still + 1] = h
        elseif h.ctrl ~= h.subs[1] and h.ctrl:Is("Running") then
            h.ctrl:Stop()
        end
    end
    handovers = still
    if #handovers > 0 then
        after(WATCH_INTERVAL, watch)
    else
        watching = false
    end
end

local function start_watch()
    if watching then return end
    watching = true
    after(WATCH_INTERVAL, watch)
end

-- Hand one, or a pair of, Ops flights on the same intercept to REDGCI.
local function hand_over(flights, mission, base_name)
    local target = mission_target_name(mission)
    if not target then
        log("no target group on " .. tostring(mission.name) .. "; Ops flies it")
        return
    end
    local h = { flights = flights, mission = mission, subs = {}, handed_back = {} }
    if #flights == 2 then
        local ctrl = REDGCI2v2:New(flights[1]:GetName(), flights[2]:GetName(),
                                   target, nil, flights[1]:GetName(), coalition.side.RED)
        ctrl:SetAIMode(true, base_name)
        ctrl:Start()
        h.ctrl = ctrl
        h.subs = { ctrl._gci1, ctrl._gci2 }
    else
        local ctrl = REDGCI:New(flights[1]:GetName(), target, flights[1]:GetName(),
                                coalition.side.RED)
        ctrl:SetAIMode(true, base_name)
        ctrl:Start()
        h.ctrl = ctrl
        h.subs = { ctrl }
    end
    log(string.format("%d jet(s) from %s on %s", #flights, base_name, target))
    handovers[#handovers + 1] = h
    start_watch()
end

local function dispatch(entry)
    local live = {}
    for _, flight in ipairs(entry.flights) do
        if flight_alive(flight) and not ops_released(flight, entry.mission) then
            live[#live + 1] = flight
        end
    end
    local i = 1
    while i <= #live do
        local group = { live[i] }
        if live[i + 1] then group[2] = live[i + 1] end
        hand_over(group, entry.mission, entry.base_name)
        i = i + 2
    end
end

local pending = {}

-- Called for every flight an airwing sends out. Only intercepts are taken.
local function on_flight_on_mission(flight, mission, base_name)
    if mission == nil or mission.type ~= AUFTRAG.Type.INTERCEPT then return end
    local entry = pending[mission]
    if entry then
        entry.flights[#entry.flights + 1] = flight
        return
    end
    entry = { flights = { flight }, mission = mission, base_name = base_name }
    pending[mission] = entry
    after(PAIR_WAIT_S, function()
        pending[mission] = nil
        dispatch(entry)
    end)
end

-- Attach to one red airwing. A no-op if the bundle has no REDGCI.
function intercept_redgci.attach(wing, base_name)
    if REDGCI == nil or REDGCI2v2 == nil then
        env.error("DCSRetribution|Intercept|RedGCI: Moose.lua has no REDGCI; "
                  .. base_name .. " flies plain intercepts")
        return false
    end
    silence()
    local previous = wing.OnAfterFlightOnMission
    function wing:OnAfterFlightOnMission(From, Event, To, FlightGroup, Mission)
        if previous then previous(self, From, Event, To, FlightGroup, Mission) end
        guarded(on_flight_on_mission, FlightGroup, Mission, base_name)
    end
    return true
end
