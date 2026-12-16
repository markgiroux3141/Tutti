# ruff: noqa
"""Copy the digitized curves into the sources folder with a source header."""

import pathlib
import sys

src = pathlib.Path(sys.argv[1])
dst = pathlib.Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)

lines = (src / "benoit_fig1.csv").read_text(encoding="utf-8").splitlines()
keep = []
for ln in lines:
    if ln.startswith("mechanical,"):
        _, x, r, _ = ln.split(",")
        if 900 < float(x) < 1200 and abs(float(r) - 91.30) < 0.01:
            continue  # the legend's sample line
    keep.append(ln)
(dst / "benoit_chick_2006_fig1_paxman40_bflat_bore.csv").write_text(
    "\n".join(keep) + "\n", encoding="utf-8", newline="\n"
)
print("benoit rows", len(keep))
for k in ("fig4_open_F_hand", "fig4_open_F_nohand", "fig5_open_Bb_hand", "fig5_open_Bb_nohand"):
    body = (src / f"dell_2010_{k}.csv").read_text(encoding="utf-8")
    head = (
        "# Dell, James, Davidson & Wolfe, ISMA 2010, 'The effect of hand and mute on the impedance\n"
        f"# spectra of the horn': the vector path of {k} (Yamaha 668 double horn, Marcinkiewicz 7\n"
        "# mouthpiece, room temperature, dry air). Axes read from the figure's ticks; step 1.35 Hz.\n"
        "# z in MPa s m^-3 (the figure's linear axis).\n"
    )
    out = dst / f"dell_2010_{k.lower()}.csv"
    out.write_text(head + body, encoding="utf-8", newline="\n")
    print(out.name, body.count("\n"))
