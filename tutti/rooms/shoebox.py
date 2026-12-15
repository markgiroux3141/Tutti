"""A shoebox room's responses from point sources to placed, aimed microphones, each as
its capsule's two entries (docs/rooms/ROOM_LOOP_PLAN.md R2).

A shoebox by Allen and Berkley's image sources for the early part and a diffuse tail at
Eyring's RT60 per octave band, with ISO 9613-1's air (tutti.rooms.air), grown in two ways:

- **Every arrival keeps its direction.** An image source reaches a mic from a direction;
  its angle to the mic's aim and its distance pick the capsule's entries from its
  `EntryTable` (tutti.rooms.entries). Each image's spectrum is smooth (walls per band,
  air, 1 / r, the entries), so it is formed on the table's coarse log grid, interpolated
  to the FFT's bins and given its delay there exactly (a phase).
- **The diffuse tail is a field, not a per-mic noise:** plane waves from `TAIL_DIRECTIONS`
  directions spread evenly over the sphere (a Fibonacci lattice), each an independent
  noise per band decaying at the band's RT60, shared by every mic in the room (a plane
  wave from u reaches a mic at x at (u . x) / c early). So a mic's tail sees each
  direction through its pattern (a cardioid's diffuse-field level comes out of its
  physics), the front and rear entries are as coherent as the field makes them, and
  spaced mics get the diffuse field's coherence between them (sin(kd) / kd) without a
  model of it. The tail starts at the images' energy (all mics' omni average, per band)
  in the 20 ms before `ism_s`, faded across that window as the images fade out.

Sources are omnidirectional points. Pressures are per unit source: the free-field pressure
1 / r at r metres (so a source's track in pascals at 1 m comes out as pascals at the mic).
The room's materials are tutti.rooms.air's per-band absorption coefficients, one
material per surface.
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np
import scipy.fft as sfft

from tutti.rooms.air import (
    BANDS_HZ,
    MATERIALS,
    SPEED_OF_SOUND_M_S,
    air_absorption_db_per_m,
)
from tutti.rooms.directivity import emit_bands, emit_cap
from tutti.rooms.entries import EntryTable
from tutti.rooms.materials import TABULATED, treatment_materials

SURFACES = ("x0", "x1", "y0", "y1", "floor", "ceiling")
# The materials, and a surface that reflects nothing (a free field: no tail).
ROOM_MATERIALS = {
    **MATERIALS,
    **TABULATED,  # brick, concrete, glass, panelling (tutti.rooms.materials)
    **treatment_materials(),  # treatments from their physics (tutti.rooms.materials)
    "anechoic": (1.0,) * len(BANDS_HZ),
    "rigid": (0.0,) * len(BANDS_HZ),  # the checks' room (image sources exact, no decay)
}
TAIL_DIRECTIONS = 96
FADE_S = 0.02


@dataclass(frozen=True)
class Shoebox:
    """A room: dims (x, y, z) in m, one material (ROOM_MATERIALS) per surface
    (x0, x1, y0, y1, floor, ceiling), air at temp_c / rh_percent."""

    dims_m: tuple[float, float, float]
    materials: tuple[str, str, str, str, str, str]
    temp_c: float = 20.0
    rh_percent: float = 50.0

    def alphas(self) -> np.ndarray:
        return np.stack([np.array(ROOM_MATERIALS[m]) for m in self.materials])

    def areas_m2(self) -> np.ndarray:
        lx, ly, lz = self.dims_m
        return np.array([ly * lz, ly * lz, lx * lz, lx * lz, lx * ly, lx * ly])

    def rt60_s(self) -> np.ndarray:
        """Eyring's reverberation time per band, air included."""
        s = self.areas_m2()
        a_mean = (s[:, None] * self.alphas()).sum(0) / s.sum()
        m = air_absorption_db_per_m(BANDS_HZ, self.temp_c, self.rh_percent) / (10 * np.log10(np.e))
        v = float(np.prod(self.dims_m))
        c = SPEED_OF_SOUND_M_S
        with np.errstate(divide="ignore"):
            loss = -s.sum() * np.log(np.maximum(1 - a_mean, 0.0)) + 4 * m * v
        return 24 * np.log(10) * v / (c * loss)


@dataclass(frozen=True)
class Mic:
    """A capsule at `position_m`, its axis along `aim` (a unit vector), its table."""

    position_m: np.ndarray
    aim: np.ndarray
    table: EntryTable


def aim_vector(azimuth_deg: float, elevation_deg: float = 0.0) -> np.ndarray:
    """A unit vector: azimuth counterclockwise from +x in the floor plane, elevation up."""
    az, el = np.radians(azimuth_deg), np.radians(elevation_deg)
    return np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)])


def _entries(
    m: Mic, v: np.ndarray, r: np.ndarray, unit: bool = False
) -> tuple[np.ndarray, np.ndarray]:
    """A mic's entries for arrivals from vectors v (toward where each comes from; of length
    r, or unit vectors when `unit`) at distances r: a capsule's table by the angle to its
    aim; a table that depends on the whole direction (`directional`: a virtual head's ear,
    VST Experiments' binaural room, not ported) by the direction itself."""
    if getattr(m.table, "directional", False):
        return m.table.at_dirs(v if unit else v / r[:, None], r)
    cos_t = np.clip(v @ m.aim if unit else (v @ m.aim) / r, -1, 1)
    return m.table.at(np.arccos(cos_t), r)


def fibonacci_sphere(n: int) -> np.ndarray:
    """n unit vectors spread evenly over the sphere."""
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    phi = np.pi * (1 + 5**0.5) * i
    r = np.sqrt(1 - z**2)
    return np.stack([r * np.cos(phi), r * np.sin(phi), z], axis=1)


def band_weights_at(f_hz: np.ndarray, bands_hz: np.ndarray = BANDS_HZ) -> np.ndarray:
    """The octave bands' weights on any frequencies: (bands, freqs), summing to 1."""
    lf = np.log2(np.maximum(np.asarray(f_hz, float), 1e-3))
    lc = np.log2(bands_hz)
    w = np.zeros((len(bands_hz), len(lf)))
    for b in range(len(bands_hz)):
        if b == 0:
            lo = np.ones_like(lf)
        else:
            u = np.clip((lf - lc[b - 1]) / (lc[b] - lc[b - 1]), 0, 1)
            lo = 0.5 - 0.5 * np.cos(np.pi * u)
        if b == len(bands_hz) - 1:
            hi = np.ones_like(lf)
        else:
            u = np.clip((lf - lc[b]) / (lc[b + 1] - lc[b]), 0, 1)
            hi = 0.5 + 0.5 * np.cos(np.pi * u)
        w[b] = np.where(lf < lc[b], lo, hi)
    return w


def images(room: Shoebox, source_m: np.ndarray, r_max: float) -> tuple[np.ndarray, np.ndarray]:
    """Image sources within r_max of the room's farthest corner from the source: their
    positions (n, 3) and the walls each path hits (n, 6), by surface."""
    dims = np.array(room.dims_m)
    nmax = (np.ceil(r_max / dims) + 1).astype(int)
    per_axis = []
    for ax in range(3):
        rows = []
        for nn in range(-nmax[ax], nmax[ax] + 1):
            for q in (0, 1):
                pos = (1 - 2 * q) * source_m[ax] + 2 * nn * dims[ax]
                rows.append((pos, abs(nn - q), abs(nn)))  # hits on the 0 wall, the far wall
        per_axis.append(np.array(rows))
    ix, iy, iz = np.meshgrid(*(np.arange(len(a)) for a in per_axis), indexing="ij")
    ix, iy, iz = ix.ravel(), iy.ravel(), iz.ravel()
    pos = np.stack([per_axis[0][ix, 0], per_axis[1][iy, 0], per_axis[2][iz, 0]], axis=1)
    hits = np.stack(
        [per_axis[0][ix, 1], per_axis[0][ix, 2], per_axis[1][iy, 1], per_axis[1][iy, 2],
         per_axis[2][iz, 1], per_axis[2][iz, 2]],
        axis=1,
    )  # fmt: skip
    centre = 0.5 * dims
    keep = np.linalg.norm(pos - centre, axis=1) <= r_max + np.linalg.norm(centre)
    return pos[keep], hits[keep]


def _inside(room: Shoebox, p: np.ndarray, what: str) -> None:
    if np.any(p <= 0) or np.any(p >= np.array(room.dims_m)):
        raise ValueError(f"{what} at {p.tolist()} is not inside the room {room.dims_m}")


WAVE_EARLY_S = 0.04  # the wave solver's hand-over: amplitude crossover before, power after

POLY_MAX_ORDER = 4  # image sources in a PolyRoom: every path of up to 4 reflections
POLY_ISM_S = 0.05  # and the hand-over to the ray-traced tail (orders past 4 are thin by then)


def _poly_early(room, src, mic_pos, beta):
    """A PolyRoom's image sources valid for one mic: positions, log of the walls' product."""
    from tutti.rooms import polyroom

    pos, seqs = room._images_cache.get(tuple(src), (None, None))
    if pos is None:
        pos, seqs = polyroom.image_sources(room, src, POLY_MAX_ORDER)
        room._images_cache[tuple(src)] = (pos, seqs)
    ok = polyroom.valid_paths(room, pos, seqs, mic_pos)
    pos, seqs = pos[ok], seqs[ok]
    lb = np.zeros((len(pos), beta.shape[1]))
    for j in range(seqs.shape[1]):
        f = seqs[:, j]
        has = f >= 0
        lb[has] += np.log(beta[f[has]])
    return pos, lb, seqs


def emission_dirs(d: np.ndarray, room, seqs=None, hits=None) -> np.ndarray:
    """The directions in which image paths leave the real source (unit, (images, 3)): the
    image's direction to the mic `d` mirrored back through its reflections (a PolyRoom's face
    sequences, the last first; a shoebox's walls per axis, an odd count flipping the axis)."""
    v = d / np.linalg.norm(d, axis=1)[:, None]
    if hits is not None:
        flips = 1 - 2 * ((hits[:, 0::2] + hits[:, 1::2]) % 2)  # (x0+x1, y0+y1, floor+ceiling)
        return v * flips
    out = v.copy()
    for j in range(seqs.shape[1] - 1, -1, -1):
        fi = seqs[:, j]
        has = fi >= 0
        if not np.any(has):
            continue
        n = np.array([room.faces[k].normal for k in fi[has]])
        out[has] -= 2 * (out[has] * n).sum(1)[:, None] * n
    return out


def _ray_weights(directivity, si: int, n_rays: int):
    """A directional source's rays' starting energies (rays, bands): |D|^2 at the bands'
    centres in each ray's direction (the rays' directions: polyroom.ray_decay's)."""
    if not directivity or directivity[si] is None:
        return None
    return emit_bands(directivity[si], fibonacci_sphere(n_rays)) ** 2


def _receiver_gains(decay, n: int, fs: float, volume: float) -> np.ndarray:
    """Per mic, the tail's gain over time (mics, n): the ray-traced energy density at the mic
    over the room's mean (e(t) / V), in the mid bands (500 Hz-4 kHz), smoothed over 5 ms
    (flutter's 10-40 ms periods stay): the shared diffuse field shaped to what reaches
    each point (polyroom.ray_decay's receivers)."""
    t, e, w = decay
    mid = slice(2, 6)
    mean = e[mid].sum(0) / volume
    win = np.hanning(7)[1:-1]
    win /= win.sum()
    out = np.zeros((w.shape[0], n))
    ts = np.arange(n) / fs
    for i, wi in enumerate(w):
        ratio = np.convolve(wi[mid].sum(0), win, "same") / np.maximum(
            np.convolve(mean, win, "same"), 1e-30
        )
        out[i] = np.sqrt(np.clip(np.interp(ts, t, ratio), 0.02, 16.0))
    return out


def _traced_tail(
    out, room, sources_m, mics, fs, n_fft, grids, seeds, directivity, tail_offsets, field,
    ism_s, log,
) -> None:  # fmt: skip
    """A shoebox's traced late field added to `out` (tutti.rooms.field): rays from each place
    counted at a sphere around each group of microphones, by time, direction and band, less
    what the image sources carry; the same shared plane waves as the engine's own tail, each
    with its own envelope per band (`field.directions` off: one envelope for them all, the
    sphere's whole count). The plane waves keep their phases about the room's centre, so
    microphones far apart cohere as a field's do; each envelope is the sphere's local time's,
    moved by the wave's lead there."""
    from tutti.rooms import field as big
    from tutti.rooms.progress import Step

    c = SPEED_OF_SOUND_M_S
    bands = field.bands_hz()
    n = out.shape[-1]
    centre = 0.5 * np.array(room.dims_m)
    f_fine = np.fft.rfftfreq(n_fft, 1.0 / fs)
    bw_fine = band_weights_at(f_fine, bands)
    dirs = fibonacci_sphere(TAIL_DIRECTIONS)
    which, centres, radii = big.groups(room, [m.position_m for m in mics])
    places: dict[tuple, list[int]] = {}  # engine sources in one place share the rays
    for si, src in enumerate(sources_m):
        places.setdefault(tuple(np.round(np.asarray(src, float), 9)), []).append(si)
    ray_dirs = fibonacci_sphere(field.rays)
    step = Step(log, "traced field", "field", [1.0] * len(places))
    traced, tb = {}, None
    for pi, (place, sis) in enumerate(places.items()):
        step.start(
            pi, f"place {pi + 1}: {field.rays:,} rays, {len(centres)} spheres, {len(sis)} channels"
        )
        weights = None
        if directivity and any(directivity[si] is not None for si in sis):
            weights = np.stack(
                [
                    np.ones((field.rays, len(bands)))
                    if directivity[si] is None
                    else emit_bands(directivity[si], ray_dirs, bands) ** 2
                    for si in sis
                ]
            )
        tb, _, w = big.trace(
            room, np.array(place), centres, radii, n / fs,
            bands_hz=bands, scatter=field.scatter, exact_orders=field.exact_orders,
            ism_s=ism_s, fade_s=FADE_S, weights=weights, n_rays=field.rays,
            n_dirs=TAIL_DIRECTIONS, seed=seeds[sis[0]],
        )  # fmt: skip
        for ci, si in enumerate(sis):
            traced[si] = w[:, ci if weights is not None else 0]  # (groups, dirs, bands, T)
        step.done()
    step.end()
    if big.which_engine() == "rust":
        _traced_tail_rust(
            out, sources_m, mics, fs, n_fft, grids, seeds, tail_offsets, field, traced,
            which, centres, centre, bw_fine, f_fine, log,
        )  # fmt: skip
        return
    # the reference: every plane wave's samples at once, a band at a time
    n_log = n_fft * np.log2(n_fft)
    view_step = Step(log, "traced tail at the mics", "tail_view", [len(traced) * n_log] * len(mics))
    done = 0
    for g in range(len(centres)):
        members = [mi for mi in range(len(mics)) if which[mi] == g]
        views = []
        for mi in members:
            m = mics[mi]
            view_step.start(done, f"mic {mi + 1}, {len(traced)} sources' fields")
            done += 1
            e_front, e_rear = _entries(m, dirs, np.full(len(dirs), np.inf), unit=True)
            idx, w, _, _ = grids[id(m.table)]
            lead_s = (dirs @ (m.position_m - centre)) / c
            ph = np.empty((len(dirs), len(f_fine)), complex)
            ph[:, 0] = 1.0
            ph[:, 1:] = np.exp(2j * np.pi * f_fine[1] * lead_s)[:, None]
            np.cumprod(ph, axis=1, out=ph)
            views.append(
                [(ent[:, idx] * (1 - w) + ent[:, idx + 1] * w) * ph for ent in (e_front, e_rear)]
            )
        lead_g = (dirs @ (centres[g] - centre)) / c
        for si in sorted(traced):
            wg = traced[si][g]  # (dirs, bands, T)
            if not field.directions:
                wg = np.broadcast_to(wg.mean(axis=0, keepdims=True), wg.shape)
            rng = np.random.default_rng([seeds[si], zlib.crc32(b"room tail")])
            white = rng.standard_normal((TAIL_DIRECTIONS, n_fft))
            noise_spec = np.zeros((TAIL_DIRECTIONS, len(f_fine)), complex)
            for b in range(len(bands)):
                # <h^2> per sample = 4 pi c w / fs, each plane wave its own share
                env = np.sqrt(4 * np.pi * c / fs * big.at_samples(wg[:, b], lead_g, n_fft, fs))
                noise_spec += bw_fine[b][None, :] * sfft.rfft(white * env, axis=1, workers=-1)
            if tail_offsets is not None and np.any(tail_offsets[si]):
                lead = dirs @ np.asarray(tail_offsets[si], float) / c
                for i in range(len(dirs)):
                    noise_spec[i] *= np.exp(2j * np.pi * f_fine * lead[i])
            for view, mi in zip(views, members, strict=True):
                first = np.linalg.norm(np.asarray(sources_m[si], float) - mics[mi].position_m) / c
                for e in range(2):
                    spec = np.einsum("if,if->f", view[e], noise_spec)
                    tail_t = sfft.irfft(spec, n_fft, workers=-1)[:n]
                    tail_t[: int(first * fs)] = 0.0  # nothing of the room before the direct sound
                    out[si, mi, e] += tail_t
    view_step.end()


def _wave_views(members, mics, dirs, grids, centre):
    """Microphones' views of the tail's plane waves, as roomsim's tail kernel takes them: per
    microphone its front and rear entries toward each wave (flat, waves x grid), the grid's
    map onto the FFT's bins (idx, w) and each wave's lead at its place, seconds."""
    c = SPEED_OF_SOUND_M_S
    fronts, rears, idxs, ws, leads = [], [], [], [], []
    for mi in members:
        m = mics[mi]
        e_front, e_rear = _entries(m, dirs, np.full(len(dirs), np.inf), unit=True)
        idx, w, _, _ = grids[id(m.table)]
        fronts.append(np.ascontiguousarray(e_front, complex).ravel())
        rears.append(np.ascontiguousarray(e_rear, complex).ravel())
        idxs.append(np.ascontiguousarray(idx, np.uint32))
        ws.append(np.ascontiguousarray(w, float))
        leads.append(np.ascontiguousarray((dirs @ (m.position_m - centre)) / c))
    return fronts, rears, idxs, ws, leads


def _traced_tail_rust(
    out, sources_m, mics, fs, n_fft, grids, seeds, tail_offsets, field, traced, which,
    centres, centre, bw_fine, f_fine, log,
) -> None:  # fmt: skip
    """`_traced_tail`'s loop under "traced tail at the mics" by crates/roomsim/src/tail.rs:
    a plane wave at a time on every core, where the reference shapes and transforms all of
    them at once (96 x 2^18 samples, nine times a source and group). The white noise is the
    reference's own draw from numpy's generator, drawn once a source (the reference draws
    the same noise again for each group of microphones), so the tail is the reference's to
    round-off (another FFT, another order of sums: tests/rooms/test_field.py)."""
    from tutti.rooms import field as big
    from tutti.rooms import gpu
    from tutti.rooms.progress import Step

    c = SPEED_OF_SOUND_M_S
    n = out.shape[-1]
    dirs = fibonacci_sphere(TAIL_DIRECTIONS)
    kernel = gpu.module().field_tail
    views = []  # per group: its microphones, their entries and leads toward each plane wave
    for g in range(len(centres)):
        members = [mi for mi in range(len(mics)) if which[mi] == g]
        fronts, rears, idxs, ws, leads = _wave_views(members, mics, dirs, grids, centre)
        lead_g = np.ascontiguousarray((dirs @ (centres[g] - centre)) / c)
        views.append((members, fronts, rears, idxs, ws, leads, lead_g))
    scale = 4 * np.pi * c / fs  # <h^2> per sample = 4 pi c w / fs, each plane wave its share
    weights = np.ascontiguousarray(bw_fine, float).ravel()
    step = Step(log, "traced tail at the mics", "tail_view:rust", [1.0] * len(traced))
    for k, si in enumerate(sorted(traced)):
        step.start(k, f"source {si + 1}'s field at {len(mics)} mics, {len(centres)} spheres")
        rng = np.random.default_rng([seeds[si], zlib.crc32(b"room tail")])
        white = rng.standard_normal((TAIL_DIRECTIONS, n_fft)).ravel()
        offsets = None
        if tail_offsets is not None and np.any(tail_offsets[si]):
            offsets = np.ascontiguousarray(dirs @ np.asarray(tail_offsets[si], float) / c)
        for g, (members, fronts, rears, idxs, ws, leads, lead_g) in enumerate(views):
            wg = traced[si][g]  # (dirs, bands, T)
            if not field.directions:
                wg = np.broadcast_to(wg.mean(axis=0, keepdims=True), wg.shape)
            tails = kernel(
                white, n_fft, np.ascontiguousarray(wg, float).ravel(), wg.shape[1],
                wg.shape[2], big.BIN_S, lead_g, float(fs), float(f_fine[1]), float(scale),
                weights, offsets, fronts, rears, idxs, ws, leads, n,
            )  # fmt: skip
            tails = np.asarray(tails).reshape(len(members), 2, n)
            for j, mi in enumerate(members):
                first = np.linalg.norm(np.asarray(sources_m[si], float) - mics[mi].position_m) / c
                tails[j, :, : int(first * fs)] = 0.0  # nothing of the room before the direct sound
                out[si, mi] += tails[j]
    step.end()


def responses(
    room,
    sources_m: list[np.ndarray],
    mics: list[Mic],
    fs: float,
    *,
    ism_s: float = 0.08,
    length_s: float | None = None,
    seeds: list[int] | None = None,
    tail: bool = True,
    backend: str | None = None,
    wave: dict | None = None,
    directivity: list | None = None,
    tail_offsets: list | None = None,
    field=None,
    log=None,
) -> np.ndarray:
    """The rooms' impulse responses, (sources, mics, 2 entries (front, rear), samples):
    the entries' pressure per unit source (1 / r in free field). `seeds` per source
    seed its tail (default its index). `room` is a Shoebox (images of every order up to
    ism_s, the tail started at their energy, Eyring's decay) or a
    tutti.rooms.polyroom.PolyRoom (images up to POLY_MAX_ORDER valid per mic, the hand-over
    at POLY_ISM_S, the tail's level and decay ray-traced from the shape). `backend`
    (tutti.rooms.gpu) runs the images' spectra and the rays on the GPU, roomsim's CPU
    reference or numpy (the default: tutti.rooms.gpu.backend()). `wave` ({crossover_hz,
    log?}) puts the wave solver under the crossover (tutti.rooms.wave, ROOM_LOOP_PLAN.md
    R10): below it the room's modes, above it this model. `directivity` per source: None
    (omni), (tutti.rooms.directivity.Directivity, its aim as a unit vector) or a
    tutti.rooms.directivity.Dipole (a first-order source's channel) or Order2 (a second-order
    source's order-2 channel): every image and diffraction path weighted by D in the direction
    it leaves the source, signed, the rays started with |D|^2, the wave solver's source its
    body in the grid (a dipole: two opposite points; an order-2 channel: refused). `log`
    takes progress lines with ETAs (tutti.rooms.progress). `tail_offsets` per source (sources
    sharing a seed: a stereo pair's sides): where it sits from the place its seed's field is
    drawn for, its tail's plane waves delayed by u . offset / c as a mic's are, so
    two sides cohere as the diffuse field's sinc(k d) and at zero spacing are one field.
    `field` (a shoebox's; tutti.rooms.field.Field): a big room's field, each part a switch:
    reflections of the first orders exact whenever they arrive, walls that scatter, the late
    field by direction and time, nine octave bands (None: none of them)."""
    from tutti.rooms import diffraction, gpu
    from tutti.rooms import field as big
    from tutti.rooms.polyroom import RECEIVER_RAYS, PolyRoom, ray_decay, rt60_from_decay
    from tutti.rooms.progress import Step

    if wave:  # before anything is computed: the solver has no order-2 source
        from tutti.rooms.wave import refuse_order2

        refuse_order2(directivity)
    backend = gpu.resolve(backend)
    c = SPEED_OF_SOUND_M_S
    poly = isinstance(room, PolyRoom)
    if field is not None and poly:
        raise ValueError("a field's switches are a shoebox's (tutti.rooms.field)")
    field = field if field is not None else big.Field()
    bands = field.bands_hz()
    orders = int(field.exact_orders)
    ns, nm = len(sources_m), len(mics)
    # a room's size class for the rates (tutti.rooms.progress): its surfaces and objects
    size = f"{len(room.faces)}f{len(room.boxes)}o" if poly else "box"
    decays = {}
    if poly:
        ism_s = min(ism_s, POLY_ISM_S)
        room._images_cache = {}
        rays = Step(log, "rays", f"rays:{backend}:{size}", [RECEIVER_RAYS * (1 + nm)] * ns)
        for si, src in enumerate(sources_m):
            if not room.inside(np.asarray(src, float)):
                raise ValueError(f"a source at {list(src)} is not inside the room")
            rays.start(si, f"source {si + 1}, {RECEIVER_RAYS:,} rays to {nm} mics ({backend})")
            decays[si] = ray_decay(
                room,
                np.asarray(src, float),
                4.0,
                n_rays=RECEIVER_RAYS,
                seed=seeds[si] if seeds else si,
                receivers=[m.position_m for m in mics],
                backend=backend,
                weights=_ray_weights(directivity, si, RECEIVER_RAYS),
            )
        rays.end()
        rt = np.nanmax([rt60_from_decay(*d[:2]) for d in decays.values()], axis=0)
        rt = np.where(np.isfinite(rt), rt, 1.0)
    else:
        rt = room.rt60_s() if not field.wide else big.eyring_s(room, bands)
    length_s = length_s if length_s is not None else float(rt.max()) * 1.1 + ism_s
    n = int(np.ceil(length_s * fs))
    n_fft = 1 << int(np.ceil(np.log2(n + int(0.05 * fs))))
    f_fine = np.fft.rfftfreq(n_fft, 1.0 / fs)
    for m in mics:
        if poly:
            if not room.inside(m.position_m):
                raise ValueError(f"a mic at {m.position_m.tolist()} is not inside the room")
        else:
            _inside(room, m.position_m, "a mic")
    if poly:
        alphas = np.stack([np.array(ROOM_MATERIALS[room.material(f)]) for f in room.faces])
        beta = np.maximum(np.sqrt(1 - alphas), 1e-300)  # (faces, bands)
        centre = np.r_[room.floor.mean(0), 0.5 * room.height_m]
        volume = room.volume_m3()
    else:
        beta = np.maximum(np.sqrt(1 - big.alphas(room, bands)), 1e-300)  # (6, bands)
        if field.scatter:  # a mirror's share of what a wall reflects: 1 - s of the energy
            beta = np.maximum(beta * np.sqrt(1 - big.scatters(room, bands, True)), 1e-300)
        centre = 0.5 * np.array(room.dims_m)
    seeds = seeds if seeds is not None else list(range(len(sources_m)))
    out = np.zeros((len(sources_m), len(mics), 2, n))
    tails = []  # per source: its diffuse field's plane waves (directions, bins), its gains
    n_ism, win = int(ism_s * fs), int(FADE_S * fs)

    # Per mic table: the coarse grid and its map onto the FFT's bins.
    grids = {}
    for m in mics:
        key = id(m.table)
        if key not in grids:
            fg = m.table.f_grid
            idx = np.clip(np.searchsorted(fg, f_fine, side="right") - 1, 0, len(fg) - 2)
            w = np.clip((f_fine - fg[idx]) / (fg[idx + 1] - fg[idx]), 0, 1)
            bw = band_weights_at(fg, bands)
            air = air_absorption_db_per_m(fg, room.temp_c, room.rh_percent)
            grids[key] = (idx, w, bw, air)

    n_log = n_fft * np.log2(n_fft)
    early_step = Step(log, "early reflections", f"early:{backend}:{size}", [1.0] * (ns * nm))
    what = (
        f"images to {POLY_MAX_ORDER} reflections, diffraction ({len(room.boxes)} objects)"
        if poly
        else f"images to {ism_s * 1000:.0f} ms"
    )
    # the diffuse tail by roomsim's kernel (crates/roomsim/src/tail.rs: a source's field at
    # every microphone in one pass, on every core) or by the numpy loops below, the
    # reference: the same noise and envelopes, the same tail to round-off (`field.ENGINE`;
    # tests/rooms/test_field.py)
    tail_by_rust = big.which_engine() == "rust"
    tail_views = None  # the microphones' views of the plane waves, built at the first tail
    tail_step = Step(log, "diffuse tail", "tail:rust" if tail_by_rust else "tail", [n_log] * ns)
    tailed = False
    for si, src in enumerate(sources_m):
        src = np.asarray(src, float)
        src_dir = directivity[si] if directivity else None
        if not poly:
            _inside(room, src, "a source")
            # every image to ism_s; with `orders`, those of that many reflections wherever
            # they are (none lies further than orders + 1 of the room's diagonals)
            reach = (orders + 1) * float(np.linalg.norm(room.dims_m)) if orders else 0.0
            pos, hits_all = images(room, src, max(c * ism_s, reach))
            log_beta = hits_all @ np.log(beta)  # (images, bands): log of the walls' product
            order_all = hits_all.sum(1)
        early = np.zeros((len(mics), len(bands)))
        for mi, m in enumerate(mics):
            early_step.start(si * nm + mi, f"source {si + 1} -> mic {mi + 1}, {what}")
            idx, w, bw, air = grids[id(m.table)]
            if poly:
                pos, log_beta, seqs = _poly_early(room, src, m.position_m, beta)
            d = pos - m.position_m
            r = np.linalg.norm(d, axis=1)
            tau_s = r / c
            sel = tau_s <= ism_s
            exact = None  # the images that stay whenever they arrive (a shoebox's `orders`)
            if orders and not poly:
                sel |= (order_all <= orders) & (tau_s < n / fs)
                exact = (order_all <= orders)[sel]
            d, r, tau_s, lb = d[sel], r[sel], tau_s[sel], log_beta[sel]
            d_src = None  # each image's D (images, grid), a directional source's
            if src_dir is not None:
                emit = (
                    emission_dirs(-d, room, seqs=seqs[sel])
                    if poly
                    else emission_dirs(-d, room, hits=hits_all[sel])
                )
                d_src = emit_cap(src_dir, m.table.f_grid, emit)
                d_band = emit_bands(src_dir, emit, bands)
            # the images' fade out over the window before ism_s (the tail fades in)
            fade = np.clip((tau_s * fs - (n_ism - win)) / win, 0, 1)
            if exact is not None:
                fade = np.where(exact, 0.0, fade)
            band_amp = np.exp(lb) / r[:, None]  # (images, bands)
            # the tail's start: the omni images' energy per sample in the window, per band
            in_win = (tau_s * fs >= n_ism - win) & (tau_s * fs < n_ism)
            e_amp = band_amp if d_src is None else band_amp * d_band
            early[mi] = (e_amp[in_win] ** 2).sum(0) / win
            band_amp = band_amp * (1 - fade)[:, None]
            e_front, e_rear = _entries(m, d, r)
            smooth = (band_amp @ bw) * 10 ** (-air[None, :] * r[:, None] / 20)
            if d_src is not None:
                smooth = smooth * d_src
            # the edges' diffraction (a PolyRoom's objects and reflex corners: R11), each
            # path one smooth spectrum (its walls, the air, the entries seen from its apex)
            dpaths = diffraction.paths(room, src, m.position_m, fs, beta) if poly else []
            if poly and room.boxes:
                dpaths += diffraction.paths2(room, src, m.position_m, fs, beta.shape[1])
            d_coarse, d_delay, d_spec, d_scale = [], [], [], []
            for k, dp in enumerate(dpaths):
                dv = (dp.arrive_m if dp.arrive_m is not None else dp.apex_m) - m.position_m
                rr = float(np.linalg.norm(dv))
                ef, er = _entries(m, dv[None, :], np.array([rr]))
                fade_d = 1 - np.clip((dp.n0 - (n_ism - win)) / win, 0, 1)
                sm = (np.exp(dp.log_beta) @ bw) * 10 ** (-air * dp.path_m / 20) * fade_d
                if src_dir is not None:
                    ev = dp.apex_m - dp.start_m
                    if dp.start_face >= 0:  # an image's path: back through its face
                        nf = room.faces[dp.start_face].normal
                        ev = ev - 2 * (ev @ nf) * nf
                    ev = ev / np.linalg.norm(ev)
                    sm = sm * emit_cap(src_dir, m.table.f_grid, ev[None, :])[0]
                d_coarse.append(np.stack([sm * ef[0], sm * er[0]]))
                nz = np.flatnonzero(np.abs(dp.h) > 1e-9 * np.abs(dp.h).max())
                d_delay.append(dp.n0 + nz.astype(float))
                d_spec.append(np.full(len(nz), len(r) + k))
                d_scale.append(dp.h[nz])
            if backend != "numpy":
                coarse = np.stack([smooth * e_front, smooth * e_rear], axis=1)
                if dpaths:
                    coarse = np.concatenate([coarse, np.array(d_coarse)])
                    spec = gpu.image_spectra(
                        coarse,
                        np.r_[tau_s * fs, *d_delay],
                        idx,
                        w,
                        n_fft,
                        backend,
                        spec_index=np.r_[np.arange(len(r)), *d_spec],
                        scale=np.r_[np.ones(len(r)), *d_scale],
                    )
                else:
                    spec = gpu.image_spectra(coarse, tau_s * fs, idx, w, n_fft, backend)
                out[si, mi] = np.fft.irfft(spec, n_fft)[:, :n]
                continue
            spec = np.zeros((2, len(f_fine)), complex)
            for k, dp in enumerate(dpaths):
                hf = np.fft.rfft(np.r_[np.zeros(dp.n0), dp.h], n_fft)
                for e in range(2):
                    s_c = d_coarse[k][e]
                    spec[e] += (s_c[idx] * (1 - w) + s_c[idx + 1] * w) * hf
            for lo in range(0, len(r), 64):
                hi = min(lo + 64, len(r))
                ph = np.exp(-2j * np.pi * f_fine[None, :] * tau_s[lo:hi, None])
                for e, ent in enumerate((e_front, e_rear)):
                    s_c = smooth[lo:hi] * ent[lo:hi]
                    s_f = s_c[:, idx] * (1 - w) + s_c[:, idx + 1] * w
                    spec[e] += np.einsum("if,if->f", s_f, ph)
            out[si, mi] = np.fft.irfft(spec, n_fft)[:, :n]
        early_step.done()
        if not tail or field.traced:  # a traced field's tail: `_traced_tail`, below
            continue
        tail_step.start(
            si, f"source {si + 1}, {TAIL_DIRECTIONS} plane waves x {n_fft:,}-point spectra"
        )
        tailed = True
        # The diffuse field: shared plane waves, each one white noise (2026-11-05: the same
        # noise in every band, each band's envelope on it, so the band weights, which sum to 1
        # in amplitude, cross over without the -3 dB dips that independent noises per band left
        # between bands; and one draw instead of seven).
        e_rate = early.mean(0)  # (bands,)
        dirs = fibonacci_sphere(TAIL_DIRECTIONS)
        rng = np.random.default_rng([seeds[si], zlib.crc32(b"room tail")])
        t = (np.arange(n_fft) - n_ism) / fs
        fade_in = np.clip((np.arange(n_fft) - (n_ism - win)) / win, 0, 1)
        bw_fine = band_weights_at(f_fine, bands)
        white = rng.standard_normal((TAIL_DIRECTIONS, n_fft))
        envs = np.empty((len(bands), n_fft))  # each band's envelope on the samples
        for b in range(len(bands)):
            if poly:
                # <h^2(t)> = 4 pi c e(t) / V per second (polyroom's docstring)
                te, eb = decays[si][0], decays[si][1][b]
                e_t = np.interp(np.arange(n_fft) / fs, te, eb, right=0.0)
                env = np.sqrt(4 * np.pi * c * e_t / (volume * fs * TAIL_DIRECTIONS))
            else:
                env = np.sqrt(e_rate[b] / TAIL_DIRECTIONS) * np.exp(-3 * np.log(10) * t / rt[b])
            env *= fade_in
            env[n:] = 0.0
            envs[b] = env
        gains = _receiver_gains(decays[si], n, fs, volume) if poly else None
        if tail_by_rust:
            if tail_views is None:
                tail_views = _wave_views(range(nm), mics, dirs, grids, centre)
            offsets = None
            if tail_offsets is not None and np.any(tail_offsets[si]):
                offsets = np.ascontiguousarray(dirs @ np.asarray(tail_offsets[si], float) / c)
            got = gpu.module().diffuse_tail(
                white.ravel(), n_fft, envs.ravel(), len(bands), float(f_fine[1]),
                np.ascontiguousarray(bw_fine, float).ravel(), offsets, *tail_views, n,
            )  # fmt: skip
            got = np.asarray(got).reshape(nm, 2, n)
            for mi in range(nm):
                out[si, mi] += got[mi] if gains is None else got[mi] * gains[mi]
            tail_step.done()
            continue
        noise_spec = np.zeros((TAIL_DIRECTIONS, len(f_fine)), complex)
        for b in range(len(bands)):
            noise_spec += bw_fine[b][None, :] * sfft.rfft(
                white * envs[b][None, :], axis=1, workers=-1
            )
        if tail_offsets is not None and np.any(tail_offsets[si]):
            # a pair's side: the shared field's plane waves shifted to where it sits (a
            # direction at a time: the whole table of phases is as big as the field)
            lead = dirs @ np.asarray(tail_offsets[si], float) / c
            for i in range(len(dirs)):
                noise_spec[i] *= np.exp(2j * np.pi * f_fine * lead[i])
        tails.append((si, noise_spec, gains))
        tail_step.done()
    early_step.end()
    if tailed:
        tail_step.end()
    # each mic's view of the diffuse field (its entries and arrival phases per direction,
    # the same for every source), then every source's field through it
    if tails:
        dirs = fibonacci_sphere(TAIL_DIRECTIONS)
    view_step = Step(log, "tail at the mics", "tail_view", [len(tails) * n_log] * nm)
    for mi, m in enumerate(mics) if tails else ():
        view_step.start(mi, f"mic {mi + 1}, {len(tails)} sources' fields")
        e_front, e_rear = _entries(m, dirs, np.full(len(dirs), np.inf), unit=True)
        idx, w, _, _ = grids[id(m.table)]
        lead_s = (dirs @ (m.position_m - centre)) / c  # u . x / c early
        # e^{2 pi j f lead} on the FFT's evenly spaced bins: powers of one step (a running
        # product; ~1e-11 from exp after 2^18 bins), far cheaper than the exponentials
        ph = np.empty((len(dirs), len(f_fine)), complex)
        ph[:, 0] = 1.0
        ph[:, 1:] = np.exp(2j * np.pi * f_fine[1] * lead_s)[:, None]
        np.cumprod(ph, axis=1, out=ph)
        for e, ent in enumerate((e_front, e_rear)):
            view = (ent[:, idx] * (1 - w) + ent[:, idx + 1] * w) * ph
            for si, noise_spec, gains in tails:
                spec = np.einsum("if,if->f", view, noise_spec)
                tail_t = sfft.irfft(spec, n_fft, workers=-1)[:n]
                out[si, mi, e] += tail_t if gains is None else tail_t * gains[mi]
    if tails:
        view_step.end()
    if tail and field.traced:
        _traced_tail(
            out, room, sources_m, mics, fs, n_fft, grids, seeds, directivity, tail_offsets,
            field, ism_s, log,
        )  # fmt: skip
    if wave:
        from tutti.rooms import wave as wave_solver

        low, xw = wave_solver.responses(
            room,
            sources_m,
            mics,
            fs,
            n_fft,
            crossover_hz=float(wave["crossover_hz"]),
            rt_s=rt[1:-1] if field.wide else rt,  # the solver's own seven bands
            length_s=n / fs,
            backend=backend,
            log=wave.get("log") or log,
            directivity=directivity,
        )
        # the early part (direct sound, first reflections: the same arrivals in both models)
        # crosses over in amplitude, the late part (two unrelated fields) in power, so the
        # crossover neither dips the reverb nor bumps the direct sound
        k = len(xw)
        t = np.arange(n_fft) / fs
        early = np.clip((WAVE_EARLY_S + FADE_S - t) / FADE_S, 0, 1)
        g_late = np.sqrt(np.clip(1 - xw**2 / np.maximum(xw**2 + (1 - xw) ** 2, 1e-12), 0, 1))
        w_late = np.sqrt(np.clip(xw**2 / np.maximum(xw**2 + (1 - xw) ** 2, 1e-12), 0, 1))
        with np.errstate(divide="ignore", invalid="ignore"):
            w_late = np.where(xw > 0, w_late / xw, 0.0)
        blend = Step(log, "crossover", "crossover", [n_log] * (ns * nm))
        for si in range(len(sources_m)):
            for mi in range(len(mics)):
                blend.start(si * nm + mi, f"source {si + 1} -> mic {mi + 1}, wave + geometric")
                for e in range(2):
                    geo = np.fft.rfft(out[si, mi, e], n_fft)
                    lw = np.fft.irfft(np.r_[low[si, mi, e], np.zeros(len(geo) - k)], n_fft)
                    ge = np.fft.rfft(np.fft.irfft(geo, n_fft) * early, n_fft)
                    gl = geo - ge
                    le = np.fft.rfft(lw * early, n_fft)
                    ll = np.fft.rfft(lw, n_fft) - le
                    h = geo.copy()
                    h[:k] = ge[:k] * (1 - xw) + le[:k] + gl[:k] * g_late + ll[:k] * w_late
                    out[si, mi, e] = np.fft.irfft(h, n_fft)[:n]
        blend.end()
    return out
