"""The listening set of docs/fable/TUBA_TOP_FABLE.md: held notes today and on the candidate lip,
TinySOL's tubist's same notes beside them, every file at -20 LUFS (48 kHz, dry).

    .venv/Scripts/python.exe scripts/brass/fable_tuba_listen.py [--notes F3 A#2] [--workers 8]

Per note:

    <note>_today.wav         T3's lip at T3's tension and the provisional mf breath
                             (``tuba_lab.breath_mf_pa``): the take the handoff describes
    <note>_fable_<dyn>.wav   the candidate lip (``fable_tuba_lip.lip_for``, on its own slide) at
                             its picked tension and
                             the breath that plays the players' pp / mf / ff sound power
                             (``fable_tuba_table.py pick``)
    <note>_tinysol_<dyn>.wav TinySOL's tubist's whole note (its start and end included)

Ours are heard at T4's listening point (the sound power as one signal, ``tuba_radiation``'s
"power"), with the bore's steepening on, 3 s a note. Every file has the same loudness, so the
set shows the tone and not the level: the levels are in ``listen.json`` (ours as sound power).

-> reports/brass/tuba2/fable/listen/
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

import fable_tuba_lip as fl  # noqa: E402
import tuba_notes as tn  # noqa: E402

from tutti.brass import lip_soft as ls  # noqa: E402
from tutti.brass import tuba  # noqa: E402
from tutti.brass import tuba_lab as lab  # noqa: E402
from tutti.brass import tuba_radiation as tr  # noqa: E402

OUT = fl.FABLE / "listen"
POINT = "power"
SECONDS = 3.0
DYNS = ("pp", "mf", "ff")


def flat(name: str) -> str:
    """A file's note name: flats for the sharps (A#2 -> Bb2), as the user reads them."""
    return {"A#": "Bb", "D#": "Eb", "G#": "Ab", "C#": "Db", "F#": "Gb"}.get(
        name[:-1], name[:-1]
    ) + name[-1]


def write(take: str, x: np.ndarray, fs: float) -> dict:
    """``x`` at 48 kHz and -20 LUFS, dry, with 20 ms fades."""
    import soundfile as sf
    from scipy import signal

    from tutti.core import common

    x = signal.resample_poly(np.asarray(x, float), int(common.FS), int(fs))
    x = signal.sosfilt(signal.butter(2, 20 / (common.FS / 2), "highpass", output="sos"), x)
    fade = int(0.02 * common.FS)
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    y = x * common.loudness_gain(x)
    info = {"take": take, "seconds": round(y.size / common.FS, 2)}
    peak = float(np.max(np.abs(y)))
    if peak > 0.99:
        y = y * (0.99 / peak)
        info["lowered_db"] = round(20 * np.log10(0.99 / peak), 1)
    OUT.mkdir(parents=True, exist_ok=True)
    sf.write(OUT / f"{take}.wav", y.astype(np.float32), common.FS, subtype="FLOAT")
    return info


def _ours(args):
    take, name, lip_name, ratio, breath_x = args
    tube, horn, rad = tn.played(fl.slide_of(lip_name))
    m = tuba.midi_of(name)
    r = lab.held(m, ratio, breath_x * lab.breath_mf_pa(m), seconds=SECONDS, geo=tube,
                 lip=fl.lip_of(lip_name, m, ratio), radiation=rad, nl=1.0, keep=True)  # fmt: skip
    rp = replace(rad, point=POINT)
    tr.prepare(horn, rp)
    from tutti.brass.brass import FS_SIM

    info = write(take, tr.heard(horn, r["out"], rp), FS_SIM)
    info.update({
        "lip": lip_name, "ratio": ratio, "mouth_pa": r["mouth_pa"], "speaks": r.get("speaks"),
        "cents": r.get("cents"), "steady": bool(ls.steady(r)) if r.get("speaks") else False,
        "closed": r.get("closed"), "sound_power_db": round(r["rad_db"] + fl.POWER_DB, 1),
        "bands_db": r.get("bands_db"), "h_db": r.get("rad_h_db"),
    })  # fmt: skip
    return info


def main() -> None:
    import soundfile as sf

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--notes", nargs="+", default=["F3", "A#2"])
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    t3 = json.loads((tn.OUT / "table_tuba_slide.json").read_text(encoding="utf-8"))
    picks = json.loads((fl.FABLE / "picks_fable.json").read_text(encoding="utf-8"))["notes"]
    for lip_name in fl.NAMES:  # the bell's load and the point fitted once before the pool
        _tube, horn, rad = tn.played(fl.slide_of(lip_name))
        tr.prepare(horn, replace(rad, point=POINT))
    jobs, infos = [], []
    for name in a.notes:
        jobs.append((f"{flat(name)}_today", name, "tuba", t3["notes"][name]["ratio"], 1.0))
        p = picks[name]
        for dyn in DYNS:
            if p.get("ratio") and p["at"].get(dyn):
                jobs.append((f"{flat(name)}_fable_{dyn}", name, "fable", p["ratio"],
                             p["at"][dyn]["breath"]))  # fmt: skip
        for dyn in DYNS:
            path = lab.tinysol_files(dyn).get(tuba.midi_of(name))
            if path is None:
                continue
            x, fs = sf.read(path)
            x = x.mean(axis=1) if x.ndim > 1 else x
            info = write(f"{flat(name)}_tinysol_{dyn}", x, fs)
            info["source"] = f"TinySOL, {path.name}"
            infos.append(info)
    with ProcessPoolExecutor(min(a.workers, len(jobs))) as ex:
        infos += list(ex.map(_ours, jobs))
    for i in sorted(infos, key=lambda i: i["take"]):
        print({k: v for k, v in i.items() if k not in ("h_db",)})
    (OUT / "listen.json").write_text(
        json.dumps({"point": POINT, "lufs": -20, "takes": sorted(infos, key=lambda i: i["take"])},
                   indent=1), encoding="utf-8", newline="\n")  # fmt: skip
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
