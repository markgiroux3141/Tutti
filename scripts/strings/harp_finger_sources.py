"""The harpist's fingers and thumb, each its own pluck: the sources
(docs/strings/HARP_FINGERS_HANDOFF.md F0).

**Measured, the forefinger (2) against the ring finger (4, "annular")**, ten harpists plucking
string 30 of a Camac Atlantide in chords and arpeggios, mezzo-forte, the right hand:

- Chadefaux, Le Carrou, Fabre & Daudet, JASA 131(1), 844-855 (2012): Table II the sticking phase
  (ms), Table III the slipping phase (ms), Table IV the string's largest angular deviation (the
  finger's turn, deg), Table VI the release's polarization angle from the strings' plane (deg);
  per harpist and context the mean and a 95 % CI (Tables II, IV and VI as transcribed in
  ``scripts/strings/harp_drift_sources.py``). The text: the turn "44 vs 45 on average" (no
  difference), the polarization "slightly higher when the string is released by a forefinger
  than by an annular finger"; Fig. 8, the release's displacement and speed: "the behavior of the
  string plucked by the annular finger is usually close to the values for the forefinger".
- Chadefaux, Le Carrou, Vitrani, Billout & Quartier, JASA 133(4), 2444-2455 (2013), Table V:
  the plucking model fitted per harpist and context (Arp-Ann, Arp-For, Ch-Ann, Ch-For): the
  pulp's stiffness k_f^a and damping c_f^a, c_f^b, the force at the slip F_max, the friction mu,
  the slide delta_s. The text: "the maximum force applied by the finger to the string appears to
  be higher while plucking with the annular than the forefinger ... a compensation of the weaker
  control possible with the annular due to morphological reason".

Each comparison is paired (one harpist, one context, both fingers); the summary is the median
over pairs of the ring finger's ratio to the forefinger's (or its difference, for angles), with
how many pairs went each way.

**The thumb and the middle finger: no harp measurement of their own.** Chadefaux 2012 Sec.
IV.A.4 measured the thumb, forefinger and ring finger's plucking positions within 1 % of the
length and pooled them; the thesis's protocol (Annexe, 2010) recorded the fingerings 2, 4, 1 on
isolated notes but reports no per-finger result. The harp method's rules (Rensch 1969, quoted in
Chadefaux's thesis Sec. 2.2): "Only the thumb, the index finger, the middle finger, and the ring
finger of either hand are used"; "the harpist's thumb placed in a relatively upright position on
the strings; strings are thus plucked by the sides rather than the centre tips of the thumbs";
Labarre 1844 (thesis Sec. 2.2): a glissando down by the thumb, up by the forefinger alone or the
middle and ring fingers together. The thumb pulls the other way from the fingers (the fingers
close into the palm under it): web: https://www.learningtheharp.com/?p=4246 (a teacher's rules,
"the thumb gives leverage, and the other finger plucks in the opposite direction"). The thumb's
fingertip is broader than the fingers' (Greiner 1991, NATICK/TR-92/011, and Laing 2022, Oxf. J.
Archaeol., both walled from here: the size ratio is provisional, model knowledge).

    python scripts/strings/harp_finger_sources.py  -> reports/strings/harp/fingers/sources.json
"""

from __future__ import annotations

import importlib.util
import json
import math
import statistics

from scipy import stats

from tutti.core.common import REPO

OUT = REPO / "reports" / "strings" / "harp" / "fingers"
_spec = importlib.util.spec_from_file_location(
    "harp_drift_sources", REPO / "scripts" / "strings" / "harp_drift_sources.py"
)
_ds = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ds)

# Table III (2012): the slipping phase (ms), (mean, 95 % CI) in CONTEXTS' order
# (fore chord, fore arpeggio, annular chord, annular arpeggio)
TABLE_III = {
    "H1": ((2.9, 1.1), None, (3.0, 0.7), None),
    "H2": ((1.4, 0.2), (1.8, 1.1), (1.2, 0.4), (1.6, 0.5)),
    "H3": ((2.5, 0.4), (3.0, 0.4), (3.7, 0.5), (2.9, 0.5)),
    "H4": ((2.6, 0.2), (3.0, 0.4), (3.9, 0.7), (3.4, 0.7)),
    "H5": ((2.0, 0.4), (4.3, 2.0), (3.1, 0.7), (4.2, 0.9)),
    "H6": ((1.9, 0.6), (2.5, 0.3), (2.5, 0.7), (2.5, 0.6)),
    "H7": ((3.2, 1.2), (3.1, 1.2), (1.9, 0.5), (6.1, 0.8)),
    "H8": ((2.6, 0.8), (3.7, 0.7), (2.6, 0.3), (3.5, 0.7)),
    "H9": (None, (3.7, 1.3), (4.4, 1.3), (5.1, 1.3)),
    "H10": ((3.0, 1.9), (3.4, 0.6), (2.9, 0.8), (2.8, 0.4)),
}

# Table V (2013), per harpist: parameter -> (Arp-Ann, Arp-For, Ch-Ann, Ch-For); None where empty.
# Read off the typeset page (the text layer is scrambled).
TABLE_V = {
    "H2": {
        "kf": (1504, 1484, 1611, 1808),
        "cfa": (754, 898, 491, 312),
        "cfb": (173, 19, 1, 82),
        "fmax": (8.2, 6.3, 7.5, 5.7),
        "mu": (1.2, 1.3, 1.0, 1.3),
        "ds": (0.7, 0.5, 0.7, 0.5),
    },
    "H3": {
        "kf": (678, 595, 2635, 1919),
        "cfa": (483, 869, 627, 364),
        "cfb": (83, 18, 2, 1),
        "fmax": (4.4, 3.9, 5.1, 4.5),
        "mu": (1.2, 1.2, 1.1, 1.0),
        "ds": (0.6, 0.8, 1.5, 1.5),
    },
    "H4": {
        "kf": (657, 463, 1408, 826),
        "cfa": (647, 640, 471, 644),
        "cfb": (88, 38, 30, None),
        "fmax": (7.3, 3.7, None, 6.7),
        "mu": (1.3, 1.0, None, 1.5),
        "ds": (1.2, 0.8, None, None),
    },
    "H6": {
        "kf": (716, 1268, 1939, None),
        "cfa": (277, 351, 312, None),
        "cfb": (10, 14, 73, None),
        "fmax": (7.0, 4.5, 6.8, None),
        "mu": (1.4, 1.4, 2.5, None),
        "ds": (1.2, 1.0, 1.3, None),
    },
    "H7": {
        "kf": (605, 1153, 694, 861),
        "cfa": (568, 350, 458, 565),
        "cfb": (None, 185, 30, 1),
        "fmax": (3.7, 3.9, 2.5, 2.7),
        "mu": (1.2, 0.8, 1.2, 0.9),
        "ds": (1.1, None, 0.2, 0.4),
    },
    "H8": {
        "kf": (721, 707, 1281, 758),
        "cfa": (908, 546, 618, 694),
        "cfb": (165, 1, 120, 9),
        "fmax": (4.2, 2.8, 5.7, 4.9),
        "mu": (1.0, 1.8, 1.0, 1.1),
        "ds": (0.9, 0.6, 0.9, 0.5),
    },
    "H9": {
        "kf": (317, 613, 1900, None),
        "cfa": (702, 664, 525, None),
        "cfb": (1, 3, 16, None),
        "fmax": (6.0, None, 5.4, None),
        "mu": (1.1, None, 1.2, None),
        "ds": (1.2, None, 1.0, None),
    },
    "H10": {
        "kf": (431, 261, 1814, 887),
        "cfa": (346, 942, 369, 493),
        "cfb": (1, 1, 38, 22),
        "fmax": (5.0, 3.4, 3.7, 1.3),
        "mu": (1.3, 1.2, 1.2, 1.1),
        "ds": (0.9, 1.1, 1.1, 0.2),
    },
}

# Fig. 8 (2012): the release's displacement D_tr (mm) and speed V_tr (m/s) per harpist, (fore,
# annular), read off the figure by eye (+-0.1 mm, +-0.05 m/s); pairs with both fingers only (H8's
# arpeggio labels are ambiguous: left out). The text calls the fingers "usually close"; read pair
# by pair the ring finger's release is larger.
FIG8 = {
    "chord": {
        "H1": ((6.9, 3.9), (8.1, 3.65)),
        "H2": ((4.55, 1.87), (5.85, 2.43)),
        "H3": ((2.6, 1.65), (3.45, 2.28)),
        "H4": ((3.85, 2.3), (4.25, 1.92)),
        "H5": ((1.85, 0.5), (2.4, 0.72)),
        "H7": ((3.7, 2.1), (4.0, 1.97)),
        "H8": ((1.75, 0.45), (1.95, 0.25)),
        "H10": ((0.6, 0.18), (1.55, 1.07)),
    },
    "arpeggio": {
        "H2": ((5.2, 1.93), (6.65, 2.02)),
        "H3": ((2.92, 1.14), (3.35, 1.42)),
        "H4": ((2.42, 1.33), (5.15, 2.45)),
        "H5": ((3.05, 0.47), (2.48, 0.98)),
        "H6": ((2.85, 0.9), (5.15, 2.1)),
        "H7": ((1.83, 0.92), (2.85, 1.15)),
        "H9": ((5.55, 2.63), (5.68, 2.15)),
        "H10": ((1.25, 0.99), (2.65, 1.38)),
    },
}


def fig8_ratios() -> dict:
    out = {}
    for k, name in ((0, "displacement"), (1, "speed")):
        r = [a[k] / f[k] for ctx in FIG8.values() for f, a in ctx.values()]
        q = statistics.quantiles(r, n=4)
        out[name] = {
            "median_ratio_ring_over_fore": statistics.median(r),
            "q25": q[0],
            "q75": q[2],
            "n_pairs": len(r),
            "ring_higher": sum(x > 1 for x in r),
        }
    return out


# The thumb, provisional: model knowledge (no harp measurement; the anthropometric tables are
# walled from here). Its distal pad is about a fifth broader than the forefinger's, so its
# contact along the string is wider and the loaded pulp's edge, which the string goes round as it
# leaves (``finger.Pad.tip_radius_m``), larger by as much. It pulls the string the other way in
# the strings' plane (the harp method above); the sideways share is the fingers' (unmeasured).
THUMB = {
    "size_ratio": 1.2,
    "size_ratio_source": "provisional: model knowledge (adult thumb distal breadth ~20-23 mm "
    "against the forefinger's ~16-19 mm; Greiner 1991 NATICK/TR-92/011 Table digit 1 / digit 2, "
    "to source when fetched)",
    "pull_sense": "the other way in the strings' plane (web: https://www.learningtheharp.com/?p=4246)",
}


def paired(table: dict, ring_cols: tuple, fore_cols: tuple, log: bool) -> dict:
    """The ring finger against the forefinger, pair by pair (one harpist, one context)."""
    out = []
    for row in table.values():
        for a, f in zip(ring_cols, fore_cols, strict=True):
            ra, rf = row[a], row[f]
            if ra is None or rf is None:
                continue
            ra = ra[0] if isinstance(ra, tuple) else ra
            rf = rf[0] if isinstance(rf, tuple) else rf
            out.append(math.log(ra / rf) if log else ra - rf)
    med = statistics.median(out)
    res = {
        "n_pairs": len(out),
        "ring_higher": sum(x > 0 for x in out),
        "ring_lower": sum(x < 0 for x in out),
        "sign_test_p": float(
            stats.binomtest(sum(x > 0 for x in out), sum(x != 0 for x in out)).pvalue
        ),
    }
    if log:
        res["median_ratio_ring_over_fore"] = math.exp(med)
        res["q25"], res["q75"] = (math.exp(q) for q in statistics.quantiles(out, n=4)[::2])
    else:
        res["median_diff_ring_minus_fore"] = med
        res["q25"], res["q75"] = statistics.quantiles(out, n=4)[::2]
    return res


def finger_sd(table: dict, n_of: dict, cols: tuple, relative: bool) -> float:
    """The median own spread (sd, or sd / mean) of one finger's cells."""
    out = []
    for row in table.values():
        for c in cols:
            cell = row[c]
            if cell is None:
                continue
            mean, ci = cell
            n = n_of["chord" if c in (0, 2) else "arpeggio"]
            sd = ci * math.sqrt(n) / stats.t.ppf(0.975, n - 1)
            out.append(sd / mean if relative else sd)
    return statistics.median(out)


def main() -> None:
    # 2012 tables: columns fore chord 0, fore arp 1, ann chord 2, ann arp 3
    r12, f12 = (2, 3), (0, 1)
    n_iv = _ds.N_TABLE_IV_VI
    out = {
        "source": __doc__.split("\n\n", 1)[1].rsplit("\n\n", 1)[0],
        "ring_vs_fore": {
            "stick_s (2012 Table II)": paired(_ds.TABLE_II, r12, f12, log=True),
            "slip_s (2012 Table III)": paired(TABLE_III, r12, f12, log=True),
            "turn_deg (2012 Table IV)": paired(_ds.TABLE_IV, r12, f12, log=True),
            "release_angle_deg (2012 Table VI)": paired(_ds.TABLE_VI, r12, f12, log=False),
        },
        "own_spread": {
            name: {
                "fore": finger_sd(t, n, (0, 1), rel),
                "ring": finger_sd(t, n, (2, 3), rel),
                "relative": rel,
            }
            for name, t, n, rel in (
                ("stick_s", _ds.TABLE_II, _ds.N_TABLE_II, True),
                ("turn_deg", _ds.TABLE_IV, n_iv, True),
                ("release_angle_deg", _ds.TABLE_VI, n_iv, False),
            )
        },
        "release_ring_vs_fore (2012 Fig. 8, read by eye)": fig8_ratios(),
        "thumb": THUMB,
        "middle": "not measured: between the two measured fingers (provisional: the pooled finger)",
    }
    # 2013 Table V: columns Arp-Ann 0, Arp-For 1, Ch-Ann 2, Ch-For 3
    for p in ("kf", "cfa", "fmax", "mu", "ds"):
        t = {h: {k: v[p] for k, v in ((p, row),)}[p] for h, row in TABLE_V.items()}
        t = {h: tuple(v) for h, v in t.items()}
        out["ring_vs_fore"][f"{p} (2013 Table V)"] = paired(t, (0, 2), (1, 3), log=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sources.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    for k, v in out["ring_vs_fore"].items():
        print(f"{k:38s}", {a: round(b, 3) if isinstance(b, float) else b for a, b in v.items()})
    print("fig 8", out["release_ring_vs_fore (2012 Fig. 8, read by eye)"])
    for k, v in out["own_spread"].items():
        print("spread", k, {a: round(b, 3) if isinstance(b, float) else b for a, b in v.items()})


if __name__ == "__main__":
    main()
