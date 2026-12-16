// Tutti composer: the window. It draws what the session (tutti-session, behind tutti-app's
// calls) says and sends edits back; no music is decided here. The one sound made here is the
// audition tone (a plain pitched tone, so a placed note's pitch is heard at once).
'use strict';

const $ = (id) => document.getElementById(id);
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}

const ROW = 14;
const NAMES = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B'];
const BLACK = [0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0];
const MARKS = ['staccato', 'tenuto', 'accent', 'marcato', 'staccatissimo', 'portato', 'fermata', 'trill', 'downbow', 'upbow'];
const GLYPH = { staccato: '·', tenuto: '–', accent: '>', marcato: '^', staccatissimo: '\'', portato: '·–', fermata: '⌒', trill: 'tr', downbow: '⊓', upbow: '∨' };
// the inspector's quick choices: [label, the term, [its word, the chip's name, what it is]]
const PALETTE = [
  ['stroke', 'stroke', [
    ['detache', 'détaché', 'A bow stroke a note, on the string'],
    ['staccato', 'staccato', 'Stopped short, the bow staying on the string'],
    ['martele', 'martelé', 'Hammered: a bitten start, then stopped'],
    ['spiccato', 'spiccato', 'The bow bounced off the string, a bounce a note'],
    ['ricochet', 'ricochet', 'The bow thrown: several notes on its own bounces'],
    ['pizz', 'pizz.', 'Plucked with the right hand'],
    ['lh_pizz', '+ pizz.', 'Plucked with the left hand'],
    ['snap', 'snap pizz.', 'Plucked so the string snaps back onto the fingerboard'],
    ['battuto', 'col legno', 'Struck with the wood of the bow'],
    ['tratto', 'c.l. tratto', 'Drawn with the wood of the bow'],
  ]],
  ['contact', 'contact', [
    ['ord', 'ord.', 'The bow at its ordinary place'],
    ['ponticello', 'sul pont.', 'The bow close to the bridge: glassy'],
    ['tasto', 'sul tasto', 'The bow over the fingerboard: soft, veiled'],
    ['flautando', 'flautando', 'Fast and light over the fingerboard: flute-like'],
  ]],
  ['tremolo', 'trem', [
    ['unmeasured', 'tremolo', 'The bow shaken as fast as it goes'],
    ['measured', 'measured', 'A set number of strokes a beat (trem_per_beat)'],
  ]],
  ['harmonic', 'harmonic', [
    ['natural', 'natural', 'The string touched lightly at a node'],
    ['artificial', 'artificial', 'Stopped, and touched a fourth above'],
  ]],
  ['mute', 'mute', [
    ['on', 'con sord.', 'The mute on the bridge'],
    ['off', 'senza sord.', 'The mute off'],
  ]],
];
const GROUPS = [
  ['Dynamics', ['dyn', 'hairpin', 'level', 'swell_vel', 'swell_min_s'], true],
  ['Bow', ['stroke', 'attack_x', 'start_x', 'contact', 'contact_beta', 'bow_place_shape', 'bow_press_shape', 'bow', 'bow_at', 'spicc_height_m', 'trem', 'trem_per_beat', 'trem_hz', 'trem_rate_shape', 'chord', 'roll_s', 'mute'], true],
  ['Left hand', ['string', 'finger', 'position', 'slide', 'slide_s', 'landing_x', 'vib', 'vib_shape', 'vib_rate_shape', 'vib_hz', 'vib_cents', 'vib_rise_s', 'harmonic'], true],
  ['Ornaments', ['trill_aux', 'trill_per_beat', 'trill_start', 'trill_ending', 'ftrem', 'ftrem_per_beat', 'hgliss'], false],
  ['Timing', ['on_ms', 'len', 'on_s', 'end_s', 'grace_s', 'tempo_bpm', 'rall', 'rubato', 'phrase', 'section', 'first_bar', 'tempo'], false],
];

const S = {
  view: null, pieces: [], cost: 1.3, job: null, instruments: [],
  sel: new Set(), tool: 'select', len: 1, dotted: false, pxq: 96,
  range: null, est: null, cursorQ: 0,
  take: null, playing: null, polling: false,
  open: {}, first: true,
  // which line the lane under the grid shows
  lane: (() => { try { return localStorage.getItem('tutti.lane') || 'level'; } catch (_) { return 'level'; } })(),
};
let G = { lo: 55, hi: 100, end: 16, W: 0, H: 0 };

// ---------- small things ----------
const qf = (s) => {
  if (typeof s === 'number') return s;
  const [a, b] = String(s).split('/');
  return b ? Number(a) / Number(b) : Number(a);
};
function frac(x) {
  for (const d of [1, 2, 4, 8, 16, 32, 64, 128]) {
    const n = x * d;
    if (Math.abs(n - Math.round(n)) < 1e-9) return d === 1 ? String(Math.round(n)) : `${Math.round(n)}/${d}`;
  }
  return String(x);
}
const pitchName = (m) => `${NAMES[((m % 12) + 12) % 12]}${Math.floor(m / 12) - 1}`;
const X = (q) => q * S.pxq;
const Y = (m) => (G.hi - m) * ROW;
const noteLen = () => S.len * (S.dotted ? 1.5 : 1);
const snapQ = () => ($('snap').value === 'len' ? S.len : Number($('snap').value));
const notes = () => (S.view ? S.view.part.notes : []);
const pitches = (n) => (n.chord && n.chord.length ? n.chord : [n.midi]);
const locked = () => !!(S.view && S.view.locked);
const fmtS = (s) => (s < 60 ? `${s < 9.5 ? s.toFixed(1) : Math.round(s)} s` : `${Math.floor(s / 60)} min ${Math.round(s % 60)} s`);
function lenName(q) {
  const t = { 4: 'whole', 3: 'dotted half', 2: 'half', 1.5: 'dotted quarter', 1: 'quarter', 0.75: 'dotted eighth', 0.5: 'eighth', 0.375: 'dotted sixteenth', 0.25: 'sixteenth', 0.125: 'thirty-second' };
  return t[q] || `${frac(q)} quarters`;
}

function toast(msg, ok) {
  const t = el('div', `toast${ok ? ' ok' : ''}`, msg);
  $('toasts').append(t);
  setTimeout(() => t.remove(), ok ? 2200 : 5200);
}
const status = (msg) => { $('status').textContent = msg; };

async function api(method, path, body) {
  const r = await fetch(path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  let j;
  try { j = await r.json(); } catch { j = { error: r.statusText || 'the server did not answer' }; }
  if (!r.ok || (j && j.error)) throw new Error((j && j.error) || r.statusText);
  return j;
}

// ---------- the state from the session ----------
function setState(st, pick) {
  const before = S.view;
  S.view = st.view;
  S.pieces = st.pieces || [];
  S.cost = st.cost_per_s || S.cost;
  S.cut = st.cut_rest_s || S.cut;
  S.instruments = st.instruments || S.instruments;
  if (!S.polling) S.job = st.job;
  const ns = notes();
  if (pick) S.sel = new Set(pick(ns));
  else if (!before || before.revision !== S.view.revision) S.sel = new Set([...S.sel].filter((i) => i < ns.length));
  if (S.range && !rangeWindow()) S.range = null;
  S.est = null;
  draw();
  if (S.range) estimate();
  if (S.first) {
    S.first = false;
    centre();
    if (S.job && S.job.state === 'done' && S.job.take) loadTake(S.job, false);
    if (S.job && S.job.state === 'running') poll();
  }
}
const byPlace = (places) => (ns) => {
  const out = [];
  ns.forEach((n, i) => { if (places.some((p) => Math.abs(qf(n.wpos) - p) < 1e-9)) out.push(i); });
  return out;
};

async function refresh() {
  const part = S.view ? `?part=${encodeURIComponent(S.view.part.part)}` : '';
  setState(await api('GET', `/api/state${part}`));
}
async function edit(op, pick) {
  if (locked() && op.op !== 'text') { toast(`This part has ${S.view.locked}: edit it in the score text.`); return false; }
  try {
    setState(await api('POST', '/api/edit', { part: S.view.part.part, op }), pick);
    return true;
  } catch (e) { toast(e.message); return false; }
}
async function call(path, body, pick) {
  try { setState(await api('POST', path, { part: S.view && S.view.part.part, ...body }), pick); return true; } catch (e) { toast(e.message); return false; }
}

// ---------- geometry and drawing ----------
function geometry() {
  const v = S.view;
  let [lo, hi] = v.instrument.range;
  for (const n of notes()) for (const p of pitches(n)) { lo = Math.min(lo, p); hi = Math.max(hi, p); }
  lo -= 2; hi += 2;
  const last = v.bars[v.bars.length - 1];
  const end = last ? last.start_q + last.len_q : 4;
  G = { lo, hi, end, W: Math.ceil(end * S.pxq) + 180, H: (hi - lo + 1) * ROW };
}

function draw() {
  geometry();
  drawTop();
  drawGutter();
  drawRuler();
  drawSheet();
  drawLane();
  drawInspector();
  drawRender();
}

function drawTop() {
  const v = S.view;
  $('title').textContent = (v.title || 'Untitled') + (v.modified ? ' •' : '');
  $('file').textContent = v.file ? v.file.replace(/\\/g, '/').replace(/^.*\/data\/scores\//, 'data/scores/') : 'not saved yet';
  document.title = `${v.modified ? '• ' : ''}${v.title || 'Untitled'} · Tutti composer`;
  const sel = $('part');
  sel.replaceChildren(...v.parts.map((p) => {
    const o = el('option', '', `${p.id} · ${p.instrument}`);
    o.value = p.id; o.selected = p.id === v.part.part;
    return o;
  }));
  sel.hidden = v.parts.length < 2;
  $('b-undo').disabled = !v.can_undo;
  $('b-redo').disabled = !v.can_redo;
  $('b-save').disabled = !v.modified && !!v.file;
  const b = $('banner');
  b.hidden = !v.locked;
  if (v.locked) b.textContent = `This part has ${v.locked}, which the grid can't edit yet: it is shown and renders as written; edit it in the score text (bottom right).`;
  $('sheet').classList.toggle('locked', !!v.locked);
  const f = v.part.findings || [];
  $('findings').textContent = f.length ? `${f.length} finding${f.length > 1 ? 's' : ''}` : '';
  $('findings').title = f.map((x) => `${x.level}: ${x.message}`).join('\n');
  const n = S.sel.size;
  $('b-slur').disabled = $('b-unslur').disabled = n < 1 || locked();
  $('b-range').disabled = n < 1;
  $('b-norange').disabled = !S.range;
  if (document.activeElement !== $('text')) $('text').value = v.text;
}

function drawGutter() {
  const g = $('gutter');
  g.style.height = `${G.H}px`;
  const open = new Map(S.view.instrument.strings.map(([name, midi], i) => [midi, [name, i]]));
  const [rlo, rhi] = S.view.instrument.range;
  const kids = [];
  for (let m = G.hi; m >= G.lo; m--) {
    const pc = ((m % 12) + 12) % 12;
    const k = el('div', `key${BLACK[pc] ? ' black' : ''}${pc === 0 ? ' c' : ''}${open.has(m) ? ' open' : ''}${m < rlo || m > rhi ? ' out' : ''}`);
    k.style.top = `${Y(m)}px`;
    k.dataset.midi = m;
    if (open.has(m)) { k.textContent = pitchName(m); k.style.setProperty('--sc', `var(--s${open.get(m)[1] % 5})`); k.title = `${pitchName(m)}: the open ${open.get(m)[0]} string`; } else {
      if (pc === 0) k.textContent = pitchName(m);
      k.title = pitchName(m) + (m < rlo || m > rhi ? ' (outside the instrument)' : '');
    }
    kids.push(k);
  }
  g.replaceChildren(...kids);
  $('corner').textContent = S.view.instrument.name;
}

function drawRuler() {
  const r = $('ruler');
  r.style.width = `${G.W}px`;
  const kids = [];
  for (const b of S.view.bars) {
    const d = el('div', 'bar', String(b.number));
    d.style.left = `${X(b.start_q)}px`; d.style.width = `${X(b.len_q)}px`;
    for (let q = 1; q < b.len_q - 1e-9; q++) { const t = el('i', 'beat'); t.style.left = `${X(q) - 1}px`; d.append(t); }
    kids.push(d);
  }
  if (!locked()) {
    const add = el('button', 'addbar', '+ bar');
    add.style.left = `${X(G.end) + 10}px`;
    add.title = 'One more bar';
    add.onpointerdown = (e) => e.stopPropagation();
    add.onclick = () => edit({ op: 'bars', count: S.view.bars.length + 1 });
    kids.push(add);
  }
  if (S.range) {
    const g = el('div', 'range');
    g.style.left = `${X(S.range[0])}px`; g.style.width = `${X(S.range[1] - S.range[0])}px`;
    kids.push(g);
  }
  const c = el('div', 'cursor'); c.id = 'cursor'; c.style.left = `${X(S.cursorQ)}px`;
  kids.push(c);
  // the take's pieces: which are rendered, which a render would compute
  const strip = el('div', 'pieces');
  const ps = S.range && S.est ? S.est.pieces : S.pieces;
  const ns = notes();
  let todo = 0;
  const running = S.job && S.job.state === 'running' ? S.job.progress.done : -1;
  for (const p of ps) {
    const a = ns[p.first], z = ns[p.last - 1];
    if (!a || !z) continue;
    const d = el('div', `piece ${p.cached ? 'done' : 'todo'}`);
    if (!p.cached) { if (todo === running) d.classList.add('now'); todo++; }
    const x0 = X(qf(a.wpos)), x1 = X(qf(z.wpos) + qf(z.beats));
    d.style.left = `${x0 + 1}px`; d.style.width = `${Math.max(4, x1 - x0 - 2)}px`;
    const through = p.rung_through ? `\nplayed through ${p.rung_through} rest${p.rung_through === 1 ? '' : 's'} the sound rings across` : '';
    d.title = (p.cached ? `Rendered: ${p.music_s.toFixed(1)} s of music, kept` : `Needs a render: ${p.music_s.toFixed(1)} s of music, about ${fmtS(p.take_s * S.cost)}`) + through;
    strip.append(d);
  }
  kids.push(strip);
  r.replaceChildren(...kids);
}

function rowsBackground() {
  const stops = [];
  for (let i = 0; i < 12; i++) {
    const pc = (((G.hi - i) % 12) + 12) % 12;
    const col = BLACK[pc] ? 'var(--row-dark)' : 'transparent';
    const edge = pc === 0 ? 'var(--row-c)' : 'rgba(255,255,255,.028)';
    stops.push(`${col} ${i * ROW}px ${(i + 1) * ROW - 1}px`, `${edge} ${(i + 1) * ROW - 1}px ${(i + 1) * ROW}px`);
  }
  return `linear-gradient(${stops.join(',')})`;
}

function drawSheet() {
  const sh = $('sheet');
  sh.style.width = `${G.W}px`; sh.style.height = `${G.H}px`;
  sh.classList.toggle('draw', S.tool === 'draw' && !locked());
  const kids = [];
  const rows = el('div', 'rows');
  rows.style.backgroundImage = rowsBackground();
  rows.style.backgroundSize = `100% ${12 * ROW}px`;
  kids.push(rows);
  const sub = snapQ() * S.pxq;
  for (const b of S.view.bars) {
    const d = el('div', 'barbg');
    d.style.left = `${X(b.start_q)}px`; d.style.width = `${X(b.len_q)}px`;
    const layers = [`repeating-linear-gradient(90deg, transparent 0 ${S.pxq - 1}px, rgba(255,255,255,.075) ${S.pxq - 1}px ${S.pxq}px)`];
    if (sub >= 10 && sub < S.pxq) layers.push(`repeating-linear-gradient(90deg, transparent 0 ${sub - 1}px, rgba(255,255,255,.03) ${sub - 1}px ${sub}px)`);
    d.style.backgroundImage = layers.join(',');
    kids.push(d);
  }
  const endbg = el('div', 'endbg');
  endbg.style.left = `${X(G.end)}px`; endbg.style.right = '0';
  kids.push(endbg);
  S.view.instrument.strings.forEach(([, midi], i) => {
    const l = el('div', 'openline');
    l.style.top = `${Y(midi) + ROW - 1}px`; l.style.setProperty('--sc', `var(--s${i % 5})`);
    kids.push(l);
  });
  if (S.range) {
    const a = el('div', 'shade'); a.style.left = '0'; a.style.width = `${X(S.range[0])}px`;
    const z = el('div', 'shade'); z.style.left = `${X(S.range[1])}px`; z.style.width = `${Math.max(0, X(G.end) - X(S.range[1]))}px`;
    kids.push(a, z);
  }
  const cl = el('div', 'cursorline'); cl.id = 'cursorline'; cl.style.left = `${X(S.cursorQ)}px`;
  kids.push(cl);

  // the notes
  const ns = notes();
  const places = takePlaces();
  const [rlo, rhi] = S.view.instrument.range;
  ns.forEach((n, i) => {
    const w = Math.max(5, X(qf(n.beats)) - 1);
    const place = places && places.get(i);
    const marks = (n.marks || []).filter((m) => GLYPH[m]).map((m) => GLYPH[m]).join(' ');
    for (const p of pitches(n)) {
      const d = el('div', `note${S.sel.has(i) ? ' sel' : ''}${p < rlo || p > rhi ? ' out' : ''}`);
      d.dataset.i = i; d.dataset.midi = p;
      d.style.left = `${X(qf(n.wpos))}px`; d.style.top = `${Y(p)}px`; d.style.width = `${w}px`;
      if (place) d.style.setProperty('--nc', `var(--s${place.string % 5})`);
      let label = w >= 26 ? pitchName(p) : '';
      if (place && w >= 60 && p === n.midi) label += ` · ${place.name}·${place.finger}`;
      d.textContent = label;
      if (marks && w >= 40) d.append(el('span', 'mk', marks));
      d.title = noteTitle(n, i, place);
      if (!locked()) d.append(el('span', 'grip'));
      kids.push(d);
    }
  });

  // the slurs: one arc over each run of slurred notes
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('class', 'slurs'); svg.setAttribute('width', G.W); svg.setAttribute('height', G.H);
  let run = [];
  const flush = () => {
    if (run.length > 1) {
      const a = ns[run[0]], z = ns[run[run.length - 1]];
      const top = Math.max(...run.map((k) => Math.max(...pitches(ns[k]))));
      const x0 = X(qf(a.wpos)) + 4, x1 = X(qf(z.wpos)) + Math.min(X(qf(z.beats)) - 4, 14);
      const y0 = Y(Math.max(...pitches(a))) - 3, y1 = Y(Math.max(...pitches(z))) - 3;
      const yp = Math.max(2, Math.min(y0, y1, Y(top) - 3) - 12 - Math.min(10, (x1 - x0) / 60));
      const dx = Math.min(60, (x1 - x0) / 3);
      const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      path.setAttribute('d', `M${x0},${y0} C${x0 + dx},${yp} ${x1 - dx},${yp} ${x1},${y1}`);
      svg.append(path);
    }
    run = [];
  };
  ns.forEach((n, i) => { if (!n.slurred) flush(); run.push(i); });
  flush();
  kids.push(svg);

  const ph = el('div', 'playhead'); ph.id = 'playhead'; ph.hidden = true;
  kids.push(ph);
  sh.replaceChildren(...kids);
}

function noteTitle(n, i, place) {
  const t = S.view.times_s[i];
  let s = `${pitches(n).map(pitchName).join(' + ')} · bar ${n.wbar}, beat ${frac(qf(n.wbeat) + 1)} · ${lenName(qf(n.beats))}`;
  if (t) s += `\nplays ${t[0].toFixed(2)}–${t[1].toFixed(2)} s`;
  if (place) s += `\nthe take: ${place.name} string, finger ${place.finger}, position ${place.position}`;
  return s;
}

// ---------- the level's lane: the curve under the passage ----------
// The written dynamics and hairpins sit in a strip at the top; under it the level runs from 0
// (the floor) to 1, straight from point to point. A point of yours is an `\edits` line at a
// place in a bar (or a note's own `@{ level= }`); the player follows the curve inside the notes.
const LANE = { H: 156, top: 42, bot: 148 };
// The lanes: what is a line over the music, not a value of a note. The level is the one so
// far (the vibrato's depth is a shape on its note: the inspector's); a second lane gets a tab.
const LANES = {
  level: {
    cap: 'LEVEL', max: 1, rest: null,
    what: 'The level under the passage: the bow\'s speed, force and place follow it inside the notes.',
    help: 'The level under the passage. Click to add a point, drag it to shape a crescendo or diminuendo, right-click a point to take it away. Ctrl: snap to a dynamic. Shift: keep its place.',
  },
};
const lane = () => (LANES[S.lane] ? S.lane : 'level');
const LN = () => LANES[lane()];
const laneY = (v) => LANE.bot - Math.max(0, Math.min(1, v / LN().max)) * (LANE.bot - LANE.top);
const laneV = (y) => Math.max(0, Math.min(1, (LANE.bot - y) / (LANE.bot - LANE.top))) * LN().max;
const dynamics = () => Object.entries((S.view && S.view.dynamics) || {}).sort((a, b) => a[1] - b[1]);
// the values a dragged point snaps to with Ctrl
function nearStop(v) {
  if (lane() === 'level') { const d = nearDynamic(v); return d ? d[1] : null; }
  return Math.round(v * 2) / 2;
}
function valueText(v) {
  return lane() === 'level' ? levelText(v) : `× ${v.toFixed(2)}`;
}
function nearDynamic(v) {
  let best = null;
  for (const d of dynamics()) if (!best || Math.abs(d[1] - v) < Math.abs(best[1] - v)) best = d;
  return best;
}
function levelText(v) {
  const d = nearDynamic(v);
  const s = v.toFixed(2);
  if (!d) return s;
  return Math.abs(d[1] - v) < 0.012 ? `${s} · ${d[0]}` : `${s} · ${v > d[1] ? 'over' : 'under'} ${d[0]}`;
}
// a place in the part as an `\edits` position: the bar's printed number, quarters into it
function barAt(q) {
  const bars = S.view.bars;
  const last = bars[bars.length - 1];
  const b = bars.find((x) => q >= x.start_q - 1e-9 && q < x.start_q + x.len_q - 1e-9) || (last && Math.abs(q - last.start_q - last.len_q) < 1e-6 ? last : null);
  return b ? { bar: b.number, beat: frac(Math.max(0, q - b.start_q)) } : null;
}
function lanePoints(key = lane()) {
  const part = S.view.part;
  const pts = key === 'level' ? part.levels : (part.lines || {})[key];
  return (pts || []).map((p) => ({
    at: p.at, value: p.value, from: p.from,
    mine: p.from.kind === 'edit',
    // a note's own `@{ level= }` (or its span's): it stays with its note
    inline: p.from.kind === 'edit' && !!p.from.origin && p.from.origin.kind !== 'edit',
  }));
}
// the curve as it will be with the point being dragged, before the session answers: your
// point replaces what is at its place, and the style's held points after it take its level
function previewPoints(rest, cur) {
  const out = rest.filter((p) => Math.abs(p.at - cur.at) > 1e-9).map((p) => ({ ...p }));
  out.push({ at: cur.at, value: cur.value, mine: true, hot: true, from: { kind: 'edit' } });
  out.sort((a, b) => a.at - b.at);
  if (lane() !== 'level') return out;
  let held = null;
  for (const p of out) {
    if (p.mine) held = p.value;
    else if (p.from.kind === 'default' && (p.from.rule === 'levels' || p.from.rule === 'hairpin')) { if (held !== null) p.value = held; }
    else held = null;
  }
  return out;
}

function drawLane(lv = lanePoints(), hot = null) {
  const box = $('lane');
  const key = lane(), L = LN(), isLevel = key === 'level';
  box.style.width = `${G.W}px`;
  box.classList.toggle('locked', locked());
  box.title = L.help;
  const H = LANE.H, ly = laneY;
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('width', G.W); svg.setAttribute('height', H);
  const mk = (tag, attrs) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in attrs) e.setAttribute(k, attrs[k]); svg.append(e); return e; };
  // the corner: which line the lane shows (a dot: the line has points of yours), and its scale
  const tabs = el('div', 'tabs');
  for (const [k, l] of Object.keys(LANES).length > 1 ? Object.entries(LANES) : []) {
    const has = lanePoints(k).some((p) => p.mine);
    const b = el('button', `tab${k === key ? ' on' : ''}${has ? ' has' : ''}`, l.cap);
    b.title = l.what;
    b.onclick = () => { S.lane = k; try { localStorage.setItem('tutti.lane', k); } catch (_) { /* private mode */ } drawLane(); };
    tabs.append(b);
  }
  const corner = tabs.children.length ? [tabs] : [el('span', 'cap', L.cap)];
  const guides = isLevel ? dynamics().filter(([name]) => name.length <= 2).map(([name, v]) => [v, name]) : L.guides;
  for (const [v, name] of guides) { // the lines a curve is read against (pp to ff)
    mk('line', { class: `guide${L.rest === v ? ' rest' : ''}`, x1: 0, x2: G.W, y1: ly(v), y2: ly(v) });
    const g = el('span', 'g', name); g.style.top = `${ly(v)}px`; corner.push(g);
  }
  mk('line', { class: 'floor', x1: 0, x2: G.W, y1: ly(0) + 0.5, y2: ly(0) + 0.5 });
  $('lanecorner').replaceChildren(...corner);
  if (!lv.length && L.rest !== null) {
    // no point yet: the player's own, everywhere
    mk('line', { class: 'curve own', x1: 0, x2: X(G.end), y1: ly(L.rest), y2: ly(L.rest) });
  }
  if (lv.length) {
    const pts = lv.map((p) => [X(p.at), ly(p.value)]);
    pts.push([X(G.end), pts[pts.length - 1][1]]);
    if (pts[0][0] > 0) pts.unshift([0, pts[0][1]]);
    const line = pts.map((p) => p.join(',')).join(' ');
    mk('polygon', { class: 'area', points: `${line} ${X(G.end)},${ly(0)} 0,${ly(0)}` });
    mk('polyline', { class: 'curve', points: line });
    for (const p of lv) {
      const kind = p.mine ? 'mine' : p.from.kind === 'written' ? 'written' : 'soft';
      const c = mk('circle', { class: `pt ${kind}${p.hot ? ' hot' : ''}`, cx: X(p.at), cy: ly(p.value), r: p.mine ? 5 : kind === 'written' ? 3 : 2 });
      const t = document.createElementNS('http://www.w3.org/2000/svg', 'title');
      const where = barAt(p.at);
      const name = L.cap.toLowerCase();
      t.textContent = p.mine
        ? `your point: ${name} ${valueText(p.value)}${where ? ` at bar ${where.bar}, ${where.beat} in` : ''}\ndrag to move it${p.inline ? ' (it is set on its note: up and down only)' : ''}, right-click to take it away`
        : `${name} ${valueText(p.value)}: ${provText(p.from)}`;
      c.append(t);
    }
  }
  const kids = [svg];
  if (hot) {
    const r = el('div', 'readout', valueText(hot.value));
    r.style.left = `${X(hot.at)}px`; r.style.top = `${Math.max(28, ly(hot.value))}px`;
    kids.push(r);
  }
  const ns = isLevel ? notes() : [];
  let hair = null;
  ns.forEach((n) => {
    const x = X(qf(n.wpos));
    const dyn = (n.marks || []).find((m) => m.startsWith('dyn:'));
    const hp = (n.marks || []).find((m) => m.startsWith('hairpin:'));
    if (hair && (dyn || hp)) {
      const [x0, sign] = hair, x1 = x - 6, y = 13;
      if (x1 > x0 + 6) {
        if (sign === '<') mk('path', { class: 'hair', d: `M${x1},${y - 5} L${x0},${y} L${x1},${y + 5}` });
        else mk('path', { class: 'hair', d: `M${x0},${y - 5} L${x1},${y} L${x0},${y + 5}` });
      }
      hair = null;
    }
    if (hp && hp !== 'hairpin:end') hair = [x + (dyn ? 26 : 2), hp.slice(8)];
    if (dyn) { const d = el('div', 'dyn', dyn.slice(4)); d.style.left = `${x + 2}px`; kids.push(d); }
  });
  if (hair) {
    const [x0, sign] = hair, x1 = X(G.end) - 6, y = 13;
    if (sign === '<') mk('path', { class: 'hair', d: `M${x1},${y - 5} L${x0},${y} L${x1},${y + 5}` });
    else mk('path', { class: 'hair', d: `M${x0},${y - 5} L${x1},${y} L${x0},${y + 5}` });
  }
  box.replaceChildren(...kids);
}

// a point of yours taken away: back to the written dynamics and the style there (the level),
// or to the line through the points left
function removeLevel(p) {
  const key = lane();
  if (p.inline) {
    const n = notes().find((x) => Math.abs(qf(x.wpos) - p.at) < 1e-6);
    return n ? edit({ op: 'set', at: [n.wpos], key, value: null }) : false;
  }
  const here = barAt(p.at);
  return here ? edit({ op: key === 'level' ? 'level' : 'point', key, ...here, value: null }) : false;
}
async function commitLevel(old, cur) {
  const key = lane();
  let ok = false;
  if (old && old.inline) {
    const n = notes().find((x) => Math.abs(qf(x.wpos) - old.at) < 1e-6);
    if (n) ok = await edit({ op: 'set', at: [n.wpos], key, value: cur.value });
  } else {
    const here = barAt(cur.at);
    if (!here) toast('Past the last bar: add a bar first ("+ bar" in the ruler).');
    else {
      const op = { op: key === 'level' ? 'level' : 'point', key, ...here, value: cur.value };
      const was = old ? barAt(old.at) : null;
      if (was && (was.bar !== here.bar || was.beat !== here.beat)) op.from = was;
      ok = await edit(op);
    }
  }
  if (!ok) drawLane();
}
function onLaneDown(e) {
  if (e.button === 1 || !S.view) return;
  if (locked()) { toast(`This part has ${S.view.locked}: edit it in the score text.`); return; }
  const box = $('lane').getBoundingClientRect();
  const at = (ev) => ({ x: ev.clientX - box.left, y: ev.clientY - box.top });
  const pts = lanePoints();
  const p0 = at(e);
  // the point of yours under the pointer
  let k = -1, best = 10;
  pts.forEach((p, i) => { if (!p.mine) return; const d = Math.hypot(X(p.at) - p0.x, laneY(p.value) - p0.y); if (d < best) { best = d; k = i; } });
  const old = k >= 0 ? pts[k] : null;
  if (e.button === 2 || (old && e.detail >= 2)) { if (old) removeLevel(old); return; }
  if (!old && p0.y < LANE.top - 12) return; // the written marks' strip
  const place = (x) => Math.max(0, Math.min(G.end, snapNear(x / S.pxq)));
  const value = (ev, y) => {
    const v = laneV(y);
    const d = ev.ctrlKey || ev.metaKey ? nearStop(v) : null;
    return d !== null ? d : Math.round(v * 100) / 100;
  };
  const free = !old || !old.inline;
  const q0 = old ? old.at : place(p0.x);
  let cur = { at: q0, value: old ? old.value : value(e, p0.y) };
  let moved = !old;
  const rest = pts.filter((_, i) => i !== k);
  const show = () => drawLane(previewPoints(rest, cur), cur);
  show();
  drag(e, (ev) => {
    const p = at(ev);
    if (Math.hypot(p.x - p0.x, p.y - p0.y) > 3) moved = true;
    if (!moved) return;
    cur = { at: free && !ev.shiftKey ? place(p.x) : q0, value: value(ev, p.y) };
    show();
  }, () => {
    if (!moved || (old && Math.abs(cur.at - old.at) < 1e-9 && Math.abs(cur.value - old.value) < 1e-9)) { drawLane(); return; }
    commitLevel(old, cur);
  });
}

function centre() {
  const ns = notes();
  const roll = $('roll');
  const mid = ns.length ? ns.reduce((a, n) => a + n.midi, 0) / ns.length : (G.lo + G.hi) / 2;
  roll.scrollTop = Math.max(0, Y(mid) - (roll.clientHeight - 46 - LANE.H) / 2);
  roll.scrollLeft = 0;
}

// ---------- the inspector ----------
function provText(from) {
  if (!from) return '';
  if (from.kind === 'written') return `written: ${from.mark}`;
  if (from.kind === 'default') return `the style ${from.style}'s rule "${from.rule}"${from.read ? `, reading ${from.read}` : ''}`;
  if (from.kind === 'edit') return 'yours, set on this note';
  if (from.kind === 'planned') return `the ${from.planner} planner (${from.rule}): ${from.why}`;
  return '';
}
const PROV = { written: 'written', default: 'style', edit: 'yours', planned: 'player' };

function section(name, n, body, open) {
  const d = el('details', 'sect');
  d.open = S.open[name] !== undefined ? S.open[name] : open;
  d.addEventListener('toggle', () => { S.open[name] = d.open; });
  const s = el('summary', '', name);
  if (n) s.append(el('span', 'n', n));
  const b = el('div', 'body');
  b.append(...body);
  d.append(s, b);
  return d;
}

function drawInspector() {
  const box = $('inspector');
  const keep = box.scrollTop;
  const sel = [...S.sel].sort((a, b) => a - b).map((i) => notes()[i]).filter(Boolean);
  box.replaceChildren(...(sel.length ? noteInspector(sel) : takeInspector()));
  box.scrollTop = keep;
}

function markValue(n, key) {
  const m = (n.marks || []).find((x) => x.startsWith(`${key}:`));
  return m ? m.slice(key.length + 1) : undefined;
}
function fieldOf(n, key) {
  if (key === 'dyn' || key === 'hairpin') {
    const v = markValue(n, key);
    return v === undefined ? null : { value: v, from: { kind: 'written', mark: key === 'dyn' ? `\\${v}` : `the hairpin ${v}` } };
  }
  return n.fields[key] || null;
}

function noteInspector(sel) {
  const out = [];
  const one = sel.length === 1 ? sel[0] : null;
  const idx = [...S.sel].sort((a, b) => a - b);
  const at = sel.map((n) => n.wpos);
  const head = el('div', 'insp-head');
  const h = el('h2');
  if (one) {
    h.append(pitches(one).map(pitchName).join(' + '), el('small', '', `bar ${one.wbar} · beat ${frac(qf(one.wbeat) + 1)} · ${lenName(qf(one.beats))}`));
  } else {
    const bars = [sel[0].wbar, sel[sel.length - 1].wbar];
    h.append(`${sel.length} notes`, el('small', '', bars[0] === bars[1] ? `bar ${bars[0]}` : `bars ${bars[0]}–${bars[1]}`));
  }
  head.append(h);
  const sub = el('div', 'sub');
  if (one) {
    const t = S.view.times_s[idx[0]];
    const place = takePlaces() && takePlaces().get(idx[0]);
    sub.textContent = (t ? `plays ${t[0].toFixed(2)}–${t[1].toFixed(2)} s` : '') + (place ? ` · the take: ${place.name} string, finger ${place.finger}, position ${place.position}` : '');
  } else sub.textContent = 'A value set here goes to every selected note.';
  head.append(sub);
  const terms = new Map(S.view.instrument.terms.map((t) => [t.key, t]));
  const played = new Set(S.view.lowered_marks || []);
  const marks = el('div', 'marks');
  for (const m of MARKS) {
    const on = sel.every((n) => (n.marks || []).includes(m));
    const heard = played.has(m);
    const c = el('button', `chip${on ? ' on' : ''}${heard ? '' : ' unheard'}`, m);
    c.title = `${on ? 'Take off' : 'Put on'} the ${m} mark, written into the score${heard ? '' : ' (kept and printed; no take plays it yet)'}`;
    c.disabled = locked();
    c.onclick = () => edit({ op: 'mark', at, mark: m, on: !on });
    marks.append(c);
  }
  head.append(marks);
  // the ways of playing, a click each: the stroke, the bow's place, and what goes with either
  for (const [label, key, words] of PALETTE) {
    const t = terms.get(key);
    if (!t || t.status === 'not_built') continue;
    const can = t.values || t.words || [];
    const row = el('div', 'marks pal');
    row.append(el('span', 'pal-l', label));
    for (const [w, name, tip] of words) {
      if (!can.includes(w)) continue;
      const fs = sel.map((n) => fieldOf(n, key));
      const on = fs.every((f) => f && f.value === w);
      const mine = on && fs.every((f) => f.from.kind === 'edit');
      const c = el('button', `chip${on ? ' on' : ''}${t.lowered ? '' : ' unheard'}`, name);
      c.title = `${tip}${on && !mine ? '\n(here from the score\'s marks or the style)' : ''}${t.lowered ? '' : '\nno take plays it yet'}`;
      c.disabled = locked();
      c.onclick = () => edit({ op: 'set', at, key, value: mine ? null : w });
      row.append(c);
    }
    if (row.children.length > 1) head.append(row);
  }
  const sc = stringChoice(sel, at, idx, terms.get('string'));
  if (sc) head.append(sc);
  const vs = noteShape(sel, at, terms.get('vib_shape'), SHAPES[0]);
  if (vs) head.append(vs);
  out.push(head);
  // what else the player does inside the note: the vibrato's rate, the bow's place and
  // pressure, a tremolo's rate
  const inside = SHAPES.slice(1).map((c) => noteShape(sel, at, terms.get(c.key), c)).filter(Boolean);
  if (inside.length) {
    const set = SHAPES.slice(1).filter((c) => sel.some((n) => fieldOf(n, c.key))).length;
    out.push(section('Inside the note', set ? `${set} set` : '', inside, set > 0));
  }

  const used = new Set();
  const groups = GROUPS.map(([name, keys, open]) => [name, keys.filter((k) => terms.has(k)), open]);
  const rest = [...terms.keys()].filter((k) => !GROUPS.some(([, keys]) => keys.includes(k)));
  if (rest.length) groups.push(['Other', rest, false]);
  for (const [name, keys, open] of groups) {
    if (!keys.length) continue;
    const built = keys.filter((k) => terms.get(k).status !== 'not_built');
    const not = keys.filter((k) => terms.get(k).status === 'not_built');
    const body = built.map((k) => { used.add(k); return termRow(terms.get(k), sel, at); });
    if (not.length) {
      const off = el('div', 'term off');
      off.append(el('span', 'fallback', `Not built on the ${S.view.instrument.name}: ${not.join(', ')}`));
      off.title = not.map((k) => { const t = terms.get(k); return `${k}: ${t.meaning}${t.fallback ? ` (falls back to: ${typeof t.fallback === 'string' ? t.fallback : JSON.stringify(t.fallback)})` : ''}`; }).join('\n');
      body.push(off);
    }
    const set = built.filter((k) => sel.some((n) => fieldOf(n, k))).length;
    out.push(section(name, set ? `${set} set` : '', body, open));
  }
  const tail = el('div');
  tail.style.padding = '12px 14px';
  const del = el('button', 'btn', sel.length > 1 ? 'Delete the notes' : 'Delete the note');
  del.disabled = locked();
  del.onclick = () => edit({ op: 'delete', at }, () => []);
  tail.append(del);
  out.push(tail);
  return out;
}

// ---------- a note's string: every string that reaches it ----------
// The player chooses unless the note names one (`string`, a pin the take follows). A string is
// offered up to two octaves above its open pitch (design: about the fingerboard's length; the
// top string as far as the instrument goes).
const STRING_REACH = 24;
function stringChoice(sel, at, idx, t) {
  if (!t || t.status === 'not_built' || sel.some((n) => n.chord && n.chord.length > 1)) return null;
  const strings = S.view.instrument.strings;
  const top = strings.length - 1;
  const can = strings.map(([, open], k) => sel.every((n) => n.midi >= open && (k === top || n.midi - open <= STRING_REACH)));
  if (can.filter(Boolean).length < 2) return null;
  const fs = sel.map((n) => fieldOf(n, 'string'));
  const names = new Set(fs.map((f) => (f ? String(f.value).toUpperCase() : null)));
  const pinned = names.size === 1 ? [...names][0] : undefined;
  const took = takePlaces() ? new Set(idx.map((i) => (takePlaces().get(i) || {}).string)) : new Set();
  const row = el('div', 'marks pal');
  row.append(el('span', 'pal-l', 'string'));
  const own = el('button', `chip${pinned === null ? ' on' : ''}`, 'the player\'s');
  own.title = 'The player chooses the string (an open string where the pitch is one)';
  own.disabled = locked();
  own.onclick = () => edit({ op: 'set', at, key: 'string', value: null });
  row.append(own);
  strings.forEach(([name, open], k) => {
    if (!can[k]) return;
    const isOpen = sel.every((n) => n.midi === open);
    const on = pinned === String(name).toUpperCase();
    const played = pinned === null && took.size === 1 && took.has(k);
    const c = el('button', `chip str${on ? ' on' : ''}${played ? ' took' : ''}`, isOpen ? `${name} · open` : name);
    c.style.setProperty('--sc', `var(--s${k % 5})`);
    const up = sel.length === 1 ? sel[0].midi - open : null;
    c.title = (isOpen ? `The open ${name} string: no finger on it, so no vibrato`
      : `On the ${name} string${up != null ? `, stopped ${up} semitone${up === 1 ? '' : 's'} above the open string` : ''}`)
      + (played ? '\nthe take played it here' : '') + (t.lowered ? '' : '\nno take plays it yet');
    c.disabled = locked();
    c.onclick = () => edit({ op: 'set', at, key: 'string', value: on ? null : name });
    row.append(c);
  });
  return row;
}

// ---------- what a note shapes inside itself ----------
// A shape term (`vib_shape`, `vib_rate_shape`, `bow_place_shape`, `bow_press_shape`,
// `trem_rate_shape`): SHARE:X points (the share of the note, X in the term's range), straight
// between, held to the note's ends. The player follows it as its own input. `own`: the X a note
// without the term plays; `base`: where the graph's filled area stands; `needs`: what the note
// must have for the shape to be heard (a finger that can vibrate, a bow on the string, a bowed
// tremolo).
const VIB = { W: 286, H: 78, l: 6, r: 6, t: 8, b: 8 };
const SHAPES = [
  { key: 'vib_shape', label: 'vibrato', lo: 0, hi: 2, own: 1, base: 0, needs: 'finger', ownName: 'the player\'s', loName: 'still',
    presets: [
      [null, 'the player\'s', 'As the player vibrates it (no shape)'],
      ['0:0', 'still', 'No vibrato through the note'],
      ['0.3:0 0.7:1', 'still → vibrato', 'Starts still, then the vibrato grows in'],
      ['0.3:1 0.7:0', 'vibrato → still', 'Starts with vibrato, which dies to a still note'],
      ['0:1.5', 'wide', 'One and a half times the player\'s swing'],
    ] },
  { key: 'vib_rate_shape', label: 'vibrato rate', lo: 0.75, hi: 1.35, own: 1, base: 1, needs: 'finger', ownName: 'the note\'s rate', loName: 'slower', hiName: 'faster',
    presets: [
      [null, 'the player\'s', 'The vibrato at the note\'s own rate (no shape)'],
      ['0:0.8 1:1.2', 'quickening', 'The vibrato starts slow and quickens through the note'],
      ['0:1.2 1:0.8', 'slowing', 'The vibrato starts fast and slows through the note'],
    ] },
  { key: 'bow_place_shape', label: 'bow place', lo: -1, hi: 1, own: 0, base: 0, needs: 'bow', ownName: 'the note\'s place', loName: 'sul pont.', hiName: 'sul tasto',
    presets: [
      [null, 'the note\'s', 'The bow stays where the note has it (no shape)'],
      ['0:0 1:-1', '→ bridge', 'Drawn from the note\'s place to sul ponticello'],
      ['0:-1 1:0', 'bridge →', 'From sul ponticello back to the note\'s place'],
      ['0:0 1:1', '→ fingerboard', 'Drawn from the note\'s place to sul tasto'],
      ['0:1 1:0', 'fingerboard →', 'From sul tasto back to the note\'s place'],
    ] },
  { key: 'bow_press_shape', label: 'bow pressure', lo: -1, hi: 1, own: 0, base: 0, needs: 'bow', ownName: 'the note\'s', loName: 'flautando', hiName: 'pressed',
    presets: [
      [null, 'the note\'s', 'The bow\'s force and speed as the note has them (no shape)'],
      ['0:0 1:-1', 'lightening', 'Toward flautando: a lighter, faster bow'],
      ['0:-1 1:0', 'from light', 'From flautando to the note\'s own'],
      ['0:0 1:1', 'pressing', 'Toward a heavier, slower bow (the flautando\'s mirror)'],
    ] },
  { key: 'trem_rate_shape', label: 'tremolo rate', lo: 0.3, hi: 1.1, own: 1, base: 1, needs: 'trem', ownName: 'the note\'s rate', loName: 'slower',
    presets: [
      [null, 'the player\'s', 'The tremolo at its own rate (no shape)'],
      ['0:0.4 1:1.1', 'quickening', 'The strokes start slow and quicken to the player\'s fastest'],
      ['0:1.1 1:0.4', 'slowing', 'The strokes start at the player\'s fastest and slow through the note'],
    ] },
];
const PLUCKED = ['pizz', 'lh_pizz', 'snap', 'battuto'];
function shapePoints(text) {
  if (!text) return [];
  return String(text).trim().split(/\s+/).map((w) => w.split(':').map(qf)).filter((p) => p.length === 2 && p.every(Number.isFinite));
}
function shapeText(pts) {
  const r = (x, k) => String(Math.round(x * k) / k);
  return pts.map(([u, x]) => `${r(u, 100)}:${r(x, 20)}`).join(' ');
}
function noteShape(sel, at, t, c) {
  if (!t || t.status === 'not_built') return null;
  const stroke = (n) => (fieldOf(n, 'stroke') || {}).value;
  const fits = {
    finger: (n) => !PLUCKED.includes(stroke(n)) && !fieldOf(n, 'harmonic') && !fieldOf(n, 'hgliss'),
    bow: (n) => !PLUCKED.includes(stroke(n)),
    trem: (n) => !PLUCKED.includes(stroke(n)) && !!fieldOf(n, 'trem'),
  }[c.needs];
  if (!sel.every(fits)) return null;
  const off = c.needs === 'finger' && S.view.knobs && S.view.knobs.player_vibrato === false;
  const texts = sel.map((n) => (fieldOf(n, c.key) || {}).value || null);
  const mixed = new Set(texts).size > 1;
  const box = el('div', 'vshape');
  const row = el('div', 'marks pal');
  row.append(el('span', 'pal-l', c.label));
  const send = (text) => edit({ op: 'set', at, key: c.key, value: text });
  for (const [text, name, tip] of c.presets) {
    const on = !mixed && texts[0] === text;
    const chip = el('button', `chip${on ? ' on' : ''}${t.lowered ? '' : ' unheard'}`, name);
    chip.title = `${tip}${t.lowered ? '' : '\nno take plays it yet'}`;
    chip.disabled = locked();
    chip.onclick = () => send(text);
    row.append(chip);
  }
  box.append(row);
  // the shape itself: the note from its start (left) to its end (right)
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', `0 0 ${VIB.W} ${VIB.H}`);
  svg.setAttribute('class', `graph${locked() ? ' locked' : ''}`);
  const X0 = (u) => VIB.l + u * (VIB.W - VIB.l - VIB.r);
  const Y0 = (x) => VIB.H - VIB.b - ((x - c.lo) / (c.hi - c.lo)) * (VIB.H - VIB.t - VIB.b);
  let pts = shapePoints(texts[0]);
  const draw = (hot = -1) => {
    const mk = (tag, attrs) => { const e = document.createElementNS(ns, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); svg.append(e); return e; };
    svg.replaceChildren();
    mk('line', { class: 'floor', x1: X0(0), x2: X0(1), y1: Y0(c.lo), y2: Y0(c.lo) });
    mk('line', { class: 'own', x1: X0(0), x2: X0(1), y1: Y0(c.own), y2: Y0(c.own) });
    const line = pts.length ? [[0, pts[0][1]], ...pts, [1, pts[pts.length - 1][1]]] : [[0, c.own], [1, c.own]];
    const path = line.map(([u, x]) => `${X0(u)},${Y0(x)}`).join(' ');
    mk('polygon', { class: 'area', points: `${path} ${X0(1)},${Y0(c.base)} ${X0(0)},${Y0(c.base)}` });
    mk('polyline', { class: `curve${pts.length ? '' : ' rest'}`, points: path });
    pts.forEach(([u, x], i) => mk('circle', { class: `pt${i === hot ? ' hot' : ''}`, cx: X0(u), cy: Y0(x), r: i === hot ? 5.5 : 4.5 }));
    const label = (text, x, y, anchor) => { const e = mk('text', { x, y, 'text-anchor': anchor }); e.textContent = text; };
    label(c.ownName, X0(1) - 2, Y0(c.own) - 3, 'end');
    if (c.loName) label(c.loName, X0(1) - 2, Y0(c.lo) - 3, 'end');
    if (c.hiName) label(c.hiName, X0(1) - 2, Y0(c.hi) + 9, 'end');
  };
  draw();
  svg.addEventListener('contextmenu', (e) => e.preventDefault());
  svg.addEventListener('pointerdown', (e) => {
    if (locked() || e.button === 1) return;
    e.preventDefault();
    const r = svg.getBoundingClientRect();
    const k = VIB.W / r.width;
    const pos = (ev) => [(ev.clientX - r.left) * k, (ev.clientY - r.top) * k];
    const share = (px) => Math.max(0, Math.min(1, Math.round(((px - VIB.l) / (VIB.W - VIB.l - VIB.r)) * 20) / 20));
    const depth = (py) => Math.max(c.lo, Math.min(c.hi, Math.round((c.lo + ((VIB.H - VIB.b - py) / (VIB.H - VIB.t - VIB.b)) * (c.hi - c.lo)) * 10) / 10));
    const [px, py] = pos(e);
    let i = pts.findIndex(([u, x]) => Math.hypot(X0(u) - px, Y0(x) - py) < 9);
    const commit = () => send(pts.length ? shapeText(pts) : null);
    if (e.button === 2 || (i >= 0 && e.detail >= 2)) { if (i >= 0) { pts.splice(i, 1); commit(); } return; }
    if (i < 0) {
      // a new point, kept in the note's order
      const p = [share(px), depth(py)];
      i = pts.findIndex(([u]) => u > p[0]);
      if (i < 0) i = pts.length;
      pts.splice(i, 0, p);
    }
    draw(i);
    drag(e, (ev) => {
      const [x, y] = pos(ev);
      // a point stays between its neighbours
      const lo = i > 0 ? pts[i - 1][0] : 0, hi = i + 1 < pts.length ? pts[i + 1][0] : 1;
      pts[i] = [Math.max(lo, Math.min(hi, share(x))), depth(y)];
      draw(i);
    }, commit);
  });
  box.append(svg);
  // a pitch the player takes on an open string has no finger on it to vibrate
  const strings = S.view.instrument.strings;
  const openOn = (n) => {
    if (n.chord && n.chord.length > 1) return null;
    const k = strings.findIndex(([, midi]) => midi === n.midi);
    const at = (fieldOf(n, 'string') || {}).value, finger = (fieldOf(n, 'finger') || {}).value;
    if (k < 0 || (at && String(at).toUpperCase() !== String(strings[k][0]).toUpperCase()) || (finger != null && Number(finger) !== 0)) return null;
    return k;
  };
  const open = c.needs === 'finger' ? sel.map(openOn).find((k) => k != null) : null;
  const hint = el('div', 'hint');
  hint.textContent = off ? 'The player\'s vibrato is off (the take\'s knobs): the shape is not heard.'
    : open != null ? `${pitchName(strings[open][1])} is the open ${strings[open][0]} string: played open there is no finger to vibrate it, so it sounds still.${open > 0 ? ` To vibrate it, choose another string above (${strings[open - 1][0]} is the nearest).` : ''}`
    : mixed ? 'The selected notes have different shapes: a change here goes to all of them.'
      : 'The note from its start to its end. Click to add a point, drag it, right-click to take it away.';
  box.append(hint);
  box.title = t.meaning;
  return box;
}

function termRow(t, sel, at) {
  const row = el('div', 'term');
  const line = el('div', 'line');
  const key = el('span', 'key', t.key);
  key.title = `${t.meaning}${t.unit ? ` (${t.unit})` : ''}${t.print ? `\nprinted as: ${t.print}` : ''}`;
  const fs = sel.map((n) => fieldOf(n, t.key));
  const vals = new Set(fs.map((f) => JSON.stringify(f ? f.value : null)));
  const mixed = vals.size > 1;
  const f = mixed ? null : fs[0];
  const value = f ? f.value : null;
  const mine = fs.some((x) => x && x.from.kind === 'edit') || ((t.key === 'dyn' || t.key === 'hairpin') && fs.some(Boolean));

  const send = (v) => {
    if (t.key === 'dyn') return edit({ op: 'dyn', at: at[0], dyn: v });
    if (t.key === 'hairpin') return edit({ op: 'hairpin', at: at[0], sign: v === 'end' ? '!' : v });
    return edit({ op: 'set', at, key: t.key, value: v });
  };
  const ctl = el('div', 'ctl');
  let input;
  if (t.kind === 'words') {
    input = el('select');
    const blank = el('option', '', mixed ? '(mixed)' : value === null ? '—' : '— (give it back)');
    blank.value = '';
    input.append(blank);
    const can = t.values || t.words;
    for (const w of t.words) {
      const o = el('option', '', can.includes(w) ? w : `${w} (not built)`);
      o.value = w; o.disabled = !can.includes(w);
      input.append(o);
    }
    if (value !== null && !t.words.includes(String(value))) { const o = el('option', '', String(value)); o.value = String(value); input.append(o); }
    input.value = value === null ? '' : String(value);
    input.onchange = () => send(input.value === '' ? null : input.value);
  } else {
    input = el('input');
    input.type = t.kind === 'number' ? 'number' : 'text';
    if (t.kind === 'number') {
      input.step = 'any';
      if (t.range) { input.min = t.range[0]; input.max = t.range[1]; }
      input.value = typeof value === 'number' ? String(Math.round(value * 1000) / 1000) : '';
    } else input.value = value === null ? '' : String(value);
    input.placeholder = mixed ? 'mixed' : '—';
    input.onchange = () => {
      const s = input.value.trim();
      if (s === '') return send(null);
      if (t.kind === 'number') { const x = Number(s); if (!Number.isFinite(x)) return toast(`${t.key}: a number`); return send(x); }
      return send(s);
    };
  }
  input.disabled = locked();
  input.setAttribute('aria-label', t.key);
  ctl.append(input);
  if (t.unit && t.kind === 'number') ctl.append(el('span', 'unit', t.unit.length > 9 ? '' : t.unit));
  if (mine && !locked()) {
    const x = el('button', 'clear', '×');
    x.title = 'Give it back (to the score\'s marks, the style and the player)';
    x.onclick = () => send(null);
    ctl.append(x);
  }
  line.append(key, ctl);
  if (f) {
    const p = el('span', `prov ${f.from.kind}`, PROV[f.from.kind] || f.from.kind);
    p.title = provText(f.from);
    line.append(p);
  } else if (!t.lowered) {
    const g = el('span', 'tag', 'not lowered yet');
    g.title = 'The score keeps this term and the planners read it, but the window\'s render does not carry it to the player yet: you won\'t hear it.';
    line.append(g);
  } else line.append(el('span', 'prov none', mixed ? 'mixed' : '—'));
  row.append(line);
  if (f && (f.from.kind === 'planned' || f.from.kind === 'default' || !t.lowered)) {
    const why = el('div', 'why');
    if (f.from.kind === 'planned') why.append(f.from.why);
    else if (f.from.kind === 'default') why.append(`the style's rule "${f.from.rule}"${f.from.read ? ` reading ${f.from.read}` : ''}`);
    if (!t.lowered && !(t.key === 'stroke' && value === 'legato' && f.from.kind === 'written')) {
      if (why.childNodes.length) why.append(' · ');
      const g = el('span', 'tag', 'not lowered yet'); g.title = 'The render does not carry this term to the player yet: you won\'t hear it.';
      why.append(g);
    }
    if (f.from.kind === 'planned' && f.from.alternative) why.append(` · next best: ${JSON.stringify(f.from.alternative.value)} (+${f.from.alternative.extra_cost.toFixed(2)})`);
    if (why.childNodes.length) row.append(why);
  }
  return row;
}

function kvRow(grid, label, control, title) {
  const l = el('label', '', label);
  if (title) l.title = title;
  grid.append(l, control);
}
function numInput(value, min, max, step, on) {
  const i = el('input'); i.type = 'number'; i.value = value; i.min = min; if (max !== null) i.max = max; i.step = step;
  i.onchange = () => { const x = Number(i.value); if (Number.isFinite(x)) on(x); };
  return i;
}
function choice(value, options, on) {
  const s = el('select');
  for (const o of options) { const e = el('option', '', o); e.value = o; s.append(e); }
  s.value = value;
  s.onchange = () => on(s.value);
  return s;
}
const knob = (k) => call('/api/knobs', { knobs: k });

function takeInspector() {
  const v = S.view, k = v.knobs, out = [];
  const head = el('div', 'insp-head');
  const h = el('h2'); h.append(v.title || 'Untitled');
  const ns = notes();
  const total = S.view.times_s.length ? S.view.times_s[S.view.times_s.length - 1][1] : 0;
  head.append(h, el('div', 'sub', `${v.instrument.name} · ${v.part.kind} · ${ns.length} note${ns.length === 1 ? '' : 's'} · ${total.toFixed(1)} s · ${v.timing}`));
  out.push(head);

  // the score
  const sg = el('div', 'kv');
  const tempo = v.part.tempo && v.part.tempo[0] ? v.part.tempo[0].value : 80;
  kvRow(sg, 'tempo', numInput(tempo, 20, 300, 1, (x) => edit({ op: 'tempo', bpm: Math.round(x) })), 'Quarters a minute');
  const bar0 = v.bars[0] ? v.bars[0].len_q : 4;
  const sig = /\\time\s+(\d+)\s*\/\s*(\d+)/.exec(v.text);
  const den = sig ? Number(sig[2]) : Number.isInteger(bar0) ? 4 : 8;
  const num = sig ? Number(sig[1]) : Math.round(bar0 * den / 4);
  const pair = el('div', 'pair');
  const tn = numInput(num, 1, 16, 1, () => edit({ op: 'time', num: Number(tn.value), den: Number(td.value) }));
  const td = choice(String(den), ['2', '4', '8', '16'], () => edit({ op: 'time', num: Number(tn.value), den: Number(td.value) }));
  pair.append(tn, '/', td);
  kvRow(sg, 'time', pair);
  kvRow(sg, 'bars', numInput(v.bars.length, 1, 999, 1, (x) => edit({ op: 'bars', count: Math.round(x) })), 'The part\'s length; at least its notes\'');
  for (const i of sg.querySelectorAll('input,select')) i.disabled = locked();
  out.push(section('Score', '', [sg], true));

  // the take
  const tg = el('div', 'kv');
  kvRow(tg, 'seed', numInput(k.seed, 0, null, 1, (x) => knob({ seed: Math.round(x) })), 'Another seed is another take of the same reading');
  const deg = (key, label, title) => {
    const p = el('div', 'pair');
    const r = el('input'); r.type = 'range'; r.min = 0; r.max = 2; r.step = 0.05; r.value = k[key];
    const n = el('span', 'mono', Number(k[key]).toFixed(2));
    r.oninput = () => { n.textContent = Number(r.value).toFixed(2); };
    r.onchange = () => knob({ [key]: Number(r.value) });
    p.append(r, n);
    kvRow(tg, label, p, title);
  };
  // a wind's take reads only the seed: its player draws its own variation
  if (v.instrument.family === 'strings') {
  deg('attack_degree', 'bow starts vary', 'How much each bow start differs from the player\'s rule: 0 every start by the rule, 1 the measured spread (attack_x, per note in the inspector)');
  deg('landing_degree', 'landings vary', 'How much each finger landing\'s time differs: 0 the player\'s 8 ms on every note, 1 the measured spread (landing_x)');
  const chk = (key, label, title) => {
    const c = el('input'); c.type = 'checkbox'; c.checked = k[key]; c.style.justifySelf = 'start'; c.style.accentColor = 'var(--accent)';
    c.onchange = () => knob({ [key]: c.checked });
    kvRow(tg, label, c, title);
  };
  chk('natural', 'the player\'s wander', 'The bow\'s wander and each note\'s intonation (the player\'s own variation)');
  chk('player_vibrato', 'the player\'s vibrato', 'The player\'s own vibrato');
  }
  const cost = el('div', 'hint');
  cost.style.marginTop = '8px';
  const todo = S.pieces.filter((p) => !p.cached);
  const ms = todo.reduce((a, p) => a + p.take_s, 0);
  cost.textContent = `${S.pieces.length} piece${S.pieces.length === 1 ? '' : 's'}: the part is cut only at rests of ${S.cut || 0.5} s or more where the sound has died away; where it rings into the next note the passage is played through. ${todo.length ? `${todo.length} to render: ${ms.toFixed(1)} s of sound, about ${fmtS(ms * S.cost)}` : 'All rendered'}. A change re-renders only the pieces it touches.`;
  out.push(section('Take', '', [tg, cost], true));

  // the planners
  const pg = el('div', 'kv');
  const c = v.choices;
  // a wind's only planner is the timing (the session's plan_timed)
  const bowed = v.instrument.family === 'strings';
  if (bowed) {
    kvRow(pg, 'fingering', choice(k.fingering, ['player', 'default', ...c.fingering], (x) => knob({ fingering: x })), 'Who chooses strings and fingers: the player at render, or a planner whose reasons show on each note');
    kvRow(pg, 'bowing', choice(k.bowing, ['player', 'plan'], (x) => knob({ bowing: x })));
    kvRow(pg, 'slides', choice(k.slides, ['style', 'all', 'none'], (x) => knob({ slides: x })));
    kvRow(pg, 'vibrato', choice(k.vibrato, ['player', ...c.vibrato], (x) => knob({ vibrato: x })));
  }
  kvRow(pg, 'timing', choice(k.timing, ['player', ...c.timing], (x) => knob({ timing: x })), 'player: the printed tempo, no rubato');
  kvRow(pg, 'timing noise', choice(k.timing_noise, ['style', 'white', 'none'], (x) => knob({ timing_noise: x })));
  const ph = el('div', 'hint');
  ph.style.marginTop = '8px';
  ph.append('A planner\'s choices show on each note with their reasons. ');
  const g = el('span', 'tag', 'not lowered yet');
  ph.append(g, bowed
    ? ' The timing, the bowing (its strokes and directions) and the gestures (bow starts, landings) reach the take. A planned fingering and a planned vibrato don\'t yet: the player decides those at the render.'
    : ' A wind\'s only planner is the timing: the player decides its keys, tongue and breath at the render.');
  out.push(section('Planners', '', [pg, ph], false));

  // the last take
  if (S.take) {
    const m = S.take.meta;
    const b = el('div', 'note-list');
    b.append(`${m.seconds.toFixed(1)} s`, m.computed ? ` · ${m.computed} of ${m.pieces} piece${m.pieces === 1 ? '' : 's'} computed in ${fmtS(m.cost_s)}` : (m.pieces === 1 ? ' · its one piece kept from before' : ` · all ${m.pieces} pieces kept from before`), ` · gain ${(20 * Math.log10(m.gain || 1)).toFixed(1)} dB to −20 LUFS`);
    if (m.unheard && m.unheard.length) {
      const u = el('div', 'finding');
      u.textContent = `In the score but not played yet: ${m.unheard.join('; ')}`;
      b.append(u);
    }
    if (m.skipped && m.skipped.length) {
      const u = el('div', 'finding');
      u.textContent = v.instrument.family === 'strings'
        ? `Not played: the player has no place for ${m.skipped.map(([, at]) => at).join(', ')} (no string reaches the note with what else is held).`
        : `Not played: the ${v.instrument.name} has no fingering for ${m.skipped.map(([, at]) => at).join(', ')} (outside its chart).`;
      b.append(u);
    }
    out.push(section('The last take', takeCurrent() ? 'current' : 'older than the score', [b], true));
  }
  const fl = v.part.findings || [];
  if (fl.length) out.push(section('Findings', String(fl.length), fl.map((x) => el('div', 'finding', `${x.address ? `${x.address}: ` : ''}${x.message}`)), true));

  const hint = el('div', 'hint');
  hint.style.padding = '12px 14px';
  hint.innerHTML = 'Pick a note to shape it. <kbd>D</kbd> draws, <kbd>V</kbd> selects; double-click the grid adds a note; drag in the ruler sets what a render computes; <kbd>Enter</kbd> renders, <kbd>Space</kbd> plays.';
  out.push(hint);
  return out;
}

// ---------- render range and cost ----------
function rangeWindow() {
  if (!S.range) return null;
  const ns = notes();
  let a = -1, z = -1;
  ns.forEach((n, i) => { const q = qf(n.wpos); if (q >= S.range[0] - 1e-9 && q < S.range[1] - 1e-9) { if (a < 0) a = i; z = i; } });
  return a < 0 ? null : [a, z + 1];
}
function setRange(r) {
  S.range = r; S.est = null;
  if (r && !rangeWindow()) { S.range = null; toast('No notes start in that range.'); }
  drawRuler(); drawSheet(); drawRender(); drawTop();
  if (S.range) estimate();
}
async function estimate() {
  const w = rangeWindow();
  if (!w) return;
  const rev = S.view.revision;
  try {
    const e = await api('GET', `/api/estimate?part=${encodeURIComponent(S.view.part.part)}&first=${w[0]}&last=${w[1]}`);
    if (S.view.revision !== rev || !S.range) return;
    S.est = e;
    drawRuler(); drawRender();
  } catch (e) { toast(e.message); }
}
const sameWindow = (a, b) => (!a && !b) || (a && b && a[0] === b[0] && a[1] === b[1]);
const takeCurrent = () => !!(S.take && S.view && S.take.revision === S.view.revision && S.take.part === S.view.part.part);
function takePlaces() { return takeCurrent() ? S.take.places : null; }
function todoMusic() {
  const ps = S.range ? (S.est ? S.est.pieces : null) : S.pieces;
  return ps ? ps.filter((p) => !p.cached).reduce((a, p) => a + p.take_s, 0) : null;
}

function drawRender() {
  const b = $('b-render'), j = S.job;
  const running = j && j.state === 'running';
  b.classList.toggle('busy', !!running);
  $('b-cancel').hidden = !running;
  const ts = $('takestate');
  if (running) {
    const p = j.progress;
    const whole = p.music_s * S.cost;
    const done = whole > 0 ? Math.max(0, Math.min(1, 1 - j.eta_s / whole)) : 0;
    $('render-label').textContent = j.kind === 'rehearse' ? 'Rehearsing' : 'Rendering';
    $('render-cost').textContent = j.eta_s > 0.5 ? `${fmtS(j.eta_s)} left` : '…';
    $('render-bar').style.width = `${Math.round(100 * done)}%`;
    ts.className = 'takestate';
    ts.textContent = `${j.kind === 'rehearse' ? 'take' : 'piece'} ${Math.min(p.done + 1, p.pieces)} of ${p.pieces}`;
    return;
  }
  $('render-bar').style.width = '0';
  const todo = todoMusic();
  const cur = takeCurrent() && sameWindow(S.take.window, rangeWindow());
  $('render-label').textContent = S.range ? 'Render range' : 'Render';
  $('render-cost').textContent = todo === null ? '' : todo > 0 ? `≈ ${fmtS(todo * S.cost)}` : cur ? '✓' : 'ready';
  b.classList.toggle('clean', todo === 0 && cur);
  b.title = todo > 0 ? `Compute ${todo.toFixed(1)} s of sound: about ${fmtS(todo * S.cost)} (Enter)` : 'Everything here is rendered: this only joins the kept pieces (Enter)';
  b.disabled = !notes().length;
  if (!S.take) { ts.className = 'takestate'; ts.textContent = notes().length ? 'no take yet' : 'no notes yet'; } else if (cur) { ts.className = 'takestate fresh'; ts.textContent = 'the take is current'; } else if (takeCurrent()) { ts.className = 'takestate'; ts.textContent = S.take.window ? 'the take is of a range' : 'the take is the whole part'; } else { ts.className = 'takestate stale'; ts.textContent = 'edited since the take'; }
  const u = S.take && takeCurrent() ? S.take.meta.unheard : [];
  const sk = S.take && takeCurrent() ? S.take.meta.skipped || [] : [];
  $('unheard').textContent = [u && u.length ? `not played yet: ${u.join('; ')}` : '', sk.length ? `the player left out ${sk.map(([, at]) => at).join(', ')}` : ''].filter(Boolean).join(' · ');
}

async function render(thenPlay) {
  if (S.job && S.job.state === 'running') return;
  if (!notes().length) return;
  stop();
  const w = rangeWindow();
  try {
    await api('POST', '/api/render', { part: S.view.part.part, notes: w });
    S.playAfter = thenPlay === undefined ? $('autoplay').checked : thenPlay;
    poll();
  } catch (e) { toast(e.message); }
}

async function poll() {
  if (S.polling) return;
  S.polling = true;
  try {
    for (;;) {
      S.job = await api('GET', '/api/job');
      drawRender(); drawRuler();
      if (S.job.state !== 'running') break;
      status(`${S.job.kind === 'rehearse' ? 'Rehearsing' : 'Rendering'}: ${S.job.progress.done_s.toFixed(1)} of ${S.job.progress.music_s.toFixed(1)} s of music done, ${fmtS(S.job.elapsed_s)} so far`);
      await new Promise((r) => setTimeout(r, 300));
    }
  } catch (e) { toast(e.message); } finally { S.polling = false; }
  const j = S.job;
  if (!j) return;
  if (j.state === 'done' && j.kind === 'rehearse') {
    // the score has the kept gestures now: the view first, then the passage as rehearsed
    await refresh().catch((e) => toast(e.message));
    await loadTake(j, S.playAfter);
    rehearsed(j.report);
    return;
  }
  if (j.state === 'done') {
    await loadTake(j, S.playAfter);
    status(j.take.computed ? `Rendered ${j.take.computed} piece${j.take.computed === 1 ? '' : 's'} in ${fmtS(j.take.cost_s)}.` : 'Joined from the kept pieces: nothing to compute.');
  } else if (j.state === 'error') { const what = j.kind === 'rehearse' ? 'rehearsal' : 'render'; toast(`The ${what} failed: ${j.error}`); status(`The ${what} failed.`); } else if (j.state === 'cancelled') status(j.kind === 'rehearse' ? 'Rehearsal cancelled.' : 'Render cancelled; the pieces already done are kept.');
  refresh().catch((e) => toast(e.message));
}

// ---------- the rehearsal: a passage's starts tried a few ways, the cleanest kept ----------
function rehearseWindow() {
  const w = rangeWindow();
  if (w) return w;
  const sel = [...S.sel].sort((a, b) => a - b);
  return sel.length ? [sel[0], sel[sel.length - 1] + 1] : null;
}
async function rehearse() {
  if (S.job && S.job.state === 'running') return;
  if (!notes().length) return;
  const w = rehearseWindow();
  const part = S.view.part.part;
  let e;
  try {
    e = await api('GET', `/api/rehearse/estimate?part=${encodeURIComponent(part)}${w ? `&first=${w[0]}&last=${w[1]}` : ''}`);
  } catch (err) { toast(err.message); return; }
  const what = w ? (S.range ? 'the range' : 'the selected notes') : 'the whole part';
  const p = el('p', '', `Each note of ${what} that starts from rest is tried with ${e.gestures} bow gestures beside the player's own (more or less weight on the string as the bow sets off, a quicker or slower bow), each in a take of its passage. The string's slips are read in every take, and a note keeps the gesture whose start was cleanest, written on it as start_x and attack_x: one undo step.`);
  const side = Math.max(1, Math.min(e.jobs, e.takes));
  const c = el('p', 'muted', `${e.pieces} piece${e.pieces === 1 ? '' : 's'}, up to ${e.takes} takes (${side} side by side): ${e.music_s.toFixed(0)} s of sound to compute. It is paid once: the kept gestures are part of the score, and every later render plays them in one take.`);
  dialog('Rehearse the starts', [p, c], [['Cancel'], ['Rehearse', async () => {
    stop();
    try {
      await api('POST', '/api/rehearse', { part, notes: w });
      S.playAfter = $('autoplay').checked;
      poll();
    } catch (err) { toast(err.message); return false; }
    return true;
  }, true]]);
}
function rehearsed(r) {
  if (!r) return;
  const med = (xs) => { const s = [...xs].sort((a, b) => a - b); const k = s.length >> 1; return s.length ? (s.length % 2 ? s[k] : (s[k - 1] + s[k]) / 2) : 0; };
  const kept = r.notes.filter((n) => n.chosen);
  const before = med(r.notes.map((n) => n.before.score)), after = med(r.notes.map((n) => (n.after || n.before).score));
  const line = `Rehearsed ${r.notes.length} start${r.notes.length === 1 ? '' : 's'} in ${fmtS(r.cost_s)}: ${kept.length} keep${kept.length === 1 ? 's' : ''} a gesture. The slipping before the note speaks (median): ${before.toFixed(0)} ms before, ${after.toFixed(0)} ms now.${kept.length ? ' Undo takes the gestures back.' : ''}`;
  status(line);
  const show = (s) => (s ? `${s.kind}${s.pre_ms === null ? '' : ` ${s.pre_ms.toFixed(0)} ms`}` : '-');
  const t = el('table', 'rtable');
  const head = el('tr');
  for (const h of ['note', 'before', 'now', 'gesture kept']) head.append(el('th', '', h));
  t.append(head);
  for (const n of r.notes) {
    const row = el('tr');
    const now = el('td', n.after && n.after.score < n.before.score ? 'better' : n.after && n.after.score > n.before.score ? 'worse' : '', show(n.after));
    row.append(el('td', 'mono', n.address), el('td', '', show(n.before)), now, el('td', '', n.chosen ? `start_x ${n.start_x}, attack_x ${n.attack_x}` : 'the player\'s own'));
    t.append(row);
  }
  const notes_ = [];
  if (r.pinned) notes_.push(`${r.pinned} left alone: their attack_x or start_x is pinned (give the field back on the note to rehearse it again).`);
  notes_.push('A start is a draw: the take with every kept gesture is played once more and measured (the "now" column), so a note can come out worse than its try promised. Undo, or give that note\'s start_x and attack_x back.');
  dialog('The rehearsal', [el('p', '', line), t, ...notes_.map((x) => el('p', 'muted', x))], [['Close', null, true]]);
}

// ---------- sound ----------
let ctx = null, master = null;
function audio() {
  if (!ctx) {
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    master = ctx.createGain();
    master.connect(ctx.destination);
  }
  if (ctx.state === 'suspended') ctx.resume();
  return ctx;
}
// The audition tone: a filtered sawtooth with a soft start. Only so the pitch is heard.
function tone(midis, dur = 0.32) {
  if (!$('audition').checked || S.playing) return;
  const c = audio(), t = c.currentTime;
  for (const m of midis) {
    const f = 440 * 2 ** ((m - 69) / 12);
    const o = c.createOscillator(); o.type = 'sawtooth'; o.frequency.value = f;
    const lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = Math.min(9000, f * 4.5); lp.Q.value = 0.5;
    const g = c.createGain();
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(0.085 / Math.sqrt(midis.length), t + 0.035);
    g.gain.setTargetAtTime(0, t + dur, 0.07);
    o.connect(lp).connect(g).connect(master);
    o.start(t); o.stop(t + dur + 0.6);
  }
}

function wavBuffer(bytes) {
  const dv = new DataView(bytes);
  let p = 12, fs = 48000, fmt = 3, ch = 1, bits = 32;
  while (p + 8 <= dv.byteLength) {
    const id = String.fromCharCode(dv.getUint8(p), dv.getUint8(p + 1), dv.getUint8(p + 2), dv.getUint8(p + 3));
    const size = dv.getUint32(p + 4, true);
    if (id === 'fmt ') { fmt = dv.getUint16(p + 8, true); ch = dv.getUint16(p + 10, true); fs = dv.getUint32(p + 12, true); bits = dv.getUint16(p + 22, true); }
    if (id === 'data') {
      if (fmt !== 3 || bits !== 32 || ch !== 1) throw new Error('the take is not a mono float WAV');
      const n = Math.floor(Math.min(size, dv.byteLength - p - 8) / 4);
      const buf = audio().createBuffer(1, n, fs);
      const out = buf.getChannelData(0);
      for (let i = 0; i < n; i++) out[i] = dv.getFloat32(p + 8 + 4 * i, true);
      return buf;
    }
    p += 8 + size + (size & 1);
  }
  throw new Error('the take has no sound');
}

async function loadTake(job, thenPlay) {
  try {
    const r = await fetch(`/api/take/${job.id}.wav`);
    if (!r.ok) throw new Error('that take is gone: render again');
    const buf = wavBuffer(await r.arrayBuffer());
    const meta = job.take;
    const take = { id: job.id, buf, meta, revision: job.revision, part: job.part, window: job.window, map: null, places: new Map(), spans: [] };
    if (S.view && S.view.revision === job.revision && S.view.part.part === job.part) {
      const ns = notes(), bp = [];
      for (const [i, t0, t1] of meta.notes) {
        const n = ns[i];
        if (!n) continue;
        bp.push([t0, qf(n.wpos)], [t1, qf(n.wpos) + qf(n.beats)]);
        take.spans.push([i, t0, t1]);
      }
      bp.sort((a, b) => a[0] - b[0]);
      let q = -Infinity;
      for (const b of bp) { q = Math.max(q, b[1]); b[1] = q; }
      take.map = bp;
      const names = S.view.instrument.strings.map((s) => s[0]);
      for (const [i, string, finger, position] of meta.places || []) take.places.set(i, { string, name: names[string] || String(string), finger, position });
    }
    S.take = take;
    draw();
    if (thenPlay) play();
  } catch (e) { toast(e.message); }
}

function interp(bp, x, a, b) {
  if (!bp.length) return 0;
  if (x <= bp[0][a]) return bp[0][b] - (bp[0][a] - x) * (a === 0 ? tempoQps() : 1 / tempoQps());
  for (let i = 1; i < bp.length; i++) {
    if (x <= bp[i][a]) {
      const d = bp[i][a] - bp[i - 1][a];
      return d > 0 ? bp[i - 1][b] + ((x - bp[i - 1][a]) / d) * (bp[i][b] - bp[i - 1][b]) : bp[i][b];
    }
  }
  const z = bp[bp.length - 1];
  return z[b] + (x - z[a]) * (a === 0 ? tempoQps() : 1 / tempoQps());
}
const tempoQps = () => ((S.view.part.tempo && S.view.part.tempo[0] ? S.view.part.tempo[0].value : 80) / 60);

function play() {
  if (S.playing) { stop(); return; }
  if (!S.take) { toast(notes().length ? 'No take yet: Render first (Enter).' : 'Place some notes, then Render.'); return; }
  if (!takeCurrent() && todoMusic() === 0 && !(S.job && S.job.state === 'running')) { render(true); return; }
  const c = audio(), t = S.take;
  let offset = 0;
  if (t.map && t.map.length) {
    const q0 = t.map[0][1], q1 = t.map[t.map.length - 1][1];
    if (S.cursorQ > q0 + 1e-6 && S.cursorQ < q1 - 1e-6) offset = Math.max(0, interp(t.map, S.cursorQ, 1, 0) - 0.06);
  }
  const src = c.createBufferSource();
  src.buffer = t.buf;
  const g = c.createGain();
  g.gain.setValueAtTime(0, c.currentTime); g.gain.linearRampToValueAtTime(1, c.currentTime + 0.012);
  src.connect(g).connect(master);
  src.start(0, offset);
  S.playing = { src, t0: c.currentTime - offset, lit: new Set() };
  src.onended = () => { if (S.playing && S.playing.src === src) stop(); };
  $('b-play').classList.add('on'); $('b-play').innerHTML = '&#9632;';
  requestAnimationFrame(frame);
}
function stop() {
  if (!S.playing) return;
  const p = S.playing;
  S.playing = null;
  try { p.src.onended = null; p.src.stop(); } catch { /* already stopped */ }
  $('b-play').classList.remove('on'); $('b-play').innerHTML = '&#9654;';
  const ph = $('playhead'); if (ph) ph.hidden = true;
  for (const d of document.querySelectorAll('.note.playing')) d.classList.remove('playing');
}
function frame() {
  if (!S.playing) return;
  const t = ctx.currentTime - S.playing.t0;
  $('clock').textContent = `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;
  const take = S.take, ph = $('playhead');
  if (take && take.map && takeCurrent() && ph) {
    const x = X(interp(take.map, t, 0, 1));
    ph.hidden = false; ph.style.left = `${x}px`;
    const lit = new Set();
    for (const [i, t0, t1] of take.spans) if (t >= t0 && t < t1) lit.add(i);
    for (const d of $('sheet').querySelectorAll('.note')) d.classList.toggle('playing', lit.has(Number(d.dataset.i)));
    if ($('follow').checked) {
      const roll = $('roll'), left = roll.scrollLeft, w = roll.clientWidth - 58;
      if (x < left + 20 || x > left + w - 60) roll.scrollLeft = Math.max(0, x - 120);
    }
  }
  requestAnimationFrame(frame);
}

// ---------- the grid's gestures ----------
function sheetPoint(e) {
  const r = $('sheet').getBoundingClientRect();
  const x = e.clientX - r.left, y = e.clientY - r.top;
  return { x, y, q: x / S.pxq, midi: G.hi - Math.floor(y / ROW) };
}
const snapDown = (q) => Math.floor(q / snapQ() + 1e-9) * snapQ();
const snapNear = (q) => Math.round(q / snapQ()) * snapQ();
function select(ids, add) {
  S.sel = add ? new Set([...S.sel, ...ids]) : new Set(ids);
  for (const d of $('sheet').querySelectorAll('.note')) d.classList.toggle('sel', S.sel.has(Number(d.dataset.i)));
  drawInspector(); drawTop();
}
function setCursor(q) {
  S.cursorQ = Math.max(0, Math.min(G.end, q));
  const a = $('cursor'), b = $('cursorline');
  if (a) a.style.left = `${X(S.cursorQ)}px`;
  if (b) b.style.left = `${X(S.cursorQ)}px`;
}
function drag(e, move, up) {
  const t = e.currentTarget;
  t.setPointerCapture(e.pointerId);
  const mv = (ev) => move(ev);
  const done = (ev) => {
    t.removeEventListener('pointermove', mv); t.removeEventListener('pointerup', done); t.removeEventListener('pointercancel', done);
    up(ev);
  };
  t.addEventListener('pointermove', mv); t.addEventListener('pointerup', done); t.addEventListener('pointercancel', done);
}
function ghostNote(q, midi, len) {
  const d = el('div', 'note ghost');
  d.style.left = `${X(q)}px`; d.style.top = `${Y(midi)}px`; d.style.width = `${Math.max(5, X(len) - 1)}px`;
  $('sheet').append(d);
  return d;
}

function addAt(q, midi, len) {
  if (q < 0 || q >= G.end - 1e-9) { toast('Past the last bar: add a bar first ("+ bar" in the ruler).'); return; }
  const dur = Math.min(len, G.end - q);
  edit({ op: 'add', at: frac(q), dur: frac(dur), midi }, byPlace([q]));
}

function onSheetDown(e) {
  if (e.button === 1) return;
  $('roll').focus({ preventScroll: true });
  const note = e.target.closest('.note');
  const p0 = sheetPoint(e);
  const ns = notes();
  if (note) {
    const i = Number(note.dataset.i), midi = Number(note.dataset.midi), n = ns[i];
    if (e.button === 2) {
      if (!locked()) edit(pitches(n).length > 1 ? { op: 'delete', at: n.wpos, midi } : { op: 'delete', at: [n.wpos] }, () => []);
      return;
    }
    if (e.shiftKey) { if (S.sel.has(i)) { S.sel.delete(i); select([...S.sel]); } else select([i], true); } else if (!S.sel.has(i)) select([i]);
    tone(pitches(n));
    if (locked()) return;
    if (e.target.classList.contains('grip')) {
      // resize
      const q0 = qf(n.wpos);
      let dur = qf(n.beats);
      const els = [...$('sheet').querySelectorAll(`.note[data-i="${i}"]`)];
      drag(e, (ev) => {
        const q = Math.max(q0 + snapQ(), snapNear(sheetPoint(ev).q));
        dur = Math.min(q, G.end) - q0;
        for (const d of els) d.style.width = `${Math.max(5, X(dur) - 1)}px`;
      }, () => { if (Math.abs(dur - qf(n.beats)) > 1e-9) edit({ op: 'resize', at: n.wpos, dur: frac(dur) }, byPlace([q0])); });
      return;
    }
    // move the selection
    const ids = [...S.sel];
    let dq = 0, ds = 0, ghosts = null;
    drag(e, (ev) => {
      const p = sheetPoint(ev);
      const ndq = snapNear(p.q - p0.q), nds = p.midi - p0.midi;
      if (!ghosts && (Math.abs(ev.clientX - e.clientX) > 3 || Math.abs(ev.clientY - e.clientY) > 3)) ghosts = [];
      if (!ghosts || (ndq === dq && nds === ds && ghosts.length)) return;
      if (nds !== ds) tone([midi + nds], 0.18);
      dq = ndq; ds = nds;
      for (const g of ghosts) g.remove();
      ghosts.length = 0;
      for (const k of ids) for (const m of pitches(ns[k])) ghosts.push(ghostNote(qf(ns[k].wpos) + dq, m + ds, qf(ns[k].beats)));
    }, () => {
      if (ghosts) for (const g of ghosts) g.remove();
      if (dq === 0 && ds === 0) return;
      const places = ids.map((k) => qf(ns[k].wpos) + dq);
      edit({ op: 'move', at: ids.map((k) => ns[k].wpos), dq: frac(dq), semitones: ds }, byPlace(places)).then((ok) => { if (!ok) draw(); });
    });
    return;
  }
  if (e.button === 2) return;
  if (S.tool === 'draw' && !locked()) {
    // a new note: drag right for a longer one
    const q0 = snapDown(p0.q), midi = p0.midi;
    if (q0 >= G.end - 1e-9) { toast('Past the last bar: add a bar first ("+ bar" in the ruler).'); return; }
    let len = noteLen();
    const g = ghostNote(q0, midi, len);
    tone([midi]);
    drag(e, (ev) => {
      const q = snapNear(sheetPoint(ev).q);
      len = Math.max(noteLen(), q - q0);
      g.style.width = `${Math.max(5, X(len) - 1)}px`;
    }, () => { g.remove(); addAt(q0, midi, len); });
    return;
  }
  // a marquee
  const box = el('div', 'marquee');
  let moved = false;
  drag(e, (ev) => {
    const p = sheetPoint(ev);
    if (!moved && Math.abs(p.x - p0.x) < 4 && Math.abs(p.y - p0.y) < 4) return;
    if (!moved) { moved = true; $('sheet').append(box); }
    const x0 = Math.min(p.x, p0.x), x1 = Math.max(p.x, p0.x), y0 = Math.min(p.y, p0.y), y1 = Math.max(p.y, p0.y);
    box.style.left = `${x0}px`; box.style.top = `${y0}px`; box.style.width = `${x1 - x0}px`; box.style.height = `${y1 - y0}px`;
    box._hit = ns.map((n, i) => [n, i]).filter(([n]) => {
      const a = X(qf(n.wpos)), b = a + X(qf(n.beats));
      return b > x0 && a < x1 && pitches(n).some((m) => Y(m) + ROW > y0 && Y(m) < y1);
    }).map(([, i]) => i);
    for (const d of $('sheet').querySelectorAll('.note')) d.classList.toggle('sel', box._hit.includes(Number(d.dataset.i)) || (e.shiftKey && S.sel.has(Number(d.dataset.i))));
  }, () => {
    box.remove();
    if (moved) select(box._hit || [], e.shiftKey);
    else { if (!e.shiftKey) select([]); setCursor(snapNear(p0.q)); }
  });
}

function onRulerDown(e) {
  if (e.button !== 0) return;
  const r = $('ruler').getBoundingClientRect();
  const qAt = (ev) => Math.max(0, Math.min(G.end, (ev.clientX - r.left) / S.pxq));
  const q0 = qAt(e);
  let moved = false;
  drag(e, (ev) => {
    if (!moved && Math.abs(ev.clientX - e.clientX) < 5) return;
    moved = true;
    const a = snapNear(Math.min(q0, qAt(ev))), b = snapNear(Math.max(q0, qAt(ev)));
    S.range = b > a ? [a, b] : null; S.est = null;
    drawRuler();
  }, () => {
    if (moved) setRange(S.range);
    else setCursor(snapNear(q0));
  });
}

// ---------- dialogs ----------
function dialog(title, body, buttons) {
  const d = $('dialog');
  const foot = el('div', 'dfoot');
  for (const [label, fn, primary] of buttons) {
    const b = el('button', `btn${primary ? ' primary' : ''}`, label);
    if (primary) b.style.minWidth = '0';
    b.onclick = async () => { if (!fn || (await fn()) !== false) d.close(); };
    foot.append(b);
  }
  const bd = el('div', 'dbody');
  bd.append(...body);
  d.replaceChildren(el('h3', '', title), bd, foot);
  d.showModal();
  return d;
}
function field(grid, label, input) { grid.append(el('label', '', label), input); return input; }
function textInput(value) { const i = el('input'); i.type = 'text'; i.value = value; return i; }
const slug = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'untitled';

function guardUnsaved() {
  return !S.view.modified || window.confirm('The score has changes that are not saved. Go on without saving?');
}
function newDialog() {
  if (!guardUnsaved()) return;
  const g = el('div', 'kv');
  const title = field(g, 'title', textInput('Untitled'));
  const inst = field(g, 'instrument', choice('violin', S.instruments.map((x) => x[1]), () => {}));
  const pair = el('div', 'pair');
  const num = numInput(4, 1, 16, 1, () => {}), den = choice('4', ['2', '4', '8', '16'], () => {});
  pair.append(num, '/', den);
  field(g, 'time', pair);
  const bpm = field(g, 'tempo', numInput(80, 20, 300, 1, () => {}));
  const bars = field(g, 'bars', numInput(8, 1, 999, 1, () => {}));
  const file = field(g, 'file', textInput(''));
  file.placeholder = 'data/scores/sketches/<title>.ly (empty: not saved yet)';
  dialog('A new score', [g], [['Cancel'], ['Create', async () => {
    const path = file.value.trim();
    const short = { violin: 'vn', viola: 'va', cello: 'vc', bass: 'cb' }[inst.value] || inst.value.slice(0, 3);
    stop();
    S.take = null; S.range = null;
    const ok = await call('/api/new', {
      part: short, title: title.value.trim() || 'Untitled', instrument: inst.value, num: Number(num.value), den: Number(den.value),
      bpm: Number(bpm.value), bars: Number(bars.value), ...(path ? { path } : {}),
    }, () => []);
    if (ok) centre();
    return ok;
  }, true]]);
}
async function openDialog() {
  if (!guardUnsaved()) return;
  let list = [];
  try { list = await api('GET', '/api/scores'); } catch (e) { toast(e.message); return; }
  const items = list.map((p) => {
    const b = el('button', 'file', p.replace(/^data\/scores\//, ''));
    b.onclick = async () => {
      try {
        const st = await api('POST', '/api/open', { path: p });
        stop();
        S.take = null; S.range = null;
        setState(st, () => []);
        centre();
        $('dialog').close();
      } catch (e) { toast(e.message); }
    };
    return b;
  });
  dialog('Open a score (data/scores/)', items.length ? items : [el('div', 'hint', 'No scores yet.')], [['Cancel']]);
}
function save() {
  if (S.view.file) return call('/api/save', {}).then((ok) => { if (ok) toast('Saved.', true); });
  const g = el('div', 'kv');
  const file = field(g, 'file', textInput(`data/scores/sketches/${slug(S.view.title || 'untitled')}.ly`));
  dialog('Save the score', [g], [['Cancel'], ['Save', async () => {
    const ok = await call('/api/save', { path: file.value.trim() });
    if (ok) toast('Saved.', true);
    return ok;
  }, true]]);
  return null;
}
function keysDialog() {
  const k = el('div', 'keys');
  const rows = [
    ['V / D', 'the select tool / the draw tool'], ['1 … 6', 'the note length: whole to thirty-second'], ['.', 'dotted'],
    ['double-click', 'a note of that length (select tool)'], ['drag a note', 'move it in time and pitch; its right edge: its length'],
    ['right-click', 'delete the note'], ['↑ ↓', 'a semitone (Shift: an octave)'], ['← →', 'earlier / later by the snap'],
    ['Delete', 'delete the selected notes'], ['S / Shift+S', 'slur / unslur the selection'], ['Ctrl+A', 'select all'],
    ['drag in the ruler', 'the range a render computes'], ['R', 'the range from the selection'], ['Esc', 'drop the selection, then the range'],
    ['Enter', 'render'], ['Space', 'play / stop, from the cursor (click the ruler or the grid)'],
    ['Ctrl+Z / Ctrl+Y', 'undo / redo'], ['Ctrl+S', 'save'], ['Ctrl+wheel', 'zoom'],
  ];
  for (const [a, b] of rows) { const kk = el('span'); kk.append(el('kbd', '', a)); k.append(kk, el('span', '', b)); }
  dialog('Keys', [k], [['Close']]);
}

// ---------- wiring ----------
function setTool(t) {
  S.tool = t;
  for (const b of $('tools').children) b.classList.toggle('on', b.dataset.tool === t);
  $('sheet').classList.toggle('draw', t === 'draw' && !locked());
}
function setLen(l) {
  S.len = l;
  for (const b of $('lens').children) b.classList.toggle('on', Number(b.dataset.len) === l);
  if ($('snap').value === 'len') drawSheet();
}
function selAt() { return [...S.sel].sort((a, b) => a - b).map((i) => notes()[i]).filter(Boolean); }
function nudge(dq, ds) {
  const sel = selAt();
  if (!sel.length || locked()) return;
  const places = sel.map((n) => qf(n.wpos) + dq);
  if (ds) tone(pitches(sel[0]).map((m) => m + ds), 0.2);
  edit({ op: 'move', at: sel.map((n) => n.wpos), dq: frac(dq), semitones: ds }, byPlace(places));
}
function slur(on) {
  const sel = selAt();
  if (!sel.length) return;
  if (on && sel.length < 2) { toast('A slur joins two or more notes: select them first.'); return; }
  edit({ op: 'slur', at: sel.map((n) => n.wpos), on }, byPlace(sel.map((n) => qf(n.wpos))));
}
function rangeFromSelection() {
  const sel = selAt();
  if (!sel.length) return;
  setRange([Math.min(...sel.map((n) => qf(n.wpos))), Math.max(...sel.map((n) => qf(n.wpos) + qf(n.beats)))]);
}

function wire() {
  $('sheet').addEventListener('pointerdown', onSheetDown);
  $('sheet').addEventListener('contextmenu', (e) => e.preventDefault());
  $('sheet').addEventListener('dblclick', (e) => {
    if (e.target.closest('.note') || S.tool !== 'select' || locked()) return;
    const p = sheetPoint(e);
    tone([p.midi]);
    addAt(snapDown(p.q), p.midi, noteLen());
  });
  $('ruler').addEventListener('pointerdown', onRulerDown);
  $('ruler').addEventListener('dblclick', () => setRange(null));
  $('lane').addEventListener('pointerdown', onLaneDown);
  $('lane').addEventListener('contextmenu', (e) => e.preventDefault());
  $('gutter').addEventListener('pointerdown', (e) => { const k = e.target.closest('.key'); if (k) tone([Number(k.dataset.midi)], 0.5); });
  $('roll').addEventListener('wheel', (e) => {
    if (!e.ctrlKey) return;
    e.preventDefault();
    const z = $('zoom');
    z.value = Math.max(24, Math.min(240, S.pxq * (e.deltaY < 0 ? 1.15 : 1 / 1.15)));
    z.dispatchEvent(new Event('input'));
  }, { passive: false });

  for (const b of $('tools').children) b.onclick = () => setTool(b.dataset.tool);
  for (const b of $('lens').children) b.onclick = () => setLen(Number(b.dataset.len));
  $('b-dot').onclick = () => { S.dotted = !S.dotted; $('b-dot').classList.toggle('on', S.dotted); };
  $('snap').onchange = () => drawSheet();
  $('zoom').oninput = () => {
    const roll = $('roll'), q = roll.scrollLeft / S.pxq;
    S.pxq = Number($('zoom').value);
    geometry(); drawRuler(); drawSheet(); drawLane();
    roll.scrollLeft = q * S.pxq;
  };
  $('b-slur').onclick = () => slur(true);
  $('b-unslur').onclick = () => slur(false);
  $('b-range').onclick = rangeFromSelection;
  $('b-norange').onclick = () => setRange(null);
  $('b-rehearse').onclick = rehearse;
  $('b-undo').onclick = () => call('/api/undo', {});
  $('b-redo').onclick = () => call('/api/redo', {});
  $('b-save').onclick = save;
  $('b-new').onclick = newDialog;
  $('b-open').onclick = openDialog;
  $('b-keys').onclick = keysDialog;
  $('b-play').onclick = play;
  $('b-render').onclick = () => render();
  $('b-cancel').onclick = () => api('POST', '/api/cancel').catch((e) => toast(e.message));
  $('part').onchange = async () => {
    try { S.sel = new Set(); S.range = null; setState(await api('GET', `/api/state?part=${encodeURIComponent($('part').value)}`), () => []); centre(); } catch (e) { toast(e.message); }
  };
  $('b-text').onclick = () => { $('drawer').hidden = !$('drawer').hidden; $('text').value = S.view.text; };
  $('b-text-close').onclick = () => { $('drawer').hidden = true; };
  $('b-text-apply').onclick = async () => { if (await edit({ op: 'text', text: $('text').value }, () => [])) toast('The score is the text now.', true); };

  document.addEventListener('keydown', (e) => {
    const tag = e.target.tagName;
    if ($('dialog').open) return;
    const typing = tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT';
    const mod = e.ctrlKey || e.metaKey;
    if (mod && e.key.toLowerCase() === 's') { e.preventDefault(); save(); return; }
    if (typing) { if (e.key === 'Escape') e.target.blur(); return; }
    if (mod && e.key.toLowerCase() === 'z') { e.preventDefault(); call(e.shiftKey ? '/api/redo' : '/api/undo', {}); return; }
    if (mod && e.key.toLowerCase() === 'y') { e.preventDefault(); call('/api/redo', {}); return; }
    if (mod && e.key.toLowerCase() === 'a') { e.preventDefault(); select(notes().map((_, i) => i)); return; }
    if (mod) return;
    const lens = { 1: 4, 2: 2, 3: 1, 4: 0.5, 5: 0.25, 6: 0.125 };
    const k = e.key;
    if (lens[k]) setLen(lens[k]);
    else if (k === '.') $('b-dot').click();
    else if (k === 'v' || k === 'V') setTool('select');
    else if (k === 'd' || k === 'D') setTool('draw');
    else if (k === 's') slur(true);
    else if (k === 'S') slur(false);
    else if (k === 'r' || k === 'R') rangeFromSelection();
    else if (k === 'Delete' || k === 'Backspace') { const sel = selAt(); if (sel.length && !locked()) edit({ op: 'delete', at: sel.map((n) => n.wpos) }, () => []); } else if (k === 'ArrowUp') nudge(0, e.shiftKey ? 12 : 1);
    else if (k === 'ArrowDown') nudge(0, e.shiftKey ? -12 : -1);
    else if (k === 'ArrowLeft') nudge(-snapQ(), 0);
    else if (k === 'ArrowRight') nudge(snapQ(), 0);
    else if (k === 'Enter') render();
    else if (k === ' ') play();
    else if (k === 'Escape') { if (S.sel.size) select([]); else if (S.range) setRange(null); } else return;
    e.preventDefault();
  });
  window.addEventListener('beforeunload', (e) => { if (S.view && S.view.modified) { e.preventDefault(); e.returnValue = ''; } });
}

wire();
refresh().then(() => status('Ready.')).catch((e) => { status(`The session did not answer: ${e.message}`); toast(e.message); });
