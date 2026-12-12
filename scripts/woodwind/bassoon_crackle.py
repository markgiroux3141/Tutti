"""The fizz as irregularity (the user, 2026-12-09: "like pop rocks crackling in someone's mouth
... very irregular"): fold a held note into its periods and split the energy above 1.4 kHz into
the part that repeats every cycle (the local mean of 11 cycles, so vibrato and swells count as
repeating) and the part that doesn't, the crackle. Its level re the repeating part (aper_db), how
spiky it is (the residual's kurtosis, Gaussian 3), how much sits in the cycle's busiest quarter.

  measure  ours (the deep reed, chimneys, ff: passive/closed) against TinySOL's real ff
  mouth    the slur takes' first held notes: the mouthpiece pressure against the radiated
           (both 1.4-5.5 kHz)
  listen   tuning/listen/crackle/<note>_{ours,tinysol}.wav: as played | the repeating part only
           | the crackle alone, one normalization (the three keep their real levels)

Output: reports/woodwind/bassoon/tuning/crackle.json (measure, mouth)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(ROOT))

import bassoon_b3 as b3  # noqa: E402

FS = 48000.0
N_PH = 128  # samples per folded cycle
LOCAL = 11  # cycles in the local mean
HP_HZ = 1400.0
CLOSED = ROOT / "reports/woodwind/bassoon/passive/closed"
TUNING = ROOT / "reports/woodwind/bassoon/tuning"


def _nom(note: str) -> float:
    return 440.0 * 2 ** ((b3.midi(note) - 69) / 12)


def cycles(x: np.ndarray, fs: float, f_nom: float) -> np.ndarray:
    """Cycle starts: the low-passed signal's most negative point per period, the period from the
    autocorrelation within 15 % of the nominal."""
    lo = signal.sosfiltfilt(signal.butter(4, min(4 * f_nom, 1000) / (fs / 2), output="sos"), x)
    seg = lo[: int(0.5 * fs)]
    ac = np.correlate(seg, seg, "full")[seg.size - 1 :]
    p_lo, p_hi = int(fs / (f_nom * 1.15)), int(fs / (f_nom / 1.15))
    period = p_lo + int(np.argmax(ac[p_lo:p_hi]))
    marks, i = [], int(np.argmin(lo[:period]))
    while i + period + period // 4 < lo.size:
        w0, w1 = i + period - period // 5, i + period + period // 5
        i = w0 + int(np.argmin(lo[w0:w1]))
        marks.append(i)
    return np.array(marks)


def fold(x: np.ndarray, note: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(the high band, the cycle marks, the folded cycles, their local mean)."""
    hp = signal.sosfiltfilt(signal.butter(6, HP_HZ / (FS / 2), "high", output="sos"), x)
    m = cycles(x, FS, _nom(note))
    cyc = np.array([np.interp(np.linspace(a, b, N_PH, endpoint=False), np.arange(hp.size), hp)
                    for a, b in zip(m[:-1], m[1:], strict=True)])  # fmt: skip
    if len(cyc) < 2 * LOCAL:
        return hp, m, cyc, cyc
    ker = np.ones(LOCAL) / LOCAL
    mean = np.array([np.convolve(cyc[:, j], ker, "same") for j in range(N_PH)]).T
    return hp, m, cyc, mean


def measure(x: np.ndarray, fs: float, note: str) -> dict:
    if fs != FS:
        x = signal.resample_poly(x, int(FS), int(fs))
    x = x / (np.sqrt(np.mean(x**2)) + 1e-20)
    hp, _, cyc, mean = fold(x, note)
    if len(cyc) < 2 * LOCAL:
        return {}
    res, per = (cyc - mean)[LOCAL:-LOCAL], mean[LOCAL:-LOCAL]
    r = res.ravel()
    prof = np.mean(res**2, axis=0)
    q = N_PH // 4
    busiest = max(float(np.sum(np.roll(prof, -s)[:q])) for s in range(N_PH))
    return {"aper_db": float(10 * np.log10(np.sum(res**2) / np.sum(per**2))),
            "kurtosis": float(np.mean(r**4) / np.mean(r**2) ** 2),
            "busiest_quarter": busiest / float(prof.sum()),
            "hf_db_re_rms": float(10 * np.log10(np.mean(hp**2))), "cycles": len(res)}  # fmt: skip


def _held(note: str) -> tuple[np.ndarray, float] | None:
    p = CLOSED / f"fizz_{note}_ff_chimneysTrue_harm.npz"
    if not p.exists():
        cand = sorted(CLOSED.glob(f"fizz_{note}_ff_*chimneysTrue_harm.npz"))
        p = cand[0] if cand else p
    if not p.exists():
        return None
    d = np.load(p, allow_pickle=True)
    y, fr = d["rad"].astype(float), float(d["fs_rad"])
    return y[int(0.4 * fr) : int(y.size - 0.05 * fr)], fr


def cmd_measure() -> dict:
    rows = {}
    for p in sorted(CLOSED.glob("fizz_*_chimneysTrue_harm.npz")):
        note = p.name.split("_")[1]
        got = _held(note)
        ours = measure(*got, note) if got else {}
        ts = b3.tinysol(note, "ff")
        rows[note] = {"ours": ours, "tinysol": measure(ts[0], ts[1], note) if ts else {}}
        print(note, rows[note])
    both = [r for r in rows.values() if r["ours"] and r["tinysol"]]
    summary = {k: {"ours": float(np.median([r["ours"][k] for r in both])),
                   "tinysol": float(np.median([r["tinysol"][k] for r in both]))}
               for k in ("aper_db", "kurtosis", "busiest_quarter", "hf_db_re_rms")}  # fmt: skip
    summary["n"] = len(both)
    print(summary)
    return {"notes": rows, "summary": summary}


MOUTH = [("a_one_finger", "D3"), ("b_cross", "B2"), ("c_fifth", "G2"), ("c_octave", "D2"),
         ("d_register", "F3"), ("e_chromatic", "C2")]  # fmt: skip


def cmd_mouth() -> dict:
    lp = signal.butter(8, 5500 / (FS / 2), output="sos")
    out = {}
    for tag, note in MOUTH:
        for chim in ("chim", "nochim"):
            d = np.load(TUNING / "slurs" / f"{tag}_{chim}_harm.npz", allow_pickle=True)
            fr, ft = float(d["fs_rad"]), float(d["fs_trace"])
            r = signal.resample_poly(d["rad"].astype(float)[int(0.2 * fr) : int(0.78 * fr)],
                                     int(FS), int(fr))  # fmt: skip
            m = signal.resample_poly(d["mouth"].astype(float)[int(0.2 * ft) : int(0.78 * ft)],
                                     int(FS), int(ft))  # fmt: skip
            key = f"{tag}_{chim}_{note}"
            out[key] = {"mouth": measure(signal.sosfiltfilt(lp, m), FS, note),
                        "rad": measure(signal.sosfiltfilt(lp, r), FS, note)}  # fmt: skip
            print(key, out[key])
    return out


def split(x: np.ndarray, note: str) -> tuple[np.ndarray, np.ndarray]:
    """(the note with its high band's repeating part only, the crackle alone)."""
    hp, m, cyc, mean = fold(x, note)
    per = hp.copy()  # outside the marked cycles: as played
    for i, (a, b) in enumerate(zip(m[:-1], m[1:], strict=True)):
        if LOCAL // 2 <= i < len(cyc) - LOCAL // 2:
            ph = (np.arange(a, b) - a) / (b - a) * N_PH
            per[a:b] = np.interp(ph, np.arange(N_PH + 1), np.append(mean[i], mean[i][0]))
    return x - hp + per, hp - per


def cmd_listen() -> None:
    from tutti.core.common import finish

    def take(x: np.ndarray, fs: float, note: str, name: str) -> None:
        if fs != FS:
            x = signal.resample_poly(x, int(FS), int(fs))
        x = x[: int(1.4 * FS)]
        clean, crackle = split(x, note)
        n = int(0.02 * FS)
        fade = np.ones(x.size)
        fade[:n], fade[-n:] = np.linspace(0, 1, n), np.linspace(1, 0, n)
        gap = np.zeros(int(0.4 * FS))
        y = np.concatenate([x * fade, gap, clean * fade, gap, crackle * fade])
        finish("listen/crackle", name, y, root=TUNING)

    for note in ("C2", "E2", "B2", "G3"):
        d = np.load(CLOSED / f"fizz_{note}_ff_chimneysTrue_harm.npz", allow_pickle=True)
        y, fr = d["rad"].astype(float), float(d["fs_rad"])
        take(y[int(0.4 * fr) :], fr, note, f"{note}_ours")
        ts = b3.tinysol(note, "ff")
        if ts:
            take(ts[0], ts[1], note, f"{note}_tinysol")


CLICK_K = 4.0  # an event: the crackle's 1 ms envelope over CLICK_K x its median
CLICK_GAP_S = 0.015
CLICK_TOP_HZ = 8000.0  # the crackle heard (the lowest notes also carry a 15-17 kHz hash)


def clicks(x: np.ndarray, fs: float, note: str) -> dict:
    """The crackle as events (the user: "a geiger counter with maybe 10 random clicks per second",
    "a slight pitch quality"): their rate, the intervals' coefficient of variation (Poisson 1, a
    clock 0), their place in the cycle, and the spectrum of 4 ms around each against the rest."""
    if fs != FS:
        x = signal.resample_poly(x, int(FS), int(fs))
    x = x[: int(1.4 * FS)]
    _, crackle = split(x, note)
    full = crackle
    crackle = signal.sosfiltfilt(signal.butter(8, CLICK_TOP_HZ / (FS / 2), output="sos"), crackle)
    w = int(0.001 * FS)
    env = np.sqrt(np.convolve(crackle**2, np.ones(w) / w, "same"))
    edge = int(0.05 * FS)
    env[:edge], env[-edge:] = 0.0, 0.0
    thr = CLICK_K * np.median(env[edge:-edge])
    pk, _ = signal.find_peaks(env, height=thr, distance=int(CLICK_GAP_S * FS))
    dur = (x.size - 2 * edge) / FS
    hi = signal.sosfiltfilt(signal.butter(8, 12000 / (FS / 2), "high", output="sos"), full)
    above = float(10 * np.log10(np.mean(hi**2) / np.mean(full**2)))
    out = {"rate_per_s": pk.size / dur, "n": int(pk.size), "above_12k_db_re_crackle": above}
    if pk.size >= 3:
        iv = np.diff(pk) / FS
        out["interval_cv"] = float(np.std(iv) / np.mean(iv))
        m = cycles(x, FS, _nom(note))
        k = np.searchsorted(m, pk) - 1
        ok = (k >= 0) & (k < m.size - 1)
        ph = (pk[ok] - m[k[ok]]) / (m[k[ok] + 1] - m[k[ok]])
        out["phase_r"] = float(abs(np.mean(np.exp(2j * np.pi * ph))))  # 1: one place in the cycle
        out["phase_mean"] = float(np.angle(np.mean(np.exp(2j * np.pi * ph))) / (2 * np.pi) % 1)
        h = int(0.002 * FS)
        nf = 4 * h
        spec = np.zeros(nf // 2 + 1)
        for p in pk:
            if h <= p < crackle.size - h:
                seg = crackle[p - h : p + h] * np.hanning(2 * h)
                spec += np.abs(np.fft.rfft(seg, nf)) ** 2
        f = np.fft.rfftfreq(nf, 1 / FS)
        band = f > HP_HZ
        out["click_peak_hz"] = float(f[band][np.argmax(spec[band])])
        cen = float(np.sum(f[band] * spec[band]) / np.sum(spec[band]))
        out["click_centroid_hz"] = cen
        # the clicks' own colour: their spectrum re the same windows' average elsewhere in the
        # crackle (the filters' shape divides out), on the full band (to 20 kHz)
        rest = np.zeros(nf // 2 + 1)
        far = [q for q in range(h, full.size - h, 2 * h)
               if np.min(np.abs(pk - q)) > 4 * h and edge <= q < full.size - edge]  # fmt: skip
        for q in far:
            rest += np.abs(np.fft.rfft(full[q - h : q + h] * np.hanning(2 * h), nf)) ** 2
        cl = np.zeros(nf // 2 + 1)
        for p in pk:
            if h <= p < full.size - h:
                cl += np.abs(np.fft.rfft(full[p - h : p + h] * np.hanning(2 * h), nf)) ** 2
        if far:
            ratio = 10 * np.log10((cl / max(len(pk), 1) + 1e-30) / (rest / len(far) + 1e-30))
            b2 = (f > HP_HZ + 300) & (f < 12000)
            out["click_excess_peak_hz"] = float(f[b2][np.argmax(ratio[b2])])
            pairs = zip(f[b2][::4], ratio[b2][::4], strict=True)
            out["click_excess_db"] = {str(int(fq)): round(float(r), 1) for fq, r in pairs}
        # the clicks' share of the crackle's energy
        mask = np.zeros(crackle.size, bool)
        for p in pk:
            mask[max(0, p - h) : p + h] = True
        out["energy_share"] = float(np.sum(crackle[mask] ** 2) / np.sum(crackle[edge:-edge] ** 2))
    return out


def cmd_clicks() -> dict:
    out = {}
    for p in sorted(CLOSED.glob("fizz_*_chimneysTrue_harm.npz")):
        note = p.name.split("_")[1]
        got = _held(note)
        ts = b3.tinysol(note, "ff")
        out[note] = {"ours": clicks(*got, note) if got else {},
                     "tinysol": clicks(ts[0], ts[1], note) if ts else {}}  # fmt: skip
        o, t = out[note]["ours"], out[note]["tinysol"]

        def g(q: dict, k: str) -> float:
            return q.get(k, np.nan)

        print(f"{note:4s} ours {g(o, 'rate_per_s'):5.1f}/s cv {g(o, 'interval_cv'):.2f} "
              f"phase_r {g(o, 'phase_r'):.2f} excess peak {g(o, 'click_excess_peak_hz'):6.0f} Hz "
              f"share {g(o, 'energy_share'):.2f} | TinySOL {g(t, 'rate_per_s'):5.1f}/s "
              f"cv {g(t, 'interval_cv'):.2f}")  # fmt: skip
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["measure", "mouth", "listen", "clicks"])
    a = ap.parse_args()
    if a.cmd == "listen":
        cmd_listen()
        return
    path = TUNING / "crackle.json"
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    doc[a.cmd] = {"measure": cmd_measure, "mouth": cmd_mouth, "clicks": cmd_clicks}[a.cmd]()
    path.write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
