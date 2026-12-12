# Marianas — Air Cav 1968

**Status:** built 2026-12-11 by `tools/build_air_cav_1968_miz.py`. CI lock
`tests/retlab/test_marianas_air_cav.py`. Unflown: checklist row in
`docs/dev/checklist-rows/B369.md`.

A helicopter-first Vietnam campaign on the Marianas WWII map. Ideas from two free DCS user
files, SimMotionTuning's *Marianas WWII - Air Cav* and *Seawolves*; nothing of theirs is
copied.

## The DM's calls (2026-12-11)

- **Map: Marianas WWII.** Jungle, empty roads and no modern towns read as 1968; the modern
  Marianas map has hotels and Andersen.
- **Red holds the whole of Guam**: Agana, Orote and six NVA camps. Blue takes it back by air
  assault from Rota.
- **Red has no aircraft.** The NVA did not fly over the South. Red fights with ground troops
  and guns; no SAMs.
- **The F-104G** (stock, upstream #1007, RetLab #1594) flies from Gurguan Point, standing in
  for the USAF's F-104C. It needs DCS 2.9.33.

## Layout

| Field | Side | Plays | Squadrons |
|---|---|---|---|
| Rota | blue | the 1st Cav's staging field | UH-1H (assault and gunship), AH-1W, OH-6A, CH-47D |
| Isley (Saipan) | blue | Bien Hoa | F-100D |
| Kagman (Saipan) | blue | FAC field | OV-10A |
| Marpi (Saipan) | blue | Marine field | A-4E |
| Ushi (Tinian) | blue | Cam Ranh | F-4E, KC-135 |
| Airfield 3 (Tinian) | blue | lift | C-130J |
| Gurguan Point (Tinian) | blue | Udorn | F-104G |
| Charon Kanoa (Saipan) | blue | spare | none |
| Agana, Orote (Guam) | red | NVA-held | none |
| Pagan | neutral | — | never a control point |

Red camps, each on a real Guam road: Agat and Umatac (Route 2), Inarajan, Talofofo and Yona
(Route 4), Base Area Lamlam (Route 17, below Mount Lamlam).

## Constraints

- **Pagan is not on the landmap**, so it stays neutral with dynamic spawn off. See
  `retlab-marianas-wwii-terrain-notes.md`.
- **No B-52.** No stand on this map is large enough, so Arc Light is off. The KC-135 fits
  only at Ushi, Airfield 3, Isley and Rota (40 x 40 m stands).
- **Every red base carries a garrison inside the capture zone.** A red base without one is an
  air-assault target from turn 1, and the planner sends Hueys at it unescorted. The
  garrisons are also what the jets work down before a landing.
- **Ushi's runway approaches are over the sea**, so its gun is placed inland by name.
- **The enemy faction is NVA 1970**, not Viet Cong 1970: the VC faction has no armor group,
  and every garrison marker came up empty.
- Saipan and Tinian roads and the three sea lanes are copied from Forager 1944's `.miz`; the
  Guam roads are drawn by the build tool from real road points.
