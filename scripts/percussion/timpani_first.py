"""The first strokes (docs/percussion/TIMPANI_PLAN.md, TI4-TI5): the large Kolberg drum on kettle A
tuned to E2 / A2 / D3, struck by Rhaouti's felt mallet 12 cm from the rim (Fleischer 1/05 5.4.2),
heard at 3 m.

    python scripts/percussion/timpani_first.py levels    # the velocity ladder: contact, force, L_W
    python scripts/percussion/timpani_first.py render    # the listening set and its screen

The dynamics: mf is Rhaouti 1999's measured stroke (1.4 m/s); pp and ff are the velocities
whose sound power (over the first second) meets Weinzierl 2018's softest pp and loudest ff
timpani note (58 / 108 dB re 1 pW; tutti/rooms/levels.py): the softest tuning at pp, the loudest
at ff. The drum's measured extra loss (the stand and the joints, Fleischer 1/08 ch. 9-10; what the
head and air leave of his measured T60s, from scripts/percussion/timpani_loss.py) is on in the set;
``_head_only`` takes are without it.

Writes reports/percussion/timpani/first/ (levels.json, screen.json, listen/*.wav with VCSL's nearest
drum beside each tuning, every file at one loudness: -20 LUFS less what keeps the loudest stroke's
peak under 0.99, ``screen.json`` "set_lufs").
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from tutti.core.common import FS, loudness_gain
from tutti.percussion import analysis as an
from tutti.percussion import stroke as st
from tutti.percussion import timpani as tp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "percussion" / "timpani" / "first"
LOSS = ROOT / "reports" / "percussion" / "timpani" / "loss" / "loss.json"
VCSL = ROOT / "real instrument samples" / "VCSL timpani 2"
TUNINGS = ("E2", "A2", "D3")
RIM_M = 0.12  # Fleischer 1/05 5.4.2: the normal strike point, 12 cm from the rim
V_MF = 1.4  # Rhaouti 1999 Table I
LW_PP, LW_FF = 58.0, 108.0  # Weinzierl 2018 Table I, timpani (tutti/rooms/levels.py)
REFS = {"E2": "Timpani1C", "A2": "Timpani2B", "D3": "Timpani3C"}  # VCSL, measured principals
LADDER = (0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 1.4, 2.0, 3.0, 5.0, 8.0)


def setup(tuning: str):
    cfg = tp.config()
    rho = cfg["air"]["density_kg_m3"]["value"]
    c = cfg["air"]["sound_speed_m_s"]["value"]
    eta = cfg["loss"]["eta_s"]["value"]
    ket = tp.kettle(cfg, "A")
    num = tp.Numerics(h_min_m=0.005, h_max_m=0.05)
    h0 = tp.head(cfg, tuning)
    mesh, nh = tp.mesh_cached(h0.radius_m, ket, num)
    head, _ = tp.tune(mesh, nh, h0, cfg["notes_hz"][tuning], rho, c, eta_s=eta)
    md = st.build_cached(
        cfg,
        head,
        ket,
        num,
        eta_s=eta,
        r0_m=head.radius_m - RIM_M,
        listener=st.Listener(),
        rho=rho,
        c=c,
    )
    return cfg, md


def stand_rates(md: st.Modes, tuning: str) -> np.ndarray:
    """The extra decay rate (1/s) per mode that Fleischer's measured T60s ask of the (m,1)
    partials beyond the head's loss and radiation, at D2 / A2 / D3 (the three measurements'
    geometric mean, kettle A, Mylar), interpolated in log principal frequency; zero elsewhere."""
    cfg = tp.config()
    loss = json.loads(LOSS.read_text(encoding="utf-8"))
    eta = cfg["loss"]["eta_s"]["value"]
    meas = {k: v for k, v in cfg["measured_t60_s"].items() if not k.startswith("_")}
    f11 = cfg["notes_hz"]
    keys = ("11", "21", "31")
    pts = {k: [] for k in keys}
    for tu in ("D2", "A2", "D3"):
        for i, k in enumerate(keys):
            t_meas = np.exp(np.mean([np.log(meas[ds][tu][i]) for ds in meas if tu in meas[ds]]))
            row = loss["tunings"][tu]["modes"][k]
            model = row["rate_rad"] + eta * row["slope"]
            pts[k].append((np.log(f11[tu]), max(0.0, np.log(1000) / t_meas - model)))
    x = np.log(f11[tuning])
    out = np.zeros(len(md.omega))
    for i, lab in enumerate(md.label):
        if md.coupled[i] and lab in pts:
            xs, ys = zip(*pts[lab], strict=True)
            out[i] = float(np.interp(x, xs, ys))
    return out


def levels():
    res = {}
    for tu in TUNINGS:
        t0 = time.time()
        cfg, md = setup(tu)
        print(f"{tu}: {md.info} ({time.time() - t0:.0f} s)")
        ex = stand_rates(md, tu)
        rows = []
        for v in LADDER:
            t1 = time.time()
            s = st.strike(md, v, seconds=1.2, extra_rate=ex)
            rows.append(
                {
                    "v_m_s": v,
                    "contact_ms": 1e3 * s.contact_s,
                    "peak_force_n": s.peak_force_n,
                    "peak_acc_m_s2": float(s.mallet_acc.max()),
                    "lw_1s_db": s.power_db["lw_1s_db"],
                    "glide_max": float(s.glide.max()),
                }
            )
            r = rows[-1]
            print(
                f"  v {v:5.2f} m/s: contact {r['contact_ms']:5.2f} ms,"
                f" F {r['peak_force_n']:7.1f} N, L_W {r['lw_1s_db']:6.1f} dB,"
                f" dT/T {r['glide_max']:.2e} ({time.time() - t1:.0f} s)"
            )
        res[tu] = rows

    # pp and ff by sound power
    def v_at(tu, target):
        lv = np.array([r["lw_1s_db"] for r in res[tu]])
        vs = np.log(np.array([r["v_m_s"] for r in res[tu]]))
        return float(np.exp(np.interp(target, lv, vs)))

    v_pp = max(v_at(tu, LW_PP) for tu in TUNINGS)  # the softest tuning meets 58 dB
    v_ff = min(v_at(tu, LW_FF) for tu in TUNINGS)  # the loudest meets 108 dB
    res["velocities_m_s"] = {"pp": v_pp, "mf": V_MF, "ff": v_ff}
    print(f"velocities: pp {v_pp:.3f}, mf {V_MF}, ff {v_ff:.2f} m/s")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "levels.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def _prepare(x: np.ndarray, fs: int) -> np.ndarray:
    """At 48 kHz, 20 Hz high-passed, 50 ms faded out, at -20 LUFS."""
    if fs != FS:
        x = signal.resample_poly(x, FS, fs)
    x = signal.sosfilt(signal.butter(2, 20 / (FS / 2), "highpass", output="sos"), x)
    fade = int(0.05 * FS)
    x[-fade:] *= np.linspace(1, 0, fade)
    return x * loudness_gain(x)


def _write_set(files: dict[Path, np.ndarray]) -> float:
    """Every file of the set at one loudness: -20 LUFS, or lower by the same amount for all if a
    stroke's peak would pass 0.99 there (a single stroke is all transient: lowering only the files
    that clip would unmatch the pairs). Returns the set's loudness in LUFS."""
    peak = max(float(np.abs(y).max()) for y in files.values())
    off_db = min(0.0, 20 * np.log10(0.99 / peak))
    for path, y in files.items():
        sf.write(path, (y * 10 ** (off_db / 20)).astype(np.float32), FS, subtype="FLOAT")
    return -20.0 + off_db


def render():
    lv = json.loads((OUT / "levels.json").read_text(encoding="utf-8"))
    vel = lv["velocities_m_s"]
    listen = OUT / "listen"
    listen.mkdir(parents=True, exist_ok=True)
    screen = {"velocities_m_s": vel, "takes": {}, "refs": {}}
    files = {}
    vmap = {"pp": 2, "mf": 3, "ff": 5}  # VCSL's velocity layers
    for tu in TUNINGS:
        cfg, md = setup(tu)
        ex = stand_rates(md, tu)
        for dyn, v in vel.items():
            for tag, extra in (("", ex), ("_head_only", None)):
                if tag and dyn != "mf":
                    continue
                t0 = time.time()
                s = st.strike(md, v, seconds=6.0, extra_rate=extra)
                name = f"{tu}_{dyn}{tag}"
                files[listen / f"{name}.wav"] = y = _prepare(s.p, s.fs)
                d = an.describe(s.p, s.fs, cfg["notes_hz"][tu])
                d["peak_dbfs_at_-20_lufs"] = 20 * np.log10(float(np.abs(y).max()))
                d.update(
                    {
                        "v_m_s": v,
                        "contact_ms": 1e3 * s.contact_s,
                        "peak_force_n": s.peak_force_n,
                        "power": s.power_db,
                        "glide_dT_T_max": float(s.glide.max()),
                    }
                )
                screen["takes"][name] = d
                print(
                    f"{name}: contact {1e3 * s.contact_s:.2f} ms, L_W {s.power_db}, "
                    f"({time.time() - t0:.0f} s)"
                )
        # the reference: VCSL's nearest drum, round robin 1, each layer
        for dyn, layer in vmap.items():
            f = VCSL / f"{REFS[tu]}_hit_v{layer}_rr1_main.wav"
            x, fs = sf.read(f)
            if x.ndim > 1:
                x = x.mean(axis=1)
            name = f"{tu}_{dyn}_vcsl_{REFS[tu]}"
            files[listen / f"{name}.wav"] = y = _prepare(x, fs)
            vj = json.loads((ROOT / "reports/percussion/timpani/vcsl/vcsl.json").read_text("utf-8"))
            d = an.describe(x, fs, vj["drums"][REFS[tu]])
            d["peak_dbfs_at_-20_lufs"] = 20 * np.log10(float(np.abs(y).max()))
            screen["refs"][name] = d
    screen["set_lufs"] = _write_set(files)
    print(f"the set at {screen['set_lufs']:.1f} LUFS")
    (OUT / "screen.json").write_text(json.dumps(screen, indent=1), encoding="utf-8", newline="\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("levels", "render"))
    a = ap.parse_args()
    {"levels": levels, "render": render}[a.stage]()


if __name__ == "__main__":
    main()
