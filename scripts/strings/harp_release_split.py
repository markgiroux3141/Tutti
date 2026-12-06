"""Leads C and D of docs/strings/HARP_DARKER_RICHER_HANDOFF.md: measurements, no model change.

- ``decay``: the middle strings' partials 1-3 (strings 22-33), each decay split into the air's and
  the bending's (the string's own law, ``strings.loss_factor``) and the body's (the coupling on the
  diagonal, ``coupled.coupled``'s s_items minus the string's own), with the coupled mode's own
  decay (the eigenvalue whose shape is mostly that item) -> ``decay_split.json``;
- ``partials``: E3 (string 28) and B3 (24): the bridge force's partials 1-8 of the finger's release
  (from the release's modes, both polarizations) against the sound's (through the box, measured as
  the real notes) and the real notes' -> ``e3_split.json``.

    uv run python scripts/strings/harp_release_split.py [decay] [partials]   (~2 min each)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import FS, REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import finger as hf  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harp_attacks as ha  # noqa: E402

OUT = REPO / "reports" / "strings" / "harp" / "release"
LN = 3 * math.log(10)


def _t60(sig: float) -> float:
    return LN / sig if sig > 0 else float("inf")


def decay() -> dict:
    c = hc.coupled()
    it = c.items
    labs = hc.labels()
    air = hs.load()["air"]
    right = c.right.tocsr()
    out = {}
    for lab in [str(i) for i in range(22, 34)]:
        s = hs.string(lab)
        si = labs.index(lab)
        for n in (1, 2, 3):
            f = float(s.mode_hz(n))
            k = n * math.pi / s.length_m
            eta = s.loss_factor(np.array([f]), np.array([n]), air)[0]
            lam_b = s.ei * k * k / (s.tension_n + s.ei * k * k)
            sig_bend = math.pi * f * lam_b * s.eta_e
            row = {
                "f_hz": round(f, 1),
                "sig_air": math.pi * f * eta - sig_bend,
                "sig_bend": sig_bend,
            }
            for pol, name in ((hc.IN_PLANE, "in"), (hc.SIDEWAYS, "side")):
                a = int([j for j in it.of(si, pol) if it.n[j] == n][0])
                row[f"sig_body_{name}"] = -(c.s_items[a].real + it.sigma[a])
                rr = right.getrow(a)
                j = int(rr.indices[np.argmax(np.abs(rr.data))])
                row[f"sig_mode_{name}"] = -c.lam[j].real
                row[f"mode_share_{name}"] = float(
                    np.abs(rr.data).max() ** 2 / np.sum(np.abs(rr.data) ** 2)
                )
            out[f"{lab} n{n}"] = row
            print(
                f"{lab} n{n} {f:7.1f} Hz: T60 air {_t60(row['sig_air']):5.1f}"
                f" bend {_t60(sig_bend):7.0f} | body in {_t60(row['sig_body_in']):6.1f}"
                f" | coupled in {_t60(row['sig_mode_in']):5.1f}"
                f" side {_t60(row['sig_mode_side']):5.1f} s",
                flush=True,
            )
    return out


def partials() -> dict:
    names = {"28": "E3", "24": "B3"}
    res = {}
    for lab, name in names.items():
        s = hs.string(lab)
        m = s.modes()
        n = np.arange(1, 9)
        ideal = np.abs(np.sin(n * math.pi * hf.plucking_position(lab))) / n
        res[f"{lab} ideal point pluck"] = (20 * np.log10(ideal / ideal[0])).round(1).tolist()
        for dyn in ("p", "mf", "f"):
            w = hf.play(m, hf.DYNAMICS[dyn])
            z = w.q - 1j * (w.v + m.sigma * w.q) / m.omega_d
            amp = np.sqrt(np.sum(np.abs(m.bridge_force_gain()[None, :] * z) ** 2, axis=0))
            perf = hc.perform([hc.FingerAt(0.05, lab, hf.DYNAMICS[dyn])], 1.0)
            res[f"{lab} {dyn}"] = {
                "force": (20 * np.log10(amp[:8] / amp[0])).round(1).tolist(),
                "sound": ha.measure(hc.sound(perf), s.frequency_hz, FS)["partials_db_re_1"],
            }
            print(lab, dyn, res[f"{lab} {dyn}"], flush=True)
        for k, y in [(f"VCSL {d}", ha.vcsl(name, d)) for d in ("mf", "f")] + [
            (f"RWC {d}", ha.rwc(lab, d)) for d in ("P", "M", "F")
        ]:
            if y is not None:
                res[f"{lab} {k}"] = ha.measure(y[: int(1.5 * FS)], s.frequency_hz, FS)[
                    "partials_db_re_1"
                ]
    return res


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for which in sys.argv[1:] or ["decay", "partials"]:
        res = {"decay": decay, "partials": partials}[which]()
        name = "decay_split.json" if which == "decay" else "e3_split.json"
        (OUT / name).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
