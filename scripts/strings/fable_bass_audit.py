"""Audit numbers for docs/fable/BASS_TONE_FABLE.md (question 4): the model body's radiativity
against GBA08 Fig. 8 (the same 5-string bass as the admittance: bridge force to sound pressure in
the hall, third octaves, relative), the bow forces against Schelleng's limits, the bridge, the
thermal contact, the radiating areas after the fitted law.

GBA08 Fig. 8's values here were read by eye off the printed figure (+-2 dB, "Hall / Bass on Pad" and
"Hall / Bass on Floor"): provisional, to be digitized before anything is fitted to them.

    OPENBLAS_NUM_THREADS=1 .venv/Scripts/python.exe scripts/strings/fable_bass_audit.py
"""

from __future__ import annotations

import math

import numpy as np

# provisional: read by eye off GBA08 Fig. 8 (cache/sources/bowed_strings/double_bass/
# guettler_buen_askenfelt_2008_double_bass_stage_floor_in_depth.pdf, p. 7), dB, relative
GBA08_FIG8_HZ = (40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500)
GBA08_FIG8_PAD = (-26, -8, 6, 6.5, 7, 5, 1, 6, 1, 4, 10, 10.5)
GBA08_FIG8_FLOOR = (-23, -10, 5, 7, 9, 5, -2, 5, 1, 3.5, 5, 11)


def main() -> None:
    from tutti.strings.bass import bass as db
    from tutti.strings.violin import body as bd
    from tutti.strings.violin import cello as ce
    from tutti.strings.violin import thermal as th

    b = db.body()
    f = np.geomspace(30, 700, 6000)
    r2 = np.abs(bd.radiativity(b, f)) ** 2
    ours = np.array(
        [
            10 * np.log10(r2[(f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6))].mean())
            for c in GBA08_FIG8_HZ
        ]
    )
    src = 0.5 * (np.array(GBA08_FIG8_PAD) + np.array(GBA08_FIG8_FLOOR))
    ref = np.array(GBA08_FIG8_HZ) >= 200
    ours -= ours[ref].mean()
    src = src - src[ref].mean()
    print("radiativity, third octaves, each re its own mean over 200-500 Hz (dB)")
    print("   Hz   GBA08 Fig. 8 (by eye)   the model (today's law)   model - source")
    for c, s, o in zip(GBA08_FIG8_HZ, src, ours, strict=True):
        print(f"  {c:4}   {s:+6.1f}                  {o:+6.1f}                    {o - s:+6.1f}")
    z = db.impedances()
    v, sp, fo, x = db.DYNAMICS_POINTS[1]
    print(f"\nmf: speed {sp} m/s, bow at {x * 1e3:.0f} mm (beta {x / db.LENGTH_M:.3f} open)")
    for s, name in enumerate("EADG"):
        fn = fo * db.force_scale()[s]
        beta = x / db.LENGTH_M
        print(f"  {name}: {fn:.1f} N, {fn / sp:.0f} N s/m, N beta / (Z v) {fn * beta / (z[s] * sp):.2f};"
              f" Schelleng's maximum 2 Z v / (dmu beta): {2 * z[s] * sp / (0.4 * beta):.0f} N (the curve's 0.8 - 0.4),"
              f" {2 * z[s] * sp / (1.1 * beta):.0f} N (g04's 1.2 - 0.1)")  # fmt: skip
    print(f"the bridge's top: bass {db.BRIDGE_KG * 1e3:.0f} g at {db.BRIDGE_HZ:.0f} Hz Q {db.BRIDGE_Q}; cello"
          f" {ce.BODY.bridge_mass_kg * 1e3:.1f} g at {ce.BODY.bridge_f_hz:.0f} Hz Q {ce.BODY.bridge_q}")  # fmt: skip
    y = bd.admittance(b, np.array([500.0, 1000.0, 2000.0, 4000.0]))
    print("  |Y| at 0.5 / 1 / 2 / 4 kHz:", " ".join(f"{abs(v) * 1e3:.2f}" for v in y), "mm/s/N; a 60 g mass alone:",
          " ".join(f"{1e3 / (2 * math.pi * fr * db.BRIDGE_KG):.2f}" for fr in (500, 1000, 2000, 4000)))  # fmt: skip
    for name, force, speed in (("violin", th.REFERENCE_FORCE_N, 0.2), ("cello", ce.THERMAL_FORCE_N, ce.THERMAL_SPEED_M_S),
                               ("bass", db.THERMAL_FORCE_N, db.THERMAL_SPEED_M_S)):  # fmt: skip
        k = th.kernel(force_n=force, bow_speed_m_s=speed)
        print(f"thermal contact, {name}: one disc for {force} N, radius {th.CONTACT_RADIUS_1N_M * math.sqrt(force) * 1e6:.0f} um,"
              f" {k.k_per_m_s:.0f} K per m/s of mu |dv|")  # fmt: skip
    g = db.grids()
    print(
        "the ribbon's contact points per string (18 mm, two grid spacings apart):",
        [min(4, int(db.RIBBON_WIDTH_M / (2 * gi.h)) + 1) for gi in g],
        "grid spacing mm",
        [round(gi.h * 1e3, 2) for gi in g],
    )
    modes = bd.unit_modes(db.BODY, db.BODY_UNIT)
    ar = db.radiating_areas(modes, db.RADIATION)
    print(
        "radiating areas under today's law (m^2):",
        ", ".join(f"{m.name} {a:+.3f}" for m, a in list(zip(modes, ar, strict=True))[:4]),
    )
    st = [(m.f_hz, abs(a)) for m, a in zip(modes, ar, strict=True) if m.name.startswith("m")]
    print("  statistical modes' rms area:", ", ".join(
        f"{lo}-{hi} Hz {np.sqrt(np.mean(np.square([a for fr, a in st if lo <= fr < hi]))):.3f}"
        for lo, hi in ((140, 300), (300, 600), (600, 1200), (1200, 2400), (2400, 4800))))  # fmt: skip


if __name__ == "__main__":
    main()
