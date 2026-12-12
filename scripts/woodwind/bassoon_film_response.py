"""What the gap's squeeze film does to the reed's small-signal response (LEDGER B-172).

The onset's condition (reports/woodwind/bassoon/hb/README.md sections 2 and 8, LEDGER B-126):
the reed's response must lag at 2 f1 (a pure 0.25 ms delay, 24-27 deg there, starts C3-D3
first; the real reed's measured lag is 15-35 deg). The film's squeeze (``ShellReed.film_rows``,
its damping matrix ``_film_B``: the force on the reduced coordinates per unit velocity) is a
damper between the blades. Its lag is read here without playing: the slit's area per pascal of
dp, D(f) = area_r (K - w^2 + i w (C - B))^-1 fp_r, with the contacts held at rest as
``ShellReed.area_response``, at f1, 2 f1 and 3 f1, at film viscosities x1-x1000 (x1 air; a wet
slit's saliva ~x50-170: provisional, model knowledge, saliva ~1-3 mPa s at the film's shear rates
against air's 1.8e-5 Pa s). B is taken at rest and at the blades' static shape under the onset's
breath, contacts free (the gap smaller, the squeeze stronger: an upper bound). References: the
bare reed (no film) and H4's loss x 4 (B-108, falsified for the onset).

    uv run python scripts/woodwind/bassoon_film_response.py --jobs 8
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/woodwind/bassoon/film"
NOTES = ["E2", "G2", "C3", "D3"]
MU_X = [1, 10, 100, 1000]
PM_PA = 1200.0  # the onset sweep's breath where these notes start (B-072, B-113)


def response(sr, freqs_hz, b_mat=None, c_scale: float = 1.0) -> np.ndarray:
    """The slit's area per pascal against frequency (``ShellReed.area_response`` without the lips'
    bodies), the film's squeeze damping -B added (the step's force is +B v)."""
    held = np.flatnonzero(sr.rest["act"][sr.c_vert]) if sr._has_lam0 else []
    pa = sr.p_c[held]
    out = []
    for f in np.atleast_1d(freqs_hz):
        o = 2 * math.pi * f
        a = np.diag(sr.omega**2 - o * o + 1j * o * c_scale * sr.c).astype(complex)
        if len(held):
            kc = sr.k_contact_n_m + 1j * o * sr.c_contact[held]
            a += pa.T @ (kc[:, None] * pa)
        if b_mat is not None:
            a -= 1j * o * b_mat
        out.append(sr.area_r @ np.linalg.solve(a, sr.fp_r))
    return np.array(out)


def squeeze_b(sr, q: np.ndarray) -> np.ndarray:
    """The film's squeeze damping matrix at the blades' shape q (v = 0), the flow at PM_PA into a
    held reed pressure of 0 (``film_flow`` with kp0 = 0)."""
    sr.reset()
    sr.q = q.copy()
    sr.film_flow(PM_PA, 0.0, 0.0)
    return np.array(sr._film_B)


def one(args: tuple) -> dict:
    note, mu_x = args
    import bassoon_b3 as b3
    import bassoon_human_loop as hl

    reed = f"film_mu{mu_x}"
    m = b3.midi(note)
    lip_n = hl.player_lip_n(b3.lip_force_n(m, "pp", "paired"), reed)
    sr, _ = hl._setup(note, lip_n, reed)
    f1 = b3.hz(m)
    fr = np.array([f1, 2 * f1, 3 * f1])
    # the static shape under the onset's breath (contacts left free: an upper bound on the closing)
    q_pm = sr.fp_r * PM_PA / np.maximum(sr.omega**2, 1e-30)
    out = {"note": note, "mu_x": mu_x, "f1_hz": f1}
    for tag, q in (("rest", np.zeros(sr.nr)), ("pm", q_pm)):
        b = squeeze_b(sr, q)
        sh = sr.f_g0.shape
        h = 2.0 * (sr.f_g0 + (sr.f_P @ q).reshape(sh))
        d = response(sr, fr, b)
        d0 = response(sr, [1.0], b)[0]
        open_tip = h[0][h[0] > 0]
        out[tag] = {
            "gap_tip_mm_median": float(np.median(open_tip) * 1e3) if open_tip.size else 0.0,
            "lag_deg": [float(-np.degrees(np.angle(x / d0))) for x in d],
            "gain": [float(abs(x / d0)) for x in d],
            "b_norm": float(np.abs(b).max()),
        }
    if mu_x == MU_X[0]:  # the references, on the same reed: no film, H4's loss x 4
        d0 = response(sr, [1.0])[0]
        dn = response(sr, fr)
        d4 = response(sr, fr, c_scale=4.0)
        d40 = response(sr, [1.0], c_scale=4.0)[0]
        out["bare"] = {"lag_deg": [float(-np.degrees(np.angle(x / d0))) for x in dn],
                       "gain": [float(abs(x / d0)) for x in dn]}  # fmt: skip
        out["loss_x4"] = {"lag_deg": [float(-np.degrees(np.angle(x / d40))) for x in d4],
                          "gain": [float(abs(x / d40)) for x in d4]}  # fmt: skip
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--notes", nargs="+", default=NOTES)
    ap.add_argument("--mu-x", type=int, nargs="+", default=MU_X)
    ap.add_argument("--jobs", type=int, default=8)
    a = ap.parse_args()
    tasks = [(n, x) for n in a.notes for x in a.mu_x]
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(one, tasks))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "film_response.json").write_text(json.dumps(rows, indent=1), encoding="utf-8",
                                            newline="\n")  # fmt: skip
    print("note  film      | lag deg at f1 / 2f1 / 3f1 | gain re 1 Hz, f1 / 2f1 / 3f1 | tip gap mm")
    for r in rows:
        if "bare" in r:
            for k in ("bare", "loss_x4"):
                s = r[k]
                print(f"{r['note']:4}  {k:9} | " + " / ".join(f"{x:5.1f}" for x in s["lag_deg"])
                      + " | " + " / ".join(f"{x:5.3f}" for x in s["gain"]))  # fmt: skip
        for tag in ("rest", "pm"):
            s = r[tag]
            print(f"{r['note']:4}  x{r['mu_x']:<4}{tag:4} | "
                  + " / ".join(f"{x:5.1f}" for x in s["lag_deg"]) + " | "
                  + " / ".join(f"{x:5.3f}" for x in s["gain"])
                  + f" | {s['gap_tip_mm_median']:.3f}")  # fmt: skip


if __name__ == "__main__":
    main()
