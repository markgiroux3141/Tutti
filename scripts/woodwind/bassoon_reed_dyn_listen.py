"""The two-rate reeds of docs/fable/REED_LAB_DESIGN.md (0.3b, 0.8b) for the ear, beside today's
reed and TinySOL. Checks only: the reeds are ``bassoon_reed_dyn.py``'s patched copy of
``bassoon_reed.simulate``; nothing in the bassoon changes.

The reeds (``bassoon_reed_dyn.py``'s variant names, per dynamic), retuned: the volume lump at the
tip off (``v0``; the two-rate reed's lag stands in for it, reed_lab/README.md "The retune"), and
at pp (the first-order reed at mf too) the embouchure starts at the static opening 0.45 and
closes to its own over 50 ms (``s0.45_c50``; provisional: model knowledge):

- ``1_today``: the bassoon as it is (its lump on).
- ``2_first_order``: the mass on the slit's height, the slow branch a first-order relaxation (0.5
  ms), 3 x stiffer fast than slow; the embouchure opens toward ff.
- ``3_dark``: the slow branch a damped mass, 500 Hz, Q 0.5 (the lip as a body): the pp reed never
  shuts on 15 of 20 notes and is far darker than TinySOL.

The first take (2026-12-07, the lump on, with ``l300_q1`` between; the user heard the tuning and
the attacks first) is in listen/first_take/.

Files, in reports/woodwind/bassoon/reed_lab/listen/ (git-ignored):

- ``tone_<note>_pp_<n>_<reed>.wav``: one held pp note a reed, each at -20 LUFS (0: TinySOL as
  recorded), and ``tone_<note>_pp_all.wav``: TinySOL, then the reeds in their order.
- ``dynamics_<note>_<n>_<reed>.wav``: pp, mf, ff in one file at their true relative levels, the
  file at -20 LUFS.
- ``walk_pp_<n>_<reed>.wav``: the 20 notes Bb1-F3 at pp, as judged in the design (1.5 s each), at
  their true relative levels: the silent, whispered and flat notes are left in.

    uv run python scripts/woodwind/bassoon_reed_dyn_listen.py [--jobs 8] [--held ...] [--no-walk]
    uv run python scripts/woodwind/bassoon_reed_dyn_listen.py --set magic   # -> listen/magic/
    uv run python scripts/woodwind/bassoon_reed_dyn_listen.py --set wall --walks pp mf

``--set magic``: today's reed with an invented cushion (``MAGIC`` below), to hear whether a reed
that does not slam sounds right before asking what the force is. ``--set wall``: the wall the
user heard as close in tone, made to behave (``WALL`` below: the reed starts shut under the
tongue, the embouchure and the wall per note), in listen/wall/.

105 notes, about 4 min with 10 workers on an idle machine. Writes the notes' screen (regimes,
cents, the shut share, the onset's length, ``describe.py``'s sentence) to listen.json beside it.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_reed_dyn as dyn  # noqa: E402  (patches bassoon_reed.simulate in every process)
from scipy import signal  # noqa: E402

from tutti.core.common import FS, loudness_gain  # noqa: E402
from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import describe as ds  # noqa: E402
from tutti.woodwind.air import FS_SIM  # noqa: E402

LISTEN = dyn.OUT / "listen"
DYNS = ("pp", "mf", "ff")
HEAR = {
    "1_today": dict.fromkeys(DYNS, "base"),
    "2_first_order": {
        "pp": "h1_a2_t0.5_o0.2_v0_s0.45_c50",
        "mf": "h1_a2_t0.5_o0.25_v0_s0.45_c50",
        "ff": "h1_a1_t0.5_o0.45_v0",
    },
    "3_dark": {
        "pp": "h1_a2_l500_q0.5_o0.2_v0_s0.45_c50",
        "mf": "h1_a2_l500_q0.5_o0.2_v0",
        "ff": "h1_a2_l500_q0.5_o0.2_v0",
    },
}
# The magic cushion (the user, 2026-12-07: invent the force that stops the slam, physics aside,
# and hear it): today's reed with ``bassoon_reed_dyn.py``'s wall or flow floor at pp and mf; ff is
# today's. No source, no mechanism claimed.
MAGIC = {
    "1_today": dict.fromkeys(DYNS, "base"),
    "2_wall": {"pp": "o0.45_w0.15_n3", "mf": "o0.55_w0.1_n3", "ff": "base"},
    "3_wall_brighter": {"pp": "o0.45_w0.12_n3", "mf": "o0.55_w0.1_n3", "ff": "base"},
    "4_flow_floor": {"pp": "j0.2", "mf": "j0.1", "ff": "base"},
}
# The wall made to behave (the user, 2026-12-07: "wall" is close in tone "if we can get it to
# behave with its attack and pitch"). Every reed starts where the tongue holds it (``i1``: the
# click before the note was the reed starting open). The wall's embouchure (``o``) and strength
# (``w``) per note, from the grids of reed_lab/README.md "The wall, behaving": the settings that
# hold the whole note (``*``: the other notes). The breath's overshoot x 0.75 at pp, x 0.5 at mf.
# ``2_wall``: the wall as heard (0.45, 0.15) where it holds and starts cleanly, else the nearest
# plain wall that does; B2, C3, C#3 and D3 have none (or warble) and take a mild fast-rate
# stiffening (``a0.5_t0.5``). ``3_wall_stiffened``: that stiffening on every pp note it holds
# cleanly, with one weaker wall (about 15 cents lower in the low register). Each choice screened at
# 2.5 s (regime, cents, the attack's shape, describe.py). Bb1's pp is fragile on every reed.
_P, _A = "_n3_i1_p0.75", "_a0.5_t0.5"
WALL_PP = {
    "*": f"o0.45_w0.15{_P}",
    "A#1": "o0.45_w0.1_n3_i1_p0.5",
    "B1": f"o0.55_w0.13{_P}",
    "C2": f"o0.55_w0.13{_P}",
    "F#2": f"o0.55_w0.13{_P}",
    "G2": f"o0.55_w0.13{_P}",
    "G#2": f"o0.7_w0.13{_P}",
    "A2": f"o0.7_w0.13{_P}",
    "A#2": f"o0.55_w0.11{_P}",
    "B2": f"o0.7_w0.1{_P}{_A}",
    "C3": f"o0.7_w0.1{_P}{_A}",
    "C#3": f"o0.45_w0.13{_P}{_A}",
    "D3": f"o0.45_w0.15{_P}{_A}",
    "D#3": f"o0.55_w0.12{_P}",
    "E3": f"o0.55_w0.12{_P}",
    "F3": f"o0.7_w0.11{_P}",
}
WALL_PP_STIFF = {
    "*": f"o0.45_w0.11{_P}{_A}",
    "A#1": "o0.45_w0.1_n3_i1_p0.5",
    "G#2": f"o0.55_w0.13{_P}{_A}",
    "A2": f"o0.7_w0.13{_P}",
    "A#2": f"o0.55_w0.11{_P}{_A}",
    "B2": f"o0.7_w0.1{_P}{_A}",
    "C3": f"o0.7_w0.1{_P}{_A}",
    "D3": f"o0.45_w0.15{_P}{_A}",
    "E3": f"o0.55_w0.12{_P}",
}
WALL_MF = {
    "*": "o0.55_w0.1_n3_i1_p0.5",
    "G#2": "o0.7_w0.1_n3_i1_p0.5",
    "A2": "o0.7_w0.1_n3_i1_p0.5",
    "A#2": "o0.7_w0.1_n3_i1_p0.5",
    "B2": f"o0.7_w0.1_n3_i1_p0.5{_A}",
    "C#3": "o0.7_w0.1_n3_i1_p0.5",
}
WALL = {
    "1_today": dict.fromkeys(DYNS, "i1"),
    "2_wall": {"pp": WALL_PP, "mf": WALL_MF, "ff": "i1"},
    "3_wall_stiffened": {"pp": WALL_PP_STIFF, "mf": WALL_MF, "ff": "i1"},
}
SETS = {"retuned": (HEAR, "listen", ("E2", "G2", "B2", "C3", "C#3")),
        "magic": (MAGIC, "listen/magic", ("D2", "E2", "G2", "D#3", "F3")),
        "wall": (WALL, "listen/wall", ("D2", "E2", "G2", "A#2", "C3", "C#3", "F3"))}  # fmt: skip
HELD = SETS["retuned"][2]  # E2, G2, C#3: TinySOL as recorded at pp and ff
HELD_S = 2.5
WALK_S = b3.DUR_S  # the design's runs
GAP_S = 0.4
FADE_S = 0.03


def _variant(h: str, d: str, n: str) -> str:
    """A reed's variant at a dynamic: one for every note, or a table per note (``*``: the rest)."""
    v = HEAR[h][d]
    return v if isinstance(v, str) else v.get(n, v["*"])


def heard(args: tuple[str, str, str, float]) -> dict:
    variant, note, dyn_, dur_s = args
    pk, today = dyn.prepare(variant, note, dyn_)
    r = b3.play(note, dyn_, dur_s=dur_s, full=True, **pk)
    a = b3.analyse(r)
    s = np.asarray(r["reed_s0_full"][int(b3.BODY_S * FS_SIM) :], float)
    s *= r["reed"]["s0_m2"] / today.s0_m2
    rad = np.asarray(r["radiated"], float)
    return {
        "variant": variant,
        "note": note,
        "dyn": dyn_,
        "dur_s": dur_s,
        "regimes": a["regimes"],
        "whole": all(g == "note" for g in a["regimes"]),
        "sounds": bool(a["pr_rms_pa"] > 0.02 * a["pm_pa"]),
        "cents": a["cents"],
        "closed": float(np.mean(s < b3.CLOSED_REL)),
        "rise_s": dyn.rise_s(rad, dyn.FS_RAD),
        **dyn.attack_shape(rad, dyn.FS_RAD),
        "describe": ds.sentence(ds.describe(rad, dyn.FS_RAD, b3.midi(note))) or "-",
        "radiated": r["radiated"],
    }


def _fade(y: np.ndarray) -> np.ndarray:
    n = int(FADE_S * FS)
    w = 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)
    y = y.copy()
    y[:n] *= w
    y[-n:] *= w[::-1]
    return y


def _ours(x: np.ndarray) -> np.ndarray:
    return _fade(signal.resample_poly(np.asarray(x, float), FS, int(dyn.FS_RAD)))


def _tinysol(note: str, dyn_: str, dur_s: float) -> np.ndarray | None:
    """TinySOL's note from its onset (the level within 30 dB of its peak), ``dur_s`` of it. The
    as-recorded file where there is one, else the retuned one (for the ear only)."""
    import soundfile as sf

    paths = sorted(b3.TINYSOL.glob(f"Bn-ord-{note}-{dyn_}-N-*.wav"),
                   key=lambda p: not p.stem.endswith("N-N"))  # fmt: skip
    if not paths:
        return None
    x, fs = sf.read(paths[0])
    x = x if x.ndim == 1 else x.mean(axis=1)
    x = signal.resample_poly(x, FS, int(fs))
    hop = FS // 100
    lv = np.array([np.sqrt(np.mean(x[k : k + hop] ** 2)) for k in range(0, x.size - hop, hop)])
    i0 = max(int(np.flatnonzero(lv > lv.max() * 10 ** (-30 / 20))[0]) - 2, 0) * hop
    return _fade(x[i0 : i0 + int(dur_s * FS)])


def _join(clips: list[np.ndarray], gap_s: float = GAP_S) -> np.ndarray:
    gap = np.zeros(int(gap_s * FS))
    return np.concatenate([c for clip in clips for c in (clip, gap)][:-1])


def _write(name: str, y: np.ndarray, gain: float | None = None) -> None:
    import soundfile as sf

    g = loudness_gain(y) if gain is None else gain
    sf.write(LISTEN / f"{name}.wav", (y * g).astype(np.float32), FS)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--set", choices=list(SETS), default="retuned", help="which reeds")
    ap.add_argument("--held", nargs="+", help="the held notes (default: the set's)")
    ap.add_argument("--no-walk", action="store_true", help="the held notes only")
    ap.add_argument("--walks", nargs="+", default=["pp"], help="the walks' dynamics")
    a = ap.parse_args()
    global HEAR, LISTEN
    HEAR, sub, held = SETS[a.set]
    LISTEN = dyn.OUT / sub
    a.held = a.held or list(held)
    walk = [] if a.no_walk else list(bn.FIRST_REGISTER)
    walks = [d for d in a.walks if walk]
    tasks = [(_variant(h, d, n), n, d, HELD_S) for n in a.held for d in DYNS for h in HEAR]
    tasks += [(_variant(h, d, n), n, d, WALK_S) for d in walks for n in walk for h in HEAR]
    tasks = list(dict.fromkeys(tasks))
    t0 = time.perf_counter()
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(heard, tasks))
    print(f"{len(rows)} notes in {time.perf_counter() - t0:.0f} s")
    got = {(r["variant"], r["note"], r["dyn"], r["dur_s"]): r for r in rows}
    LISTEN.mkdir(parents=True, exist_ok=True)

    def note(h: str, n: str, d: str, dur_s: float) -> dict:
        return got[(_variant(h, d, n), n, d, dur_s)]

    for n in a.held:
        ts = _tinysol(n, "pp", HELD_S)
        clips = [] if ts is None else [ts * loudness_gain(ts)]
        if ts is not None:
            _write(f"tone_{n}_pp_0_tinysol", ts)
        for h in HEAR:
            r = note(h, n, "pp", HELD_S)
            if not r["sounds"]:
                print(f"tone {n} pp {h}: silent, no file")
                continue
            y = _ours(r["radiated"])
            _write(f"tone_{n}_pp_{h}", y)
            clips.append(y * loudness_gain(y))
        _write(f"tone_{n}_pp_all", _join(clips), gain=1.0)
        ts3 = [_tinysol(n, d, HELD_S) for d in DYNS]
        if all(t is not None for t in ts3):
            _write(f"dynamics_{n}_0_tinysol", _join(ts3))
        for h in HEAR:
            _write(
                f"dynamics_{n}_{h}", _join([_ours(note(h, n, d, HELD_S)["radiated"]) for d in DYNS])
            )
    for d in walks:
        ts = [_tinysol(n, d, WALK_S) for n in walk]
        if all(t is not None for t in ts):
            _write(f"walk_{d}_0_tinysol", _join(ts, 0.15))
        done = []
        for h in HEAR:
            vs = [_variant(h, d, n) for n in walk]
            if vs in done:  # the same reed as an earlier one at this dynamic
                continue
            done.append(vs)
            ys = [_ours(note(h, n, d, WALK_S)["radiated"]) for n in walk]
            _write(f"walk_{d}_{h}", _join(ys, 0.15))

    for r in rows:
        r.pop("radiated")
    path = dyn.OUT / ("listen.json" if a.set == "retuned" else f"listen_{a.set}.json")
    old = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.exists() else []
    new = {(r["variant"], r["note"], r["dyn"], r["dur_s"]) for r in rows}
    kept = [r for r in old if (r["variant"], r["note"], r["dyn"], r["dur_s"]) not in new]
    path.write_text(
        json.dumps({"reeds": HEAR, "rows": kept + rows}, indent=1, default=float),
        encoding="utf-8",
        newline="\n",
    )
    print("reed                             note dyn  s  | regime            c  | shut | onset s | "
          "attack: over, bright, tick dB | describe.py")  # fmt: skip
    for r in rows:
        reg = "note" if r["whole"] else ("silent" if not r["sounds"] else
                                         "/".join(dict.fromkeys(r["regimes"])))  # fmt: skip
        c = r["cents"] if r["cents"] is not None else float("nan")
        print(f"{r['variant'][:32]:32s} {r['note']:4s} {r['dyn']} {r['dur_s']:.1f} | "
              f"{reg[:14]:14s} {c:+5.0f} | {r['closed']:.2f} | {r['rise_s']:5.2f} | "
              f"{r['att_db']:+4.0f} {r['att_hf_db']:+4.0f} {r['tick_db']:+4.0f} | "
              f"{r['describe'][:60]}")  # fmt: skip
    print(f"-> {LISTEN} (-20 LUFS), {path}")


if __name__ == "__main__":
    main()
