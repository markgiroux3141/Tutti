"""SO4's screen before the ear: the Serenade's recording at four channels a player against nine
(docs/rooms/SECOND_ORDER_PLAN.md "SO4"; the files from `serenade.py --ab`).

    uv run python scripts/rooms/serenade_so4.py

-> reports/rooms/serenade/second_order/screen.json, and a summary printed:

- **same**: the first-order recording and its takes against today's (`serenade_mid_detailed.wav`,
  takes/): to the sample, or how far apart; each order's listening takes (`<part>.wav`) against
  the other's (the sound toward the top doesn't move with the order);
- **bands**: each recording's level per octave band at each microphone, dB, as the file is
  (-20 LUFS) and as the microphone printed it (the file's gain taken off: dB SPL);
- **width**: the pair's correlation per band (zero lag, Pearson's, of the two microphones'
  band signals): lower is wider;
- **direct**: each part's direct sound against the room at each microphone, dB: the room's
  response cut to its first arrival (-1..+2.5 ms around the source's distance over c; the
  floor's reflection comes ~4 ms later) against the rest, each played by the part's channels;
  over the whole take and over its first second (from its first note), per band group.
"""

from __future__ import annotations

import json

import numpy as np
import serenade as sr
import soundfile as sf
from scipy import signal

from tutti.core.common import FS
from tutti.rooms import ensemble as en
from tutti.rooms import scene as sc
from tutti.rooms.air import BANDS_HZ, SPEED_OF_SOUND_M_S

AB = sr.AB
MICS = ("mid_L", "mid_R")
GROUPS_HZ = {"all": (20.0, 20000.0), "low 125-500": (88.0, 707.0),
             "mid 1-2k": (707.0, 2828.0), "high 4-16k": (2828.0, 22600.0)}  # fmt: skip
DIRECT_S = (-0.001, 0.0025)


def band(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    hi = min(hi, 0.49 * FS)
    sos = signal.butter(4, [lo, hi], btype="bandpass", fs=FS, output="sos")
    return signal.sosfiltfilt(sos, x, axis=-1)


def octave(x: np.ndarray, f: float) -> np.ndarray:
    return band(x, f / np.sqrt(2), f * np.sqrt(2))


def db(e: float) -> float:
    return float(10 * np.log10(max(e, 1e-30)))


def apart(a: np.ndarray, b: np.ndarray) -> dict:
    """How far two signals are: to the sample, the largest difference, the difference's rms
    against the signal's, dB."""
    n = min(len(a), len(b))
    d = a[:n] - b[:n]
    return {
        "same_length": len(a) == len(b),
        "to_the_sample": bool(len(a) == len(b) and not np.any(d)),
        "max_abs": float(np.max(np.abs(d))) if n else 0.0,
        "diff_db": round(db(np.sum(d**2)) - db(np.sum(a[:n] ** 2)), 1),
    }


def same() -> dict:
    out = {"recording_o1_vs_today": None, "takes_o1_vs_today": {}, "listening_o1_vs_o2": {}}
    today, _ = sf.read(sr.OUT / "serenade_mid_detailed.wav", dtype="float64")
    o1, _ = sf.read(AB / "serenade_mid_detailed_o1.wav", dtype="float64")
    out["recording_o1_vs_today"] = apart(today.ravel(), o1.ravel())
    for part in sr.PARTS:
        a, _ = sf.read(sr.OUT / "takes" / f"{part}_wxyz.wav", dtype="float64")
        b, _ = sf.read(AB / "takes_o1" / f"{part}_wxyz.wav", dtype="float64")
        out["takes_o1_vs_today"][part] = apart(a.ravel(), b.ravel())
        a, _ = sf.read(AB / "takes_o1" / f"{part}.wav", dtype="float64")
        b, _ = sf.read(AB / "takes_o2" / f"{part}.wav", dtype="float64")
        out["listening_o1_vs_o2"][part] = apart(a.ravel(), b.ravel())
    return out


def recording(order: int) -> dict:
    x, fs = sf.read(AB / f"serenade_mid_detailed_o{order}.wav", dtype="float64")
    assert fs == FS
    x = x.T
    gain_db = json.loads((AB / f"render_o{order}.json").read_text(encoding="utf-8"))
    gain_db = gain_db["mixes"][f"serenade_mid_detailed_o{order}"]["gain_db"]
    bands, width = {}, {}
    for f in BANDS_HZ:
        y = octave(x, f)
        e = np.sum(y**2, axis=1) / y.shape[1]
        bands[f"{f:g}"] = {
            "file_db": [round(db(v), 2) for v in e],
            # each microphone's own pressure, before the file's gain: dB SPL
            "spl_db": [round(db(v / (2e-5) ** 2) - gain_db, 2) for v in e],
        }
        width[f"{f:g}"] = round(float(np.corrcoef(y[0], y[1])[0, 1]), 3)
    width["all"] = round(float(np.corrcoef(x[0], x[1])[0, 1]), 3)
    return {"gain_db": gain_db, "bands": bands, "width": width}


def direct(order: int) -> dict:
    """Each part's direct sound against the room at the pair's microphones."""
    placed = en.takes(sr.SCORE, sr.PARTS, AB / f"takes_o{order}", order=order, log=lambda s: None)
    scene = sr.scene(placed)
    h, rows = sc.responses(scene)
    names = [m.name for m in scene.mics]
    mis = [names.index(m) for m in MICS]
    out = {}
    for si, s in enumerate(scene.sources):
        x = s.signal
        n = x.shape[1] + h.shape[-1]
        w = np.abs(x[0])
        first = int(np.argmax(w > 0.01 * w.max()))  # the first note
        per = {}
        for mi in mis:
            dist = np.linalg.norm(s.position_m - scene.mics[mi].position_m)
            t0 = dist / SPEED_OF_SOUND_M_S
            a, b = (int(round((t0 + d) * FS)) for d in DIRECT_S)
            full, near = np.zeros(n), np.zeros(n)
            for k, (sk, ci) in enumerate(rows):
                if sk != si:
                    continue
                hk = h[k, mi].astype(np.float64)
                hd = np.zeros_like(hk)
                hd[a:b] = hk[a:b]
                full += sc._fftconv(x[ci], hk, n)
                near += sc._fftconv(x[ci], hd, n)
            room = full - near
            k0 = first + a
            k1 = k0 + FS
            one = {}
            for g, (lo, hi) in GROUPS_HZ.items():
                if g == "all":
                    dn, rm = near, room
                else:
                    dn, rm = band(near, lo, hi), band(room, lo, hi)
                one[g] = {
                    "take": round(db(np.sum(dn**2)) - db(np.sum(rm**2)), 2),
                    "first_s": round(db(np.sum(dn[k0:k1] ** 2)) - db(np.sum(rm[k0:k1] ** 2)), 2),
                }
            per[scene.mics[mi].name] = {"distance_m": round(float(dist), 2), "dr_db": one}
        out[s.name] = per
    return out


def main() -> None:
    result = {"same": same()}
    for order in (1, 2):
        result[f"o{order}"] = {"recording": recording(order), "direct": direct(order)}
    (AB / "screen.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    s = result["same"]
    print("o1 vs today's recording:", s["recording_o1_vs_today"])
    for part in sr.PARTS:
        print(f"  {part}: takes o1 vs today {s['takes_o1_vs_today'][part]}")
        print(f"  {part}: listening o1 vs o2 {s['listening_o1_vs_o2'][part]}")
    for order in (1, 2):
        r = result[f"o{order}"]["recording"]
        print(f"o{order}: gain {r['gain_db']:+.2f} dB, width all {r['width']['all']}")
        for f, b in r["bands"].items():
            print(f"  {f:>5} Hz  SPL L/R {b['spl_db']}  corr {r['width'][f]}")
    for part in result["o1"]["direct"]:
        for mic in MICS:
            d1 = result["o1"]["direct"][part][mic]["dr_db"]
            d2 = result["o2"]["direct"][part][mic]["dr_db"]
            line = "  ".join(
                f"{g}: {d1[g]['take']:+.1f} -> {d2[g]['take']:+.1f}"
                f" (first s {d1[g]['first_s']:+.1f} -> {d2[g]['first_s']:+.1f})"
                for g in GROUPS_HZ
            )
            print(f"{part} {mic}: {line}")


if __name__ == "__main__":
    main()
