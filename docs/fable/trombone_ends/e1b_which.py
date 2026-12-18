"""Check 1b: the player's tongued G4 after F4 with one thing changed at a time (the steepening,
the stop's length, the first note's tension, the breath through the stop).

    .venv/Scripts/python.exe docs/fable/trombone_ends/e1b_which.py
"""

from __future__ import annotations

import numpy as np
from common import FS_SIM, controls, line, pitch_cents, run, save, tb


def play(dyn: str, nl: float, edit=None, gap: float = 0.0) -> dict:
    spec = [("F4", 0.6, dyn, "t")]
    if gap:
        spec.append(("-", gap, dyn, "t"))
    spec.append(("G4", 0.6, dyn, "t"))
    ln = line(spec)
    ctl, ext, emb = controls(ln)
    t0 = ln[-1].onset_s
    if edit:
        edit(ctl, ext, t0)
    out = run(ctl, ext, emb, nl=nl)
    g = ln[-1]
    return {"cents": pitch_cents(out, g.midi, g.onset_s + 0.3 * g.dur_s, g.onset_s + 0.9 * g.dur_s)}


def stop_longer(extra_s: float):
    """The tongue closes ``extra_s`` earlier (the first note shorter), all else as played."""

    def edit(ctl, ext, t0):
        i = np.flatnonzero((ctl.tongue > 0.5) & (np.arange(ctl.tongue.size) < int(t0 * FS_SIM)))
        # the stop before the last onset: its first sample
        k = i[-1]
        while k > 0 and ctl.tongue[k - 1] > 0.5:
            k -= 1
        a = max(k - int(extra_s * FS_SIM), 0)
        ctl.tongue[a:k] = 1.0

    return edit


def accent(db: float, hold_s: float, fall_s: float):
    """The breath ``db`` over the note's for ``hold_s`` from the tongue's release, falling to
    the note's over ``fall_s`` (a tongued start's puff)."""

    def edit(ctl, ext, t0):
        t = np.arange(ctl.mouth_pa.size) / FS_SIM
        rel = t0 - 0.03
        g = 10 ** (db / 20)
        env = np.interp(t, [rel - 0.03, rel - 0.02, rel + hold_s, rel + hold_s + fall_s],
                        [1.0, g, g, 1.0])  # fmt: skip
        ctl.mouth_pa *= env

    return edit


def main() -> None:
    rows = []
    for dyn in ("p", "mf"):
        for nl in (1.0, 0.0):
            r = play(dyn, nl)
            rows.append({"case": "as played", "dyn": dyn, "nl": nl, **r})
            print(rows[-1])
        for extra in (0.03, 0.06, 0.10, 0.15):
            r = play(dyn, 1.0, stop_longer(extra))
            rows.append({"case": f"stop +{int(extra * 1000)} ms", "dyn": dyn, "nl": 1.0, **r})
            print(rows[-1])
        for db, hold, fall in ((3, 0.03, 0.05), (6, 0.03, 0.05), (6, 0.06, 0.10), (9, 0.03, 0.05),
                               (9, 0.06, 0.10), (12, 0.06, 0.10)):  # fmt: skip
            r = play(dyn, 1.0, accent(db, hold, fall))
            rows.append({"case": f"accent +{db} dB {int(hold * 1e3)}+{int(fall * 1e3)} ms",
                         "dyn": dyn, "nl": 1.0, **r})  # fmt: skip
            print(rows[-1])
    save("e1b_which", rows)
    _ = tb


if __name__ == "__main__":
    main()
