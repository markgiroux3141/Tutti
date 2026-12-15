"""Tables from ``bow_study.py``'s runs (reports/strings/bowing/).

uv run python scripts/strings/bow_study_report.py scan cello
uv run python scripts/strings/bow_study_report.py soft cello
uv run python scripts/strings/bow_study_report.py loud cello
"""

# ruff: noqa: E501 (the tables' format strings)
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bow_study as bs  # noqa: E402

NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def name(midi: int) -> str:
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def load(study: str, inst: str) -> list[dict]:
    return json.loads((bs.OUT / study / f"{inst}.json").read_text(encoding="utf-8"))


def fault(r: dict) -> str:
    """What is wrong with a row, in one word ('' clean)."""
    if r["motion"] == "silent":
        return "silent"
    if r["h1_string"] <= 0.3:
        return "octave"
    if r["motion"] == "multiple":
        return "multiple"
    if r["motion"] == "raucous":
        return "raucous"
    if r["off_sound"] >= 0.02:
        return "rough"
    if abs(r["cents"]) >= 25:
        return "flat" if r["cents"] < 0 else "sharp"
    return ""


def scan(inst: str) -> None:
    rows = load("scan", inst)
    om = bs.open_midi(inst)
    by = defaultdict(list)
    for r in rows:
        by[(r["string"], r["midi"], r["vel"])].append(r)
    print(f"{inst}: {len(rows)} takes; a note is at fault when 2 of its 3 seeds are")
    for vel in (0.2, 0.5, 0.8):
        print(f"\n-- vel {vel}")
        for s in range(4):
            bad, line = 0, []
            for d in range(20):
                rs = by[(s, om[s] + d, vel)]
                fs = [fault(r) for r in rs]
                nb = sum(1 for f in fs if f)
                if nb >= 2:
                    bad += 1
                    worst = max(set(f for f in fs if f), key=fs.count)
                    off = np.median([r["off_sound"] for r in rs])
                    line.append(f"{name(om[s] + d)} {worst} ({100 * off:.1f} %)")
            off = np.median(
                [
                    r["off_sound"]
                    for (ss, _m, v), rs in by.items()
                    if ss == s and v == vel
                    for r in rs
                ]
            )
            frc = [
                r["force_n"] for (ss, _m, v), rs in by.items() if ss == s and v == vel for r in rs
            ]
            print(
                f"  string {s} ({name(om[s])}): {20 - bad} of 20 play; between the harmonics "
                f"{100 * off:.2f} %; force {min(frc):.2f}-{max(frc):.2f} N; at fault: "
                + (", ".join(line) or "none")
            )


def _key(r: dict) -> tuple:
    return (r["string"], r["midi"], r["speed_x"], r["place_x"], r["force_x"], r["share"])


def ends(study: str, inst: str) -> None:
    rows = load(study, inst)
    soft = study == "soft"
    notes = sorted({(r["string"], r["midi"]) for r in rows})
    shares = sorted({r["share"] for r in rows}, reverse=True)
    idx = {_key(r): r for r in rows}
    print(
        f"{inst} {study}: {len(rows)} takes; clean = bs.clean (Helmholtz, < 2 % between the harmonics, in tune)"
    )
    gains = defaultdict(list)
    for s, m in notes:
        base = idx[(s, m, 1.0, 1.0, 1.0, 1.0)]
        print(
            f"\n{name(m)} on string {s}: the player's {'pp' if soft else 'ff'} {base['level_db']:.1f} dB, "
            f"{base['speed_m_s']:.3f} m/s, {base['force_n']:.3f} N, {1000 * base['x_m']:.0f} mm, "
            f"{'clean' if bs.clean(base) else fault(base)}"
        )
        for sh in shares:
            ok = [
                r
                for r in rows
                if (r["string"], r["midi"], r["share"]) == (s, m, sh) and bs.clean(r)
            ]
            allr = [r for r in rows if (r["string"], r["midi"], r["share"]) == (s, m, sh)]
            if not ok:
                print(f"   share {sh}: none clean of {len(allr)}")
                continue
            best = (min if soft else max)(ok, key=lambda r: r["level_db"])
            gains[sh].append(best["level_db"] - base["level_db"])
            print(
                f"   share {sh}: {len(ok)} of {len(allr)} clean; the {'softest' if soft else 'loudest'} "
                f"{best['level_db']:.1f} dB ({best['level_db'] - base['level_db']:+.1f}) at speed x "
                f"{best['speed_x']}, place x {best['place_x']}, force x {best['force_x']} "
                f"({best['speed_m_s']:.3f} m/s, {best['force_n']:.3f} N, {1000 * best['x_m']:.0f} mm; "
                f"{100 * best['off_sound']:.2f} % between, above 2 kHz {best['hi_db']:.1f} dB)"
            )
    print(
        "\nthe end's reach re the player's, median over the notes (dB): "
        + ", ".join(f"share {sh} {np.median(g):+.1f}" for sh, g in gains.items())
    )
    # the same bowing, the ribbon's share alone
    print("\nthe tilt alone (same speed, place, force), share vs the whole ribbon:")
    for sh in shares[1:]:
        d_off, d_hi, d_lv, flat_ok, tilt_ok, both = [], [], [], 0, 0, 0
        for r in rows:
            if r["share"] != sh:
                continue
            f = idx[_key(r)[:-1] + (1.0,)]
            cf, ct = bs.clean(f), bs.clean(r)
            flat_ok += cf and not ct
            tilt_ok += ct and not cf
            if cf and ct:
                both += 1
                d_off.append(10 * np.log10((r["off_sound"] + 1e-6) / (f["off_sound"] + 1e-6)))
                d_hi.append(r["hi_db"] - f["hi_db"])
                d_lv.append(r["level_db"] - f["level_db"])
        print(
            f"   share {sh}: clean in both {both}, only flat {flat_ok}, only tilted {tilt_ok}; where both: "
            f"between the harmonics {np.median(d_off):+.1f} dB, above 2 kHz {np.median(d_hi):+.1f} dB, "
            f"level {np.median(d_lv):+.2f} dB"
        )
    # the lowest (soft) force that plays per speed and place
    print(f"\nclean takes by force factor (of {len(notes)} notes x speeds x places), per share:")
    fxs = sorted({r["force_x"] for r in rows})
    for sh in shares:
        cnt = [
            sum(1 for r in rows if r["share"] == sh and r["force_x"] == fx and bs.clean(r))
            for fx in fxs
        ]
        tot = sum(1 for r in rows if r["share"] == sh and r["force_x"] == fxs[0])
        print(
            f"   share {sh}: "
            + ", ".join(f"x{fx} {c}/{tot}" for fx, c in zip(fxs, cnt, strict=True))
        )
    print("\nfaults by kind, per share:")
    for sh in shares:
        c = defaultdict(int)
        for r in rows:
            if r["share"] == sh:
                c[fault(r) or "clean"] += 1
        print(f"   share {sh}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))


def main() -> None:
    study, inst = sys.argv[1], sys.argv[2]
    if study == "scan":
        scan(inst)
    else:
        ends(study, inst)


if __name__ == "__main__":
    main()
