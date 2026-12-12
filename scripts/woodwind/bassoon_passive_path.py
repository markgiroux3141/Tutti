"""The bassoon's passive path above 1.4 kHz, note by note
(reports/woodwind/bassoon/passive/README.md; docs/woodwind/BASSOON_PASSIVE_PATH_HANDOFF.md). A
check script: nothing here is a default.

- ``holes``: each note's chart fingering and its open holes (place, radius, chimney, source).
- ``openings``: the radiated sound split by opening. The tube driven by a flow pulse in place of
  the reed (as ``bassoon_reed_to_room.run_one``: the played fingering, half-holes as played), each
  hole's and the bell's flow radiated alone as ``bassoon_reed.simulate`` radiates them (a monopole
  each, from its own distance and delay, 1 m abeam the bore's middle), weighted by the deep reed's
  ff mouthpiece harmonics (``bassoon_fizz_split.py``'s ``*_harm.npz``): per band re 50-500 Hz, the
  total and each opening alone.

- ``closed``: the passive variants (VARIANTS: the chimneys, Grothe's wall, both) played, the reed
  answering the changed tube (``bassoon_fizz_split.py NOTE STRUCT MODE
  reports/woodwind/bassoon/passive/closed``, ~3 min a note): per note the mouthpiece, the abeam
  radiated and the sound power, bands re 50-500 Hz, against the players' ff; across the notes the
  means, the edge's fall (1-1.4 kHz over 1.4-2 kHz) and the source the players imply through our
  power path.
- ``g517``: the path (sound - reed, per harmonic 1-10) against Grothe 2014 Fig. 5.17's, which
  reaches 2-3.7 kHz on the upper notes (closed.json first).
- ``listen``: the closed-loop variants' takes at -20 LUFS (passive/listen/), TinySOL's ff beside
  them, screened by describe.py.

    uv run python scripts/woodwind/bassoon_passive_path.py holes D3 C2 G3
    uv run python scripts/woodwind/bassoon_passive_path.py openings D3 C2 G3      # ~20 s
    uv run python scripts/woodwind/bassoon_passive_path.py closed all --jobs 12   # ~1 min
    uv run python scripts/woodwind/bassoon_passive_path.py listen D3 G3 --variants base chim
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/woodwind"))

import bassoon_b3 as b3  # noqa: E402
import bassoon_reed_to_room as r2r  # noqa: E402

from tutti.woodwind import bassoon as bn  # noqa: E402
from tutti.woodwind import bassoon_reed as br  # noqa: E402
from tutti.woodwind.air import FS_SIM, LISTENER_M, RHO, C, Controls  # noqa: E402
from tutti.woodwind.bassoon_design import main_bassoon  # noqa: E402

OUT = ROOT / "reports/woodwind/bassoon/passive"
BANDS = ((50, 500), *r2r.APPLY_BANDS)
PLAYERS = r2r.OUT / "apply_A#1_F3_D3_C2_G3_D2.json"  # apply --notes Bb1 F3 D3 C2 G3 D2
DUR_S = r2r.DUR_S


def holes(notes: list[str]) -> None:
    body = main_bassoon()
    for note in notes:
        fr = bn.hole_fractions(note)
        print(f"\n{note}: '{bn.fingering(note)}', {len(fr)} open")
        for k in sorted(fr):
            h = body.holes[k]
            print(f"  {k:2d} x {h.x_m * 1e3:6.1f} mm  r {h.b_m * 1e3:4.2f} mm  "
                  f"t {h.t_m * 1e3:4.1f} mm  open {fr[k]:.2f}  {h.source}")  # fmt: skip


def drive(
    note: str,
    hole_scale: dict[int, float] | None = None,
    chimneys: bool = False,
    wall: str = "engine",
) -> dict:
    """The pulse-driven tube, the openings' flows kept: per opening the radiated (Pa at 1 m) over
    the mouthpiece pressure, on f (20 Hz-5 kHz). ``hole_scale``: a hole's radius x (a probe).
    ``chimneys`` / ``wall``: the passive variants (bassoon_b3.play's)."""
    body = main_bassoon()
    if hole_scale:
        import dataclasses

        hs = list(body.holes)
        for k, s in hole_scale.items():
            hs[k] = dataclasses.replace(hs[k], b_m=hs[k].b_m * s)
        body = dataclasses.replace(body, holes=tuple(hs))
    bore = body.bore(reed=True)
    area = np.zeros((1, len(body.holes)))
    for h, share in bn.hole_fractions(note).items():
        area[0, h] = share * math.pi * body.holes[h].b_m ** 2
    n = int(DUR_S * FS_SIM)
    t = np.arange(n) / FS_SIM
    lip = b3.lip_force_n(b3.midi(note), "mf", "paired")
    reed = br.with_grothe_veq(br.embouchure(lip), body.reed_channel_m3())
    q = r2r.PULSE_PEAK_M3S * np.exp(-0.5 * ((t - r2r.PULSE_T0_S) / r2r.PULSE_SIGMA_S) ** 2)
    ctl = Controls(np.zeros(n), np.zeros(n), hole_area_m2=area)
    out = br.simulate(bore, ctl, reed, chimneys=chimneys, wall=b3.WALLS[wall], drive_flow_m3s=q,
                      sources=True)  # fmt: skip
    nf = 1 << int(math.ceil(math.log2(n)))
    f = np.fft.rfftfreq(nf, 1 / FS_SIM)
    keep = (f >= 20) & (f <= 5000)
    p0 = np.fft.rfft(out["mouthpiece"], nf)[keep]
    f = f[keep]
    mid = bore.length_m / 2
    open_k = sorted(bn.hole_fractions(note))
    names = [f"hole {k}" for k in open_k] + ["bell"]
    xs = [bore.hole_x_m[k] for k in open_k] + [bore.length_m]
    flows = [out["hole_flows"][:, k] for k in open_k] + [out["bell_flow"]]
    per, src = [], []
    for xk, u in zip(xs, flows, strict=True):
        r = math.hypot(LISTENER_M, xk - mid)
        # simulate's radiation in the frequency domain: rho / 4 pi x d/dt, delayed, x L / r
        uf = np.fft.rfft(u, nf)[keep]
        s = RHO / (4 * math.pi) * 2j * math.pi * f * uf / p0  # the monopole's strength (Pa m)
        src.append(s)
        per.append(s * np.exp(-2j * math.pi * f * r / C) * (LISTENER_M / r))
    hsr = np.fft.rfft(out["radiated"], nf)[keep] / p0  # simulate's own (the openings' sum's check)
    return {"f": f, "names": names, "per": np.array(per), "src": np.array(src), "x": np.array(xs),
            "hsr": hsr}  # fmt: skip


def sphere_power(src: np.ndarray, x: np.ndarray, f: np.ndarray) -> np.ndarray:
    """The far field's power averaged over all directions (x R^2: Pa^2 m^2), of monopoles of
    strength src (n x f) on a line at x: sum_ij s_i s_j* sinc(k |x_i - x_j|)."""
    k = 2 * math.pi * f / C
    d = np.abs(x[:, None] - x[None, :])
    w = np.sinc(k[None, None, :] * d[:, :, None] / math.pi)  # np.sinc(t) = sin(pi t) / (pi t)
    return np.real(np.einsum("if,jf,ijf->f", src, src.conj(), w))


def _drive(args: tuple) -> tuple[str, dict]:
    return args[0], drive(*args)


def band_powers(fk: np.ndarray, pk: np.ndarray) -> np.ndarray:
    return np.array([float(np.sum(pk[(fk >= lo) & (fk < hi)])) for lo, hi in BANDS])


def openings(notes: list[str], jobs: int, hole_scale: dict[int, float] | None = None) -> dict:
    with ProcessPoolExecutor(min(jobs, len(notes))) as ex:
        runs = dict(ex.map(_drive, [(n, hole_scale) for n in notes]))
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in BANDS[1:])
    res: dict = {}
    for note in notes:
        path = r2r.fizz_file(note)
        if path is None:
            print(f"{note}: no fizz split harmonics")
            continue
        h = np.load(path)
        fk, mp = h["fk"], h["mouthpiece"] ** 2
        d = runs[note]
        ok = fk <= d["f"][-1]
        fk, mp = fk[ok], mp[ok]

        def at(tr, fk=fk, f=d["f"]):
            return np.interp(fk, f, tr.real) + 1j * np.interp(fk, f, tr.imag)

        tot = band_powers(fk, mp * np.abs(at(d["per"].sum(axis=0))) ** 2)
        rows = {"total (re < 500 Hz)": 10 * np.log10(tot[1:] / tot[0])}
        for name, tr in zip(d["names"], d["per"], strict=True):
            bp = band_powers(fk, mp * np.abs(at(tr)) ** 2)
            rows[f"{name} alone (re total)"] = 10 * np.log10(bp[1:] / tot[1:] + 1e-30)
        # where the listener stands: the sound power (every direction, the unfolded line) and the
        # openings summed as if far apart (incoherent: no geometry)
        sk = np.array([at(s) for s in d["src"]])
        pw = band_powers(fk, mp * sphere_power(sk, d["x"], fk))
        inc = band_powers(fk, mp * np.sum(np.abs(sk) ** 2, axis=0))
        rows["sound power (re < 500 Hz)"] = 10 * np.log10(pw[1:] / pw[0])
        rows["incoherent (re < 500 Hz)"] = 10 * np.log10(inc[1:] / inc[0])
        # the players' ff bands as bassoon_reed_to_room.py apply measured them
        play = json.loads(PLAYERS.read_text(encoding="utf-8"))["notes"].get(note, {})
        ref = [play[s] for s in ("TinySOL ff", "Iowa ff") if s in play]
        if ref:
            mean = np.mean(ref, axis=0)
            rows["players' ff (TinySOL, Iowa)"] = mean
            for k in ("total (re < 500 Hz)", "sound power (re < 500 Hz)",
                      "incoherent (re < 500 Hz)"):  # fmt: skip
                rows[f"{k.split(' (')[0]} - players"] = rows[k] - mean
        print(f"\n{note}: the radiated by opening (dB; 'alone' is each opening's power re the "
              f"coherent total in the band)\n{'':30} {hdr}")  # fmt: skip
        for k, v in rows.items():
            if "alone" not in k or np.max(v) > -10:
                print(f"{k:30} " + " ".join(f"{x:+7.1f}" for x in v))
        res[note] = {k: [round(float(x), 2) for x in v] for k, v in rows.items()}
    return res


CLOSED = OUT / "closed"
# the passive variants played closed loop (bassoon_fizz_split.py NOTE STRUCT MODE passive/closed):
# name -> (the fizz split's tag, chimneys, wall)
VARIANTS = {
    "base": ("chimneysFalse", False, "engine"),
    "chim": ("chimneysTrue", True, "engine"),
    "wall": ("wallgrothe", False, "grothe"),
    "chim_wall": ("chimneysTrue_wallgrothe", True, "grothe"),
}


def _drive_v(args: tuple) -> tuple[tuple[str, str], dict]:
    note, v = args
    _, chim, wall = VARIANTS[v]
    return (note, v), drive(note, None, chim, wall)


def fall(b: list[float] | np.ndarray) -> float:
    """The edge: the 1-1.4 kHz band's level minus the 1.4-2 kHz band's (APPLY_BANDS 1, 2)."""
    return float(b[1] - b[2])


def closed(notes: list[str] | None, jobs: int) -> dict:
    """The passive variants played (the reed answering the changed tube): per note and variant
    the mouthpiece, the abeam radiated (simulate's listener) and the sound power (the variant's
    open-loop openings weighted by the played mouthpiece harmonics), bands re 50-500 Hz, against
    the players' ff (the mean of TinySOL and Iowa; Philharmonia shown)."""
    refs = json.loads((ROOT / "reports/woodwind/bassoon/practice/live_ff.json").read_text(
        encoding="utf-8"))  # fmt: skip
    kinds = {k.split()[0]: r["kind"] for k, r in refs.items()
             if k.endswith("x10.75") and r.get("ok", True)}  # fmt: skip
    notes = notes or sorted(kinds, key=b3.midi)
    have = {(n, v): CLOSED / f"fizz_{n}_{kinds[n]}_{t}_harm.npz"
            for n in notes for v, (t, _, _) in VARIANTS.items()}  # fmt: skip
    have = {k: p for k, p in have.items() if p.exists()}
    with ProcessPoolExecutor(jobs) as ex:
        runs = dict(ex.map(_drive_v, list(have)))
    play = r2r.players_ff(notes)
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in r2r.APPLY_BANDS)
    res: dict = {"bands_hz": r2r.APPLY_BANDS, "notes": {}}
    for note in notes:
        sets = play.get(note, {})
        ref = [sets[s] for s in ("TinySOL", "Iowa") if s in sets]
        if not ref:
            print(f"{note}: no players' ff")
            continue
        mean = np.mean(ref, axis=0)
        rows: dict = {"players (TinySOL, Iowa)": mean}
        if "Philharmonia" in sets:
            rows["Philharmonia"] = np.array(sets["Philharmonia"])
        meta: dict = {}
        for v in VARIANTS:
            if (note, v) not in have:
                continue
            h = np.load(have[(note, v)])
            # the radiated's harmonics were counted from its own f0 (the comb's): one more or fewer
            nh = min(h["fk"].size, h["radiated"].size)
            fk, mp, rad = h["fk"][:nh], h["mouthpiece"][:nh] ** 2, h["radiated"][:nh] ** 2
            d = runs[(note, v)]
            ok = fk <= d["f"][-1]
            f_ok = fk[ok]
            sk = np.array([np.interp(f_ok, d["f"], s.real) + 1j * np.interp(f_ok, d["f"], s.imag)
                           for s in d["src"]])  # fmt: skip
            pw = mp[ok] * sphere_power(sk, d["x"], fk[ok])
            rows[f"{v} mouthpiece"] = np.array(r2r.bands_re(fk, mp))
            rows[f"{v} abeam"] = np.array(r2r.bands_re(fk, rad))
            rows[f"{v} power"] = np.array(r2r.bands_re(fk[ok], pw))
            rows[f"{v} power - players"] = rows[f"{v} power"] - mean
            lvl = 10 * math.log10(float(np.sum(rad)) / 2 + 1e-30)  # the harmonics' rms (dB re Pa)
            meta[v] = {"f0_hz": round(float(fk[0]), 2), "radiated_db": round(lvl, 1)}
            # harmonics 1-10 (dB power, Grothe 2014 Fig. 5.17's measure is re the strongest)
            meta[v]["h10"] = {
                w: [round(10 * math.log10(float(y) + 1e-30), 2) for y in arr[:10]]
                for w, arr in (("mouthpiece", mp), ("abeam", rad), ("power", pw))
            }
        if not meta:
            continue
        if "base" in meta:  # the listener's error, the base path's (power - abeam)
            rows["power - abeam (base)"] = rows["base power"] - rows["base abeam"]
            # the source the players' bands imply through our power path (power - mouthpiece)
            rows["implied source"] = mean - (rows["base power"] - rows["base mouthpiece"])
        played = [f"{v} {m['f0_hz']:.1f} Hz {m['radiated_db']:+.1f} dB" for v, m in meta.items()]
        print(f"\n{note} ({kinds[note]}): " + ", ".join(played))
        print(f"{'':28} {hdr}   fall")
        for k, b in rows.items():
            print(f"{k:28} " + " ".join(f"{x:+7.1f}" for x in b) + f" {fall(b):+6.1f}")
        res["notes"][note] = {"kind": kinds[note], "meta": meta} | {
            k: [round(float(x), 2) for x in b] for k, b in rows.items()
        }
    summary(res)
    return res


def summary(res: dict) -> None:
    """Across the notes: each variant's power - players (mean, the notes over +3 dB), the fall's
    (the players' and ours), and the spread of our mouthpiece against the implied source's."""

    def played(d: dict, v: str) -> bool:
        """The variant plays the base's note: within 15 dB of its level and 60 c of its pitch."""
        b, m = d["meta"].get("base"), d["meta"].get(v)
        if b is None or m is None:
            return False
        cents = 1200 * math.log2(m["f0_hz"] / b["f0_hz"])
        return m["radiated_db"] > b["radiated_db"] - 15 and abs(cents) < 60

    failed = {v: [n for n, d in res["notes"].items() if not played(d, v)] for v in VARIANTS}
    for d in res["notes"].values():  # each variant re the base, on the same note
        for v in VARIANTS:
            if v != "base" and played(d, v):
                for w in ("mouthpiece", "power"):
                    d[f"{v} {w} - base"] = [
                        round(a - b, 2) for a, b in zip(d[f"{v} {w}"], d[f"base {w}"], strict=True)
                    ]
    # the variants compared on the notes every one of them plays
    ns = {n: d for n, d in res["notes"].items() if all(played(d, v) for v in VARIANTS)}
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in r2r.APPLY_BANDS)
    print("\nnot the note (silent, or another regime): "
          + "; ".join(f"{v} {', '.join(f) or '-'}" for v, f in failed.items()))  # fmt: skip
    print(f"medians across the {len(ns)} notes every variant plays ({' '.join(ns)})\n"
          f"{'':28} {hdr}")  # fmt: skip
    out: dict = {"failed": failed, "common": list(ns)}
    rows = ["players (TinySOL, Iowa)"]
    for v in VARIANTS:
        rows += [f"{v} {w}" for w in ("mouthpiece", "abeam", "power", "power - players")]
        rows += [f"{v} {w} - base" for w in ("mouthpiece", "power")] if v != "base" else []
    for k in (*rows, "power - abeam (base)", "implied source"):
        m = np.array([d[k] for d in ns.values() if k in d])
        if not m.size:
            continue
        fm = round(float(np.median(m[:, 1] - m[:, 2])), 1)
        med = np.median(m, axis=0)
        out[k] = {"median": med.round(2).tolist(), "mean": m.mean(0).round(2).tolist(),
                  "sd": m.std(0).round(2).tolist(), "fall_median": fm, "n": len(m)}  # fmt: skip
        # medians (a variant's odd note, quieter or in a neighbouring state, moves a mean by dB)
        mds = " ".join(f"{x:+7.1f}" for x in med)
        sd = " ".join(f"{x:4.1f}" for x in m.std(0))
        print(f"{k:28} {mds}  sd {sd}  fall med {fm:+.1f}")
    res["summary"] = out


G517_BANDS = ((500, 1000), (1000, 1400), (1400, 2000), (2000, 4000))


def g517_path(variant: str = "base") -> dict:
    """The path against Grothe 2014 Fig. 5.17 (his artificial mouth, a moderate dynamic, a modern
    German bassoon; the reed pressure 30 mm in and the sound at 1.5 m, harmonics 1-10 re each
    panel's strongest; data/datasheets/grothe_2014_fig5_17_spectra.csv, grey levels read as linear,
    provisional). The path per harmonic, sound - reed, is the passive transfer whatever the reed
    did: ours (abeam, sound power) from the closed-loop runs (closed.json) against his, each
    re its own mean below 500 Hz; per band, ours - his. His dots under -24 dB are missing: a
    sound dot missing where his reed's is present caps his path (counted, not averaged). Also the
    reed spectra alone (ours ff, his moderate: the dynamic differs)."""
    import csv

    meas: dict = {}
    with r2r.G517.open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            meas.setdefault((r["panel"], int(r["midi"])), {})[int(r["harmonic"])] = float(r["db"])
    doc = json.loads((CLOSED / "closed.json").read_text(encoding="utf-8"))
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in G517_BANDS)
    print(f"ours - Grothe Fig. 5.17, the path (sound - reed) re < 500 Hz, {variant} (dB)")
    print(f"{'note':5} {'f0':>6} {'abeam: ' + hdr:>40}   {'power: ' + hdr:>40}   capped")
    res: dict = {}
    for note, d in doc["notes"].items():
        h = d["meta"].get(variant, {}).get("h10")
        m = b3.midi(note)
        reed, snd = meas.get(("reed", m), {}), meas.get(("sound", m), {})
        if h is None or not reed:
            continue
        f0 = d["meta"][variant]["f0_hz"]
        fk = f0 * np.arange(1, 11)
        both = [k for k in range(1, 11) if k in reed and k in snd]
        capped = [k for k in range(1, 11) if k in reed and k not in snd]
        his = {k: snd[k] - reed[k] for k in both}
        mp = np.array(h["mouthpiece"])
        row: dict = {"f0_hz": f0, "capped": len(capped)}
        for w in ("abeam", "power"):
            ours = {k: h[w][k - 1] - mp[k - 1] for k in both}
            low = [k for k in both if fk[k - 1] < 500]
            if not low:
                continue
            o0 = np.mean([ours[k] for k in low])
            g0 = np.mean([his[k] for k in low])
            bands = []
            for lo, hi in G517_BANDS:
                ks = [k for k in both if lo <= fk[k - 1] < hi]
                bands.append(
                    float(np.mean([(ours[k] - o0) - (his[k] - g0) for k in ks])) if ks else np.nan
                )
            row[w] = bands
        # the reed spectra alone, re their own < 500 Hz (ours ff mouthpiece, his moderate)
        rk = [k for k in range(1, 11) if k in reed]
        low = [k for k in rk if fk[k - 1] < 500]
        if low:
            o0 = np.mean([mp[k - 1] for k in low])
            g0 = np.mean([reed[k] for k in low])
            row["reed"] = [
                float(np.mean([(mp[k - 1] - o0) - (reed[k] - g0) for k in ks])) if ks else np.nan
                for ks in ([k for k in rk if lo <= fk[k - 1] < hi] for lo, hi in G517_BANDS)
            ]
        if "abeam" in row:
            print(f"{note:5} {f0:6.1f} " + " ".join(f"{x:+7.1f}" for x in row["abeam"]) + "    "
                  + " ".join(f"{x:+7.1f}" for x in row.get("power", [np.nan] * 4))
                  + f"   {len(capped)}")  # fmt: skip
        res[note] = row
    print("\nmedians over the notes (n):")
    for w in ("abeam", "power", "reed"):
        m = np.array([r[w] for r in res.values() if w in r])
        if m.size:
            med = np.nanmedian(m, axis=0)
            cnt = np.sum(~np.isnan(m), axis=0)
            print(
                f"  {w:6} " + " ".join(f"{x:+7.1f} ({c:2d})" for x, c in zip(med, cnt, strict=True))
            )
    return res


ISHIBASHI = OUT / "ishibashi"
ISH_BANDS = ((500, 1000), (1000, 1400), (1400, 2000), (2000, 3000), (3000, 4000))


def ishibashi() -> dict:
    """The source above 1.4 kHz against a measurement: Ishibashi & Idogawa 1985 Fig. 12, the reed's
    opening (optical at 2 mm from the tip, flat to 20 kHz) and the pressure 30-40 mm in (its probe
    tube's correction noisy above ~2 kHz), C2 and E2, an artificial mouth, a medium dynamic
    (data/datasheets/ishibashi_1985_fig8_fig12.csv: the envelope, dB re its maximum). Ours: the
    deep reed's ff (bassoon_fizz_split.py ... reports/woodwind/bassoon/passive/ishibashi): the
    slit's area and the pressure 35 mm in, harmonics dB re the strongest. Per harmonic ours - his
    (his envelope at the harmonic), band means; and each one's fall from 1-1.4 kHz to 1.4-2 kHz."""
    import bassoon_corners as bc

    env: dict = {}
    with bc.DATA.open(encoding="utf-8") as fh:
        for r in csv_rows(fh):
            if r["figure"] == "12":
                env.setdefault(r["panel"], []).append((float(r["x"]), float(r["y"])))
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in ISH_BANDS)
    print(f"Ishibashi & Idogawa 1985 Fig. 12 against the deep reed's ff (dB re the strongest)\n"
          f"{'':26} {hdr}    fall")  # fmt: skip
    res: dict = {}
    for p in sorted(ISHIBASHI.glob("fizz_*_harm.npz")):
        note = p.name.split("_")[1]
        h = np.load(p)
        fs = float(h["fs_sim"])
        for what, x in (("opening", h["s"]), ("pressure", h["probe"])):
            x = np.asarray(x, float)
            if not x.size:
                continue
            f0 = float(h["fk"][0])
            fk, db = bc.harmonic_db(x, fs, f0, 4900.0)
            rows = {"ours": db}
            pts = env.get(f"{note}_{what}")
            if pts:
                a = np.array(sorted(pts))
                his = np.interp(fk, a[:, 0], a[:, 1])
                rows["Ishibashi"] = his
                rows["ours - his"] = db - his
            out = {}
            for k, v in rows.items():
                b = [float(np.mean(v[(fk >= lo) & (fk < hi)])) for lo, hi in ISH_BANDS]
                out[k] = b
                print(f"{note:4} {what:9} {k:11} " + " ".join(f"{x:+7.1f}" for x in b)
                      + f"  {b[1] - b[2]:+6.1f}")  # fmt: skip
            res[f"{note} {what}"] = out
    return res


def csv_rows(fh):
    import csv

    return csv.DictReader(fh)


A9 = OUT / "a9"


def a9(scales: tuple[str, ...] = ("0", "2")) -> dict:
    """OPEN A9: the open holes' jet loss (bassoon_reed.HOLE_LOSS, today 1) x 0 and x 2, played
    (bassoon_fizz_split.py NOTE '{"hole_loss": X}' MODE reports/woodwind/bassoon/passive/a9),
    against today's (closed/, the base): the level (the harmonics' rms, dB), the pitch (c) and the
    mouthpiece's and abeam's bands re 50-500 Hz, each minus the base's (dB)."""
    refs = json.loads((ROOT / "reports/woodwind/bassoon/practice/live_ff.json").read_text(
        encoding="utf-8"))  # fmt: skip
    hdr = " ".join(f"{lo / 1000:g}-{hi / 1000:g}k".rjust(7) for lo, hi in r2r.APPLY_BANDS)
    print(f"the holes' jet loss x, minus today's (x 1)\n{'':22} level  cents   {hdr}")
    res: dict = {}

    def load(p: Path) -> tuple:
        h = np.load(p)
        nh = min(h["fk"].size, h["radiated"].size)
        fk, mp, rad = h["fk"][:nh], h["mouthpiece"][:nh] ** 2, h["radiated"][:nh] ** 2
        lvl = 10 * math.log10(float(np.sum(rad)) / 2 + 1e-30)
        return float(fk[0]), lvl, np.array(r2r.bands_re(fk, mp)), np.array(r2r.bands_re(fk, rad))

    for p in sorted(A9.glob("fizz_*_hole_loss*_harm.npz")):
        note = p.name.split("_")[1]
        kind = refs[f"{note} x10.75"]["kind"]
        x = p.name.split("hole_loss")[1].split("_")[0]
        base = CLOSED / f"fizz_{note}_{kind}_{VARIANTS['base'][0]}_harm.npz"
        if x not in scales or not base.exists():
            continue
        f0, lv, mp, ab = load(p)
        f0b, lvb, mpb, abb = load(base)
        row = {"level_db": lv - lvb, "cents": 1200 * math.log2(f0 / f0b),
               "mouthpiece": (mp - mpb).tolist(), "abeam": (ab - abb).tolist()}  # fmt: skip
        res[f"{note} x{x}"] = row
        for w in ("mouthpiece", "abeam"):
            print(f"{note:4} x{x:3} {w:11} {row['level_db']:+6.1f} {row['cents']:+6.0f}   "
                  + " ".join(f"{v:+7.1f}" for v in row[w]))  # fmt: skip
    return res


LISTEN = OUT / "listen"


def listen(notes: list[str], variants: list[str]) -> None:
    """The closed-loop variants' radiated (the fizz split's whole take: attack, 2 s hold) as -20
    LUFS files for the ear, TinySOL's ff of the note beside them, each screened by describe.py
    (listen.json). Nothing here is a default."""
    import bassoon_practice_live as pl

    from tutti.woodwind import describe as ds

    refs = json.loads((ROOT / "reports/woodwind/bassoon/practice/live_ff.json").read_text(
        encoding="utf-8"))  # fmt: skip
    LISTEN.mkdir(parents=True, exist_ok=True)
    screen: dict = {}
    for note in notes:
        kind = refs[f"{note} x10.75"]["kind"]
        midi = b3.midi(note)
        for v in variants:
            p = CLOSED / f"fizz_{note}_{kind}_{VARIANTS[v][0]}_harm.npz"
            if not p.exists():
                continue
            h = np.load(p)
            x, fs = np.asarray(h["rad"], float), float(h["fs_rad"])
            pl.write_wav(LISTEN / f"{note}_ff_{v}.wav", x, fs)
            screen[f"{note} {v}"] = ds.sentence(ds.describe(x, fs, midi)) or "-"
        ts = b3.tinysol_full(note, "ff")
        if ts is not None:
            pl.write_wav(LISTEN / f"{note}_ff_tinysol.wav", ts[0], ts[1])
            screen[f"{note} TinySOL"] = ds.sentence(ds.describe(ts[0], ts[1], midi)) or "-"
    for k, s in screen.items():
        print(f"{k:22} {s}")
    path = LISTEN / "listen.json"
    path.write_text(json.dumps(screen, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path.relative_to(ROOT)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "cmd", choices=("holes", "openings", "closed", "listen", "g517", "a9", "ishibashi")
    )
    ap.add_argument("--variants", nargs="+", default=["base", "chim"], choices=list(VARIANTS))
    ap.add_argument("notes", nargs="*", default=["D3", "C2", "G3"])
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument(
        "--hole-scale",
        default=None,
        help="openings: a probe, holes' radii x, e.g. '{\"8\": 0.7}' (nothing default)",
    )
    ap.add_argument("--closed-dir", default=None, help="closed / g517: another run's folder")
    a = ap.parse_args()
    if a.closed_dir:
        global CLOSED
        CLOSED = ROOT / a.closed_dir
    if a.cmd == "holes":
        holes(a.notes)
        return
    if a.cmd == "listen":
        listen(a.notes, a.variants)
        return
    if a.cmd == "ishibashi":
        res = ishibashi()
        path = ISHIBASHI / "ishibashi.json"
        path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        print(f"-> {path.relative_to(ROOT)}")
        return
    if a.cmd == "a9":
        res = a9()
        path = A9 / "a9.json"
        path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        print(f"-> {path.relative_to(ROOT)}")
        return
    if a.cmd == "g517":
        res = {v: g517_path(v) for v in a.variants}
        path = CLOSED / "g517_path.json"
        path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        print(f"-> {path.relative_to(ROOT)}")
        return
    if a.cmd == "closed":
        notes = None if a.notes == ["all"] else a.notes
        if a.notes == ["summary"]:  # closed.json's notes summarised again (no drives)
            res = json.loads((CLOSED / "closed.json").read_text(encoding="utf-8"))
            summary(res)
        else:
            res = closed(notes, a.jobs)
        path = CLOSED / "closed.json"
        path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
        print(f"-> {path.relative_to(ROOT)}")
        return
    hs = {int(k): float(v) for k, v in json.loads(a.hole_scale).items()} if a.hole_scale else None
    res = openings(a.notes, a.jobs, hs)
    OUT.mkdir(parents=True, exist_ok=True)
    tag = "" if not hs else "_" + "_".join(f"h{k}x{v:g}" for k, v in hs.items())
    path = OUT / f"openings_{'_'.join(a.notes)}{tag}.json"
    path.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(f"-> {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
