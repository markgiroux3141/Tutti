# The oboe toward every side against TU Berlin's (SO2b, 2026-12-15)

`so2b.json` from `uv run python scripts/woodwind/oboe_directivity.py --jobs 5` (54 takes, 878 s
on 5 workers; `--report` prints the tables): the clarinet's method
(`scripts/woodwind/clarinet_directivity.py`, its README) on the project's oboe, the deep reed with
its per-note player (tube `dn-e1`, maps `n7`), every note A#3-C6 alone, tongued, 1.2 s, at the
player's soft and loud ends (dynamic 0.1 / 0.95) as TU Berlin's pp / ff (Oboe_modern, order 4,
the hold "Bell aiming at Mic#06"). The flows come from the adopted take with `shell_rust.simulate`
asked for its sources; nothing in the player changed. The bell: our oboe's own, by
`tutti.brass.bell`'s BEM (the bore's last 0.30 m, cut where the flare passes r 9 mm, 100 mm in; a
4 mm wall: provisional). The holes about their mean place (27.6 mm toward the reed from the
bore's middle), the bell at the mouth (0.327 m).

All 54 notes whole (every frame on the note); three 15-18 c off (F#4 pp, B4 and C5 ff).

| | TU Berlin | today's line | B2 (two room sources) | B2pw | ceiling r |
|---|---|---|---|---|---|
| pp 250 Hz-2 kHz | 7.5 / 12.5 | 1.3 / 2.1, r 0.26 | 1.4 / 1.1, r 0.18 | 1.6 / 0.7, r 0.15 | 0.59 |
| pp 2.5-8 kHz | 10.8 / 17.5 | 3.4 / 1.9, r 0.17 | 6.1 / 8.5, r 0.44 | 5.7 / 8.3, r 0.48 | 0.52 |
| ff 250 Hz-2 kHz | 6.9 / 14.5 | 1.4 / 2.5, r 0.25 | 1.5 / 1.3, r 0.20 | 1.9 / 0.8, r 0.06 | 0.58 |
| ff 2.5-8 kHz | 9.5 / 16.1 | 3.4 / 2.0, r 0.21 | 6.1 / 8.2, r 0.38 | 5.7 / 8.0, r 0.40 | 0.48 |

Abeam over the mean at 2.5-8 kHz: TU Berlin -3.2 / -2.6 dB, B2 -4.0 / -3.9, today's line -0.3.
The two sources at today's listening point: -0.3 / -0.4 dB under 2 kHz, -7.8 / -7.5 dB at
2.5-8 kHz. The bell's BEM against O-031's (`tutti/acoustics/bor.py` by reciprocity): abeam -4.7
(O-031 -2) dB at 4-8 kHz, -10.9 (-11) at 8-16 kHz. 74-77 % of TU Berlin's quietest tenth above
2.5 kHz is behind the player. Verdict: the method carries over; r within 0.08-0.10 of the
ceiling at 2.5-8 kHz, the spread 4-9 dB short (the order-2 limit and the player's body).
