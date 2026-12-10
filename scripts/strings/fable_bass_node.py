"""Why the thermal friction law fills the bow-node notch (docs/fable/BASS_TONE_FABLE.md, question 1).

A harmonic with a node under the bow can't be moved by the bow there (the string's admittance at the
bow is ~0 at that frequency), so the friction force's component at it is free, set by the friction
law alone, and it reaches the bridge as a static push shared by the string's two ends: the bridge
gets (1 - beta) of it. With the bow at 1 / 6 the free part of the force is whatever repeats six times
a period: the force's shape INSIDE the slip (the slip lasts a sixth of the period). A friction curve
holds the force flat through the slip (no h6); the thermal law lets it fall as the contact heats
(a sawtooth at 6 f0).

``mechanism``: E2 on the D string, the bow at exactly 1 / 6, no grain or wander (the comb probe's
conditions); the period-averaged friction force, slip and temperature, the bridge force's h6 / h12 /
h18 / h24 against (1 - beta) x the friction force's, per condition. ``contact``: the same with the
contact's heat kernel for smaller discs (the same heat per area: W03's area per newton, split among
the hairs that touch), and W03's law beside g04. ``grain``: the candidates with the grain on, at the
session-3 settings (the motion, the notch, the noise between the harmonics against his).

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_node.py mechanism|contact|grain
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "strings"))
OUT = ROOT / "reports" / "strings" / "bass" / "fable"
NFOLD = 960


def run(job: dict) -> dict:
    """One note. ``job``: name, bow ("full" thermal ribbon, "ribbon" / "point" friction curve),
    ribbon_m, points, contact_n (the heat kernel's disc: W03's radius at this force), law, rosin
    (x the violin's), natural, bow_frac (of the speaking length), force (x the map's), t60_2k."""
    import bass_note_match as nm

    from tutti.strings.bass import bass as db
    from tutti.strings.violin import engine as en
    from tutti.strings.violin import player
    from tutti.strings.violin import violin as vn
    from tutti.woodwind.air import Event

    # every setting set in every job (a pool's processes are reused)
    db.RIBBON_WIDTH_M = job.get("ribbon_m", 0.005)
    vn.RIBBON_POINTS = job.get("points", 4)
    db.THERMAL_FORCE_N = job.get("contact_n", 4.0)
    db.THERMAL_LAW = job.get("law", "g04")
    db.PROFILE["ROSIN_NOISE"] = job.get("rosin", 0.0) * player.ROSIN_NOISE
    t2 = [0.05, 0.38, 0.21, 0.54]
    t2[nm.STRING] = job.get("t60_2k", 0.21)
    db.STRING_T60_F2_S = tuple(t2)
    natural = job.get("natural", False)
    off = nm.MIDI - db.OPEN_MIDI[nm.STRING]
    speaking = db.LENGTH_M * 2 ** (-off / 12) - db.stop_correction_m()(nm.STRING, off)
    beta = job.get("bow_frac", 1 / 6)
    ev = [Event(0.05, nm.MIDI, True, 0.5), Event(nm.SECONDS - 0.3, nm.MIDI, False)]
    ctl, _ = db.perform_plan(
        ev, nm.SECONDS, seed=1, natural=natural, vibrato=False, only_string=nm.STRING
    )
    fs = en.FS_SIM
    seg = slice(int(1.0 * fs), int(2.0 * fs))
    ctl.bow_x_m = ctl.bow_x_m * (beta * speaking / float(np.median(ctl.bow_x_m[seg])))
    ctl.bow_force_n = ctl.bow_force_n * job.get("force", 0.8)
    out = db.simulate(ctl, bow=job.get("bow", "full"))
    f0 = 440 * 2 ** ((nm.MIDI - 69) / 12)
    vb = float(np.median(np.abs(ctl.bow_v_m_s[seg])))
    fn = float(np.median(ctl.bow_force_n[seg, nm.STRING]))
    sgn = np.sign(ctl.bow_v_m_s[seg])
    dv = out["slip"][seg, nm.STRING] * sgn
    motion = db.classify_motion(dv, f0, vb)
    _, hb, nb, _, hp = nm.spectrum(out["bridge_n"][seg], fs, f0)
    _, hb_r, nb_r, _, _ = nm.spectrum(out["radiated"][seg], fs, f0)
    h = nm._db(hp / hp.sum())[:24]
    res = {"job": job, "motion": motion, "beta": beta, "force_n": fn, "speed_m_s": vb,
           "h_db": h.tolist(), "dip6": float(h[5] - 0.5 * (h[4] + h[6])),
           "dip12": float(h[11] - 0.5 * (h[10] + h[12])),
           "nhr": (nm._db(nb_r) - nm._db(hb_r)).tolist()}  # fmt: skip
    # the period's average: each period from one slip's start to the next, on NFOLD phases
    st = db.slip_starts(dv, vb)
    if motion == "helmholtz" and st.size > 20:
        sig = {
            "bow": out["bow_n"][seg, nm.STRING] * sgn,
            "bridge": out["bridge_n"][seg] * sgn,
            "dv": dv,
        }
        if "temperature_k" in out:
            sig["temp"] = out["temperature_k"][seg, nm.STRING]
        ph = np.arange(NFOLD) / NFOLD
        fold = {k: np.zeros(NFOLD) for k in sig}
        for a, b in zip(st[:-1], st[1:], strict=True):
            t = a + ph * (b - a)
            for k, v in sig.items():
                fold[k] += np.interp(t, np.arange(v.size), v)
        for k in fold:
            fold[k] /= st.size - 1
        res["fold"] = {k: v.tolist() for k, v in fold.items()}
        fb, fr = np.fft.rfft(fold["bow"]) / NFOLD * 2, np.fft.rfft(fold["bridge"]) / NFOLD * 2
        res["bow_h"] = [[float(abs(fb[n])), float(np.angle(fb[n]))] for n in range(1, 25)]
        res["bridge_h"] = [[float(abs(fr[n])), float(np.angle(fr[n]))] for n in range(1, 25)]
        slip = fold["dv"] < -0.5 * vb
        res["slip_share"] = float(slip.mean())
        idx = np.flatnonzero(slip)
        if idx.size > 20:
            a, b = idx[0], idx[-1]
            q = max((b - a) // 8, 1)
            res["mu_slip_start"] = float(np.mean(fold["bow"][a + q : a + 2 * q]) / fn)
            res["mu_slip_end"] = float(np.mean(fold["bow"][b - 2 * q : b - q]) / fn)
            if "temp" in fold:
                res["temp_k"] = [float(fold["temp"].min()), float(fold["temp"].max())]
    return res


def _lever(r: dict) -> str:
    """The bridge's node harmonics against (1 - beta) x the friction force's."""
    if "bow_h" not in r:
        return "(not Helmholtz: no period average)"
    parts = []
    for n in (6, 12, 18, 24):
        fb, pb = r["bow_h"][n - 1]
        fr, pr = r["bridge_h"][n - 1]
        pred = (1 - r["beta"]) * fb
        d = (pr - pb + np.pi) % (2 * np.pi) - np.pi
        parts.append(
            f"h{n}: bridge {fr * 1e3:6.1f} mN, lever {pred * 1e3:6.1f} mN ({np.degrees(d):+4.0f} deg)"
        )
    return " | ".join(parts)


def _plot(rows: list[dict], path: Path, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = [r for r in rows if "fold" in r]
    fig, ax = plt.subplots(3, 1, figsize=(9, 9), sharex=True)
    ph = np.arange(NFOLD) / NFOLD
    for r in rows:
        f = r["fold"]
        ax[0].plot(ph, np.array(f["dv"]) / r["speed_m_s"], label=r["job"]["name"])
        ax[1].plot(ph, np.array(f["bow"]) / r["force_n"], label=r["job"]["name"])
        if "temp" in f:
            ax[2].plot(ph, f["temp"], label=r["job"]["name"])
    ax[0].set_ylabel("slip / bow speed")
    ax[1].set_ylabel("friction force / bow force")
    ax[2].set_ylabel("contact temperature, K over ambient")
    ax[2].set_xlabel("period (0: the slip's start)")
    ax[1].legend(fontsize=7)
    ax[0].set_title(title)
    for a in ax:
        a.grid(alpha=0.3)
        a.set_xlim(0, 1)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110)
    plt.close(fig)


def _table(rows: list[dict]) -> None:
    print("name                     | motion | h6 dip h12 dip | slip share | mu in the slip: start -> end | "
          "temp K min..max")  # fmt: skip
    for r in rows:
        mu = f"{r['mu_slip_start']:.2f} -> {r['mu_slip_end']:.2f}" if "mu_slip_start" in r else "-"
        tk = f"{r['temp_k'][0]:.0f}..{r['temp_k'][1]:.0f}" if "temp_k" in r else "-"
        print(f"{r['job']['name']:24} | {r['motion'][:5]:6} | {r['dip6']:+6.1f} {r['dip12']:+6.1f}  |"
              f" {r.get('slip_share', float('nan')):9.3f}  | {mu:28} | {tk}")  # fmt: skip
    for r in rows:
        print(f"{r['job']['name']:24} {_lever(r)}")


MECHANISM = [
    {"name": "thermal ribbon (g04)", "bow": "full"},
    {"name": "thermal one point", "bow": "full", "points": 1},
    {"name": "curve ribbon", "bow": "ribbon"},
    {"name": "curve one point", "bow": "point"},
    # the lever's scaling: the free part of the force goes with the bow force, the sawtooth with the speed
    {"name": "thermal 1pt force x0.5", "bow": "full", "points": 1, "force": 0.4},
    {"name": "thermal 1pt force x1.25", "bow": "full", "points": 1, "force": 1.0},
]
# the heat kernel's disc: W03's radius 250 um x sqrt(force). 4 N: today's (0.5 mm, the whole bow force
# on one disc); 1 N: a ribbon point's share (4 points); 0.25, 0.044, 0.01 N: one of 16, ~90 (a single
# layer of 0.2 mm hairs across 18 mm) and ~400 contacts
CONTACT = [
    {"name": f"{law} disc {c} N", "bow": "full", "points": 1, "contact_n": c, "law": law}
    for law in ("g04", "w03")
    for c in (4.0, 1.0, 0.25, 0.044, 0.01)
]
# the grain on, the 18 mm ribbon at 1 / 6: session 3's settings (grain x the violin's, force x the map's)
GRAIN = [
    {"name": f"{law} disc {c} N grain {g} force {f}", "bow": "full", "ribbon_m": 0.018, "contact_n": c,
     "law": law, "rosin": g, "natural": True, "force": f}
    for law, c in (("g04", 4.0), ("g04", 0.25), ("g04", 0.044), ("w03", 0.044), ("g04", 0.01))
    for g in (2.0, 3.0)
    for f in (0.6, 0.8)
] + [
    {"name": f"curve grain {g} force {f}", "bow": "ribbon", "ribbon_m": 0.018, "rosin": g, "natural": True,
     "force": f}
    for g in (2.0, 3.0)
    for f in (0.6, 0.8)
]  # fmt: skip


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("mechanism", "contact", "grain"))
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    jobs = {"mechanism": MECHANISM, "contact": CONTACT, "grain": GRAIN}[a.what]
    with ProcessPoolExecutor(min(a.workers, len(jobs))) as ex:
        rows = list(ex.map(run, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"node_{a.what}.json").write_text(
        json.dumps(rows) + "\n", encoding="utf-8", newline="\n"
    )
    _table(rows)
    if a.what != "grain":
        _plot(rows, OUT / f"node_{a.what}.png", "E2 on the D string, the bow at 1 / 6: one period")
    else:
        import bass_note_match as nm

        ref = nm._ref()
        f0r = 440 * 2 ** ((nm.MIDI - 69) / 12) * 2 ** (16 / 1200)
        _, hb, nb, _, _ = nm.spectrum(ref, 44100.0, f0r)
        nhr_ref = nm._db(nb) - nm._db(hb)
        mid = (nm.BANDS >= 500) & (nm.BANDS <= 8000)
        print("NHR against his (500 Hz-8 kHz): rms / bias dB")
        for r in rows:
            d = (np.array(r["nhr"]) - nhr_ref)[mid]
            print(f"{r['job']['name']:36} {r['motion'][:5]:6} h6 dip {r['dip6']:+5.1f} | "
                  f"{np.sqrt(np.mean(d**2)):4.1f} / {d.mean():+5.1f}")  # fmt: skip


if __name__ == "__main__":
    main()
