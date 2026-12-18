# The attack's top: where it was lost, the felt that gives it back (2026-12-18)

`scripts/percussion/timpani_top.py where | felt | felt-patch | screen | render` -> `where.json`,
`felt_a254.json`, `felt.json`, `screen.json`, `set.json`, `listen/` (logs beside them in
`reports/percussion/timpani/top_*.log`). The question: the first set was heard as "almost no top
end ... like someone tapping their knuckles on a large drum filled with water"
(reports/percussion/timpani/first/README.md). **The second listening set is in `listen/`, heard 2026-12-18 and kept:** "this sound is still very off, especially in our loud dynamic. There's sounds like a very loud strike at ff and ours sounds like it's barely tapping it. The sound in the reference sounds like it has something to do with the material of the drum skin maybe."
Next: docs/fable/HANDOFF_TIMPANI_FF.md.
Nothing here is a default yet: `stroke.Mallet()` is still Rhaouti's model, which the `_before`
takes play.

## 1. Where the top was lost (`where`)

The stroke is linear in the force (outside the tension's few cents), so the sound at the listener
is H(f) F(f), H the modes' sum. Each band's energy at the listener, re 0-700 Hz, with one suspect
taken away at a time (E2 / A2 / D3, the first set's velocities; `where.json`):

| A2, mf | 0.7-1.5 kHz | 1.5-3 | 3-6 | 6-12 |
|---|---|---|---|---|
| the first set's stroke | -35.5 | -63.4 | -106.9 | -131.8 |
| the force pulse made an impulse of the same momentum | +3.8 | -4.1 | -20.2 | -24.9 |
| the high modes driven at the point, not over Rhaouti's 3.6 cm window | -34.1 | -58.2 | -84.6 | -110.8 |
| the high modes' loss x 0.1 | -26.2 | -53.9 | -100.6 | -131.1 |
| VCSL Timpani2B mf (a room) | -24.0 | -48.6 | -65.5 | -69.0 |

**The pulse removes the top**, at every tuning and dynamic: Rhaouti's felt (F = K u^2.54, elastic)
starts as t^2.54 and ends as smoothly, so its spectrum falls about as f^-3.5. At mf it is -60 dB
at 1 kHz and -88 dB at 2 kHz re its DC (A2); the drum itself, struck by an impulse, keeps 3-6 kHz
at -20 dB. The window costs 2-20 dB above 1 kHz (more the higher), the high modes' loss 5-15 dB.

## 2. The contact against Rhaouti's measured stroke (`felt`, `felt-patch`)

Rhaouti 1999 Fig. 11 (their 25" Premier at D3, the FC7 felt, 1.4 m/s, 10 cm from the rim), read
off the figure's pixels at 400 dpi for this work (`FIG11_A` in the script): the measured
acceleration rises as ~t^1.7, peaks at **655 m/s^2 at 3.5 ms**, then **falls in a straight line
(-219 m/s^2 per ms over its last ms) into zero at 7.1 ms**: a kink. Rhaouti's own model (and ours,
which is it) ends smoothly at 8.5 ms. A force that ends on a finite slope has a spectrum falling as
f^-2: the kink is the top. Rhaouti names what his model leaves out: the felt's hysteresis, the
stick's elasticity, the contact patch's growth.

On his drum, his 1.4 m/s, each contact against the 69 measured points (rms in m/s^2):

| contact | rms | peak (655) | contact (7.1 ms) | last ms' slope (-219/ms) | dv (2.55 m/s) |
|---|---|---|---|---|---|
| Rhaouti (K 1.6e8, alpha 2.54, elastic) | 75 | 568 | 8.51 | -80 | 2.69 |
| Rhaouti + the growing patch | 92 | 557 | 8.68 | -82 | 2.71 |
| Stulov's felt, alpha 2.54, fitted | 48 | 586 | 7.92 | -98 | 2.66 |
| Stulov's felt, alpha 3.0, fitted | 44 | 591 | 8.00 | -79 | 2.65 |
| **Stulov's felt, alpha 3.5, fitted (the set's felt)** | **38** | 589 | **7.28** | **-202** | **2.58** |
| the same felt + the growing patch (**the set's contact**) | 49 | 578 | 7.49 | -195 | 2.60 |
| alpha 3.5 refitted with the patch on | 43 | 582 | 7.27 | -208 | 2.58 |

- **The felt's hysteresis** (`stroke.Mallet.eps`, `tau_s`): Stulov's hereditary felt (Stulov 1995,
  JASA 97, 2577), F = K [u^alpha - (eps / tau) int u^alpha(s) e^{(s - t) / tau} ds], integrated
  exactly per step (the kernel's integral of a linear u^alpha), solved implicitly with the modes;
  off the head the felt recovers on its own. Checked against the exact solution of a linear Stulov
  felt on one mode (`tests/percussion/test_timpani_stroke.py`: the force within 1 %, the contact's
  end within 2 %). Grid over alpha (2.54 / 3 / 3.5), eps (0-0.9), tau (1e-5-3e-3 s) and the
  relaxed force at 2 mm, then Nelder-Mead from each alpha's best (`felt.json` "grid"; the first
  run at alpha 2.54 alone: `felt_a254.json`). At alpha 2.54 and 3 the best fit is elastic (eps 0,
  only K stiffer): no kink. **Only with alpha 3.5 does the fit keep the hysteresis, and it is the
  only felt that ends on the measured slope.** Its values (design: fitted to Fig. 11): alpha 3.5,
  eps 0.79, tau 18 ms, K 1.66e11 N/m^3.5 instantaneous: at 2 mm 59 N instantaneous and 12.7 N
  relaxed, bracketing Rhaouti's measured felt curve (22 N at 2 mm, its loading rate not given).
  **Outside the sourced ranges, to be said plainly:** alpha 3.5 is the top of the measured piano
  hammers' 2.2-3.5 (Hall & Askenfelt, used hammers; unused 1.5-2.8; via Russell & Rossing 1998,
  web: https://www.acs.psu.edu/drussell/piano/nonlinearhammer.html), and the fit sits on the
  grid's edge there; tau 18 ms is far slower than the piano felt's 1e-7-1e-5 s quoted for
  Stulov's model (web: https://support.ircam.fr/docs/Modalys/3.4.1/co/connection_felt.html; eps
  0-0.9 there, ours 0.79 inside). No timpani felt's hysteresis was found measured. The peak stays
  10 % low (as Rhaouti's own model's, 13 %).
- **The patch growing from a point** (`stroke.Mallet.head_radius_m`): a Hertz pressure disc
  (Johnson, Contact Mechanics, 1985) whose radius follows a^2 = R u + F R / (2 pi T0): the felt
  ball (R 23 mm: Rhaouti's FC7 head is 46 mm across) compressed by u, plus the head wrapping
  around it (a membrane under a ring load has the slope F / (2 pi T0 a); it meets the ball's
  a / R; provisional: model knowledge, static). On a high mode (m, alpha) the disc's mean is
  exactly J_m(alpha r0) 3 j_1(alpha a) / (alpha a) (Graf's addition theorem; tested against
  quadrature); the coupled modes (under 800 Hz) keep the built window. As played the patch grows
  to 6-7 mm radius at mf and 10-13 mm at ff, inside Rhaouti's 3.6 cm ink spots (the full
  contact's outer bound). **The patch spreads the force only**: the felt's compression is read
  against the head averaged over Rhaouti's window, against which his K and the fit above were
  made. Read over the patch itself, the patch's mean of the dimple under it fed back into the
  force (a larger patch, a shallower mean, a deeper compression, a larger force): E2 at ff
  chattered through 28 contacts to 426 N (45 N without the patch). The split is not reciprocal on
  the high modes (provisional). With the felt above it costs Fig. 11 11 m/s^2 of rms; refitted with
  it the felt goes to eps 0.95 (the fit's bound), so the set plays the felt fitted without it.
- **The stick**: no ripple in Fig. 11's measured acceleration above the reading's ~5 m/s^2 noise,
  so nothing to fit; left out (a stick's mode at 1 kHz with 5 m/s^2 would still be -38 dB re the
  pulse's DC: not ruled out as a source of top, just not measured).

## 3. The top on the replica (`screen`, `set.json`)

The 3 s spectrum's band energies re 0-700 Hz, and the first 60 ms's energy above 2 kHz re under
700 Hz (`analysis.attack_top`), the new contact (Stulov alpha 3.5 + the patch) at its own pp / mf /
ff velocities against the references: VCSL's nearest drum (a room) and TU Berlin's anechoic D2
(the Hinger pedal drum, soft felt, six dynamics; their single-tone files' calibrated pressures on a
58.6 Hz grid, from the recording's steady part: a coarse measure under 700 Hz, a fair one above
1.5 kHz; dynamics 02-04 are pp-mf, 06 ff).

| 1.5-3 / 3-6 kHz / attack | before | **new** | VCSL | TU Berlin D2 |
|---|---|---|---|---|
| E2 pp | -75 / -78 / -104 | **-50 / -66 / -47** | -59 / -66 / -61 | -55 / -55 (02) |
| E2 mf | -67 / -100 / -85 | **-42 / -66 / -45** | -35 / -57 / -41 | -51 / -61 (03), -43 / -64 (04) |
| E2 ff | -32 / -80 / -50 | **-14 / -39 / -11** | -13 / -21 / -14 | -17 / -34 (06) |
| A2 pp | -79 / -85 / -91 | **-47 / -62 / -42** | -57 / -59 / -51 | |
| A2 mf | -63 / -83 / -74 | **-45 / -63 / -45** | -49 / -66 / -59 | |
| A2 ff | -36 / -85 / -43 | **-28 / -38 / -28** | -16 / -28 / -21 | |
| D3 pp | -81 / -92 / -83 | **-39 / -51 / -41** | -59 / -65 / -58 | |
| D3 mf | -61 / -95 / -77 | **-43 / -56 / -50** | -33 / -47 / -36 | |
| D3 ff | -39 / -78 / -53 | **-31 / -44 / -41** | -16 / -25 / -16 | |

From 20-60 dB short to within about +-10-15 dB of the references at pp and mf (D3 pp over them
by 14-20 dB). Left: **ff stays 7-25 dB short at A2 and D3** (E2's ff is on VCSL's); 6-12 kHz
10-30 dB short (the high modes end at k = 600 / m, ~10 kHz). The top arrives as a sharper burst
than VCSL's (6-12 kHz crest 16-23 at pp and mf against 5-21): the contact's end, a tick. The two
felts alone (no patch) give 1.5-3 kHz but leave 3-6 kHz 15-35 dB short at mf: the patch gives
that band.

## 4. The second listening set (`render` -> `listen/`, `set.json`)

| | pp | mf (1.4 m/s) | ff |
|---|---|---|---|
| velocities, new contact (first set's) | 0.121 m/s (0.164) | 1.4 | 4.83 m/s (5.16) |

The dynamics are found again as the first set's: pp the velocity that puts the quietest tuning's
first-second sound power on Weinzierl 2018's 58 dB, ff the loudest's on 108 dB (`set.json`
"ladder"). Files `<note>_<dyn>_felt` (the new contact), `<note>_<dyn>_before` (the heard set's
stroke: its contact and velocities, equal to `first/listen/<note>_<dyn>.wav` to 3e-8) and
`<note>_<dyn>_vcsl_<drum>` (as in the first set), **all at one loudness, -27.8 LUFS** (each at
-20 LUFS, the set lowered together until the loudest peak is under 0.99; the first set's is
-27.8 too). Screened: every principal on its note, the decays unmoved (T60 of (1,1) / (2,1) /
(3,1) within 0.3 s of the before takes), one contact per stroke, no clicks; the contacts 5.6-15.8 ms
(before 6.2-16.4). The heard set `first/listen/` is kept as it was.

## Open

- ff's top at A2 / D3 7-25 dB short; 6-12 kHz short everywhere (k_top).
- The felt sits outside the sourced ranges (alpha at the top of the piano hammers', tau far slower
  than the piano felt's); a measured timpani felt (its force-compression loop at a stroke's rate)
  would settle it.
- The patch's split (force over the patch, compression over Rhaouti's window) is not reciprocal.
- The stick, unmeasured; the beating of split partials (axisymmetric head), the fifth 3-5 dB weak:
  as before.
