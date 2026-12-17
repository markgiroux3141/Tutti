"""The lip's small-signal loop gain on each partial of the open tuba as the lips rise
(docs/fable/TUBA_SLURS_FABLE.md, the diagnosis): ``lip_soft.small_signal`` / ``modes`` (the
trumpet's linear tools, which take any ``lips.Lip``) on the tuba's played tube
(``tuba_bore.z_in``, the solved bell as the end).

For a note at its own tension and breath (``tuba_player``'s, at a velocity) and the lips
``c`` cents over that tension: every zero-phase crossing of the loop cup -> lips -> flow -> cup
with its gain (over 1: it grows from rest), named by the partial it lies nearest.

    .venv/Scripts/python.exe scripts/brass/fable_tuba_linear.py [--note D3] [--vel 0.5]
        [--lip '{"swing_ratio": 0.8}'] [--floor 3.0]

-> prints; reports/brass/tuba2/fable_slurs/linear_<note>_<tag>.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_bore as tb  # noqa: E402
from tutti.brass import tuba_horn as th  # noqa: E402
from tutti.brass import tuba_player as tp  # noqa: E402
from tutti.brass.brass import hz  # noqa: E402
from tutti.brass.trumpet_player import LineNote  # noqa: E402

OUT = ROOT / "reports" / "brass" / "tuba2" / "fable_slurs"
F = np.arange(20.0, 900.0, 0.25)
_Z: dict = {}


def z_open(keys=()) -> np.ndarray:
    """The played tube's input impedance with ``keys`` down (cached in the process and on disk)."""
    keys = tuple(keys)
    if keys in _Z:
        return _Z[keys]
    path = OUT / f"z_{'open' if not keys else ''.join(map(str, keys))}.npy"
    if path.exists():
        z = np.load(path)
    else:
        t, horn, _rad = tp.played()
        z = tb.z_in(horn, th.keys_down(keys, t), F)
        OUT.mkdir(parents=True, exist_ok=True)
        np.save(path, z)
    _Z[keys] = z
    return z


def peaks(z: np.ndarray) -> list[tuple[float, float]]:
    a = np.abs(z)
    return [(float(F[i]), float(a[i])) for i in range(1, a.size - 1)
            if a[i] > a[i - 1] and a[i] >= a[i + 1] and a[i] > 0.15 * a.max()]  # fmt: skip


def played(name: str, vel: float) -> tuple[float, float]:
    """(the lips' resonance, the breath) a held note is played with (``tuba_player``, PLAIN)."""
    m = tuba.midi_of(name)
    ctl = tp.controls([LineNote(m, 0.1, 1.0, False, vel)], None, tp.PLAIN, 1)
    k = int(0.6 * tp.FS_SIM)
    return float(ctl.lip_hz[k]), float(ctl.mouth_pa[k])


def lip_at(base, f_lip: float, floor: float):
    """The lip as a value at this tension: the mass max(the law, the floor)."""
    return replace(base, mu_hz=0.0, mu=max(floor, base.mu_hz / max(f_lip, 1.0)))


def gains(base, floor: float, f_lip: float, pm: float, z: np.ndarray, pk) -> dict:
    """{partial number: (gain, frequency)} of the growing or decaying loop modes, each at the
    peak it lies nearest (the strongest when two)."""
    ms, s = ls.modes(lip_at(base, f_lip, floor), f_lip, pm, z, F)
    out: dict = {}
    for m in ms or []:
        n = int(np.argmin([abs(math.log(m.f_hz / f)) for f, _a in pk])) + 1
        if n not in out or m.gain > out[n][0]:
            out[n] = (round(m.gain, 2), round(m.f_hz, 1), round(m.lip_deg))
    return out, s


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--note", default="D3")
    ap.add_argument("--vel", type=float, default=0.5)
    ap.add_argument("--lip", default="{}")
    ap.add_argument("--floor", type=float, default=th.MU_FLOOR_KG_M2)
    ap.add_argument("--tag", default="played")
    a = ap.parse_args()
    base = replace(th.LIP, **json.loads(a.lip))
    z = z_open()
    pk = peaks(z)
    print(
        "the open tube's peaks:",
        " ".join(f"{k + 1}:{f:.1f} Hz ({v / 1e6:.0f} M)" for k, (f, v) in enumerate(pk[:13])),
    )
    f0, pm = played(a.note, a.vel)
    note = hz(tuba.midi_of(a.note))
    n0 = int(np.argmin([abs(math.log(note / f)) for f, _a in pk])) + 1
    print(
        f"{a.note}: partial {n0}, lips {f0:.1f} Hz ({f0 / note:.3f} x the note), breath "
        f"{pm:.0f} Pa, lip {json.loads(a.lip)}, floor {a.floor}"
    )
    cols = list(range(max(1, n0 - 2), n0 + 4))
    print("lips c  a_eq mm " + " ".join(f"   P{n}: gain  Hz  deg" for n in cols))
    rows = []
    for c in range(-300, 901, 50):
        fl = f0 * 2 ** (c / 1200)
        g, s = gains(base, a.floor, fl, pm, z, pk)
        rows.append({"c": c, "a_eq_mm": round(s.a_eq * 1e3, 3), "gains": g})
        print(
            f"{c:6d}  {s.a_eq * 1e3:6.2f}  "
            + " ".join(
                f"{g[n][0]:9.2f} {g[n][1]:6.1f} {g[n][2]:4d}" if n in g else " " * 21 for n in cols
            )
        )
    (OUT / f"linear_{a.note.replace('#', 's')}_{a.tag}.json").write_text(
        json.dumps({"note": a.note, "vel": a.vel, "lip": json.loads(a.lip), "floor": a.floor,
                    "lip_hz": f0, "mouth_pa": pm, "rows": rows}, indent=1),
        encoding="utf-8", newline="\n")  # fmt: skip


if __name__ == "__main__":
    main()
