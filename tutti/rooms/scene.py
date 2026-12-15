"""A recording scene: a room, the instruments placed and turned in it, microphones placed and
aimed, and the clean recording of it (docs/rooms/ROOM_PLAN.md).

A **source** is an instrument where its player sits: its signal is the sound pressure it sends
out, in pascals 1 m away, as the instruments make it (no level is set here: the balance between
the players is their own). Three kinds:

- one channel and no pattern: the same in every direction (the woodwinds for now);
- one channel and a `pattern` (a `tutti.rooms.directivity.Directivity` and its aim): the
  channel is the sound on the pattern's axis (a brass bell);
- four channels **W, X, Y, Z in the room's frame**: toward the unit vector u the instrument
  sends W + u . (X, Y, Z) (the bowed strings, `tutti.strings.violin.directivity`; `seated`
  turns an instrument's own channels by how it is held and where its player faces);
- nine channels **W, X, Y, Z, V, T, R, S, U**: the four and the order-2 functions of u
  (docs/rooms/SECOND_ORDER_PLAN.md "The convention", `tutti.rooms.directivity.order2`).

The room is linear, so a four-channel source is four sources in one place, an omni fed W and a
dipole along each of the room's axes fed X, Y and Z (a nine-channel one adds an order-2
pattern for each of V-U, `directivity.Order2`): each reflection leaves the instrument in its
own direction and so carries its own mix of the channels. The responses depend on the place
only; turning a player changes the signals, not the room (and a player who sways while playing
is a rotation that changes in time: not built).

A **microphone** is a point with a first-order pattern and a flat response
(`tutti.rooms.entries.ideal_table`): no capsule's body, no circuit. Its print is the pressure it
picks up, in pascals. The microphones and preamplifiers stay in VST Experiments until their
chains are imported (docs/port/ORCHESTRA_REPO_PLAN.md OS2).

`render` writes the stereo mix of the microphones' prints panned, at -20 LUFS (every listening
file's level), with the gain that took it there in the summary: the prints keep their pascals
up to that one gain. `tutti.rooms.measures` measures the room itself from a response.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from dataclasses import field as attribute
from pathlib import Path

import numpy as np

from tutti.core.common import FS, LUFS_TARGET, REPO
from tutti.rooms import entries, gpu, presets
from tutti.rooms.directivity import ORDER2, Dipole, Order2, from_q, q_matrix
from tutti.rooms.field import Field, which_engine
from tutti.rooms.polyroom import PolyRoom
from tutti.rooms.shoebox import SURFACES, Shoebox, aim_vector
from tutti.rooms.shoebox import Mic as RoomMic
from tutti.rooms.shoebox import responses as room_responses

P_REF = 20e-6
RESPONSES = REPO / "cache" / "rooms" / "responses"
RESPONSES_KEEP = 24  # scenes' responses kept (tens of MB each)
# the modules a response is computed by: their bytes key the cache
RESPONSE_CODE = (
    "air", "shoebox", "polyroom", "wave", "diffraction", "directivity", "materials", "gpu",
    "entries", "field",
)  # fmt: skip
AXES = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
# an order-2 channel's seed: its own range beside the order-1 channels' 1000 s + 8 si + ci, so
# the four keep their seeds (and their tails) and no two channels of a scene share one
ORDER2_SEEDS = 500


@dataclass
class Source:
    """An instrument in the room (the module's doc): `signal` (n,), (4, n) or (9, n) at the
    scene's rate, Pa at 1 m."""

    name: str
    position_m: np.ndarray
    signal: np.ndarray
    pattern: tuple | None = None

    def __post_init__(self):
        self.position_m = np.asarray(self.position_m, float)
        self.signal = np.atleast_2d(np.asarray(self.signal, float))
        if self.signal.shape[0] not in (1, 4, 9):
            raise ValueError(
                f"source {self.name}: one channel, four (W, X, Y, Z) or nine (W-Z, V, T, R, S, U)"
            )
        if self.pattern is not None and self.signal.shape[0] != 1:
            raise ValueError(f"source {self.name}: a pattern goes with one channel")


@dataclass
class Mic:
    """A clean microphone: a first-order pattern (`entries.PATTERNS`, or its pressure share)
    aimed `azimuth_deg` counterclockwise from +x and `elevation_deg` up; `pan` -1 left to 1
    right in the mix."""

    name: str
    position_m: np.ndarray
    azimuth_deg: float = 0.0
    elevation_deg: float = 0.0
    pattern: str | float = "omni"
    pan: float = 0.0

    def __post_init__(self):
        self.position_m = np.asarray(self.position_m, float)


@dataclass
class Scene:
    """`room`: a room block (`room_from`: a preset's name, or its keys). `ism_s`: a shoebox's
    image sources reach this far in time. `wave_crossover_hz`: the wave solver below it (None:
    off). `tail_s`: the responses' length (None: 1.1 of the longest reverberation time).
    `field`: a big room's field in a shoebox (`tutti.rooms.field.Field`: late reflections
    exact by their order, walls that scatter, the late field by direction, nine bands)."""

    name: str
    room: dict
    sources: list[Source]
    mics: list[Mic]
    fs: int = FS
    ism_s: float = 0.08
    seed: int = 0
    tail_s: float | None = None
    wave_crossover_hz: float | None = None
    field: Field | None = None
    _built: object = attribute(default=None, repr=False)

    def built(self):
        if self._built is None:
            self._built = room_from(self.room)
        return self._built


def room_from(spec: dict | str):
    """The room of a room block: `{preset: NAME}` (config/rooms/, with any key replaced), a
    shoebox `{dims_m, materials}` or a floor plan `{floor_m, ceiling, materials, objects}`
    (VST Experiments' scene format: docs/rooms/ROOM_LOOP_PLAN.md R3, R6, R7, R11)."""
    r = presets.resolve({"preset": spec} if isinstance(spec, str) else spec)
    m = r["materials"]
    if "floor_m" in r:
        ce = r.get("ceiling") or {}
        return PolyRoom(
            [[float(x), float(y)] for x, y in r["floor_m"]],
            ce.get("type", "flat"),
            float(ce.get("height_m", 3.0)),
            None if ce.get("peak_m") is None else float(ce["peak_m"]),
            float(ce.get("axis_deg", 0.0)),
            int(ce.get("facets", 8)),
            m["walls"],
            m["floor"],
            m["ceiling"],
            float(r.get("temp_c", 20.0)),
            float(r.get("rh_percent", 50.0)),
            {str(k): str(v) for k, v in (m.get("faces") or {}).items()},
            list(r.get("objects") or []),
        )
    mats = (m["walls"],) * 4 + (m["floor"], m["ceiling"]) if "walls" in m else None
    room = Shoebox(
        tuple(float(x) for x in r["dims_m"]),
        mats or tuple(m[s] for s in SURFACES),
        float(r.get("temp_c", 20.0)),
        float(r.get("rh_percent", 50.0)),
    )
    if r.get("objects"):  # objects need the polygon room: the shoebox as its rectangle
        from tutti.rooms.wave import poly_of

        room = poly_of(room, list(r["objects"]))
    return room


def seated(channels: np.ndarray, frame: np.ndarray) -> np.ndarray:
    """An instrument's own W, X, Y, Z (4, n), or the nine with V, T, R, S, U (9, n), as the
    room's: `frame` (3, 3) holds the instrument's axes in the room's frame as its columns, so
    toward the room direction u the sound W + u . (frame (X, Y, Z)) + u^T (frame Q frame^T) u is
    the instrument's toward frame^T u (Q the order-2 channels' symmetric traceless matrix,
    `directivity.q_matrix`; a frame is a rotation)."""
    ch = np.asarray(channels, float)
    f = np.asarray(frame, float)
    first = np.vstack([ch[:1], f @ ch[1:4]])
    if ch.shape[0] == 4:
        return first
    if ch.shape[0] != 9:
        raise ValueError(f"seated: four channels or nine, not {ch.shape[0]}")
    q = q_matrix(ch[4:])  # (n, 3, 3)
    return np.vstack([first, from_q(f @ q @ f.T)])


def facing(azimuth_deg: float, hold: np.ndarray | None = None) -> np.ndarray:
    """The frame of an instrument whose player faces `azimuth_deg` (counterclockwise from the
    room's +x, seen from above): `hold` is the instrument's axes in its player's own frame (the
    player looks along +x, z up, +y to the player's left: `tutti.strings.directivity_kinds`
    `Kind.hold()`), None the player's frame itself."""
    a = np.radians(azimuth_deg)
    rz = np.array([[np.cos(a), -np.sin(a), 0.0], [np.sin(a), np.cos(a), 0.0], [0.0, 0.0, 1.0]])
    return rz if hold is None else rz @ np.asarray(hold, float)


def _parts(scene: Scene) -> tuple[list, list, list, list]:
    """The scene's sources as the room engine's: places, patterns, seeds, and per engine source
    (the scene's source, its channel)."""
    places, patterns, seeds, rows = [], [], [], []
    for si, s in enumerate(scene.sources):
        for ci in range(s.signal.shape[0]):
            places.append(s.position_m)
            if ci == 0:
                patterns.append(s.pattern)
            elif ci < 4:
                patterns.append(Dipole(AXES[ci - 1]))
            else:
                patterns.append(Order2(ORDER2[ci - 4]))
            # each channel's late field is its own: a reflection's share of X is not its share
            # of W, and after many reflections the two are unrelated (the channels' functions
            # are orthogonal over the sphere, so the unrelated fields' powers add up to the
            # source's own)
            if ci < 4:
                seeds.append(1000 * scene.seed + 8 * si + ci)
            else:
                seeds.append(1000 * scene.seed + ORDER2_SEEDS + 8 * si + ci - 4)
            rows.append((si, ci))
    if len(set(seeds)) != len(seeds):  # past ~60 players the two ranges would meet
        raise ValueError(f"scene {scene.name}: too many sources for one seed per channel")
    return places, patterns, seeds, rows


def _room_mics(scene: Scene) -> list[RoomMic]:
    tables = {}
    out = []
    for m in scene.mics:
        if m.pattern not in tables:
            tables[m.pattern] = entries.ideal_table(m.pattern, scene.fs)
        out.append(
            RoomMic(m.position_m, aim_vector(m.azimuth_deg, m.elevation_deg), tables[m.pattern])
        )
    return out


def _key(scene: Scene, room, places, patterns, seeds, mics: list[RoomMic], kw: dict) -> str:
    """The responses' cache key: everything the room engine reads (the room, the places, the
    patterns, the microphones, the settings, the backend) and the code it runs. Not the
    sources' signals: the room is linear."""
    h = hashlib.sha256()
    here = Path(__file__).parent
    for f in RESPONSE_CODE:
        h.update((here / f"{f}.py").read_bytes())
    backend = gpu.backend()
    mod = gpu.module()
    # the tails (and a traced field's rays) are roomsim's or the Python references
    # (`field.ENGINE`)
    traced_by = which_engine()

    def pat(p):
        if p is None:
            return None
        if isinstance(p, Dipole):
            return ["dipole", list(p.axis)]
        if isinstance(p, Order2):
            return ["order2", p.channel]
        d, aim = p
        table = hashlib.sha256(np.ascontiguousarray(d.table).tobytes()).hexdigest()
        return [table, float(d.centre_offset_m), float(d.cap_radius_m), np.asarray(aim).tolist()]

    data = {
        "room": presets.resolve(scene.room),
        "places": [np.asarray(p).tolist() for p in places],
        "patterns": [pat(p) for p in patterns],
        "seeds": seeds,
        "mics": [[m.position_m.tolist(), m.aim.tolist(), m.table.kind] for m in mics],
        "fs": scene.fs,
        "kw": kw,
        "field": scene.field.key() if scene.field is not None else None,
        "field_by": traced_by,
        "backend": backend,
        "roomsim": getattr(mod, "SOURCE_HASH", None)
        if backend != "numpy" or traced_by == "rust"
        else None,
    }
    h.update(json.dumps(data, sort_keys=True, default=str).encode())
    return h.hexdigest()[:32]


def responses(scene: Scene, log=None) -> tuple[np.ndarray, list]:
    """The room's responses from every source's channel to every microphone, (engine sources,
    mics, samples): the pressure a microphone prints per pascal at 1 m of the channel, and per
    row (the scene's source, its channel). From cache/rooms/responses/ while the room, the
    places, the microphones and the code are unchanged."""
    room = scene.built()
    places, patterns, seeds, rows = _parts(scene)
    mics = _room_mics(scene)
    for s in scene.sources:
        for m in scene.mics:
            if np.linalg.norm(s.position_m - m.position_m) < entries.MIN_DISTANCE_M:
                raise ValueError(f"{m.name} is within {entries.MIN_DISTANCE_M} m of {s.name}")
    kw = {
        "ism_s": scene.ism_s,
        "length_s": scene.tail_s,
        "wave": scene.wave_crossover_hz and {"crossover_hz": float(scene.wave_crossover_hz)},
    }
    path = RESPONSES / f"{_key(scene, room, places, patterns, seeds, mics, kw)}.npy"
    if path.exists():
        try:
            h = np.load(path)
            os.utime(path)  # the newest: kept longest
            if log:
                log("room responses: from the cache (the room and its places unchanged)")
            return h, rows
        except (OSError, ValueError):
            pass  # a torn file: compute it again
    directivity = patterns if any(p is not None for p in patterns) else None
    h = room_responses(
        room, places, mics, scene.fs,
        seeds=seeds, directivity=directivity, field=scene.field, log=log, **kw,
    )[:, :, 0, :]  # a clean microphone's two entries are one output  # fmt: skip
    try:
        RESPONSES.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(f".{os.getpid()}.tmp.npy")
        np.save(tmp, h.astype(np.float32))
        os.replace(tmp, path)
        old = sorted(RESPONSES.glob("*.npy"), key=lambda p: p.stat().st_mtime, reverse=True)
        for p in old[RESPONSES_KEEP:]:
            p.unlink(missing_ok=True)
        h = np.load(path)  # what a later run reads
    except OSError:
        pass  # a cache is a convenience: never fail a render over it
    return h, rows


def _fftconv(x: np.ndarray, h: np.ndarray, n_out: int) -> np.ndarray:
    m = 1 << int(np.ceil(np.log2(len(x) + len(h))))
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(h, m), m)[:n_out]
    return np.pad(y, (0, n_out - len(y)))


def prints(scene: Scene, log=None) -> np.ndarray:
    """What each microphone picks up of each source, (sources, mics, samples), Pa: the source's
    channels each through its response, summed."""
    h, rows = responses(scene, log)
    n = max(s.signal.shape[1] for s in scene.sources) + h.shape[-1]
    p = np.zeros((len(scene.sources), len(scene.mics), n))
    for k, (si, ci) in enumerate(rows):
        x = scene.sources[si].signal[ci]
        if not np.any(x):
            continue
        for mi in range(len(scene.mics)):
            p[si, mi] += _fftconv(x, h[k, mi], n)
    return p


def balance(pan: float) -> tuple[float, float]:
    """A print's gains in the mix's left and right: full to its own side, falling to nothing
    on the other at a hard pan (a balance, not a pan law: a pair panned hard is the pair)."""
    p = min(max(pan, -1.0), 1.0)
    return min(1.0, 1.0 - p), min(1.0, 1.0 + p)


def level_db_spl(x: np.ndarray) -> float:
    """A print's rms over its whole length, dB SPL."""
    return float(20 * np.log10(max(np.sqrt(np.mean(np.square(x))), 1e-30) / P_REF))


def stereo(p: np.ndarray, mics: list[Mic]) -> np.ndarray:
    """The prints (mics, samples) of `mics` panned into (samples, 2)."""
    out = np.zeros((p.shape[-1], 2))
    for mi, m in enumerate(mics):
        gl, gr = balance(m.pan)
        out[:, 0] += gl * p[mi]
        out[:, 1] += gr * p[mi]
    return out


def render(
    scene: Scene,
    out_dir: Path | str,
    mixes: dict[str, list[str]] | None = None,
    solo: tuple | list = (),
    gain: float | None = None,
    summary_file: bool = True,
    log=None,
) -> dict:
    """The scene recorded. Each of `mixes` (a file's name: the microphones in it; None: one mix
    of them all, named as the scene) is `<out>/<name>.wav`, its microphones' prints panned, at
    -20 LUFS: each mix by one gain of its own (`gain`: that gain for every mix instead, for
    files whose difference in level is the thing heard). For a mix named in `solo`, each
    source alone through the same microphones at the mix's gain, `<name>__<source>.wav` (they
    sum to the mix). Returns the summary, written to `<out>/<scene>.json`: the gains, each
    microphone's level in dB SPL and each source's level at it."""
    import pyloudnorm
    import soundfile as sf

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    p = prints(scene, log)
    names = [m.name for m in scene.mics]
    summary = {
        "scene": scene.name,
        "fs": scene.fs,
        "seconds": round(p.shape[-1] / scene.fs, 3),
        "mixes": {},
        "mics": {
            m.name: {
                "pan": m.pan,
                "pattern": m.pattern,
                "level_db_spl": round(level_db_spl(p[:, mi].sum(0)), 2),
                "sources_db_spl": {
                    s.name: round(level_db_spl(p[si, mi]), 2) for si, s in enumerate(scene.sources)
                },
            }
            for mi, m in enumerate(scene.mics)
        },
    }
    for name, wanted in (mixes or {scene.name: names}).items():
        idx = [names.index(k) for k in wanted]
        mics = [scene.mics[i] for i in idx]
        mix = stereo(p[:, idx].sum(0), mics)
        g = gain
        if g is None:
            lufs = pyloudnorm.Meter(scene.fs).integrated_loudness(mix)
            g = 10.0 ** ((LUFS_TARGET - lufs) / 20.0)
        peak = float(np.max(np.abs(mix))) * g
        if peak > 0.99:  # never clip a file: lower it and say so
            g *= 0.99 / peak
        files = {name: mix}
        if name in solo:
            for si, s in enumerate(scene.sources):
                files[f"{name}__{s.name}"] = stereo(p[si, idx], mics)
        for f, x in files.items():
            sf.write(out_dir / f"{f}.wav", (g * x).astype(np.float32), scene.fs, subtype="FLOAT")
        summary["mixes"][name] = {
            "mics": list(wanted),
            "gain": float(g),
            "gain_db": round(float(20 * np.log10(g)), 2),
            "lowered_to_fit": bool(peak > 0.99),
            "files": sorted(f"{f}.wav" for f in files),
        }
    if summary_file:
        (out_dir / f"{scene.name}.json").write_text(
            json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
    return summary
