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

    uv run python scripts/woodwind/bassoon_passive_path.py holes D3 C2 G3
    uv run python scripts/woodwind/bassoon_passive_path.py openings D3 C2 G3      # ~20 s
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


def drive(note: str, hole_scale: dict[int, float] | None = None) -> dict:
    """The pulse-driven tube, the openings' flows kept: per opening the radiated (Pa at 1 m) over
    the mouthpiece pressure, on f (20 Hz-5 kHz). ``hole_scale``: a hole's radius x (a probe)."""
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
    out = br.simulate(bore, ctl, reed, drive_flow_m3s=q, sources=True)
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=("holes", "openings"))
    ap.add_argument("notes", nargs="*", default=["D3", "C2", "G3"])
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument(
        "--hole-scale",
        default=None,
        help="openings: a probe, holes' radii x, e.g. '{\"8\": 0.7}' (nothing default)",
    )
    a = ap.parse_args()
    if a.cmd == "holes":
        holes(a.notes)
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
