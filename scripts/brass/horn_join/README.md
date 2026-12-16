# The low register's embouchure: its study scripts

The scripts behind docs/brass/HORN_PLAN.md "The low register's embouchure" (2026-12-16). They
are one study's tools, kept so its numbers and its listening set can be made again; none is
part of the horn. Run from the repository's root with the horn's lips (the default).

| Script | What it does | Writes |
|---|---|---|
| `adopt_merge.py ROOT` | ran once: keeps the one-width fit beside each file as `*_narrow.json` and moves the wide lip's chart trials, grid, cells and path for B1 to B2 into the horn's lips' files (it refuses to run twice) | `reports/brass/horn/{dynamics,notes,player}/*_narrow.json` |
| `adopt_chart.py ROOT` | ran once: the chart after the trials of C3 to D sharp 3, B1 to B2 kept as the wide lip's | `notes/chart_normal_horn.json` |
| `adopt_verify.py ROOT` | the written config against the two fits it is made of (the wide lip's rows, the one-width rows from E3 up) | prints |
| `adopt_same.py` | the heard low takes played on the adopted fit, against the heard takes by samples | prints |
| `join_lib.py` | shared: the player on the adopted fit or on the one-width fit (`use("narrow")`) | |
| `join_slurs.py` | 24 slurs in and across the low register, a b a, both fits | `lowlip/join_slurs.json` |
| `hang_scan.py`, `hang_scan2.py` | the slurs that hung, with the candidate gestures patched in (run before the rules were built into `horn_player.slur_from`: their "now" rows are the player of that day, which is `Habits(slur_down_under=False, slur_table_near_cents=math.inf)` now) | `lowlip/hang_scan.json`, `hang_scan2.json` |
| `slur_rules.py` | the two slur rules as built: 34 pairs and the slurred and tongued lines | `lowlip/slur_rules.json` |
| `tone_scan_adopted.py` | the low end at mf against Iowa's and the Philharmonia's hornists | `notes/tone_scan_adopted_mf.json` |
| `join_listen.py render`, `build` | the join's listening set, `_before` (the one-width fit) against `_adopted` | `lowlip/join/work/`, `lowlip/join/listen/`, `lowlip/join/listen.json` |

`join_listen.py build` refuses to write into a `listen/` folder that has files: the set there
was heard on 2026-12-16 and is kept.
