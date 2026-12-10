"""Today's reeds against the human references, band by band (B-191).

The soft seal's listening clips (`soft_seal/listen/<note>/`: the bare deep reed and the seal
d150_f0.3, pp / ff, abeam radiated, -20 LUFS) and the TinySOL clips heard beside them, measured
on the sustain's partials per band re the partials under 500 Hz (`bassoon_sphere.bands`), against
the human sound power of TU Berlin's anechoic sphere (B-190, `sphere/sphere.json`).

    uv run python scripts/woodwind/bassoon_seal_vs_sphere.py
    uv run python scripts/woodwind/bassoon_seal_vs_sphere.py --listen listen_film \
        --clips bare=ours_bare film1=ours_seal_film1 film1_nosq=ours_seal_film1_nosq \
        --out film_vs_sphere.json
"""

import argparse
import json
from pathlib import Path

import bassoon_sphere as bs
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
BASSOON = ROOT / "reports/woodwind/bassoon"
CLIPS = ("bare=ours_bare", "seal=ours_seal_d150_f0.3")


def clip_bands(path: Path, note: str) -> dict:
    """The sustain (0.4 s to the end - 0.1 s), partials per band re < 500 Hz."""
    x, fs = sf.read(path)
    if x.ndim > 1:
        x = x.mean(axis=1)
    x = x[int(0.4 * fs) : x.size - int(0.1 * fs)]
    sp = bs.spectrum(x[:, None])[:, 0]
    f = np.fft.rfftfreq(x.size, 1 / fs)
    return bs.bands(f, sp, bs.find_f0(f, sp, bs.f_nom(note)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--listen", default="listen", help="the folder under soft_seal/")
    ap.add_argument("--clips", nargs="+", default=list(CLIPS), help="name=file tag")
    ap.add_argument("--out", default="seal_vs_sphere.json", help="under sphere/")
    a = ap.parse_args()
    listen = BASSOON / "soft_seal" / a.listen
    clips = dict(c.split("=", 1) for c in a.clips) | {"TinySOL": "TinySOL"}
    rows = json.loads((BASSOON / "sphere/sphere.json").read_text(encoding="utf-8"))["rows"]
    human = {(r["note"], r["dyn"]): r["sphere"]["power"] for r in rows}
    out = []
    print(f"{'':30}" + "".join(f"{n:>8}" for n in bs.NAMES))
    for note in ("C2", "E2", "G2", "C3", "D3"):
        for dyn in ("pp", "ff"):
            h = human[(note, dyn)]
            got = {}
            for name, tag in clips.items():
                p = next((listen / note).glob(f"*_{tag}_{dyn}.wav"), None)
                if p is not None:
                    got[name] = clip_bands(p, note)
            row = {"note": note, "dyn": dyn}
            for name, b in got.items():
                row[f"{name}-sphere"] = {n: round(b[n]["db"] - h[n]["db"], 1) for n in bs.NAMES}
            for name in (k for k in clips if k != "TinySOL"):
                if name in got and "TinySOL" in got:
                    t = got["TinySOL"]
                    row[f"{name}-TinySOL"] = {
                        n: round(got[name][n]["db"] - t[n]["db"], 1) for n in bs.NAMES
                    }
            out.append(row)
            for k, v in row.items():
                if isinstance(v, dict):
                    print(f"{note:3} {dyn} {k:22}" + "".join(f"{v[n]:+8.1f}" for n in bs.NAMES))
        print()
    path = BASSOON / "sphere" / a.out
    path.write_text(json.dumps({"rows": out}, indent=1), encoding="utf-8", newline="\n")
    print(path)


if __name__ == "__main__":
    main()
