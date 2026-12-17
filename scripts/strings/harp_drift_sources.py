"""The harpist's drift, sized from real harpists (docs/strings/HARP_RUST_PLAN.md HR1).

Two sources, both in the ignored ``cache/sources/harp/physics/``:

- **Chadefaux, Le Carrou, Fabre & Daudet, JASA 131(1), 844-855 (2012)**, "Experimentally based
  description of harp plucking": ten harpists plucking string 30 of a Camac harp in chords and
  arpeggios, with the forefinger and the annular (ring) finger. Per harpist and context the mean
  and a 95 % confidence interval over n plucks:
  - Table II, the sticking phase (ms; n = 3 chord, 6 arpeggio);
  - Table IV, the string's largest angular deviation by the finger during the sticking phase, the
    finger's turn (deg; n = 5 chord, 7 arpeggio);
  - Table VI, the release's initial polarization angle (deg; n = 5 / 7).
  A confidence interval on a mean is t(n-1) sd / sqrt(n), so each harpist's own pluck-to-pluck
  spread is sd = CI sqrt(n) / t(n-1). The drift is the median over harpists and contexts.
- **Chadefaux's thesis (Universite Pierre et Marie Curie, 2012), Fig. 4.7**: three harpists play
  the opening of Debussy's Danse profane (14 chords, the octaves D A D B repeated, left hand, no
  pedal change), each chord's onset level (dB, a 150 ms moving average) and its duration's
  deviation from the performance's mean (dT, %), read off the figure (the printed numbers; the
  levels at the grey circles, +-0.3 dB by eye). The last chord's planned shortening (-23 / -6 /
  -13 %) is the phrase's end, a rule, and is left out.
  - the onsets: a duration that deviates by sd_T is two onsets each displaced by sd_T / sqrt(2)
    when the displacements are independent (``harp player.Habits.onset_drift``, the trumpet's
    form: a share of the spacing);
  - the level: the same chord (the D octave) at each of its seven onsets, its spread in dB. It
    holds the phrasing too (the thesis reads a 2- or 4-chord structure in it): it is the whole of
    a player's level drift, split in the player between each note's own draw and a slow wander.

The plucking position: Chadefaux 2012 Sec. IV.A.4, the three fingers' positions differ by under
1 % of the string's length, over ~290 observations; no pluck-to-pluck spread is printed, so the
drift takes half of that bound (provisional).

    python scripts/strings/harp_drift_sources.py  -> reports/strings/harp/drift/sources.json
"""

from __future__ import annotations

import json
import math
import statistics

from scipy import stats

from tutti.core.common import REPO

OUT = REPO / "reports" / "strings" / "harp" / "drift"
CONTEXTS = ("fore_chord", "fore_arpeggio", "annular_chord", "annular_arpeggio")
N_TABLE_II = {"chord": 3, "arpeggio": 6}
N_TABLE_IV_VI = {"chord": 5, "arpeggio": 7}

# (mean, 95 % CI) per harpist, in CONTEXTS' order; None where the paper's box is empty
TABLE_II = {
    "H1": ((161, 4), None, (147, 18), None),
    "H2": ((125, 26), (270, 25), (116, 2), (286, 25)),
    "H3": ((98, 14), (213, 39), (114, 13), (233, 18)),
    "H4": ((231, 12), (210, 33), (158, 22), (248, 14)),
    "H5": ((146, 13), (252, 6), (146, 11), (241, 32)),
    "H6": ((73, 10), (219, 29), (56, 9), (230, 32)),
    "H7": ((199, 6), (250, 18), (176, 25), (322, 9)),
    "H8": ((152, 36), (273, 21), (163, 35), (253, 26)),
    "H9": (None, (402, 32), (163, 28), (431, 32)),
    "H10": ((111, 29), (180, 28), (106, 18), (220, 21)),
}
TABLE_IV = {
    "H1": ((82, 10), None, (66, 8), None),
    "H2": ((43, 12), (70, 9), (35, 6), (54, 11)),
    "H3": ((53, 8), (45, 13), (47, 8), (46, 7)),
    "H4": ((66, 2), (39, 18), (44, 11), (63, 9)),
    "H5": ((25, 4), (53, 6), (24, 4), (48, 9)),
    "H6": (None, (38, 18), None, (34, 8)),
    "H7": ((32, 6), (43, 9), (35, 1.6), (57, 5)),
    "H8": ((22, 4), (48, 7), (22, 5), (34, 7)),
    "H10": ((20, 5), (11, 3), (15, 3.2), (44, 2)),
}
TABLE_VI = {
    "H1": ((44, 2), None, (27, 5), None),
    "H2": ((38, 5), (25, 7), (28, 11), (26, 8)),
    "H3": ((32, 5), (7, 3), (15, 0.5), (18, 9)),
    "H4": ((44, 0.6), (37, 2), (21, 6), (25, 3)),
    "H5": (None, (41.2, 2), (23, 9), (28, 9)),
    "H6": ((42, 4), (38, 5), (41, 4), (33, 6)),
    "H7": ((41, 1.5), (40, 3), (33, 11), (38, 2)),
    "H8": ((25, 12), (35, 3), (17, 18), (43, 1)),
    "H9": (None, (23, 6), (13, 3), (14, 5)),
    "H10": ((32, 5), (22, 3), (18, 7), (21, 2)),
}

# the thesis's Fig. 4.7: dT (%) per chord, the last (the phrase's end) left out; the chords
FIG47_CHORDS = "DADBDADBDADBD"
FIG47_DT = {
    "H1": (1, 9, 4, 3, 3, -1, 4, -3, 2, -2, 5, -3, 4),
    "H2": (5, 4, -2, -5, 3, -4, 3, -3, 5, 1, -2, 2, -2),
    "H3": (6, 2, 0.3, -2, 4, 2, -3, 4, 1, 0.3, -1, 0.3, -0.3),
}
# the onset levels (dB) of the same 13 chords, read at the grey circles
FIG47_LEVEL = {
    "H1": (60.3, 58.6, 65.0, 60.7, 62.1, 59.7, 62.8, 58.7, 61.7, 58.7, 59.1, 58.3, 58.5),
    "H2": (63.3, 61.1, 65.8, 65.5, 66.9, 62.7, 67.7, 66.4, 67.5, 62.1, 66.3, 66.4, 67.1),
    "H3": (60.9, 58.6, 64.4, 62.7, 65.7, 63.1, 63.2, 63.1, 61.4, 58.8, 63.7, 61.9, 60.3),
}


def sds(table: dict, n_of: dict, relative: bool) -> list[float]:
    """Each harpist's and context's own spread (sd, or sd / mean)."""
    out = []
    for row in table.values():
        for ctx, cell in zip(CONTEXTS, row, strict=True):
            if cell is None:
                continue
            mean, ci = cell
            n = n_of["chord" if ctx.endswith("chord") else "arpeggio"]
            sd = ci * math.sqrt(n) / stats.t.ppf(0.975, n - 1)
            out.append(sd / mean if relative else sd)
    return out


def summary(xs: list[float]) -> dict:
    q = statistics.quantiles(xs, n=4)
    return {"median": statistics.median(xs), "q25": q[0], "q75": q[2], "n_cells": len(xs)}


def main() -> None:
    stick = summary(sds(TABLE_II, N_TABLE_II, relative=True))
    turn = summary(sds(TABLE_IV, N_TABLE_IV_VI, relative=True))
    angle = summary(sds(TABLE_VI, N_TABLE_IV_VI, relative=False))
    dt = {h: statistics.pstdev(v) for h, v in FIG47_DT.items()}
    d_level = {
        h: statistics.stdev([lv for lv, c in zip(v, FIG47_CHORDS, strict=True) if c == "D"])
        for h, v in FIG47_LEVEL.items()
    }
    out = {
        "source": __doc__.split("\n\n")[1],
        "stick_s_relative_sd": stick,
        "turn_deg_relative_sd": turn,
        "release_angle_sd_deg": angle,
        "duration_deviation_sd_pct": dt,
        "duration_deviation_sd_pct_mean": statistics.mean(dt.values()),
        "onset_sd_share_of_spacing": statistics.mean(dt.values()) / 100.0 / math.sqrt(2.0),
        "same_chord_level_sd_db": d_level,
        "same_chord_level_sd_db_mean": statistics.mean(d_level.values()),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sources.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    for k, v in out.items():
        if k != "source":
            print(k, v)


if __name__ == "__main__":
    main()
