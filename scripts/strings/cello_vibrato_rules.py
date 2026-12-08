"""The cellists' vibrato as rules (docs/strings/CELLO_PLAN.md "Vibrato"): where URMP's cellists vibrate
and how much, as the violin's rules (``tutti.strings.violin.vibrato_rules``, docs/strings/VIOLIN_PLAN.md
VN5a) were fitted on Elman and the CNSM soloist.

URMP (Li, Liu, Dinesh, Duan & Sharma, IEEE Trans. Multimedia 2019): 11 chamber pieces with a cello part,
each recorded alone, with a hand-corrected note list (``Notes_*``: onset s, f0 Hz, duration s) and a pitch
track every 10 ms (``F0s_*``).

``measure``: per note, its features (``vibrato_rules.note_features``: length, local note rate, phrase
place; the cello's open strings), its swing and rate (``vibrato_rules.note_swing`` over its middle) ->
``reports/strings/cello/vibrato/notes.json``; and the hand's shape, on the long vibrated notes:
- the growth: the swing in windows of one cycle from the onset, re the note's middle;
- the end: the same before the note's end;
- each cycle's period and swing (zero crossings of the 3-10 Hz band): their sd re the note's mean and
  the swings' lag-1 correlation (``player.VIBRATO_PERIOD_SD``, ``VIBRATO_SWING_SD``, ``_RHO``).
-> ``reports/strings/cello/vibrato/hand.json``.

``fit``: the style (``VibratoStyle``: level, rate, phrase end, passagework) through the forward model of
the cello's hand (``reading_gain`` under ``cello.playing()``) -> ``config/strings/cello/vibrato_rules.json``.

    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_vibrato_rules.py measure
    PYTHONPATH=. .venv/Scripts/python.exe scripts/strings/cello_vibrato_rules.py fit
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cello_vibrato_urmp as cu  # noqa: E402

OUT = ROOT / "reports" / "strings" / "cello" / "vibrato"
RULES = ROOT / "config" / "strings" / "cello" / "vibrato_rules.json"
OPEN_MIDI = (36, 43, 50, 57)
HOP_S = 0.01
CYCLE_S = 0.18  # one cycle at their 5.57 Hz: the window of the hand's shape
LONG_S = 1.0  # the notes the hand's shape is read on
FLOOR_C = 3.0  # under this half swing (net of the floor) a note isn't vibrated


def _midi(hz: float) -> int:
    return int(round(69 + 12 * math.log2(hz / 440.0)))


def _window_swing(t: np.ndarray, c: np.ndarray, rate: float) -> float | None:
    """Half the swing (cents) of one sine at ``rate`` plus a line, least squares."""
    if t.size < 8:
        return None
    tt = t - t.mean()
    w = 2 * np.pi * rate * tt
    m = np.stack([np.ones_like(tt), tt, np.sin(w), np.cos(w)], axis=1)
    coef, *_ = np.linalg.lstsq(m, c, rcond=None)
    return float(np.hypot(coef[2], coef[3]))


def _cycles(c: np.ndarray) -> tuple[np.ndarray, np.ndarray] | None:
    """Each cycle's period (s) and half swing (cents) from the 3-10 Hz band's upward zero crossings."""
    n = c.size
    nfft = 1 << int(np.ceil(np.log2(4 * n)))
    f = np.fft.rfftfreq(nfft, HOP_S)
    cb = np.fft.irfft(np.where((f >= 3) & (f <= 10), np.fft.rfft(c - c.mean(), nfft), 0), nfft)[:n]
    z = np.flatnonzero((cb[:-1] < 0) & (cb[1:] >= 0))
    if z.size < 4:
        return None
    zf = z + (-cb[z] / (cb[z + 1] - cb[z]))  # interpolated
    per = np.diff(zf) * HOP_S
    sw = np.array([0.5 * (cb[a:b].max() - cb[a:b].min()) for a, b in zip(z[:-1], z[1:], strict=True)])
    return per, sw


def piece(folder: Path) -> tuple[list[dict], dict]:
    from tutti.strings.violin import vibrato_rules as vr

    notes_f = next(folder.glob("Notes_*_vc_*.txt"), None)
    f0_f = next(folder.glob("F0s_*_vc_*.txt"), None)
    if notes_f is None or f0_f is None:
        return [], {}
    tr = np.loadtxt(f0_f)
    raw = np.loadtxt(notes_f).reshape(-1, 3)
    notes = [
        {"t0": float(on), "t1": float(on + dur), "midi": _midi(hz), "hz": float(hz)}
        for on, hz, dur in raw
    ]
    feats = vr.note_features(notes)
    rows, grow, end, per_sd, sw_sd, sw_rho = [], [], [], [], [], []
    for f in feats:
        f["open_pitch"] = f["midi"] in OPEN_MIDI
        a, b = f["t0"] + vr.SKIP_START_S, f["t1"] - vr.SKIP_END_S
        w = (tr[:, 0] >= a) & (tr[:, 0] <= b) & (tr[:, 1] > 0)
        t, hz = tr[w, 0], tr[w, 1]
        row = {k: f[k] for k in ("t0", "t1", "midi", "length_s", "note_rate_hz", "phrase_last",
                                 "phrase_pos", "open_pitch")}  # fmt: skip
        row["piece"] = folder.name
        if hz.size >= 6:
            c = 1200 * np.log2(hz / np.median(hz))
            ok = np.abs(c) < 150  # the tracker's octave slips
            s = vr.note_swing(t[ok] - f["t0"], c[ok])
            if s is not None:
                row.update({k: s[k] for k in ("swing_cents", "rate_hz", "resid_cents")})
        rows.append(row)
        # the hand's shape on the long vibrated stopped notes
        if f["length_s"] < LONG_S or row["open_pitch"] or row.get("swing_cents", 0) < 8:
            continue
        w = (tr[:, 0] >= f["t0"]) & (tr[:, 0] <= f["t1"]) & (tr[:, 1] > 0)
        t, hz = tr[w, 0] - f["t0"], tr[w, 1]
        c = 1200 * np.log2(hz / np.median(hz))
        if np.any(np.abs(c) > 150) or t.size < 60:
            continue
        mid = row["swing_cents"]
        rate = row["rate_hz"]
        gs = []
        for k in range(8):  # windows centred at 0.09, 0.14, ... s from the onset
            cen = CYCLE_S / 2 + 0.05 * k
            m = np.abs(t - cen) <= CYCLE_S / 2
            gs.append((_window_swing(t[m], c[m], rate) or np.nan) / mid)
        grow.append(gs)
        es = []
        for k in range(6):  # windows ending 0, 0.05, ... s before the end
            cen = f["length_s"] - CYCLE_S / 2 - 0.05 * k
            m = np.abs(t - cen) <= CYCLE_S / 2
            es.append((_window_swing(t[m], c[m], rate) or np.nan) / mid)
        end.append(es)
        m = (t >= 0.3) & (t <= f["length_s"] - 0.25)
        cy = _cycles(c[m]) if m.sum() > 40 else None
        if cy is not None and cy[0].size >= 4:
            per, sw = cy
            per_sd.append(float(np.std(per) / np.mean(per)))
            sw_sd.append(float(np.std(sw) / np.mean(sw)))
            if sw.size >= 5:
                sw_rho.append(float(np.corrcoef(sw[:-1], sw[1:])[0, 1]))
    return rows, {"grow": grow, "end": end, "period_sd": per_sd, "swing_sd": sw_sd, "swing_rho": sw_rho}


def cmd_measure(_args) -> None:
    rows, hand = [], {"grow": [], "end": [], "period_sd": [], "swing_sd": [], "swing_rho": []}
    for folder in sorted(p for p in cu.URMP.iterdir() if p.is_dir() and "_vc" in p.name):
        r, h = piece(folder)
        rows += r
        for k in hand:
            hand[k] += h.get(k, [])
        print(f"{folder.name:40s} {len(r):4d} notes, {sum('swing_cents' in x for x in r):4d} read")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "notes.json").write_text(json.dumps(rows, indent=0), encoding="utf-8", newline="\n")
    g = np.array(hand["grow"])
    e = np.array(hand["end"])
    res = {
        "source": "URMP (Li et al. 2019), the cello parts' Notes_* and F0s_*; scripts/strings/cello_vibrato_rules.py",
        "long_notes": len(hand["grow"]),
        "grow_t_s": [round(CYCLE_S / 2 + 0.05 * k, 3) for k in range(8)],
        "grow_re_middle": [round(float(x), 3) for x in np.nanmedian(g, axis=0)] if g.size else [],
        "end_before_s": [round(CYCLE_S / 2 + 0.05 * k, 3) for k in range(6)],
        "end_re_middle": [round(float(x), 3) for x in np.nanmedian(e, axis=0)] if e.size else [],
        "period_sd": round(float(np.median(hand["period_sd"])), 3),
        "swing_sd": round(float(np.median(hand["swing_sd"])), 3),
        "swing_rho": round(float(np.median(hand["swing_rho"])), 3),
        "cycle_notes": len(hand["period_sd"]),
    }
    # which notes are vibrated: by length, stopped notes read
    st = [r for r in rows if "swing_cents" in r and not r["open_pitch"]]
    op = [r["swing_cents"] for r in rows if "swing_cents" in r and r["open_pitch"]]
    res["floor_open_c"] = round(float(np.median(op)), 2) if op else None
    bins = [(0.15, 0.3), (0.3, 0.5), (0.5, 0.8), (0.8, 1.5), (1.5, 99)]
    res["by_length"] = {
        f"{a}-{b}": {
            "notes": len(v),
            "swing_c": round(float(np.median(v)), 1) if v else None,
            "vibrated": round(float(np.mean(np.array(v) > FLOOR_C + (res["floor_open_c"] or 0))), 2)
            if v
            else None,
        }
        for a, b in bins
        for v in [[r["swing_cents"] for r in st if a <= r["length_s"] < b]]
    }
    (OUT / "hand.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1))


def _read_shape(env_f, length_s: float, rate: float = 5.57) -> tuple[list, list]:
    """What ``measure`` reads of a hand ``env_f(t)`` on a note of ``length_s``: the growth and end
    windows re the note's middle (``note_swing``), the mean over four phases."""
    from tutti.strings.violin import vibrato_rules as vr

    t = np.arange(0.0, length_s, HOP_S)
    g_all, e_all = [], []
    for ph in (0.0, 0.5 * np.pi, np.pi, 1.5 * np.pi):
        c = env_f(t) * np.sin(2 * np.pi * rate * t + ph)
        m = (t >= vr.SKIP_START_S) & (t <= length_s - vr.SKIP_END_S)
        mid = vr.note_swing(t[m], c[m])["swing_cents"]
        g = [_window_swing(t[np.abs(t - (CYCLE_S / 2 + 0.05 * k)) <= CYCLE_S / 2],
                           c[np.abs(t - (CYCLE_S / 2 + 0.05 * k)) <= CYCLE_S / 2], rate) / mid
             for k in range(8)]  # fmt: skip
        e = []
        for k in range(6):
            w = np.abs(t - (length_s - CYCLE_S / 2 - 0.05 * k)) <= CYCLE_S / 2
            e.append(_window_swing(t[w], c[w], rate) / mid)
        g_all.append(g)
        e_all.append(e)
    return list(np.mean(g_all, axis=0)), list(np.mean(e_all, axis=0))


def cmd_hand(_args) -> None:
    """The hand's shape (``player.VIBRATO_ARRIVE``, ``_HOLD_S``, ``_GROW_S``, ``_END``, ``_END_S``)
    fitted to the cellists' growth and end through ``measure``'s windows, on a note of their long
    notes' median length."""
    import itertools

    hand = json.loads((OUT / "hand.json").read_text(encoding="utf-8"))
    rows = json.loads((OUT / "notes.json").read_text(encoding="utf-8"))
    length = float(np.median([r["length_s"] for r in rows if r["length_s"] >= LONG_S
                              and not r["open_pitch"] and r.get("swing_cents", 0) >= 8]))  # fmt: skip
    g_meas, e_meas = np.array(hand["grow_re_middle"]), np.array(hand["end_re_middle"])
    best = None
    for arrive, hold, grow, end, end_s in itertools.product(
        (0.35, 0.4, 0.45, 0.5), (0.1, 0.15, 0.2, 0.25, 0.3), (0.03, 0.06, 0.09),
        (0.15, 0.2, 0.3, 0.4), (0.3, 0.4, 0.5, 0.6, 0.8),
    ):  # fmt: skip

        def env(t, arrive=arrive, hold=hold, grow=grow, end=end, end_s=end_s):
            a = 1.0 - (1.0 - arrive) * np.exp(-np.maximum(t - hold, 0.0) / grow)
            k = np.clip((t - (length - end_s)) / end_s, 0.0, 1.0)
            return a * (1.0 - (1.0 - end) * k)

        g, e = _read_shape(env, length)
        err = float(np.sqrt(np.mean(np.r_[np.array(g) - g_meas, np.array(e) - e_meas] ** 2)))
        if best is None or err < best[0]:
            best = (err, (arrive, hold, grow, end, end_s), g, e)
    err, p, g, e = best
    res = {
        "length_s": round(length, 3),
        "VIBRATO_ARRIVE": p[0], "VIBRATO_HOLD_S": p[1], "VIBRATO_GROW_S": p[2],
        "VIBRATO_END": p[3], "VIBRATO_END_S": p[4],
        "rms_err": round(err, 3),
        "grow_model": [round(x, 3) for x in g], "grow_meas": hand["grow_re_middle"],
        "end_model": [round(x, 3) for x in e], "end_meas": hand["end_re_middle"],
    }  # fmt: skip
    (OUT / "hand_fit.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(res, indent=1))


ENDS = np.arange(-6.0, 9.01, 1.5)
HALVES = (1.5, 2, 3, 4, 6, 10, 99)


def cmd_fit(_args) -> None:
    import dataclasses

    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import vibrato_rules as vr

    rows = json.loads((OUT / "notes.json").read_text(encoding="utf-8"))
    hand = json.loads((OUT / "hand.json").read_text(encoding="utf-8"))
    floor = hand["floor_open_c"] or 0.0
    use = []
    with ce.playing():  # the cello's hand in the forward model
        for r in rows:
            if "swing_cents" not in r or r["open_pitch"]:
                continue
            nt = math.sqrt(max(r["swing_cents"] ** 2 - floor**2, 0.0))
            g = vr.reading_gain(r["length_s"], 0.0, r["rate_hz"])
            if g is None or nt < 1.0:
                continue
            use.append({**r, "net": nt, "gain": g, "velocity": vr.VEL_REF})
    meas = np.log(np.array([r["net"] for r in use]))
    best = None
    for half in HALVES:
        for end in ENDS:
            st = vr.VibratoStyle(1.0, 5.57, 0.0, float(end), float(half))
            lp = np.log(np.array([r["gain"] * vr.target_swing(st, r) for r in use]))
            lv = float(np.mean(meas - lp))
            err = 20 / np.log(10) * float(np.sqrt(np.mean((meas - lp - lv) ** 2)))
            if best is None or err < best[0]:
                best = (err, st, math.exp(lv))
    err, st, level = best
    st = dataclasses.replace(st, level_c=level, name="urmp_cellists")
    st.rate_hz = float(np.median([r["rate_hz"] for r in use if r["net"] > 8 and r["length_s"] >= 0.6]))
    out = {
        "source": (
            "scripts/strings/cello_vibrato_rules.py fit: URMP's 11 cello parts (Li et al. 2019), each "
            "note's swing by vibrato_rules.note_swing on the dataset's pitch track, through the cello's "
            "hand (reading_gain under cello.playing()), the open-pitch notes' median swing out in "
            "quadrature; dyn not fitted (URMP has no dynamics marked): 0"
        ),
        "styles": {"urmp_cellists": dataclasses.asdict(st)},
        "default_depth": {"urmp_cellists": 1.0},
        "fit": {"notes": len(use), "err_db": round(err, 2), "floor_c": floor},
    }
    RULES.parent.mkdir(parents=True, exist_ok=True)
    RULES.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("measure", "hand", "fit"))
    args = ap.parse_args()
    {"measure": cmd_measure, "hand": cmd_hand, "fit": cmd_fit}[args.mode](args)


if __name__ == "__main__":
    main()
