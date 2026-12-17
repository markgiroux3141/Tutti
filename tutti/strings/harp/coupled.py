"""The harp's 47 strings joined to its body: the coupled modes (HP3 of docs/strings/HARP_PLAN.md).

**The engine** (the user's choice, 2026-12-04, over the plan's per-sample Udwadia-Kalaba: that
costs 8-16 s per second of audio for the whole harp in numpy, and its truncated free-end strings
play ~20 %/N sharp, wider than the sympathetic modes' spacing). The harp is linear apart from its
contacts, and the body's impedance at the attachments is ~1000 x the strings', so the coupling
is weak: each string mode keeps its identity except where another string's mode sits within the
coupling of it. So:

- every string mode of every string, both polarizations, is an *item*: its own complex
  frequency s = -sigma + j omega (HP1's losses), its end force per unit modal displacement
  g = T k + E I k^3, its modal mass M;
- the body (HP2) is seen through its admittance between *ports*: per string, the in-plane
  polarization's end moves the board along its normal by cos(theta) (theta the string's angle to
  the board: Woodhouse 2023 Eq. 10), the sideways one turns the board across the rib through the
  eyelet's lever (``body.eyelet_lever_m``);
- items a, b couple by (in coordinates scaled by sqrt(M))

      Delta_ab = -g_a g_b Y_pa,pb(w) / (2 w^2 sqrt(M_a M_b))

  (the weak-coupling result of Gough 1981 / Weinreich 1977, for a pinned string on a moving
  support: a mass-like support raises the frequency, a resistive one adds decay; the diagonal is
  HP2's ``body_sigma`` with the frequency shift added);
- items within the window whose coupling is strong against their detuning (> ``STRONG``) are
  joined into clusters and solved exactly; weaker links (> ``WEAK``) are added to first order
  (the tails of each mode on its neighbours) and second order (their shift of its frequency).

Each coupled mode is then a damped sinusoid with a shape over the items; rendering is a modal
sum of the strings' end forces into the body (``body.BodyModes.pressure_ports``). Sympathetic
strings come out: a mode of string 31 that sits near string 38's second partial is shared by
both. The body's own modes are not perturbed by the strings here (the strings' axial springs are
in the body already; their transverse loading of a body mode is second order).

**Contacts** are switches between mode sets with the state carried over: a damped (stopped)
string is the same items with the hand's loss added (``HAND_SIGMA``), and the state in item
coordinates is re-projected onto the new coupled modes. Discs (HP5) and the hands (HP6) are the
same mechanism.

**The axial force** (phantom partials): the plucked strings' transverse motion drives their
longitudinal modes (Woodhouse 2023 Eq. 14, after Bank & Sujbert 2005), whose force at the board
end pushes the board along the string, its normal share sin(theta). Woodhouse's finding for the
harp is kept: the squared-slope term of his Eq. 15 is dropped (a clamped end), which matched his
measurements and the pinned one did not.

The check of the engine is ``lagrange_reference``: the same strings and body joined exactly (the
constraint eliminated from the Lagrangian of Craig-Bampton strings, a full complex eigen-solution;
no weak-coupling approximation).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from functools import cache

import numpy as np
import scipy.sparse as sp
from scipy import linalg
from scipy.sparse.csgraph import connected_components

from tutti.core.common import rng
from tutti.strings.harp import body as hb
from tutti.strings.harp import finger as hf
from tutti.strings.harp import loud as hl
from tutti.strings.harp import radiation as hr
from tutti.strings.harp import strings as hs

WINDOW_HZ = 10.0  # pairs of items further apart than this are not coupled
STRONG = 0.1  # |Delta_ab| / |detuning| above this: solved exactly in a cluster
WEAK = 1e-3  # above this: first and second order; below: dropped (-60 dB)
HAND_SIGMA = 30.0
"""A damping hand's decay rate on every mode of the string (1/s; 60 dB in 0.23 s). Provisional:
model knowledge (a palm laid on the strings stops them within a few tenths of a second); the
hands proper are HP6."""

AXIAL_SHARE = 1e-3  # the axial force is computed for strings with this share of the energy
LOUD = hl.Loud()  # the loud window, on by default (reports/strings/harp/loud/README.md)

TUNING_SCATTER_CENTS = 3.0
"""The standard deviation of each string's tuning about the config's (cents), drawn per string
from ``rng(seed, 'harp tuning <label>')``. Provisional: model knowledge (a harp tuned by ear or a
clip-on tuner is a few cents off per string; Le Carrou 2009's measured harp had strings 38 and
42 ~5 cents flat). Without it, exact equal temperament puts octave partials within the body's
coupling of each other (string 30 and 37's second partial 0.017 Hz apart), and they share a slow
mode no real harp has (HP3 README). The user's choice, 2026-12-04."""

IN_PLANE, SIDEWAYS = 0, 1
_BODY = hb.Options()  # HP2's body


NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
PEDAL_LETTERS = ("D", "C", "B", "E", "F", "G", "A")  # left foot D C B, right foot E F G A
FLAT, NATURAL, SHARP = -1, 0, 1  # a pedal's three notches


@dataclass(frozen=True)
class Tuning:
    """Offsets from the config's flat tuning, in cents, by string label; and the discs engaged
    (0 flat, 1 natural, 2 sharp), by label.

    A disc is static here: it shortens the speaking length to 2^(-n/12) of the flat length (0.944
    natural, 0.891 sharp: docs/strings/HARP_PLAN.md, "Pedals", the physics' start) with the
    tension unchanged, so the pitch rises n semitones and the board end, the plucking position's
    fraction and the string's own loss law stay. Not here (HP5): the grip's added tension that
    regulation trims (unmeasured), the disc as a contact, a pedal moved under a ringing string,
    buzz; and the body's axial springs keep the flat length (``body.string_axial_stiffness``, 6 /
    12 % soft on a natural / sharp string)."""

    cents: tuple[tuple[str, float], ...] = ()
    discs: tuple[tuple[str, int], ...] = ()

    def string(self, label: str) -> hs.HarpString:
        s = hs.string(label)
        n = dict(self.discs).get(label, 0)
        if n:
            r = 2.0 ** (n / 12.0)
            s = replace(s, frequency_hz=s.frequency_hz * r, length_m=s.length_m / r)
        c = dict(self.cents).get(label, 0.0)
        return replace(s, frequency_hz=s.frequency_hz * 2.0 ** (c / 1200.0)) if c else s

    def with_pedals(self, pedals: dict) -> Tuning:
        """This tuning with the pedals set (letter -> ``FLAT`` / ``NATURAL`` / ``SHARP``; letters
        not named stay flat): every string of a letter gets that many discs."""
        bad = set(pedals) - set(PEDAL_LETTERS)
        if bad:
            raise ValueError(f"no pedal for {sorted(bad)}")
        discs = tuple(
            (lab, pedals.get(letter(lab), FLAT) + 1)
            for lab in labels()
            if pedals.get(letter(lab), FLAT) != FLAT
        )
        return replace(self, discs=discs)

    def with_pedal(self, letter_name: str, notch: int) -> Tuning:
        """This tuning with one pedal moved: every string of ``letter_name`` gets ``notch`` + 1
        discs (``FLAT`` / ``NATURAL`` / ``SHARP``), the other strings' discs as they were."""
        if letter_name not in PEDAL_LETTERS:
            raise ValueError(f"no pedal for {letter_name}")
        if notch not in (FLAT, NATURAL, SHARP):
            raise ValueError(f"a pedal has no notch {notch}")
        d = {lab: n for lab, n in self.discs if letter(lab) != letter_name}
        if notch != FLAT:
            d.update({lab: notch + 1 for lab in labels() if letter(lab) == letter_name})
        return replace(self, discs=tuple((lab, d[lab]) for lab in labels() if lab in d))

    def midi(self, label: str) -> int:
        """The string's sounding pitch (MIDI note) under the discs, the cents scatter aside."""
        return natural_midi(label) - 1 + dict(self.discs).get(label, 0)

    @classmethod
    def scattered(
        cls,
        seed: int = 0,
        sigma_cents: float = TUNING_SCATTER_CENTS,
        fixed: tuple[tuple[str, float], ...] = (),
    ) -> Tuning:
        """One harp's tuning: every string off by a normal draw (``TUNING_SCATTER_CENTS``), one
        stream per string; ``fixed`` overrides strings by label."""
        d = {
            lab: sigma_cents * float(rng(seed, f"harp tuning {lab}").standard_normal())
            for lab in labels()
        }
        d.update(dict(fixed))
        return cls(tuple(sorted(d.items())))


def cents_for_partial(label: str, n: int, f_hz: float) -> float:
    """The tuning (cents from the config's) that puts string ``label``'s n-th partial at ``f_hz``,
    its stiffness included."""
    s = hs.string(label)
    f1 = f_hz / n
    for _ in range(6):
        f1 *= f_hz / float(replace(s, frequency_hz=f1).mode_hz(n))
    return 1200.0 * math.log2(f1 / s.frequency_hz)


def labels() -> list[str]:
    return [s["label"] for s in hs.load()["strings"]]


@cache
def natural_midi(label: str) -> int:
    """String ``label``'s pitch with its natural disc (the config's flat tuning + 1 semitone)."""
    f = hs.string(label).frequency_hz
    return round(69.0 + 12.0 * math.log2(f / 440.0)) + 1


def letter(label: str) -> str:
    """The string's letter (its pedal): C ... B."""
    return NOTE_NAMES[natural_midi(label) % 12]


HARP_TUNING = Tuning.scattered(0)  # the default harp: seed 0's scatter


# --- the items and the ports -------------------------------------------------------------------


@dataclass(frozen=True)
class Items:
    """Every string mode of every polarization (index a), in string order then polarization."""

    string: np.ndarray  # 0 (string 00) ... 46 (string 45)
    pol: np.ndarray  # IN_PLANE or SIDEWAYS
    n: np.ndarray  # the mode number
    omega: np.ndarray
    sigma: np.ndarray  # the string's own loss (and a hand's, if damped)
    gain: np.ndarray  # g = T k + E I k^3, N per m of modal displacement
    mass: np.ndarray  # mu L / 2

    @property
    def port(self) -> np.ndarray:
        return 2 * self.string + self.pol

    def of(self, string: int, pol: int | None = None) -> np.ndarray:
        sel = self.string == string
        if pol is not None:
            sel &= self.pol == pol
        return np.nonzero(sel)[0]


@cache
def _string_modes(tuning: Tuning, label: str) -> hs.Modes:
    return tuning.string(label).modes()


def items(tuning: Tuning, damped: frozenset, only: frozenset | None) -> Items:
    cols = {k: [] for k in ("string", "pol", "n", "omega", "sigma", "gain", "mass")}
    for i, lab in enumerate(labels()):
        if only is not None and lab not in only:
            continue
        m = _string_modes(tuning, lab)
        sig = m.sigma + (HAND_SIGMA if lab in damped else 0.0)
        for pol in (IN_PLANE, SIDEWAYS):
            k = m.n.size
            cols["string"].append(np.full(k, i))
            cols["pol"].append(np.full(k, pol))
            cols["n"].append(m.n)
            cols["omega"].append(m.omega)
            cols["sigma"].append(sig)
            cols["gain"].append(m.bridge_force_gain())
            cols["mass"].append(np.full(k, m.modal_mass_kg))
    return Items(**{k: np.concatenate(v) for k, v in cols.items()})


def ports(b: hb.BodyModes) -> np.ndarray:
    """(94, n_modes): row 2 i the in-plane end of string i on the board's normal, cos(theta)
    times the board's shape there; row 2 i + 1 its sideways end, the eyelet's lever times the
    board's slope across the rib."""
    cos_t = np.array([math.cos(math.radians(s["angle_deg"])) for s in hs.load()["strings"]])
    lever = hb.eyelet_lever_m()
    out = np.empty((2 * cos_t.size, b.f_hz.size))
    out[0::2] = (b.phi_strings * cos_t[None, :]).T
    out[1::2] = (b.slope_strings * lever[None, :]).T
    return out


def axial_ports(b: hb.BodyModes) -> np.ndarray:
    """(47, n_modes): each string's axial force on the board's normal: sin(theta) times the
    board's shape there."""
    sin_t = np.array([math.sin(math.radians(s["angle_deg"])) for s in hs.load()["strings"]])
    return (b.phi_strings * sin_t[None, :]).T


def _y(b: hb.BodyModes, f_hz: np.ndarray, ua: np.ndarray, ub: np.ndarray) -> np.ndarray:
    """Y between port shapes ua[i] and ub[i] at f_hz[i] (row by row)."""
    s = 2j * math.pi * f_hz
    return s * (ua * ub / b._den(f_hz)).sum(axis=1)


# --- the coupled modes -------------------------------------------------------------------------


@dataclass(frozen=True)
class Coupled:
    """The coupled modes: ``lam`` (N,) complex frequencies, ``right`` (N items x N modes) and
    ``left`` (N modes x N items) their shapes, so an item-space state z(t) = R e^{lam t} L z(0)
    (z_a = sqrt(M_a) times the analytic amplitude of item a's modal displacement)."""

    items: Items
    lam: np.ndarray
    s_items: np.ndarray  # each item's own complex frequency with its body coupling (diagonal)
    right: sp.csc_matrix
    left: sp.csr_matrix
    port_shapes: np.ndarray
    body: hb.BodyModes
    tuning: Tuning
    damped: frozenset
    info: dict
    cluster: np.ndarray  # (N,) each item's cluster (a singleton its own): mode k is item k's

    def end_force(self) -> sp.csr_matrix:
        """(94 ports x N modes): each port's end force per unit modal amplitude."""
        it = self.items
        g = sp.csr_matrix(
            (it.gain / np.sqrt(it.mass), (it.port, np.arange(it.n.size))),
            shape=(self.port_shapes.shape[0], it.n.size),
        )
        return (g @ self.right).tocsr()


@cache
def coupled(
    tuning: Tuning = HARP_TUNING,
    damped: frozenset = frozenset(),
    only: frozenset | None = None,
    body_opt: hb.Options = _BODY,
) -> Coupled:
    """The coupled modes of the strings (all, or ``only`` these labels) on HP2's body (its
    ``Options``), with the strings in ``damped`` held by a hand."""
    b = hb.modes(None, hb.Setup(), 0, body_opt)
    it = items(tuning, damped, only)
    pshape = ports(b)
    n_items = it.n.size
    w = it.omega
    f = w / (2 * math.pi)
    u = pshape[it.port]  # (N, n_body)
    scale = it.gain / np.sqrt(it.mass)
    s_own = -it.sigma + 1j * np.sqrt(np.maximum(w * w - it.sigma**2, 0.0))
    d_self = np.empty(n_items, dtype=complex)
    for lo in range(0, n_items, 4000):
        sl = slice(lo, lo + 4000)
        y = _y(b, f[sl], u[sl], u[sl])
        d_self[sl] = -(scale[sl] ** 2) * y / (2 * w[sl] ** 2)
    s_t = s_own + d_self
    # the pairs within the window
    order = np.argsort(w, kind="stable")
    ws = w[order]
    end = np.searchsorted(ws, ws + 2 * math.pi * WINDOW_HZ, side="right")
    counts = end - np.arange(n_items) - 1
    pa_s = np.repeat(np.arange(n_items), counts)
    starts = np.cumsum(counts) - counts
    pb_s = pa_s + 1 + (np.arange(pa_s.size) - np.repeat(starts, counts))
    pa, pb = order[pa_s], order[pb_s]
    delta = np.empty(pa.size, dtype=complex)
    for lo in range(0, pa.size, 6000):
        a, c = pa[lo : lo + 6000], pb[lo : lo + 6000]
        wbar = 0.5 * (w[a] + w[c])
        y = _y(b, wbar / (2 * math.pi), u[a], u[c])
        delta[lo : lo + 6000] = -scale[a] * scale[c] * y / (2 * wbar**2)
    detune = np.abs(s_t[pa] - s_t[pb])
    ratio = np.abs(delta) / np.maximum(detune, 1e-12)
    strong = ratio > STRONG
    keep = ratio > WEAK
    pa, pb, delta, strong = pa[keep], pb[keep], delta[keep], strong[keep]
    g = sp.coo_matrix((np.ones(strong.sum()), (pa[strong], pb[strong])), shape=(n_items, n_items))
    n_comp, comp = connected_components(g, directed=False)
    inside = comp[pa] == comp[pb]  # pairs inside a cluster: solved exactly
    outside = ~inside
    # build each cluster's matrix; singletons vectorised
    size = np.bincount(comp, minlength=n_comp)
    lam = s_t.copy()
    r_rows, r_cols, r_vals = [], [], []
    l_rows, l_cols, l_vals = [], [], []
    # the weak links across clusters, both directions: (member a, outsider o, Delta)
    oa = np.concatenate([pa[outside], pb[outside]])
    oo = np.concatenate([pb[outside], pa[outside]])
    od = np.concatenate([delta[outside], delta[outside]])
    single = size[comp] == 1
    # singletons: second-order shift, then first-order tails
    s_mask = single[oa]
    shift = np.zeros(n_items, dtype=complex)
    np.add.at(shift, oa[s_mask], od[s_mask] ** 2 / (s_t[oa[s_mask]] - s_t[oo[s_mask]]))
    lam[single] = s_t[single] + shift[single]
    idx = np.nonzero(single)[0]
    r_rows.append(idx)
    r_cols.append(idx)
    r_vals.append(np.ones(idx.size, dtype=complex))
    l_rows.append(idx)
    l_cols.append(idx)
    l_vals.append(np.ones(idx.size, dtype=complex))
    a_s, o_s, d_s = oa[s_mask], oo[s_mask], od[s_mask]
    tail = d_s / (lam[a_s] - s_t[o_s])
    r_rows.append(o_s)
    r_cols.append(a_s)
    r_vals.append(tail)
    l_rows.append(a_s)
    l_cols.append(o_s)
    l_vals.append(tail)
    # clusters
    multi = np.nonzero(size > 1)[0]
    members = {c: np.nonzero(comp == c)[0] for c in multi}
    in_pairs = {c: [] for c in multi}
    for k in np.nonzero(inside)[0]:
        c = comp[pa[k]]
        if c in in_pairs:
            in_pairs[c].append(k)
    out_by = {c: [] for c in multi}
    for k in np.nonzero(~s_mask)[0]:
        out_by[comp[oa[k]]].append(k)
    largest = 0
    for c in multi:
        mem = members[c]
        largest = max(largest, mem.size)
        pos = {a: i for i, a in enumerate(mem)}
        mat = np.diag(s_t[mem]).astype(complex)
        for k in in_pairs[c]:
            i, j = pos[pa[k]], pos[pb[k]]
            mat[i, j] += delta[k]
            mat[j, i] += delta[k]
        links = out_by[c]
        centre = np.mean(s_t[mem])
        if links:  # second order through the outsiders (Lowdin partitioning)
            la, lo_, ld = oa[links], oo[links], od[links]
            outs = np.unique(lo_)
            cpl = np.zeros((mem.size, outs.size), dtype=complex)
            opos = {o: i for i, o in enumerate(outs)}
            for a_, o_, d_ in zip(la, lo_, ld, strict=True):
                cpl[pos[a_], opos[o_]] += d_
            mat += (cpl / (centre - s_t[outs])[None, :]) @ cpl.T
        ev, vr = linalg.eig(mat)
        vl = linalg.inv(vr)
        lam[mem] = ev
        rr, cc = np.meshgrid(mem, mem, indexing="ij")
        r_rows.append(rr.ravel())
        r_cols.append(cc.ravel())
        r_vals.append(vr.ravel())
        l_rows.append(cc.ravel())  # left: (mode, item)
        l_cols.append(rr.ravel())
        l_vals.append(vl.T.ravel())
        if links:
            tails_r = (cpl.T @ vr) / (ev[None, :] - s_t[outs][:, None])  # (outs, modes)
            tails_l = (vl @ cpl) / (ev[:, None] - s_t[outs][None, :])  # (modes, outs)
            ro, co = np.meshgrid(outs, mem, indexing="ij")
            r_rows.append(ro.ravel())
            r_cols.append(co.ravel())
            r_vals.append(tails_r.ravel())
            lm, lo2 = np.meshgrid(mem, outs, indexing="ij")
            l_rows.append(lm.ravel())
            l_cols.append(lo2.ravel())
            l_vals.append(tails_l.ravel())
    right = sp.csc_matrix(
        (np.concatenate(r_vals), (np.concatenate(r_rows), np.concatenate(r_cols))),
        shape=(n_items, n_items),
    )
    left = sp.csr_matrix(
        (np.concatenate(l_vals), (np.concatenate(l_rows), np.concatenate(l_cols))),
        shape=(n_items, n_items),
    )
    # the first-order tails leave each mode's left and right shapes overlapping by 1 + sum of the
    # tails squared (second order): normalise the left rows so that L R has a unit diagonal. Without
    # it R L was not the identity (string 32's fundamental put back as 1.0019 of itself), so every
    # hand-back into the coupled modes stepped the force by ~0.2 % of the fundamental: at -54 dB,
    # masked at a pluck, a click at the loud window's end once the note has decayed (32 f: +35 dB
    # above 2 kHz there; reports/strings/harp/tone2/README.md)
    nrm = np.asarray(left.multiply(right.T.tocsr()).sum(axis=1)).ravel()
    left = (sp.diags(1.0 / nrm) @ left).tocsr()
    bw = b.zeta * b.omega
    info = {
        "items": int(n_items),
        "pairs_kept": int(pa.size),
        "strong_pairs": int(strong.sum()),
        "clusters": int(multi.size),
        "largest_cluster": int(largest),
        "max_self_coupling_per_s": float(np.max(np.abs(d_self))),
        "smallest_body_bandwidth_per_s_below_2k5": float(np.min(bw[b.f_hz < 2500.0])),
    }
    return Coupled(it, lam, s_t, right, left, pshape, b, tuning, damped, info, comp)


# --- playing it ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class PluckAt:
    t_s: float
    label: str
    pluck: hs.Pluck = hs.Pluck()


@dataclass(frozen=True)
class FingerAt:
    """A fingertip's whole gesture on string ``label`` from ``t_s`` (the approach) to its release
    (``finger.play``): the string leaves the coupled modes at the gesture's start, runs on its
    own modes with rigid ends under the contact, its end forces driving the body, and comes back
    at the release. The body's impedance is ~1000 x the string's, so the rigid end is a small
    error over the window (the depth pass's check, ``tests/strings/test_harp_finger.py``)."""

    t_s: float
    label: str
    gesture: hf.Gesture = hf.Gesture()
    pad: hf.Pad = hf.Pad()


@dataclass(frozen=True)
class DampAt:
    """From ``t_s`` on, these strings are held by a hand (the set replaces the previous one)."""

    t_s: float
    labels: frozenset


@dataclass(frozen=True)
class PedalAt:
    """From ``t_s`` on, pedal ``letter`` is at ``notch`` (``FLAT`` / ``NATURAL`` / ``SHARP``):
    every string of that letter has that many discs engaged (``Tuning.with_pedal``). A string of
    the letter that is ringing goes on from the disc's grip (``disc_map``); one a finger holds at
    that moment is an error (the player times a change between the letter's notes), and a loud
    window ends before the change, as before a string's next gesture."""

    t_s: float
    letter: str
    notch: int


def disc_map(old: hs.Modes, new: hs.Modes) -> np.ndarray:
    """(K_new, K_old): a string's modal displacements (or velocities) after its speaking length
    changes from ``old``'s to ``new``'s at the neck end (x from the board, the shapes sin(n pi x /
    L)), the tension as the discs leave it (``Tuning``).

    Shortened (a disc engages): the disc's pins take the string at its point L_new and hold it on
    the line; the string stays whole, so the part below is the old shape less the straight line
    from the board's end to the displacement the pins took away (a point held on a string bends it
    straight to its ends, the static shape: a kink at the disc, not a step), projected on the new
    modes; the bit above the disc is out of the speaking length, as the static discs leave it.
    Lengthened (a disc lets go): the string was held at 0 at the old end, so the old shape
    continues at rest out to the new end (0 there, moving 0), projected.

    The grip as instant and rigid: design (the disc's rotation and its pins' stiffness aren't
    published, docs/strings/HARP_PLAN.md "Discs, pedals and buzz"); a click at the change, the
    string's own, is then the most the grip can give. HARP_PLAN.md calls the slide a contact: this
    is its rigid, instant limit."""
    l1, l2 = old.string.length_m, new.string.length_m
    a = min(l1, l2)
    al = old.n * math.pi / l1  # (K_old,)
    be = new.n * math.pi / l2  # (K_new,)
    d = be[:, None] - al[None, :]
    s_ = be[:, None] + al[None, :]
    same = np.abs(d) < 1e-9 * s_
    d_safe = np.where(same, 1.0, d)
    integ = 0.5 * (np.where(same, a, np.sin(d * a) / d_safe) - np.sin(s_ * a) / s_)
    p = (2.0 / l2) * integ
    if l2 < l1:  # the pins take the displacement at L_new away, by a straight line from the board
        # (2 / L) int_0^L (x / L) sin(m pi x / L) dx
        b = 2.0 * (-1.0) ** (new.n + 1) / (new.n * math.pi)
        p = p - np.outer(b, np.sin(al * l2))
    return p


def pluck_state(c: Coupled, label: str, p: hs.Pluck) -> np.ndarray:
    """The item-space state (N,) a pluck leaves: HP1's release (the slip phase on the string's
    own modes), split into the polarizations by the pull's angle from the board's plane."""
    s = c.tuning.string(label)
    m = _string_modes(c.tuning, label)
    q, v, _ = hs.release_state(s, p, m)
    a = q - 1j * (v + m.sigma * q) / m.omega_d
    z = np.zeros(c.items.n.size, dtype=complex)
    ang = math.radians(p.angle_deg)
    root_m = math.sqrt(m.modal_mass_kg)
    z[c.items.of(s.index, IN_PLANE)] = root_m * a * math.cos(ang)
    z[c.items.of(s.index, SIDEWAYS)] = root_m * a * math.sin(ang)
    return z


def take_string(c: Coupled, z: np.ndarray, label: str) -> tuple[np.ndarray, np.ndarray]:
    """String ``label``'s modal state (q, v: (2, K), in-plane then sideways) in the item-space
    state ``z``, which loses it (its items set to 0)."""
    s = c.tuning.string(label)
    m = _string_modes(c.tuning, label)
    root_m = math.sqrt(m.modal_mass_kg)
    q, v = np.zeros((2, m.n.size)), np.zeros((2, m.n.size))
    for k, pol in enumerate((IN_PLANE, SIDEWAYS)):
        ids = c.items.of(s.index, pol)
        a = z[ids] / root_m
        q[k] = a.real
        v[k] = -m.omega_d * a.imag - m.sigma * a.real  # a = q - j (v + sigma q) / omega_d
        z[ids] = 0.0
    return q, v


def put_string(c: Coupled, label: str, q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """The item-space state of string ``label`` alone in modal state (q, v: (2, K))."""
    s = c.tuning.string(label)
    m = _string_modes(c.tuning, label)
    root_m = math.sqrt(m.modal_mass_kg)
    z = np.zeros(c.items.n.size, dtype=complex)
    for k, pol in enumerate((IN_PLANE, SIDEWAYS)):
        z[c.items.of(s.index, pol)] = root_m * (q[k] - 1j * (v[k] + m.sigma * q[k]) / m.omega_d)
    return z


@dataclass
class Performance:
    """What a list of events leaves: the port forces (94 + 47 axial, time) and the segments'
    coupled amplitudes (for the measurements: ``components``)."""

    forces: np.ndarray  # (94, n): the strings' transverse end forces at the ports
    axial: np.ndarray  # (47, n): the axial forces (along the string)
    segments: list  # (t0_s, t1_s, Coupled, amplitudes (N,) at t0)
    fs: float
    windows: list = field(default_factory=list)  # (t_s, label, finger.Window) per FingerAt
    rings: list = field(default_factory=list)  # (t_s, label, loud.Ring) per loud window


def perform(
    events: list,
    seconds: float,
    fs: float = 48_000.0,
    tuning: Tuning = HARP_TUNING,
    axial: bool = True,
    only: frozenset | None = None,
    body_opt: hb.Options = _BODY,
    render: bool = True,
    loud: hl.Loud | None = LOUD,
) -> Performance:
    """Play ``events`` (``PluckAt``, ``FingerAt``, ``DampAt``, ``PedalAt``) for ``seconds``:
    piecewise between events, each piece a modal sum of the current coupled modes (modes below
    -140 dB of the largest are not rendered). A ``FingerAt`` takes its string out at ``t_s`` and
    puts it back at its release (a later event, known once ``finger.play`` has run); its end
    forces over the
    window are added to the string's ports, and its axial force there as the stretch's static
    part, built up quasi-statically with the pull (``window_axial``), so the axial force is
    continuous through the release. ``render=False`` keeps only the pieces'
    amplitudes (for ``components``). ``loud`` (a ``loud.Loud``, on by default; None: the linear
    harp, for the engine's checks): after each finger's release the
    string stays out for the loud window (the air's quadratic drag, tension modulation), its end
    and axial forces driving the body and its state driving the other strings' forced motion
    (``others``), and comes back on its own modes when the window ends (``own_modes``), its
    axial force going on from the window's (``axial_force``'s ``pre``). A ``PedalAt`` moves a
    pedal: the coupled modes rebuilt on the new tuning, its letter's strings carried across the
    disc's grip (``disc_map``)."""
    n_out = int(round(seconds * fs)) if render else 0
    t = np.arange(n_out) / fs
    damped: frozenset = frozenset()
    c = coupled(tuning, damped, only, body_opt)
    amp = np.zeros(c.items.n.size, dtype=complex)  # coupled-mode amplitudes at t0
    t0 = 0.0
    forces = np.zeros((c.port_shapes.shape[0], n_out))
    ax = np.zeros((len(labels()), n_out))
    segments = []
    queue = sorted(events, key=lambda e: e.t_s)
    held: dict = {}  # label -> the finger's window while it holds the string
    windows = []  # (t_s, label, Window): what the fingers did
    rings = []  # (t_s, label, loud.Ring): the loud windows
    hist: dict = {}  # label -> its last slopes, for the axial force's next piece (_history)
    back = np.zeros(c.items.n.size, dtype=complex)  # released strings, on their own modes
    while True:
        t1 = min(queue[0].t_s, seconds) if queue else seconds
        if t1 > t0 and np.any(amp != 0):
            if render:
                _render(c, amp, t0, t1, t, fs, forces, ax if axial else None, hist)
            segments.append((t0, t1, c, amp.copy()))
        if t1 >= seconds:
            break
        z = c.right @ (amp * np.exp(c.lam * (t1 - t0)))  # the state in item space at t1
        while queue and queue[0].t_s == t1:
            e = queue.pop(0)
            if isinstance(e, DampAt):
                damped = frozenset(e.labels)
                c = coupled(tuning, damped, only, body_opt)
            elif isinstance(e, FingerAt):
                if e.label in held:
                    raise ValueError(f"string {e.label} is already held at {e.t_s} s")
                q0, v0 = take_string(c, z, e.label)
                hist.pop(e.label, None)  # its axial force is the window's, then the ring's
                m = _string_modes(tuning, e.label)
                w = hf.play(m, e.gesture, e.pad, q0, v0, fs_out=fs)
                t_rel = e.t_s + w.seconds
                i_rel = sample_at(t_rel, fs)  # the loud window's or the next piece's first sample
                r = None
                if loud is not None:
                    # the window ends before the string's next gesture lands (a string plucked
                    # again inside it: its drag still runs, but the finger takes the string)
                    nxt = next(
                        (
                            q.t_s
                            for q in queue
                            if (isinstance(q, FingerAt) and q.label == e.label)
                            or (isinstance(q, PedalAt) and q.letter == letter(e.label))
                        ),
                        None,
                    )
                    lo = loud
                    if nxt is not None:
                        n_cap = math.floor((nxt - i_rel / fs) * fs) - 1
                        if n_cap < 1:
                            raise ValueError(
                                f"string {e.label}: the gesture or pedal at {nxt} s comes before"
                                f" the one at {e.t_s} s is released ({t_rel:.4f} s)"
                            )
                        lo = replace(loud, max_s=min(loud.max_s, n_cap / fs))
                    si = c.tuning.string(e.label).index
                    lam = np.stack([c.s_items[c.items.of(si, p)] for p in (IN_PLANE, SIDEWAYS)])
                    # the loud window starts on that sample: the release state runs on freely
                    # for the fraction of a sample (< 1 / fs) to it
                    zr = (w.q - 1j * (w.v - lam.real * w.q) / lam.imag) * np.exp(
                        lam * (i_rel / fs - t_rel)
                    )
                    r = hl.ring(m, lam, zr.real, (lam * zr).real, lo, fs, others(c, e.label))
                    t_rel = i_rel / fs
                    rings.append((t_rel, e.label, r))
                held[e.label] = r if r is not None else w
                windows.append((e.t_s, e.label, w))
                if render:
                    _add_window(c, e.label, w, e.t_s, forces, ax if axial else None, i_rel)
                    if r is not None:
                        _add_ring(c, e.label, r, t_rel, forces, ax if axial else None)
                rel = _Release(t_rel + (r.seconds if r is not None else 0.0), e.label)
                queue.append(rel)
                queue.sort(key=lambda x: x.t_s)
            elif isinstance(e, PedalAt):
                new_t = tuning.with_pedal(e.letter, e.notch)
                if new_t != tuning:
                    labs = [
                        lab
                        for lab in labels()
                        if letter(lab) == e.letter and (only is None or lab in only)
                    ]
                    busy = sorted(lab for lab in labs if lab in held)
                    if busy:
                        raise ValueError(
                            f"pedal {e.letter} moved at {e.t_s} s while a finger holds {busy}"
                        )
                    z = z + c.right @ back  # the strings handed back at this instant
                    states = {
                        lab: take_string(c, z, lab)
                        for lab in labels()
                        if only is None or lab in only
                    }
                    for lab in labs:
                        pm = disc_map(_string_modes(tuning, lab), _string_modes(new_t, lab))
                        q, v = states[lab]
                        states[lab] = (q @ pm.T, v @ pm.T)
                        hist.pop(lab, None)  # its axial force starts afresh on the new length
                    tuning = new_t
                    c = coupled(tuning, damped, only, body_opt)
                    back = np.zeros(c.items.n.size, dtype=complex)
                    z = np.zeros(c.items.n.size, dtype=complex)
                    for lab, (q, v) in states.items():
                        z = z + put_string(c, lab, q, v)
            elif isinstance(e, _Release):
                w = held.pop(e.label)
                back = back + own_modes(c, e.label, put_string(c, e.label, w.q, w.v))
                if isinstance(w, hl.Ring):  # the coupled piece's axial goes on from the ring's
                    hist[e.label] = _history(c.tuning.string(e.label), w.slopes, fs)
                else:  # a finger's release: the window's quasi-static stretch, at rest
                    hist.pop(e.label, None)
            else:
                z = z + pluck_state(c, e.label, e.pluck)
                hist.pop(e.label, None)  # released from rest
        for lab in held:  # a held string stays out (a DampAt rebuilt the modes, a pluck added)
            take_string(c, z, lab)
        # the modes' amplitudes, refined twice: the tails make L only nearly R's inverse (up to
        # 1.6e-2 of a string's state misplaced, 2.4e-4 after one refinement, 5e-6 after two;
        # a step at every hand-back)
        amp = c.left @ z
        for _ in range(2):
            amp = amp + c.left @ (z - c.right @ amp)
        amp = amp + back
        back[:] = 0.0
        t0 = t1
    return Performance(forces, ax, segments, fs, windows, rings)


def own_modes(c: Coupled, label: str, z: np.ndarray) -> np.ndarray:
    """The coupled modes' amplitudes (N,) that put string ``label``'s item state ``z`` (only its
    items set) back on its own modes. Mode k belongs to item k (a singleton with its first-order
    tails, or a cluster member), so the string's modes are its items' and those of the strong
    clusters it is in: solved for the string's items at ``z`` and the clusters' other strings'
    items at rest. The weak links' tails then carry the other strings' forced (sympathetic) motion,
    which goes on from the loud window (``others``), while a near-unison partner in a cluster starts
    at rest and beats in, as it would. ``left @ z`` instead set every other item to zero, and
    their sympathetic motion restarted at each release: a click at the loud window's end, when the
    string comes back after up to 2 s out of the coupled modes (30 p: +45 dB above 2 kHz from the
    other strings' ports, reports/strings/harp/tone2/README.md)."""
    ids, rows, inv = _own(c, c.tuning.string(label).index)
    amp = np.zeros(c.items.n.size, dtype=complex)
    amp[rows] = inv @ z[ids]
    return amp


_OWN: dict = {}


def _own(c: Coupled, si: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """String ``si``'s items, its modes (its items' and its clusters' members) and the map
    (len(rows), len(ids)) from its items' state to their amplitudes."""
    key = (id(c), si)
    if key not in _OWN:
        ids = c.items.of(si)
        rows = np.nonzero(np.isin(c.cluster, c.cluster[ids]))[0]  # ids and their partners
        r = c.right[rows][:, rows].toarray()
        inv = np.linalg.inv(r)[:, np.searchsorted(rows, ids)]
        _OWN[key] = (ids, rows, inv)
    return _OWN[key]


def others(c: Coupled, label: str) -> np.ndarray:
    """(94, 2 K): every port's force but the string's own, linear in string ``label``'s item
    state, through its own modes (``own_modes``): the other strings' forced (sympathetic) motion
    while it is out of the coupled modes in the loud window, driven by the window's own motion,
    so they are already in it when the string comes back (and a string's pitch glide there
    drives them, as a linear stand-in could not: it ran out of phase within 2 s)."""
    si = c.tuning.string(label).index
    _, rows, inv = _own(c, si)
    e = c.end_force()[:, rows].toarray()
    e[2 * si : 2 * si + 2] = 0.0  # its own ports: the window's end forces
    return e @ inv


@dataclass(frozen=True)
class _Release:
    t_s: float
    label: str


def sample_at(t_s: float, fs: float) -> int:
    """The first output sample at or after ``t_s``: the one rule for where every piece, finger's
    window and loud window starts and ends, so consecutive ones tile the output with no sample
    counted twice or left out. (Before 2026-12-05 the windows rounded and the pieces took
    t >= t0: a release on a half sample rounded down counted the end force twice, a full-size
    one-sample click on the board, reports/strings/harp/tone2/README.md.) The tolerance takes
    float error off exact sample times."""
    return int(math.ceil(t_s * fs - 1e-6))


def _add_ring(c: Coupled, label: str, r: hl.Ring, t_s: float, forces: np.ndarray, ax) -> None:
    """A loud window: the string's end forces at its two ports and its axial force, from ``t_s``."""
    if forces.shape[1] == 0:
        return
    s = c.tuning.string(label)
    i0 = sample_at(t_s, r.fs)
    n = min(r.n_steps, forces.shape[1] - i0)
    if n <= 0:
        return
    forces[2 * s.index, i0 : i0 + n] += r.end_force[0, :n]
    forces[2 * s.index + 1, i0 : i0 + n] += r.end_force[1, :n]
    if r.driven is not None:  # the other strings' forced motion at their ports
        forces[:, i0 : i0 + n] += r.driven[:, :n]
    rows = [sl for sl in r.slopes if sl.shape[0]]
    if ax is not None and rows:
        ax[s.index, i0 : i0 + n] += axial_force(s, rows, r.fs, r.n_steps)[:n]


def _add_window(
    c: Coupled,
    label: str,
    w: hf.Window,
    t_s: float,
    forces: np.ndarray,
    ax: np.ndarray | None = None,
    i_rel: int | None = None,
) -> None:
    """A finger's window: the held string's end forces at its two ports and (``ax``) its axial
    force (``window_axial``), from ``t_s`` up to the release's first sample ``i_rel`` (the loud
    window's or the next piece's, which carries the release state on)."""
    if forces.shape[1] == 0:
        return
    s = c.tuning.string(label)
    i = s.index
    i0 = sample_at(t_s, w.fs_out)
    n = min(w.end_force.shape[1], forces.shape[1] - i0)
    if i_rel is not None:
        n = min(n, i_rel - i0)
    if n <= 0:
        return
    forces[2 * i, i0 : i0 + n] += w.end_force[0, :n]
    forces[2 * i + 1, i0 : i0 + n] += w.end_force[1, :n]
    if ax is not None and i_rel is not None:
        f = window_axial(s, _string_modes(c.tuning, label), w, i_rel - i0)
        hi = min(i0 + f.size, ax.shape[1])
        ax[i, i0:hi] += f[: hi - i0]


def window_axial(s: hs.HarpString, m: hs.Modes, w: hf.Window, n: int) -> np.ndarray:
    """The axial force at the board over a finger's window (``n`` samples at ``w.fs_out``, up to
    the release). The pull lasts ~50-400 ms (Chadefaux et al. 2012 Table II) against the
    longitudinal modes' ~1 ms, so the stretch builds quasi-statically and they stay in equilibrium
    with it: the force is the stretch's (E A - T) / 4 sum_n (k_n q_n)^2 at the release (both
    polarizations, the modes below fs / 4: ``_axial``'s), scaled by (|end force(t)| / |end force
    at the release|)^2 (the stretch quadratic in the displacement, the end force linear in it).
    At the release it equals the first value ``axial_force`` gives the free string, whose
    longitudinal modes start in that equilibrium: no step (the old step rang the wound strings'
    longitudinal modes, reports/strings/harp/tone/README.md section 1)."""
    if n <= 0:
        return np.zeros(0)
    low = m.f_hz < w.fs_out / 4
    k = m.n[low] * math.pi / s.length_m
    d = s.core_diameter_m or s.diameter_m
    ea = s.youngs_modulus_pa * math.pi * d * d / 4
    f_rel = (ea - s.tension_n) / 4.0 * float(np.sum((k[None, :] * w.q[:, low]) ** 2))
    mag = np.hypot(w.end_force[0], w.end_force[1])[:n]
    mag = np.concatenate([mag, np.zeros(n - mag.size)])
    nz = np.nonzero(mag)[0]
    if nz.size == 0:
        return np.zeros(n)
    mag[nz[-1] + 1 :] = mag[nz[-1]]  # the window's last sample can be empty (decimation)
    return f_rel * (mag / mag[nz[-1]]) ** 2


def _render(c: Coupled, amp, t0, t1, t, fs, forces, ax, hist: dict | None = None) -> None:
    sel = np.zeros(t.size, dtype=bool)
    sel[sample_at(t0, fs) : sample_at(t1, fs)] = True
    tt = t[sel] - t0
    if tt.size == 0:  # two events inside one sample: nothing to render between them
        return
    big = np.max(np.abs(amp))
    act = np.nonzero(np.abs(amp) > 1e-7 * big)[0]
    q = c.end_force()[:, act].tocsr()
    coef = q.multiply(amp[act][None, :]).tocsr()  # (ports, active modes)
    lam = c.lam[act]
    rows = np.nonzero(np.asarray(abs(coef).sum(axis=1)).ravel())[0]
    dense = coef[rows].toarray()
    seg = forces[:, sel]
    chunk = max(1, int(8_000_000 // max(act.size, 1)))
    for lo in range(0, tt.size, chunk):
        z = np.exp(np.outer(lam, tt[lo : lo + chunk]))
        seg[rows, lo : lo + chunk] += np.real(dense @ z)
    forces[:, sel] = seg
    if ax is not None:
        _axial(c, amp, sel, tt, ax, hist)


def _axial(c: Coupled, amp, sel, tt, ax, hist: dict | None = None) -> None:
    """The axial force at the board end of each sounding string (Woodhouse 2023 Eqs. 14-15, his
    clamped end). The transverse modes (both polarizations, each followed alone over the piece at
    its own coupled frequency: the mixing is weak) drive the longitudinal modes j through the
    pairs n + m = j and |n - m| = j:

        y_j'' + 2 sigma_j y_j' + w_j^2 y_j = G_j = -(j pi / 4 L) (c_l^2 - c_t^2) S_j(t),
        S_j = sum over (n, m) of k_n k_m (u_n u_m + v_n v_m)

    with w_j = j pi c_l / L, c_l^2 = E A / mu, and the longitudinal loss ``eta_long`` (Woodhouse
    2023 Sec. 2.1: every longitudinal mode loses eta_E; the wound strings' own value is fitted to
    the real recordings' ceiling: the config's source). The end is clamped *consistently*: its slope
    is zero, so Eq. 15's slope-squared term is absent, and the longitudinal modes' static sum,
    which on its own rebuilds minus that term (the static solution of Eq. 14), is replaced by
    the static uniform stretch it belongs with. So the force is

        f = (E A - T) / (2 L) integral(u_z^2 + v_z^2) dz
            + E A sum_j (j pi / L) (y_j - G_j / w_j^2)

    the stretch giving 2 f_n only, the longitudinal modes' dynamic part the phantom partials with
    Bank & Sujbert's selection rules (Woodhouse: "far too many phantom peaks" otherwise). Each
    piece starts the longitudinal modes in static equilibrium with the stretch there (y_j(0) =
    G_j(0) / w_j^2, at rest), so only G_j - G_j(0) drives the dynamic part: the stretch is
    continuous through a release (the finger's window carries it, ``window_axial``) and the
    longitudinal modes (~1 ms) follow the transverse motion's slow changes. Started from rest
    instead, a release stepped G_j in and rang them (E1 f: 72 % of its onset in 0.8-3 kHz,
    reports/strings/harp/tone/README.md section 1). The
    dynamic part falls as 1 / j^2, so the sum to Nyquist converges. Transverse modes below
    fs / 4 (their sums stay below Nyquist) and above -80 dB of the string's largest,
    longitudinal modes below Nyquist;
    only strings holding at least ``AXIAL_SHARE`` of the energy (the force is quadratic in the
    motion: a sympathetic string at -20 dB gives -40 dB). ``hist`` (label -> its last slopes,
    ``_history``), kept from piece to piece by ``perform``: a string sounding on from before starts
    from its past (``axial_force``'s ``pre``); it is updated here."""
    it = c.items
    z = c.right @ amp  # the items' amplitudes at the piece's start
    energy = np.abs(z) ** 2
    total = energy.sum()
    on_now: set = set()
    if total == 0:
        if hist is not None:
            hist.clear()
        return
    fs = 1.0 / (tt[1] - tt[0]) if tt.size > 1 else 48_000.0
    for i, lab in enumerate(labels()):
        mine = it.string == i
        if not mine.any() or energy[mine].sum() < AXIAL_SHARE * total:
            continue
        on_now.add(lab)
        s = c.tuning.string(lab)
        m = _string_modes(c.tuning, lab)
        low = m.f_hz < fs / 4
        k = (m.n * math.pi / s.length_m)[low]
        rows = []
        for pol in (IN_PLANE, SIDEWAYS):
            ids = it.of(i, pol)[low]
            zz = z[ids] / np.sqrt(it.mass[ids])
            if not np.any(zz):
                rows.append(np.zeros((0, tt.size)))
                continue
            on = np.abs(k * zz) > 1e-4 * np.max(np.abs(k * zz))  # the slopes, -80 dB
            top = int(np.nonzero(on)[0].max()) + 1
            x = np.zeros((top, tt.size))
            on_t = np.nonzero(on[:top])[0]
            x[on_t] = np.real(zz[on_t][:, None] * np.exp(np.outer(c.s_items[ids[on_t]], tt)))
            rows.append(x * k[:top, None])  # k_n x_n
        idx = np.nonzero(sel)[0]
        pre = hist.get(lab) if hist is not None else None
        ax[i, idx] += axial_force(s, rows, fs, tt.size, pre)
        if hist is not None:
            hist[lab] = _history(s, _join(pre, rows), fs)
    if hist is not None:  # a string that stopped counting starts afresh
        for lab in [lab for lab in hist if lab not in on_now]:
            del hist[lab]


def pre_roll_n(s: hs.HarpString, fs: float) -> int:
    """The samples of a string's past slopes its axial force starts from: until its slowest
    longitudinal mode has forgotten the start (-80 dB; at most 0.4 s, the wound strings' 0.39)."""
    d = s.core_diameter_m or s.diameter_m
    w1 = math.pi * math.sqrt(s.youngs_modulus_pa * math.pi * d * d / 4 / s.mu) / s.length_m
    return int(min(0.4, 9.2 / (0.5 * w1 * s.eta_long)) * fs)


def _join(pre: list | None, rows: list) -> list:
    """The past slopes ``pre`` and the piece's ``rows`` (per polarization) end to end in time, the
    mode counts padded to the larger with zeros."""
    if pre is None:
        return rows
    out = []
    for a, b in zip(pre, rows, strict=True):
        top = max(a.shape[0], b.shape[0])
        a = np.pad(a, ((0, top - a.shape[0]), (0, 0)))
        b = np.pad(b, ((0, top - b.shape[0]), (0, 0)))
        out.append(np.concatenate([a, b], axis=1))
    return out


def _history(s: hs.HarpString, rows: list, fs: float) -> list:
    """The last ``pre_roll_n`` samples of a string's slopes, for the next piece's axial force."""
    n = pre_roll_n(s, fs)
    return [r[:, -n:].copy() for r in rows]


def axial_force(
    s: hs.HarpString, rows: list, fs: float, n: int, pre: list | None = None
) -> np.ndarray:
    """String ``s``'s axial force at the board (n samples at ``fs``) from its modes' slopes
    ``rows`` (per polarization, (top, n): k_n x_n(t)): ``_axial``'s formula. ``pre`` (per
    polarization, (top, n_pre)): the slopes just before, when the string was already sounding:
    the longitudinal modes then start in equilibrium that far back and enter the piece in the
    motion its past drove (the phantom partials' forced motion), not at rest; without it a piece
    starting on a sounding string stepped their dynamic part to zero and rang them (the loud
    window's end on 32 f: +58 dB above 2 kHz, the click ~2 s into the low notes,
    reports/strings/harp/tone2/README.md)."""
    if pre is not None and any(p.shape[1] for p in pre):
        n_pre = pre[0].shape[1]
        return axial_force(s, _join(pre, rows), fs, n_pre + n)[n_pre:]
    n_pad = 1 << int(math.ceil(math.log2(n + int(0.2 * fs))))
    om = 2 * math.pi * np.fft.rfftfreq(n_pad, 1 / fs)
    d = s.core_diameter_m or s.diameter_m
    ea = s.youngs_modulus_pa * math.pi * d * d / 4
    cl2, ct2 = ea / s.mu, s.tension_n / s.mu
    stretch = sum(
        np.sum(kx * kx, axis=0) for kx in rows
    )  # sum k_n^2 x_n^2: integral u_z^2 = L/2 this
    f3 = np.fft.rfft((ea - s.tension_n) / 4.0 * stretch, n_pad)
    # the drive fades out over the padding (a raised cosine, >= 0.2 s) instead of stepping to zero
    # after the piece's last sample: the FFT's kernel holds the oscillators only up to Nyquist, so
    # it is not strictly causal, and a step-off leaked back before the piece's end as a burst
    # near Nyquist (C#3 f, at the loud window's end: +11.5 dB above 2 kHz, a click ~2 s into the
    # low notes; reports/strings/harp/tone2/README.md). Over 0.2 s the longitudinal modes follow
    # quasi-statically, so the fade adds nothing inside the piece.
    fade = 0.5 * (1.0 + np.cos(np.pi * np.arange(n_pad - n) / (n_pad - n)))
    j = 1
    while True:
        wj = j * math.pi * math.sqrt(cl2) / s.length_m
        if wj > math.pi * fs:
            break
        sj = np.zeros(n)
        for kx in rows:
            n_modes = kx.shape[0]
            if j < n_modes:
                sj += 2.0 * np.sum(kx[:-j] * kx[j:], axis=0)  # |n - m| = j, both orders
            if 2 <= j <= 2 * n_modes:
                a = np.arange(max(1, j - n_modes), min(j - 1, n_modes) + 1)  # n + m = j
                if a.size:
                    sj += np.sum(kx[a - 1] * kx[j - a - 1], axis=0)
        gj = -(j * math.pi / (4 * s.length_m)) * (cl2 - ct2) * sj
        gj = gj - gj[0]  # the longitudinal modes start in equilibrium: only the change drives
        sigma_j = 0.5 * wj * s.eta_long
        h = 1.0 / (wj * wj - om * om + 2j * sigma_j * om) - 1.0 / (wj * wj)  # the dynamic part
        g_ext = np.concatenate([gj, gj[-1] * fade])
        f3 += ea * (j * math.pi / s.length_m) * h * np.fft.rfft(g_ext, n_pad)
        j += 1
    return np.fft.irfft(f3, n_pad)[:n]


def body_drive(
    b: hb.BodyModes,
    shapes: np.ndarray,
    forces: np.ndarray,
    fs: float,
    out: str = "pressure",
    at: int | str | None = None,
    rad: hr.Radiation | None = None,
) -> np.ndarray:
    """The body's response to forces at several ports at once (exact for the linear body, as
    ``body.drive``): ``shapes`` (P, n_modes), ``forces`` (P, n). ``out`` 'pressure' (Pa at
    ``rad``'s microphone; HP2's provisional monopoles if ``rad`` is None) or 'velocity' (m/s on
    the board's normal at ``at``)."""
    n = forces.shape[1]
    nfft = 1 << int(math.ceil(math.log2(n + int(4.0 * fs))))
    spec = np.fft.rfft(forces, nfft, axis=1)
    fr = np.fft.rfftfreq(nfft, 1 / fs)
    h = np.zeros(fr.size, dtype=complex)
    t_grid = rad.transfer_modes(b) if (rad is not None and out == "pressure") else None
    for lo in range(0, fr.size, 8192):
        ff = fr[lo : lo + 8192]
        sp_ = spec[:, lo : lo + 8192]
        if out == "pressure" and rad is not None:
            h[lo : lo + 8192] = hr.pressure_ports(b, rad, ff, shapes, sp_, t_grid)
        elif out == "pressure":
            h[lo : lo + 8192] = b.pressure_ports(ff, shapes, sp_)
        else:
            s_ = 2j * math.pi * ff
            modal = sp_.T @ shapes  # (freqs, modes)
            h[lo : lo + 8192] = s_ * (modal * b._shape(at)[None, :] / b._den(ff)).sum(axis=1)
    return np.fft.irfft(h, nfft)[:n]


@cache
def listening(fs: float, kind: str = "box", shell: bool = False) -> hr.Radiation:
    """The radiation to the listening microphone (the config's), up to fs / 2 (``shell``: with
    the shell's sources, for a body with the shell)."""
    return hr.radiation(kind, f_top_hz=fs / 2, shell=shell)


def sound(
    perf: Performance,
    body: hb.BodyModes | None = None,
    axial: bool = True,
    rad: hr.Radiation | str | None = None,
) -> np.ndarray:
    """The sound of a performance at the listening microphone (Pa): HP4's radiation, the box
    (``rad`` None or 'box'), the free-field patches ('free'), another microphone (a
    ``Radiation``), or HP2's provisional monopoles ('hp2', for comparison)."""
    b = body or perf.segments[0][2].body
    if rad is None or isinstance(rad, str):
        kind = rad or "box"
        has_shell = b.rad_volume.shape[1] > hr.N_SRC_PATCH + hr.N_HOLES + hb.N_SRC
        rad = None if kind == "hp2" else listening(perf.fs, kind, has_shell)
    shapes = [ports(b)]
    forces = [perf.forces]
    if axial:
        shapes.append(axial_ports(b))
        forces.append(perf.axial)
    shp = np.concatenate(shapes)
    frc = np.concatenate(forces)
    live = np.nonzero(np.any(frc != 0, axis=1))[0]
    return body_drive(b, shp[live], frc[live], perf.fs, rad=rad)


def components(perf: Performance, at_shape: np.ndarray, t_s: float) -> list[dict]:
    """The coupled modes present at ``t_s`` in the board's normal velocity at a point (its shape
    over the body's modes): frequency, decay rate and amplitude (m/s), strongest first, as an
    ESPRIT analysis of a measured signal would list them (Le Carrou 2009 Table II)."""
    for seg in perf.segments:
        if seg[0] <= t_s < seg[1]:
            t0, _, c, amp = seg
            break
    else:
        return []
    b = c.body
    q = c.end_force()
    act = np.nonzero(np.abs(amp) > 1e-9 * np.max(np.abs(amp)))[0]
    lam = c.lam[act]
    f = np.abs(lam.imag) / (2 * math.pi)
    port_f = q[:, act].toarray() * amp[act][None, :]  # (ports, modes)
    s_ = 1j * np.abs(lam.imag)
    den = b._den(f)  # (modes, body modes)
    modal = (port_f.T @ c.port_shapes) / den  # (modes, body modes)
    vel = s_ * (modal * at_shape[None, :]).sum(axis=1)
    a_t = np.abs(vel) * np.exp(lam.real * (t_s - t0))
    order = np.argsort(-a_t)
    return [
        {
            "f_hz": float(f[k]),
            "decay_per_s": float(-lam[k].real),
            "amp": float(a_t[k]),
            "mode": int(act[k]),
        }
        for k in order
    ]


# --- the reference: the same strings joined exactly -----------------------------------------


def lagrange_reference(
    labels_: list[str], tuning: Tuning, b: hb.BodyModes, f_max_hz: float = 2000.0
) -> np.ndarray:
    """The complex frequencies of these strings (in-plane only) on the body, joined exactly: each
    string is its pinned modes below ``f_max_hz`` plus its end's static shape w (1 - z / L)
    (Craig-Bampton), the end tied to the board (w = cos(theta) times the board's shape there),
    the constraint eliminated from the Lagrangian, and the damped system solved in full
    (state-space eig). No weak-coupling approximation: the check of ``coupled``."""
    nb = b.f_hz.size
    cos_t = {s["label"]: math.cos(math.radians(s["angle_deg"])) for s in hs.load()["strings"]}
    blocks = []
    for lab in labels_:
        s = tuning.string(lab)
        m = _string_modes(tuning, lab)
        keep = m.f_hz < f_max_hz
        blocks.append(
            (s, m.n[keep], m.omega[keep], m.sigma[keep], cos_t[lab] * b.phi_strings[:, s.index])
        )
    n_dof = nb + sum(x[1].size for x in blocks)
    mm = np.zeros((n_dof, n_dof))
    kk = np.zeros((n_dof, n_dof))
    cc = np.zeros((n_dof, n_dof))
    mm[:nb, :nb] = np.eye(nb)
    kk[:nb, :nb] = np.diag(b.omega**2)
    cc[:nb, :nb] = np.diag(2 * b.zeta * b.omega)
    pos = nb
    for s, n, w, sig, a in blocks:
        mu, big_l, t = s.mu, s.length_m, s.tension_n
        mn = mu * big_l / 2
        sl = slice(pos, pos + n.size)
        mm[sl, sl] = np.diag(np.full(n.size, mn))
        kk[sl, sl] = np.diag(mn * w * w)
        cc[sl, sl] = np.diag(2 * sig * mn)
        # the end's static shape: kinetic mu L / 3 w'^2 and mu L / (n pi) w' x_n',
        # potential T / L w^2
        coup = mu * big_l / (n * math.pi)
        mm[:nb, :nb] += mu * big_l / 3 * np.outer(a, a)
        mm[:nb, sl] += np.outer(a, coup)
        mm[sl, :nb] += np.outer(coup, a)
        kk[:nb, :nb] += t / big_l * np.outer(a, a)
        pos += n.size
    minv = linalg.inv(mm)
    state = np.block([[np.zeros((n_dof, n_dof)), np.eye(n_dof)], [-minv @ kk, -minv @ cc]])
    ev = linalg.eigvals(state)
    return ev[ev.imag > 0]
