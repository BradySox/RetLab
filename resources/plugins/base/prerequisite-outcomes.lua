-- §137 flight prerequisites: decide when a prerequisite flight has failed, and
-- when a Fighter Sweep has succeeded. A SEAD or DEAD success is a plain mission
-- trigger on its target's tracking radars, so a kill by anyone counts.
-- Adapted from juanjux/dcs-escalation resources/plugins/base/flight-outcomes.lua
-- (#767, #777, #802; LGPL-3.0), without his IMAC and Realistic CAS hooks.
-- Design note: docs/dev/design/retlab-flight-prerequisites-notes.md.
-- Sets flag "prerequisite-outcome-<flight id>" to 1 (success) or 2 (failure).
RetLabPrerequisites = {}
do
    local flights, byUnit = {}, {}

    -- true for a store that hits the ground, false for air-to-air, nil unknown.
    local function isGroundWeapon(desc)
        local categories = Weapon and Weapon.Category
        local missiles = Weapon and Weapon.MissileCategory
        if missiles and desc.missileCategory ~= nil then
            return desc.missileCategory ~= missiles.AAM and desc.missileCategory ~= missiles.SAM
        end
        if categories and desc.category ~= nil and desc.category ~= categories.MISSILE then
            return desc.category == categories.BOMB or desc.category == categories.ROCKET
        end
        return nil
    end

    local function hasWorkRemaining(unit)
        if not unit:inAir() then return true end
        local inventory = unit:getAmmo()
        if not inventory then return true end
        for _, store in ipairs(inventory) do
            -- An unknown store is not proof of Winchester.
            if store.count > 0 and isGroundWeapon(store.desc or {}) ~= false then
                return true
            end
        end
        return false
    end

    local handler = {}
    function handler:onEvent(event)
        local events = world.event
        local shot = event.id == events.S_EVENT_SHOT
        local finished = event.id == events.S_EVENT_LAND or event.id == events.S_EVENT_DEAD
            or event.id == events.S_EVENT_CRASH or event.id == events.S_EVENT_UNIT_LOST
            or event.id == events.S_EVENT_AI_ABORT_MISSION
        local lostPilot = event.id == events.S_EVENT_EJECTION or event.id == events.S_EVENT_PILOT_DEAD
        if not shot and not finished and not lostPilot then return end
        local actor = event.initiator
        if not actor or not actor.getName then return end
        local ok, name = pcall(actor.getName, actor)
        local flight = ok and byUnit[name]
        if not flight then return end
        flight.seen[name] = true
        if shot and event.weapon then
            local okDesc, desc = pcall(event.weapon.getDesc, event.weapon)
            if okDesc and desc then
                if flight.sweep then
                    if Weapon.MissileCategory and desc.missileCategory == Weapon.MissileCategory.AAM then
                        table.insert(flight.pending, event.weapon)
                    end
                elseif isGroundWeapon(desc) ~= false then
                    table.insert(flight.pending, event.weapon)
                end
            end
        elseif flight.sweep and (finished or lostPilot) then
            if flight.finished[name] == "lost" or flight.finished[name] == "landed" then return end
            if event.id == events.S_EVENT_LAND then
                flight.finished[name] = "landed"
            elseif event.id == events.S_EVENT_AI_ABORT_MISSION then
                flight.finished[name] = "returning"
            else
                flight.finished[name] = "lost"
            end
        elseif finished then
            flight.finished[name] = true
        end
    end

    -- A weapon still in the air may yet kill the radar.
    local function pending(flight)
        for i = #flight.pending, 1, -1 do
            local weapon = flight.pending[i]
            local ok, exists = pcall(weapon.isExist, weapon)
            if ok and exists then return true end
            table.remove(flight.pending, i)
        end
        return false
    end

    local function ended(flight, key)
        if pending(flight) then return false end
        if trigger.misc.getUserFlag("prerequisite-return-" .. key) == 1 then
            return true
        end
        local active = false
        for _, name in ipairs(flight.members) do
            if not flight.finished[name] then
                local unit = Unit.getByName(name)
                if unit and unit:isExist() and unit:isActive() then
                    flight.seen[name] = true
                    if hasWorkRemaining(unit) then active = true end
                elseif not flight.seen[name] then
                    -- Not spawned yet (late activation or a delayed start).
                    active = true
                end
            end
        end
        return not active
    end

    local function distanceSquared(zone, point)
        local dx, dz = zone.x2 - zone.x1, zone.z2 - zone.z1
        local x, z = point.x - zone.x1, point.z - zone.z1
        local length = dx * dx + dz * dz
        local t = length > 0 and math.max(0, math.min(1, (x * dx + z * dz) / length)) or 0
        return (x - t * dx)^2 + (z - t * dz)^2
    end

    -- Live enemy fighters in the box, whether or not anyone has seen them.
    local function clear(zone)
        for _, group in pairs(coalition.getGroups(zone.enemy, Group.Category.AIRPLANE)) do
            if group:isExist() then
                for _, unit in pairs(group:getUnits()) do
                    if unit:isExist() and unit:isActive() and unit:inAir() and unit:getLife() > 0
                        and distanceSquared(zone, unit:getPoint()) <= zone.radius^2 then
                        local a = unit:getDesc().attributes
                        if a.Fighters or a.Interceptors or a["Multirole fighters"] then return false end
                    end
                end
            end
        end
        return true
    end

    local function sweepResult(flight, key)
        local zone = flight.sweep
        local flag = trigger.misc.getUserFlag
        local complete = flag("sweep-end-" .. key) == 1
        local returning = flag("prerequisite-return-" .. key) == 1
        local survivor, working, unseen = false, false, false
        for _, name in ipairs(flight.members) do
            local status = flight.finished[name]
            local unit = Unit.getByName(name)
            if status == "landed" then
                survivor = true
            elseif status ~= "lost" and unit and unit:isExist() and unit:isActive() then
                flight.seen[name] = true
                if unit:getLife() > 0 then
                    survivor = true
                    if not status then working = true end
                    -- A player's route runs no waypoint actions: watch the jet.
                    if zone.manual and unit:inAir() then
                        local p = unit:getPoint()
                        local near = (3 * 1852)^2
                        if distanceSquared(zone, p) <= near then flight.visited = true end
                        if (p.x - zone.x2)^2 + (p.z - zone.z2)^2 <= near then
                            flight.reachedEnd = true
                        end
                    end
                end
            elseif not flight.seen[name] then
                unseen = true
            end
        end
        if unseen and not next(flight.seen) then return nil end
        if not survivor then return 2 end
        complete = complete or flight.reachedEnd
        if not complete and working and not returning then return nil end
        if not complete and not flight.visited and flag("sweep-start-" .. key) ~= 1 then
            return 2
        end
        if pending(flight) then return nil end
        return clear(zone) and 1 or 2
    end

    local function tick(_, now)
        for key, flight in pairs(flights) do
            local outcome = "prerequisite-outcome-" .. key
            if trigger.misc.getUserFlag(outcome) == 0 then
                if flight.sweep then
                    local ok, value = pcall(sweepResult, flight, key)
                    if ok then
                        flight.errors = 0
                        if value then trigger.action.setUserFlag(outcome, value) end
                    else
                        -- A stale DCS handle must never certify a clear box.
                        flight.errors = (flight.errors or 0) + 1
                        if flight.errors == 3 then
                            env.warning("RetLab prerequisites: sweep outcome unavailable for "
                                .. key .. ": " .. tostring(value))
                            trigger.action.setUserFlag(outcome, 2)
                        end
                    end
                elseif ended(flight, key) then
                    -- One tick's grace lets the radar-death trigger see the same impact.
                    if flight.ending then trigger.action.setUserFlag(outcome, 2) end
                    flight.ending = true
                else
                    flight.ending = false
                end
            end
            if trigger.misc.getUserFlag(outcome) ~= 0 then
                for _, name in ipairs(flight.members) do byUnit[name] = nil end
                flights[key] = nil
            end
        end
        if next(flights) then return now + 3 end
        world.removeEventHandler(handler)
        return nil
    end

    function RetLabPrerequisites.start(config, sweeps)
        for key, names in pairs(config) do
            local flight = {members = names, pending = {}, seen = {}, finished = {}}
            flight.sweep = sweeps and sweeps[key]
            flights[key] = flight
            for _, name in ipairs(names) do byUnit[name] = flight end
        end
        world.addEventHandler(handler)
        timer.scheduleFunction(tick, nil, timer.getTime() + 1)
    end
end
