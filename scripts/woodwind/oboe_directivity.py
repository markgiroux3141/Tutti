"""The oboe heard from every side against TU Berlin's, by the clarinet's method
(docs/rooms/SECOND_ORDER_PLAN.md SO2b; ``clarinet_directivity.py``, whose functions this uses).

Ours: the project's oboe (the deep reed with its per-note player, the tube ``dn-e1`` and the maps
``n7``: ``oboe_shell_phrase.py``) plays every note of its range that has a line alone, tongued,
held 1.2 s, at its soft and loud ends (the dynamics 0.1 and 0.95 of its ``levels_`` phrases) as
TU Berlin's pp and ff. The take is ``oboe_shell_live.take`` unchanged: ``shell_rust.simulate`` is
wrapped to ask for the holes' and the bell's flows as well (``sources=True``), so the player and
the sound are the adopted ones. From the flows, as for the clarinet:

- ``line``, ``o1``, ``o2``, ``ls2``, ``ls4``: the model's own far field and its cuts about the
  bore's middle (``clarinet_directivity.patterns``; the radiating points
  ``directions.sources(bore, bassoon_reed)``, the constants the oboe's take radiates with);
- ``B2``, ``B2pw``: option B (SO2b), the holes about their mean place and the oboe's own bell at
  its mouth through its BEM pattern (``directions.bell_source``: ``tutti.brass.bell`` on the
  bore's last 0.30 m, cut where the bell's flare passes r 9 mm, a 4 mm wall: the cut and the wall
  provisional, model knowledge), their far field summed / their powers added
  (``clarinet_directivity.built_patterns``).

Against TU Berlin's Oboe_modern third octaves (order 4), the hold ``WIND_KINDS["oboe"]``.

    uv run python scripts/woodwind/oboe_directivity.py [--jobs N] [--notes N]
    uv run python scripts/woodwind/oboe_directivity.py --report

Writes reports/woodwind/oboe/directivity/so2b.json. ~40 x real time a take: 54 takes ~50 min
of one core (check the machine's load first).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "woodwind"))
sys.path.insert(0, str(ROOT / "scripts" / "strings"))

import clarinet_directivity as cd  # noqa: E402

OUT = ROOT / "reports" / "woodwind" / "oboe" / "directivity"
DYNS = {"pp": 0.1, "ff": 0.95}  # the oboe's line: soft and loud ends (its levels_ phrases)
NOTE_S = 1.2
VARIANTS = ("line", "o1", "o2", "ls2", "ls4", "B2", "B2pw")


def _bore():
    import oboe_shell_phrase as osph
    import oboe_shell_play as osp

    return osp.geo_of(osph.TUBE).bore()


def rooms_of(bore) -> dict:
    """The oboe's two room sources (``directions.holes_source``, ``bell_source``)."""
    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind import directions as dr

    return {"holes": dr.holes_source(bore, br), "bell": dr.bell_source(bore, br, workers=3)}


def flows(note: str, dyn: float) -> tuple[np.ndarray, np.ndarray, dict]:
    """The note's take on the oboe's player, its holes' and bell's flows (FS_SIM)."""
    import oboe_shell_phrase as osph

    from tutti.woodwind.depth import shell_rust

    got = {}
    plain = shell_rust.simulate

    def with_sources(*a, **k):
        out = plain(*a, **k, sources=True)
        got.update(out)
        return out

    shell_rust.simulate = with_sources
    try:
        ln = osph.line(note, osph.MAP)
        if not ln:
            raise ValueError(f"{note}: no line in {osph.MAP}")
        lines, top = {note: ln}, {note: osph.tops(note, osph.MAP)}
        items = [(note, NOTE_S, dyn, "t")]
        sp = osph.spec(
            f"dir_{note}", items, osph.TUBE, lines, 0, osph.MOVE_S, top,
            osph.practice_of(osph.TUBE) if osph.PRACTISED else None,
        )  # fmt: skip
        r = osph.take(sp)
    finally:
        shell_rust.simulate = plain
    judged = osph.judge(r, items)[0]
    return np.asarray(got["hole_flows"], float), np.asarray(got["bell_flow"], float), judged


def _job(args: tuple) -> dict:
    note, dyn_name, dyn, rooms, src, centers = args
    from tutti.woodwind import directions as dr

    t0 = time.time()
    try:
        holes, bell, judged = flows(note, dyn)
    except ValueError as exc:
        return {"note": note, "dyn": dyn_name, "error": str(exc)}
    mu, wl = np.polynomial.legendre.leggauss(cd.RINGS)
    sig, ck = cd.patterns(holes, bell, src, mu, wl)
    pw = cd.band_power(sig, src["dt"], centers)
    bp2, ab = cd.built_patterns(
        dr.room_channels(rooms, holes, bell), rooms, src, mu, centers, dr.abeam(src, holes, bell)
    )
    dt = src["dt"]
    i0, i1 = int(cd.WIN[0] / dt), int(cd.WIN[1] / dt)
    groups = np.stack(
        [
            cd.band_power(holes[i0:i1].T, dt, centers).sum(axis=0),
            cd.band_power(bell[i0:i1], dt, centers),
        ]
    )
    return {
        "note": note, "dyn": dyn_name, "pw": np.concatenate([pw, bp2]), "abeam": ab,
        "groups": groups, "judged": judged, "checks": ck, "seconds": time.time() - t0,
    }  # fmt: skip


def main() -> None:
    import violin_directivity as vd

    from tutti.strings import directivity_kinds as dk
    from tutti.woodwind import bassoon_reed as br
    from tutti.woodwind import directions as dr
    from tutti.woodwind import oboe as ob

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--notes", type=int, default=0, help="every n-th note only (0: all)")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", type=Path, default=OUT / "so2b.json")
    ap.add_argument("--report", action="store_true", help="print the tables of --out and stop")
    a = ap.parse_args()
    if a.report:
        result = json.loads(a.out.read_text(encoding="utf-8"))
        cd.report(result)
        cd.summary(result)
        return

    bore = _bore()
    src = dr.sources(bore, br)
    rooms = rooms_of(bore)
    kind = dk.WIND_KINDS["oboe"]
    axis_room = kind.hold()[:, 0]
    dirs = vd.sphere(2000)
    mu_dirs = dirs @ axis_room
    theta = np.arccos(np.clip(dirs[:, 2], -1, 1))
    phi = np.arctan2(dirs[:, 1], dirs[:, 0])
    ylm = vd._ylm_matrix(theta, phi)
    mu, _wl = np.polynomial.legendre.leggauss(cd.RINGS)
    names = [ob.name_of(m) for m in ob.NOTES]
    names = names[:: a.notes] if a.notes else names
    centers = cd.third_octaves()
    jobs = [(nm, dn, dv, rooms, src, centers) for dn, dv in DYNS.items() for nm in names]
    t0 = time.time()
    with ProcessPoolExecutor(a.jobs) as ex:
        rows = list(ex.map(_job, jobs))
    print(f"{len(rows)} takes in {time.time() - t0:.0f} s", flush=True)

    result = {
        "hold": kind.hold_source,
        "rooms": {k: rooms[k]["centre_m"] for k in dr.ROOM_SOURCES},
        "bell_kept_energy": rooms["bell"]["kept_energy"],
        "window_s": cd.WIN,
        "variants": VARIANTS,
        "dyn": {},
    }
    for dyn in DYNS:
        tub = vd.tub_load(f"ThirdOctaves/{kind.tub}_modern_et_{dyn}.mat")
        centers_all = np.asarray(tub.bands.center_frequencies, dtype=float)
        jb = [j for j, fc in enumerate(centers_all) if cd.BANDS[0] <= fc <= cd.BANDS[1]]
        assert np.allclose(centers_all[jb], centers, rtol=1e-6)
        mine = [r for r in rows if r["dyn"] == dyn and "error" not in r]
        acc = sum(r["pw"] for r in mine)
        groups = sum(r["groups"] for r in mine)
        abeam = sum(r["abeam"] for r in mine)
        out_rows = []
        for b, fc in enumerate(centers):
            p_tub = np.abs(ylm @ tub.pnm[:, jb[b]]) ** 2
            sym = cd.ring_average(p_tub, mu_dirs)
            row = {
                "hz": float(fc),
                "bell_share": float(groups[1, b] / groups[:, b].sum()),
                "abeam_two_vs_today_db": float(10 * np.log10(abeam[0, b] / abeam[1, b])),
                "tub": cd.stats(p_tub, axis_room, dirs),
                "ceiling_r": float(np.corrcoef(10 * np.log10(sym), 10 * np.log10(p_tub))[0, 1]),
            }
            for v, name in enumerate(VARIANTS):
                pv = np.interp(mu_dirs, mu, acc[v, :, b])
                st = cd.stats(pv, axis_room, dirs)
                st["r"] = float(np.corrcoef(10 * np.log10(pv), 10 * np.log10(p_tub))[0, 1])
                st["r_sym"] = float(np.corrcoef(10 * np.log10(pv), 10 * np.log10(sym))[0, 1])
                row[name] = st
            out_rows.append(row)
        result["dyn"][dyn] = {
            "bands": out_rows,
            "notes": [
                {"note": r["note"], **({"error": r["error"]} if "error" in r else r["judged"])}
                for r in rows
                if r["dyn"] == dyn
            ],
            "checks": [{"note": r["note"], **r["checks"]} for r in mine],
        }
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {a.out}")
    cd.report(result)
    cd.summary(result)


if __name__ == "__main__":
    main()
