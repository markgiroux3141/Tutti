"""Shared by the join's studies: the horn's player on the adopted fit (the config as it is) or on
the one-width fit kept beside it (reports/brass/horn/dynamics/config_horn_narrow.json and
config_horn_slurs_narrow.json), per process."""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "brass"))

from tutti.brass import horn_lab as lab  # noqa: E402
from tutti.brass import horn_player as hp  # noqa: E402

DYN = ROOT / "reports" / "brass" / "horn" / "dynamics"
_OWN: dict = {}


def use(which: str) -> None:
    """``adopted``: the config as written; ``narrow``: the one-width fit."""
    assert lab.LIP_NAME == "horn", lab.LIP_NAME
    if not _OWN:
        _OWN["cfg"] = hp.config()
        _OWN["slurs"] = hp.slurs()
        _OWN["ncfg"] = json.loads((DYN / "config_horn_narrow.json").read_text(encoding="utf-8"))
        _OWN["nslurs"] = json.loads(
            (DYN / "config_horn_slurs_narrow.json").read_text(encoding="utf-8")
        )["hands"]
    narrow = which == "narrow"
    hp._CONFIG["horn"] = _OWN["ncfg" if narrow else "cfg"]
    hp._SLURS["horn"] = _OWN["nslurs" if narrow else "slurs"]
