"""Where the deep reed's fizz is made (reports/woodwind/bassoon/hb/README.md section 10): one note
played as the practising player's ff reference (bassoon_practice_live.session, mode 'ff'), its
traces captured, and the harmonics' power per band re < 500 Hz of each factor of the reed's flow
q = S v (S the slit's area, v = sqrt(2 dp / rho) its speed from the drop dp), of the mouthpiece
pressure and of the radiated sound. The players' ff (TinySOL..Iowa) is the radiated's bar. If S
carries the 1.4-4 kHz plateau the reed's motion makes it; if v, the pressure across the slit; if
neither and q does, their product (the slit's corners).

    uv run python scripts/woodwind/bassoon_fizz_split.py D2 [LIP_LOSS]       # ~2 min
    uv run python scripts/woodwind/bassoon_fizz_split.py D2 '{"film_rows": 4, "body": null}'
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import numpy as np  # noqa: E402


def main() -> None:
    import bassoon_b3 as b3
    import bassoon_practice_live as pl

    note = sys.argv[1] if len(sys.argv) > 1 else "D2"
    arg = sys.argv[2] if len(sys.argv) > 2 else "0"
    mode = sys.argv[3] if len(sys.argv) > 3 else "ff"  # or ff_mf: the ff breath on the mf lips
    struct = (
        json.loads(arg) if arg.startswith("{") else ({"lip_loss": float(arg)} if float(arg) else {})
    )
    if struct.get("film_rows"):  # the gap's film needs its flow law hooked into simulate
        import bassoon_human_loop  # noqa: F401
    tag = arg if not arg.startswith("{") else "_".join(f"{k}{v}" for k, v in struct.items())
    cap = []
    inner = b3.play

    def play(*a, **k):
        r = inner(*a, **k)
        cap.append(r)
        return r

    b3.play = play
    out = pl.session((note, mode, None, 0, 0.0, 10.75, None, "pp", struct))
    r = cap[0]
    fs = b3.FS_SIM
    i0 = int(0.6 * fs)
    s = np.asarray(r["reed_s0_full"], float)[i0:]
    q = np.asarray(r["flow_full"], float)[i0:]
    p = np.asarray(r["mouthpiece_full"], float)[i0:]
    # the slit's speed from the drop across it (Bernoulli's, signed; defined while shut too): its
    # square root has a cusp where the drop changes sign (the flow reversing)
    dp = float(r["pm_pa"]) - p
    v = np.sign(dp) * np.sqrt(2 * np.abs(dp) / 1.2)
    reverse = float(np.mean((dp < 0) & (s > 0.01 * np.median(s))))
    f0 = out.get("f0_hz", b3.hz(b3.midi(note)))
    rows = {}
    for name, x in (("S (area)", s), ("v (drop)", v), ("q (flow)", q), ("p (mouthpiece)", p)):
        bd = pl.harm_bands(x, fs, f0)
        rows[name] = [round(b - bd[0], 1) for b in bd[1:]]
    # open loop, the slit's shutting corner rounded (S -> sqrt(S^2 + e^2) - e, e a share of the
    # median opening): how much of q's top the corner makes (the loop's answer not included)
    bq = pl.harm_bands(s * v, fs, f0)
    for e in (0.02, 0.05, 0.1, 0.2):
        ee = e * np.median(s)
        bd = pl.harm_bands((np.sqrt(s * s + ee * ee) - ee) * v, fs, f0)
        rows[f"S v, corner {e:g}"] = [round(b - a, 1) for a, b in zip(bq[1:], bd[1:], strict=True)]
    rows["radiated"] = [round(t, 1) for t in out["tilt_db"]]
    rows["players' ff"] = [
        [round(lo + pl.TILT_SLACK_DB, 1), round(hi - pl.TILT_SLACK_DB, 1)]
        for lo, hi in pl.tilt_target(note, "ff")
    ]
    shut = float(np.mean(s < 0.01 * np.median(s)))
    print(f"{note} {mode}, {struct}: bands re < 500 Hz (0.5-1, 1-1.4, 1.4-2, 2-4 kHz); "
          f"shut {shut:.2f}, reversed while open {reverse:.2f}")  # fmt: skip
    for k, b in rows.items():
        print(f"  {k:16s} {b}")
    path = ROOT / f"reports/woodwind/bassoon/hb/fizz_{note}_{mode}_{tag}.json"
    rows["shut"] = shut
    rows["reversed_open"] = reverse
    path.write_text(json.dumps(rows, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
