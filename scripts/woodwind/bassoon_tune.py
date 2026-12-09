"""The tube's tuning machinery (docs/woodwind/BASSOON_TUNING_HANDOFF.md T2-T3): a tuned body from a
spec on top of the Petersen fit (``bassoon_design.main_bassoon``), and the passive peaks the played
pitch is measured against.

A spec (JSON-able dict), every key optional:

- ``bocal_dl_m``: the bocal longer by this (its taper stretched, the whisper pip with it; every hole
  and the bore past the bocal shifted). Heckel's bocal numbers differ by a few mm each
  (provisional: model knowledge); bounded here +-15 mm.
- ``veq_m3``: the reed's equivalent volume (channel + the blades' pumping + the lump; today Grothe's
  1.9 cm^3, thesis Sec. 2.4.2). The lump is what is left after the channel and the pumping, so the
  lower bound is the unlumped ~1.2 cm^3 (OPEN A6's "channel and lump").
- ``holes``: {hole index: [radius x, chimney x]} on the fitted body's (the provisional holes only,
  within 0.6-1.6 x their start, as bassoon_design's bounds).
- ``keys``: {key name: [standing, [x mm, ...]]} overriding bassoon.KEYS (the key map's
  alternatives).
- ``fingerings``: {note: chart string} in place of bassoon.fingering(note) (WFG's alternates).
- ``whisper``: [x mm, radius m, chimney m] for the whisper pip (hole 0) moved / resized.

The tuned body carries ``veq_m3`` (``play_tuned`` reads it).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bore_impedance as bi  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

BOCAL_END_M = 0.328  # bassoon.PROFILE_X_M's bocal (Grothe's straight bocal, 328 mm)
FREQS = np.geomspace(40.0, 2500.0, 5000)


@dataclass
class TunedBody(bn.Body):
    veq_m3: float | None = None


def body_from_spec(spec: dict | None) -> TunedBody:
    base = main_bassoon()
    spec = spec or {}
    holes = list(base.holes)
    for k, (bx, tx) in (spec.get("holes") or {}).items():
        i = int(k)
        holes[i] = replace(holes[i], b_m=holes[i].b_m * bx, t_m=holes[i].t_m * tx)
    if spec.get("whisper"):
        x_mm, b_m, t_m = spec["whisper"]
        holes[0] = replace(holes[0], x_m=x_mm * 1e-3, b_m=b_m, t_m=t_m)
    px, pr, length = list(base.profile_x_m), list(base.profile_r_m), base.length_m
    dl = float(spec.get("bocal_dl_m", 0.0))
    if dl:
        st = (BOCAL_END_M + dl) / BOCAL_END_M

        def mv(x: float) -> float:
            return x * st if x <= BOCAL_END_M + 1e-9 else x + dl

        px = [mv(x) for x in px]
        holes = [replace(h, x_m=mv(h.x_m)) for h in holes]
        length += dl
    return TunedBody(profile_x_m=tuple(px), profile_r_m=tuple(pr), length_m=length,
                     holes=tuple(holes), veq_m3=spec.get("veq_m3"))  # fmt: skip


def keys_of(spec: dict | None) -> dict:
    keys = dict(bn.KEYS)
    for k, (st, xs) in ((spec or {}).get("keys") or {}).items():
        keys[k] = (st, tuple(xs))
    return keys


def fractions(note: str, spec: dict | None = None, body: bn.Body | None = None) -> dict[int, float]:
    """The note's open holes and shares on the spec's key map and fingering
    (bassoon.hole_fractions's rule; a moved bocal moves the keys' holes with it, so holes are found
    by index)."""
    spec = spec or {}
    keys = keys_of(spec)
    fing = (spec.get("fingerings") or {}).get(note)
    covers = (spec.get("covers") or {}).get(note)
    if fing is None and not covers:
        return bn.hole_fractions(note, keys)
    pressed, cover = bn._pressed(fing or bn.fingering(note))
    for f, v in (covers or {}).items():  # a half hole's cover, tuned (T3)
        if f in cover and 0 < cover[f] < 1:
            cover[f] = float(v)
    if note in bn.CHART and not spec.get("no_lock"):
        pressed |= {"W"}
    out: dict[int, float] = {}
    for name, (standing, xs) in keys.items():
        down = name in pressed
        if standing == "F":
            share = 1.0 - cover.get(name, 0.0)
        else:
            share = 1.0 if (standing == "C" and down) or (standing == "O" and not down) else 0.0
        if share > 0:
            for x in xs:
                out[bn.hole_index(x)] = share
    return out


def wfg_to_ours(fing: str) -> str:
    """WFG's text notation in bassoon.py's key names (tests/woodwind/test_bassoon.py's map): the LH
    thumb's C# is Ct, the RH thumb's F# / Bb are Fs / Bbt, the little fingers' C# / G# (after the
    digits) Cs / Gs; WFG's en dash is '-'."""
    fing = fing.replace("–", "-")
    digit = "123-¼½¾"
    sides = []
    for hand, side in zip("LR", fing.split("|"), strict=True):
        toks, seen_digits = [], False
        for t in side.split():
            d = "".join(ch for ch in t if ch in digit)
            name = "".join(ch for ch in t if ch not in digit)
            after = bool(d) or seen_digits  # a little-finger key (or a lever played after them)
            if hand == "L":
                name = {"C#": "Cs" if after else "Ct"}.get(name, name)
            else:  # the RH's F#, Bb and G# levers each open their one hole (thumb or finger)
                name = {"F#": "Fs", "Bb": "Bbt", "G#": "Gs", "Ab": "Gs"}.get(name, name)
            toks.append(d + name if d else name)
            seen_digits = seen_digits or bool(d)
        sides.append(" ".join(toks))
    return "|".join(sides)


def wfg_alternates() -> dict[str, list[tuple[str, str]]]:
    """{note: [(our fingering, WFG's description), ...]} from data/datasheets/
    wfg_bassoon_alternates.csv (parse_wfg_bassoon.py alternates)."""
    import csv

    out: dict[str, list[tuple[str, str]]] = {}
    with open(ROOT / "data/datasheets/wfg_bassoon_alternates.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            out.setdefault(r["note"], []).append((wfg_to_ours(r["fingering"]), r["description"]))
    return out


def areas(body: bn.Body, notes: list[str], spec: dict | None = None) -> np.ndarray:
    a = np.zeros((len(notes), len(body.holes)))
    for i, n in enumerate(notes):
        for h, share in fractions(n, spec).items():
            a[i, h] = share * math.pi * body.holes[h].b_m ** 2
    return a


def impedance(body: bn.Body, notes: list[str], spec: dict | None, reed_vol_m3, chimneys=True,
              freqs: np.ndarray = FREQS) -> np.ndarray:  # fmt: skip
    """Each note's input impedance at the reed's tip (the channel in the bore), with the reed's
    lumped volume (the blades' pumping + the lump: per note, or one value) at the first node."""
    bore = body.bore(reed=True)
    a = areas(body, notes, spec)
    vols = np.broadcast_to(np.asarray(reed_vol_m3, float), (len(notes),)).copy()
    return bi.input_impedance(bore, a, freqs, reed_volume_m3=vols, chimneys=chimneys)


FIT_FREQS = np.geomspace(40.0, 900.0, 1800)  # the fit's grid (peaks refined by a parabola)
PLAY_SCALE_C = 5.0  # a played target's residual unit (cents)
PETERSEN_W = 0.3  # the weak term keeping Petersen's measured peaks near (x bassoon_design's)
BOCAL_DL_MM = (-15.0, 15.0)  # provisional: model knowledge (Heckel bocal numbers a few mm apart)
BOCAL_PRIOR_MM = 10.0


def petersen_resid(body: bn.Body, spec: dict | None = None) -> tuple[np.ndarray, np.ndarray]:
    """bassoon_design.cents_residuals on the spec's key map: each of Petersen's band-1 peaks (Fig.
    2, the bocal's input, no reed) against the nearest model peak, cents, and its weight."""
    from tutti.woodwind import bassoon_design as bd

    meas = bd.measured()
    names = [n for n in bn.FIRST_REGISTER if n in meas]
    a = areas(body, names, spec)
    z = bi.input_impedance(body.bore(reed=False), a, bd.FREQS)
    res, wts = [], []
    for n, row in zip(names, z, strict=True):
        mm = np.array([f for f, _ in bi.peaks(row, bd.FREQS, floor=0.02)])
        for f in meas[n]:
            if f > bd.BAND1_HZ:
                continue
            c = 1200 * np.log2(mm / f)
            res.append(c[np.argmin(np.abs(c))] if mm.size else 600.0)
            err = 1200 / math.log(2) * bd.DIGITIZE_HZ / f
            wts.append(1.0 / math.hypot(err, bd.FLOOR_C))
    return np.array(res), np.array(wts)


def reed_volumes(notes: list[str], pumps: dict, body: bn.Body, veq_m3: float | None) -> np.ndarray:
    """The reed's volume at the first node per note: the blades' pumping plus the lump
    (play_tuned's rule: the lump makes Veq, never negative)."""
    from tutti.woodwind import bassoon_reed as br

    veq = br.GROTHE_VEQ_M3 if veq_m3 is None else veq_m3
    ch = body.reed_channel_m3()
    return np.array([max(veq - ch, pumps[n]["pump_m3"]) for n in notes])


def target_peaks(spec: dict | None, notes: list[str], f_ref: dict[str, float], pumps: dict,
                 freqs: np.ndarray = FIT_FREQS) -> dict[str, dict]:  # fmt: skip
    """Per note the passive peak nearest f_ref[note] (the played pitch, or the target) with its mode
    and height re the strongest below; chimneys on, the reed's volume in."""
    import bassoon_b3 as b3

    body = body_from_spec(spec)
    z = impedance(body, notes, spec, reed_volumes(notes, pumps, body, body.veq_m3), True, freqs)
    return {n: peak_table(z[i], b3.hz(b3.midi(n)), freqs, f_ref.get(n))
            for i, n in enumerate(notes)}  # fmt: skip


@dataclass
class Param:
    name: str  # 'bocal_dl', 'veq', 'hb:<i>' (a hole's radius), 'ht:<i>' (its chimney)
    lo: float
    hi: float
    prior: float  # the residual per unit of the parameter (0: no prior)
    center: float | None = None  # the prior's centre (None: fit_tube's rule)


def free_params(tier: str, notes_used: list[str], spec0: dict | None = None,
                holes: list[int] | None = None) -> list[Param]:  # fmt: skip
    """'global': the bocal's length (mm) and the reed's equivalent volume (cm^3); 'holes': plus the
    provisional holes the notes open (log radius x, log chimney x), bounded so that the total stays
    within 0.6-1.6 x the provisional start (bassoon_design's bounds)."""
    from tutti.woodwind import bassoon_design as bd
    from tutti.woodwind import bassoon_reed as br

    if tier == "upper":
        return upper_params(notes_used, holes)
    out = [Param("bocal_dl", *BOCAL_DL_MM, 1.0 / BOCAL_PRIOR_MM)]
    out.append(Param("veq", 1.5, br.GROTHE_VEQ_M3 * 1e6, 0.0))
    if tier == "global":
        return out
    fitted = main_bassoon()
    if holes is None:
        used = set().union(*(fractions(n, spec0) for n in notes_used))
        holes = [
            i for i in sorted(used) if not bn.HOLES[i].source.startswith("Petersen 2021 Table II")
        ]
    prior = bd.PRIOR_C / math.log(1.5) / bd.FLOOR_C
    for i in holes:
        start, fit = bn.HOLES[i], fitted.holes[i]
        for kind, s0, s1 in (("hb", start.b_m, fit.b_m), ("ht", start.t_m, fit.t_m)):
            r = s1 / s0  # the fit's multiplier so far
            out.append(Param(f"{kind}:{i}", math.log(0.6 / r), math.log(1.6 / r), prior))
    return out


WHISPER_DX_MM = (-20.0, 20.0)  # the pip's place along the bocal (provisional: model knowledge)
# a half hole's cover by WFG's word ('cover a small part / about half / more than half'):
# provisional ranges around bassoon._COVER's 0.25 / 0.5 / 0.75
COVER_RANGE = {0.25: (0.1, 0.45), 0.5: (0.35, 0.65), 0.75: (0.55, 0.9)}
FLICK_HOLES = (1, 2, 3, 4)  # Fig. 7's small shut wing holes: 354, 392, 449, 527 mm


def upper_params(notes_used: list[str], holes: list[int] | None = None) -> list[Param]:
    """T3: the register's vents, the first register's tube held: the whisper pip's place (mm) and
    its radius and chimney (log x, 0.6-1.6), the flick holes' (log x, 0.6-1.6) and each half-holed
    note's cover within its WFG word's range."""
    from tutti.woodwind import bassoon_design as bd

    prior = bd.PRIOR_C / math.log(1.5) / bd.FLOOR_C
    out = [Param("wx", *WHISPER_DX_MM, 1.0 / 10.0, 0.0)]
    out += [Param(k, math.log(0.6), math.log(1.6), prior, 0.0) for k in ("wb", "wt")]
    for i in holes or FLICK_HOLES:
        out += [Param(f"{k}:{i}", math.log(0.6), math.log(1.6), prior, 0.0) for k in ("hb", "ht")]
    for n in notes_used:
        _, cover = bn._pressed(bn.fingering(n))
        for f, c in cover.items():
            if 0 < c < 1:
                lo, hi = COVER_RANGE[c]
                out.append(Param(f"cov:{n}:{f}", lo, hi, 1.0 / 0.15, c))
    return out


def spec_from(p: np.ndarray, params: list[Param], base: dict | None = None) -> dict:
    spec = {k: (dict(v) if isinstance(v, dict) else v) for k, v in (base or {}).items()}
    holes = {int(k): list(v) for k, v in (spec.get("holes") or {}).items()}
    h0 = bn.HOLES[0]
    wh = list(spec.get("whisper") or [h0.x_m * 1e3, h0.b_m, h0.t_m])
    covers = {n: dict(v) for n, v in (spec.get("covers") or {}).items()}
    for v, q in zip(p, params, strict=True):
        if q.name == "bocal_dl":
            spec["bocal_dl_m"] = float(v) * 1e-3
        elif q.name == "veq":
            spec["veq_m3"] = float(v) * 1e-6
        elif q.name == "wx":
            wh[0] = h0.x_m * 1e3 + float(v)
            spec["whisper"] = wh
        elif q.name in ("wb", "wt"):
            wh[1 if q.name == "wb" else 2] = (h0.b_m if q.name == "wb" else h0.t_m) * math.exp(v)
            spec["whisper"] = wh
        elif q.name.startswith("cov:"):
            _, n, f = q.name.split(":")
            covers.setdefault(n, {})[f] = float(v)
            spec["covers"] = covers
        else:
            kind, i = q.name.split(":")
            h = holes.setdefault(int(i), [1.0, 1.0])
            h[0 if kind == "hb" else 1] = float(math.exp(v))
    if holes:
        spec["holes"] = {str(k): v for k, v in sorted(holes.items())}
    return spec


def p_from(spec: dict | None, params: list[Param]) -> np.ndarray:
    spec = spec or {}
    from tutti.woodwind import bassoon_reed as br

    holes = {int(k): v for k, v in (spec.get("holes") or {}).items()}
    h0 = bn.HOLES[0]
    wh = spec.get("whisper") or [h0.x_m * 1e3, h0.b_m, h0.t_m]
    out = []
    for q in params:
        if q.name == "bocal_dl":
            v = spec.get("bocal_dl_m", 0.0) * 1e3
        elif q.name == "veq":
            v = (spec.get("veq_m3") or br.GROTHE_VEQ_M3) * 1e6
        elif q.name == "wx":
            v = wh[0] - h0.x_m * 1e3
        elif q.name in ("wb", "wt"):
            v = math.log(wh[1] / h0.b_m) if q.name == "wb" else math.log(wh[2] / h0.t_m)
        elif q.name.startswith("cov:"):
            _, n, f = q.name.split(":")
            v = (spec.get("covers") or {}).get(n, {}).get(f, q.center)
        else:
            kind, i = q.name.split(":")
            v = math.log(holes.get(int(i), [1.0, 1.0])[0 if kind == "hb" else 1])
        out.append(float(np.clip(v, q.lo, q.hi)))
    return np.array(out)


JAC_JOBS = 12


def _resid(p: np.ndarray, ctx: tuple) -> np.ndarray:
    """fit_tube's residual (module-level, for the parallel Jacobian)."""
    targets, pumps, params, spec0, heights, pc, pri = ctx
    notes = list(targets)
    spec = spec_from(p, params, spec0)
    body = body_from_spec(spec)
    tp = target_peaks(spec, notes, targets, pumps)
    r_play = np.array([1200 * math.log2(tp[n]["peak_hz"] / targets[n]) for n in notes])
    out = [r_play / PLAY_SCALE_C]
    if heights:
        out.append(np.array([max(0.0, heights[n] - tp[n]["re_below_db"]) if n in heights
                             else 0.0 for n in notes]))  # fmt: skip
    r_pet, w_pet = petersen_resid(body, spec)
    out.append(PETERSEN_W * r_pet * w_pet)
    out.append((p - pc) * pri)
    return np.concatenate(out)


def fit_tube(targets: dict[str, float], pumps: dict, params: list[Param],
             spec0: dict | None = None, max_nfev: int = 60,
             heights: dict[str, float] | None = None) -> dict:  # fmt: skip
    """The tube fitted so that each note's passive peak sits at targets[note] (Hz: the nominal less
    the reed's pull), plus PETERSEN_W x bassoon_design's residual on Petersen's measured peaks and
    the priors. ``heights``: {note: margin dB}, a penalty when the target peak stands less than
    the margin above the strongest peak below it (the register; T3)."""
    from concurrent.futures import ProcessPoolExecutor

    from scipy.optimize import least_squares

    notes = list(targets)
    p0 = p_from(spec0, params)
    lo = np.array([q.lo for q in params])
    hi = np.array([q.hi for q in params])
    pri = np.array([q.prior for q in params])
    pc = p0.copy()  # priors pull toward the start (the fitted Petersen body: zeros for holes)
    for k, q in enumerate(params):
        if q.center is not None:
            pc[k] = q.center
        elif q.name.startswith(("hb", "ht")) or q.name == "bocal_dl":
            pc[k] = 0.0
    ctx = (targets, pumps, params, spec0, heights, pc, pri)

    def fun(p: np.ndarray) -> np.ndarray:
        return _resid(p, ctx)

    t0 = __import__("time").perf_counter()
    with ProcessPoolExecutor(max_workers=JAC_JOBS) as ex:

        def jac(p: np.ndarray) -> np.ndarray:
            # forward differences in parallel, stepping inward at a bound
            f0 = fun(p)
            hs = 1e-3 * np.maximum(1.0, np.abs(p))
            hs = np.where(p + hs > hi, -hs, hs)
            ps = [p + h * np.eye(p.size)[k] for k, h in enumerate(hs)]
            cols = list(ex.map(_resid, ps, [ctx] * len(ps)))
            return np.stack([(c - f0) / h for c, h in zip(cols, hs, strict=True)], axis=1)

        sol = least_squares(fun, p0, jac=jac, bounds=(lo, hi), max_nfev=max_nfev, xtol=1e-10,
                            verbose=0)  # fmt: skip
    spec = spec_from(sol.x, params, spec0)
    body = body_from_spec(spec)
    tp = target_peaks(spec, notes, targets, pumps)
    r_play = {n: 1200 * math.log2(tp[n]["peak_hz"] / targets[n]) for n in notes}
    r_pet, _ = petersen_resid(body, spec)
    return {"spec": spec, "play_resid_c": r_play, "play_rms_c": float(np.sqrt(np.mean(
        np.square(list(r_play.values()))))), "petersen_rms_c": float(np.sqrt(np.mean(r_pet**2))),
        "nfev": int(sol.nfev), "elapsed_s": __import__("time").perf_counter() - t0,
        "params": {q.name: float(v) for q, v in zip(params, sol.x, strict=True)}}  # fmt: skip


def peak_table(z_row: np.ndarray, f_nom: float, freqs: np.ndarray = FREQS,
               f_played: float | None = None) -> dict:  # fmt: skip
    """The peaks; the target (nearest the nominal, or the played pitch if given), its mode (rank)
    and its height re the strongest peak below it."""
    pk = bi.peaks(z_row, freqs, floor=0.02)
    fs = np.array([f for f, _ in pk])
    hs = np.abs(np.interp(fs, freqs, np.abs(z_row)))
    ref = f_played or f_nom
    k = int(np.argmin(np.abs(np.log2(fs / ref))))
    rel = 20 * math.log10(hs[k] / hs[:k].max()) if k else 0.0
    return {"peak_hz": float(fs[k]), "mode": k + 1, "cents_re_nom": 1200 * math.log2(fs[k] / f_nom),
            "re_below_db": rel, "peaks_hz": fs[:8].round(2).tolist(),
            "heights_db": (20 * np.log10(hs[:8] / hs[0])).round(2).tolist()}  # fmt: skip
