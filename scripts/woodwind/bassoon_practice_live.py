"""The practising player, live (the user's idea, 2026-12-08: "the random walk would work as the
continuous note is playing, because some of the issues might be that it's hard to start a note at
pp"). One long note on the deep shell reed: the player starts where the note speaks (mf), then
tries small moves of what a human moves while the note sounds, listens, and keeps a move if the note
sounds more like a real pp: the breath, each lip's press (the jaw and lips through each lip's body:
ShellReed.set_lip_press; the upper and lower separately), the lips' tension (their bodies' spring)
and damping (ShellReed.set_lip_body). At the end it holds the best it found for HOLD_S.

The live ear hears the mouthpiece pressure (all the simulation has while it runs), against the
same note's ff heard the same way (a short run at ff: Bn1's breath, the ff lips): the radiation is
linear, so a band's pp re ff is the same at the reed as in the room. The human target (reports/
woodwind/bassoon/human/README.md H0): the level -17..-11 dB re ff; the 1-1.4 kHz band -21..-34 dB re
ff's (the level's fall plus the band's growth pp -> ff, +10..+17 dB); the note (not the octave, not
silent), never shut (a real pp doesn't beat), steady. The held end is judged offline on the radiated
sound as every other run (level re our ff, > 1 kHz re TinySOL's pp).

A trial: the move ramped over RAMP_S, SETTLE_S to settle, LISTEN_S heard. A (1 + 1) walk with the
1/5 rule on its step; moves Gaussian in [0, 1] units inside the ranges (DOF). Seeded per note.

    uv run python scripts/woodwind/bassoon_practice_live.py --notes C3 E2 --seeds 1 2 --walk-s 16
    # ~35-45 x real time a note under load: 20 s of note ~12-15 min; runs in parallel

-> reports/woodwind/bassoon/practice/live_<note>_s<seed>.json (every trial), live_<note>_s<seed>.wav
(the whole session, -20 LUFS: the search heard), live_<note>_s<seed>_held.wav (the held end),
live_ff.json (the ff heard live and radiated, per note)."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import numpy as np  # noqa: E402

from tutti.core.common import rng  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/practice"
SEAM = {"k_lip": 1e9, "seam_m": 0.45e-3, "seam_slope": 0.09, "seam_power": 1.0, "band": True,
        "e_long_gpa": 1.671, "thick_scale": 1.1392, "k_contact": 1e6, "qs_hz": 2e4}  # fmt: skip
START_S, RAMP_S, SETTLE_S, LISTEN_S, HOLD_S = 0.6, 0.04, 0.12, 0.15, 3.0
# what moves while the note sounds: (low, high, log, first step in [0, 1] units, source)
DOF = {
    "pm_kpa": (0.8, 3.0, True, 0.05, "Fuks & Sundberg 1999 Bn1: pp 1.3-2.2, ff 2.5-3.7 kPa"),
    "press_lo_um": (-400.0, 1500.0, False, 0.03, "provisional: the lower lip's body pressed in"),
    "press_up_um": (-400.0, 1500.0, False, 0.03, "provisional: the upper lip's body pressed in"),
    "k_lip_n_m": (3.3e3, 9.1e4, True, 0.05, "Gazengel 2007: 300-11 um/N"),
    "c_lip_ns_m": (2.0, 29.0, True, 0.05, "Gazengel 2007: 5.8-29 N s/m; to 2 provisional"),
}
NAMES = list(DOF)
TARGET = {"level": (-17.0, -11.0), "band": (-34.0, -21.0)}


def to_params(z: np.ndarray) -> dict:
    out = {}
    for k, zi in zip(NAMES, np.clip(z, 0, 1), strict=True):
        lo, hi, lg = DOF[k][:3]
        out[k] = math.exp(math.log(lo) + zi * math.log(hi / lo)) if lg else lo + zi * (hi - lo)
    return out


def to_z(p: dict) -> np.ndarray:
    z = []
    for k in NAMES:
        lo, hi, lg = DOF[k][:3]
        z.append(math.log(p[k] / lo) / math.log(hi / lo) if lg else (p[k] - lo) / (hi - lo))
    return np.clip(np.array(z), 0, 1)


def hear(p: np.ndarray, area: np.ndarray, area_rest: float, f_nom: float, fs: float) -> dict:
    """The live ear on a window of the mouthpiece pressure: level, the 1-1.4 kHz band (dB), the
    regime (the note's odd harmonics present; the octave has none), the shut share, steadiness."""
    x = p - p.mean()
    lv = 10 * math.log10(float(np.mean(x * x)) + 1e-12)
    w = np.hanning(x.size)
    spec = np.abs(np.fft.rfft(x * w)) ** 2
    f = np.fft.rfftfreq(x.size, 1 / fs)
    band = 10 * math.log10(float(spec[(f >= 1000) & (f < 1400)].sum()) + 1e-12)
    total = float(spec[f > 20].sum()) + 1e-30
    lo, hi = np.searchsorted(f, [f_nom * 2 ** (-60 / 1200), f_nom * 2 ** (60 / 1200)])
    k1 = lo + int(np.argmax(spec[lo:hi])) if hi > lo else lo
    f0 = float(f[k1])
    harm = np.zeros(10)
    for h in range(1, 11):
        j = int(round(h * f0 / (f[1] - f[0])))
        if j + 3 < spec.size:
            harm[h - 1] = spec[max(j - 3, 0) : j + 4].sum()
    odd = harm[0::2].sum() / (harm.sum() + 1e-30)
    thirds = [x[k : k + x.size // 3] for k in range(0, x.size - x.size // 3 + 1, x.size // 3)][:3]
    lvs = [10 * math.log10(float(np.mean(t * t)) + 1e-12) for t in thirds]
    return {"level_db": lv, "band_db": band, "harm_share": float(harm.sum() / total),
            "odd_share": float(odd), "f0_hz": f0, "shut": float(np.mean(area < 0.01 * area_rest)),
            "unsteady_db": float(np.std(lvs))}  # fmt: skip


def judge(h: dict, ff: dict, margin: float) -> tuple[float, dict]:
    """The practising score (lower better) against the target re the note's ff."""
    lv, bd = h["level_db"] - ff["level_db"], h["band_db"] - ff["band_db"]
    parts = {"re_ff_db": lv, "band_re_ff_db": bd}
    if lv < -45:
        return 60.0, {**parts, "why": "silent"}
    if h["odd_share"] < 0.1 or h["harm_share"] < 0.5:
        return 50.0 + max(0.0, 0.5 - h["harm_share"]), {**parts, "why": "not the note"}
    (l0, l1), (b0, b1) = TARGET["level"], TARGET["band"]
    parts.update(
        level=max(0.0, lv - l1) + max(0.0, l0 - lv),
        band=0.5 * (max(0.0, bd - b1) + max(0.0, b0 - bd)),
        shut=20.0 * h["shut"],
        unsteady=2.0 * max(0.0, h["unsteady_db"] - 0.5),
        lip=10.0 * max(0.0, margin - 0.1),  # the linearised cushion pulling: outside its range
    )
    return sum(
        v for k, v in parts.items() if k in ("level", "band", "shut", "unsteady", "lip")
    ), parts


class Player:
    """Installed as the shell's reed (bassoon_shell_play._DEEP): steps the reed, hears, moves."""

    def __init__(self, reed, note: str, f_nom: float, ff: dict | None, params: dict,
                 walk_s: float, seed: int, replay: tuple | None = None):  # fmt: skip
        self.reed, self.ff, self.f_nom = reed, ff, f_nom
        self.replay = replay  # (the found params, the ramp s; 0: start there, no mf before)
        self.fs = 1.0 / reed.dt
        self.g = rng(seed, f"practice live {note}")
        self.params = dict(params)
        self.k0 = reed._kb
        self.base = dict(params)
        self.z_parent = to_z(params)
        self.sig = np.array([DOF[k][3] for k in NAMES])
        self.score_parent = None
        self.log: list[dict] = []
        self.i = 0
        self.walk_end = int((START_S + walk_s) * self.fs)
        self.next_t = int(START_S * self.fs)  # the first listen (the start itself)
        self.phase = "listen0"
        self.ramp = None
        self.p_hist = None
        self.a_hist = None
        self.wins: list[bool] = []

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def attach(self, ctl) -> None:
        self.pm = ctl.mouth_pa
        n = self.pm.size
        self.p_hist = np.zeros(n, np.float32)
        self.a_hist = np.zeros(n, np.float32)

    def reset(self) -> None:
        self.reed.reset()

    def _apply(self, p: dict) -> None:
        self.reed.set_lip_press(np.array([p["press_lo_um"], p["press_up_um"]]) * 1e-6
                                if self.reed.n_body == 2 else p["press_lo_um"] * 1e-6)  # fmt: skip
        self.reed.set_lip_body(k_b=p["k_lip_n_m"], c_b=p["c_lip_ns_m"])

    def _start_move(self, target: dict, ramp_s: float = RAMP_S) -> None:
        n_r = int(ramp_s * self.fs)
        i = self.i
        pm0 = float(self.pm[i])
        pm1 = target["pm_kpa"] * 1e3
        j = min(i + n_r, self.pm.size)
        self.pm[i:j] = np.linspace(pm0, pm1, n_r)[: j - i]
        self.pm[j:] = pm1
        self.ramp = (i, n_r, dict(self.params), dict(target))

    def _listen(self) -> tuple[float, dict]:
        n_l = int(LISTEN_S * self.fs)
        h = hear(self.p_hist[self.i - n_l : self.i].astype(float),
                 self.a_hist[self.i - n_l : self.i].astype(float), self.reed.area_rest,
                 self.f_nom, self.fs)  # fmt: skip
        if self.ff is None:
            return 0.0, h
        s, parts = judge(h, self.ff, self.reed.lip_margin())
        return s, {**h, **parts, "lip_n": self.reed.lip_force_n()}

    def step(self, dp_pa: float, tongue: float = 0.0):
        i = self.i
        if self.ramp is not None and (i - self.ramp[0]) % 48 == 0:
            i0, n_r, a, b = self.ramp
            w = min((i - i0) / n_r, 1.0)
            self.params = {k: a[k] + w * (b[k] - a[k]) for k in a}
            self._apply(self.params)
            if w >= 1.0:
                self.ramp = None
        area, u_sw = self.reed.step(dp_pa, tongue)
        self.p_hist[i] = self.pm[i] - dp_pa
        self.a_hist[i] = area
        self.i = i + 1
        if self.i >= self.next_t and self.ff is not None:
            self._decide()
        return area, u_sw

    def _decide(self) -> None:
        s, h = self._listen()
        t = self.i / self.fs
        if self.phase == "listen0":
            self.score_parent = s
            self.log.append({"t": t, "score": s, "kept": True, "params": dict(self.params), **h})
            if self.replay is not None:  # no walk: ease into the found embouchure and hold it
                target, ramp_s = self.replay
                if ramp_s > 0:
                    self._start_move(target, ramp_s)
                self.phase = "hold"
                self.hold_from = self.i + int((ramp_s + 0.5) * self.fs if ramp_s > 0 else 0)
                self.next_t = self.pm.size - 1
                return
        elif self.phase == "trial":
            won = s <= self.score_parent
            self.wins.append(won)
            if won:
                self.score_parent, self.z_parent = s, to_z(self.params)
            self.log.append({"t": t, "score": s, "kept": won, "params": dict(self.params), **h})
            recent = self.wins[-10:]
            if len(recent) >= 5:  # the 1/5 rule
                self.sig *= 1.15 if np.mean(recent) > 0.2 else 0.9
                self.sig = np.clip(self.sig, 0.005, 0.2)
        elif self.phase == "hold":
            self.log.append({"t": t, "score": s, "kept": True, "params": dict(self.params),
                             "held": True, **h})  # fmt: skip
            self.next_t = self.pm.size + 1
            return
        if self.i >= self.walk_end:  # the walk's over: hold the best kept
            best = min((e for e in self.log if e["kept"]), key=lambda e: e["score"])
            self._start_move(best["params"])
            self.phase = "hold"
            self.hold_from = self.i + int((RAMP_S + 0.5) * self.fs)
            self.next_t = self.pm.size - 1
            return
        z = np.clip(self.z_parent + self.sig * self.g.standard_normal(len(NAMES)), 0, 1)
        self._start_move(to_params(z))
        self.phase = "trial"
        self.next_t = self.i + int((RAMP_S + SETTLE_S + LISTEN_S) * self.fs)


def session(args: tuple) -> dict:
    """One note: ``mode`` 'ff' (the reference, frozen) or 'walk'. Returns the log, the live ff
    heard, the radiated measures of the end (or of the ff), the audio."""
    note, mode, ff, seed, walk_s, x_lip_mm = args[:6]
    replay = args[6] if len(args) > 6 else None  # mode 'replay': (params, ramp_s)
    import bassoon_b3 as b3
    import bassoon_pp_god as god
    import bassoon_pp_probe as ppp
    import bassoon_reed_lab as lab
    import bassoon_shell_play as sp

    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind.air import RHO, C

    sp.CACHE_BUILDS = False
    m = b3.midi(note)
    dyn = "ff" if mode == "ff" else "mf"
    lip_n = b3.lip_force_n(m, dyn, "paired")
    pm = b3.breath_pa(m, dyn)
    # the ff: the player's ff lips (Gazengel's 'human small', 'human auto' at ff); the walk starts
    # at the mf lip force with the same relaxed lips, two, at x_lip_mm
    var = dict(SEAM, tag="live", two_lips=True, x_lip_mm=x_lip_mm, body="human small")
    sr = sp.build(lip_n, True, k_lip=var.pop("k_lip"), var=var)
    sr.reset()
    params = {"pm_kpa": pm / 1e3, "press_lo_um": 0.0, "press_up_um": 0.0,
              "k_lip_n_m": sr._kb, "c_lip_ns_m": 2 * sr._cu}  # fmt: skip
    dur = 1.5 if mode == "ff" else START_S + walk_s + HOLD_S + 0.6
    if mode == "replay":
        dur = START_S + replay[1] + 0.5 + HOLD_S
        if replay[1] == 0:  # the cold start: the found embouchure and breath from the first sample
            params = dict(replay[0])
            pm = params["pm_kpa"] * 1e3
            dur = START_S + HOLD_S
    player = Player(sr, note, b3.hz(m), ff if mode in ("walk", "replay") else None, params,
                    walk_s, seed, replay)  # fmt: skip
    player._apply(params)
    sp._DEEP["reed"] = player
    inner = br.simulate

    def sim(bore, ctl, reed, **kw):
        player.attach(ctl)
        return inner(bore, ctl, reed, **kw)

    br.simulate = sim
    channel = b3.main_bassoon().reed_channel_m3()
    pump = RHO * C * C * abs(sr.vol_compliance_m3_pa)
    lump = max(br.GROTHE_VEQ_M3 - channel - pump, 0.0)
    b3.breath_pa = lambda _m, _d, _p=pm: _p
    t0 = time.perf_counter()
    r = b3.play(note, "pp", lip_n=lip_n, dur_s=dur, full=True,
                reed_kw={"s0_m2": sr.flow_area_rest, "volume_m3": lump}, veq=False)  # fmt: skip
    br.simulate = inner
    rad_all = np.asarray(r["radiated"], float)
    fs_r = lab.FS_RAD
    if mode == "ff":
        i0 = int(1.0 * player.fs)
        live = hear(player.p_hist[i0:].astype(float), player.a_hist[i0:].astype(float),
                    sr.area_rest, b3.hz(m), player.fs)  # fmt: skip
        seg = rad_all[int(0.6 * fs_r) :]
    else:
        seg = rad_all[int(player.hold_from / player.fs * fs_r) :]
        live = None
    out = {"note": note, "mode": mode, "seed": seed, "elapsed_s": time.perf_counter() - t0,
           "log": player.log, "live": live, "level_db": 20 * math.log10(float(np.std(seg)) + 1e-12),
           "x_lip_mm": x_lip_mm, "rad": rad_all.astype(np.float32), "fs_rad": fs_r}  # fmt: skip
    try:
        f0 = god.refine_f0(seg, fs_r, b3.hz(m), span_c=60.0)
        out.update(ppp.hf_measures(seg, fs_r, f0))
        out["f0_hz"] = f0
    except Exception as e:  # noqa: BLE001 (a silent or broken end)
        out["hf_error"] = repr(e)[:200]
    return out


def write_wav(path: Path, x: np.ndarray, fs: float) -> None:
    import soundfile as sf
    from scipy import signal

    from tutti.core.common import FS, loudness_gain

    y = np.asarray(signal.resample_poly(np.asarray(x, float), FS, int(fs)), float)
    f = int(0.02 * FS)
    y[:f] *= np.linspace(0, 1, f)
    y[-f:] *= np.linspace(1, 0, f)
    sf.write(path, (y * loudness_gain(y)).astype(np.float32), FS)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--notes", nargs="+", default=["C3"])
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--walk-s", type=float, default=16.0)
    ap.add_argument("--x-lip-mm", type=float, default=10.75)
    ap.add_argument("--replay", nargs="+", metavar="TAG",
                    help="no walk: these sessions' best embouchures (live_D3_s1 ...)")  # fmt: skip
    ap.add_argument("--ramp-s", type=float, nargs="+", default=[1.0, 0.3, 0.0],
                    help="the ease from mf into it (0: start there cold)")  # fmt: skip
    ap.add_argument("--jobs", type=int, default=12)
    a = ap.parse_args()
    if a.replay:
        a.notes = sorted({json.loads((OUT / f"{t}.json").read_text(encoding="utf-8"))["note"]
                          for t in a.replay})  # fmt: skip
    OUT.mkdir(parents=True, exist_ok=True)
    ts = json.loads((ROOT / "reports/woodwind/bassoon/human/target.json").read_text(
        encoding="utf-8"))["per_note"]["TinySOL"]  # fmt: skip
    ref_path = OUT / "live_ff.json"
    refs = json.loads(ref_path.read_text(encoding="utf-8")) if ref_path.exists() else {}
    key = lambda n: f"{n} x{a.x_lip_mm:g}"  # noqa: E731
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        need = [n for n in a.notes if key(n) not in refs]
        for n, r in zip(need, ex.map(session, [(n, "ff", None, 0, 0.0, a.x_lip_mm) for n in need]),
                        strict=True):  # fmt: skip
            refs[key(n)] = {k: r.get(k) for k in ("live", "level_db", "above_1k_db", "f0_hz")}
            print(f"{n} ff: {refs[key(n)]}", flush=True)
        ref_path.write_text(json.dumps(refs, indent=1), encoding="utf-8", newline="\n")
        x_tag = f"_x{a.x_lip_mm:g}" if a.x_lip_mm != 10.75 else ""
        if a.replay:  # each session's best kept embouchure, eased into from mf (or started cold)
            jobs, tags = [], []
            for name in a.replay:
                rec = json.loads((OUT / f"{name}.json").read_text(encoding="utf-8"))
                kept = [e for e in rec["log"] if e.get("kept") and not e.get("held")]
                best = min(kept, key=lambda e: e["score"])["params"]
                for ramp in a.ramp_s:
                    jobs.append((rec["note"], "replay", refs[key(rec["note"])]["live"], 0, 0.0,
                                 a.x_lip_mm, (best, ramp)))  # fmt: skip
                    tags.append(f"{name}_replay_r{ramp:g}")
        else:
            jobs = [(n, "walk", refs[key(n)]["live"], s, a.walk_s, a.x_lip_mm)
                    for n in a.notes for s in a.seeds]  # fmt: skip
            tags = [f"live_{n}_s{s}{x_tag}" for n in a.notes for s in a.seeds]
        for tag, r in zip(tags, ex.map(session, jobs), strict=True):
            n, s = r["note"], r["seed"]
            ff = refs[key(n)]
            write_wav(OUT / f"{tag}.wav", r["rad"], r["fs_rad"])
            held = r["rad"][-int(HOLD_S * r["fs_rad"]) :]
            write_wav(OUT / f"{tag}_held.wav", held, r["fs_rad"])
            judge_end = {"re_ff_db": r["level_db"] - ff["level_db"]}
            if "above_1k_db" in r:
                judge_end["above_1k_re_tinysol_pp_db"] = (
                    r["above_1k_db"] - ts[f"{n} pp"]["above_1k_db"]
                )
            rec = {k: v for k, v in r.items() if k != "rad"}
            rec["held_judged"] = judge_end
            (OUT / f"{tag}.json").write_text(json.dumps(rec, indent=1, default=float),
                                             encoding="utf-8", newline="\n")  # fmt: skip
            kept = [e for e in r["log"] if e.get("kept")]
            best = min(kept, key=lambda e: e["score"]) if kept else {}
            print(f"{tag} {n} s{s}: {len(r['log'])} trials, best {best.get('score')}: "
                  f"{ {k: round(v, 2) for k, v in best.get('params', {}).items()} } | held "
                  f"{judge_end} [{r['elapsed_s']:.0f} s]", flush=True)  # fmt: skip


if __name__ == "__main__":
    main()
