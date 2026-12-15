# K. 622, the Adagio's opening without the tongue: the kept takes (2026-12-14)

The user, when the practised crossing and the fitted marks became the rule: "I would still like to keep the
non tongued mozart 2nd movement files somewhere though, because those sounded good as well". They are here
and are not overwritten by any script.

Bars 1-8 of the Adagio, p, on today's clarinet: three phrases, each begun and ended by the breath, every
note joined to the next by the fingers alone (`scripts/woodwind/clarinet_k622_gentle.py`, seed 1). Dry at
-20 LUFS, each with a `_plate` version.

| File | What |
|---|---|
| `k622_II_b1-8_no_tongue_as_first_heard.wav` | the take first heard (ledger C-005: "everything sounds really good"): the fingers as they were |
| `k622_II_b1-8_no_tongue.wav` | the same take with the practised crossing at the slurs between the clarion's vents (C-013, the rule since C-018): the holes at C6 to D5 and A5 to C5 last 11-13 ms for about 100 |

To make the first again: `clarinet_k622_gentle.controls(key, seed, crossing=None)`; the second is the
script's `render` (its copy is `../gentle/k622_II_b1-8_gentle.wav`). The other passages without the tongue
as first heard are in `../gentle/first_heard/`. Ledger: docs/woodwind/CLARINET_DEEP_REED_PLAN.md C-005,
C-013, C-018.
