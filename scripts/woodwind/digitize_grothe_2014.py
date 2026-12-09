"""Digitize Grothe's thesis (T. Grothe, "Experimental investigation of bassoon acoustics", TU
Dresden 2014) for docs/woodwind/BASSOON_PLAN.md B3:

- **Fig. 5.28** (p. 126): the tuning a professional bassoonist hears on each note Bb1-D5 when
  playing without embouchure corrections (three bassoons x three bocals x two cane reeds; f0 by
  autocorrelation; I = 1200 log2(f0 / f0_nom), equal temperament at A4 = 443 Hz, Sec. 5.1), and the
  literature's sharp / flat notes ("some critical notes regarding special attendance", his ref.
  [34]): the bassoon's intonation tendency. ->
  ``data/datasheets/grothe_2014_fig5_28_intonation.csv``: note, midi, dot_c (the black dot, "the
  mean values", p. 126), bar_lo_c / bar_hi_c (the thick grey bar), whisker_lo_c / whisker_hi_c (the
  thin grey line; the caption calls both "gray errorbars" and doesn't say which statistic each is),
  literature ('sharp', 'flat' or '').
- **Fig. 2.14 (e) and (g)** (p. 33): the measured (grey, 'exp') and his computed ('num') input
  impedance modulus at the bocal's tip of a bassoon with all holes closed (Bb1) and all open (F3),
  0-2.5 kHz. -> ``data/datasheets/grothe_2014_fig2_14_impedance.csv``: panel, fingering, curve,
  f_hz, z_pa_s_m3.
- **Fig. 5.17** (p. 113): the harmonic spectra (harmonics 1-10, dB re each note's strongest,
  -24..0 dB) of the reed pressure (a) and of the sound at 1.5 m (b), five modern German bassoons
  blown by the artificial mouth at a moderate dynamic (p_m ~ 0.5 (p_m,max + p_m,min)), Bb1-D5.
  -> ``data/datasheets/grothe_2014_fig5_17_spectra.csv``: panel ('reed' / 'sound'), note, midi,
  harmonic, db. Read from the dots' grey fill: the colorbar is a shading the drawing stream doesn't
  expose, so the grey is taken as linear, black 0 dB to white -24 dB (provisional: MATLAB's 'gray'
  map flipped, as the bar looks). Rows by the note labels (one per semitone, 4.26 pt), columns by
  the harmonic labels.

- **Fig. 4.16 (a)** (p. 79): the bare reed's quasi-static flow under a rising steady pressure
  difference (no lip; the reed of Fig. 4.13, an artificial mouth's chamber): the measured flow
  ('meas', the diamonds) and Bernoulli's through the optically measured intake area ('model_s',
  the crosses, alpha 1.016), 0-10.6 kPa. His fit: S_inf 6.90 mm^2, pM 8.66 kPa, kappa 1.48 (Fig.
  4.15). The model underpredicts the flow above saturation and the reed passes flow above pM, where
  it looks shut (p. 81: no vena contracta at h < 0.3 mm, Poiseuille or lateral leaks). ->
  ``data/datasheets/grothe_2014_fig4_16_flow.csv``: series, dp_kpa, q_m3s.
- **Fig. 4.22 (a) and (c)** (p. 88): the lipped reed's quasi-static flow and the lip force along it,
  11 initial slit heights, the artificial lip at x_l = 10.75 mm, the decreasing branch only (the
  data behind Tables 4.1-4.2's regression at that lip position). ->
  ``data/datasheets/grothe_2014_fig4_22_lipped_flow.csv``: curve (1: the largest peak flow), dp_kpa,
  q_m3s, lip_n.
- **Figs. 4.12, 4.19, 4.20, 4.21** (pp. 74-86; the deep reed's ladder, docs/woodwind/
  BASSOON_DEEP_REED_PLAN.md): the slit's equivalent width against its height as it closes; the slit
  height and the assembly's shift under a static lip force at five lip places (h0 = 1.4 mm, the bare
  reed); the lipped area law (S_inf, pM, kappa) and alpha against the initial slit height; the lip
  force's fall as the pressure rises. -> ``grothe_2014_fig4_12_width.csv``,
  ``grothe_2014_fig4_19_lip_force.csv``, ``grothe_2014_fig4_20_lipped_params.csv``,
  ``grothe_2014_fig4_21_lip_force_change.csv`` (the provenance file says how each is read).

The figures are vector drawings, read from the PDF's drawing stream (PyMuPDF, ``uv sync --extra
digitize``): Fig. 5.28's x on the dotted gridlines at the natural notes named by their labels, y on
the left axis' five ticks named by their labels; Fig. 2.14's x on its tick labels' centres (500-2500
Hz), y (log10) on its 10^6 / 10^8 labels' centres.

    uv run --extra digitize python scripts/woodwind/digitize_grothe_2014.py [4.19 4.20 ...]
"""

from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "cache/woodwind/sources/oboe/experimental investigation of bassoon acoustics.pdf"
OUT = ROOT / "data/datasheets/grothe_2014_fig5_28_intonation.csv"
OUT_Z = ROOT / "data/datasheets/grothe_2014_fig2_14_impedance.csv"
OUT_S = ROOT / "data/datasheets/grothe_2014_fig5_17_spectra.csv"
OUT_Q = ROOT / "data/datasheets/grothe_2014_fig4_16_flow.csv"
OUT_L = ROOT / "data/datasheets/grothe_2014_fig4_22_lipped_flow.csv"
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def midi(name: str) -> int:
    name = name.replace("Bb", "A#")
    return 12 * (int(name[-1]) + 1) + NAMES.index(name[:-1])


def note(m: int) -> str:
    return f"{NAMES[m % 12]}{m // 12 - 1}"


def kinds(d: dict) -> tuple[str, ...]:
    return tuple(i[0] for i in d["items"])


def fig5_28(doc) -> None:
    k_page = next(i for i, p in enumerate(doc) if "Figure 5.28" in p.get_text())
    pg = doc[k_page]
    print(f"page index {k_page} (printed p. 126)")
    dr = pg.get_drawings()
    words = pg.get_text("words")
    # the axes: the frame's verticals (the left axis carries the ticks)
    ticks = sorted(
        {
            round(d["rect"].y0, 3)
            for d in dr
            if d["type"] == "s"
            and kinds(d) == ("l",)
            and d["rect"].height < 0.01
            and 3.0 < d["rect"].width < 3.4
            and d["rect"].x0 < 160
        }
    )
    x_axis = min(
        d["rect"].x0
        for d in dr
        if d["type"] == "s"
        and kinds(d) == ("l",)
        and d["rect"].height < 0.01
        and 3.0 < d["rect"].width < 3.4
    )
    labels = []
    for w in words:
        t = w[4].replace("−", "-").replace("?", "-")
        try:
            v = float(t)
        except ValueError:
            continue
        if w[2] < x_axis + 1 and w[2] > x_axis - 15:
            labels.append((0.5 * (w[1] + w[3]), v))
    pts = [(min(ticks, key=lambda y: abs(y - yc)), v) for yc, v in labels]
    y, v = np.array(pts).T
    b, a = np.polyfit(y, v, 1)
    print(f"y: ticks {v.tolist()}, residuals max {np.abs(v - (a + b * y)).max():.3f} c")
    grid = sorted(
        {
            round(d["rect"].x0, 3)
            for d in dr
            if d["type"] == "s"
            and kinds(d) == ("l",)
            and d["rect"].width < 0.01
            and (d.get("dashes") or "").startswith("[ .46829")
        }
    )
    named = []
    for w in words:
        if w[4][:1] in "ABCDEFG" and w[4][-1].isdigit() and len(w[4]) <= 3 and w[1] > ticks[-1]:
            xc = 0.5 * (w[0] + w[2])
            g = min(grid, key=lambda x: abs(x - xc))
            if abs(g - xc) < 2:
                named.append((midi(w[4]) - 34, g))
    n, x = np.array(named, float).T
    k, x0 = np.polyfit(n, x, 1)
    print(
        f"x: {len(named)} named gridlines, {k:.4f} pt a semitone, residuals max "
        f"{np.abs(x - (x0 + k * n)).max():.4f} pt"
    )

    def m_of(xc: float) -> tuple[int, float]:
        s = (xc - x0) / k
        return 34 + round(s), (s - round(s)) * k

    def cents(yy: float) -> float:
        return a + b * yy

    legend = [
        w
        for w in words
        if w[4].startswith("literature") or w[4].startswith("I") and "musician" in w[4]
    ]
    leg_y = min(w[1] for w in legend) - 8 if legend else 1e9
    leg_x = max(w[2] for w in legend) if legend else -1e9
    rows: dict[int, dict] = {}
    for d in dr:
        r = d["rect"]
        xc, yc = 0.5 * (r.x0 + r.x1), 0.5 * (r.y0 + r.y1)
        if yc > leg_y and xc < leg_x:
            continue  # the legend
        if d["type"] == "fs" and kinds(d) == ("c",) * 4 and d.get("fill") == (0.0, 0.0, 0.0):
            m, off = m_of(xc)
            if abs(off) > 0.3 or not 34 <= m <= 74:
                print(f"  dot off the grid at x {xc:.1f} ({note(m)}{off:+.2f} pt): skipped")
                continue
            rows.setdefault(m, {})
            if "dot_c" in rows[m] and abs(rows[m]["dot_c"] - cents(yc)) > 1e-3:
                sys.exit(f"{note(m)}: two dots")
            rows[m]["dot_c"] = cents(yc)
        elif (
            d["type"] == "s"
            and kinds(d) == ("l",)
            and r.width < 0.01
            and abs(d["color"][0] - 0.5) < 0.05
        ):
            m, off = m_of(r.x0)
            if abs(off) > 0.3:
                continue
            key = "bar" if (d.get("width") or 0) > 2 else "whisker"
            rows.setdefault(m, {})
            rows[m][f"{key}_lo_c"] = cents(r.y1)
            rows[m][f"{key}_hi_c"] = cents(r.y0)
        elif kinds(d) == ("l",) * 3 and d["type"] in ("s", "fs") and 8 < r.width < 9:
            m, off = m_of(xc)
            p = [it[1] for it in d["items"]]
            apex_up = min(q.y for q in p) < r.y0 + 0.5 and sum(q.y < yc for q in p) == 1
            rows.setdefault(m, {})["literature"] = "sharp" if apex_up else "flat"
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        cols = ("dot_c", "bar_lo_c", "bar_hi_c", "whisker_lo_c", "whisker_hi_c")
        w.writerow(("note", "midi") + cols + ("literature",))
        for m in sorted(rows):
            row = rows[m]
            w.writerow(
                [note(m), m]
                + [f"{row[c]:.2f}" if c in row else "" for c in cols]
                + [row.get("literature", "")]
            )
    n_dot = sum("dot_c" in r for r in rows.values())
    lit = {note(m): r["literature"] for m, r in sorted(rows.items()) if "literature" in r}
    print(f"{n_dot} dots, literature {lit}")
    print(f"-> {OUT}")


def _label_centres(words, pred) -> list[tuple[float, float, str]]:
    return [(0.5 * (w[0] + w[2]), 0.5 * (w[1] + w[3]), w[4]) for w in words if pred(w)]


def fig2_14(doc) -> None:
    """Panels (e) Bb1 and (g) F3: the axes are the white boxes at x 110.1-261.8; each panel's x from
    its five frequency labels, y from its '10' + exponent labels (10^6 at the foot, 10^8)."""
    k_page = next(i for i, p in enumerate(doc) if "Figure 2.14" in p.get_text())
    pg = doc[k_page]
    print(f"Fig. 2.14: page index {k_page} (printed p. 33)")
    dr = pg.get_drawings()
    words = pg.get_text("words")
    axes = sorted(
        (
            d["rect"]
            for d in dr
            if d["type"] == "f"
            and kinds(d) == ("re",)
            and abs(d["rect"].x0 - 110.1) < 0.5
            and 140 < d["rect"].width < 160
        ),
        key=lambda r: r.y0,
    )
    if len(axes) != 5:
        sys.exit(f"Fig. 2.14: expected 5 modulus panels, found {len(axes)}")
    rows = []
    for panel, fing, ax in (("e", "A#1", axes[2]), ("g", "F3", axes[3])):
        xl = _label_centres(
            words,
            lambda w, ax=ax: (
                w[4] in ("500", "1000", "1500", "2000", "2500")
                and ax.y1 < w[1] < ax.y1 + 8
                and ax.x0 - 10 < w[0] < ax.x1 + 10
            ),
        )
        fx = np.array([float(t) for _x, _y, t in xl])
        px = np.array([x for x, _y, _t in xl])
        kx, bx = np.polyfit(px, fx, 1)
        # the exponents: '6' / '8' right of a '10' left of the axis
        ex = _label_centres(
            words,
            lambda w, ax=ax: (
                w[4] in ("6", "8") and ax.x0 - 8 < w[0] < ax.x0 and ax.y0 - 15 < w[1] < ax.y1 + 5
            ),
        )
        tens = _label_centres(
            words,
            lambda w, ax=ax: w[4] == "10" and w[2] < ax.x0 - 2 and ax.y0 - 15 < w[1] < ax.y1 + 5,
        )
        ys = []
        for _xe, _ye, t in ex:
            y10 = min(tens, key=lambda u, ye=_ye: abs(u[1] - ye - 3))[1]  # the base's centre
            ys.append((y10, float(t)))
        (ya, ea), (yb, eb) = sorted(ys)
        ky = (ea - eb) / (ya - yb)
        print(
            f"  ({panel}) {fing}: x {kx:.3f} Hz/pt, residuals max "
            f"{np.abs(kx * px + bx - fx).max():.2f} Hz; y {ky:.4f} decades/pt "
            f"(10^{eb:g} at {yb:.1f}, 10^{ea:g} at {ya:.1f})"
        )
        for curve, grey_ in (("exp", True), ("num", False)):
            pts = []
            for d in dr:
                c = d.get("color")
                if d["type"] != "s" or c is None or len(d["items"]) < 20:
                    continue
                if (abs(c[0] - 0.8) < 0.05) != grey_ or not ax.intersects(d["rect"]):
                    continue
                for it in d["items"]:
                    if it[0] == "l":
                        pts += [(it[1].x, it[1].y), (it[2].x, it[2].y)]
            pts = sorted(set(pts))
            for x, y in pts:
                if ax.x0 - 0.01 <= x <= ax.x1 + 0.01 and ax.y0 - 0.01 <= y <= ax.y1 + 0.01:
                    rows.append((panel, fing, curve, kx * x + bx, 10 ** (eb + ky * (y - yb))))
            print(f"    {curve}: {sum(1 for r in rows if r[0] == panel and r[2] == curve)} points")
    with open(OUT_Z, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("panel", "fingering", "curve", "f_hz", "z_pa_s_m3"))
        for panel, fing, curve, fz, z in rows:
            w.writerow((panel, fing, curve, f"{fz:.2f}", f"{z:.5g}"))
    print(f"-> {OUT_Z}")


def fig5_17(doc) -> None:
    """The dots of Fig. 5.17 (a) and (b): grey fill -> dB (linear, provisional), row -> note,
    column -> harmonic."""
    k_page = next(i for i, p in enumerate(doc) if "Figure 5.17" in p.get_text())
    page = doc[k_page]
    spans = [
        (sp["text"].strip(), sp["bbox"])
        for blk in page.get_text("dict")["blocks"]
        for ln in blk.get("lines", [])
        for sp in ln["spans"]
    ]
    rows = []
    for panel, x_lo, x_hi in (("reed", 60, 300), ("sound", 300, 540)):
        notes = [
            ((b[1] + b[3]) / 2, midi(s))
            for s, b in spans
            if x_lo < b[0] < x_hi
            and 360 < b[1] < 550  # Fig. 5.16 above it on the page names the same notes
            and len(s) in (2, 3)
            and s[0] in "ABCDEFG"
            and s[-1].isdigit()
        ]
        harm = [
            ((b[0] + b[2]) / 2, int(s))
            for s, b in spans
            if x_lo < b[0] < x_hi and s.isdigit() and 545 < b[1] < 555
        ]
        if len(notes) < 10 or len(harm) != 10:
            raise RuntimeError(
                f"Fig. 5.17 {panel}: labels {len(notes)} notes, {len(harm)} harmonics"
            )
        yn, mn = np.array(notes).T
        sl, y0 = np.polyfit(mn, yn, 1)  # pt per semitone, y at midi 0
        xh, nh = np.array(harm).T
        sx, x0 = np.polyfit(nh, xh, 1)
        dots = []
        for dr in page.get_drawings():
            r = dr["rect"]
            fill = dr.get("fill")
            if fill is None or abs(r.width - 4.7) > 0.2 or kinds(dr) != ("c",) * 4:
                continue
            cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
            if x_lo < cx < x_hi and yn.min() - 4 < cy < yn.max() + 4:
                dots.append((cx, cy, fill))
        # the labels' text boxes sit a fixed fraction of a row off the dots: take it from the dots
        frac = np.array([(cy - y0) / sl for _, cy, _ in dots])
        y0 += sl * float(np.median(frac - np.round(frac)))
        for cx, cy, fill in dots:
            m = (cy - y0) / sl
            n = (cx - x0) / sx
            if abs(m - round(m)) > 0.2 or abs(n - round(n)) > 0.2:
                raise RuntimeError(f"Fig. 5.17 {panel}: a dot off the grid at {cx:.1f}, {cy:.1f}")
            rows.append(
                (panel, note(int(round(m))), int(round(m)), int(round(n)), -24.0 * float(fill[0]))
            )
    rows.sort(key=lambda r: (r[0], r[2], r[3]))
    seen = {(r[0], r[2], r[3]) for r in rows}
    if len(seen) != len(rows):
        raise RuntimeError("Fig. 5.17: two dots on one place")
    with open(OUT_S, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("panel", "note", "midi", "harmonic", "db"))
        for panel, nm, m, n, db in rows:
            w.writerow((panel, nm, m, n, f"{db:.2f}"))
    for panel in ("reed", "sound"):
        print(
            f"Fig. 5.17 {panel}: {sum(r[0] == panel for r in rows)} dots, "
            f"{len({r[2] for r in rows if r[0] == panel})} notes"
        )
    print(f"-> {OUT_S}")


def fig4_16(doc) -> None:
    """Fig. 4.16 (a), p. 79 (pdf page 89): the diamonds ('qu' paths ~7.5 x 9.8 pt, the legend's
    excluded) and the crosses (pairs of 3.9 pt lines) at their centres; x from the 0-12 kPa labels'
    centres, y from the 0 / 1 / 2 (x 1e-4 m^3/s) labels' centres, both fitted linearly."""
    page = doc[88]
    clip = pymupdf.Rect(95, 390, 270, 560)
    words = page.get_text("words", clip=clip)
    xl = [((w[0] + w[2]) / 2, float(w[4])) for w in words
          if w[4] in ("0", "2", "4", "6", "8", "10", "12") and w[1] > 535]  # fmt: skip
    yl = [((w[1] + w[3]) / 2, float(w[4])) for w in words if w[4] in ("0", "1", "2") and w[0] < 106]
    ax, bx = np.polyfit([a for a, _ in xl], [v for _, v in xl], 1)
    ay, by = np.polyfit([a for a, _ in yl], [v for _, v in yl], 1)
    legend = pymupdf.Rect(165, 398, 262, 450)
    rows = []
    for d in page.get_drawings():
        r = d["rect"]
        if not r.intersects(clip) or legend.contains(r.tl):
            continue
        kind = "".join(it[0] for it in d["items"])
        cx, cy = (r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2
        if kind == "qu" and 7 < r.width < 8 and 9 < r.height < 10.5:
            rows.append(("meas", cx, cy))
        elif kind == "l" and 3.5 < r.width < 4.3 and 3.5 < r.height < 4.3:
            rows.append(("model_s", cx, cy))
    # each cross is two lines with one centre: keep one per centre
    seen, out = set(), []
    for s, cx, cy in rows:
        key = (s, round(cx, 1), round(cy, 1))
        if key in seen:
            continue
        seen.add(key)
        out.append((s, ax * cx + bx, (ay * cy + by) * 1e-4))
    # y's zero: the "0" label's centre sits ~0.3 pt off its tick. Above 9.9 kPa the intake was
    # undetectable and taken as S = 0 (p. 80, footnote 10), so the model's crosses there are q = 0.
    zero = float(np.median([q for s, x, q in out if s == "model_s" and x > 9.9]))
    out = sorted((s, round(x, 3), round(q - zero, 8)) for s, x, q in out)
    with open(OUT_Q, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("series", "dp_kpa", "q_m3s"))
        w.writerows(out)
    for s in ("meas", "model_s"):
        print(f"Fig. 4.16 (a) {s}: {sum(r[0] == s for r in out)} points")
    print(f"-> {OUT_Q}")


def _axis(words, labels, pick, centre) -> tuple[float, float]:
    """A linear map pt -> value from the labels' centres (``pick``: which words, ``centre``: the
    word's coordinate used)."""
    pts = [(centre(w), float(w[4])) for w in words if w[4] in labels and pick(w)]
    if len(pts) < 3:
        raise RuntimeError(f"axis: {len(pts)} labels")
    a, b = np.polyfit([p for p, _ in pts], [v for _, v in pts], 1)
    res = max(abs(a * p + b - v) for p, v in pts)
    if res > 0.02 * (max(v for _, v in pts) - min(v for _, v in pts)):
        raise RuntimeError(f"axis: labels off a line by {res}")
    return float(a), float(b)


def _polylines(page, clip) -> list[list[tuple[float, float]]]:
    """The long stroked paths in clip, as vertex lists."""
    out = []
    for d in page.get_drawings():
        if d["type"] != "s" or len(d["items"]) < 6 or not clip.contains(d["rect"]):
            continue
        if any(it[0] != "l" for it in d["items"]):
            continue
        out.append(
            [(d["items"][0][1].x, d["items"][0][1].y)] + [(it[2].x, it[2].y) for it in d["items"]]
        )
    return out


def _crosses(page, clip) -> set[tuple[float, float]]:
    """The 3.3 pt crosses' centres (two lines each), rounded to 0.01 pt."""
    out = set()
    for d in page.get_drawings():
        r = d["rect"]
        if (
            len(d["items"]) == 1
            and 2.8 < r.width < 3.8
            and 2.8 < r.height < 3.8
            and clip.contains(r)
        ):
            out.add((round((r.x0 + r.x1) / 2, 2), round((r.y0 + r.y1) / 2, 2)))
    return out


def fig4_22(doc) -> None:
    """Fig. 4.22 (a) and (c), p. 88 (pdf page 98): the lipped reed's quasi-static flow q(dp) and the
    lip force Fl(dp) along it, for 11 initial slit heights, lip at x_l = 10.75 mm, the decreasing
    branch only. Each curve is a polyline through its crosses: the measured points are the vertices
    on a cross (the lines start at the origin, which is not a point). Panel (c)'s curves pair with
    panel (a)'s by their identical dp extents; Fl at each point linear in dp along (c)'s curve."""
    page = doc[97]
    clip_a = pymupdf.Rect(100, 80, 290, 262)
    clip_c = pymupdf.Rect(100, 290, 290, 470)
    wa = page.get_text("words", clip=clip_a)
    wc = page.get_text("words", clip=clip_c)
    ticks_x = tuple(str(v) for v in range(0, 13, 2))
    xa = _axis(wa, ticks_x, lambda w: w[1] > 236, lambda w: (w[0] + w[2]) / 2)
    ya = _axis(wa, tuple("012345"), lambda w: w[2] < 130.5, lambda w: (w[1] + w[3]) / 2)
    xc = _axis(wc, ticks_x, lambda w: w[1] > 436, lambda w: (w[0] + w[2]) / 2)
    yc = _axis(wc, tuple("0123456"), lambda w: w[2] < 130.5, lambda w: (w[1] + w[3]) / 2)
    pa, pc = _polylines(page, clip_a), _polylines(page, clip_c)
    ca, cc = _crosses(page, clip_a), _crosses(page, clip_c)
    if len(pa) != 11 or len(pc) != 11:
        raise RuntimeError(f"Fig. 4.22: {len(pa)} / {len(pc)} curves")

    def on_cross(poly, crosses):
        return [(x, y) for x, y in poly if (round(x, 2), round(y, 2)) in crosses]

    rows = []
    # the curves by their peak flow, largest first (the largest initial slit height)
    pa.sort(key=lambda p: min(y for _, y in p))
    for k, poly in enumerate(pa, start=1):
        xmax = max(x for x, _ in poly)
        mate = min(pc, key=lambda p: abs(max(x for x, _ in p) - xmax))
        if abs(max(x for x, _ in mate) - xmax) > 0.05:
            raise RuntimeError(f"Fig. 4.22: curve {k} has no mate in (c)")
        cpts = sorted(on_cross(mate, cc))
        dpc = np.array([xc[0] * x + xc[1] for x, _ in cpts])
        flc = np.array([yc[0] * y + yc[1] for _, y in cpts])
        for x, y in sorted(on_cross(poly, ca)):
            dp = xa[0] * x + xa[1]
            q = (ya[0] * y + ya[1]) * 1e-4
            rows.append((k, round(dp, 3), round(q, 8), round(float(np.interp(dp, dpc, flc)), 3)))
    with open(OUT_L, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("curve", "dp_kpa", "q_m3s", "lip_n"))
        w.writerows(rows)
    for k in range(1, 12):
        r = [x for x in rows if x[0] == k]
        print(
            f"Fig. 4.22 curve {k}: {len(r)} points, q max {max(x[2] for x in r) * 1e3:.3f} l/s, "
            f"Fl {r[0][3]:.2f} -> {r[-1][3]:.2f} N over {r[0][1]:.2f}-{r[-1][1]:.2f} kPa"
        )
    print(f"-> {OUT_L}")


OUT_W = ROOT / "data/datasheets/grothe_2014_fig4_12_width.csv"
OUT_F = ROOT / "data/datasheets/grothe_2014_fig4_19_lip_force.csv"
OUT_P = ROOT / "data/datasheets/grothe_2014_fig4_20_lipped_params.csv"
OUT_D = ROOT / "data/datasheets/grothe_2014_fig4_21_lip_force_change.csv"
# The lip positions' markers (Figs. 4.19-4.21's legends: x, +, o, triangle up, triangle down)
MARK_XL_MM = {"x": 7.0, "plus": 8.25, "circle": 9.5, "tri_up": 10.75, "tri_down": 12.0}


def _marker(d) -> str | None:
    """A MATLAB marker's kind from its path: 'tri_up' / 'tri_down' (three lines, one vertex
    alone on top or at the bottom), 'circle' (four curves), 'x' (a 3.3 pt diagonal; two per
    marker), 'plus' (its 4.7 pt horizontal stroke; the vertical one is skipped)."""
    r = d["rect"]
    k = "".join(it[0] for it in d["items"])
    if k == "lll" and r.width < 7:
        top = min(it[1].y for it in d["items"])
        return "tri_up" if sum(abs(it[1].y - top) < 0.2 for it in d["items"]) == 1 else "tri_down"
    if k == "cccc" and r.width < 7:
        return "circle"
    if k == "l" and 3 < r.width < 3.6 and 3 < r.height < 3.6:
        return "x"
    if k == "l" and 4.5 < r.width < 5 and r.height < 0.1:
        return "plus"
    return None


def _markers(page, clip, skip=None) -> list[tuple[str, tuple, float, float]]:
    """(kind, stroke colour, x, y) of each marker in clip, one per centre (rounded 0.01 pt)."""
    seen, out = set(), []
    for d in page.get_drawings():
        r = d["rect"]
        if not clip.contains(r) or (skip is not None and skip.intersects(r)):
            continue
        k = _marker(d)
        if k is None:
            continue
        col = tuple(round(v, 3) for v in (d.get("color") or (0, 0, 0)))
        cx, cy = round((r.x0 + r.x1) / 2, 2), round((r.y0 + r.y1) / 2, 2)
        if (k, col, cx, cy) in seen:
            continue
        seen.add((k, col, cx, cy))
        out.append((k, col, cx, cy))
    return out


def _num(s: str) -> float:
    return float(s.replace("−", "-"))


def _isnum(s: str) -> bool:
    try:
        _num(s)
    except ValueError:
        return False
    return True


def _axes(page, clip, x_below: float, y_left: float) -> tuple[tuple, tuple]:
    """The x labels (under ``x_below``) and y labels (right edge left of ``y_left``) in clip."""
    words = page.get_text("words", clip=clip)
    xs = [w for w in words if _isnum(w[4]) and w[1] > x_below]
    ys = [w for w in words if _isnum(w[4]) and w[2] < y_left and w[1] < x_below]
    out = []
    for ws, cen in ((xs, lambda w: (w[0] + w[2]) / 2), (ys, lambda w: (w[1] + w[3]) / 2)):
        p = [(cen(w), _num(w[4])) for w in ws]
        if len(p) < 3:
            raise RuntimeError(f"axis: {len(p)} labels in {clip}")
        a, b = np.polyfit([u for u, _ in p], [v for _, v in p], 1)
        span = max(v for _, v in p) - min(v for _, v in p)
        if max(abs(a * u + b - v) for u, v in p) > 0.02 * span:
            raise RuntimeError(f"axis labels off a line in {clip}")
        out.append((float(a), float(b)))
    return out[0], out[1]


def fig4_12(doc) -> None:
    """Fig. 4.12, p. 74 (pdf page 84): the hypothetical reed width w = (3/2) S_in / h against the
    measured slit height h, 12 runs (the reed closing under pressure; the runs aren't told apart:
    one marker, one colour)."""
    page = doc[83]
    clip = pymupdf.Rect(140, 140, 480, 275)
    ax, ay = _axes(page, clip, 253, 161)
    rows = sorted(
        (round(ax[0] * x + ax[1], 4), round(ay[0] * y + ay[1], 3))
        for k, _c, x, y in _markers(page, pymupdf.Rect(161, 150, 475, 255))
        if k == "circle"
    )
    with open(OUT_W, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("h_mm", "wbar_mm"))
        w.writerows(rows)
    print(f"Fig. 4.12: {len(rows)} points -> {OUT_W}")


def fig4_19(doc) -> None:
    """Fig. 4.19 (a), (b), p. 83 (pdf page 93): the reed's centre-line shift s and initial slit
    height h_inf against a static lip force at five lip positions (the markers), and in (a) the
    five straight lines drawn through s (series 'line': their two ends). The legend in (a)
    excluded."""
    page = doc[92]
    rows = []
    for panel, clip, y_left in (
        ("s", pymupdf.Rect(90, 285, 250, 440), 115),
        ("h", pymupdf.Rect(300, 285, 460, 440), 323),
    ):
        ax, ay = _axes(page, clip, 427, y_left)
        plot = pymupdf.Rect(y_left, clip.y0, clip.x1, 428)
        for k, _c, x, y in _markers(page, plot, pymupdf.Rect(169, 300, 243, 352)):
            rows.append(
                (panel, "meas", MARK_XL_MM[k], round(ax[0] * x + ax[1], 3),
                 round(ay[0] * y + ay[1], 4))
            )  # fmt: skip
        if panel == "s":
            lines = [
                d for d in page.get_drawings()
                if d["type"] == "s" and len(d["items"]) >= 6 and plot.contains(d["rect"])
            ]  # fmt: skip
            # the lines run to the panel's foot (s = 2 mm): the softest (7 mm) is the narrowest
            lines.sort(key=lambda d: d["rect"].width)
            for xl, d in zip(sorted(MARK_XL_MM.values()), lines, strict=True):
                for p in (d["items"][0][1], d["items"][-1][2]):
                    rows.append(
                        (panel, "line", xl, round(ax[0] * p.x + ax[1], 3),
                         round(ay[0] * p.y + ay[1], 4))
                    )  # fmt: skip
    rows.sort()
    with open(OUT_F, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("panel", "series", "x_l_mm", "f_n", "value_mm"))
        w.writerows(rows)
    for panel in ("s", "h"):
        for xl in MARK_XL_MM.values():
            r = [x for x in rows if x[0] == panel and x[1] == "meas" and x[2] == xl]
            f_max = max(x[3] for x in r)
            print(f"Fig. 4.19 {panel} x_l {xl:5.2f}: {len(r)} points, F to {f_max:.2f} N")
    print(f"-> {OUT_F}")


def fig4_20(doc) -> None:
    """Fig. 4.20 (a)-(d), p. 84 (pdf page 94): Fig. 4.15's law (S_inf, pM, kappa) and the flow
    parameter alpha fitted to each quasi-static run against its initial slit height h_inf, five
    lip positions (markers), the rising (red) and falling (green) pressure branches. The legend's
    markers are black and skipped."""
    page = doc[93]
    rows = []
    for name, clip, y_left in (
        ("s_inf_mm2", pymupdf.Rect(110, 215, 290, 370), 141),
        ("pm_kpa", pymupdf.Rect(318, 215, 495, 370), 349),
        ("kappa", pymupdf.Rect(110, 415, 290, 570), 141),
        ("alpha", pymupdf.Rect(318, 415, 495, 570), 349),
    ):
        ax, ay = _axes(page, clip, clip.y1 - 16, y_left)
        plot = pymupdf.Rect(y_left, clip.y0, clip.x1, clip.y1 - 14)
        for k, c, x, y in _markers(page, plot):
            branch = {(1.0, 0.0, 0.0): "incr", (0.0, 1.0, 0.0): "decr"}.get(c)
            if branch is None:
                continue
            rows.append(
                (name, MARK_XL_MM[k], branch, round(ax[0] * x + ax[1], 4),
                 round(ay[0] * y + ay[1], 4))
            )  # fmt: skip
    rows.sort()
    with open(OUT_P, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("param", "x_l_mm", "branch", "h_inf_mm", "value"))
        w.writerows(rows)
    for name in ("s_inf_mm2", "pm_kpa", "kappa", "alpha"):
        print(f"Fig. 4.20 {name}: {sum(r[0] == name for r in rows)} points")
    print(f"-> {OUT_P}")


def fig4_21(doc) -> None:
    """Fig. 4.21, p. 86 (pdf page 96): the lip force's change as the pressure rises with the lip
    held in place, five lip positions (markers), the initial slit height as the marker's colour
    (a colour bar 0.2-1.4 mm: copper-like, h_inf_est read from the green channel as 0.2 + 1.2 g /
    0.8, provisional: the map's end colours read from the markers, not from the bar). The
    legend (black markers at x ~255 pt) skipped."""
    page = doc[95]
    clip = pymupdf.Rect(220, 240, 385, 400)
    ax, ay = _axes(page, clip, 384, 245)
    rows = []
    legend = pymupdf.Rect(252, 320, 270, 382)
    for k, c, x, y in _markers(page, pymupdf.Rect(245, 245, 385, 384), legend):
        h_est = 0.2 + 1.2 * min(c[1] / 0.8, 1.0)
        rgb = " ".join(f"{v:.3f}" for v in c)
        rows.append(
            (MARK_XL_MM[k], rgb, round(h_est, 2), round(ax[0] * x + ax[1], 3),
             round(ay[0] * y + ay[1], 4))
        )  # fmt: skip
    rows.sort()
    with open(OUT_D, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("x_l_mm", "rgb", "h_inf_est_mm", "dp_kpa", "dfl_n"))
        w.writerows(rows)
    print(f"Fig. 4.21: {len(rows)} points -> {OUT_D}")


def main() -> None:
    print("sha256", hashlib.sha256(PDF.read_bytes()).hexdigest())
    doc = pymupdf.open(PDF)
    figs = sys.argv[1:] or ["5.28", "2.14", "5.17", "4.16", "4.22", "4.12", "4.19", "4.20", "4.21"]
    run = {"5.28": fig5_28, "2.14": fig2_14, "5.17": fig5_17, "4.16": fig4_16, "4.22": fig4_22,
           "4.12": fig4_12, "4.19": fig4_19, "4.20": fig4_20, "4.21": fig4_21}  # fmt: skip
    for k in figs:
        run[k](doc)


if __name__ == "__main__":
    main()
