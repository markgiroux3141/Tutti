"""The crackle's cause (LEDGER B-168, OPEN A1): do the heard clicks line up with the deep reed's
contact events? The user hears "a geiger counter with maybe 10 random clicks per second";
bassoon_crackle.py finds them from F2 up, random in time but at one moment of the cycle, broadband.

  run    play a held note as B-155's chim runs (bassoon_tuning.play_tuned, the note's ff
         reference, chimneys on; bit for bit with passive/closed), the reed wrapped so each step
         logs its contact set (the active vertices), the slit's area and the pumped flow
         -> reports/woodwind/bassoon/tuning/crackle/contact_<note>.npz
  judge  the clicks on the radiated, the mouthpiece pressure (FS_SIM), the pumped flow and the
         area (bassoon_crackle.split + its event rule), and each cycle's contact history: do the
         click cycles differ from the rest?  -> crackle/contact.json

The reed's step is the engine's own (tutti/woodwind/depth/shell_reed.py); only observed."""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).parent))
import bassoon_crackle as ck  # noqa: E402

OUT = ck.TUNING / "crackle"
NOTES = ("B2", "D3", "G3")


class Logged:
    """The reed, observed: per step the number of active contact vertices, whether the set
    changed, the slit's area and the pumped flow."""

    def __init__(self, reed):
        self.reed = reed
        self.n_act: list[int] = []
        self.changed: list[bool] = []
        self.area: list[float] = []
        self.swept: list[float] = []
        self.sig: list[int] = []  # a hash of the active set (which vertices)
        self._prev = None

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()

    def step(self, dp_pa: float, tongue: float = 0.0):
        area, swept = self.reed.step(dp_pa, tongue)
        act = self.reed.active
        key = act.tobytes()
        self.n_act.append(int(act.sum()))
        self.changed.append(self._prev is not None and key != self._prev)
        self.sig.append(hash(key) & 0x7FFFFFFF)
        self._prev = key
        self.area.append(area)
        self.swept.append(swept)
        return area, swept


class Sub:
    """The reed alone at dt / n: built at n x FS_SIM and stepped n times per tube step, the
    pressure held; returns the last area and the mean pumped flow (the volume's change over the
    tube's step)."""

    def __init__(self, reed, n: int):
        self.reed, self.n = reed, n

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()

    def step(self, dp_pa: float, tongue: float = 0.0):
        sw = 0.0
        for _ in range(self.n):
            area, s = self.reed.step(dp_pa, tongue)
            sw += s
        return area, sw / self.n


def _tag(note: str, k: float | None, sub: int = 1) -> str:
    t = note if k is None else f"{note}_k{k:.0e}"
    return t if sub == 1 else f"{t}_sub{sub}"


def _run(args: tuple) -> str:
    """(note, k_contact or None: the instrument's 1e6, bassoon_practice_live.SEAM; the reed's
    substeps per tube step)."""
    import bassoon_practice_live as pl
    import bassoon_shell_play as sp
    import bassoon_tuning as tu

    from tutti.woodwind.air import FS_SIM

    note, k, sub = args
    if k is not None:  # the contact's penalty, numerical (shell_reed.k_contact_n_m)
        pl.SEAM = dict(pl.SEAM, k_contact=k)
    if sub > 1:  # the reed built at dt / sub (the build's cache keyed on it by the extra entry)
        pl.SEAM = dict(pl.SEAM, dt_sub=sub)
        sp.FS_SIM = FS_SIM * sub
    box = {}

    def hook(sr):
        box["log"] = Logged(Sub(sr, sub) if sub > 1 else sr)
        return box["log"]

    r = tu.play_tuned(note, reed_hook=hook)
    lg = box["log"]
    OUT.mkdir(parents=True, exist_ok=True)
    tag = _tag(note, k, sub)
    np.savez_compressed(OUT / f"contact_{tag}.npz", rad=r["radiated"], fs_rad=r["fs_rad"],
                        mouth=r["mouthpiece_full"].astype(np.float32), fs_sim=float(FS_SIM),
                        n_act=np.array(lg.n_act, np.int16), changed=np.array(lg.changed),
                        sig=np.array(lg.sig, np.int64), area=np.array(lg.area, np.float32),
                        swept=np.array(lg.swept, np.float32))  # fmt: skip
    return f"{tag}: {r['elapsed_s']:.0f} s"


VARIANTS = [(1e5, 1), (None, 1), (1e7, 1), (None, 2), (None, 4)]  # (k_contact, the reed's substeps)


def penalty() -> dict:
    """The crackle against the contact's numerics (if it follows the penalty or the step, it is
    the method's): per note and variant, the radiated crackle (bassoon_crackle.measure, its clicks
    a second), the churn per cycle (counted per tube step), the pitch (the mouthpiece's period)
    and the level."""
    out = {}
    for note in NOTES:
        for k, sub in VARIANTS:
            tag = _tag(note, k, sub)
            p = OUT / f"contact_{tag}.npz"
            if not p.exists():
                continue
            d = np.load(p)
            fs, fr = float(d["fs_sim"]), float(d["fs_rad"])
            rad = d["rad"].astype(float)
            y = rad[int(0.4 * fr) : int(rad.size - 0.05 * fr)]
            q = ck.measure(y, fr, note)
            c = ck.clicks(y, fr, note)
            mo = d["mouth"].astype(float)[int(0.4 * fs) :]
            y48 = signal.resample_poly(mo, int(ck.FS), int(fs))
            marks = ck.cycles(y48, ck.FS, ck._nom(note))
            f0 = ck.FS / float(np.median(np.diff(marks)))
            cents = 1200 * np.log2(f0 / ck._nom(note))
            ch = d["changed"][int(0.4 * fs) :]
            row = {"aper_db": q.get("aper_db"), "kurtosis": q.get("kurtosis"),
                   "clicks_per_s": c.get("rate_per_s"),
                   "churn_per_cycle": float(ch.sum() / (ch.size * f0 / fs)),
                   "cents_approx": float(cents),
                   "level_db": float(10 * np.log10(np.mean(y**2)))}  # fmt: skip
            out[tag] = row
            print(tag, json.dumps({a: round(b, 2) for a, b in row.items()}))
    return out


def listen() -> None:
    """crackle/ab/<note>_{dt,dt2,dt4,k1e5}.wav: the held note as heard (the reed at the tube's
    step), the reed at dt / 2 and dt / 4, the soft penalty; each at -20 LUFS (common.finish)."""
    import bassoon_listen as bl

    from tutti.core.common import finish

    for note in NOTES:
        for name, (k, sub) in {"dt": (None, 1), "dt2": (None, 2), "dt4": (None, 4),
                               "k1e5": (1e5, 1)}.items():  # fmt: skip
            p = OUT / f"contact_{_tag(note, k, sub)}.npz"
            if not p.exists():
                continue
            d = np.load(p)
            fr = float(d["fs_rad"])
            y = d["rad"].astype(float)[int(0.05 * fr) :]
            finish("listen/crackle/ab", f"{note}_{name}", bl._to48k(y, fr), root=ck.TUNING)


def events(x: np.ndarray, fs: float, note: str, t0: float = 0.4) -> np.ndarray:
    """The crackle's clicks (bassoon_crackle's rule: below 8 kHz, the 1 ms envelope over
    CLICK_K x its median), times in s from the note's start."""
    i0 = int(t0 * fs)
    y = signal.resample_poly(x[i0:], int(ck.FS), int(fs)) if fs != ck.FS else x[i0:]
    y = y / (np.sqrt(np.mean(y**2)) + 1e-30)
    _, crackle = ck.split(y, note)
    crackle = signal.sosfiltfilt(signal.butter(8, ck.CLICK_TOP_HZ / (ck.FS / 2), output="sos"),
                                 crackle)  # fmt: skip
    w = int(0.001 * ck.FS)
    env = np.sqrt(np.convolve(crackle**2, np.ones(w) / w, "same"))
    edge = int(0.05 * ck.FS)
    env[:edge], env[-edge:] = 0.0, 0.0
    pk, _ = signal.find_peaks(env, height=ck.CLICK_K * np.median(env[edge:-edge]),
                              distance=int(ck.CLICK_GAP_S * ck.FS))  # fmt: skip
    return t0 + pk / ck.FS


def _lag_s(a: np.ndarray, fa: float, b: np.ndarray, fb: float) -> float:
    """b's delay re a (s), from the cross-correlation of their low bands at fb."""
    a = signal.resample_poly(a, int(fb), int(fa)) if fa != fb else a
    n = min(a.size, b.size)
    lo = signal.butter(4, 800 / (fb / 2), output="sos")
    x, y = signal.sosfiltfilt(lo, a[:n]), signal.sosfiltfilt(lo, b[:n])
    c = signal.correlate(y, x, "full", method="fft")
    lags = np.arange(-n + 1, n)
    ok = (lags >= 0) & (lags < int(0.03 * fb))
    return float(lags[ok][np.argmax(c[ok])] / fb)


def per_cycle(x: np.ndarray, fs: float, note: str, t0: float = 0.4):
    """Each cycle's start (s) and the crackle's energy in it (below 8 kHz, re the median cycle)."""
    i0 = int(t0 * fs)
    y = signal.resample_poly(x[i0:], int(ck.FS), int(fs)) if fs != ck.FS else x[i0:]
    y = y / (np.sqrt(np.mean(y**2)) + 1e-30)
    _, crackle = ck.split(y, note)
    crackle = signal.sosfiltfilt(signal.butter(8, ck.CLICK_TOP_HZ / (ck.FS / 2), output="sos"),
                                 crackle)  # fmt: skip
    m = ck.cycles(y, ck.FS, ck._nom(note))
    e = np.array([np.sum(crackle[a:b] ** 2) for a, b in zip(m[:-1], m[1:], strict=True)])
    k = ck.LOCAL // 2 + 1  # the split leaves the edges as played
    return t0 + m[k : -k - 1] / ck.FS, e[k:-k] / np.median(e[k:-k])


def best_shift(a: np.ndarray, b: np.ndarray, span: int = 4) -> tuple[int, float]:
    """The cycle shift s (b[i + s] ~ a[i]) with the highest Spearman correlation, and it."""
    from scipy.stats import spearmanr

    best = (0, -1.0)
    for s in range(-span, span + 1):
        i = np.arange(max(0, -s), min(a.size, b.size - s))
        if i.size < 20:
            continue
        r = float(spearmanr(a[i], b[i + s]).statistic)
        best = max(best, (s, r), key=lambda q: q[1])
    return best


def cycles_judge() -> dict:
    """Per cycle: the crackle's energy in the radiated, the mouthpiece, the pumped flow; the
    contact's churn. Which follow which, cycle by cycle (Spearman, the best shift of +-4 cycles)."""
    out = {}
    for note in NOTES:
        d = np.load(OUT / f"contact_{note}.npz")
        fs, fr = float(d["fs_sim"]), float(d["fs_rad"])
        tm, em = per_cycle(d["mouth"].astype(float), fs, note)
        tr, er = per_cycle(d["rad"].astype(float), fr, note)
        ts, es = per_cycle(d["swept"].astype(float), fs, note)
        ta, ea = per_cycle(d["area"].astype(float), fs, note)
        ch = d["changed"]
        idx = np.round(tm * fs).astype(int)
        churn = np.array([ch[a:b].sum() for a, b in zip(idx[:-1], idx[1:], strict=True)], float)
        n = min(churn.size, em.size)
        res = {"cycles": int(n),
               "rad_vs_mouth": best_shift(em, er), "swept_vs_mouth": best_shift(em, es),
               "area_vs_mouth": best_shift(em, ea),
               "mouth_vs_churn": best_shift(churn[:n], em[:n], 1),
               "rad_vs_churn": best_shift(churn[:n], er, 6),
               "crackle_cycle_cv": {"mouth": float(np.std(em) / np.mean(em)),
                                    "rad": float(np.std(er) / np.mean(er))}}  # fmt: skip
        out[note] = res
        print(note, json.dumps(res))
    return out


def judge() -> dict:
    out = {}
    for note in NOTES:
        p = OUT / f"contact_{note}.npz"
        if not p.exists():
            continue
        d = np.load(p)
        fs, fr = float(d["fs_sim"]), float(d["fs_rad"])
        ev = {k: events(d[k].astype(float), fs if k != "rad" else fr, note)
              for k in ("rad", "mouth", "swept", "area")}  # fmt: skip
        lag = _lag_s(d["mouth"].astype(float), fs, d["rad"].astype(float), fr)
        # each cycle (marked on the mouthpiece) and its contact history
        mo = d["mouth"].astype(float)
        i0 = int(0.4 * fs)
        y = signal.resample_poly(mo[i0:], int(ck.FS), int(fs))
        marks = i0 + np.round(ck.cycles(y, ck.FS, ck._nom(note)) * fs / ck.FS).astype(int)
        ch, na, sig = d["changed"], d["n_act"], d["sig"]
        cyc = []
        for a, b in zip(marks[:-1], marks[1:], strict=True):
            seg = slice(a, b)
            cyc.append({"t0": a / fs, "t1": b / fs, "changes": int(ch[seg].sum()),
                        "max_act": int(na[seg].max()),
                        "sets": int(np.unique(sig[seg]).size)})  # fmt: skip

        t_start = np.array([c["t0"] for c in cyc])
        t_end = np.array([c["t1"] for c in cyc])

        def which(times: np.ndarray, delay: float, t_start=t_start, t_end=t_end) -> set[int]:
            k = set()
            for t in times - delay:
                hit = np.flatnonzero((t_start <= t) & (t < t_end))
                k.update(int(i) for i in hit)
            return k

        def near(a_t: np.ndarray, b_t: np.ndarray, tol: float) -> float:
            if not a_t.size or not b_t.size:
                return float("nan")
            return float(np.mean([np.min(np.abs(b_t - t)) <= tol for t in a_t]))

        click_c = which(ev["rad"], lag)
        rest = [c for i, c in enumerate(cyc) if i not in click_c]
        hit = [cyc[i] for i in sorted(click_c)]

        def stat(cs: list[dict], key: str) -> list[float]:
            v = [c[key] for c in cs]
            return [float(np.mean(v)), float(np.median(v))] if v else [float("nan")] * 2

        dur = (mo.size - i0) / fs - 0.1
        out[note] = {
            "rate_per_s": {k: v.size / dur for k, v in ev.items()},
            "lag_rad_re_mouth_ms": lag * 1e3,
            "rad_clicks_near_mouth_clicks": near(ev["rad"] - lag, ev["mouth"], 0.002),
            "rad_clicks_near_swept_clicks": near(ev["rad"] - lag, ev["swept"], 0.002),
            "rad_clicks_near_area_clicks": near(ev["rad"] - lag, ev["area"], 0.002),
            "cycles": len(cyc), "click_cycles": len(hit),
            "changes_click_vs_rest": [stat(hit, "changes"), stat(rest, "changes")],
            "sets_click_vs_rest": [stat(hit, "sets"), stat(rest, "sets")],
            "max_act_click_vs_rest": [stat(hit, "max_act"), stat(rest, "max_act")],
        }  # fmt: skip
        print(note, json.dumps(out[note]))
    out = {"events": out, "cycles": cycles_judge()}
    (OUT / "contact.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run", "judge", "penalty", "listen"])
    ap.add_argument("--notes", nargs="*", default=list(NOTES))
    ap.add_argument("--k", nargs="*", type=float, default=None,
                    help="contact penalties N/m to run (default: the instrument's)")  # fmt: skip
    ap.add_argument("--sub", nargs="*", type=int, default=[1],
                    help="the reed's substeps per tube step (dt / n)")  # fmt: skip
    a = ap.parse_args()
    if a.cmd == "run":
        jobs = [(n, k, s) for n in a.notes for k in (a.k or [None]) for s in a.sub]
        with ProcessPoolExecutor(len(jobs)) as ex:
            for msg in ex.map(_run, jobs):
                print(msg, flush=True)
    elif a.cmd == "listen":
        listen()
    elif a.cmd == "penalty":
        doc = json.loads((OUT / "contact.json").read_text(encoding="utf-8"))
        doc["penalty"] = penalty()
        (OUT / "contact.json").write_text(json.dumps(doc, indent=1), encoding="utf-8",
                                          newline="\n")  # fmt: skip
    else:
        judge()


if __name__ == "__main__":
    main()
