"""A big room's field in a shoebox: the first four of docs/rooms/ROOM_PLAN.md "Ways to make it
more real", each a switch of `Field` (all off: the engine as it was, to the bit).

1. **`exact_orders`**: reflections of up to this many bounces are image sources whenever they
   arrive, not only before `ism_s`. A big room's few strong late reflections (the far wall's,
   the second-order ones along its length) stay reflections instead of turning into noise.
2. **`scatter`**: walls scatter. A surface with scattering coefficient s sends (1 - s) of
   what it reflects on as a mirror and s in all directions (Lambert's cosine law). An image
   source keeps sqrt(1 - s) of its amplitude per bounce; the scattered part is carried by rays
   and reaches the microphone when and from where it does.
3. **`directions`**: the late field by direction and time. The rays that cross a sphere around
   the microphone are kept by when they arrive and from where, and each of the tail's plane
   waves gets its own envelope from them: in a long room the late sound comes from the far end
   first, and the floor's and the ceiling's share is their own.
4. **`wide`**: nine octave bands, 63 Hz to 16 kHz, in place of seven (the bass's and the cello's
   fundamentals no longer decay as 125 Hz does, 16 kHz no longer as 8 kHz, where the air takes
   three times as much).

With `scatter` or `directions` the late field is traced (`trace`): rays from the source,
reflected or scattered at each wall, counted where they cross a sphere around each group of
microphones. What the image sources already carry is left out of the count (a ray that has
only been mirrored, of an order the images hold or arriving before the hand-over), so nothing
is played twice and the level needs no matching: <h^2(t)> = 4 pi c w(t) per second, w the
energy density per unit of emitted energy (the relation `polyroom.ray_decay`'s tail uses).
Without either, the tail is the engine's own (noise at Eyring's decay from the hand-over on).

Scattering per band: a material has one coefficient (`polyroom.SCATTERING`, provisional),
read as its value at 707 Hz; the scattered share's odds grow as sqrt(f). design: a surface
scatters more as the wavelength nears the size of its relief; the rule's shape is ODEON's
frequency curves' as remembered (provisional: model knowledge).
"""

from __future__ import annotations

import zlib
from dataclasses import dataclass

import numpy as np

from tutti.rooms.air import BANDS_HZ, SPEED_OF_SOUND_M_S, air_absorption_db_per_m

WIDE_BANDS_HZ = np.array([63.0, 125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0, 16000.0])
RAYS = 400_000
RECEIVER_RADIUS_M = 1.0  # rays counted within this of a group of microphones
GROUP_M = 0.5  # microphones this near each other share a sphere (a pair, a tree's arm)
BIN_S = 0.005  # the traced field's time grid
KERNEL_POWER = 24  # an arrival's spread over the plane waves: cos^24, 14 degrees to half
SCATTER_MID_HZ = 707.0
LATE_SMOOTH = 0.02  # the envelopes smoothed over this share of the time elapsed
# The field's two loops (the rays' bounces, the tail at the microphones) and the engine's own
# diffuse tail (`shoebox.responses`) by crates/roomsim ("rust") or by the Python references
# ("numpy"): the same random draws and the same result, the rays' to the bit and the tails'
# to round-off (docs/rooms/ROOM_PLAN.md "The big room's field"; `which_engine()`).
ENGINE = "rust"


@dataclass(frozen=True)
class Field:
    """The switches (the module's doc). `rays`: how many are traced per place."""

    exact_orders: int = 0
    scatter: bool = False
    directions: bool = False
    wide: bool = False
    rays: int = RAYS

    @property
    def traced(self) -> bool:
        return self.scatter or self.directions

    def bands_hz(self) -> np.ndarray:
        return WIDE_BANDS_HZ if self.wide else BANDS_HZ

    def key(self) -> list:
        return [self.exact_orders, self.scatter, self.directions, self.wide, self.rays]


def wide_alpha(name: str) -> tuple[float, ...]:
    """A material's absorption on the nine bands: a treatment's from its physics; a tabulated
    one's seven with its 63 Hz and 16 kHz values (`materials.WIDE`), or, where it has none,
    its 125 Hz and 8 kHz values again (provisional: the tables stop there)."""
    from tutti.rooms import materials
    from tutti.rooms.shoebox import ROOM_MATERIALS

    if name in materials.TREATMENTS:
        return materials.band_absorption(materials.TREATMENTS[name], WIDE_BANDS_HZ)
    a = ROOM_MATERIALS[name]
    lo, hi = materials.WIDE.get(name, (a[0], a[-1]))
    return (lo, *a, hi)


def alphas(room, bands_hz: np.ndarray) -> np.ndarray:
    """A shoebox's absorption per surface and band, (6, bands)."""
    if len(bands_hz) == len(BANDS_HZ):
        return room.alphas()
    return np.array([wide_alpha(m) for m in room.materials])


def eyring_s(room, bands_hz: np.ndarray) -> np.ndarray:
    """Eyring's reverberation time per band, air included (`Shoebox.rt60_s` on any bands)."""
    s = room.areas_m2()
    a_mean = (s[:, None] * alphas(room, bands_hz)).sum(0) / s.sum()
    m = air_absorption_db_per_m(bands_hz, room.temp_c, room.rh_percent) / (10 * np.log10(np.e))
    v = float(np.prod(room.dims_m))
    with np.errstate(divide="ignore"):
        loss = -s.sum() * np.log(np.maximum(1 - a_mean, 0.0)) + 4 * m * v
    return 24 * np.log(10) * v / (SPEED_OF_SOUND_M_S * loss)


def scattering(name: str, bands_hz: np.ndarray) -> np.ndarray:
    """A material's scattering coefficient per band (the module's doc: its one number at
    707 Hz, the odds growing as sqrt(f))."""
    from tutti.rooms.polyroom import SCATTERING

    s = float(np.clip(SCATTERING.get(name, 0.1), 0.0, 1.0))
    if s <= 0.0 or s >= 1.0:
        return np.full(len(bands_hz), s)
    odds = s / (1 - s) * np.sqrt(np.asarray(bands_hz, float) / SCATTER_MID_HZ)
    return odds / (1 + odds)


def scatters(room, bands_hz: np.ndarray, on: bool) -> np.ndarray:
    """A shoebox's scattering per surface and band, (6, bands); mirrors when off."""
    if not on:
        return np.zeros((6, len(bands_hz)))
    return np.array([scattering(m, bands_hz) for m in room.materials])


def groups(room, positions_m: list[np.ndarray]) -> tuple[list[int], np.ndarray, np.ndarray]:
    """Microphones gathered into spheres: each one's group, the spheres' centres (groups, 3)
    and radii (`RECEIVER_RADIUS_M`, less where a wall is nearer)."""
    which, members = [], []
    for p in positions_m:
        for g, ms in enumerate(members):
            if np.linalg.norm(p - ms[0]) <= GROUP_M:
                ms.append(p)
                which.append(g)
                break
        else:
            members.append([p])
            which.append(len(members) - 1)
    centres = np.array([np.mean(ms, axis=0) for ms in members])
    dims = np.array(room.dims_m)
    wall = np.minimum(centres, dims - centres).min(axis=1)
    return which, centres, np.minimum(RECEIVER_RADIUS_M, 0.9 * wall)


def _lambert(rng, normal: np.ndarray) -> np.ndarray:
    """Directions off a wall by the cosine law: the inward normal plus a unit vector."""
    v = rng.standard_normal(normal.shape)
    v /= np.linalg.norm(v, axis=1)[:, None]
    v += normal
    n = np.linalg.norm(v, axis=1)
    v[n < 1e-9] = normal[n < 1e-9]
    return v / np.maximum(n, 1e-9)[:, None]


def which_engine() -> str:
    """What runs the field's two loops (the rays' bounces here, the tail at the microphones
    in `shoebox._traced_tail`) and the engine's own diffuse tail (`shoebox.responses`):
    `ENGINE`, or the Python reference where roomsim is not installed."""
    if ENGINE == "rust":
        from tutti.rooms import gpu

        return "rust" if gpu.module() is not None else "numpy"
    if ENGINE != "numpy":
        raise ValueError(f"field.ENGINE {ENGINE!r}: rust or numpy")
    return ENGINE


def trace(
    room,
    source_m: np.ndarray,
    receivers_m: np.ndarray,
    radii_m: np.ndarray,
    t_max_s: float,
    *,
    bands_hz: np.ndarray,
    scatter: bool,
    exact_orders: int = 0,
    ism_s: float = 0.0,
    fade_s: float = 0.02,
    weights: np.ndarray | None = None,
    n_rays: int = RAYS,
    n_dirs: int = 96,
    seed: int = 0,
    smooth: bool = True,
    engine: str | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rays from a point in a shoebox (the module's doc). Returns

    - t (T,): the time grid's bin centres, seconds;
    - remaining (bands, T): the share of the emitted energy still travelling (an omni source);
    - w (receivers, channels, n_dirs, bands, T): the energy density at each receiver that the
      image sources do not carry, per unit of emitted energy and m^3, by the plane wave it
      arrives as (`shoebox.fibonacci_sphere(n_dirs)`: the direction it comes from) and the
      source's channel. `weights` (channels, rays, bands): each channel's energy per ray
      (|D|^2 toward `fibonacci_sphere(n_rays)`; None: one omni channel).

    Left out of w: a ray only mirrored so far that has bounced `exact_orders` times or fewer,
    or arrives before `ism_s` (over the `fade_s` before it the count fades in as the images
    fade out). Scattered rays always count.

    `engine` (None: `which_engine()`): the rays' bounces by "rust"
    (crates/roomsim/src/field.rs, on every core) or by "numpy", the reference
    (`_bounces_numpy`). Both take the same draws from numpy's generator, in the same order,
    and what they return is the same (tests/rooms/test_field.py).
    """
    from tutti.rooms.shoebox import fibonacci_sphere

    c = SPEED_OF_SOUND_M_S
    alpha = alphas(room, bands_hz)  # (6, B)
    scat = scatters(room, bands_hz, scatter)  # (6, B)
    rx = np.asarray(receivers_m, float).reshape(-1, 3)
    radii = np.broadcast_to(np.asarray(radii_m, float), (len(rx),))
    nt = int(np.ceil(t_max_s / BIN_S)) + 1
    rng = np.random.default_rng([seed, zlib.crc32(b"room rays")])
    plane = fibonacci_sphere(n_dirs)
    run = _bounces_rust if (engine or which_engine()) == "rust" else _bounces_numpy
    change, w = run(
        rng, np.array(room.dims_m, float), np.asarray(source_m, float),
        fibonacci_sphere(n_rays), rx, radii, alpha, scat, plane, t_max_s, nt,
        int(exact_orders), float(ism_s), float(fade_s), weights,
    )  # fmt: skip

    tb = (np.arange(nt) + 0.5) * BIN_S
    air = air_absorption_db_per_m(bands_hz, room.temp_c, room.rh_percent)
    air_t = 10 ** (-air[:, None] * c * tb[None, :] / 10)  # (B, T)
    remaining = np.clip(1.0 + np.cumsum(change[:, :nt], axis=1) / n_rays, 0.0, None) * air_t
    for ri in range(len(rx)):
        w[ri] /= BIN_S * (4.0 / 3.0 * np.pi * radii[ri] ** 3) * n_rays
    w *= air_t[None, None, None]
    if smooth:
        kd = np.clip(plane @ plane.T, 0.0, 1.0) ** KERNEL_POWER
        kd /= kd.sum(axis=0, keepdims=True)  # each arrival's energy spread, none made
        # each as one matrix product (over the plane waves, then over time). Written as
        # `einsum("ij,rcjbt->rcibt")` and a product per receiver, channel and plane wave
        # (thousands of small ones), the two took most of a trace's time
        w = np.moveaxis(np.tensordot(kd, w, axes=(1, 2)), 0, 2)
        w = (w.reshape(-1, nt) @ _late_smoother(nt).T).reshape(w.shape)
    return tb, remaining, w


def _bounces_rust(
    rng, dims, source_m, first, rx, radii, alpha, scat, plane, t_max_s, nt, exact_orders,
    ism_s, fade_s, weights,
):  # fmt: skip
    """`_bounces_numpy` by crates/roomsim/src/field.rs: every ray stepped a bounce at a time,
    each bounce's draws taken from `rng` as the reference takes them (a uniform per ray
    alive, then three normals per scattered ray), so the rays are the reference's own, and
    the count's sums taken in the reference's order."""
    from tutti.rooms import gpu

    def flat(x):
        return np.ascontiguousarray(x, float).ravel()

    nb = alpha.shape[1]
    tr = gpu.module().FieldRays(
        flat(dims), flat(source_m), flat(first), flat(rx),
        flat([radii[ri] ** 2 for ri in range(len(rx))]), nb, flat(alpha), flat(scat),
        flat(scat.mean(axis=1)), flat(plane), float(t_max_s), int(nt), BIN_S,
        SPEED_OF_SOUND_M_S, exact_orders, ism_s, fade_s,
    )  # fmt: skip
    alive = tr.alive()
    while alive:
        scattered = tr.bounce(rng.random(alive))
        alive = tr.turn(rng.standard_normal((scattered, 3)).ravel())
    change = np.asarray(tr.change()).reshape(nb, nt + 1)
    nc = 1 if weights is None else len(weights)
    w = tr.binned(None if weights is None else flat(weights))
    return change, np.asarray(w).reshape(len(rx), nc, len(plane), nb, nt)


def _bounces_numpy(
    rng, dims, source_m, first, rx, radii, alpha, scat, plane, t_max_s, nt, exact_orders,
    ism_s, fade_s, weights,
):  # fmt: skip
    """The rays' bounces, the reference: every ray to its next wall at once, until none is
    left. Returns the change in the energy the rays carry (bands, nt + 1) and the count
    (receivers, channels, plane waves, bands, nt): each stretch of a ray inside a receiver's
    sphere, its time (with the hand-over's fade) times the ray's energy and the channel's
    weight for the ray, summed by the plane wave it arrives as and its time bin."""
    c = SPEED_OF_SOUND_M_S
    q_wall = scat.mean(axis=1)  # the chance a ray is scattered at each wall
    n_rays, nb = len(first), alpha.shape[1]
    p = np.repeat(source_m[None, :], n_rays, axis=0)
    d = first.copy()
    a = np.ones((n_rays, nb))  # each ray's energy per band (per unit at the start)
    t = np.zeros(n_rays)
    order = np.zeros(n_rays, np.int32)
    spec = np.ones(n_rays, bool)  # only mirrored so far
    alive = np.arange(n_rays)
    change = np.zeros((nb, nt + 1))  # the change in the energy the rays carry, by time
    events = [[] for _ in rx]
    while len(alive):
        pp, dd = p[alive], d[alive]
        with np.errstate(divide="ignore", invalid="ignore"):
            tw = np.where(dd > 0, (dims - pp) / dd, np.where(dd < 0, -pp / dd, np.inf))
        ax = np.argmin(tw, axis=1)
        rows = np.arange(len(alive))
        dist = np.maximum(tw[rows, ax], 0.0)
        far = dd[rows, ax] > 0
        wall = 2 * ax + far  # x0, x1, y0, y1, floor, ceiling (shoebox.SURFACES)
        ta, sa, oa = t[alive], spec[alive], order[alive]
        for ri, rc in enumerate(rx):  # the segment's stretch inside each receiver's sphere
            v = rc[None, :] - pp
            proj = np.einsum("ij,ij->i", v, dd)
            d2 = np.einsum("ij,ij->i", v, v) - proj**2
            hit = np.nonzero(d2 < radii[ri] ** 2)[0]
            if not len(hit):
                continue
            half = np.sqrt(radii[ri] ** 2 - d2[hit])
            s0 = np.clip(proj[hit] - half, 0.0, dist[hit])
            s1 = np.clip(proj[hit] + half, 0.0, dist[hit])
            keep = s1 > s0
            hit, s0, s1 = hit[keep], s0[keep], s1[keep]
            if not len(hit):
                continue
            t_arr = ta[hit] + 0.5 * (s0 + s1) / c
            fade = np.clip((t_arr - (ism_s - fade_s)) / fade_s, 0.0, 1.0) if ism_s > 0 else 1.0
            wt = np.where(sa[hit], np.where(oa[hit] <= exact_orders, 0.0, fade**2), 1.0)
            got = wt > 0
            if not np.any(got):
                continue
            hit = hit[got]
            k = np.minimum(t_arr[got] / BIN_S, nt).astype(np.int64)
            di = np.argmax(-dd[hit] @ plane.T, axis=1)
            stretch = wt[got] * (s1[got] - s0[got]) / c
            events[ri].append((alive[hit], k, di, stretch, a[alive[hit]].copy()))
        # to the wall: it takes its share, mirrors the rest or scatters it
        p[alive] = pp + dist[:, None] * dd
        p[alive, ax] = np.where(far, dims[ax], 0.0)
        t[alive] = ta + dist / c
        e_was = a[alive]
        e = e_was * (1 - alpha[wall])
        q = q_wall[wall]
        go = rng.random(len(alive)) < q
        # a ray's bands split unevenly where the scattering depends on the band: the mirrored
        # branch keeps (1 - s) / (1 - q) of each, the scattered s / q (the mean stays right).
        # Once scattered a ray is the diffuse field's, and its later bounces mix it as a whole
        with np.errstate(divide="ignore", invalid="ignore"):
            keep_w = np.where(q[:, None] < 1, (1 - scat[wall]) / (1 - q[:, None]), 0.0)
            turn_w = np.where(q[:, None] > 0, scat[wall] / q[:, None], 0.0)
        first = sa[:, None]
        e = e * np.where(first, np.where(go[:, None], turn_w, keep_w), 1.0)
        a[alive] = e
        # what the rays carry changes here: the sum of the changes is the energy travelling
        k_wall = np.minimum(t[alive] / BIN_S, nt).astype(np.int64)
        np.add.at(change, (slice(None), k_wall), (e - e_was).T)
        new = dd.copy()
        new[rows, ax] = -new[rows, ax]
        if np.any(go):
            normal = np.zeros((int(go.sum()), 3))
            normal[np.arange(len(normal)), ax[go]] = np.where(far[go], -1.0, 1.0)
            new[go] = _lambert(rng, normal)
        d[alive] = new
        spec[alive] = sa & ~go
        order[alive] = oa + 1
        alive = alive[(t[alive] < t_max_s) & (e.max(axis=1) > 1e-9)]
    nc = 1 if weights is None else len(weights)
    n_dirs = len(plane)
    w = np.zeros((len(rx), nc, n_dirs, nb, nt))
    for ri, ev in enumerate(events):
        if not ev:
            continue
        ray = np.concatenate([x[0] for x in ev])
        k = np.concatenate([x[1] for x in ev])
        di = np.concatenate([x[2] for x in ev])
        stretch = np.concatenate([x[3] for x in ev])
        e = np.concatenate([x[4] for x in ev]) * stretch[:, None]
        ok = k < nt
        flat = (di * nt + k)[ok]
        for ci in range(nc):
            ec = e[ok] if weights is None else e[ok] * weights[ci][ray[ok]]
            for b in range(nb):
                w[ri, ci, :, b, :] = np.bincount(flat, ec[:, b], n_dirs * nt).reshape(n_dirs, nt)
    return change, w


def at_samples(w: np.ndarray, lead_s: np.ndarray, n: int, fs: float) -> np.ndarray:
    """The traced density (dirs, T) on n samples at fs, each direction's read `lead_s` early
    (a plane wave's time at the room's centre against the sphere's own): linear between the
    bins' centres, nothing outside them."""
    nt = w.shape[-1]
    tb = (np.arange(nt) + 0.5) * BIN_S
    # the grid's own span and no further: a sample past the last bin's end reads nothing
    last = int(min(n, np.ceil((nt * BIN_S + float(np.max(lead_s))) * fs) + 1))
    t = np.arange(last) / fs
    out = np.zeros((w.shape[0], n))
    for i, lead in enumerate(np.asarray(lead_s, float)):
        ti = t - lead
        out[i, :last] = np.where(ti <= nt * BIN_S, np.interp(ti, tb, w[i], left=0.0), 0.0)
    return out


def _late_smoother(nt: int) -> np.ndarray:
    """(T, T): each bin's energy spread over its neighbours, wider with the time elapsed
    (`LATE_SMOOTH`: the rays thin out as the field does); the early bins stay as they are."""
    i = np.arange(nt)
    sigma = LATE_SMOOTH * (i + 0.5)  # in bins: the share of the time elapsed, over the bin
    s = np.exp(-0.5 * ((i[:, None] - i[None, :]) / np.maximum(sigma[None, :], 1e-9)) ** 2)
    s[:, sigma < 0.75] = np.eye(nt)[:, sigma < 0.75]
    return s / s.sum(axis=0, keepdims=True)


def rt60_s(room, source_m: np.ndarray, *, bands_hz: np.ndarray, scatter: bool, n_rays=50_000):
    """The traced reverberation time per band (the slope from -5 to -35 dB)."""
    from tutti.rooms.polyroom import rt60_from_decay

    t_max = float(np.nanmax(eyring_s(room, bands_hz))) * 2.0
    none = np.zeros((0, 3))
    t, rem, _ = trace(
        room, source_m, none, 1.0, t_max, bands_hz=bands_hz, scatter=scatter, n_rays=n_rays
    )
    return rt60_from_decay(t, rem)
