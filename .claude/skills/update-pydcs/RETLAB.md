# update-pydcs: RetLab notes

`SKILL.md`, `reference.md` and `scripts/` are upstream's, adopted from
dcs-retribution #1000 (commit `8bb5de1`). Keep them as upstream wrote them, so a later
upstream change can be copied over. Everything RetLab-specific goes in this file.

Pick the mode first. Ask the human if the request doesn't say which one.

| Mode | When | Ends in |
|---|---|---|
| **Upstream** | Work offered upstream: a pydcs update for `dcs-retribution/pydcs`, then a pin bump for `dcs-retribution/dcs-retribution` | Two upstream PRs |
| **RetLab** | RetLab's own pin after a DCS patch, like #1542 | A pin on `BradySox/pydcs` and one RetLab PR |

## This PC

| Thing | Value |
|---|---|
| DCS install | `E:\DCS World` (not OpenBeta) |
| Saved Games | `C:\Users\brady\Saved Games\DCS` |
| Launch for an export | `E:\DCS World\bin-mt\DCS.exe`. Since 2.9.34 it also stops at the DCS Launcher: someone has to click Play. `bin\DCS.exe` alone never loads `me_mission.lua` |
| Python | `C:\Users\brady\Desktop\414th-Joint-Fighter-Group\414Ret\.venv\Scripts\python.exe`. The upstream text says `venv/` |
| Mod-tolerant exporter | `C:\Users\brady\dcs-export\pydcs_export.lua`, writes to `C:\Users\brady\dcs-export\` |
| Past exports | `C:\Users\brady\dcs-export\dcs-<date>\`; `-stock` = run with every Saved Games mod moved aside |

Export gotchas from flown runs:
- Write the hook line with **forward slashes**: `base.dofile("C:/Users/brady/dcs-export/pydcs_export.lua")`. With single backslashes Lua eats `\b` and DCS dies with `Error starting Game GUI`.
- Back up `me_mission.lua` first (`dcs-export\me_mission.lua.bak-<date>`) and restore it from the backup afterwards. Never strip the line with Python's `read_text`/`write_text`: that flattens the file's CRLF.
- With mods installed, the countries pass crashes after `ships.py` closes. Kill DCS once `ships.py` is complete. A clean (no-mod) run finishes `countries.py`.
- Record which OVGME packs are applied when an export is cut. A pack changes the stock data it touches (the July 2026 baseline had the F-4E pack in it).
- A settings-bearing weapon is invisible to `ast.literal_eval` diffing. String-match its clsid before calling it absent.

## Upstream mode

Follow `SKILL.md` as written, with these paths:

| Upstream text | On this PC |
|---|---|
| `../pydcs` | `C:\Users\brady\Desktop\414th-Joint-Fighter-Group\pydcs-upstream`, a clean clone of `dcs-retribution/pydcs` on `retribution`. Clone it if it is missing. Never check out `BradySox/pydcs` branches there |
| the Retribution repo | a worktree of `..\retribution-pr` (remote `upstream` = dcs-retribution) cut from `upstream/dev`, never 414Ret. Upstream `dev` carries this skill already |
| the exporter | `pydcs-upstream\tools\pydcs_export.lua`, unmodified, so the output matches what upstream gets. It writes to `%USERPROFILE%\pydcs_exports\` |
| Mods | moved out of `Saved Games\DCS\Mods` (to `Mods_disabled`) before the export, and back after |

Also:
- Upstream PRs start as **drafts**, one change per PR, opened from `BradySox/pydcs` and `BradySox/dcs-retribution`. Record each one in `docs/dev/retlab-upstream-pr-ledger.md`.
- The skill's "no pushes or PRs without approval" checkpoints stand: ask Brady at each one.

## RetLab mode

RetLab pins its own fork: `pydcs @ git+https://github.com/BradySox/pydcs@<sha>` in
`requirements.txt`. No pydcs PR is opened. History: `retlab-dcs-update-2026-08-26-notes.md`
(section 1 is the method), `-10-28-` and `-11-26-` notes.

1. **Read the install first.** "Did ED rename or remove X" is answered by grepping `E:\DCS World`, with no launch.
2. **Export with the mod-tolerant exporter**, mods in place. Skip `scripts/check_mods.py` here: it exits 1 on this PC's ~70 unit mods, by design. Its output covers stock and mods together, so it is never copied over pydcs wholesale.
3. **Cut a surgical branch** in a `BradySox/pydcs` clone (e.g. `..\pydcs-pr-pin`): `git switch -c dcs-<version>-surgical <current pin sha>`. Branch from the pin itself, never from a feature branch, so the fork gets exactly pin + delta.
4. **Take only the stock delta.** Join the export with the pin per unit id and clsid, and keep only declarations that live under `E:\DCS World`. Anything declared under Saved Games is a mod and stays out.
5. **Check it against a clean-stock export** when weights or pylons drift (`dcs-<date>-stock`). It is the proof that no mod data got in.
6. **Run the mod sweep**: `python tools/verify_mod_export.py C:\Users\brady\dcs-export` (runbook in its docstring). A mismatch is a lead, not an instruction: `tests/retlab/test_super_hornet_datalink.py` locks one that is deliberate.
7. **`scripts/check_export.py` still helps** for its rename, removal and no-yaml lists. Run it with `--pydcs <the surgical clone> --retribution <the RetLab worktree> --export-dir C:\Users\brady\dcs-export`. Its leak guard will flag the mods, which is expected in this mode.
8. **Bump the pin** to the surgical branch's head, then reinstall: `.venv\Scripts\python.exe -m pip install -r requirements.txt`. A stale `.venv` crashes New Game with `KeyError: Could not find any aircraft named ...`.
9. **In RetLab**: a triage note `docs/dev/design/retlab-dcs-update-<date>-notes.md` in the format of the earlier ones, a `changelog.d/` file instead of a `changelog.md` edit, the local gates from `docs/dev/CLAUDE-ci.md`, and a PR ready for review.
