"""Find published docs that still describe a removed feature.

``CLAUDE.md`` step 7: when a feature's RULE changes, the feature's own doc faces are
not enough -- every *other* note that merely mentions it is now wrong too, and those
are what get missed. The 2026-08-18 §3 rework updated 16 files and left 8 stale
claims, two of them on the published wiki. The 2026-08-07 CSAR replacement updated
the design note and left **five** published pages briefing a package that no longer
existed, including a sidebar-linked wiki page written in the present tense.

That step is a manual grep nobody runs. This makes it a command.

Scope is the **published** surface only -- ``README.md``, ``docs/wiki/`` and the
release-notes body inside ``.github/workflows/retlab-latest.yml``. Design notes
under ``docs/dev/`` are deliberately excluded: they are a historical record and
are *expected* to describe dead features.

A file whose opening carries a removal banner (see ``BANNERS``) is exempt, so a
page deliberately kept as a historical record does not trip the audit. No such
page exists right now -- the 2026-08-20 trim deleted both of them, on the view
that a published wiki should not carry tombstones at all.

    python tools/audit_stale_docs.py            # report; exit 1 if anything is found
    python tools/audit_stale_docs.py --quiet    # exit status only, for a CI gate

Exit 1 means a published doc is stale. Exit 2 means a row in the table below is
itself broken and has been checking nothing.

**Adding a feature when you remove one.** Append a :class:`Removed` row carrying the
terms that only make sense if the feature is *live*. Prefer a distinctive setting
name, class name or role name over a generic English word -- a broad pattern buries
the real hit in false positives, which is how the rule stopped being run by hand.
The first draft matched a bare "suspected activity" for §79 and flagged the COMINT
and COIN circles, which are both still real. Anything the audit should tolerate goes
in ``allow``: a substring that, when present on the matched line, means the mention
is a correct statement that the feature is gone.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

REPO = Path(__file__).resolve().parent.parent

#: The published surface. Design notes are excluded on purpose -- see the module docstring.
#:
#: The release workflow is here because its notes body IS a published page -- the one
#: README's download link lands on -- and it drifted furthest: the 2026-09-17 rebrand
#: renamed it and left five removed features still advertised there, three of which
#: this table already carried rows for and had never been pointed at.
ROOTS = (
    "README.md",
    "docs/wiki",
    ".github/workflows/retlab-latest.yml",
)

#: A file opening with one of these is a deliberate historical record, not a defect.
BANNERS = ("⛔ REMOVED", "historical record only", "SUPERSEDED")

#: How much of a file to scan for a banner.
BANNER_WINDOW = 1200

#: Words that mean the surrounding prose is *reporting* a removal rather than
#: describing a live feature. Applied to every entry on top of its own ``allow``.
#:
#: Matched against the whole paragraph, never the single line: markdown wraps at
#: about 95 characters, so "the old X package no longer exists" routinely puts the
#: name and the disclaimer on different lines. Line-scoped matching flagged eleven
#: correctly-written pages on the first run.
REMOVAL_WORDS = (
    "removed",
    "Removed",
    "retired",
    "Retired",
    "reverted",
    "deleted",
    "no longer",
    "is gone",
    "are gone",
    "went with",
    "replaced",
    "supersede",
    "Supersede",
    "historical",
    "was an option",
    "does not exist",
    "never restore",
    "removal",
    "not shipped",
    "unsupported",
    "moot in this fork",
)


@dataclass(frozen=True)
class Removed:
    """One removed feature and the words that imply it is still live."""

    what: str
    when: str
    pattern: str
    #: Substrings that make a match a correct "it was removed" statement.
    allow: tuple[str, ...] = ()
    #: Only ``allow`` excuses a match, never REMOVAL_WORDS. For a reversal, where
    #: "retired" is itself the stale claim: MIST came back on 2026-09-12.
    strict: bool = False

    @property
    def allowed(self) -> tuple[str, ...]:
        return self.allow if self.strict else REMOVAL_WORDS + self.allow


REMOVED: tuple[Removed, ...] = (
    Removed(
        # The MOOSE MANTIS IADS bridge and the MIST shim, 2026-06 to 2026-09-12.
        # Skynet and upstream's MIST are back; a page that says MANTIS is the
        # engine, or that Skynet was removed, is wrong.
        "the MANTIS IADS bridge and the MIST shim",
        "2026-09-12",
        r"\bmantisiads\b|IADS-Engine-MANTIS|mist_moose_shim|MANTIS (is|as) the (sole |only )?(IADS )?engine"
        r"|Skynet was removed|Skynet is removed|MANTIS IADS engine|the MANTIS IADS|runs the \*\*MANTIS\*\*",
        allow=(
            "removed",
            "Removed:",
            "no longer",
            "historical",
            "2026-06",
            "went with",
        ),
    ),
    Removed(
        # S49. Deliberately NOT a bare "shoot and scoot": Skynet's mobile-SAM
        # options displace SAMs, and two live wiki pages say so in those words.
        # Only theatre-missile / SCUD / PLARF phrasing belongs here.
        "mobile missile relocation, the SCUD hunt (S49)",
        "2026-08-29",
        r"mobile_missile_relocation|\bmobilemissiles\b"
        r"|(SCUD|PLARF|theat(er|re)[ -]missile)[^.]{0,60}(shoot and scoot|relocate)"
        r"|mobile[- ]missile[^.]{0,40}(scoot|hunt|relocat)"
        r"|launchers relocate|relocate mid-mission",
        allow=("removed", "Removed:", "no longer", "historical"),
    ),
    Removed(
        # The ROLE came back 2026-09-11 as S99 -- a flight plan, a yaml task and a
        # callsign, nothing else -- so a bare "Sandy" on a published page is now
        # correct and must not be flagged. What stays removed is the S15 machinery:
        # the flight type, its plugin settings, and the surrounding rescue
        # vocabulary that only ever described it. Do not re-add a bare Sandy here.
        "the SCAR flight type and the S15 rescue machinery",
        "2026-08-07",
        r"FlightType\.SCAR|Jolly Green|auto_combat_sar|snatch party"
        r"|combat_sar_surge|combat_sar_persistent"
        r"|Sandy[^.]{0,60}(scenario|auto-plann?ed|SCAR plugin)",
        allow=("removed", "no longer exists", "historical"),
    ),
    Removed(
        # S36. Not a bare "harassment": the word stays common in the docs.
        "airbase harassment and the artillery mode (S36)",
        "2026-09-16",
        r"vietnam_airbase_harassment|artillery_base_harassment"
        r"|artillery_harassment_reach_km|airbaseHarassment|airbase[ -]harassment"
        r"|standoff harassment|rocket/mortar siege|Vietnam Ops & standoff",
        allow=("removed", "no longer", "historical", "dropped"),
    ),
    Removed(
        "the fork's own Combat SAR (S21), replaced by upstream #929",
        "2026-08-07",
        r"FlightType\.COMBAT_SAR|\bcombatsar\b|HC-130|survivor ledger"
        r"|pow_recovery|\bLARS\b",
        allow=("removed", "no longer exists", "historical", "replaced"),
    ),
    Removed(
        # Each of these slipped past the first version of this table during the
        # 2026-08-20 wiki trim, and each was live on a published page:
        #  - bare "SCAR" as a task you can frag (the pattern above needs Sandy or
        #    FlightType.SCAR, and three pages just wrote SCAR in a task list);
        #  - "scout"/"not scouted" as the reveal rule, and the UI label it quotes
        #    is now "not engaged";
        #  - "Front-line navmesh" (the reverted S6 pattern says "FLOT navmesh");
        #  - "resolve regenerates" for the removed will economy.
        "phrasings that outlived their feature",
        "various",
        r"\*\*SCAR\*\*|`SCAR`|SCAR (task|flight|hunt|moving-target)"
        r"|not scouted|until (you )?scout|scout or attack|unscouted"
        r"|[Ff]ront-line navmesh|resolve regenerat|Regime Resolve",
        allow=("removed", "retired", "no longer", "is gone", "historical"),
    ),
    Removed(
        # S72's two phase tiers and the plugin that swapped them. The setting
        # names are the distinctive terms; "deckdecor" catches the plugin, and
        # "struck below" catches the behaviour described without either name.
        "the S72 launch- and recovery-phase deck dressing tiers",
        "2026-08-20",
        r"carrier_deck_decorations_aircraft|carrier_deck_decorations_recovery"
        r"|\bdeckdecor\b|struck below before recovery|round-down E-2",
        allow=("removed", "Removed:", "no longer", "historical"),
    ),
    Removed(
        "campaign phases, ROE zones and target release (S40)",
        "2026-07-21",
        r"restricted_zones:|free_fire_zones:|campaign_phase|free-fire zone|ROE zone"
        r"|campaign phases",
        allow=("removed", "Removed:", "no longer"),
    ),
    Removed(
        "the political-will economy and the war economy (S48, S53, S54)",
        "2026-07-21",
        r"[Pp]olitical [Ww]ill|Regime Resolve|war economy|munitions availability"
        r"|\bmandate\b|will profile"
        r"|commitment ceiling",
        allow=("removed", "Removed:", "no longer"),
    ),
    Removed(
        "Red Intent adaptive posture (S55)",
        "2026-07-21",
        r"[Rr]ed [Ii]ntent|red_intent|plays with intent",
        allow=("removed", "no longer"),
    ),
    Removed(
        # NOT a bare "suspected activity": COMINT and COIN both still draw real ones.
        "decoy suspected-activity zones (S79)",
        "2026-08-18",
        r"decoy[- ]?(suspected|activity)|fake (activity|suspected)",
        allow=("removed", "no longer"),
    ),
    Removed(
        "the living-battlespace voice net (S89's second layer)",
        "2026-08-18",
        r"voice net|voicenet",
        allow=("removed", "no longer"),
    ),
    Removed(
        "The Wing Grows (S82)",
        "2026-08-16",
        # Title case only: "cap how large the wing grows" is ordinary English.
        r"The Wing Grows|wing_growth|scheduled squadron arrival",
        allow=("removed", "no longer"),
    ),
    Removed(
        "old-stock loadout attrition (S84)",
        "2026-08-06",
        r"old-stock|loadout attrition|weapon_attrition",
        allow=("removed", "no longer"),
    ),
    Removed(
        "route-aware fuel-tank planning (S46, fuel-first)",
        "2026-08-09",
        r"fuel-first|route-aware fuel|fuel_first",
        allow=("reverted", "removed", "no longer"),
    ),
    Removed(
        "the reverted air-defence planner geometry (S6)",
        "2026-08-09",
        r"forward CAP line|threat-weighted volume|forward-middle layer|FLOT navmesh",
        allow=("reverted", "removed", "are all gone", "no longer"),
    ),
    Removed(
        "the recon-to-BDA bridge and scout-to-reveal (S3)",
        "2026-08-18",
        r"alive_at_last_recon|sync_confirmed_status|until scouted|BDA lag"
        r"|confirmed BDA|banks what|post-strike BDA|TARPS overflight (identifies|reveals)"
        r"|recon has (actually )?found",
        allow=("removed", "no longer", "does not"),
    ),
    Removed(
        "the per-base backstop EWR (S1) and the generic ewrj jammer (S2)",
        "n/a -- never restore",
        r"backstop EWR|\bewrj\b",
        allow=("retired", "removed", "is gone", "no longer", "upersede"),
    ),
    Removed(
        # MIST stopped loading 2026-11-12 (CTLD on Ops.CTLD, Skynet on its own compat
        # file). A page that still says the base plugin loads upstream's MIST is stale.
        "MIST in the mission (removed 2026-11-12)",
        "2026-11-12",
        r"MIST is upstream's|mist_4_5_126\.lua|mist_moose_shim|loads upstream's MIST",
        allow=("removed", "no longer", "is not loaded"),
    ),
    Removed(
        # CTLD now runs on MOOSE's Ops.CTLD; the old script's F10 call and file are gone.
        "the CTLD script (CTLD.lua) and its Unload / Extract Troops call",
        "2026-11-12",
        r"Unload / Extract Troops|\bCTLD\.lua\b|JTACAutoLase",
        allow=("removed", "replaced", "no longer"),
    ),
    Removed(
        "Pretense",
        "n/a -- ripped out",
        r"[Pp]retense",
        allow=("removed", "no longer"),
    ),
    Removed(
        "the blank-start campaign maker and drop-spawn placement (S20)",
        "2026-08-02",
        r"blank-start|blank canvas|campaign maker|drop-spawn",
        allow=("removed", "no longer"),
    ),
    Removed(
        "the SOF capture economy",
        "2026-07-01",
        r"SOF Insert|SOF capture|capture economy",
        allow=("removed", "retired", "no longer"),
    ),
    Removed(
        # Found by the docs/campaigns collapse: the repo copy of the Red Tide
        # handbook still briefed reading the SITREP off the kneeboard COVER page
        # while the wiki copy had been fixed. Neither was in this table.
        "the retired kneeboard decks (S25, S30, S31)",
        "2026-07-05 / 2026-07-13",
        r"kneeboard cover page|cover page of the kneeboard|Brief Sheet"
        r"|compact (3|three)[- ]?(to[- ])?4?[- ]?page",
        allow=("retired", "removed", "no longer", "folds into"),
    ),
    Removed(
        # The §12 removal wrote its own doc faces and left this table alone, which
        # is the exact miss CLAUDE.md step 7 exists to catch. Terms are the names
        # that only exist if a capture is still banked somewhere.
        "the recon engine: the recon/airecon plugins and the capture ledger (S12)",
        "2026-08-20",
        r"tars_recon_captures|\bairecon\b|aireconluadata|reconluadata"
        r"|parse_tars_captures|tars_reconned_tgos|confirmed BDA"
        r"|recon plugin",
        allow=("removed", "no longer", "went with", "historical"),
    ),
    Removed(
        "the S49 coastal shoot-and-scoot opt-in",
        "2026-08-21",
        r"coastal_missile_relocation|coastal(-| )missile hunt"
        r"|[Cc]oastal anti-ship sites relocate",
        allow=("removed", "no longer", "proven"),
    ),
    Removed(
        # S70. Not a bare "COMINT" alone -- it is also an English word for the
        # discipline, and a campaign brief may use it historically.
        "COMINT collection and the red comms net (S70)",
        "2026-09-07",
        r"comint_collection|red_comms_net|red_net_max_stations|\brednet\b"
        r"|COMINT block|tasking leak|DF-able|enemy radio net|red comms net",
        allow=("removed", "no longer", "historical", "abandoned"),
    ),
    Removed(
        # S89. All five slices. The bare words "pre-roll" and "residue" are too
        # common to match on their own.
        "the living battlespace (S89)",
        "2026-09-07",
        r"living_battlespace|\breactivered\b|reactive red|living battlespace"
        r"|recovery residue|follow-on waves|pre-roll (ceiling|briefing)",
        allow=("removed", "no longer", "historical", "abandoned"),
    ),
    Removed(
        # S51. Not a bare "jamming": S77 escort jamming, S86 GPS jamming and the
        # C-130 EW platform are all live and all use the word.
        "enemy comms jamming (S51)",
        "2026-09-07",
        r"enemy_comms_jamming|JAM BACKUP|commsjam|comms[ -]jam"
        r"|steps? on (your|the briefed) radios",
        allow=("removed", "no longer", "historical", "abandoned"),
    ),
    Removed(
        # S57. A bare "minefield" is too broad -- the COIN IED note uses the word to
        # say what an IED ratline is NOT, and that sentence is still correct.
        "air-droppable minefields (S57)",
        "2026-09-07",
        r"air_droppable_minefields|auto_plan_minefields|Aerial Minefield"
        r"|minefields_state|\bminefields\b plugin|mining sortie",
        allow=("removed", "no longer", "historical", "abandoned"),
    ),
    Removed(
        # S73, with the user UnitPayloads folder. A bare "Save Payload" is upstream's
        # wording in mirrored pages, so only the RetLab button labels are listed.
        "the per-task default loadout and saved payloads (S73)",
        "2026-10-17",
        r"Set as default for &lt;task&gt;|Set as default for <task>|Save Payload / Create Backup",
        allow=("removed", "no longer", "historical", "not read"),
    ),
    Removed(
        # S59. The setting label and plugin id are unique to the feature.
        "ground AI sleep (S59)",
        "2026-09-23",
        r"perf_ground_ai_sleep|perf_aaa_site_sleep|`aisleep`|\bAISLEEP\b"
        r"|Distant ground AI sleeps|Ground AI sleep\*\*|Ground AI sleep \*\(fork",
    ),
    Removed(
        "Flight Control ATC (S13)",
        "2026-06-26",
        r"Flight Control ATC|`flightcontrol`",
        allow=("retired", "removed", "no longer"),
    ),
    Removed(
        # S64's deck cap. Not a bare "16 parking": the Supercarrier guide's spot count
        # is still a true fact about the boat.
        "carrier deck cap (S64)",
        "2026-09-18",
        r"CARRIER_DECK_SPAWN_SPOTS|deck fills to its 16|rest start airborne",
        allow=("removed", "no longer", "historical"),
    ),
    Removed(
        "Tomcat deck spawn delay (S64)",
        "2026-09-18",
        r"deck_placement_delay|spawn a second behind",
        allow=("removed", "no longer", "historical"),
    ),
    Removed(
        # S96's awards. Ranks are live and share pilot_career.yaml, so neither a
        # bare "rank" nor the file name belongs here. "Mud Mover" and "Ace" are
        # ordinary aviation words and stay out too.
        "pilot career awards (S96)",
        "2026-09-22",
        r"[Rr]anks? and awards|\bawards_held\b|\bupdate_awards\b|\baward_lines\b"
        r"|First Sortie|Silk Letdown|Century Pin|Award: ",
        allow=("removed", "no longer", "historical"),
    ),
    Removed(
        "SAM guidance-radar redundancy (S60)",
        "2026-09-29",
        r"two guidance radars|two track radars per site|guidance-radar redundancy",
        allow=("removed", "no longer", "historical"),
    ),
    Removed(
        "eight tuning settings folded into constants",
        "2026-09-23",
        r"gps_jamming_default_reach_nm|gps_jamming_miss_radius_m"
        r"|qra_gci_max_radius_nm|qra_defense_depth_nm"
        r"|qra_engagement_range_nm|max_carrier_simultaneous_barcaps"
        r"|max_simultaneous_recovery_tankers"
        r"|target_recon_extra_threat_search_nmi",
    ),
    Removed(
        # The cockpit and F10 "tanker box" (the outline drawn around a tanker's
        # racetrack) is live; only the four-corner ROUTE is gone.
        "the four-corner tanker box route",
        "2026-10-09",
        r"30 x 15 NM box|40 x 20 NM box|four-point box|four-corner box|BOX END"
        r"|Fly a box|flies (a|the|its) box",
        allow=("removed", "no longer", "historical"),
    ),
    Removed(
        # S50's ambush half. Not a bare "ambush": the Vietnam GCI ambush posture,
        # the TIC Ambush stance and "ambush alley" are all live.
        "the friendly convoy ambush (S50)",
        "2026-10-11",
        r"convoy_ambush|convoy[- ]ambush|hide ambush teams|ambush teams?"
        r"|Friendly convoy ambushes|map_hidden",
        allow=("removed", "Removed", "no longer", "historical"),
    ),
    Removed(
        "SP Pilot Mode (S83)",
        "2026-10-12",
        r"SP Pilot Mode|sp_pilot_mode|fly next\b|sortie board",
        allow=("removed", "Removed", "no longer", "historical"),
    ),
    Removed(
        # S110. Not a bare "ballistic missile": the Iran pack's missiles and the
        # YJ-21 are live units.
        "ballistic missile call-for-fire, the bmstrike plugin (S110)",
        "2026-10-12",
        r"\bbmstrike\b|Ballistic missile strikes?|Ballistic Missile Strike"
        r"|ballistic missile call-for-fire",
        allow=("removed", "Removed", "no longer", "historical"),
    ),
    Removed(
        # S77. Not a bare "jamming" or "Growler": the C-130J, GPS jamming and the
        # EA-18G airframe are all live.
        "escort jamming, the growler plugin and the Escort Jammer task (S77)",
        "2026-10-12",
        r"[Ee]scort jamm\w+|Escort Jammer|escort-jammer|ESCORT_JAMMER"
        r"|max_escort_jammers|`growler`|jammers? on (the )?(\w+ )?packages?",
        allow=("removed", "Removed", "no longer", "historical"),
    ),
    Removed(
        "five unused options: QRA callouts, base damage, auto recon, victory sliders, code words",
        "2026-10-12",
        r"auto_add_tarps_recon|Auto-planned recon|enable_package_code_words|code[- ]words?"
        r"|qra_comms_enabled|QRA radio scramble callouts|base_battle_damage"
        r"|Battle damage at depleted bases|alternate_victory_\w+"
        r"|Domination victory|Attrition victory"
        r"|automatic (photo-)?recon|domination or attrition ending",
        allow=("removed", "Removed", "no longer", "historical", "captured before"),
    ),
    Removed(
        # S9. Not a lowercase "troops in contact": it is also the plain CAS term.
        "TIC, the Troops In Contact plugin and the late-init pass (S9)",
        "2026-10-15",
        r"Troops In Contact|Troops-In-Contact|\bTIC\b|\bGLSCO\w*|StormTrooper"
        r"|Ambient suppressive fire|late-init pass|late_init",
        allow=("removed", "Removed", "no longer", "historical"),
    ),
    Removed(
        # U7 of the planner re-convergence (#826). §69's SEAD window is the live
        # replacement and words its own behaviour; only the gate's names go here.
        "the DEAD reachability gate",
        "2026-08-09",
        r"reachability gate|DEAD reachability|dead_can_reach|unreachable_air_defenses",
        allow=("removed", "Removed", "no longer", "historical", "reverted"),
    ),
    Removed(
        # U39 of #826: upstream #772's loiter-and-react SEAD. Plain SEAD flies
        # upstream's run again and has no orbit task.
        "the loiter-and-react SEAD (upstream #772)",
        "2026-08-09",
        r"SEAD_LOITER|sead_loiter\w*|loitering SEAD"
        r"|SEAD[^.]{0,40}loiter near the target|break off on a computed",
        allow=("removed", "Removed", "no longer", "historical", "reverted"),
    ),
    Removed(
        "the third-party Iranian missile mods and their toggle",
        "2026-09-29",
        r"\biranmissilemods\b|PG Iran IRBM|Iranian missile mods|PGIR_\w+|KHEIBAR_TEL_Launcher",
        allow=("removed", "replaced", "no longer", "historical"),
    ),
    Removed(
        # Routes and sea lanes are drawn in the .miz; a page that tells an
        # author to write the yaml list is wrong.
        "the yaml supply_routes / shipping_lanes lists",
        "2026-10-18",
        r"`supply_routes:`|`shipping_lanes:`",
        allow=("retired", "never a yaml", "RetLab once used"),
    ),
    Removed(
        # S115. Not a bare "phone": the What's New and pilot pages may mention one.
        "the phone map, File > Phone link and the ntfy turn ping (S115)",
        "2026-10-21",
        r"Phone link|[Pp]hone map|\bntfy\b|[Tt]urn ping",
        allow=("removed", "Removed", "no longer", "historical"),
    ),
    Removed(
        # S119. Not a bare "squawk": a SAR or emergency page may tell a pilot to squawk 7700.
        "Voice ATC's squawk codes (S119)",
        "2026-10-22",
        r"taxi with a\s+squawk|your\s+squawk|squawk codes?,? readback|SQUAWK:",
    ),
    Removed(
        # S121. Not a bare "Strict" or "Casual": the difficulty presets use Casual.
        "the Radio discipline setting (S121)",
        "2026-10-26",
        r"[Rr]adio discipline|radio_discipline|radioDiscipline|readback checks"
        r"|readback incomplete|[Ss]trict readbacks",
        allow=("removed", "Removed", "no longer", "historical"),
    ),
    Removed(
        # Merged 2026-11-11 (#1486), dropped by the DM as too like the other campaigns.
        "the Black Sea Coast 1985 campaign",
        "2026-11-14",
        r"Black Sea Coast 1985|black_sea_coast_1985",
    ),
    Removed(
        # Five optional plugins no save or generated mission ever switched on.
        "the Soundhandler, marker-command, ATIS, BigEye and LotATC plugins",
        "2026-11-16",
        r"\bMooseSoundhandler\b|\bMooseMarkerOps\b|\bMooseAtis\b|Moose ATIS"
        r"|BigEye EWR|`bigeye`|LotATC Export|`lotatc`",
    ),
    Removed(
        # S17, S5 and S127: three options the DM never used.
        "planner unpredictability, Approximate target precision and radio recording",
        "2026-11-28",
        r"planner unpredictability|planner_unpredictability|[Aa]pproximate target"
        r"|approximate targeting|approximate-mode|deliberately approximate"
        r"|target_intel_precision|[Tt]arget location precision"
        r"|Record radios for Tacview|record_radios_for_tacview|`radiorecord`",
    ),
    Removed(
        # S108 and S42: never flown, and no pass since July.
        "the flight report cards and the local chart base layers",
        "2026-11-28",
        r"[Rr]eport cards?\b|graded report|grades each flight|Unsat, Below average"
        r"|[Ll]ocal chart base|tile_geotiff|Retribution/MapTiles",
    ),
    Removed(
        # COIN and its two campaigns. "Inherent Resolve" alone is the real operation,
        # which a campaign description can name; the campaign's own title cannot.
        "COIN and the Enduring Resolve and Inherent Resolve campaigns",
        "2026-11-28",
        r"Operation Enduring Resolve|Enduring Resolve|coin_enduring_resolve"
        r"|iraq_inherent_resolve|Operation Inherent Resolve \(|\bcoin_(insurgency|ied|hvt)"
        r"|COIN campaign|roadside IEDs?|HVT convoy",
    ),
    Removed(
        # S119. Not a bare "Tower" or "Ground": DCS's own ATC still has both.
        "Voice ATC (S119)",
        "2026-11-28",
        r"Voice ATC|voice_atc|`voiceatc`|ATC card|F10 ATC menu",
    ),
    Removed(
        # S116, S117 and S120, and Vacuum's calls. Not a bare "Strike": it is still
        # a live name. S118's orbit has its own row below.
        "the SkyEye voice bots and the ABCCC",
        "2026-12-06",
        r"SkyEye|ABCCC|Voice AWACS|Voice bots|`pkgcontrol`|[Pp]ackage control"
        r"|Talking to Vacuum|Vacuum calls",
        allow=("removed", "Removed", "no longer"),
    ),
    Removed(
        # S114, replaced by S137 flight prerequisites (Juan's #767).
        "Coordinated TOT (S114)",
        "2026-12-13",
        r"Coordinated TOT|\*\*Coordinated\*\*|auto_coordinated",
        allow=("removed", "Removed", "no longer"),
    ),
    Removed(
        # S137 links move planned times only; the feature itself stays.
        "the in-air WAIT point (S137)",
        "2026-12-20",
        r"\*\*WAIT\*\*|WAIT point|prerequisites complete",
        allow=("removed", "Removed", "no longer"),
    ),
    Removed(
        # S118, the silent orbit left after the voice bots went.
        "Vacuum ELINT (S118)",
        "2026-12-08",
        r"Vacuum ELINT|vacuum_elint|\bVacuum\b",
        allow=("removed", "Removed", "no longer"),
    ),
    Removed(
        # S103's planner weight; the ranking and the panel line stay.
        "the HQ priority targets planner weight (S103)",
        "2026-12-08",
        r"HQ priority targets|hq_priority_targets|leans toward the top third",
    ),
    Removed(
        # S67 and S69's TARCAP gate, from the 2026-12-08 planner trim.
        "weather-aware planning (S67) and TARCAP behind SEAD",
        "2026-12-08",
        r"weather_aware_planning|Auto-planner reads the weather|[Ww]eather-aware (auto-)?planning"
        r"|[Tt]hunderstorm (holds|pushes)|tarcap_behind_sead|TARCAP arrives with",
    ),
    Removed(
        # S68, from the 2026-12-08 planner trim.
        "adaptive procurement (S68)",
        "2026-12-08",
        r"adaptive_procurement|auto_repair_air_defenses|[Pp]rice-weighted AI ground"
        r"|AI repairs SAM|[Oo]ptional SAM repair|procurement favors its better hardware",
    ),
    Removed(
        # S126's departure hold; the ALIGN point stays.
        "the player departure hold (S126)",
        "2026-12-08",
        r"player_departure_hold|[Hh]olds? straight out the (departure )?runway"
        r"|HOLD\*{0,2} straight out",
    ),
    Removed(
        # The DM ejected the mod: Defender flagged its 3.5.3 flight-model DLL.
        "F-15EX V3 mod support",
        "2026-12-07",
        r"F-15EX V3|f15ex_v3|F-15EX Eagle II|F-15IA Eagle II|F15EX_CFT",
    ),
)


def published_files() -> list[Path]:
    out: list[Path] = []
    for root in ROOTS:
        path = REPO / root
        if path.is_file():
            out.append(path)
        else:
            out.extend(sorted(path.rglob("*.md")))
    return out


def is_historical(path: Path) -> bool:
    """True for a page that opens by declaring itself a record of something removed."""
    head = path.read_text(encoding="utf-8", errors="replace")[:BANNER_WINDOW]
    return any(banner in head for banner in BANNERS)


#: A list item opens its own block, so one bullet's "removed" cannot excuse a
#: neighbour: README's GPS-jamming bullet said "an unscouted one is not" inside a
#: list whose other bullets carried the allow words.
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")


def paragraphs(text: str) -> list[tuple[int, str, str]]:
    """Blank-line-separated blocks, each list item its own: (first line number,
    block, enclosing heading).

    The heading travels with the block because a section that announces the removal
    in its own title -- "## Skynet was removed" -- covers every paragraph under it,
    and a heading is itself a blank-line-separated block. Without this, the body of
    a correctly-titled removal section reads as a live claim.
    """
    blocks: list[tuple[int, str, str]] = []
    start = 1
    heading = ""
    buffer: list[str] = []

    def flush() -> None:
        nonlocal heading, buffer
        if not buffer:
            return
        blocks.append((start, "\n".join(buffer), heading))
        if len(buffer) == 1 and buffer[0].lstrip().startswith("#"):
            heading = buffer[0]
        buffer = []

    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            flush()
            continue
        if LIST_ITEM.match(line):
            flush()
        if not buffer:
            start = number
        buffer.append(line)
    flush()
    return blocks


def scan(paths: Iterable[Path]) -> list[tuple[Removed, Path, int, str]]:
    findings: list[tuple[Removed, Path, int, str]] = []
    for entry in REMOVED:
        matcher = re.compile(entry.pattern)
        allowed = entry.allowed
        for path in paths:
            text = path.read_text(encoding="utf-8", errors="replace")
            for start, block, heading in paragraphs(text):
                # A wrapped line splits a phrase too: "comms\njamming" sat on a
                # published page past the "comms[ -]jam" row. Same length, so
                # offsets into the flattened block still index the original.
                match = matcher.search(block.replace("\n", " "))
                if not match:
                    continue
                # Emphasis splits a phrase mid-way ("is **not** shipped"), and a
                # wrapped line splits it across a newline. Flatten both before
                # looking for the words that say this is a removal notice.
                prose = re.sub(r"[*_`]+", "", heading + " " + block).replace("\n", " ")
                if any(token in prose for token in allowed):
                    continue
                offset = block[: match.start()].count("\n")
                line = block.splitlines()[offset].strip()
                findings.append((entry, path, start + offset, line))
    return findings


def broken_patterns() -> list[tuple[Removed, str]]:
    """Rows whose own pattern cannot do the job it was added for.

    A row that matches nothing fails silently: the scan still runs, still
    reports clean, and the doc it was meant to guard goes stale anyway. Three
    alternatives sat dead this way: a word-boundary escape had been written into
    the source as the backspace byte itself, which compiles fine and can only
    match a document containing a backspace, and nothing else notices.
    Checked on every run: CI running this audit proves nothing if the table
    is inert.
    """
    broken: list[tuple[Removed, str]] = []
    for entry in REMOVED:
        try:
            re.compile(entry.pattern)
        except re.error as exc:
            broken.append((entry, f"does not compile: {exc}"))
            continue
        control = sorted({c for c in entry.pattern if ord(c) < 32})
        if control:
            found = ", ".join(f"0x{ord(c):02x}" for c in control)
            broken.append(
                (
                    entry,
                    f"holds the control character(s) {found} -- a word-boundary "
                    "escape was written as the byte itself, so the alternative "
                    "around it can never match",
                )
            )
    return broken


def main(argv: list[str]) -> int:
    quiet = "--quiet" in argv
    # The docs carry emoji and en dashes; a cp1252 console dies on them mid-report.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    # Always reported, never silenced by --quiet: an inert table is worse than a
    # stale doc, because it reads as a clean run.
    broken = broken_patterns()
    if broken:
        for entry, why in broken:
            print(f"BROKEN PATTERN: {entry.what} -- {why}", file=sys.stderr)
        return 2
    every = published_files()
    paths = [p for p in every if not is_historical(p)]
    findings = scan(paths)

    if not quiet:
        print(
            f"Scanned {len(paths)} published files "
            f"({len(every) - len(paths)} exempt, bannered)."
        )
        if not findings:
            print("No published doc claims a removed feature is live.")
        current = None
        for entry, path, number, line in findings:
            if entry is not current:
                current = entry
                print(f"\n== {entry.what}  (removed {entry.when})")
            print(f"   {path.relative_to(REPO).as_posix()}:{number}")
            print(f"       {line[:110]}")
        if findings:
            print(
                f"\n{len(findings)} line(s) to check. Each is either a doc to fix "
                "or an `allow` token to add in this file."
            )
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
