/* Tutti "dials and levers" mockups: the pages' shared pieces (the frame, a dial, the phrase strip). */
(function (root) {
  'use strict';
  const D = root.Dials;
  const SVG = 'http://www.w3.org/2000/svg';

  function make(ns, tag, attrs, kids) {
    const e = ns ? document.createElementNS(ns, tag) : document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k === 'text') e.textContent = v;
      else if (k === 'html') e.innerHTML = v;
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? '' : v);
    }
    for (const c of kids) {
      if (c === null || c === undefined || c === false) continue;
      e.append(c.nodeType ? c : document.createTextNode(String(c)));
    }
    return e;
  }
  /** h('div', {class: 'x'}, child, ...) and its SVG twin. */
  const h = (tag, attrs, ...kids) => make(null, tag, attrs, kids.flat());
  const s = (tag, attrs, ...kids) => make(SVG, tag, attrs, kids.flat());

  const PAGES = [
    ['index.html', 'Overview'],
    ['1_note_anatomy.html', '1 · A note\'s anatomy'],
    ['2_tone_pad.html', '2 · The tone pad'],
    ['3_bow_lane.html', '3 · The bow lane'],
    ['4_phrase_intent.html', '4 · Intent on a phrase'],
  ];

  /** The top bar with the four mockups as tabs. */
  function frame(here) {
    const bar = h('nav', { class: 'topbar' },
      h('div', { class: 'brand', html: 'Tutti <span>· dials and levers</span>' }),
      PAGES.map(([href, label]) => h('a', { class: 'tab' + (href === here ? ' on' : ''), href, text: label })),
      h('div', { class: 'spacer' }),
      h('span', { class: 'mockbadge', text: 'mockup · nothing plays' }),
    );
    document.body.prepend(bar);
  }

  /**
   * A dial: a slider whose ticks are the names that sit at fixed values on it.
   * o: {label, lo, hi, step, value, fmt(v), ends: [left, right], ticks: [{v, label}], log, oninput(v)}
   * Returns {el, set(v), enable(bool)}.
   */
  function dial(o) {
    const toPos = (v) => (o.log ? Math.log(v / o.lo) / Math.log(o.hi / o.lo) : (v - o.lo) / (o.hi - o.lo));
    const fromPos = (u) => (o.log ? o.lo * Math.pow(o.hi / o.lo, u) : o.lo + u * (o.hi - o.lo));
    const val = h('span', { class: 'val' });
    const input = h('input', { type: 'range', min: 0, max: 1000, step: 1, 'aria-label': o.label });
    let lastPos = -1, lastLow = true, anyLow = false;
    const ticks = (o.ticks || []).slice().sort((a, b) => a.v - b.v).map((t) => {
      const u = toPos(t.v);
      // names close together go on two rows; names at the ends keep inside the card
      const low = u - lastPos < 0.24 && !lastLow;
      lastPos = u; lastLow = low; anyLow = anyLow || low;
      const cls = 'tick' + (low ? ' low' : '') + (u < 0.1 ? ' l' : u > 0.9 ? ' r' : '');
      const e = h('span', { class: cls, text: t.label, title: 'Set to ' + t.label, style: 'left:calc(8px + ' + u + ' * (100% - 16px))' });
      e.addEventListener('click', () => { set(t.v); o.oninput(t.v); });
      e._v = t.v;
      return e;
    });
    const el = h('div', { class: 'dial' },
      h('div', { class: 'head' }, h('b', { text: o.label }), val),
      h('div', { class: 'track' + (anyLow ? ' tall' : ticks.length ? '' : ' bare') }, input, ticks),
      o.ends ? h('div', { class: 'ends' }, h('span', { text: o.ends[0] }), h('span', { text: o.ends[1] })) : null,
    );
    function show(v) {
      val.textContent = o.fmt ? o.fmt(v) : v.toFixed(2);
      const tol = (o.tol || 0.012);
      ticks.forEach((t) => t.classList.toggle('at', Math.abs(toPos(t._v) - toPos(v)) < tol));
    }
    function set(v) {
      v = D.clamp(v, o.lo, o.hi);
      input.value = Math.round(toPos(v) * 1000);
      show(v);
    }
    input.addEventListener('input', () => {
      let v = fromPos(input.value / 1000);
      // settle on a name when the thumb is close to its tick
      for (const t of o.ticks || []) if (Math.abs(toPos(t.v) - toPos(v)) < 0.02) v = t.v;
      if (o.step) v = Math.round(v / o.step) * o.step;
      show(v);
      o.oninput(v);
    });
    set(o.value);
    return { el, set, enable: (on) => el.classList.toggle('off', !on) };
  }

  /** A segmented choice. opts: [[value, label]]. Returns {el, set(v), enable(bool)}. */
  function seg(opts, value, onchange) {
    const btns = opts.map(([v, label]) => {
      const b = h('button', { type: 'button', text: label });
      b.addEventListener('click', () => { set(v); onchange(v); });
      b._v = v;
      return b;
    });
    const el = h('div', { class: 'seg', role: 'group' }, btns);
    function set(v) { btns.forEach((b) => b.classList.toggle('on', b._v === v)); }
    set(value);
    return { el, set, enable: (on) => btns.forEach((b) => { b.disabled = !on; }) };
  }

  /**
   * The phrase as a strip of notes in time (a small piano roll), the name under each.
   * o: {notes, tempo, sel (index or a Set), onselect(i, event), labels: [{text, unfit}], width, pad}
   * Returns {svg, x(t)}: the time axis, to line other drawings up with it.
   */
  function strip(o) {
    const W = o.width || 1000;
    const padL = o.pad === undefined ? 12 : o.pad;
    const H = o.labels ? 118 : 86;
    const beats = o.notes.reduce((a, n) => a + n.beats, 0);
    const x = (b) => padL + (b / beats) * (W - 2 * padL);
    const lo = Math.min(...o.notes.map((n) => n.midi)) - 1;
    const hi = Math.max(...o.notes.map((n) => n.midi)) + 1;
    const y = (m) => 20 + ((hi - m) / (hi - lo)) * 46;
    const svg = s('svg', { class: 'strip', viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'The phrase' });
    for (let b = 0; b <= beats; b += 4) svg.append(s('line', { class: 'bar', x1: x(b), x2: x(b), y1: 4, y2: 74 }));
    const isSel = (i) => (o.sel instanceof Set ? o.sel.has(i) : o.sel === i);
    let b = 0;
    o.notes.forEach((n, i) => {
      const x0 = x(b), x1 = x(b + n.beats);
      const g = s('g', { class: 'n' + (isSel(i) ? ' sel' : '') + (o.sel instanceof Set && !isSel(i) ? ' dimmed' : ''), tabindex: 0 });
      g.append(s('rect', { class: 'body', x: x0 + 1.5, y: y(n.midi) - 5, width: Math.max(4, x1 - x0 - 3), height: 10, rx: 4 }));
      g.append(s('rect', { x: x0, y: 0, width: x1 - x0, height: H, fill: 'transparent' }));
      g.append(s('text', { x: x0 + 3, y: 84, text: D.noteName(n.midi) }));
      if (n.g.join === 'same' && i > 0) {
        const xa = x(b - o.notes[i - 1].beats / 2), xb = (x0 + x1) / 2;
        const ya = Math.min(y(o.notes[i - 1].midi), y(n.midi)) - 9;
        svg.append(s('path', { class: 'slur', d: 'M' + xa + ' ' + ya + ' Q' + (xa + xb) / 2 + ' ' + (ya - 9) + ' ' + xb + ' ' + ya }));
      }
      if (o.labels && o.labels[i]) {
        // under a narrow note: the short form, the contact on a second line
        const L = o.labels[i];
        const narrow = x1 - x0 < 62;
        const t = s('text', { class: 'lab' + (L.unfit ? ' unfit' : ''), x: x0 + 3, y: 99 });
        t.append(s('tspan', { x: x0 + 3, dy: 0, text: narrow ? L.short : L.stroke }));
        if (L.contact) t.append(s('tspan', { x: x0 + 3, dy: 11, text: narrow && L.contact.startsWith('~') ? '~' : L.contact }));
        g.append(s('title', { text: D.noteName(n.midi) + ': ' + L.text }));
        g.append(t);
      }
      const pick = (ev) => o.onselect && o.onselect(i, ev);
      g.addEventListener('click', pick);
      g.addEventListener('keydown', (ev) => { if (ev.key === 'Enter' || ev.key === ' ') pick(ev); });
      svg.append(g);
      b += n.beats;
    });
    return { svg, x: (beat) => x(beat), beats, W, H };
  }

  /** A short label for a note's gesture: the stroke, and the contact when it isn't ordinary. */
  function label(n) {
    const st = D.strokeName(n.g, n.vel);
    const co = D.contactName(n.g);
    const plain = { 'détaché with an accent': 'accent', 'legato with an accent': 'legato >', 'a lifted stroke (no name)': 'lifted', 'détaché with a gap (no name)': 'gap' };
    const SHORT = { detache: 'dét.', legato: 'leg.', accent: '>', staccato: 'stac.', martele: 'mart.', portato: 'port.', spiccato: 'spic.', ricochet: 'ric.', lifted: 'lift', separated: 'gap' };
    const stroke = (plain[st.name] || st.name).replace('toward ', '~ ');
    const short = (st.fitted ? '' : '~') + SHORT[st.key];
    const contact = co.key === 'ord' ? '' : co.fitted ? ({ ponticello: 'pont.', tasto: 'tasto', flautando: 'flaut.' })[co.key] : '~ place';
    return { text: st.name + (co.key === 'ord' ? '' : ', ' + co.name), stroke, short, contact, unfit: !st.fitted || !co.fitted };
  }

  /* The phrase's gestures are kept between the pages (one model, several views). */
  const KEY = 'tutti.dials.phrase.v1';
  function load() {
    const ph = D.phrase();
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (Array.isArray(saved) && saved.length === ph.length) saved.forEach((v, i) => { ph[i].vel = v.vel; ph[i].g = D.gesture(v.g); });
    } catch (e) { /* a private window: start fresh */ }
    return ph;
  }
  function save(ph) {
    try { localStorage.setItem(KEY, JSON.stringify(ph.map((n) => ({ vel: n.vel, g: n.g })))); } catch (e) { /* not kept */ }
  }
  function reset() {
    try { localStorage.removeItem(KEY); } catch (e) { /* nothing kept */ }
    return D.phrase();
  }

  const dynOf = (vel) => Object.entries(D.PROV.DYNAMICS).reduce((a, b) => (Math.abs(b[1] - vel) < Math.abs(a[1] - vel) ? b : a))[0];

  root.UI = { h, s, frame, dial, seg, strip, label, load, save, reset, dynOf };
})(window);
