# CORE — one session that checks the parts every mission runs through

Built 2026-11-28, after the slim-down. Every row below is untested since the MIST removal
(2026-11-13) and the MOOSE update (2026-11-08). The planning halves of B197, B334 and B348
already pass headless (`python tools/row_checks.py B197 B334 B348`); this card is the
flown half.

**After each flight, keep `dcs.log`, the Tacview file, `state.json` and the `.miz`** in the
next `Desktop\New test\<N>\` folder. Most rows are judged from those, not from the cockpit.

---

## Flight 1 · Syria - The Long Road to H3, new game, turn 1 (about 45 min)

Settings: the defaults, plus **Skynet debug (red)** ticked on the Plugins page.

1. **Take off from Incirlik in any jet** and fly toward the front along a planned route that
   bends round a SAM ring. Do not enter the ring. (B334: the SAM stays quiet on the bent leg.)
2. **Cross into red air near a red alert base** and hold there for 2 minutes. (B335: alert jets
   appear about 2,500 ft over their own base at about 300 kt; a 4-ship never draws more than 4.)
3. **Fly at the edge of an SA-2 or SA-3 ring at medium altitude**, then press in. (B294: it fires
   only once you are well inside, about 21 NM for an SA-2, 10 NM for an SA-3. B270: a SAM no
   radar covers wakes up as you close.)
4. **Watch the early tankers.** Check one KC-135 is already on its track when you take off.
   (B197.)
5. **Land.** Accept the results.

What I read afterwards: no `mist` or MOOSE errors and the MOOSE build line (B326, B330, B331);
`Intercept: configuring QRA` (B335); red's raids arriving in 2 or 3 groups in Tacview (B348);
the Skynet debug lines for B270.

## Flight 2 · a campaign with a red KS-19 site and a CTLD transport (about 30 min)

1. **Fly within 19 NM of a KS-19 site** with the red IADS F10 status open. (B303: the Fire Can
   shows contacts.)
2. **Let an AI helicopter air assault or C-130 paradrop fly.** (B329: troops on the ground
   walking to the target.)
3. **Have a JTAC drone up** and drop one laser bomb on its code. (B328.)

## Not on this card

B298 (S-300 diesels) needs a power station strike and a second turn; it rides the next
advanced-IADS campaign night. B145 (runway queue) reads from the app on any busy turn.
