"""How a cover meets its hole: the soft landing (2026-12-06; docs/woodwind/WOODWIND_PLAN.md,
"The fingers' clicks").

``air.perform`` moves each finger or pad as a rigid body that speeds up into the hole, and the
open area is the curtain 2 pi b h under it, capped at the hole's own. So the area only starts to
shrink in the last millimetres of travel, which the finger crosses at full speed: the hole goes
from open to sealed in about 1 ms, with a corner at the seal. The bore answers the step with a
broadband wave between the hole and the mouthpiece, radiated mostly by the bell.
- **Measured on the clarinet:** +17 to +25 dB over the note's 6-16 kHz at every closing in a slur,
  10-15 ms after the key. URMP's five solo clarinettists show 0.2-0.9 such events per 10 s; our
  K. 622 takes showed 7.6-27.
- **What it isn't:**
  - the reed's roll onto the lay: it only darkens the note so that the same click stands out;
  - the flute's cause: the pad gap's viscous resistance (``jet.PAD_GAP_VISCOUS``) changed nothing
    here.
- **The oboe:** the same at pp and on some mf closings (+11 to +21 dB), mostly masked by its
  brighter tone.

A real fingertip's pulp, or a pad's leather, meets the rim and seals over a short time. Here each
hole's open area passes through a critically damped second-order low-pass (time constant
``SEAL_S``):
- **The corner:** rounded, with no overshoot.
- **A held fingering:** constant, so unchanged bit for bit (the tunings' steady notes too).
- **Every move:** delayed by about 2 ``SEAL_S``, 1 ms.

Scratch probes, 2026-12-06:
- **The clarinet's slur:** closings from -41..-35 dB to -58..-55 (the note's own floor -60), tone
  bands within 0.5 dB below 8 kHz.
- **The clarinet's K. 622:** every take still in tune with no audit fault. II b1-8 take 2: the
  clicks at slurred changes 6 -> 0. The 10 left are tongued attacks, a separate fault.

**The clarinet only** (``clarinet.perform``). The oboe was tried and left out:
- **What it gained:** K. 314 b82-90's clicks at slurs 6 -> 0 and at tongued changes 39 -> 14. Most
  of that came from its octave vents.
- **What it broke:** bar 83's F#5, slurred down from D6, the design's weakest note, went "lost" in
  both takes.
- **The variants tried:** softening closings only, or 0.25 ms, still broke it. Leaving the keyed
  vents (radius under 1.5 mm) hard kept it, but also kept most of the tongued changes' clicks
  (32).
- **The decision:** the user's call (2026-12-06), the clarinet being the worst offender.

``SEAL_S`` is provisional: model knowledge (a fingertip sealing over a fraction of a ms to a few
ms). 0.5, 1, 2 and 4 ms all removed the clicks equally; 0.5 ms was chosen by the user's ear
(2026-12-06).
"""

from __future__ import annotations

import numpy as np
from scipy import signal

from tutti.woodwind.air import FS_SIM

SEAL_S = 0.5e-3


def soft_landing(area_m2: np.ndarray, tau_s: float = SEAL_S, fs: float = FS_SIM) -> np.ndarray:
    """Each column of ``area_m2`` (n samples x holes) through w^2 / (s + w)^2, w = 1 / tau_s
    (bilinear at ``fs``, causal, started at rest on the first sample). Constant columns are
    returned as they are; ``tau_s`` 0 returns the input."""
    area = np.asarray(area_m2, dtype=float)
    if tau_s <= 0:
        return area
    w = 1.0 / tau_s
    b, a = signal.bilinear([w * w], [1.0, 2.0 * w, w * w], fs=fs)
    zi = signal.lfilter_zi(b, a)
    out = area.copy()
    for k in range(area.shape[1]):
        col = area[:, k]
        if np.all(col == col[0]):
            continue
        out[:, k], _ = signal.lfilter(b, a, col, zi=zi * col[0])
    return np.clip(out, 0.0, None)


def land_softly(ctl, tau_s: float = SEAL_S):
    """``ctl.hole_area_m2`` soft-landed, in place (``air.Controls`` or its subclasses); returns
    ``ctl``."""
    ctl.hole_area_m2 = soft_landing(ctl.hole_area_m2, tau_s)
    return ctl
