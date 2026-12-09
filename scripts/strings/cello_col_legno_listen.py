"""Col legno for the ear (docs/strings/CELLO_PLAN.md "Col legno"), -20 LUFS, dry, seed 7:
``battuto_ostinato`` (an invented mf figure: eighths at 132 bpm over the G, D and C strings),
``battuto_notes`` (A2, C3, E3, A3, E4 at mf, 0.6 s apart) beside ``real_battuto_notes`` (the
Philharmonia cellist's same five, 0.6 s apart). The struck stick runs on the Python reference.
``tratto_line`` and ``ordinary_line`` (the articulations' C-major line at mf, col legno tratto and
ordinary) beside ``real_tratto_phrase`` (his phrase).

    OPENBLAS_NUM_THREADS=1 PYTHONPATH=. .venv/Scripts/python.exe
        scripts/strings/cello_col_legno_listen.py [--only tratto_line ...]

-> reports/strings/cello/articulations/col_legno/listen/
"""

from __future__ import annotations

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
OUT = ROOT / "reports" / "strings" / "cello" / "articulations" / "col_legno" / "listen"
NOTES = (45, 48, 52, 57, 64)
GAP_S = 0.6
OSTINATO = (43, 43, 43, 43, 50, 50, 48, 46, 45, 45, 43, 43, 38, 38, 43, 43)


TAKES = ("battuto_ostinato", "battuto_notes", "tratto_line", "ordinary_line")


def _take(name: str) -> tuple[str, np.ndarray]:
    from tutti.strings.violin import cello as ce
    from tutti.woodwind.air import Event

    if name in ("tratto_line", "ordinary_line"):  # a note a beat at 84 bpm, a bow each
        import cello_articulations as ca

        from tutti.strings.violin import score

        step = 60 / 84
        ev = []
        for k, nm in enumerate(ca.PHRASE):
            m = score.midi(nm)
            ev += [Event(0.2 + k * step, m, True, 0.5), Event(0.2 + (k + 0.97) * step, m, False)]
        dur = max(e.t_s for e in ev) + 0.8
        ctl = ce.perform(ev, dur, seed=7)
        out = ce.simulate(ctl, tratto=name == "tratto_line")
        return name, ce.to_wav(np.asarray(out["radiated"], float), 48000)
    if name == "battuto_ostinato":
        step = 60 / 132 / 2
        ev = []
        for k, m in enumerate(OSTINATO):
            ev += [Event(0.2 + k * step, m, True, 0.5), Event(0.2 + (k + 0.9) * step, m, False)]
        dur = 0.2 + len(OSTINATO) * step + 1.0
    else:
        ev = []
        for k, m in enumerate(NOTES):
            ev += [Event(0.2 + k * GAP_S, m, True, 0.5), Event(0.2 + (k + 0.95) * GAP_S, m, False)]
        dur = 0.2 + len(NOTES) * GAP_S + 0.6
    ctl = ce.perform(ev, dur, seed=7, battuto=[(0.0, dur + 1.0)])
    return name, ce.to_wav(np.asarray(ce.simulate(ctl)["radiated"], float), 48000)


def real_notes() -> np.ndarray:
    import cello_col_legno_ref as ref

    from tutti.strings.violin import philharmonia as ph

    by_midi = {s.midi: s for s in ph.samples("arco-col-legno-battuto", "mezzo-forte", "cello")}
    out = []
    for m in NOTES:
        x, fs = ph.load(by_midi[m])
        x = np.asarray(x, float)
        if int(fs) != 48000:
            x = signal.resample_poly(x, 48000, int(fs))
        a = max(ref.onset(x, 48000.0) - int(0.005 * 48000), 0)
        seg = np.zeros(int(GAP_S * 48000))
        y = x[a : a + seg.size]
        seg[: y.size] = y
        out.append(seg)
    return np.concatenate([np.zeros(int(0.2 * 48000)), *out, np.zeros(int(0.6 * 48000))])


def real_tratto() -> np.ndarray:
    from tutti.strings.violin import philharmonia as ph

    s = ph.samples("arco-col-legno-tratto", None, "cello")[0]
    x, fs = ph.load(s)
    x = np.asarray(x, float)
    return signal.resample_poly(x, 48000, int(fs)) if int(fs) != 48000 else x


def main() -> None:
    import fable_cello_listen as li

    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=list(TAKES))
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    li.OUT = OUT
    with ProcessPoolExecutor(4) as ex:
        for name, x in ex.map(_take, a.only):
            li.write(name, x)
            print(name)
    if "battuto_notes" in a.only:
        li.write("real_battuto_notes", real_notes())
    if "tratto_line" in a.only:
        li.write("real_tratto_phrase", real_tratto())


if __name__ == "__main__":
    main()
