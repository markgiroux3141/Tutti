"""The harp as data for the Rust engine (docs/strings/HARP_RUST_PLAN.md HR2).

The strings are the config itself (``config/strings/harp/atlantide.json``, which Rust reads); the
body and its radiation are fitted and solved in Python (the FE board, the BEM box: minutes to
hours, cached) and frozen here as what the engine needs at run time:

- ``body.json``: the body's modes (frequency, damping ratio), each string's two ports (the
  in-plane end on the board's normal, the sideways end through the eyelet: ``coupled.ports``)
  and its axial port (``coupled.axial_ports``), and the air;
- ``transfer_<mic>.bin`` with ``transfer_<mic>.json``: the radiation from every body mode to a
  microphone on the 10 Hz grid, the propagation to the box's middle taken out
  (``Radiation.transfer_modes``: complex, frequency-major, re / im interleaved, little-endian
  f64), and that distance (``r_ref_m``);
- ``leans.json`` (``--directions``, HR5): the harp heard from every side in a room, as the
  strings are (a lean per body mode, ``tutti.strings.violin.directivity``): each body mode's
  pattern at its own frequency, nine channels (``tutti.rooms.directivity``'s W ... U, SN3D) in
  the player's frame (x forward, toward the audience; y to the player's left; z up), normalized
  so the listening microphone's direction is the take's own sound.

    python -m tutti.strings.harp.spec --freeze [--directions]  -> config/strings/harp/frozen/

**The leans** (design, provisional until heard). The BEM box's pressure from each mode at
``N_DIRECTIONS`` directions (a Fibonacci sphere) ``R_DIRECTIONS_M`` from the box's middle, at the
mode's own frequency. The box is 1.7 m long: above a few hundred hertz its modes' patterns are
not a point's (their phase across directions is the sources' path differences), so a coherent fit
to order 2 would lose most of their power to the higher orders. The lean is fitted to the
pattern's magnitude instead (least squares on the nine functions), then divided by its own value
toward the listening microphone. Toward any direction a mode then sends its listening sound times
a smooth gain; the phases between directions are the room's.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from tutti.core.common import REPO
from tutti.strings.harp import body as hb
from tutti.strings.harp import coupled as hc
from tutti.strings.harp import radiation as hr

OUT = REPO / "config" / "strings" / "harp" / "frozen"
FS = 48_000.0


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def transfer(rad: hr.Radiation, b: hb.BodyModes, name: str, out: Path = OUT) -> dict:
    """Freeze one microphone's transfer from the body's modes (``transfer_<name>``)."""
    t = rad.transfer_modes(b)  # (F_grid, n_modes) complex
    flat = np.empty(t.size * 2)
    flat[0::2] = t.real.ravel()
    flat[1::2] = t.imag.ravel()
    raw = flat.astype("<f8").tobytes()
    (out / f"transfer_{name}.bin").write_bytes(raw)
    head = {
        "name": name,
        "kind": rad.kind,
        "mic_world_m": [float(x) for x in np.ravel(rad.mic_world)],
        "df_hz": hr.DF_GRID_HZ,
        "n_grid": int(t.shape[0]),
        "n_modes": int(t.shape[1]),
        "r_ref_m": float(rad.r_ref),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    _write(out / f"transfer_{name}.json", json.dumps(head, indent=1))
    return head


N_DIRECTIONS = 64
R_DIRECTIONS_M = 2.1  # the listening microphone's distance (TU Berlin's array radius)
LEAN_MAX = 10.0  # a mode's lean toward any side, at most (+20 dB re the listening direction)


def fibonacci(n: int) -> np.ndarray:
    """``n`` directions spread evenly on the sphere (unit vectors, (n, 3))."""
    i = np.arange(n) + 0.5
    z = 1.0 - 2.0 * i / n
    r = np.sqrt(1.0 - z * z)
    a = math.pi * (1.0 + math.sqrt(5.0)) * i
    return np.stack([r * np.cos(a), r * np.sin(a), z], axis=1)


def player_to_world(u: np.ndarray) -> np.ndarray:
    """The player's frame (x forward, y left, z up) in the harp's world (X toward the board's side,
    the audience; Y up; Z across): X = x, Y = z, Z = -y. Provisional: model knowledge (the
    harpist sits behind the box, the board toward the audience; which side the column is on is
    the sign of Z, not checked)."""
    u = np.atleast_2d(u)
    return np.stack([u[:, 0], u[:, 2], -u[:, 1]], axis=1)


def leans(b: hb.BodyModes, verbose: bool = False) -> dict:
    """Each body mode's nine channels re its sound toward the listening microphone."""
    from tutti.rooms import directivity as rd

    place = hr.Placement.from_config()
    c = place.to_world(hr.box().middle)[0]
    dirs = fibonacci(N_DIRECTIONS)
    mics = c + R_DIRECTIONS_M * player_to_world(dirs)
    lw = hr.listening_mic() - c
    u_l = np.array([lw[0], -lw[2], lw[1]]) / np.linalg.norm(lw)  # world -> player
    y = rd.harmonics(dirs)  # (D, 9)
    y_l = rd.harmonics(u_l[None])[0]
    n_src = hr.N_SRC_PATCH + hr.N_HOLES + hb.N_SRC
    if b.rad_volume.shape[1] != n_src:
        raise ValueError("a body with the shell: its leans are not built")
    f = b.f_hz
    out = np.zeros((f.size, 9))
    for lo in range(0, f.size, 24):  # memory: (F, panels, D) complex
        sl = slice(lo, lo + 24)
        g = hr.source_green("box", mics, f[sl], verbose=verbose and lo == 0)  # (F, S, D)
        for j, m in enumerate(range(f.size)[sl]):
            a = np.abs(b.rad_volume[m] @ g[j])  # (D,)
            if not np.any(a > 0.0):  # a mode that doesn't radiate (no volume velocity)
                continue
            fit, *_ = np.linalg.lstsq(y, a, rcond=None)
            toward = float(fit @ y_l)
            floor = float(np.mean(a)) / LEAN_MAX
            out[m] = fit / max(toward, floor)
        if verbose:
            print(f"  leans: modes {lo}-{min(lo + 24, f.size)} of {f.size}", flush=True)
    return {
        "source": "tutti.strings.harp.spec.leans (the BEM box, the magnitude's fit; design)",
        "channels": list(rd.CHANNELS),
        "frame": "the player's: x forward (the audience), y left, z up",
        "directions": N_DIRECTIONS,
        "r_m": R_DIRECTIONS_M,
        "listening_direction": u_l.tolist(),
        "leans": out.tolist(),
    }


def freeze(out: Path = OUT) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    b = hb.modes(None, hb.Setup(), 0, hc._BODY)
    body = {
        "source": "tutti.strings.harp.spec (body.modes, coupled.ports / axial_ports)",
        "f_hz": b.f_hz.tolist(),
        "zeta": b.zeta.tolist(),
        "ports": hc.ports(b).tolist(),  # (94, n_modes)
        "axial_ports": hc.axial_ports(b).tolist(),  # (47, n_modes)
        "rho_air": hb.RHO_AIR,
        "c_air": hb.C_AIR,
        "two_pi": 2 * math.pi,
    }
    _write(out / "body.json", json.dumps(body))
    head = transfer(hc.listening(FS), b, "listening", out)
    return {"body_modes": int(b.f_hz.size), "listening": head}


PLAYER = REPO / "config" / "strings" / "harp" / "player.json"


def freeze_player(out: Path = PLAYER) -> dict:
    """The harpist as the composer's session reads it (``crates/tutti-session`` ``harp.rs``): the
    habits (``player.Habits()``, the drift's degree among them) and the harp as tuned
    (``coupled.HARP_TUNING``: seed 0's scatter of ``TUNING_SCATTER_CENTS``)."""
    from dataclasses import asdict

    from tutti.strings.harp import player as hp

    got = {
        "player": "harp",
        "source": "python -m tutti.strings.harp.spec --player (tutti/strings/harp/player.py "
        "Habits, coupled.HARP_TUNING)",
        "habits": asdict(hp.Habits()),
        "tuning_seed": 0,
        "tuning_scatter_cents": hc.TUNING_SCATTER_CENTS,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    _write(out, json.dumps(got, indent=1) + "\n")
    return got


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--directions", action="store_true", help="the room's leans too (HR5)")
    ap.add_argument("--player", action="store_true", help="config/strings/harp/player.json (HR4)")
    a = ap.parse_args()
    if a.player:
        print(json.dumps(freeze_player(), indent=1))
    if a.freeze:
        print(json.dumps(freeze(), indent=1))
    if a.directions:
        OUT.mkdir(parents=True, exist_ok=True)
        b = hb.modes(None, hb.Setup(), 0, hc._BODY)
        got = leans(b, verbose=True)
        _write(OUT / "leans.json", json.dumps(got))
        lv = np.array(got["leans"])
        print(f"leans: {lv.shape}, W median {np.median(lv[:, 0]):.3f}")


if __name__ == "__main__":
    main()
