# Digitized curves from papers

Every CSV here is covered by a provenance sidecar, one `<source>.provenance.yaml` per source
document listing each CSV taken from it (the figure, the axis calibration, the tool, the
document's hash). A curve without provenance must not be used for fitting. The papers
themselves are copyrighted and stay in the git-ignored `cache/<family>/sources/`.

CSV format: one row per point, SI units, a header row, one column per swept variable.

| Curves | Used by |
|---|---|
| `almeida_2002_fig10`, `vergez_2003_fig12` | a played double reed's opening (and the bore's pressure): `scripts/woodwind/oboe_reed_physics.py` |
| `almeida_2007_fig13` | the double reed's measured flow against pressure: `tutti/woodwind/double_reed.py`, `oboe_depth.py` |
| `almeida_2016_fig7` | a machine-blown oboe's spectrum: `scripts/woodwind/oboe_darkness.py` |
| `dalmont_2003_fig8` | the clarinet reed's static characteristic (the lay's roll): `tutti/woodwind/air.py`'s `REED_ROLL` |
| `fletcher_tarnopolsky_1999_fig1` | trumpet players' threshold pressures: `tutti/brass/trumpet.py`'s lip fit |
| `petersen_2021_fig2_peaks`, `_fig7_holes`, `_table2` | a Heckel bassoon's measured impedance peaks (20 fingerings), its holes' places and states, ten holes' sizes: `tutti/woodwind/bassoon.py`, `bassoon_design.py` (digitized here: `scripts/woodwind/digitize_petersen_2021.py`) |
| `matteoli_2022_be994_impedance` | the Besson BE994 tuba's input impedance: `tutti/brass/tuba.py`'s bore fit |
| `benoit_chick_2006_fig1`, `_fig3_*`, `_fig4_*` | a Paxman 40 horn's B flat bore (`scripts/brass/horn_bore.py` -> `config/brass/horn_bore.json`, `tutti/brass/horn.py`), its and an Alexander 103's input impedance without and with a hand: `scripts/brass/horn_impedance.py` (digitized here: `scripts/brass/horn_digitize/`) |
| `dell_2010_fig4_*`, `_fig5_*` | a Yamaha 668 horn's input impedance without and with a cast hand: `scripts/brass/horn_impedance.py` |

Digitized in VST Experiments (the scripts that did it came along: `scripts/*/digitize_*.py`).
