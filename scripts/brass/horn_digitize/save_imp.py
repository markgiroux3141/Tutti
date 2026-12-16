# ruff: noqa
"""Copy Benoit & Chick's digitized impedance curves under their legend names."""

import pathlib
import sys

src = pathlib.Path(sys.argv[1])
dst = pathlib.Path(sys.argv[2])
MAP = {
    "fig3_alexander103_bb_run_solid": ("fig3_alexander103_open_bflat_hand_player_a", "solid line: hand of player A"),
    "fig3_alexander103_bb_run_a": ("fig3_alexander103_open_bflat_hand_player_b", "dashed line: hand of player B"),
    "fig3_alexander103_bb_run_b": ("fig3_alexander103_open_bflat_no_hand", "dotted line: no hand in bell"),
    "fig4_paxman40_bb_run_solid": ("fig4_paxman40_open_bflat_predicted_1d_tl", "solid line: predicted, the authors' 1-D transmission line model of the Fig. 1 bore"),
    "fig4_paxman40_bb_run_a": ("fig4_paxman40_open_bflat_measured_no_hand", "dotted line: measured without hand in bell"),
    "fig4_paxman40_bb_run_b": ("fig4_paxman40_open_bflat_measured_hand", "dashed line: measured with hand in bell"),
}
for k, (name, what) in MAP.items():
    body = (src / f"benoit_chick_2006_{k}.csv").read_text(encoding="utf-8").split("\n", 1)[1]
    head = (
        "# Digitized from the vector paths of Benoit & Chick, 'Computer Simulation of the Acoustic Impedance of\n"
        "# Modern Orchestral Horns', ParCo 2005, NIC Series 33, pp. 423-430 (2006). " + what + ".\n"
        "# Log axis read from the figure's ticks; broken lines are sampled only where a dash or dot is drawn.\n"
        "# The line style was told apart by the paths' dash lengths (0.26 pt dots, 0.66 pt dashes).\n"
    )
    (dst / f"benoit_chick_2006_{name}.csv").write_text(head + body, encoding="utf-8", newline="\n")
    print(name, body.count("\n"))
