"""The soft seal: a hand-of-God leak at the reed's tip that irons out as the blades press together
(the user, 2026-12-10: "a real reed is an imperfect edge and wouldn't stop air the moment it shuts.
It can be porous, have some warp etc. The 'give' in the reed would allow the reed to leak air until
there's enough pressure to iron out the warp and other imperfections and completely stop airflow.
Maybe this is our God force...").

The deep reed's blades meet on a stiff penalty (``ShellReed.k_contact_n_m``, ~0.1 um of
penetration): the slit's area is the tip row's geometric gap, and the flow stops the step the gap
does. Its closing edge already matches the only measured bassoon reed's (Ishibashi & Idogawa 1985,
optical: G2 0.253 ms against 0.252, LEDGER B-025), so the blades don't arrive too fast; but light
measures the visible gap, not the air. This wrapper (the engine untouched, as
bassoon_contact_log.py) changes only the flow area the reed hands the tube:

Each tip vertex's half gap g is read through an imperfect surface, heights spread evenly over +-d
(warp, fibres, a wet porous edge; magic: d is swept, not sourced). The passage is the mean of
max(g + z, 0):

    p(g) = g                    for g >= d
         = (g + d)^2 / (4 d)    for -d < g < d         (C1 at both ends)
         = 0                    for g <= -d

Open, g is the geometric half gap (the passage begins to shrink faster from d above contact).
Touching (the vertex in the penalty's active set), the blades are stopped at g ~ 0, and the
imperfections give under the contact force F: g = -d F / F_seal (the seal's stiffness, F_seal per
vertex = ``fseal_n`` over the free tip vertices). At first touch the passage is d / 4 per blade;
it closes when the clamp reaches F_seal. The clamp follows dp, so a light pp closing leaks for more
of the shut phase than a hard ff one: the timbre's change with the dynamic may come out of it.

Played as bassoon_shell_play.one on the onset rig's reed (``bassoon_shell_onset.SEAM``, the rig's
lip), at each note's pp and ff, per variant (d um, F_seal N) against the bare reed (d 0):
whole notes, level re main's ff (TinySOL's pp re ff), radiated > 1 / > 2 kHz re TinySOL's same
dynamic, the band tilt, the closing edge (``bassoon_corners.edges`` on the flow area) and the
wrapper's leak while touching.

    uv run python scripts/woodwind/bassoon_soft_seal.py run --jobs 14
    uv run python scripts/woodwind/bassoon_soft_seal.py show

Writes reports/woodwind/bassoon/soft_seal/seal.json (one row per note, dyn, variant).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

OUT = ROOT / "reports/woodwind/bassoon/soft_seal"
NOTES = ("C2", "E2", "G2", "C3", "D3")
DYNS = ("pp", "ff")
# (d um, F_seal N over the whole tip, the tip's contact stiffness N/m per vertex or None for the
# engine's 1e6): magic, swept. The soft contact (the user, 2026-12-10: "A truly soft contact, with
# tens of um of give ... we should probably try this"): the tip row's penalty k (critically damped,
# as the engine's) lowered so the clamp's ~0.01-0.05 N a vertex sinks it tens of um; the seam
# band's contacts keep the engine's (they set the reed's static law). The flow still stops at a
# zero gap: the give acts on the blades' motion (their pumped flow), not on the jet's area.
VARIANTS: dict[str, tuple[float, float, float | None]] = {
    "bare": (0.0, 0.0, None),
    "d15_f0.03": (15.0, 0.03, None),
    "d15_f0.3": (15.0, 0.3, None),
    "d50_f0.03": (50.0, 0.03, None),
    "d50_f0.3": (50.0, 0.3, None),
    "d150_f0.03": (150.0, 0.03, None),
    "d150_f0.3": (150.0, 0.3, None),
    "k3e4": (0.0, 0.0, 3e4),
    "k1e4": (0.0, 0.0, 1e4),
    "k3e3": (0.0, 0.0, 3e3),
    "k1e3": (0.0, 0.0, 1e3),
    "kall1e5": (0.0, 0.0, None),
    "kall1e4": (0.0, 0.0, None),
    "nopump": (0.0, 0.0, None),
    "pumplp1500": (0.0, 0.0, None),
    "arealp1500": (0.0, 0.0, None),
    "arealp2000": (0.0, 0.0, None),
    "arealp3000": (0.0, 0.0, None),
    "film1": (0.0, 0.0, None),
    "film1_nosq": (0.0, 0.0, None),
    "wall": (0.0, 0.0, None),
    "d150_f0.3_wall": (150.0, 0.3, None),
}
# The tube's wall loss fitted to Grothe Fig. 2.14's measured impedance (bassoon_reed.GROTHE_WALL;
# bassoon_b3.play's wall "grothe"), never scored above 4 kHz (B-155: 1.4-4 kHz only; B-194).
PLAY: dict[str, dict] = {"wall": {"wall": "grothe"}, "d150_f0.3_wall": {"wall": "grothe"}}
# The gap's viscous flow (the user, 2026-12-10: "Air has viscosity and would drag as it moved around
# a corner, would this smooth anything out?"): `ShellReed.film_rows`, the first 4 element rows
# from the tip (~4 mm) as a channel with Poiseuille's loss per strip behind a Bernoulli entry, at
# air's viscosity (B-113, the same law, judged then only on the pp onset); with and without the
# squeeze between the blades. The flow law is hooked into simulate by bassoon_human_loop.
FILM: dict[str, dict] = {
    "film1": {"film_rows": 4, "film_mu_x": 1.0},
    "film1_nosq": {"film_rows": 4, "film_mu_x": 1.0, "film_squeeze": False},
}
# Attribution (hands of God, 2026-12-10): where does the flow's > 1.4 kHz come from? "kall": every
# contact softened (the seam band's too: the sides' slap; the reed's static law moves with it);
# "nopump": the blades' swept flow withheld from the tube; "pumplp": it low-passed (two poles at
# the cutoff); "arealp": the slit's area handed to the tube low-passed (the jet's edge rounded).
EXTRA: dict[str, dict] = {
    "kall1e5": {"k_all": 1e5},
    "kall1e4": {"k_all": 1e4},
    "nopump": {"pump_gain": 0.0},
    "pumplp1500": {"pump_lp_hz": 1500.0},
    "arealp1500": {"area_lp_hz": 1500.0},
    "arealp2000": {"area_lp_hz": 2000.0},
    "arealp3000": {"area_lp_hz": 3000.0},
}
RHO = 1.2
FLOW_BANDS = ((0, 500), (500, 1000), (1000, 1400), (1400, 2000), (2000, 3000), (3000, 4000),
              (4000, 6000))  # fmt: skip


class SoftSeal:
    """The reed, its tip read through an imperfect, yielding surface (see the module's doc), its
    tip's contact optionally softened (``k_tip``); logs dp, the area and the pumped flow."""

    def __init__(
        self,
        reed,
        d_m: float,
        fseal_n: float,
        k_tip: float | None = None,
        extra: dict | None = None,
    ):
        from tutti.woodwind.air import FS_SIM

        self.reed = reed
        self.d = float(d_m)
        nt = reed.n_tip_c
        self.fseal_v = float(fseal_n) / max(nt, 1)
        extra = extra or {}
        k_all = extra.get("k_all")
        for k_new, n_soft in ((k_tip, nt), (k_all, len(reed.c_contact))):
            if k_new is None:
                continue
            m_eff = 1.0 / np.einsum("ir,ir->i", reed.p_c[:n_soft], reed.p_c[:n_soft])
            c = 2 * np.sqrt(k_new * m_eff)
            reed.c_contact = np.array(reed.c_contact, float)
            reed.kappa = np.array(reed.kappa, float)
            reed.c_contact[:n_soft] = c
            reed.kappa[:n_soft] = k_new + 2 * c / reed.h
            reed._lu_key, reed._lu = None, None
            k_tip = k_new if k_tip is None else k_tip
        self.pump_gain = float(extra.get("pump_gain", 1.0))

        def pole(fc):
            return None if fc is None else float(np.exp(-2 * np.pi * fc / FS_SIM))

        self.a_pump = pole(extra.get("pump_lp_hz"))
        self.a_area = pole(extra.get("area_lp_hz"))
        self.lp_state = {"pump": [0.0, 0.0], "area": [0.0, 0.0]}
        self.k_c = float(reed.k_contact_n_m if k_tip is None else k_tip)
        self.c_c = np.asarray(reed.c_contact, float)[:nt]
        self.n_touch = 0  # steps with any tip vertex touching
        self.n_leak = 0  # of those, steps still leaking
        self.leak_sum = 0.0  # the leak's area while touching, summed (m^2)
        self.force_max = 0.0
        self.pen_max = 0.0  # the tip's deepest penetration (m)
        self.log_dp, self.log_area, self.log_swept = [], [], []

    def __getattr__(self, name):
        return getattr(self.reed, name)

    def reset(self) -> None:
        self.reed.reset()
        self.lp_state = {"pump": [0.0, 0.0], "area": [0.0, 0.0]}

    def passage(self, g: np.ndarray) -> np.ndarray:
        d = self.d
        return np.where(g >= d, g, np.where(g <= -d, 0.0, (g + d) ** 2 / (4 * d)))

    def _lp(self, key: str, a: float | None, x: float) -> float:
        """Two cascaded one-pole low-passes (unity gain at DC) at the tube's rate."""
        if a is None:
            return x
        s = self.lp_state[key]
        s[0] = a * s[0] + (1 - a) * x
        s[1] = a * s[1] + (1 - a) * s[0]
        return s[1]

    def step(self, dp_pa: float, tongue: float = 0.0):
        area, swept = self._step(dp_pa, tongue)
        area = max(self._lp("area", self.a_area, area), 0.0)
        swept = self.pump_gain * self._lp("pump", self.a_pump, swept)
        self.log_dp.append(dp_pa)
        self.log_area.append(area)
        self.log_swept.append(swept)
        return area, swept

    def _step(self, dp_pa: float, tongue: float = 0.0):
        area, swept = self.reed.step(dp_pa, tongue)
        r = self.reed
        self.pen_max = max(self.pen_max, -float(np.min(r.tip_w_now)))
        if self.d <= 0:
            return area, swept
        g = np.array(r.tip_w_now, float)
        nt = r.n_tip_c
        act = np.asarray(r.active[:nt], bool)
        if act.any():
            gc = r._rest_c[:nt] + r.p_c[:nt] @ r.q
            gd = r.p_c[:nt] @ r.v
            f = np.maximum(-(self.k_c * gc + self.c_c * gd), 0.0) * act
            self.force_max = max(self.force_max, float(f.max()))
            gi = g[r.c_idx]
            gi = np.where(act, -self.d * f / self.fseal_v, gi)
            g[r.c_idx] = gi
        flow = float(2 * np.dot(r.tip_w, self.passage(g)))
        if act.any():
            self.n_touch += 1
            geo = float(2 * np.dot(r.tip_w, np.maximum(np.array(r.tip_w_now, float), 0.0)))
            leak = flow - geo
            if leak > 1e-12:
                self.n_leak += 1
                self.leak_sum += leak
        if r.side_leak is not None:
            a, c = r.side_leak
            flow += a * flow / (flow + c)
        return flow, swept


def flow_bands(w: SoftSeal, note: str) -> dict | None:
    """The jet (area x Bernoulli on the logged dp), the pumped flow and their sum over the sustain:
    harmonic power per FLOW_BANDS, dB re the total's below 500 Hz."""
    import bassoon_b3 as b3
    from bassoon_pp_god import refine_f0

    from tutti.woodwind.air import FS_SIM

    i0 = int(b3.BODY_S * FS_SIM)
    dp = np.asarray(w.log_dp[i0:], float)
    if dp.size < FS_SIM // 2:
        return None
    area = np.asarray(w.log_area[i0:], float)
    pump = np.asarray(w.log_swept[i0:], float)
    jet = area * np.sqrt(2 * np.abs(dp) / RHO) * np.sign(dp)
    try:
        f0 = refine_f0(dp[: int(FS_SIM)] - dp.mean(), FS_SIM, b3.hz(b3.midi(note)), span_c=100.0)
    except Exception:  # noqa: BLE001 (no periodic note)
        return None
    n = 1 << int(np.ceil(np.log2(dp.size)) + 1)
    f = np.fft.rfftfreq(n, 1 / FS_SIM)
    fk = f0 * np.arange(1, int(6000 / f0) + 1)

    def harm(x):
        sp_ = np.abs(np.fft.rfft((x - x.mean()) * np.hanning(x.size), n)) ** 2
        return np.array([sp_[np.abs(f - h) < 0.3 * f0].max() for h in fk])

    out, ref = {}, None
    for k, x in (("total", jet + pump), ("jet", jet), ("pumped", pump)):
        p = harm(x)
        b = [float(np.sum(p[(fk >= lo) & (fk < hi)])) for lo, hi in FLOW_BANDS]
        ref = b[0] if ref is None else ref
        out[k] = [10 * np.log10(v / ref + 1e-30) for v in b]
    return out


def one(args: tuple) -> dict:
    note, dyn, name = args[:3]
    audio = len(args) > 3 and bool(args[3])
    import bassoon_b3 as b3
    import bassoon_shell_onset as so
    import bassoon_shell_play as sp

    d_um, fseal, k_tip = VARIANTS[name]
    built, got = {}, {}
    orig, orig_play = sp.build, b3.play

    def build(*a, **k):
        sr = orig(*a, **k)
        w = SoftSeal(sr, d_um * 1e-6, fseal, k_tip, EXTRA.get(name))
        built["w"] = w
        return w

    def play(*a, **k):
        got["r"] = orig_play(*a, **(k | PLAY.get(name, {})))
        return got["r"]

    if name in FILM:
        import bassoon_human_loop  # noqa: F401 (hooks the film's flow law into simulate)
    sp.build = build
    b3.play = play
    t0 = time.perf_counter()
    try:
        var = dict(so.SEAM, tag=f"seal_{name}", **FILM.get(name, {}))
        row = sp.one((note, dyn, False, tuple(var.items())))
    except Exception as exc:  # noqa: BLE001 (a silent run fails the analysis)
        return {"note": note, "dyn": dyn, "variant": name, "error": repr(exc)}
    finally:
        sp.build, b3.play = orig, orig_play
    if audio and "r" in got:
        row["radiated"] = np.asarray(got["r"]["radiated"], np.float32)
        row["fs_rad"] = float(got["r"]["fs_trace"]) * b3.DEC / 2  # play's radiated: FS_SIM / 2
    w = built.get("w")
    if w is not None:
        row["pen_max_um"] = w.pen_max * 1e6
        row["flow_bands"] = flow_bands(w, note)
    if w is not None and w.d > 0:
        tube_steps = w.reed.steps // max(getattr(w.reed, "substeps", 1), 1)
        row["seal"] = {
            "touch_share": w.n_touch / max(tube_steps, 1),
            "leak_share_of_touch": w.n_leak / max(w.n_touch, 1),
            "leak_mean_rel": (w.leak_sum / max(w.n_leak, 1)) / w.reed.flow_area_rest,
            "force_max_n": w.force_max,
        }
    row["variant"] = name
    row["elapsed_total_s"] = time.perf_counter() - t0
    return row


def show(rows: list[dict]) -> None:
    import bassoon_reed_lab as lab

    ts = lab.tinysol_refs()
    ffl = lab.ff_levels()
    print("note dyn variant     | regime  c    | shut  min  | close/open ms | re ff (TS)  | "
          ">1k re TS  >2k re TS | tilt 0.5-1 1-1.4 1.4-2 2-4 (TS) | "
          "touch leak% leak/S0")  # fmt: skip
    for r in rows:
        if "error" in r:
            print(f"{r['note']:4} {r['dyn']} {r['variant']:11} | error {r['error'][:60]}")
            continue
        ref = ts.get((r["note"], r["dyn"]), {})
        reg = "note" if r["whole"] else ("silent" if not r["sounds"] else
                                         "/".join(dict.fromkeys(r["regimes"])))  # fmt: skip
        c = r["cents"] if r["cents"] is not None else float("nan")
        e = r.get("edges") or {}
        nan = float("nan")
        lvl = r["level_db"] - ffl[r["note"]]
        line = (f"{r['note']:4} {r['dyn']} {r['variant']:11} | {reg[:7]:7} {c:+4.0f} | "
                f"{r['closed']:.2f} {r['open_min']:5.2f} | "
                f"{e.get('close_ms', nan):5.3f} {e.get('open_ms', nan):5.3f} | "
                f"{lvl:+5.1f} ({ref.get('re_ff_db', nan):+5.1f})")  # fmt: skip
        if "above_1k_db" in r and ref:
            line += (f" | {r['above_1k_db'] - ref['above_1k_db']:+6.1f}    "
                     f"{r['above_2k_db'] - ref['above_2k_db']:+6.1f}  ")  # fmt: skip
        else:
            line += " |                     "
        if r.get("tilt") and ref.get("tilt"):
            line += (
                " | "
                + " ".join(f"{a:+4.0f}" for a in r["tilt"])
                + " ("
                + " ".join(f"{b:+4.0f}" for b in ref["tilt"])
                + ")"
            )
        s = r.get("seal")
        if s:
            line += (f" | {s['touch_share']:.2f} {100 * s['leak_share_of_touch']:4.0f}% "
                     f"{s['leak_mean_rel']:.3f}")  # fmt: skip
        print(line)
    fl = [r for r in rows if r.get("flow_bands")]
    if not fl:
        return
    print("\nthe flow at the reed (harmonics per band, dB re the total's < 500 Hz): total | "
          "pumped - jet; penetration")  # fmt: skip
    head = " ".join(f"{lo / 1e3:g}-{hi / 1e3:g}k".rjust(8) for lo, hi in FLOW_BANDS[1:])
    print(f"note dyn variant     | pen um | total {head} | pumped - jet {head}")
    for r in fl:
        b = r["flow_bands"]
        tot = " ".join(f"{v:+8.1f}" for v in b["total"][1:])
        dif = " ".join(f"{p - j:+8.1f}" for p, j in zip(b["pumped"][1:], b["jet"][1:], strict=True))
        print(f"{r['note']:4} {r['dyn']} {r['variant']:11} | {r.get('pen_max_um', 0):6.1f} | "
              f"      {tot} |              {dif}")  # fmt: skip


def listen(notes: list[str], variants: list[str], jobs: int, sub: str = "listen") -> None:
    """Per note: ``<note>_matched.wav`` (each clip at -20 LUFS: per variant its pp then ff, then
    TinySOL's pp, ff) and ``<note>_levels.wav`` (per variant pp then ff at one gain: the dynamic
    range as played), screened by tutti.woodwind.describe."""
    import bassoon_onset_listen as ol
    import bassoon_reed_dyn_listen as dl
    import soundfile as sf

    from tutti.core.common import FS, loudness_gain

    tasks = [(n, d, v, True) for n in notes for v in variants for d in DYNS]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        rows = list(ex.map(one, tasks))
    out = OUT / sub
    out.mkdir(parents=True, exist_ok=True)
    gap = np.zeros(int(1.5 * FS))  # 0.6 s ran the clips together (the user, 2026-12-10)
    label = {v: ("ours_bare" if v == "bare" else f"ours_seal_{v}") for v in variants}
    lines = ["The soft seal, by ear (bassoon_soft_seal.py listen). -20 LUFS unless noted.",
             "Each note's clips, in order, also one file each in <note>/ (numbered in the order "
             "<note>_matched.wav plays them), 1.5 s of silence between clips.", ""]  # fmt: skip
    for n in notes:
        name = n.replace("#", "s")
        each = out / name
        each.mkdir(exist_ok=True)
        for old in each.glob("*.wav"):
            old.unlink()
        matched, levels, order, scr = [], [], [], []
        for v in variants:
            pair = []
            for d in DYNS:
                r = next(q for q in rows if q["note"] == n and q["variant"] == v and q["dyn"] == d)
                if "error" in r or "radiated" not in r:
                    scr.append(f"  {v} {d}: ERROR {r.get('error', 'no audio')[:60]}")
                    continue
                x = ol._clip(r)
                pair.append(x)
                matched.append(x * loudness_gain(x))
                order.append(f"{label[v]}_{d}")
                reg = "note" if r["whole"] else "/".join(dict.fromkeys(r["regimes"]))
                scr.append(f"  {v:11} {d}: {reg[:12]:12} | {ol._screen(r, n)}")
            if pair:
                g = loudness_gain(np.concatenate(pair))
                levels += [x * g for x in pair]
        for d in DYNS:
            ref = dl._tinysol(n, d, 2.0)
            if ref is not None:
                matched.append(ref * loudness_gain(ref))
                order.append(f"TinySOL_{d}")
            else:
                scr.append(f"  TinySOL {d}: no recording")
        for k, (clip, what) in enumerate(zip(matched, order, strict=True), 1):
            sf.write(each / f"{k}_{what}.wav", clip.astype(np.float32), FS)
        lines.append(f"{name}_matched.wav, in order: " + ", ".join(
            f"{k} {w}" for k, w in enumerate(order, 1)) + " (each at -20 LUFS)")  # fmt: skip
        lines.append(f"{name}_levels.wav: " + ", ".join(f"{v} pp, ff" for v in variants)
                     + " (one gain per variant: the range as played)")  # fmt: skip
        lines += scr
        for fname, clips in ((f"{name}_matched.wav", matched), (f"{name}_levels.wav", levels)):
            if clips:
                y = np.concatenate([c for clip in clips for c in (clip, gap)])
                sf.write(out / fname, y.astype(np.float32), FS)
        lines.append("")
    (out / "README.txt").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run", "show", "listen"])
    ap.add_argument("--notes", nargs="+", default=list(NOTES))
    ap.add_argument("--dyns", nargs="+", default=list(DYNS))
    ap.add_argument("--variants", nargs="+", default=list(VARIANTS))
    ap.add_argument("--jobs", type=int, default=14)
    ap.add_argument("--out", default="listen", help="listen: the folder under soft_seal/")
    a = ap.parse_args()
    path = OUT / "seal.json"
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    if a.cmd == "show":
        show(old)
        return
    if a.cmd == "listen":
        listen(a.notes, a.variants, a.jobs, a.out)
        return
    tasks = [(n, d, v) for v in a.variants for n in a.notes for d in a.dyns]
    t0 = time.perf_counter()
    with ProcessPoolExecutor(max_workers=a.jobs) as ex:
        rows = list(ex.map(one, tasks))
    print(f"[{time.perf_counter() - t0:.0f} s]")
    done = {(r["note"], r["dyn"], r["variant"]) for r in rows}
    old = [r for r in old if (r["note"], r["dyn"], r["variant"]) not in done]
    OUT.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"rows": old + rows}, indent=1, default=float), encoding="utf-8",
                    newline="\n")  # fmt: skip
    show(old + rows)


if __name__ == "__main__":
    main()
