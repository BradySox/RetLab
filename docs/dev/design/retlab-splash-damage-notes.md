# Splash Damage — the RetLab build

Why `resources/plugins/splashdamage3/Splash_Damage_3.4.2_RetLab.lua` is pinned. Moved out of
`CLAUDE.md`'s PINNED block on 2026-10-08, which now carries only the rule; the text below is as
it stood there. The MIST shim it mentions was removed 2026-09-12; `getAGL` is still defined
nowhere, in upstream's MIST either.


**`resources/plugins/splashdamage3/Splash_Damage_3.4.2_RetLab.lua`** — RetLab's
buddy-tuned Splash Damage build (`overall_scaling=0.6`, `rocket_multiplier=0.8`,
`static_damage_boost=1`, shaped-charge rocket flags, `game_messages=true`). Do NOT overwrite
it from upstream. Settings are LOCKED by design: `plugin.json` has no `specificOptions` and
`sd3-config.lua` was removed. Don't reintroduce the config layer. (The *values* are an
upstream candidate — inventory item 21. **That carve is OVER: PR #880 was CLOSED 2026-08-06
on the DM's call — "it's a preference we use, not everyone else."** The tuning is a RetLab
preference, not a bug fix owed upstream, so it lives here permanently. This is a deliberate,
named exception to the everything-upstreamable policy; do not re-carve it without a fresh
call. The two genuine *bugs* found alongside it — see below — are a different matter.)
**Audited against upstream's `Splash_Damage_3.4.2_Standard_Retribution.lua` + the wiki's
Plugin-Options page 2026-08-06** — all 33 exposed options agree with our locked values (the
percent options map through upstream `sd3-config`'s `/100`: `overall_scaling` 60→0.6, rocket
80→0.8, dynamic blast 100→1), and the value drift is the documented tuning. Two
upstream-authored blocks are absent from our copy, both **deliberately dropped** by the
bake-in commit `6f3fc284b` (2026-06-11), which names them: **`shipRadarDamageEnable`**
(HARM → ship radar), dropped because it works by `obj:enableEmission(false)`, then held to be
a crash cause (that rule was lifted 2026-09-28; restoring the block is its own call) — and
**`oca_aircraft_damage_boost`** (3000×,
parked aircraft, "so OCA/Aircraft missions are viable"), **RESTORED 2026-08-06 on the DM's
call**. The two were one contiguous region of the same function, so the OCA half reads as
collateral to the crash-risk removal; restoring it costs OCA/Aircraft strikes nothing and
buys back the kill probability upstream added it for.
⚠️ **Upstream's own copy of the OCA block is broken and ours is not a verbatim copy**: it
calls `getAGL(obj)`, a helper defined **nowhere** — not in the script, `Moose.lua`, or the
MIST shim (grep the tree: zero definitions) — so it raises "attempt to call a nil value" for
every object past `cascade_damage_threshold`, inside the `world.searchObjects` `ifFound`
callback. The fork's port computes AGL inline (`getPoint().y - land.getHeight`) and only for
aircraft. Do NOT "resync" this block from upstream until they fix it.

---

---

## 2026-12-16 audit against the author's 3.4.7

The author (stevey666, github `stephenpostlethwaite/DCSSplashDamageScript`, file
`Splash_Damage_main.lua`) is at 3.4.7 (2026-07-29); upstream Retribution still ships 3.4.2.
No separate performance fork exists. Three changes were taken; the locked values were not touched.

- **Altitude gate** (author's 3.4.5): `track_pre_explosion_agl_gate` /
  `track_pre_explosion_agl_limit = 1000`. Before it, every tracked store ran two sphere
  searches every 0.1 s from release, about 700 for a bomb from 20,000 ft. Ours gates only the
  pre-explosion block; the author's `return`s from the whole loop body.
- **`isNapalm` was a global in `onWpnEvent`** (ours, upstream's and 3.4.7 alike). After the
  first Mk-77 it stayed true, so every later S_EVENT_SHOT went into `tracked_weapons` through
  the napalm branch: SAMs and air-to-air missiles past the missile filter, artillery past the
  100-shell cap. Now `local` per shot.
- **36 weapons** missing from our table were added from 3.4.7. Where our table already has
  the same warhead (Mk_84AIR, GBU_24E, KAB_500L/LG/S) the value is ours, not the author's.
  3.4.7 also changed existing values (Mk_84 400 with `Skip_larger_explosions`, FAB_500 274);
  those were left alone.

Not changed, on record: `ordnance_protection_radius = 800` (author default 20) is the
squadron's tuning. A store that lands while another tracked store is within 800 m skips its
splash, so in a ripple or an Arc Light carpet most bombs add none.

Tests: `tests/lua/test_splashdamage_runtime.py`. In-game row: B377.

## 2026-12-20: ship radar off on an anti-radiation hit

The DM asked for upstream's `shipRadarDamageEnable` behavior back, **always on** (no option,
like the rest of the locked build). Upstream's block could never have run: it sat inside
`blastWave`, where `weapon` is a type-name string, and called `weapon:getTypeName()`, an
`antiRadiationMissile` table and `event.target`, none of them defined there. So ours is a
rewrite, not a port: `onArmShipHit` runs on S_EVENT_HIT, and when the weapon is one of the
ARM entries in our table and the target's category is SHIP, it calls
`target:enableEmission(false)` and posts the BDA message. Ships carry no sensor attributes in
DCS, so the weapon type decides. Ground radars are left to Skynet and to plain blast damage.

Considered first, 2026-12-20: replacing Splash Damage with the DKS Blast server mod (v0.1.0,
an unsigned closed-source DLL that silences damaged radars and stops damaged vehicles). Not
taken: host-only install, two days old, and its default damage runs well above our tuning.
