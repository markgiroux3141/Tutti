"""Tutti: orchestral instruments simulated from their physics and played by modelled players.

Families (docs/ARCHITECTURE.md): ``woodwind`` (the reeds' and the flute's bores, ``air.py`` the
shared engine), ``brass`` (lips, valves, the bell), ``strings`` (``strings.violin``), ``voice``
(parked), the shared ``performance`` (scores, interpretation, measured players), ``core``
(rate, notes, seeding, loudness-matched output, the reference recordings, the Rust build check)
and ``acoustics`` (the body-of-revolution BEM the trumpet's bell uses).
"""

__version__ = "0.1.0"
