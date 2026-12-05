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

# Le Carrou's Tab. 7.1: string groups (lo, hi) -> E [GPa], rho [kg/m^3] (strings 11-33 only: the
# table has no nylon and gives the wound strings as solid steel, which this config does not use)
TAB_7_1 = {
    (31, 33): (2.52, 1680.0),
    (26, 30): (3.39, 1180.0),
    (23, 25): (3.43, 1360.0),
    (16, 22): (2.86, 1340.0),
    (13, 15): (2.83, 1780.0),
    (11, 12): (3.50, 1470.0),
}
STEEL_E_PA = 210e9
STEEL_RHO = 7800.0


def tab71(no: int) -> tuple[float, float] | None:
    for (lo, hi), v in TAB_7_1.items():
        if lo <= no <= hi:
            return v
    return None


def read_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(line for line in f if not line.startswith("#")))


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
            tab = tab71(no)
            if tab is None:  # strings 7-10: no density in Tab. 7.1
                e_pa, rho = 6.0e9, 1320.0
                s["source"].update(
                    density_kg_m3=f"provisional: {WH19} natural gut 1320 (Tab. 7.1 has no value for strings 7-10)",
                    youngs_modulus_pa=f"provisional: {WH19} natural gut 6.0 GPa",
                )
            else:
                e_pa, rho = tab[0] * 1e9, tab[1]
                s["source"].update(density_kg_m3=LC_T71, youngs_modulus_pa=LC_T71)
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
            core = core_s * ratio
            e_pa, rho = STEEL_E_PA, mu / area  # rho: the effective density of the whole string
            eta_e = 2e-3
            t = mu * two_lf**2
            s["core_diameter_m"] = core
            s["source"].update(
                density_kg_m3="derived: the whole string's mass per length over its overall cross-section (steel core, nylon packing, copper wrap)",
                youngs_modulus_pa="steel core 210 GPa (textbook); only the core carries the bending stiffness (the wrap and packing's share is ignored: an assumption)",
                core_diameter_m=f"provisional: {BELL} Table 2.2's core / overall ratio for this string, applied to the Camac's overall diameter",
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
        "body": {
            "air_volume_m3": 0.029,
            "low_modes_hz_damping": [
                [54.8, 0.055],
                [80.9, 0.048],
                [123.4, 0.025],
                [152.2, 0.023],
                [161.9, 0.009],
                [168.5, 0.014],
            ],
            "equivalent_beam": {
                "youngs_modulus_pa": 5.9e9,
                "density_kg_m3": 553.0,
                "section_m2": 38.3e-4,
                "second_moment_m4": 38.9e-8,
                "length_m": 1.0,
            },
            "soundbox_length_m": {"jasa_2007_fig2": 1.18, "thesis_annex_a2": 1.33, "chosen": None},
            "source": "Le Carrou, Chaigne & Rousseau, JASA 121(1), 559 (2007) and Le Carrou 2006 thesis ch. 7 p. 126, as recorded in docs/strings/HARP_PLAN.md and cache/sources/harp/instruments/README.md; the beam's E = 5.9 GPa is FITTED to put its first mode at 150 Hz. Not used until HP2 (re-check each value against the paper then). The soundbox length is two sources that disagree (unresolved: settle at HP2 from the board's attachment span, 1.263 m)",
        },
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
