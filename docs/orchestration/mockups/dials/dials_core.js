/* Tutti "dials and levers" mockups: the shared model (no DOM here).
 *
 * A bowed note is one gesture with a start, a middle, an end and a join to the note before. The
 * names (détaché, martelé, sul tasto ...) are points in that space, not inputs: `strokeName` and
 * `contactName` read a gesture back as the name a score would print.
 *
 * P: the violin player's own numbers, copied from config/strings/violin/player.json (frozen from
 *    tutti/strings/violin/player.py) on 2026-12-14. The real tool asks the player, never this file.
 * PROV: the mockup's own numbers. provisional: model knowledge, each one named where it is used.
 */
(function (root) {
  'use strict';

  const P = {
    BOW_LENGTH_M: 0.65,
    STRING_LENGTH_M: 0.328,
    A_TENSION_N: 59.985,
    // (velocity 0..1, bow speed m/s, bow force N, beta = place / string length)
    DYNAMICS_POINTS: [[0.2, 0.18, 0.11, 0.18], [0.5, 0.28, 0.35, 0.12], [0.7, 0.30, 0.93, 0.075], [0.9, 0.40, 1.5, 0.06]],
    // (velocity, the start's acceleration m/s^2)
    ATTACK_ACCEL: [[0.2, 0.5], [0.5, 1.5], [0.7, 4.0]],
    SETTLE_S: 0.005, BITE: 1.0, BITE_EASE_S: 0.15, ACCENT_BITE: 1.6,
    MARTELE_BITE: 2.5, MARTELE_ACCEL: 6.0, MARTELE_SHARE: 0.5, MARTELE_STOP_S: 0.025,
    STACCATO_SHARE: 0.4, STACCATO_STOP_S: 0.1, STOP_S: 0.05, LIFT_S: 0.02,
    CHANGE_S: 0.03, CHANGE_FORCE: 0.5, PORTATO_MIN_SPEED: 0.8,
    PONT_X_M: 0.008, PONT_FORCE: 2.0, TASTO_X_M: 0.062, FLAUT_FORCE: 0.5, FLAUT_SPEED: 1.5,
    BOW_MIN_X_M: 0.006,
    SPICC_PEAK: 2.0, SPICC_ABOVE_RATE_HZ: 2.5,
  };

  const PROV = {
    // Schelleng 1973's limits need the friction's drop and the bridge's resistance: illustrative.
    MU_DELTA: 0.5,
    BRIDGE_R_KG_S: 20.0,
    // the written dynamics as the player's velocity (its table's points are pp 0.2, mf 0.5, f 0.7, ff 0.9)
    DYNAMICS: { pp: 0.2, p: 0.35, mf: 0.5, f: 0.7, ff: 0.9 },
    // the pressure shape's ends (docs/orchestration/COMPOSER_APP.md open call 11, design):
    // -1 is the flautando mark's bow (x 0.5 force, x 1.5 speed), +1 its mirror
    PRESS_FORCE: 2.0, PRESS_SPEED: 1.5,
    // phrase intent: the fastest dropped bow (Askenfelt & Guettler 1998's spiccato was 11 a second),
    // the slowest note a bow still bounces on, the shortest note with room for a martelé
    SPICC_MAX_RATE_HZ: 11.0, SPICC_MAX_NOTE_S: 0.5, MARTELE_MIN_NOTE_S: 0.2, STOP_ROOM_S: 0.02,
    // where the mockup's bow starts (from the frog)
    BOW_START_M: 0.08,
  };

  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const lerp = (a, b, u) => a + (b - a) * u;

  /** Straight between a table's points on column `col`, held past its ends. */
  function table(pts, x, col) {
    if (x <= pts[0][0]) return pts[0][col];
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i], b = pts[i + 1];
      if (x <= b[0]) return lerp(a[col], b[col], (x - a[0]) / (b[0] - a[0]));
    }
    return pts[pts.length - 1][col];
  }

  /** The player's own bow for a dynamic: speed, force, and the place on the string. */
  function dynamics(vel) {
    const beta = table(P.DYNAMICS_POINTS, vel, 3);
    return {
      speed: table(P.DYNAMICS_POINTS, vel, 1),
      force: table(P.DYNAMICS_POINTS, vel, 2),
      beta,
      x_m: beta * P.STRING_LENGTH_M,
    };
  }

  /** The start's acceleration at a dynamic, m/s^2 (straight in its logarithm, as the player's). */
  function attackAccel(vel) {
    const pts = P.ATTACK_ACCEL.map(([v, a]) => [v, Math.log(a)]);
    return Math.exp(table(pts, vel, 1));
  }

  /** The A string's wave impedance, kg/s, from the instrument's tension and length. */
  const Z0 = P.A_TENSION_N / (2 * P.STRING_LENGTH_M * 440.0);

  /** Schelleng's limits on the bow's force at a place (m from the bridge) and speed. */
  function schelleng(x_m, speed) {
    const beta = x_m / P.STRING_LENGTH_M;
    const fmax = (2 * Z0 * speed) / (beta * PROV.MU_DELTA);
    const fmin = (Z0 * Z0 * speed) / (2 * PROV.BRIDGE_R_KG_S * beta * beta * PROV.MU_DELTA);
    return { fmin, fmax };
  }

  /* ---- the place and the weight as the note's shapes see them (-1 .. 1, 0 the note's own) ---- */

  /** -1 sul ponticello, 0 the note's own place, 1 sul tasto (the mockup's map: straight in log). */
  function placeToX(x_m, own_m) {
    if (x_m <= own_m) return -Math.log(own_m / x_m) / Math.log(own_m / P.PONT_X_M);
    return Math.log(x_m / own_m) / Math.log(P.TASTO_X_M / own_m);
  }
  function xToPlace(x, own_m) {
    if (x <= 0) return own_m * Math.pow(P.PONT_X_M / own_m, -x);
    return own_m * Math.pow(P.TASTO_X_M / own_m, x);
  }
  /** The weight dial as factors on the dynamic's force and speed. */
  function weightFactors(w) {
    return { force: Math.pow(PROV.PRESS_FORCE, w), speed: Math.pow(PROV.PRESS_SPEED, -w) };
  }

  /* ---- the gesture ---- */

  /** A plain note: one bow, on the string, full length (détaché). */
  function gesture(over) {
    return Object.assign(
      {
        from: 'string', // 'string' | 'air'
        accel_x: 1.0, // the start's acceleration, x the dynamic's own (the player's attack_x)
        bite: 1.0, // the force at the start, x the note's own
        place: 0.0, // -1 sul ponticello .. 1 sul tasto
        weight: 0.0, // -1 flautando's bow .. 1 pressed
        share: 1.0, // how much of the note's time the bow sounds
        stop_s: P.STOP_S, // how long the bow takes to stop
        end: 'stop', // 'stop' (stays on the string) | 'lift' (leaves it, the string rings)
        join: 'new', // 'new' bow | 'same' bow as the note before
      },
      over || {},
    );
  }

  /** Martelé's start as a factor on a dynamic's own acceleration. */
  const marteleAccelX = (vel) => Math.max(1, P.MARTELE_ACCEL / attackAccel(vel));

  /** The names as presets: what each sets, from the player's constants. */
  function strokePresets(vel) {
    return [
      { key: 'detache', name: 'détaché', set: { from: 'string', accel_x: 1, bite: 1, share: 1, stop_s: P.STOP_S, end: 'stop', join: 'new' } },
      { key: 'legato', name: 'legato', set: { from: 'string', accel_x: 1, bite: 1, share: 1, stop_s: P.STOP_S, end: 'stop', join: 'same' } },
      { key: 'accent', name: 'accent', set: { from: 'string', accel_x: 1, bite: P.ACCENT_BITE, share: 1, stop_s: P.STOP_S, end: 'stop', join: 'new' } },
      { key: 'staccato', name: 'staccato', set: { from: 'string', accel_x: 1, bite: 1, share: P.STACCATO_SHARE, stop_s: P.STACCATO_STOP_S, end: 'stop', join: 'new' } },
      { key: 'martele', name: 'martelé', set: { from: 'string', accel_x: marteleAccelX(vel), bite: P.MARTELE_BITE, share: P.MARTELE_SHARE, stop_s: P.MARTELE_STOP_S, end: 'stop', join: 'new' } },
      { key: 'portato', name: 'portato', set: { from: 'string', accel_x: 1, bite: 1, share: P.STACCATO_SHARE, stop_s: P.STACCATO_STOP_S, end: 'stop', join: 'same' } },
      { key: 'spiccato', name: 'spiccato', set: { from: 'air', accel_x: 1, bite: 1, share: 1, end: 'lift', join: 'new' } },
      { key: 'ricochet', name: 'ricochet', set: { from: 'air', accel_x: 1, bite: 1, share: 1, end: 'lift', join: 'same' } },
    ];
  }
  const CONTACT_PRESETS = [
    { key: 'ord', name: 'ord.', set: { place: 0, weight: 0 } },
    { key: 'ponticello', name: 'sul ponticello', set: { place: -1, weight: 0 } },
    { key: 'tasto', name: 'sul tasto', set: { place: 1, weight: 0 } },
    { key: 'flautando', name: 'flautando', set: { place: 1, weight: -1 } },
  ];

  const near = (a, b, tol) => Math.abs(a - b) <= tol;

  /**
   * The stroke a gesture is, as a score would name it.
   * `fitted`: it sits on the point the player was fitted at (against the Philharmonia violinist);
   * otherwise it is between the names, and what it sounds like is design until heard.
   */
  function strokeName(g, vel) {
    if (g.from === 'air') {
      return g.join === 'same'
        ? { key: 'ricochet', name: 'ricochet', fitted: true, why: 'thrown once: the bow bounces on in the same direction' }
        : { key: 'spiccato', name: 'spiccato', fitted: true, why: 'dropped from the air for this note' };
    }
    const accent = g.bite >= 1.3;
    if (g.share >= 0.95) {
      const base = g.join === 'same' ? 'legato' : 'détaché';
      const plainStart = near(g.accel_x, 1, 0.15);
      if (!accent) {
        return {
          key: g.join === 'same' ? 'legato' : 'detache', name: base,
          fitted: near(g.bite, 1, 0.1) && plainStart,
          why: g.join === 'same' ? 'full length, the same bow as the note before' : 'full length, a bow of its own',
        };
      }
      return {
        key: 'accent', name: base + ' with an accent',
        fitted: near(g.bite, P.ACCENT_BITE, 0.12) && plainStart,
        why: 'full length, extra weight at the start (x ' + g.bite.toFixed(1) + ')',
      };
    }
    if (g.end === 'lift') {
      return { key: 'lifted', name: 'a lifted stroke (no name)', fitted: false, why: 'started from the string, lifted off it to ring' };
    }
    if (g.share >= 0.75) {
      return { key: 'separated', name: 'détaché with a gap (no name)', fitted: false, why: 'a short stop before the next note' };
    }
    if (g.join === 'same') {
      return {
        key: 'portato', name: 'portato', fitted: near(g.share, P.STACCATO_SHARE, 0.06) && !accent,
        why: 'pulsed inside one bow: the bow slows to ' + P.PORTATO_MIN_SPEED + ' of its speed, it does not stop',
      };
    }
    // short, on the string, a bow of its own: staccato or martelé, by which fitted point is nearer
    const mx = marteleAccelX(vel);
    const d = (bite, share, stop, ax) =>
      Math.hypot((g.bite - bite) / 1.5, (g.share - share) / 0.3, Math.log(g.stop_s / stop) / Math.log(4), mx > 1.05 ? (g.accel_x - ax) / (mx - 1) / 2 : 0);
    const ds = d(accent ? P.ACCENT_BITE : 1, P.STACCATO_SHARE, P.STACCATO_STOP_S, 1);
    const dm = d(P.MARTELE_BITE, P.MARTELE_SHARE, P.MARTELE_STOP_S, mx);
    if (dm < ds) {
      return {
        key: 'martele', name: dm < 0.2 ? 'martelé' : 'toward martelé', fitted: dm < 0.2,
        why: 'a hard start (x ' + g.bite.toFixed(1) + '), then the bow stops dead in ' + Math.round(g.stop_s * 1000) + ' ms',
      };
    }
    return {
      key: 'staccato', name: (ds < 0.2 ? 'staccato' : 'toward staccato') + (accent ? ' with an accent' : ''), fitted: ds < 0.2,
      why: 'the bow stops on the string after ' + Math.round(g.share * 100) + ' % of the note',
    };
  }

  /** The contact a gesture is. */
  function contactName(g) {
    if (g.place <= -0.7) return { key: 'ponticello', name: 'sul ponticello', fitted: g.place <= -0.95 };
    if (g.place >= 0.7) {
      if (g.weight <= -0.6) return { key: 'flautando', name: 'flautando', fitted: g.place >= 0.95 && g.weight <= -0.95 };
      return { key: 'tasto', name: 'sul tasto', fitted: g.place >= 0.95 && Math.abs(g.weight) < 0.1 };
    }
    if (Math.abs(g.place) < 0.15 && Math.abs(g.weight) < 0.15) return { key: 'ord', name: 'ord.', fitted: true };
    const parts = [];
    if (g.place <= -0.15) parts.push('toward the bridge');
    if (g.place >= 0.15) parts.push('toward the fingerboard');
    if (g.weight <= -0.15) parts.push('a lighter, faster bow');
    if (g.weight >= 0.15) parts.push('a heavier, slower bow');
    return { key: 'between', name: parts.join(', ') + ' (no name)', fitted: false };
  }

  /** What a note's bow is doing: the dynamic's own, moved by the place and the weight. */
  function bowOf(g, vel) {
    const own = dynamics(vel);
    const w = weightFactors(g.weight);
    return { speed: own.speed * w.speed, force: own.force * w.force, x_m: xToPlace(g.place, own.x_m), own };
  }

  const cosRamp = (u) => 0.5 - 0.5 * Math.cos(Math.PI * clamp(u, 0, 1));

  /** How long a dropped bow touches the string: half a bounce, the bounce 2.5 Hz above the notes. */
  const bounceContactS = (T) => 1 / (2 * (1 / T + P.SPICC_ABOVE_RATE_HZ));

  /**
   * The bow through one note of T seconds: its speed, its force and whether it is on the string,
   * at n points from 0 to `span` x T. `first`: no note before it in the bow.
   */
  function envelope(g, T, vel, opts) {
    const o = Object.assign({ n: 240, span: 1.25, first: false }, opts || {});
    const b = bowOf(g, vel);
    const acc = attackAccel(vel) * g.accel_x;
    const air = g.from === 'air';
    const full = g.share >= 0.95;
    const carried = g.join === 'same' && !o.first;
    const tStop = air ? bounceContactS(T) : g.share * T;
    const out = { t: [], speed: [], force: [], on: [], T, tStop, bow: b, sounds_s: 0, rings: false };
    for (let i = 0; i < o.n; i++) {
      const t = (i / (o.n - 1)) * o.span * T;
      let sp, fo, on;
      if (air) {
        on = t <= tStop;
        sp = t <= T ? b.speed : 0;
        fo = on ? P.SPICC_PEAK * b.force * Math.sin((Math.PI * t) / tStop) : 0;
      } else {
        // the start: from rest at the start's acceleration, or carried in from the note before
        sp = carried ? b.speed : Math.min(acc * t, b.speed);
        fo = b.force;
        if (g.bite !== 1) {
          const up = cosRamp(t / P.SETTLE_S);
          const down = cosRamp((t - P.SETTLE_S) / P.BITE_EASE_S);
          fo = b.force * (1 + (g.bite - 1) * up * (1 - down));
        }
        on = true;
        if (!full) {
          const u = cosRamp((t - tStop) / g.stop_s);
          if (g.end === 'lift') {
            fo *= 1 - cosRamp((t - tStop) / P.LIFT_S);
            on = t < tStop + P.LIFT_S;
          } else {
            const floor = g.join === 'same' ? P.PORTATO_MIN_SPEED * b.speed : 0;
            sp = lerp(sp, floor, u);
          }
        } else if (g.join === 'new' && t > T - P.CHANGE_S / 2 && t <= T) {
          // the bow change that ends a full-length note: the force eases as the bow turns
          fo *= lerp(1, P.CHANGE_FORCE, cosRamp((t - (T - P.CHANGE_S / 2)) / (P.CHANGE_S / 2)));
        }
        if (t > T) {
          // past the note: a full-length note's bow is the next note's; a stopped bow rests
          sp = 0;
          if (full) {
            fo = 0;
            on = false;
          }
        }
      }
      out.t.push(t); out.speed.push(sp); out.force.push(fo); out.on.push(on);
    }
    out.rings = air || (!full && g.end === 'lift');
    out.sounds_s = air ? tStop : full ? T : Math.min(T, tStop + (g.end === 'lift' ? 0 : g.stop_s));
    return out;
  }

  /* ---- the bow along its length through a phrase ---- */

  /**
   * Where the bow is from frog (0) to tip through a phrase: segments on the string, at rest on it,
   * and in the air; the bow changes it is forced into when the hair runs out.
   * notes: [{beats, vel, g}], tempo in beats a minute. The mockup's plan: the real one is the
   * player's (crates/tutti-plan/src/bowing.rs).
   */
  function bowPlan(notes, tempo) {
    const L = P.BOW_LENGTH_M;
    const segs = [];
    const forced = [];
    const perNote = [];
    let pos = PROV.BOW_START_M;
    let dir = 1; // 1: down-bow, frog to tip
    let t = 0;
    const travel = (t0, t1, dist, i, weight, place) => {
      // split at the hair's ends: the player must turn the bow there
      let a = t0;
      let left = dist;
      const rate = dist / Math.max(t1 - t0, 1e-9);
      while (left > 1e-9) {
        const room = dir > 0 ? L - pos : pos;
        const step = Math.min(left, room);
        const b = a + step / rate;
        segs.push({ kind: 'bow', t0: a, t1: b, p0: pos, p1: pos + dir * step, note: i, dir, weight, place });
        pos += dir * step;
        left -= step;
        a = b;
        if (left > 1e-9) {
          forced.push({ t: a, note: i, at: dir > 0 ? 'tip' : 'frog' });
          dir = -dir;
        }
      }
    };
    notes.forEach((nt, i) => {
      const T = (nt.beats * 60) / tempo;
      const g = nt.g;
      const b = bowOf(g, nt.vel);
      const air = g.from === 'air';
      const first = i === 0;
      const sameBow = g.join === 'same' && !first;
      if (!first && !sameBow) dir = -dir;
      const d0 = dir;
      if (air) {
        const tc = Math.min(bounceContactS(T), T);
        travel(t, t + tc, b.speed * tc, i, g.weight, g.place);
        segs.push({ kind: 'air', t0: t + tc, t1: t + T, p0: pos, p1: pos, note: i, dir });
      } else {
        const full = g.share >= 0.95;
        const acc = attackAccel(nt.vel) * g.accel_x;
        const ts = full ? T : g.share * T;
        const ramp = sameBow ? 0 : Math.min((b.speed * b.speed) / (2 * acc), (b.speed * ts) / 2);
        if (full) {
          travel(t, t + T, b.speed * T - ramp, i, g.weight, g.place);
        } else if (g.join === 'same') {
          // portato: the bow keeps going, slower between the pulses
          travel(t, t + ts, b.speed * ts - ramp, i, g.weight, g.place);
          travel(t + ts, t + T, P.PORTATO_MIN_SPEED * b.speed * (T - ts), i, g.weight - 0.6, g.place);
        } else {
          travel(t, t + ts, b.speed * ts - ramp, i, g.weight, g.place);
          segs.push({ kind: g.end === 'lift' ? 'air' : 'rest', t0: t + ts, t1: t + T, p0: pos, p1: pos, note: i, dir });
        }
      }
      perNote.push({ t0: t, t1: t + T, dir: d0, sameBow, pos_end: pos });
      t += T;
    });
    return { segs, forced, perNote, seconds: t, end_m: pos };
  }

  /* ---- phrase intent: a character in plain words, the player picks the stroke per note ---- */

  /**
   * intent: {length 0 short .. 1 long, bite 0 soft .. 1 hard, off 0 on the string .. 1 off it,
   *          weight -1 .. 1, place -1 .. 1}
   * T: the note's seconds. slurred: under a slur with the note before.
   * Returns the gesture and the reason, as the player would give it.
   */
  function pickStroke(intent, T, vel, slurred) {
    const base = { place: intent.place, weight: intent.weight, join: slurred ? 'same' : 'new' };
    const rate = 1 / T;
    const accent = intent.bite > 0.4 ? { bite: P.ACCENT_BITE } : {};
    const hard = intent.bite > 0.7;
    if (intent.off > 0.5) {
      if (T > PROV.SPICC_MAX_NOTE_S) {
        return {
          g: gesture(Object.assign(base, accent, { share: 0.7, end: 'lift', join: 'new' })),
          why: 'too slow for a bow to bounce (' + T.toFixed(2) + ' s a note): started on the string, lifted to ring',
        };
      }
      if (rate > PROV.SPICC_MAX_RATE_HZ) {
        return {
          g: gesture(Object.assign(base, accent)),
          why: 'too fast to drop the bow for each note (' + rate.toFixed(1) + ' a second): on the string',
        };
      }
      if (slurred) {
        return {
          g: gesture(Object.assign(base, { from: 'air', end: 'lift' })),
          why: 'off the string under a slur: thrown once, the bow bounces on in the same direction',
        };
      }
      return {
        g: gesture(Object.assign(base, { from: 'air', end: 'lift' })),
        why: 'dropped for each note at ' + rate.toFixed(1) + ' a second, the bow bouncing at ' + (rate + P.SPICC_ABOVE_RATE_HZ).toFixed(1) + ' Hz',
      };
    }
    if (intent.length >= 0.7) {
      return { g: gesture(Object.assign(base, accent)), why: slurred ? 'full length under the slur' : 'full length, a bow for each note' };
    }
    // short, on the string: one of the strokes the player was fitted on, if the note has room
    const martele = hard && !slurred;
    const share = martele ? P.MARTELE_SHARE : P.STACCATO_SHARE;
    const stop = martele ? P.MARTELE_STOP_S : P.STACCATO_STOP_S;
    const gap = T * (1 - share);
    if (gap < stop + PROV.STOP_ROOM_S || (martele && T < PROV.MARTELE_MIN_NOTE_S)) {
      const need = martele && gap >= stop + PROV.STOP_ROOM_S
        ? 'too short for a hammered stroke (' + T.toFixed(2) + ' s a note)'
        : 'no time for the bow to stop (' + Math.round(gap * 1000) + ' ms of gap, the stop takes ' + Math.round(stop * 1000) + ')';
      return { g: gesture(Object.assign(base, accent)), why: need + ': played full length' };
    }
    if (martele) {
      return {
        g: gesture(Object.assign(base, { accel_x: marteleAccelX(vel), bite: P.MARTELE_BITE, share, stop_s: stop })),
        why: 'a hard start and a dead stop, with room for both',
      };
    }
    return {
      g: gesture(Object.assign(base, accent, { share, stop_s: stop })),
      why: slurred ? 'pulsed inside the slur' : 'the bow stops on the string',
    };
  }

  /* ---- an invented phrase (two bars of 4/4, D major), shared by the pages ---- */

  /** [midi, beats, slurred to the note before] */
  const PHRASE = [
    [62, 1, 0], [66, 1, 0], [69, 0.5, 0], [71, 0.5, 1], [69, 0.5, 0], [66, 0.5, 1],
    [74, 0.25, 0], [73, 0.25, 0], [71, 0.25, 0], [69, 0.25, 0], [67, 0.25, 0], [66, 0.25, 0], [64, 0.25, 0], [62, 0.25, 0],
    [61, 0.5, 0], [64, 0.5, 0], [62, 1, 0],
  ];
  const NOTE_NAMES = ['C', 'C♯', 'D', 'D♯', 'E', 'F', 'F♯', 'G', 'G♯', 'A', 'A♯', 'B'];
  const noteName = (m) => NOTE_NAMES[m % 12] + (Math.floor(m / 12) - 1);

  function phrase() {
    return PHRASE.map(([midi, beats, slur]) => ({
      midi, beats, vel: PROV.DYNAMICS.mf, g: gesture({ join: slur ? 'same' : 'new' }),
    }));
  }

  /** One note's shape as the score format writes it: `SHARE:X` points. */
  function shapeString(pts) {
    const f = (v) => String(Math.round(v * 100) / 100);
    return pts.map(([u, x]) => f(u) + ':' + f(x)).join(' ');
  }

  const api = {
    P, PROV, Z0, clamp, lerp, dynamics, attackAccel, schelleng, placeToX, xToPlace, weightFactors,
    gesture, marteleAccelX, strokePresets, CONTACT_PRESETS, strokeName, contactName, bowOf,
    bounceContactS, envelope, bowPlan, pickStroke, phrase, noteName, shapeString,
  };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.Dials = api;
})(typeof window !== 'undefined' ? window : globalThis);
