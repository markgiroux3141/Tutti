"""Build config/strings/harp/atlantide.json: the Camac Atlantide Prestige's 47 strings.

Inputs (git-ignored, on the machine that fetched them: cache/sources/harp/, whose READMEs list
the URLs) and the committed Bell tension sheet:

- the Camac's string table (Le Carrou 2006 thesis, Annexe A.1);
- the Salvi "Orchestra"'s table (Bell 1988, Tables 2.1 / 2.2): the wound strings' core and wrap;
- ``data/datasheets/bell_1988_fig2_10.csv``: the Salvi's measured tensions (digitized).

Every value carries a source tag (CLAUDE.md, the hard rules). Nothing here is tuned by ear: that
comes later, as ``design: by ear`` overrides on top of this replica.

    uv run python scripts/strings/harp_build_config.py [--sources cache/sources/harp]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "config" / "strings" / "harp" / "atlantide.json"

LC = "Le Carrou 2006 thesis (theses.hal.science/tel-00133443), Annexe A.1, pp. 145-146"
LC_T71 = "Le Carrou 2006 thesis, Tab. 7.1 (p. 126): the values his model used, gut properties from Bell & Firth 1986 / Bell 1987, measured on another harp"
WH19 = "Woodhouse & Lynch-Aird 2019, Acta Acust. 105, 516-529, Table I"
WH22 = "Woodhouse 2022, JSV (the tested nylon string's eta_E about 0.035)"
BELL = "Bell 1988 thesis (hdl.handle.net/10023/2768)"

# Le Carrou's Tab. 7.1 (LC_T71): string groups (lo, hi) -> E [GPa], rho [kg/m^3] (strings 11-33 only: the
# table has no nylon and gives the wound strings as solid steel, which this config does not use).
# Neither is used now, kept as the record: the gut's density is Lynch-Aird's measured 1320
# (GUT_RHO) and its E Woodhouse & Lynch-Aird's 6 GPa (GUT_E_PA; Tab. 7.1's E, from another harp,
# gave 1.5-2.9x too little inharmonicity against TU Berlin / RWC / VCSL)
TAB_7_1 = {
    (31, 33): (2.52, 1680.0),
    (26, 30): (3.39, 1180.0),
    (23, 25): (3.43, 1360.0),
    (16, 22): (2.86, 1340.0),
    (13, 15): (2.83, 1780.0),
    (11, 12): (3.50, 1470.0),
}
GUT_RHO = 1320.0
GUT_E_PA = 6.0e9
GUT_E_SRC = (
    "Woodhouse & Lynch-Aird 2019, Acta Acust. 105, p. 520: fixed values E' = 6 GPa, eta_E = 0.04"
    " for gut; agrees with TU Berlin / RWC / VCSL's inharmonicity (Le Carrou 2006 Tab. 7.1's"
    " 2.52-3.5 GPa gave 1.5-2.9x too little), reports/strings/harp/tone/README.md"
)
GUT_RHO_SRC = (
    "Lynch-Aird & Woodhouse: 24 harp gut strings measured at 1283-1329 kg/m3 (2018 Table 1: G2b "
    "1320, G3b/c 1325, G5b/c 1320; 2023 Table 1: 1283-1329); 1320 for every gut string, the "
    "user's decision 2026-12-05 (Bell's measured tensions fit it: mean |T - Bell| 14.3 N over the "
    "27 gut strings against 29.4 N with Tab. 7.1's 1180-1780, another harp's values)"
)
CORE_FIT = 0.836
"""The wound strings' effective solid-core diameter over Bell's ratio: design: optimized (the
measured inharmonicity's median ratio 0.489 to the model's, B ~ d^4: 0.489^(1/4); the depth
pass, step 2). The axial stiffness (EA) and the longitudinal modes follow the same core."""
ETA_LONG = 0.01
ETA_LONG_SRC = (
    "design: optimized (the wound strings' longitudinal modes' loss, used only by the axial force"
    " in coupled._axial: the smallest of 0.002 / 0.01 / 0.025 / 0.05 / 0.1 that keeps the first"
    " longitudinal mode under every real off-series peak of RWC 192 strings 34-40 P / M / F and"
    " VCSL B1 / D2 / F2 (-40 to -72 dB re the strongest partial; the model at 0.01: string 34"
    " -74 dB, 38 -63 dB; strings 41-45's real ceiling is -15 to -40 dB: met); the depth pass's"
    " step 2b. Woodhouse 2019's polymers lose 0.02-0.04; a steel core alone ~1e-3, its wrap's"
    " friction more)"
)
STEEL_E_PA = 210e9
STEEL_RHO = 7800.0


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


LC07 = "Le Carrou, Gautier & Foltete, JASA 121(1), 559-567 (2007), this harp"
BELL_SB = f"{BELL} sect. 2.3 and Fig. 2.4 (the Salvi 'Orchestra'; provisional: Salvi construction applied to the Camac)"
GUNJI = "Gunji, Obataya & Aoyama, J Wood Sci 58, 322-326 (2012), Table 1 (Sitka spruce, harp soundboard stock)"
WOOD_HB = "provisional: model knowledge (USDA Wood Handbook FPL-GTR-282 (2021) Table 5-1's Sitka spruce ratios)"


def body() -> dict:
    """The body (HP2): the soundboard, the box's air, the whole-body modes, the measured targets.

    The replica's values, each with its source. The ``free`` block is the free values of
    docs/strings/HARP_PLAN.md as scales on the replica: 1.0 (or the stated start) until a fit
    or the ear moves them, and then the source says which (``design: optimized`` / ``by ear``).
    """
    return {
        "board": {
            "length_m": 1.33,
            "width_bass_m": 0.41,
            "width_treble_m": 0.10,
            "thickness_bass_m": 0.010,
            "thickness_treble_m": 0.003,
            "veneer_m": 0.001,
            "edges": "clamped",
            "source": {
                "length_m": "Le Carrou 2006 thesis Annexe A.2 (1330 mm), chosen over JASA 2007 Fig. 2's 1180 mm: "
                "that 1180 mm is a VERTICAL dimension (its dashed lines are horizontal) and the board is tilted "
                "~31 deg from vertical in the same figure's side view; the board's slant length measured on that "
                "view at its own scale (470 mm base) is ~1330 mm (1180 / cos 31 deg = 1376). The attachments run "
                "to 1.263 m (string 00), which 1.18 m could not hold (HP2, 2026-12-04)",
                "width_bass_m": f"{BELL_SB}: 41 -> 10 cm; the Camac's box is 400 mm wide at the base ({LC07}, Fig. 2)",
                "width_treble_m": BELL_SB,
                "thickness_bass_m": f"{BELL_SB}: 10 -> 3 mm, tapering 'in the same manner' as the width (linear)",
                "thickness_treble_m": BELL_SB,
                "veneer_m": f"{BELL_SB}: ~1 mm, grain along the board (the plate's grain runs across). The Camac's "
                "own board is western red cedar with a maple veneer (Le Carrou 2006 thesis pp. 16-18): not used, "
                "the plan's Gunji spruce is (an option for the ear: docs/strings/HARP_PLAN.md)",
                "edges": f"{LC07}: T1 'corresponds to the first bending mode of a quasi-clamped plate' (p. 561); "
                "Bell p. 35: the edge sandwiched between a holding bar and the rim bar, epoxied",
            },
        },
        "wood": {
            "density_kg_m3": 420.0,
            "e_grain_pa": 14.3e9,
            "e_cross_pa": 0.936e9,
            "loss_grain": 0.0068,
            "loss_cross": 0.0206,
            "g_shear_pa": 0.064 * 14.3e9,
            "poisson_grain_cross": 0.372,
            "source": {
                "density_kg_m3": GUNJI,
                "e_grain_pa": GUNJI,
                "e_cross_pa": f"{GUNJI} (the R direction)",
                "loss_grain": f"{GUNJI} (Q^-1)",
                "loss_cross": f"{GUNJI} (Q^-1, R)",
                "g_shear_pa": f"{WOOD_HB}: G_LR / E_L = 0.064",
                "poisson_grain_cross": f"{WOOD_HB}: nu_LR = 0.372",
            },
        },
        "rib": {
            "equivalent_e_pa": 5.9e9,
            "equivalent_second_moment_m4": 38.9e-8,
            "equivalent_density_kg_m3": 553.0,
            "equivalent_section_m2": 38.3e-4,
            "profile": {
                "s": [0.0, 0.09, 0.14, 0.19, 0.25, 0.35, 0.45, 0.56, 0.66, 0.76, 0.87, 1.0],
                "depth": [0.84, 0.89, 0.95, 1.0, 0.95, 0.79, 0.67, 0.56, 0.46, 0.34, 0.26, 0.23],
                "width": [1.0, 1.0, 0.99, 0.97, 0.95, 0.93, 0.87, 0.81, 0.75, 0.69, 0.63, 0.58],
            },
            "torsion_gj_n_m2": 82.0,
            "rotary_inertia_kg_m": 6.7e-5,
            "loss": 0.01,
            "source": {
                "equivalent_e_pa": "Le Carrou, Gautier & Badeau, Acta Acust. 95, 744 (2009) pp. 20-21 and the 2006 "
                "thesis Tab. 7.1 (p. 126): the board as a 1 m clamped-clamped beam, E FITTED (5.9 GPa) so the "
                "beam-and-35-strings first mode is 150 Hz. Here E J is the whole board's bending stiffness along "
                "its length; the rib gets what the plate and the side bars do not carry",
                "equivalent_second_moment_m4": "Le Carrou 2009 / thesis Tab. 7.1: the isolated board's mean second "
                "moment, measured",
                "equivalent_density_kg_m3": "Le Carrou 2009 / thesis Tab. 7.1: board mass / volume, measured",
                "equivalent_section_m2": "Le Carrou 2009 / thesis Tab. 7.1: the mean section, measured",
                "profile": f"{BELL_SB}, Fig. 2.4(d), the beech straining bar's side and front views traced on a 150 dpi "
                "render (PDF p. 63): its depth over its maximum and its width over the bass end's, at s = x / L from "
                "the bass end. The text (p. 35) checks the trace: 'the thickness of the bar increases from 2 cm to "
                "2.5 cm, before thinning towards the treble' (traced: 0.84 -> 1.0, then 0.23 at the top, ~0.6 cm). "
                "The rib's E I goes as width x depth^3 and its mass as width x depth, scaled so their means along the "
                "board are Le Carrou's (the Camac's own taper is unpublished: the Salvi's shape applied)",
                "torsion_gj_n_m2": "provisional: model knowledge (a beech bar ~30 x 25 mm, Bell's straining bar's "
                "section, G ~0.9 GPa (Wood Handbook beech G_LR / E_L 0.075), J = 0.196 a b^3)",
                "rotary_inertia_kg_m": "provisional: model knowledge (the same bar, 700 kg/m^3)",
                "loss": "provisional: model knowledge (hardwood along the grain, ~1e-2; the Camac's rib is spruce "
                "over aluminium)",
            },
        },
        "harmonic_bars": {
            "length_m": 1.05,
            "across": 0.5,
            "height_bass_m": 0.015,
            "height_treble_m": 0.007,
            "width_bass_m": 0.00925,
            "width_treble_m": 0.004,
            "source": f"{BELL_SB}, Fig. 2.4(c): two spruce bars, 105 cm long from the bass end, 15 -> 7 mm tall, "
            "trapezoid sections 7 / 11.5 mm (bass) and 3 / 5 mm (treble) wide (the mean widths here); 'they "
            "approximately bisect the distance from the centre of the plate to its edge' (p. 35: across = 0.5 "
            "of the half-width). The Camac has Oregon-pine side bars on a carbon layer (Le Carrou thesis pp. "
            "16-18), dimensions unpublished",
        },
        "box": {
            "air_volume_m3": 0.029,
            "length_m": 1.33,
            "wall_m": 0.006,
            "source": f"{LC07} p. 560: 'a 6-mm-thick semi-conical shell with a total volume of the enclosed air "
            "of 0.029 m^3'. Its length is the board's (above). Its section is a half-ellipse as wide as the "
            "board with a constant depth / width ratio set by the volume (provisional: model knowledge, the "
            "'semi-conical' shell). HP2 left the walls rigid; since 2026-12-05 they are the shell (below)",
        },
        "shell": {
            "thickness_m": 0.006,
            "e_along_pa": 6.3e9,
            "e_around_pa": 6.3e9,
            "poisson": 0.07,
            "g_pa": 0.92e9,
            "density_kg_m3": 720.0,
            "loss": 0.015,
            "hoops_at": [0.2735, 0.4895, 0.6735, 0.8325],
            "hoop_width_m": 0.02,
            "hoop_depth_m": 0.02,
            "source": {
                "what": f"{LC07} p. 560: 'a 6-mm-thick semi-conical shell'; Le Carrou 2006 thesis p. 18: 'La "
                "caisse de resonance est fabriquee en multiplis de hetre. Des arceaux interieurs, en multiplis de "
                "hetre renforces d'aluminium, permettent la mise en forme et le soutien de l'ensemble'; Waltham et "
                "al., Canadian Acoustics 36(4) 2008: 'built up by bonding hardwood veneer (e.g. beech) around a "
                "mold ... Inside the back of the soundbox are strong U-shaped ribs'. Added 2026-12-05, HP2's "
                "option C (the user's choice): tutti/strings/harp/shell.py",
                "thickness_m": f"{LC07} p. 560",
                "e_along_pa": "provisional: model knowledge (USDA Wood Handbook FPL-GTR-282 (2021): American beech "
                "MOE 11.9 GPa at 12 % (Table 5-3a), E_T / E_L 0.058 (Table 5-1); cross-banded veneers, half each "
                "way: (1 + 0.058) / 2 x 11.9 GPa. The lay-up is unpublished, so the same both ways)",
                "e_around_pa": "provisional: model knowledge (as e_along_pa)",
                "poisson": "provisional: model knowledge (cross-banded plywood in its plane, small)",
                "g_pa": "provisional: model knowledge (Wood Handbook Table 5-1, American beech G_LT / E_L 0.077 x "
                "11.9 GPa: plywood's in-plane shear is its veneers')",
                "density_kg_m3": "provisional: model knowledge (Wood Handbook Table 5-3a, American beech specific "
                "gravity 0.64 at 12 % moisture)",
                "loss": "provisional: model knowledge (hardwood ~0.01 along the grain, ~0.02 across; the "
                "plywood's glue lines)",
                "hoops_at": "provisional: Bell 1987 sect. 2.4 (the Salvi): 'Four struts run across the box from "
                "the rim bars to the inner bars', bounding the apertures; here four hoops midway between this "
                "harp's holes (fractions of the box's length). Their number and places on the Camac are "
                "unpublished",
                "hoop_width_m": "provisional: model knowledge (a beech-plywood hoop; unpublished)",
                "hoop_depth_m": "provisional: model knowledge (its depth on the shell, the aluminium left out; "
                "unpublished)",
            },
        },
        "holes": {
            "major_m": [0.166, 0.172, 0.177, 0.181, 0.185],
            "minor_m": [0.048, 0.056, 0.070, 0.080, 0.093],
            "wall_m": 0.006,
            "along": [0.904, 0.761, 0.586, 0.393, 0.154],
            "source": {
                "major_m": f"{LC07} Table I (hole 1 top ... 5 bottom); the thesis's Annexe A.3 agrees to 0.5 cm",
                "minor_m": f"{LC07} Table I",
                "wall_m": "Le Carrou 2006 thesis Annexe A.3 (0.6 cm)",
                "along": f"{LC07} Fig. 2 (back view): the holes' centres at these fractions of the box's 1180 mm "
                "height, measured on a 220 dpi render (+-0.02), taken as the same fractions of the box's length",
            },
        },
        "whole_body_modes": {
            "f_hz": [54.8, 80.9, 123.4, 161.9],
            "damping": [0.055, 0.048, 0.025, 0.009],
            "shapes": ["rigid", "pinned_free_1", "pinned_free_2", "torsion"],
            "source": f"{LC07} Fig. 4, p. 561 and the conclusion (p. 566: 'four correspond to global motions of the "
            "soundbox, which do not induce a change in the volume'): modes 1-3 and 5. Mode 1 'has no nodes' (a "
            "rotation about the base here), modes 2-3 'similar to the first two mode shapes of a simply "
            "supported-free beam' (the base pinned, the top free), mode 5 a pitch mode whose nodal line is the "
            "centre line (the strings do not drive it). Put in as MEASURED (frequencies, damping); the shapes "
            "are this reading (provisional), the masses are fitted to Fig. 3 ('free')",
        },
        "points": {
            "p23": [0.19, -0.15],
            "p34": [0.415, -0.01],
            "source": f"{LC07} Fig. 2: point 34 is the shaker, on the centre line between the 103.8 and 116.5 Hz "
            "strings' attachments (strings 33 and 32: 0.400 and 0.430 m), 'close to the central line' (p. 562: 1 cm off it here, provisional, so it excites the pitch mode a little as measured); point 23 read off the front view, "
            "~150 mm left of the centre line, ~190 mm up the board (+-30 mm). (along the board from its bass "
            "end, across from the centre line) in metres",
        },
        "measured": {
            "modes_hz": [54.8, 80.9, 123.4, 152.2, 161.9, 168.5],
            "damping": [0.055, 0.048, 0.025, 0.023, 0.009, 0.014],
            "labels": ["body 1", "body 2", "body 3", "T1", "pitch", "A0"],
            "table_ii_hz": {
                "T1": {"normal": 153.5, "mass": 148.5, "chimney": 152.0, "closed": 156.0},
                "A0": {"normal": 172.0, "mass": 168.5, "chimney": 169.0, "closed": None},
            },
            "table_ii_mass_kg": 0.2,
            "table_ii_chimney_m": 0.02,
            "mobility_23": "data/datasheets/lecarrou_2007_fig3_mobility23.csv",
            "bell_admittance": "data/datasheets/bell_1988_fig7_22.csv",
            "source": f"{LC07}: Fig. 4 (modes, damping ratios), Table II (peaks at point 34 with 200 g each side "
            "of the centre line, a 2 cm chimney in hole 5, the holes closed), Fig. 3 (digitized). Bell Fig. 7.22 "
            "(digitized; its SHAPE only)",
        },
        "free": {
            "thickness_scale": 1.0,
            "taper_ratio": 10.0 / 3.0,
            "cross_grain_scale": 1.0,
            "rib_stiffness_scale": 1.0,
            "loss_scale": 1.0,
            "holes_area_scale": 1.0,
            "end_correction": 1.3804,
            "extra_loss": 0.03883,
            "whole_body_mass_kg": [4.79, 3.67, 19.11, 0.8],
            "edge_rotation_n_rad": 590.6,
            "box_compliance_scale": 1.25,
            "joint_n_rad": 707.0,
            "source": {
                "joint_n_rad": "design: optimized (2026-12-05, with the end correction, to T1 / A0 with the "
                "shell on (body.Options(shell=True)), the box's compliance scale at 1.25 and the hoops "
                "provisional: 149.2 / 172.5 Hz, end correction 1.372). Used only with the shell, which is off "
                "by default (reports/strings/harp/shell/README.md). The board's edge glued and screwed to the "
                "shell's rim, its rotational stiffness per metre (N m / rad / m)",
                "thickness_scale": f"the replica: {BELL_SB}",
                "taper_ratio": f"the replica: {BELL_SB} (10 / 3)",
                "cross_grain_scale": f"the replica: {GUNJI}",
                "rib_stiffness_scale": "the replica: Le Carrou's equivalent beam",
                "loss_scale": f"the replica: {GUNJI}",
                "holes_area_scale": f"the replica: {LC07} Table I",
                "end_correction": f"design: optimized (scripts/strings/harp_body_fit.py, 2026-12-04, refitted at HP3 with the strings' axial springs: with the edges, "
                f"to {LC07}'s T1 152.2 / A0 168.5 Hz; bounded to 1.2-1.7, unflanged to flanged both ends, Kinsler et "
                "al.: L' = L + beta a, a = sqrt(A / pi); started at 1.7)",
                "extra_loss": f"design: optimized (harp_body_fit.py: T1's damping, 2.3 %, {LC07} Fig. 4; the "
                "mounting, the shell and the paper-damped strings' share, added in proportion to each mode's strain "
                "energy in the wood (not in the strings' axial springs, which lose their own eta_E))",
                "whole_body_mass_kg": f"design: optimized (harp_body_fit.py: each to its own peak in {LC07} Fig. 3, "
                "digitized; the torsion mode's (0.8 kg) only means something with point 34's 1 cm offset)",
                "edge_rotation_n_rad": f"design: optimized (harp_body_fit.py: with the end correction, to T1 / A0; refitted at HP3 with the strings' axial springs on the board (Woodhouse 2023 Eq. 11), which carry part of what the edges carried: 1358.5 -> 590.6). "
                f"Clamped (the replica, {LC07}'s 'quasi-clamped plate') put the board's first mode at 268 Hz in "
                "vacuo, T1 out of reach without thinning the board below every source's 10 -> 3 mm; the edge "
                "yields (the box moved 'the same order of magnitude' as the board, p. 563). N m / rad per metre",
                "box_compliance_scale": "design: optimized (a scan of 1 / 1.25 / 1.5 / 2 in harp_body_fit's "
                "development: the smallest with T1 and A0 within 3 % and the end correction inside 1.2-1.7; at 1.0 "
                "the best is 146.9 / 176.0 Hz). Replaces"
                f" the replica: rigid walls (the shell's own yielding, which {LC07} p. 563 saw: 'displacements of the soundbox have the same order of magnitude as those of the soundboard', is not modelled)",
            },
        },
    }


LC10 = "Le Carrou, Leclere & Gautier, JASA 127(5), 3203-3211 (2010), this harp"


def radiation() -> dict:
    """The harp in the room (HP4): where the board sits, and the listening microphone."""
    return {
        "tilt_deg": 31.0,
        "base_height_m": 0.15,
        "hole_major_along_box": True,
        "listening_mic": {"distance_m": 2.1, "height_m": 1.4, "azimuth_deg": 0.0},
        "source": {
            "tilt_deg": f"{LC07} Fig. 2 (side view): the board ~31 deg from vertical (the same reading as "
            "body.board.length_m's); the top of the box leans back toward the player",
            "base_height_m": f"provisional: read off {LC10} Fig. 5 (the soundbox's profile: its lower end "
            "~0.15 m above the floor, +-0.05 m)",
            "hole_major_along_box": f"provisional: {LC07} Fig. 2 (back view) shows the holes elongated along "
            "the box",
            "listening_mic": "design: the user's choice (2026-12-04): TU Berlin's array radius (Weinzierl et al. "
            f"2017, 2.1 m) at {LC10} Fig. 2's height (1.4 m), in the strings' plane on the board's side "
            "(azimuth 0: the horizontal projection of the board's normal), from the vertical axis through the "
            "box's middle; anechoic, no floor",
        },
    }


def build(sources: Path) -> dict:
    camac = read_rows(sources / "instruments" / "camac_atlantide_prestige_strings_lecarrou2006.csv")
    salvi = {
        r["string_no"]: r
        for r in read_rows(sources / "instruments" / "salvi_orchestra_strings_bell1987.csv")
    }
    bell_t = {
        r["string_no"]: float(r["tension_n"])
        for r in read_rows(REPO / "data" / "datasheets" / "bell_1988_fig2_10.csv")
    }
    strings = []
    for r in camac:
        label = r["string_no"]
        no = -1 if label == "00" else int(label)
        f = float(r["frequency_hz"])
        length = float(r["length_cm"]) / 100.0
        d = float(r["diameter_mm"]) * 1e-3
        material = {"nylon": "nylon", "boyau": "gut", "acier": "wound"}[r["material_printed"]]
        s: dict = {
            "label": label,
            "note_flat": r["note"],
            "frequency_hz": f,
            "length_m": length,
            "diameter_m": d,
            "angle_deg": float(r["angle_deg"]),
            "position_m": float(r["position_cm"]) / 100.0,
            "material": material,
            "source": {
                "frequency_hz": f"{LC}; flat tuning, equal temperament at A4 = 440 Hz (inferred from the values)",
                "length_m": LC,
                "diameter_m": LC + " (for the wound strings, the overall diameter)",
                "angle_deg": LC,
                "position_m": LC + "; origin not stated (the soundboard's bottom end, presumably)",
                "material": LC
                + " (the table marks string 7 gut; Camac's 2022 chart has nylon to 7: the table is the measured harp's)",
            },
        }
        area = math.pi * d * d / 4.0
        two_lf = 2.0 * length * f  # the wave speed of the ideal string
        if material == "nylon":
            rho = 1070.0
            sigma_gpa = rho * two_lf**2 / 1e9  # the stress, T / A = rho c^2: independent of d
            e_pa = (4.5 + 39.0 * sigma_gpa) * 1e9
            eta_e = 0.035
            mu = rho * area
            t = mu * two_lf**2
            s["source"].update(
                density_kg_m3=f"{WH19} (nylon 1070)",
                youngs_modulus_pa=f"{WH19}: E = 4.5 + 39 sigma GPa at the stress rho (2 L f)^2",
                eta_e=f"{WH22} (Woodhouse 2019: 0.04 falling to 0.02 with stress)",
                tension_n="derived: T = (2 L f)^2 rho pi d^2 / 4",
            )
        elif material == "gut":
            rho = GUT_RHO
            s["source"]["density_kg_m3"] = GUT_RHO_SRC
            e_pa = GUT_E_PA  # every gut string (Tab. 7.1's 2.52-3.5 GPa replaced, 2026-12-05)
            s["source"]["youngs_modulus_pa"] = GUT_E_SRC
            eta_e = 0.04
            mu = rho * area
            t = mu * two_lf**2
            s["source"].update(
                eta_e=f"{WH19}: natural gut E'' / E = 0.24 / 6.0 = 0.04",
                tension_n="derived: T = (2 L f)^2 rho pi d^2 / 4 (Le Carrou 2006 p. 125 computed his the same way)",
            )
        else:  # wound: the Salvi's construction scaled to the Camac's overall diameter
            key = "44" if no == 45 else label  # the Salvi stops at 44: string 45 takes 44's
            sv = salvi[key]
            d_s = float(sv["diameter_mm"]) * 1e-3
            core_s = float(sv["core_mm"]) * 1e-3
            ratio = d / d_s
            # the Salvi's mass per length from its measured tension at the same flat pitch
            t_s = bell_t[key]
            l_s, f_s = float(sv["vibrating_length_m"]), float(sv["frequency_hz_printed"])
            mu_s = t_s / (2.0 * l_s * f_s) ** 2
            mu = mu_s * ratio**2
            core = core_s * ratio * CORE_FIT
            e_pa, rho = STEEL_E_PA, mu / area  # rho: the effective density of the whole string
            eta_e = 2e-3
            t = mu * two_lf**2
            s["core_diameter_m"] = core
            s["eta_long"] = ETA_LONG
            s["source"].update(
                eta_long=ETA_LONG_SRC,
                density_kg_m3="derived: the whole string's mass per length over its overall cross-section (steel core, nylon packing, copper wrap)",
                youngs_modulus_pa="steel core 210 GPa (textbook); only the core carries the bending stiffness (the wrap and packing's share is ignored: an assumption)",
                core_diameter_m=f"design: optimized (inharmonicity of RWC 192 strings 34-45 P / M / F and VCSL E1 / G1 / B1 / D2 / F2: measured B / the model's, median 0.489 over 11 strings, scripts/strings/harp_depth_measure.py core_fit) as an effective solid core x {CORE_FIT} on {BELL} Table 2.2's core / overall ratio for this string, applied to the Camac's overall diameter (Savarez: 'wound on steel'; solid or stranded is not published)",
                eta_e="provisional: model knowledge (no wound string's damping is measured in any source found; 2e-3 is a guess to be moved by ear)",
                tension_n="provisional: mass per length scaled (d^2) from the Salvi's measured tension (Bell Fig. 2.10, digitized, +-15 N, data/datasheets/bell_1988_fig2_10.csv) at the same flat pitch; T = (2 L f)^2 mu",
            )
        s.update(
            density_kg_m3=rho,
            youngs_modulus_pa=e_pa,
            eta_e=eta_e,
            mass_per_length_kg_m=mu,
            tension_n=t,
        )
        strings.append(s)
    return {
        "about": "Camac Atlantide Prestige concert pedal harp, 47 strings, flat tuning (all pedals up). Built by scripts/strings/harp_build_config.py; every value's source is in 'source'. Replica first: nothing here is tuned by ear.",
        "numbering": "00 is the top string, 45 the bottom (harpists' numbering); string 45 is B0 (Cb1 flat), 30.9 Hz",
        "air": {
            "kinematic_viscosity_m2_s": 1.5e-5,
            "density_kg_m3": 1.2,
            "source": "textbook (air at 20 C); Woodhouse 2019's eta_air law uses both",
        },
        "pluck": {
            "force_n": 5.0,
            "force_range_n": [1.0, 15.0],
            "position_from_board": 0.35,
            "width_m": 0.02,
            "slip_s": 3.0e-3,
            "slip_range_s": [1.2e-3, 6.1e-3],
            "angle_deg": 25.0,
            "source": "Chadefaux, Le Carrou, Fabre & Daudet, JASA 131, 844 (2012): ten harpists on this harp, string 30: force up to 15 N (Fmax 1.3-8.2 N in musical context), plucked at 1/3-2/5 of the length from the board, contact ~2 cm, slipping 1.2-6.1 ms, polarization 7-44 deg. provisional: the defaults (5 N mf, 0.35 L, 3 ms, 25 deg) are mid-range picks, to be moved by ear (docs/strings/HARP_PLAN.md 'The free values')",
        },
        "body": body(),
        "radiation": radiation(),
        "strings": strings,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sources", type=Path, default=REPO / "cache" / "sources" / "harp")
    a = ap.parse_args()
    cfg = build(a.sources)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(cfg, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    total = sum(s["tension_n"] for s in cfg["strings"])
    print(f"{len(cfg['strings'])} strings -> {OUT}; total tension {total:.0f} N")
    for s in cfg["strings"][::5]:
        print(
            f"  {s['label']:>2} {s['material']:6s} f {s['frequency_hz']:7.1f}  T {s['tension_n']:6.1f} N"
        )


if __name__ == "__main__":
    main()
