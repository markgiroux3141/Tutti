"""Gap B, check 4: how much of the doubled period reaches the listener?

The four soft rows as stored (the placed fit), each from silence through the player with nothing
random on the steepened bore, 1.2 s. Read 0.3-1.1 s in: the lines at 0.5, 1, 1.5 and 2 x the
note in the mouthpiece and in the radiated sound (the sound power as one signal, the fit's
point), and the period by autocorrelation in both.

    .venv/Scripts/python.exe docs/fable/trombone_gaps/b4_heard.py
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

from common import LineNote, acf_cents, controls, hz, lab, lines_db, run, save, tb

ROWS = (("D5", 0.25), ("E5", 0.25), ("F5", 0.0), ("F5", 0.25), ("D#5", 0.25), ("D5", 0.5))
T_ON, NOTE_S = 0.15, 1.2


def take(args) -> dict:
    name, vel = args
    m = tb.midi_of(name)
    ctl, ext, emb = controls([LineNote(m, T_ON, NOTE_S, False, vel)])
    out = run(ctl, ext, emb)
    t0, t1 = T_ON + 0.3, T_ON + 1.1
    row = {"note": name, "vel": vel}
    for key in ("mouthpiece", "radiated"):
        ln = lines_db(out[key], hz(m), t0, t1)
        row[key] = {"period_c": acf_cents(out[key], hz(m), t0, t1) if key == "mouthpiece" else None,
                    "lines_re_note_db": {k: round(v[1] - ln["1.0"][1], 1) for k, v in ln.items()},
                    "note_hz": ln["1.0"][0]}  # fmt: skip
    return row


def main() -> None:
    lab.ready(lab.GEO, "power")
    with ProcessPoolExecutor(3) as ex:
        rows = list(ex.map(take, ROWS, chunksize=1))
    print("row         period c | lines re the note's, dB (0.5 x, 1.5 x, 2 x): the cup | radiated")
    for r in rows:
        a, b = r["mouthpiece"]["lines_re_note_db"], r["radiated"]["lines_re_note_db"]
        print(f"{r['note']:4s} v{r['vel']:.2f}  {r['mouthpiece']['period_c']!s:>8} |"
              f" {a['0.5']:+6.1f} {a['1.5']:+6.1f} {a['2.0']:+6.1f} |"
              f" {b['0.5']:+6.1f} {b['1.5']:+6.1f} {b['2.0']:+6.1f}")  # fmt: skip
    save("b4_heard", rows)


if __name__ == "__main__":
    main()
