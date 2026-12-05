"""The references reverse-engineered (docs/strings/HARP_REFERENCE_ANALYSIS_HANDOFF.md steps 2-3):
the decay maps, the room, the loss laws, the body's share, the plucking position, the transfer
H(f), beats and glides. Reads the atlas (scripts/strings/harp_reference_atlas.py) and the model's
own decays (the coupled harp's items: no render), writes reports/strings/harp/reference/
reverse.json and the figures.

    python scripts/strings/harp_reference_reverse.py     (~1 min; the coupled harp ~15 s)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

import json  # noqa: E402
import math  # noqa: E402
from collections import defaultdict  # noqa: E402

import numpy as np  # noqa: E402

from tutti.core.common import REPO  # noqa: E402
from tutti.strings.harp import coupled as hc  # noqa: E402
from tutti.strings.harp import strings as hs  # noqa: E402

REF = REPO / "reports" / "strings" / "harp" / "reference"
ATLAS = REF / "atlas"
LABELS = hc.labels()


def load(src: str) -> list[dict]:
    p = ATLAS / f"{src}.json"
    return json.loads(p.read_text(encoding="utf-8"))["notes"] if p.is_file() else []


# --- the model's own decays (no render) ---------------------------------------------------------


def model_items() -> dict:
    """Per string label: n, f, sigma_string, sigma_body for both polarizations (in-plane 0,
    sideways 1), from the coupled harp's diagonal (each item with its body coupling)."""
    c = hc.coupled()
    it = c.items
    s_tot = -c.s_items.real
    out = {}
    for i, lab in enumerate(LABELS):
        rec = {}
        for pol in (0, 1):
            k = it.of(i, pol)
            rec[pol] = {
                "n": it.n[k].astype(int).tolist(),
                "f": (it.omega[k] / (2 * math.pi)).tolist(),
                "sigma_string": it.sigma[k].tolist(),
                "sigma_body": (s_tot[k] - it.sigma[k]).tolist(),
            }
        out[lab] = rec
    return out


def decay_table(notes: list[dict], dyn: str | None = None, n_max: int = 30) -> dict:
    """label -> {n: sigma} (single-line fits with >= 10 dB fall), one dynamic or all averaged
    (geometric mean)."""
    acc = defaultdict(lambda: defaultdict(list))
    for e in notes:
        if dyn is not None and e["dyn"] != dyn:
            continue
        if not e.get("in_tuning", True):
            continue
        for p in e["note"]["partials"]:
            if p["sigma"] is None or p["fall_db"] < 10 or p["n"] > n_max or p["sigma"] <= 0:
                continue
            acc[e["string"]][p["n"]].append(p["sigma"])
    return {
        lab: {n: float(np.exp(np.mean(np.log(v)))) for n, v in d.items()} for lab, d in acc.items()
    }


REGISTERS = [
    ("top 00-6 (nylon)", 0, 8),
    ("upper 7-13", 8, 15),
    ("upper-middle 14-20", 15, 22),
    ("middle 21-27", 22, 29),
    ("low middle 28-33", 29, 35),
    ("wound 34-45", 35, 47),
]  # by index into LABELS ('00', '0', ..., '45')


def register_of(i: int) -> str:
    return next(r[0] for r in REGISTERS if r[1] <= i < r[2])


def rates(notes: list[dict], dyns: tuple, key: str, n_max: int = 8) -> dict:
    """label -> {n: geometric mean of ``key`` over the dynamics}; out-of-tuning notes count for
    their nearest string."""
    acc = defaultdict(lambda: defaultdict(list))
    for e in notes:
        if e["dyn"] not in dyns:
            continue
        for p in e["note"]["partials"]:
            v = p.get(key)
            if v is None or v <= 0 or p["n"] > n_max:
                continue
            acc[e["string"]][p["n"]].append(v)
    return {
        lab: {n: float(np.exp(np.mean(np.log(v)))) for n, v in d.items()} for lab, d in acc.items()
    }


def loss_parts(label: str, n_max: int = 8) -> dict:
    """The model's string loss split: sigma_air, sigma_bend (1/s) per partial n."""
    s = hs.string(label)
    air = hs.load()["air"]
    n = np.arange(1, n_max + 1, dtype=float)
    f = s.mode_hz(n)
    eta_all = s.loss_factor(f, n, air)
    eta_air = s.loss_factor(f, n, air) - s.loss_factor(f, n, {**air, "density_kg_m3": 0.0})
    return {
        "f": f,
        "air": math.pi * f * eta_air,
        "bend": math.pi * f * (eta_all - eta_air),
    }


# the late rates: the references whose notes outlast 1.8 s, per source and dynamic
LATE_SETS = (("tub_front", ("ff",)), ("tub_front", ("pp",)), ("rwc", ("M", "F")), ("rwc", ("P",)))
EARLY_SETS = (("tub_front", ("ff",)), ("rwc", ("F",)), ("tub_front", ("pp",)), ("rwc", ("P",)))


def late_points(mi: dict) -> list[dict]:
    """Every (string, partial, source) late rate with the model's parts beside it."""
    pts = []
    for src, dyns in LATE_SETS:
        tab = rates(load(src), dyns, "sigma_from_1s")
        for lab, d in tab.items():
            lp = loss_parts(lab)
            m = mi[lab]
            for n, v in d.items():
                k = n - 1
                pts.append(
                    {
                        "src": f"{src} {'/'.join(dyns)}",
                        "label": lab,
                        "i": LABELS.index(lab),
                        "material": hs.string(lab).material,
                        "n": n,
                        "f": float(lp["f"][k]),
                        "real": v,
                        "air": float(lp["air"][k]),
                        "bend": float(lp["bend"][k]),
                        "body_side": float(max(m[1]["sigma_body"][k], 0.0)),
                        "body_in": float(max(m[0]["sigma_body"][k], 0.0)),
                    }
                )
    return pts


def fit_law(pts: list[dict], hold_out: str | None = None) -> dict:
    """Per material: real_late ~ a sigma_air + b sigma_bend + the model's sideways body share,
    least squares on log, a and b on 0.02-20 (a grid, then refined). With ``hold_out``, fitted
    without that source and scored on it."""
    from scipy.optimize import minimize

    out = {}
    for mat in ("nylon", "gut", "wound"):
        tr = [p for p in pts if p["material"] == mat and p["src"] != hold_out]
        te = [p for p in pts if p["material"] == mat and p["src"] == hold_out]
        if len(tr) < 4:
            continue
        r = np.log([p["real"] for p in tr])
        A = np.array([[p["air"], p["bend"], p["body_side"]] for p in tr])

        def cost(q, A=A, r=r):
            a, b = np.exp(q)
            return float(np.sum((np.log(A[:, 0] * a + A[:, 1] * b + A[:, 2]) - r) ** 2))

        grid = np.log(np.geomspace(0.02, 20, 31))
        q0 = min(((x, y) for x in grid for y in grid), key=lambda q: cost(np.array(q)))
        res = minimize(cost, np.array(q0), method="Nelder-Mead")
        a, b = (float(v) for v in np.exp(res.x))
        resid = np.sqrt(res.fun / len(tr))
        model_ratio = np.exp(np.median(r - np.log(A[:, 0] + A[:, 1] + A[:, 2])))
        rec = {
            "air_scale": a,
            "bend_scale": b,
            "rms_log": float(resid),
            "rms_factor": float(math.exp(resid)),
            "points": len(tr),
            "real_over_model_median": float(model_ratio),
        }
        if te:
            rt = np.log([p["real"] for p in te])
            At = np.array([[p["air"], p["bend"], p["body_side"]] for p in te])
            rec["held_out"] = {
                "source": hold_out,
                "points": len(te),
                "rms_factor": float(
                    math.exp(np.sqrt(np.mean((np.log(At @ [a, b, 1.0]) - rt) ** 2)))
                ),
            }
        out[mat] = rec
    return out


def early_points(mi: dict, law: dict) -> list[dict]:
    """The in-plane body loss the early rates ask for: real_early - (the fitted string law), set
    against the model's in-plane body share."""
    pts = []
    for src, dyns in EARLY_SETS:
        tab = rates(load(src), dyns, "sigma_0_300")
        for lab, d in tab.items():
            mat = hs.string(lab).material
            if mat not in law:
                continue
            lp = loss_parts(lab)
            a, b = law[mat]["air_scale"], law[mat]["bend_scale"]
            m = mi[lab]
            for n, v in d.items():
                k = n - 1
                own = a * lp["air"][k] + b * lp["bend"][k]
                pts.append(
                    {
                        "src": f"{src} {'/'.join(dyns)}",
                        "label": lab,
                        "i": LABELS.index(lab),
                        "n": n,
                        "f": float(lp["f"][k]),
                        "real_early": v,
                        "string_own_fitted": float(own),
                        "body_needed": float(v - own),
                        "body_model_in": float(max(m[0]["sigma_body"][k], 1e-4)),
                        "model_total_in": float(m[0]["sigma_string"][k] + m[0]["sigma_body"][k]),
                    }
                )
    return pts


def per_register(pts: list[dict], key, by_src: bool = True) -> dict:
    acc = defaultdict(list)
    for p in pts:
        acc[(p["src"] if by_src else "", register_of(p["i"]))].append(key(p))
    return {
        f"{s} | {r}".strip(" |"): {
            "median": float(np.median(v)),
            "q25": float(np.percentile(v, 25)),
            "q75": float(np.percentile(v, 75)),
            "n": len(v),
        }
        for (s, r), v in sorted(acc.items())
    }


def main() -> None:
    mi = model_items()
    (REF / "model_items.json").write_text(json.dumps(mi), encoding="utf-8", newline="\n")
    pts = late_points(mi)
    law = fit_law(pts)
    holds = {src: fit_law(pts, hold_out=src) for src in {p["src"] for p in pts}}
    early = early_points(mi, law)
    out = {
        "late_points": len(pts),
        "late_real_over_model": per_register(
            pts, lambda p: p["real"] / (p["air"] + p["bend"] + p["body_side"])
        ),
        "string_law_fit": law,
        "string_law_hold_outs": holds,
        "early_real_over_model_in_plane": per_register(
            early, lambda p: p["real_early"] / p["model_total_in"]
        ),
        "body_needed_over_model": per_register(
            [p for p in early if p["body_needed"] > 0],
            lambda p: p["body_needed"] / p["body_model_in"],
        ),
        "body_needed_abs": per_register(early, lambda p: p["body_needed"]),
        "early_points": early,
    }
    (REF / "reverse.json").write_text(
        json.dumps(out, indent=1, default=float), encoding="utf-8", newline="\n"
    )
    print(
        json.dumps({k: v for k, v in out.items() if k != "early_points"}, indent=1, default=float)
    )


if __name__ == "__main__":
    main()
