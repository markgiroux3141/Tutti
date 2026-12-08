/* Tutti: the violin composer mockups' shared model (docs/orchestration/VIOLIN_COMPOSER.md).
 *
 * What a violin can do with a note, computed rather than drawn: where it lives (string, finger,
 * hand position), its double stops and chords, its harmonics, its trills, how the hand gets from one
 * note to the next, and a phrase's fingering planned as a shortest path.
 *
 * Sources: the open strings and the finger table are the model's (tutti/strings/violin/player.py
 * OPEN_MIDI, finger_of; MAX_BASE from fingering.py). The planner's weights are fingering.Style's
 * provisional defaults, not the fitted CNSM soloist's. The stretches, the double stops' difficulty,
 * the position names, the fingerboard's end and the strokes' speed limits are provisional: model
 * knowledge (pedagogy as commonly taught). A mockup: nothing here was measured.
 */
const VN = (() => {
  const OPEN = [55, 62, 69, 76]; // G3 D4 A4 E5 (player.OPEN_MIDI)
  const SNAME = ['G', 'D', 'A', 'E'];
  const SROMAN = ['IV', 'III', 'II', 'I']; // the score's string numbers
  const SCOL = ['#b07cd8', '#d86a8a', '#4f9dd8', '#5fc086'];
  const MAX_OFF = 30; // the fingerboard's end, semitones over the open string (provisional)
  const MAX_BASE = 16; // fingering.MAX_BASE
  const SHARP = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
  const FLAT = ['C', 'Db', 'D', 'Eb', 'E', 'F', 'Gb', 'G', 'Ab', 'A', 'Bb', 'B'];
  const LETTER = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };

  const name = (m, flats) => (flats ? FLAT : SHARP)[((m % 12) + 12) % 12] + (Math.floor(m / 12) - 1);
  function midi(n) {
    const acc = n.slice(1, -1);
    return 12 * (+n.slice(-1) + 1) + LETTER[n[0]] + ({ '#': 1, b: -1, '': 0, '##': 2, bb: -2 })[acc];
  }
  const pretty = (n) => n.replace('#', '♯').replace(/([A-G])b/, '$1♭');

  // player.finger_of: the finger for `rel` semitones over the hand's base (its first finger at
  // base + 1), plus the stretches a double stop uses (provisional)
  const TABLE = { 0: 1, 1: 1, 2: 2, 3: 2, 4: 3, 5: 3, 6: 4 };
  function fingerOptions(rel) {
    const o = [];
    if (rel in TABLE) o.push({ f: TABLE[rel], st: 0 });
    if (rel === 5) o.push({ f: 4, st: 0.15 }); // a low 4th (octaves, augmented intervals)
    if (rel === 7) o.push({ f: 4, st: 0.6 }); // the 4th extended up
    if (rel === 8) o.push({ f: 4, st: 1.1 }); // a tenth's stretch
    if (rel === -1) o.push({ f: 1, st: 0.6 }); // the 1st extended back
    return o;
  }
  const optsAt = (d, b) => (d === 0 ? [{ f: 0, st: 0 }] : fingerOptions(d - b));

  // the position's name from the first finger's place (base + 1 semitones over the nut)
  const POS = ['½', 'I', 'II', 'II', 'III', 'IV', 'IV', 'V', 'V', 'VI', 'VII', 'VII', 'VIII', 'VIII', 'IX', 'IX', 'X'];
  const posName = (b) => (b == null ? '—' : POS[Math.max(0, Math.min(POS.length - 1, b))]);
  const NATURAL_REL = { 1: 1, 2: 2.5, 3: 4.5, 4: 6 }; // where each finger usually sits over the base (names only; a real one reads the key)

  // every way to play m: {s, d (offset), f (0 open), b (base; null for an open string), st}
  function places(m) {
    const out = [];
    for (let s = 0; s < 4; s++) {
      const d = m - OPEN[s];
      if (d < 0 || d > MAX_OFF) continue;
      if (d === 0) { out.push({ s, d, f: 0, b: null, st: 0 }); continue; }
      for (let b = 0; b <= MAX_BASE; b++) for (const o of fingerOptions(d - b)) out.push({ s, d, f: o.f, b, st: o.st });
    }
    return out;
  }
  // one place per (string, finger), at the hand position a player would name
  function chips(m) {
    const best = new Map();
    for (const p of places(m)) {
      if (p.st > 0) continue;
      const k = p.s * 10 + p.f;
      // half position only when nothing else names it (a player says 'first' for a low 1st)
      const score = p.f === 0 ? 0 : Math.abs(p.d - p.b - NATURAL_REL[p.f]) + (p.b === 0 ? 0.6 : 0) + p.b * 0.001;
      if (!best.has(k) || score < best.get(k).score) best.set(k, { ...p, score });
    }
    return [...best.values()].sort((a, b) => a.s - b.s || a.f - b.f);
  }
  // the place a beginner takes (player.place): the lowest string, first position
  const firstPlace = (m) => chips(m).sort((a, b) => (a.b ?? 1) - (b.b ?? 1) || a.s - b.s)[0];

  // can two fingers stand at these places at once (adjacent strings, one hand)?
  function compatible(fa, da, fb, db) {
    if (fa === 0 || fb === 0) return { ok: true, pen: 0 };
    if (fa === fb) return da === db ? { ok: true, pen: 0.35, fifth: true } : { ok: false };
    if ((fa < fb && da > db) || (fa > fb && da < db)) return { ok: false };
    if (da === db) return Math.abs(fa - fb) === 1 ? { ok: true, pen: 0.4 } : { ok: false };
    return { ok: true, pen: 0 };
  }
  const IV = ['unison', 'minor 2nd', 'major 2nd', 'minor 3rd', 'major 3rd', 'perfect 4th', 'tritone', 'perfect 5th',
    'minor 6th', 'major 6th', 'minor 7th', 'major 7th', 'octave', 'minor 9th', 'major 9th', 'minor 10th', 'major 10th',
    'perfect 11th', 'aug. 11th', 'perfect 12th'];
  const IVS = ['1', 'm2', 'M2', 'm3', 'M3', 'P4', 'TT', 'P5', 'm6', 'M6', 'm7', 'M7', '8ve', 'm9', 'M9', 'm10', 'M10', 'P11', 'A11', 'P12'];
  const GENERIC = [1, 2, 2, 3, 3, 4, 4, 5, 6, 6, 7, 7, 8, 9, 9, 10, 10, 11, 11, 12];
  const grade = (c) => (c < 0.3 ? 'easy' : c < 0.85 ? 'moderate' : 'hard');

  // the double stops with the note at place `sel` ({s, d, f}; f null: any finger on that string)
  function doubleStops(sel) {
    const res = [];
    for (const t of [sel.s - 1, sel.s + 1]) {
      if (t < 0 || t > 3) continue;
      for (let e = 0; e <= MAX_OFF - 6; e++) {
        let best = null;
        for (let b = 0; b <= MAX_BASE; b++) {
          let oa = optsAt(sel.d, b);
          if (sel.f != null && sel.d > 0) oa = oa.filter((o) => o.f === sel.f);
          for (const x of oa) for (const y of optsAt(e, b)) {
            const c = compatible(x.f, sel.d, y.f, e);
            if (!c.ok) continue;
            const stopped = x.f > 0 && y.f > 0;
            const cost = x.st + y.st + c.pen + (stopped ? 0.2 : 0) + (stopped ? b * 0.035 : 0) + (b === 0 && (x.f || y.f) ? 0.2 : 0);
            if (!best || cost < best.cost - 1e-9) {
              best = { m: OPEN[t] + e, t, e, b, fSel: x.f, fPart: y.f, cost, fifth: !!c.fifth,
                open: x.f === 0 || y.f === 0, ext: x.st + y.st >= 0.6 };
            }
          }
        }
        if (best) {
          const lo = Math.min(best.m, OPEN[sel.s] + sel.d);
          const iv = Math.abs(best.m - (OPEN[sel.s] + sel.d));
          if (iv >= IV.length) continue;
          res.push({ ...best, iv, ivName: IV[iv], ivShort: IVS[iv], generic: GENERIC[iv], above: best.m > lo || (iv === 0 && t > sel.s),
            grade: grade(best.cost) });
        }
      }
    }
    return res.sort((a, b) => a.iv - b.iv || a.cost - b.cost);
  }

  // chords of three or four notes on adjacent strings that hold m, named when they are a triad or
  // a seventh chord; one hand position for all fingers (rolled on the bow: 2 + 2 or 3 + 1)
  const TEMPLATES = [
    ['major', [0, 4, 7]], ['minor', [0, 3, 7]], ['diminished', [0, 3, 6]], ['augmented', [0, 4, 8]],
    ['dominant 7th', [0, 4, 7, 10]], ['major 7th', [0, 4, 7, 11]], ['minor 7th', [0, 3, 7, 10]],
    ['half-dim. 7th', [0, 3, 6, 10]], ['dim. 7th', [0, 3, 6, 9]], ['sus4', [0, 5, 7]],
  ];
  function chordName(ms) {
    const pcs = [...new Set(ms.map((m) => m % 12))];
    if (pcs.length < 3) return null;
    for (const [nm, tpl] of TEMPLATES) {
      for (const root of pcs) {
        const rel = pcs.map((p) => (p - root + 12) % 12);
        if (rel.every((r) => tpl.includes(r)) && (pcs.length === tpl.length || (tpl.length === 4 && pcs.length === 3 && rel.includes(4) && rel.includes(10)))) {
          return { root: SHARP[root], type: nm, bassIsRoot: ms[0] % 12 === root };
        }
      }
    }
    return null;
  }
  function chordsWith(m, nStrings) {
    const out = new Map();
    for (let lo = 0; lo + nStrings <= 4; lo++) {
      const strs = [...Array(nStrings).keys()].map((i) => lo + i);
      if (!strs.some((s) => m - OPEN[s] >= 0)) continue;
      for (let b = 0; b <= MAX_BASE; b++) {
        const per = strs.map((s) => {
          const l = [{ e: 0, f: 0, st: 0 }];
          for (let e = Math.max(1, b - 1); e <= b + 8 && e <= MAX_OFF; e++) for (const o of fingerOptions(e - b)) l.push({ e, ...o });
          return l;
        });
        const rec = (i, acc) => {
          if (i === strs.length) {
            const ms = acc.map((x, k) => OPEN[strs[k]] + x.e);
            if (!ms.includes(m)) return;
            const used = acc.filter((x) => x.f > 0);
            if (used.length && new Set(used.map((x) => `${x.f}:${x.e}`)).size !== new Set(used.map((x) => x.f)).size) return;
            const nm = chordName(ms);
            if (!nm) return;
            let cost = acc.reduce((a, x) => a + x.st, 0) + used.length * 0.15 + (used.length ? b * 0.04 : 0) + (used.length && b === 0 ? 0.2 : 0);
            for (let k = 1; k < acc.length; k++) {
              const c = compatible(acc[k - 1].f, acc[k - 1].e, acc[k].f, acc[k].e);
              if (!c.ok) return;
              cost += c.pen;
            }
            for (let a = 0; a < acc.length; a++) for (let c = a + 2; c < acc.length; c++) {
              if (acc[a].f && acc[c].f && acc[a].f === acc[c].f) return; // one finger, two strings apart
              if (acc[a].f && acc[c].f && !compatible(acc[a].f, acc[a].e, acc[c].f, acc[c].e).ok) return;
            }
            if (nm.type === 'sus4') cost += 0.3;
            if (nm.type === 'diminished' || nm.type === 'augmented') cost += 0.15;
            for (let k = 1; k < ms.length; k++) if (ms[k] < ms[k - 1]) cost += 0.3; // the voices cross
            const key = ms.join(',');
            if (!out.has(key) || out.get(key).cost > cost) {
              out.set(key, { ms, strs, fingers: acc.map((x) => x.f), b: used.length ? b : null, cost, grade: grade(cost / 1.6), ...nm });
            }
            return;
          }
          for (const x of per[i]) rec(i + 1, [...acc, x]);
        };
        rec(0, []);
      }
    }
    return [...out.values()].sort((a, b) => a.cost - b.cost);
  }

  // the note as a harmonic: natural (an open string's partial n <= 6 touched at a node; the model
  // speaks n <= 6, player.HARMONIC_MAX_N) and artificial (stopped, touched a 4th / 5th / 3rd above)
  const cents = (r) => 1200 * Math.log2(r);
  function harmonics(m) {
    const nat = [];
    for (let s = 0; s < 4; s++) {
      for (let n = 2; n <= 8; n++) {
        const c = cents(n) / 100;
        if (Math.abs(OPEN[s] + c - m) > 0.3) continue;
        const nodes = [];
        for (let k = 1; k < n; k++) {
          if (gcd(k, n) !== 1) continue;
          const touch = -12 * Math.log2(1 - k / n);
          if (touch > MAX_OFF + 0.5) continue;
          nodes.push({ k, frac: k / n, touch, touchName: name(OPEN[s] + Math.round(touch)) });
        }
        if (nodes.length) nat.push({ s, n, centsOff: Math.round((OPEN[s] + c - m) * 100), nodes, built: n <= 6 });
      }
    }
    const art = [];
    for (const [over, touchSemi, n, label, built] of [[24, 5, 4, 'touch a 4th above', true], [19, 7, 3, 'touch a 5th above', false],
      [28, 4, 5, 'touch a major 3rd above', false], [12, 12, 2, 'touch the octave', false]]) {
      const stop = m - over;
      for (const p of chips(stop)) {
        if (p.f === 0 || p.f > 2) continue;
        if (p.d + touchSemi > MAX_OFF) continue;
        art.push({ stop, stopName: name(stop), s: p.s, f: p.f, b: p.b, touch: stop + touchSemi, touchName: name(stop + touchSemi), n, label, built,
          hard: touchSemi === 7 || touchSemi === 12 });
        break;
      }
    }
    return { nat, art };
  }
  function gcd(a, b) { return b ? gcd(b, a % b) : a; }

  // trills on the place p: the auxiliary above by the next finger (player.trill_finger's idea)
  function trills(p) {
    const out = [];
    const m = OPEN[p.s] + p.d;
    for (const step of [1, 2]) {
      const aux = m + step;
      const fNext = p.f === 0 ? (step === 2 ? 1 : 1) : p.f + 1;
      const ok = p.f < 4;
      out.push({ aux, step, finger: ok ? fNext : null, note: ok ? `${p.f || 'open'} → ${fNext}` : '4th finger: trill on another string or position' });
    }
    return out;
  }

  // the planner (fingering.plan's idea: a shortest path over each note's places). Weights:
  // fingering.Style's defaults (provisional), not the fitted soloist's.
  const STYLE = { shift: 1.0, shiftDist: 0.1, shiftFree: 0.25, cross: 0.5, pos: 0.05, open: 0.3, ext: 0.1 };
  const posCost = (hand) => Math.max(0, hand - 1) * STYLE.pos + (hand === 0 ? 0.25 : 0); // per semitone above first; half position: provisional
  function states(m, pin) {
    const out = [];
    for (const p of places(m)) {
      if (p.st > 0) continue;
      if (pin && pin.s != null && p.s !== pin.s) continue;
      if (pin && pin.f != null && p.f !== pin.f) continue;
      if (p.f === 0) for (let b = 0; b <= MAX_BASE; b++) out.push({ ...p, b, hand: b });
      else out.push({ ...p, hand: p.b });
    }
    return out;
  }
  function noteCost(p) {
    return (p.f === 0 ? STYLE.open : 0) + (p.f === 0 ? 0 : posCost(p.hand)) + (p.f === 4 ? 0.05 : 0);
  }
  function moveCost(q, p, gapFree) {
    let c = Math.abs(q.s - p.s) * STYLE.cross;
    if (p.f !== 0 && q.hand !== p.hand) {
      const dist = Math.abs(q.hand - p.hand);
      c += (q.f === 0 || gapFree ? STYLE.shiftFree : STYLE.shift) + STYLE.shiftDist * dist;
    } else if (p.f === 0 && q.hand !== p.hand) c += 99; // an open string keeps the hand where it was
    // one finger for two different notes on one string: it slides (fine for a shift, not inside one)
    if (q.f && q.f === p.f && q.s === p.s && q.d !== p.d && q.hand === p.hand) c += 0.6;
    return c;
  }
  // notes: [{m, pin?: {s, f}, afterRest?: bool, port?: bool}] -> [{s, d, f, b, hand}] (chords: their top note)
  function plan(notes) {
    if (!notes.length) return [];
    const S = notes.map((n) => states(n.m, n.pin));
    S.forEach((st, i) => { if (!st.length) S[i] = states(notes[i].m, null); });
    let cost = S[0].map(noteCost);
    const back = [];
    for (let i = 1; i < notes.length; i++) {
      const nc = [], bk = [];
      for (const p of S[i]) {
        let best = Infinity, arg = 0;
        S[i - 1].forEach((q, j) => {
          // a `port` note is reached by a shift on one string (fingering.FORCE_SLIDE)
          // and its hand travels the interval's way, about as far (fingering.PORT_TRAVEL, 0.3 a semitone)
          let force = 0;
          if (notes[i].port) {
            const iv = p.d - q.d, travel = p.hand - q.hand;
            force = !(q.s === p.s && p.f && q.f && travel !== 0 && Math.sign(travel) === Math.sign(iv)) ? 1e3 : 0.3 * Math.abs(Math.abs(iv) - Math.abs(travel));
          }
          const c = cost[j] + moveCost(q, p, notes[i].afterRest) + force;
          if (c < best) { best = c; arg = j; }
        });
        nc.push(best + noteCost(p)); bk.push(arg);
      }
      cost = nc; back.push(bk);
    }
    let k = cost.indexOf(Math.min(...cost));
    const path = [S[notes.length - 1][k]];
    for (let i = notes.length - 2; i >= 0; i--) { k = back[i][k]; path.unshift(S[i][k]); }
    return path;
  }
  // a path's cost, split by kind (the player's reasons)
  function pathCost(path, notes) {
    const parts = { position: 0, open: 0, shift: 0, cross: 0, slide: 0 };
    path.forEach((p, i) => {
      parts.position += (p.f === 0 ? 0 : posCost(p.hand)) + (p.f === 4 ? 0.05 : 0);
      parts.open += p.f === 0 ? STYLE.open : 0;
      if (i) {
        const q = path[i - 1];
        parts.cross += Math.abs(q.s - p.s) * STYLE.cross;
        if (p.f !== 0 && q.hand !== p.hand) parts.shift += (q.f === 0 || (notes && notes[i].afterRest) ? STYLE.shiftFree : STYLE.shift) + STYLE.shiftDist * Math.abs(q.hand - p.hand);
        if (q.f && q.f === p.f && q.s === p.s && q.d !== p.d && q.hand === p.hand) parts.slide += 0.6;
      }
    });
    parts.total = Object.values(parts).reduce((a, b) => a + b, 0);
    return parts;
  }
  // how the hand gets from place q to place p
  function connection(q, p) {
    if (!q || !p) return null;
    const cross = p.s - q.s;
    const shift = p.f !== 0 && q.hand !== p.hand ? p.hand - q.hand : 0;
    const iv = OPEN[p.s] + p.d - (OPEN[q.s] + q.d);
    const kind = shift && !cross ? 'shift' : shift && cross ? 'shift + cross' : cross ? 'cross' : 'stay';
    return { cross, shift, iv, kind, canSlide: !cross && shift !== 0 && q.f !== 0 && Math.abs(iv) >= 3 };
  }

  // the bow strokes and their tempo windows (notes per second; provisional: model knowledge,
  // the model's tremolo strokes ~12-14 a second, player.TREMOLO_RATE)
  const STROKES = [
    { id: 'legato', name: 'Legato (slurred)', min: 0, max: 99, built: 'built', flag: 'slur' },
    { id: 'detache', name: 'Détaché', min: 0, max: 10, built: 'built', flag: '' },
    { id: 'martele', name: 'Martelé', min: 0, max: 6, built: 'built', flag: 'mart' },
    { id: 'staccato', name: 'Staccato', min: 0, max: 9, built: 'built', flag: '.' },
    { id: 'portato', name: 'Portato / louré', min: 0, max: 6, built: 'built', flag: '- (slur)' },
    { id: 'spiccato', name: 'Spiccato', min: 3, max: 12, built: 'built', flag: 'spicc' },
    { id: 'sautille', name: 'Sautillé', min: 9, max: 16, built: 'not built', flag: '' },
    { id: 'ricochet', name: 'Ricochet / jeté', min: 6, max: 20, built: 'built', flag: 'ric' },
    { id: 'colle', name: 'Collé', min: 0, max: 5, built: 'not built', flag: '' },
    { id: 'tremolo', name: 'Bowed tremolo', min: 0, max: 99, built: 'built', flag: 'trem' },
    { id: 'colLegnoB', name: 'Col legno battuto', min: 0, max: 12, built: 'not built', flag: '' },
    { id: 'colLegnoT', name: 'Col legno tratto', min: 0, max: 8, built: 'not built', flag: '' },
  ];

  /* ---------------- the staff ---------------- */
  // diatonic step of a spelled note (C4 = 28), so E4 = 30 is the bottom line, F5 = 38 the top
  const STEP = { C: 0, D: 1, E: 2, F: 3, G: 4, A: 5, B: 6 };
  const step = (n) => (+n.slice(-1)) * 7 + STEP[n[0]];

  /* notes: [{x, names: ['D5'] (low to high), dur: 'q' | '8' | '16' | 'h' | 'w', beam?: id, cls?, id?,
   *          above?: text, below?: text, color?}] -> an SVG string. opts: {width, ls (line spacing),
   *          top, bars: [x...], clef: true, time: '4/4'} */
  function staff(notes, opts) {
    const ls = opts.ls || 10, hs = ls / 2, top = opts.top || 40, bottom = top + 4 * ls;
    const W = opts.width;
    const y = (st) => bottom - (st - 30) * hs;
    let g = '';
    for (let i = 0; i < 5; i++) g += `<line x1="0" x2="${W}" y1="${top + i * ls}" y2="${top + i * ls}" class="st-line"/>`;
    for (const bx of opts.bars || []) g += `<line x1="${bx}" x2="${bx}" y1="${top}" y2="${bottom}" class="st-bar"/>`;
    if (opts.clef !== false) g += `<text x="2" y="${bottom + 0.3 * ls}" class="st-clef" style="font-size:${6.4 * ls}px">𝄞</text>`;
    if (opts.time) {
      const [a, b] = opts.time.split('/');
      g += `<text x="${5.2 * ls}" y="${top + 1.9 * ls}" class="st-ts" style="font-size:${2.6 * ls}px">${a}</text>`;
      g += `<text x="${5.2 * ls}" y="${top + 3.9 * ls}" class="st-ts" style="font-size:${2.6 * ls}px">${b}</text>`;
    }
    const rx = ls * 0.66, ry = ls * 0.46, stemL = ls * 3.4;
    // stem direction and stem tips per note, beams shared
    const info = notes.map((n) => {
      const sts = n.names.map(step);
      const mean = (Math.min(...sts) + Math.max(...sts)) / 2;
      return { n, sts, up: mean < 34 };
    });
    const groups = new Map();
    info.forEach((it) => { if (it.n.beam != null) { if (!groups.has(it.n.beam)) groups.set(it.n.beam, []); groups.get(it.n.beam).push(it); } });
    for (const grp of groups.values()) {
      const mean = grp.reduce((a, it) => a + it.sts.reduce((p, q) => p + q, 0) / it.sts.length, 0) / grp.length;
      const up = mean < 34;
      grp.forEach((it) => (it.up = up));
      const tip = (it) => (up ? y(Math.max(...it.sts)) - stemL : y(Math.min(...it.sts)) + stemL);
      const sx = (it) => (up ? it.n.x + rx - 0.7 : it.n.x - rx + 0.7);
      const a = grp[0], z = grp[grp.length - 1];
      let ya = tip(a), yz = tip(z);
      const slope = Math.max(-0.12, Math.min(0.12, (yz - ya) / Math.max(1, sx(z) - sx(a)))) * 0.5;
      // keep every stem at least its length
      let off = 0;
      for (const it of grp) {
        const line = ya + slope * (sx(it) - sx(a));
        const need = tip(it);
        off = up ? Math.min(off, need - line) : Math.max(off, need - line);
      }
      ya += off;
      grp.forEach((it) => (it.tipY = ya + slope * (sx(it) - sx(a))));
      const beams = Math.min(...grp.map((it) => (it.n.dur === '16' ? 2 : 1)));
      for (let k = 0; k < 2; k++) {
        // the second beam over runs of sixteenths
        if (k === 1) {
          let run = [];
          const flush = () => {
            if (run.length >= 2) g += `<line x1="${sx(run[0])}" x2="${sx(run[run.length - 1])}" y1="${run[0].tipY + (up ? 1 : -1) * ls * 0.75}" y2="${run[run.length - 1].tipY + (up ? 1 : -1) * ls * 0.75}" class="st-beam" style="stroke-width:${ls * 0.45}px"/>`;
            run = [];
          };
          for (const it of grp) { if (it.n.dur === '16') run.push(it); else flush(); }
          flush();
          continue;
        }
        g += `<line x1="${sx(a)}" x2="${sx(z)}" y1="${a.tipY}" y2="${z.tipY}" class="st-beam" style="stroke-width:${ls * 0.45}px"/>`;
      }
      void beams;
    }
    for (const it of info) {
      const { n, sts, up } = it;
      const cls = n.cls || '';
      let ng = '';
      // ledger lines
      const lo = Math.min(...sts), hi = Math.max(...sts);
      for (let st = 28; st >= lo; st -= 2) ng += `<line x1="${n.x - rx * 1.7}" x2="${n.x + rx * 1.7}" y1="${y(st)}" y2="${y(st)}" class="st-line"/>`;
      for (let st = 40; st <= hi; st += 2) ng += `<line x1="${n.x - rx * 1.7}" x2="${n.x + rx * 1.7}" y1="${y(st)}" y2="${y(st)}" class="st-line"/>`;
      const filled = !['h', 'w'].includes(n.dur);
      n.names.forEach((nm, k) => {
        const st = sts[k];
        const seconds = sts.some((o, j) => j !== k && Math.abs(o - st) === 1) && k % 2 === 1;
        const hx = n.x + (seconds ? (up ? 2 * rx - 1 : -2 * rx + 1) : 0);
        const acc = nm.slice(1, -1);
        if (acc) ng += `<text x="${hx - rx - ls * 0.95}" y="${y(st) + ls * 0.45}" class="st-acc" style="font-size:${ls * 1.6}px">${acc === '#' ? '♯' : acc === 'b' ? '♭' : acc}</text>`;
        const col = n.colors ? n.colors[k] : n.color;
        ng += `<ellipse cx="${hx}" cy="${y(st)}" rx="${rx}" ry="${ry}" transform="rotate(-20 ${hx} ${y(st)})" class="st-head ${filled ? '' : 'open'}" ${col ? `style="${filled ? 'fill' : 'stroke'}:${col}"` : ''}/>`;
      });
      if (n.dur !== 'w') {
        const sx = up ? n.x + rx - 0.7 : n.x - rx + 0.7;
        const y0 = up ? y(lo) : y(hi);
        const y1 = it.tipY ?? (up ? y(hi) - stemL : y(lo) + stemL);
        ng += `<line x1="${sx}" x2="${sx}" y1="${y0}" y2="${y1}" class="st-stem"/>`;
        if (n.beam == null && (n.dur === '8' || n.dur === '16')) {
          for (let k = 0; k < (n.dur === '16' ? 2 : 1); k++) {
            const fy = y1 + (up ? 1 : -1) * k * ls * 0.8;
            ng += up
              ? `<path d="M${sx} ${fy} q ${ls * 0.2} ${ls * 1.1} ${ls * 1.0} ${ls * 1.7} q ${ls * 0.4} ${ls * 0.6} ${ls * 0.1} ${ls * 1.4}" class="st-flag"/>`
              : `<path d="M${sx} ${fy} q ${ls * 0.2} ${-ls * 1.1} ${ls * 1.0} ${-ls * 1.7} q ${ls * 0.4} ${-ls * 0.6} ${ls * 0.1} ${-ls * 1.4}" class="st-flag"/>`;
          }
        }
      }
      const aboveY = Math.max(ls * 1.1, Math.min(top - ls * 0.9, y(hi) - ls * 1.4, up ? (it.tipY ?? y(hi) - stemL) - ls * 0.7 : 1e9));
      const belowY = Math.max(bottom + ls * 2, y(lo) + ls * 2.2, !up ? (it.tipY ?? y(lo) + stemL) + ls * 1.6 : -1e9);
      if (n.above) ng += `<text x="${n.x}" y="${aboveY}" class="st-above">${n.above}</text>`;
      if (n.below) ng += `<text x="${n.x}" y="${belowY}" class="st-below">${n.below}</text>`;
      // a generous hit area
      ng = `<rect x="${n.x - ls * 1.4}" y="${top - ls * 4}" width="${ls * 2.8}" height="${ls * 12}" class="st-hit"/>` + ng;
      g += `<g class="st-note ${cls}" ${n.id != null ? `data-id="${n.id}"` : ''}>${ng}</g>`;
    }
    return g;
  }

  // fingerboard geometry: the place of an offset as a share of the string's length from the nut
  const frac = (d) => 1 - Math.pow(2, -d / 12);

  return {
    OPEN, SNAME, SROMAN, SCOL, MAX_OFF, MAX_BASE, name, midi, pretty, places, chips, firstPlace, posName,
    fingerOptions, doubleStops, chordsWith, harmonics, trills, plan, pathCost, STYLE, connection, STROKES, staff, step, frac,
    IV, IVS, grade,
  };
})();
if (typeof module !== 'undefined') module.exports = VN;
