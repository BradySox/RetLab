-- One list of the ground and ship groups a jammer is holding at WEAPON HOLD.
--
-- DCS keeps one rules-of-engagement state per group, so with two jammers on a site the
-- first to finish would free it for both. Each jammer holds under its own name and the
-- group goes back to OPEN FIRE when the last hold ends. Used by the C-130J and by the
-- Growler and Prowler (docs/dev/retlab-features.md, sections 2 and 141).
--
-- ROE only. Alarm state and emissions belong to the IADS engine. Skynet writes
-- WEAPON FREE when it takes a site live, so a running hold is written again every tick.

SamHold = SamHold or {}

local TICK_SEC = 2
local held = {} -- [group name] = { group = Group, owners = { [owner] = until } }
local ticking = false

local function set_roe(group, value)
    pcall(function()
        group:getController():setOption(
            AI.Option.Ground.id.ROE,
            AI.Option.Ground.val.ROE[value]
        )
    end)
end

local function exists(group)
    local ok, alive = pcall(function()
        return group:isExist()
    end)
    return ok and alive
end

-- Drops expired holds; frees the group when none is left. True while still held.
local function settle(name, now)
    local entry = held[name]
    if entry == nil then
        return false
    end
    if not exists(entry.group) then
        held[name] = nil
        return false
    end
    local running = false
    for owner, until_time in pairs(entry.owners) do
        if until_time <= now then
            entry.owners[owner] = nil
        else
            running = true
        end
    end
    if not running then
        held[name] = nil
        set_roe(entry.group, "OPEN_FIRE")
    end
    return running
end

local function tick(_, now)
    local any = false
    for name, entry in pairs(held) do
        if settle(name, now) then
            any = true
            set_roe(entry.group, "WEAPON_HOLD")
        end
    end
    ticking = any
    if any then
        return now + TICK_SEC
    end
    return nil
end

-- Holds a group's fire until `until_time`, or until released when it is nil.
function SamHold.hold(group, owner, until_time)
    if group == nil or not exists(group) then
        return false
    end
    local name = group:getName()
    held[name] = held[name] or { owners = {} }
    held[name].group = group
    held[name].owners[owner] = until_time or math.huge
    set_roe(group, "WEAPON_HOLD")
    if until_time then
        timer.scheduleFunction(function(_, now)
            settle(name, now)
            return nil
        end, nil, until_time)
    end
    if not ticking then
        ticking = true
        timer.scheduleFunction(tick, nil, timer.getTime() + TICK_SEC)
    end
    return true
end

function SamHold.release(group, owner)
    if group == nil or not exists(group) then
        return
    end
    local name = group:getName()
    local entry = held[name]
    if entry == nil then
        return
    end
    entry.owners[owner] = nil
    settle(name, timer.getTime())
end
