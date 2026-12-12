"""The bassoon's pp by the hand of God (docs/woodwind/BASSOON_PLAN.md decision 10 (a), the user
2026-12-06): what the real reed must do at pp, from TinySOL, before any mechanism is built. The
oboe's test (reports/woodwind/oboe/god/) made for a reed with no measured opening.

For each note that TinySOL has at pp and ff and main plays whole at both:

1. **The implied pp source.** The tube and the fingering are the same at pp and ff, so TinySOL's
   pp / ff ratio per harmonic is the player's change at the source, the tube cancelled. Applied to
   main's ff reed flow, it gives a target pp flow ('ratio'). A cross-check that leans on our tube's
   transfer instead: TinySOL's pp through the inverse of main's pp flow -> radiated transfer
   ('abs'; its level set to 'ratio''s fundamental).
2. **What the reed must do.** The implied reed pressure (the loop's own input impedance at the
   working point, main pp's mouthpiece / flow per harmonic) and the implied opening (Bernoulli
   inverted at Bn1's pp breath): the reed-pressure rms re the breath (Grothe 2015: 1.1-1.3), the
   closed share, the opening's swing.
3. **The hand of God.** That opening forced into the closed loop (``simulate(forced_area_m2=...)``):
   the radiated against TinySOL's pp (level re main's ff, bands), and -20 LUFS files for the ear.
   'own' forces main's own pp opening (the control: it must give main's pp back).

Phases: main pp's flow phases ('ratio', 'abs'), or TinySOL's radiated phases less our transfer's
('ratio_tphase').

    uv run python scripts/woodwind/bassoon_pp_god.py            # ~3 min, 12 workers
"""

from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bassoon_b3 as b  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind import double_reed as dr  # noqa: E402
from tutti.woodwind.air import FS_SIM, RHO, Controls  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = b.ROOT / "reports/woodwind/bassoon/pp"
F_MAX_HZ = 5000.0  # the traces are at 12 kHz
CLOSED_REL = 0.01
S_MAX_REL = 1.5  # an implied opening wider than this x S0 (dp <= 0 with inflow) is clipped
VARIANTS = ("own", "ratio", "ratio_tphase", "abs")


def harmonics(x: np.ndarray, fs: float, f0: float, n: int) -> np.ndarray:
    """Complex amplitudes of harmonics 1..n (a Hann-weighted projection; t from the start)."""
    t = np.arange(x.size) / fs
    w = np.hanning(x.size)
    k = np.arange(1, n + 1)[:, None]
    return 2 * (np.exp(-2j * np.pi * k * f0 * t[None, :]) @ (w * (x - x.mean()))) / w.sum()


def refine_f0(x: np.ndarray, fs: float, f0: float, span_c: float = 30.0) -> float:
    """f0 within +-span_c cents maximizing the first ten harmonics' energy."""
    best = f0
    # ``harmonics``' projection with each harmonic's phasor the last one's times the first's
    # (one exp per candidate, not ten; equal to round-off): it was half a Rust-engine run
    t = np.arange(x.size) / fs
    w = np.hanning(x.size)
    y = w * (x - x.mean())
    scale = 2 / w.sum()

    def energy(f: float) -> float:
        z = np.exp(-2j * np.pi * f * t)
        zk = z.copy()
        e = 0.0
        for k in range(10):
            if k:
                zk *= z
            e += abs(scale * (zk @ y)) ** 2
        return e

    for span, step in ((span_c, 1.0), (1.0, 0.05)):
        cs = np.arange(-span, span + step / 2, step)
        fs_ = best * 2 ** (cs / 1200)
        e = [energy(f) for f in fs_]
        best = float(fs_[int(np.argmax(e))])
    return best


def series(c: np.ndarray, f0: float, t: np.ndarray, mean: float = 0.0) -> np.ndarray:
    k = np.arange(1, c.size + 1)[:, None]
    return mean + np.real(c[:, None] * np.exp(2j * np.pi * k * f0 * t[None, :])).sum(axis=0)


def implied(note: str) -> dict | None:
    """Steps 1-2 for one note: the target flow / pressure harmonics and the implied opening's
    measures. None if the note lacks data."""
    rows = {(r["note"], r["dyn"]): r for r in json.loads((b.OUT / "main.json").read_text())["rows"]}
    rp, rf = rows.get((note, "pp")), rows.get((note, "ff"))
    tp, tf = b.tinysol(note, "pp"), b.tinysol(note, "ff")
    if None in (rp, rf, tp, tf) or not all(
        all(g == "note" for g in r["regimes"]) for r in (rp, rf)
    ):
        return None
    sig = np.load(b.OUT / "main_signals.npz")
    fs_t, fs_r = float(sig["fs_trace"]), float(sig["fs_radiated"])

    def seg(d: str, key: str) -> np.ndarray:
        fs = fs_r if key == "radiated" else fs_t
        return b._sustain(sig[f"{note}_{d}_{key}"], fs, b.BODY_S)

    f0p = refine_f0(seg("pp", "flow"), fs_t, b.hz(rp["midi"]) * 2 ** (rp["cents"] / 1200))
    f0f = refine_f0(seg("ff", "flow"), fs_t, b.hz(rf["midi"]) * 2 ** (rf["cents"] / 1200))
    nh = int(F_MAX_HZ / f0p)
    qp = harmonics(seg("pp", "flow"), fs_t, f0p, nh)
    pp_ = harmonics(seg("pp", "mouthpiece"), fs_t, f0p, nh)
    rpp = harmonics(seg("pp", "radiated"), fs_r, f0p, nh)
    qf = harmonics(seg("ff", "flow"), fs_t, f0f, nh)
    xt_p, fst = tp
    xt_f, _ = tf
    ft0 = b.hz(rp["midi"])
    tpp = harmonics(xt_p, fst, refine_f0(xt_p, fst, ft0), nh)
    tff = harmonics(xt_f, fst, refine_f0(xt_f, fst, ft0), nh)
    h = rpp / qp  # main pp: flow -> radiated
    z = pp_ / qp  # main pp: the loop's input impedance at its working point
    ratio_mag = np.abs(qf) * np.abs(tpp) / np.abs(tff)
    abs_mag = np.abs(tpp) / np.abs(h)
    abs_mag *= ratio_mag[0] / abs_mag[0]
    ph_model = np.exp(1j * np.angle(qp))
    t_phase = np.angle(tpp) - np.angle(h)
    t_phase -= np.arange(1, nh + 1) * t_phase[0]  # the fundamental's phase as main's (a shift)
    ph_t = np.exp(1j * (t_phase + np.arange(1, nh + 1) * np.angle(qp[0])))
    target = {
        "own": qp,
        "ratio": ratio_mag * ph_model,
        "ratio_tphase": ratio_mag * ph_t,
        "abs": abs_mag * ph_model,
    }
    mp = seg("pp", "mouthpiece")
    q_mean = float(np.mean(seg("pp", "flow")))
    p_mean = float(np.mean(mp))
    pm = rp["pm_pa"]
    s0 = rp["s0_mm2"] * 1e-6
    t = np.arange(int(fs_t / f0p) * 4) / fs_t
    out = {
        "note": note,
        "f0_hz": f0p,
        "pm_pa": pm,
        "lip_n": rp["lip_n"],
        "s0_m2": s0,
        "q_mean": q_mean,
        "p_mean": p_mean,
        "n_harm": nh,
        "target": {k: [v.real.tolist(), v.imag.tolist()] for k, v in target.items()},
        "z": [z.real.tolist(), z.imag.tolist()],
        "measures": {},
        "tinysol_pp_re_ff_db": float(20 * math.log10(np.std(xt_p) / np.std(xt_f))),
    }
    for k, c in target.items():
        q = series(c, f0p, t, q_mean)
        p = series(z * c, f0p, t, p_mean)
        s, clipped = opening(q, p, pm, s0)
        out["measures"][k] = {
            "prms_over_pm": float(np.std(p) / pm),
            "q_min_over_mean": float(q.min() / q_mean),
            "closed": float(np.mean(s < CLOSED_REL * s0)),
            "s_min_rel": float(s.min() / s0),
            "s_max_rel": float(s.max() / s0),
            "clipped": float(clipped),
            "p_1k_2k_db": band_re_total(z * c, f0p),
        }
    return out


def opening(q: np.ndarray, p: np.ndarray, pm: float, s0: float) -> tuple[np.ndarray, float]:
    """Bernoulli inverted: S = q / (flow_coef sqrt(2 dp / rho)); shut where the flow is <= 0;
    clipped at S_MAX_REL x S0 where an inflow meets dp <= 0. Returns S and the clipped share."""
    dp = pm - p
    s = np.zeros_like(q)
    ok = (q > 0) & (dp > 0)
    s[ok] = q[ok] / np.sqrt(2 * dp[ok] / RHO)
    bad = (q > 0) & (dp <= 0)
    s[bad] = S_MAX_REL * s0
    s = np.minimum(s, S_MAX_REL * s0)
    return s, float(np.mean(bad))


def band_re_total(c: np.ndarray, f0: float) -> list[float]:
    """The 1 k and 2 k octave bands' share of the harmonics' energy (dB)."""
    f = f0 * np.arange(1, c.size + 1)
    e = np.abs(c) ** 2
    tot = e.sum()
    return [
        float(
            10
            * math.log10(
                max(e[(f >= fc / math.sqrt(2)) & (f < fc * math.sqrt(2))].sum(), 1e-30) / tot
            )
        )
        for fc in (1000.0, 2000.0)
    ]


def forced(args: tuple[dict, str]) -> tuple[str, str, np.ndarray, dict]:
    """Step 3: one note's implied opening forced into the loop (main's pp otherwise: Bn1's breath,
    Grothe's paired pp lips, the Veq lump)."""
    d, var = args
    note = d["note"]
    body = main_bassoon()
    area = np.zeros((1, len(body.holes)))
    for hh in bn.open_holes(note):
        area[0, hh] = math.pi * body.holes[hh].b_m ** 2
    reed = br.with_grothe_veq(br.embouchure(d["lip_n"]), body.reed_channel_m3())
    n = int(b.DUR_S * FS_SIM)
    t = np.arange(n) / FS_SIM
    pm = d["pm_pa"]
    mouth = pm * b._ramp(t, 0.0, dr.BREATH_ON_S)
    c = np.array(d["target"][var][0]) + 1j * np.array(d["target"][var][1])
    z = np.array(d["z"][0]) + 1j * np.array(d["z"][1])
    q = series(c, d["f0_hz"], t, d["q_mean"])
    p = series(z * c, d["f0_hz"], t, d["p_mean"])
    s_per, _ = opening(q, p, pm, d["s0_m2"])
    r = b._ramp(t, dr.BREATH_ON_S, 0.05)
    s_forced = (1 - r) * reed.s0_m2 + r * s_per
    ctl = Controls(mouth, np.zeros(n), hole_area_m2=area)
    out = br.simulate(body.bore(reed=True), ctl, reed, forced_area_m2=s_forced)
    from scipy import signal

    rad = signal.decimate(out["radiated"], 2, ftype="fir")
    mp = out["mouthpiece"][int(b.BODY_S * FS_SIM) :]
    meas = {
        "prms_over_pm": float(np.std(mp) / pm),
        "closed": float(np.mean(out["reed"][int(b.BODY_S * FS_SIM) :] < CLOSED_REL * reed.s0_m2)),
    }
    return note, var, rad.astype(np.float32), meas


def main() -> None:
    import soundfile as sf
    from scipy import signal

    from tutti.core.common import FS, loudness_gain

    notes = [n for n in bn.FIRST_REGISTER if b.tinysol(n, "pp") is not None]
    docs = [d for d in (implied(n) for n in notes) if d is not None]
    print(f"notes: {[d['note'] for d in docs]}")
    print("implied pp source (main pp, Grothe prms/pm 1.1-1.3; closed share 0.1-0.45):")
    print("note var           prms/pm  qmin/mean closed  S/S0 min-max  clip  p 1k/2k re total dB")
    for d in docs:
        for k, mm in d["measures"].items():
            print(
                f"{d['note']:4} {k:13} {mm['prms_over_pm']:6.2f}  {mm['q_min_over_mean']:+6.2f}   "
                f"{mm['closed']:5.2f}  {mm['s_min_rel']:4.2f}-{mm['s_max_rel']:4.2f}  "
                f"{mm['clipped']:4.2f}  {mm['p_1k_2k_db'][0]:+6.1f} {mm['p_1k_2k_db'][1]:+6.1f}"
            )
    with ProcessPoolExecutor(12) as ex:
        res = list(ex.map(forced, [(d, v) for d in docs for v in VARIANTS]))
    sig = np.load(b.OUT / "main_signals.npz")
    listen = OUT / "listen"
    listen.mkdir(parents=True, exist_ok=True)
    summary: dict[str, dict] = {
        v: {"bands": [], "re_ff": [], "prms": [], "closed": []} for v in VARIANTS
    }
    npz = {}
    print("\nforced into the loop (bands re the whole, model - TinySOL pp; level re main's ff):")
    for note, var, rad, meas in res:
        x = b._sustain(rad, 48000, b.BODY_S)
        xf = b._sustain(sig[f"{note}_ff_radiated"], 48000, b.BODY_S)
        re_ff = 20 * math.log10(np.std(x) / np.std(xf))
        bd = b.band_levels(x, 48000.0) - b.band_levels(*b.tinysol(note, "pp"))
        s = summary[var]
        s["bands"].append(bd)
        s["re_ff"].append(re_ff)
        s["prms"].append(meas["prms_over_pm"])
        s["closed"].append(meas["closed"])
        npz[f"{note}_{var}_radiated"] = rad
        y48 = signal.resample_poly(x, FS, 48000)
        sf.write(
            listen / f"god_{var}_{note}_pp.wav", (y48 * loudness_gain(y48)).astype(np.float32), FS
        )
        print(
            f"  {note:4} {var:13} re ff {re_ff:+5.1f} dB  prms/pm {meas['prms_over_pm']:.2f} "
            f"closed {meas['closed']:.2f} | 1k/2k/4k "
            + " ".join(f"{bd[k]:+5.1f}" for k in (4, 5, 6))
        )
    t_re_ff = [d["tinysol_pp_re_ff_db"] for d in docs]
    print(f"\nTinySOL pp re ff median {np.median(t_re_ff):+.1f} dB")
    agg = {}
    for v, s in summary.items():
        agg[v] = {
            "re_ff_db": float(np.median(s["re_ff"])),
            "prms_over_pm": float(np.median(s["prms"])),
            "closed": float(np.median(s["closed"])),
            "bands_db": dict(
                zip(b.BANDS_HZ, np.median(s["bands"], axis=0).round(1).tolist(), strict=True)
            ),
        }
        print(v, json.dumps(agg[v]))
    for d in docs:
        n = d["note"]
        for nm, src in ((f"tinysol_{n}_pp", b.tinysol(n, "pp")), (f"main_{n}_pp", None)):
            if src is None:
                x, fs = b._sustain(sig[f"{n}_pp_radiated"], 48000, b.BODY_S), 48000
            else:
                x, fs = src
            y48 = signal.resample_poly(x, FS, int(fs))
            sf.write(listen / f"{nm}.wav", (y48 * loudness_gain(y48)).astype(np.float32), FS)
    np.savez_compressed(OUT / "god_signals.npz", **npz)
    keep = [{k: v for k, v in d.items() if k not in ("target", "z")} for d in docs]
    (OUT / "god.json").write_text(
        json.dumps({"implied": keep, "forced": agg}, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"-> {OUT / 'god.json'}, listen/ (-20 LUFS)")


HARM_SERIES = ("tinysol", "main", "own", "ratio", "abs")
HARM_COLORS = {"tinysol": "#257de0", "main": "#f47230", "own": "#00b894", "ratio": "#f2a600"}


def _signal(note: str, kind: str) -> tuple[np.ndarray, float, float]:
    """(sustain, fs, f0) of TinySOL's pp, main's pp, or a forced variant."""
    if kind == "tinysol":
        x, fs = b.tinysol(note, "pp")
    elif kind == "main":
        x, fs = (
            b._sustain(np.load(b.OUT / "main_signals.npz")[f"{note}_pp_radiated"], 48000, 0.5),
            48000.0,
        )
    else:
        x = np.load(OUT / "god_signals.npz")[f"{note}_{kind}_radiated"]
        x, fs = b._sustain(x, 48000, b.BODY_S), 48000.0
    return x, fs, refine_f0(x, fs, b.hz(b.midi(note)), span_c=80.0)


def harmonic_report(notes: list[str]) -> None:
    """The radiated pp's harmonics, TinySOL against main and the forced variants, per note:
    - the levels of harmonics 1..5 kHz re the strongest (and the plot harmonics.png);
    - the off-harmonic share: the spectrum's energy farther than 3 % of f0 from any harmonic, re
      the whole, below and above 2 kHz (breath noise, unlocked components);
    - the harmonics' steadiness: the rms over harmonics 1-10 of each one's level std over 50 ms
      frames (dB), and the f0's std over the frames (cents);
    - the envelope's jaggedness: the rms of the harmonic levels about their 1/3-octave running
      median (dB), and the even-harmonic minus odd-harmonic mean level, harmonics 1-10 (dB)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(notes), 1, figsize=(9, 2.6 * len(notes)), sharex=True)
    rows = []
    for ax, note in zip(np.atleast_1d(axes), notes, strict=True):
        for kind in HARM_SERIES:
            x, fs, f0 = _signal(note, kind)
            nh = int(F_MAX_HZ / f0)
            c = np.abs(harmonics(x, fs, f0, nh))
            lv = 20 * np.log10(c / c.max() + 1e-12)
            f = f0 * np.arange(1, nh + 1)
            # off-harmonic share
            nfft = 1 << int(np.ceil(np.log2(x.size)) + 1)
            sp = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(x.size), nfft)) ** 2
            fr = np.fft.rfftfreq(nfft, 1 / fs)
            hd = np.abs(fr / f0 - np.round(fr / f0)) * f0
            off = (hd > 0.03 * f0) & (fr > 0.5 * f0)
            share = []
            for lo, hi in ((0.5 * f0, 2000.0), (2000.0, 8000.0)):
                band = (fr >= lo) & (fr < hi)
                share.append(10 * math.log10(sp[band & off].sum() / sp[band].sum()))
            # steadiness over 50 ms frames
            w = int(0.05 * fs)
            frames = [x[k : k + w] for k in range(0, x.size - w, w)]
            fl = np.array(
                [20 * np.log10(np.abs(harmonics(fr_, fs, f0, 10)) + 1e-12) for fr_ in frames]
            )
            steady = float(np.sqrt(np.mean(np.std(fl, axis=0) ** 2)))
            cents = [
                1200 * math.log2(refine_f0(fr_, fs, f0) / f0)
                for fr_ in frames[:: max(1, len(frames) // 8)]
            ]
            # jaggedness
            med = np.array(
                [np.median(lv[(f >= fk / 2 ** (1 / 6)) & (f <= fk * 2 ** (1 / 6))]) for fk in f]
            )
            jag = float(np.sqrt(np.mean((lv - med) ** 2)))
            k10 = np.arange(1, min(nh, 10) + 1)
            eo = float(np.mean(lv[k10[k10 % 2 == 0] - 1]) - np.mean(lv[k10[k10 % 2 == 1] - 1]))
            rows.append((note, kind, lv, share, steady, float(np.std(cents)), jag, eo))
            if kind in HARM_COLORS:
                ax.plot(f, lv, "-o", ms=3, lw=1.5, color=HARM_COLORS[kind], label=kind)
        ax.set_title(f"{note} pp: harmonic levels re the strongest", fontsize=9, loc="left")
        ax.set_ylim(-70, 3)
        ax.set_ylabel("dB")
        ax.grid(alpha=0.25)
        ax.set_xscale("log")
    np.atleast_1d(axes)[0].legend(fontsize=8, ncol=4, loc="lower left")
    np.atleast_1d(axes)[-1].set_xlabel("Hz")
    fig.tight_layout()
    fig.savefig(OUT / "harmonics.png", dpi=110)
    print(
        "note kind     off-harm <2k / >2k dB | steady dB  f0 sd c | jagged dB  even-odd dB"
        " | h1..h12 dB"
    )
    for note, kind, lv, share, steady, csd, jag, eo in rows:
        print(
            f"{note:4} {kind:8} {share[0]:+6.1f} {share[1]:+6.1f}    | "
            f"{steady:5.2f}   {csd:5.2f}  | "
            f"{jag:5.1f}     {eo:+6.1f}    | " + " ".join(f"{v:4.0f}" for v in lv[:12])
        )
    print(f"-> {OUT / 'harmonics.png'}")


if __name__ == "__main__":
    if "--harmonics" in sys.argv:
        harmonic_report(["C#2", "D2", "E2", "G2", "C#3"])
    else:
        main()
