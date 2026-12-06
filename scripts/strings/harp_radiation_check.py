"""HP4: the harp's radiation checked against Le Carrou, Leclere & Gautier, JASA 127(5),
3203-3211 (2010), the same harp in a semi-anechoic room.

The harp is driven at S2 (between strings 30 and 31, normal to the board) as his shaker was, and
heard as his microphones heard it (2.35 m from the turntable's axis, with the floor's image):
- **Fig. 2**: |P/F| at 1.4 m in the strings' plane on the board's side, 100-1000 Hz, against the
  digitized curve (data/datasheets/lecarrou_2010_fig2_frf.csv);
- **Fig. 3**: the directivity at his 13 frequencies, on the horizontal ring at 1.4 m (36
  directions) and the vertical arc in the strings' plane (radius 2.35 m from the floor at the
  axis, 17 directions): the spread, where the loudest side is, front against back;
- **"non-directional below ~220 Hz"**: the ring's spread at 134, 148 and 166 Hz;
- **where the sound comes from**: each source's share of the sound on the ring and the arc
  (sum Re(p_i p*) / sum |p|^2), and its centroid along the box, by his Fig. 6 bands. (He imaged
  equivalent monopoles by inverse FRF; this is the model's own decomposition, a like-for-like
  question but not his method.)

And against TU Berlin's anechoic harp (a Horngacher 2005; Weinzierl et al. 2017, v3's
third-octave directivity: the steady partials of every note, 32 microphones at 2.06 m, the board's
normal toward azimuth 36 deg): the model's band levels at the same 32 places, its strings driven
incoherently with equal forces (cos 25 deg on the in-plane ports, sin 25 deg on the sideways ones:
the default pluck's polarization), each band normalised to its mean over the microphones. Compared
on the 10 microphones within 11 deg of the horizon (the low ones see the floor plate and the
harpist's chair; the real harp's spread below 125 Hz, 18-27 dB, is theirs).

For three radiation models: 'hp2' (HP2's 14 strips + 5 holes, free field: the provisional sound),
'free' (option B: the patches + holes, free field) and 'box' (option C: the BEM's rigid box).

    uv run python scripts/strings/harp_radiation_check.py [--sources cache/sources/harp]
    (~20-30 min the first time on a busy machine: the BEM for 139 microphones; then ~1 min)
"""

from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")  # a busy machine's threaded BLAS crawls

import csv  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

from tutti.strings.harp import body as hb  # noqa: E402
from tutti.strings.harp import radiation as hr  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "reports" / "strings" / "harp" / "hp4"
FIG2 = REPO / "data" / "datasheets" / "lecarrou_2010_fig2_frf.csv"
FIG3_HZ = [134, 148, 166, 250, 384, 460, 486, 582, 644, 688, 730, 756, 892]
# Le Carrou 2010 p. 3206, "for some frequencies in the range of 200-1000 Hz, the sound radiation
# principally comes from ...": the loudest side at each Fig. 3 frequency
FIG3_SIDE = {
    250: "front",
    384: "front",
    460: "front+back",
    486: "front+back",
    582: "front+back",
    644: "front+back",
    756: "front+back",
    688: "back",
    730: "front+back+sides",
    892: "front+back+sides",
}
FIG6_BANDS = [(100, 250), (250, 375), (375, 550), (550, 775)]
R_LC, H_LC = 2.35, 1.4
DF = hr.DF_GRID_HZ


def mics() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    az = np.arange(0, 360, 10.0)
    ring = np.array([hr.mic(R_LC, H_LC, a) for a in az])
    el = np.arange(10, 171, 10.0)
    c = hr.mic(0.0, 0.0)  # the axis at the floor
    arc = np.array(
        [
            [c[0] + R_LC * math.cos(math.radians(e)), R_LC * math.sin(math.radians(e)), 0.0]
            for e in el
        ]
    )
    return az, el, np.vstack([ring, arc])


def s2_drive(b: hb.BodyModes) -> np.ndarray:
    return 0.5 * (b.phi_strings[:, hb.string_index("30")] + b.phi_strings[:, hb.string_index("31")])


def source_x(b: hb.BodyModes) -> np.ndarray:
    """Each radiation source's position along the box (m from the bass end)."""
    m = hr.mesh()
    w = hr.source_weights()
    return (w @ m.centroid[:, 0]) / w.sum(axis=1)


def contributions(b, g_src: np.ndarray, f: np.ndarray, drive: np.ndarray) -> np.ndarray:
    """p_i at every microphone, (F, n_src, M): rho s^2 g_i v_i, v_i the source's volume."""
    s = 2j * math.pi * f
    x = drive[None, :] / b._den(f)  # modal displacement per N, (F, modes)
    v = x @ b.rad_volume  # (F, n_src)
    return hb.RHO_AIR * (s * s)[:, None, None] * g_src * v[:, :, None]


def hp2_contributions(b, mics_world: np.ndarray, f: np.ndarray, drive: np.ndarray) -> np.ndarray:
    """HP2's provisional sound, its sources (14 strips on the centre line, 5 holes at the back's
    depth) as free-field monopoles, with the floor's image: (F, 19, M)."""
    place = hr.Placement.from_config()
    src = place.to_world(b.src_pos)
    k = 2 * math.pi * f / hb.C_AIR
    g = 0
    for mw in (mics_world, place.floor_image(mics_world)):
        r = np.linalg.norm(src[:, None, :] - mw[None, :, :], axis=2)
        g = g + np.exp(-1j * k[:, None, None] * r[None]) / (4 * math.pi * r[None])
    s = 2j * math.pi * f
    v = (drive[None, :] / b._den(f)) @ b.src_volume
    return hb.RHO_AIR * (s * s)[:, None, None] * g * v[:, :, None]


def side_of(levels: np.ndarray, az: np.ndarray) -> str:
    """Where the ring's loudest directions are: front (within 45 deg of 0), back, sides; every
    sector within 3 dB of the loudest is named."""
    sectors = {
        "front": (az <= 45) | (az >= 315),
        "back": (az >= 135) & (az <= 225),
        "sides": ((az > 45) & (az < 135)) | ((az > 225) & (az < 315)),
    }
    top = levels.max()
    return "+".join(n for n, s in sectors.items() if levels[s].max() >= top - 3.0)


def smooth_db(f: np.ndarray, lv: np.ndarray, octave: float = 1 / 6) -> np.ndarray:
    p = 10 ** (lv / 10)
    out = np.empty_like(lv)
    for i, fi in enumerate(f):
        sel = (f >= fi * 2 ** (-octave / 2)) & (f <= fi * 2 ** (octave / 2))
        out[i] = 10 * np.log10(p[sel].mean())
    return out


TUB_SOFA = (
    "references/tu_berlin_2017/v3_2024/1b_Directivities3rdOctave_SOFA/"
    "Double_action_harp_modern_3rdOctave.sofa"
)
TUB_FRONT_AZ = 36.0  # "normal of the soundboard aiming at between Mic#01 and Mic#02" (az 36)
TUB_BANDS = [
    100,
    125,
    160,
    200,
    250,
    315,
    400,
    500,
    630,
    800,
    1000,
    1250,
    1600,
    2000,
    2500,
    3150,
    4000,
]
PLUCK_ANGLE_DEG = 25.0  # the config's default pluck polarization


def tub_receivers(sources: Path):
    """TU Berlin's 32 microphones (az, el in degrees, r in metres) and the third-octave levels
    (32, bands), and the band centres."""
    import h5py

    with h5py.File(sources / TUB_SOFA, "r") as f:
        rp = np.array(f["ReceiverPosition"])
        d = np.array(f["Data.Real"])[0] + 1j * np.array(f["Data.Imag"])[0]
        bands = np.array(f["N"])
    return rp, 20 * np.log10(np.abs(d) + 1e-30), bands


def tub_mics_world(rp: np.ndarray) -> np.ndarray:
    """The array round the box's middle, the board's normal toward azimuth 36."""
    place = hr.Placement.from_config()
    c = place.to_world(hr.box().middle)[0]
    az = np.radians(rp[:, 0] - TUB_FRONT_AZ)
    el = np.radians(rp[:, 1])
    r = rp[:, 2]
    return np.stack(
        [c[0] + r * np.cos(el) * np.cos(az), c[1] + r * np.sin(el), r * np.cos(el) * np.sin(az)],
        axis=1,
    )


def tub_check(b, kind: str, rp, lv_real, bands) -> dict:
    """The model's normalised band levels at TU Berlin's microphones against the real harp's."""
    from tutti.strings.harp import coupled as hc

    mw = tub_mics_world(rp)
    ports = hc.ports(b)  # (94, modes): rows 2i in-plane (normal share), 2i + 1 sideways
    wgt = np.empty(ports.shape[0])
    wgt[0::2] = math.cos(math.radians(PLUCK_ANGLE_DEG))
    wgt[1::2] = math.sin(math.radians(PLUCK_ANGLE_DEG))
    ports = ports * wgt[:, None]
    horiz = np.abs(rp[:, 1]) < 11.0
    out = {}
    for fc in TUB_BANDS:
        f = np.geomspace(fc * 2 ** (-1 / 6), fc * 2 ** (1 / 6), 48)
        g = hr.source_green(kind, mw, f)  # (F, S, M)
        t = np.einsum("fsm,ns->fnm", g, b.rad_volume)  # (F, modes, M)
        s = 2j * math.pi * f
        x = ports[None, :, :] / b._den(f)[:, None, :]  # (F, P, modes)
        p = hb.RHO_AIR * (s * s)[:, None, None] * np.einsum("fpn,fnm->fpm", x, t)
        e = (np.abs(p) ** 2).sum(axis=1).mean(axis=0)  # (M,)
        lm = 10 * np.log10(e / e.mean())
        j = int(np.argmin(np.abs(bands - fc)))
        er = 10 ** (lv_real[:, j] / 10)
        lr = 10 * np.log10(er / er.mean())
        hm, hr_ = lm[horiz], lr[horiz]
        out[fc] = {
            "model_spread_db": round(float(hm.max() - hm.min()), 1),
            "real_spread_db": round(float(hr_.max() - hr_.min()), 1),
            "rms_diff_db": round(float(np.sqrt(np.mean((hm - hr_) ** 2))), 1),
            "corr": round(float(np.corrcoef(hm, hr_)[0, 1]), 2),
            # mic 2 (az 36, el 10.8: the front) against mic 21 (az 216, el -10.8: the back)
            "model_front_back_db": round(float(lm[1] - lm[20]), 1),
            "real_front_back_db": round(float(lr[1] - lr[20]), 1),
        }
    return out


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sources", type=Path, default=REPO / "cache" / "sources" / "harp")
    args = ap.parse_args()
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    b = hb.modes()
    drive = s2_drive(b)
    az, el, mw = mics()
    rp, lv_tub, tub_bands = tub_receivers(args.sources)
    place = hr.Placement.from_config()
    every = np.vstack([mw, place.floor_image(mw), tub_mics_world(rp), hr.listening_mic()[None]])
    print(f"BEM for {every.shape[0]} microphones (cached per microphone)", flush=True)
    hr.bem_green(place.to_board(every), verbose=True)
    n_ring = az.size
    f_grid = np.arange(0.0, 1000.0 + DF, DF)
    with open(FIG2, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    f2 = np.array([float(r["frequency_hz"]) for r in rows])
    l2 = np.array([float(r["level_db_re_2e-5_pa_n"]) for r in rows])
    xs = source_x(b)
    n_patch, n_holes = hr.N_SRC_PATCH, hr.N_HOLES
    results: dict = {"fig3_side_measured": FIG3_SIDE}
    for kind in ("hp2", "free", "box"):
        print(f"--- {kind}", flush=True)
        f_eval = np.array(sorted(set(FIG3_HZ) | set(np.round(f2, 1))))
        if kind == "hp2":
            p_i = hp2_contributions(b, mw, f_eval, drive)
            xk = np.concatenate([b.src_pos[:14, 0], b.src_pos[14:, 0]])
            holes = np.arange(14, 19)
        else:
            g = hr.source_green(kind, mw, f_grid, floor=True, verbose=True)  # (F, S, M)
            # interpolate each source's transfer to f_eval with each mic's delay taken out
            place = hr.Placement.from_config()
            r_ref = np.linalg.norm(place.to_board(mw) - hr.box().middle, axis=1)  # (M,)
            kg = 2 * math.pi * f_grid / hb.C_AIR
            gr = g * np.exp(1j * kg[:, None, None] * r_ref[None, None, :])
            pos = f_eval / DF
            i0 = pos.astype(int)
            wt = (pos - i0)[:, None, None]
            gi = (1 - wt) * gr[i0] + wt * gr[np.minimum(i0 + 1, f_grid.size - 1)]
            ke = 2 * math.pi * f_eval / hb.C_AIR
            gi *= np.exp(-1j * ke[:, None, None] * r_ref[None, None, :])
            p_i = contributions(b, gi, f_eval, drive)
            xk = xs
            holes = np.arange(n_patch, n_patch + n_holes)
        p = p_i.sum(axis=1)  # (F, M)
        lv = 20 * np.log10(np.abs(p) / 2e-5)
        # Fig. 2: the ring's az 0
        on2 = np.isin(f_eval, np.round(f2, 1))
        fm = f_eval[on2]
        lm = lv[on2, 0]
        lref = np.interp(fm, f2, l2)
        sm, sr = smooth_db(fm, lm), smooth_db(fm, lref)
        bands = {}
        for lo, hi in ((100, 220), (220, 400), (400, 700), (700, 1000)):
            sel = (fm >= lo) & (fm < hi)
            bands[f"{lo}-{hi}"] = {
                "model_median_db": round(float(np.median(lm[sel])), 1),
                "measured_median_db": round(float(np.median(lref[sel])), 1),
                "rms_diff_sixth_octave_db": round(
                    float(np.sqrt(np.mean((sm[sel] - sr[sel]) ** 2))), 1
                ),
            }
        t1a0 = (fm >= 140) & (fm <= 180)
        fig2 = {
            "bands": bands,
            "peak_140_180_model_db": round(float(lm[t1a0].max()), 1),
            "peak_140_180_measured_db": round(float(lref[t1a0].max()), 1),
            "corr_sixth_octave": round(float(np.corrcoef(sm, sr)[0, 1]), 2),
        }
        # Fig. 3: the patterns
        pats = {}
        for fh in FIG3_HZ:
            i = int(np.nonzero(f_eval == fh)[0][0])
            ring = lv[i, :n_ring]
            arc = lv[i, n_ring:]
            pats[fh] = {
                "ring_spread_db": round(float(ring.max() - ring.min()), 1),
                "front_minus_back_db": round(float(ring[0] - ring[18]), 1),
                "side_minus_front_db": round(float(ring[9] - ring[0]), 1),
                "arc_spread_db": round(float(arc.max() - arc.min()), 1),
                "loudest": side_of(ring, az),
                "measured_loudest": FIG3_SIDE.get(fh, "non-directional"),
            }
        # where the sound comes from: shares over the ring and the arc
        share = (
            np.real(p_i * np.conj(p)[:, None, :]).sum(axis=2)
            / (np.abs(p) ** 2).sum(axis=1)[:, None]
        )
        where = {}
        for lo, hi in FIG6_BANDS:
            sel = (f_eval >= lo) & (f_eval < hi)
            sh = share[sel].mean(axis=0)
            pos_sh = np.clip(sh, 0, None)
            top = int(np.argmax(pos_sh))
            where[f"{lo}-{hi}"] = {
                "centroid_m": round(float((pos_sh * xk).sum() / pos_sh.sum()), 2),
                "holes_share": round(float(sh[holes].sum()), 2),
                "strongest_source": f"hole {int(np.nonzero(holes == top)[0][0]) + 1}"
                if top in holes
                else f"board at {xk[top]:.2f} m",
            }
        results[kind] = {"fig2": fig2, "fig3": pats, "where": where}
        if kind != "hp2":
            results[kind]["tu_berlin"] = tub_check(b, kind, rp, lv_tub, tub_bands)
            for fc, v in results[kind]["tu_berlin"].items():
                print(f"  TU {fc:5d} Hz", v)
        print(json.dumps(results[kind]["fig2"], indent=1))
        for fh, v in pats.items():
            print(f"  {fh:4d} Hz", v)
        print(json.dumps(where, indent=1), flush=True)
        np.savez_compressed(
            OUT / f"check_{kind}_signals.npz",
            f=f_eval,
            level_db=lv.astype(np.float32),
            az=az,
            el=el,
        )
    results["holes_along_m"] = [
        round(float(v), 3)
        for v in np.array(hb.hs.load()["body"]["holes"]["along"]) * hr.box().length_m
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "checks.json").write_text(
        json.dumps(results, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"-> {OUT / 'checks.json'} ({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
