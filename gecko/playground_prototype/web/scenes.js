/* R7b teaching scenes (ADR 0016). Draws a scene the subject pack computed: every value shown (positions,
   slopes, the prediction's answer and the text that shows it) comes from the scene, never from model-written code.
   The only arithmetic here is drawing: projecting points and scaling the pack's own vectors. */
(function(root) {
  'use strict';
  const C = {cyan: '#62d9e3', pink: '#ee7fb0', gold: '#f2c27c', ink: '#e9e7e1', dim: '#8b8e9c', line: '#262b39', bg: '#0b0d14'};
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const num = (x, d = 2) => (Math.round(x * 10 ** d) / 10 ** d).toFixed(d).replace(/^-(0\.0*)$/, '$1');
  const fin = x => typeof x === 'number' && Number.isFinite(x);
  const pair = p => Array.isArray(p) && p.length === 2 && p.every(fin);

  function valid(m) {
    if (!m || typeof m.title !== 'string' || !Array.isArray(m.beats) || m.beats.length !== 4
        || !m.beats.every(b => typeof b === 'string' && b) || typeof m.answer_text !== 'string') return false;
    if (m.kind === 'vector_sum')
      return pair(m.u) && pair(m.v) && pair(m.target) && fin(m.answer?.a) && fin(m.answer?.b)
        && fin(m.slider?.min) && fin(m.slider?.max) && fin(m.slider?.step) && m.slider.min < m.slider.max;
    if (m.kind === 'surface_slice') {
      const g = m.grid, s = m.slice;
      return g && Array.isArray(g.z) && g.z.length === 17 && g.z.every(r => Array.isArray(r) && r.length === 17 && r.every(fin))
        && fin(g.from) && fin(g.step) && s && [s.x, s.z, s.slope].every(a => Array.isArray(a) && a.length === 81 && a.every(fin))
        && pair(m.zrange) && fin(m.answer?.x) && fin(m.at);
    }
    return false;
  }

  // ------------------------------------------------------------ state, kept across re-renders of the page
  const states = new Map();
  function key(m) {  // the same scene keeps its place when the lesson page is drawn again
    let h = 0;
    for (const ch of m.kind + m.title + m.beats.join('|')) h = (h * 31 + ch.charCodeAt(0)) | 0;
    return 'scene-' + (h >>> 0).toString(36);
  }
  function stateFor(m) {
    const k = key(m);
    if (!states.has(k)) states.set(k, {model: m, beat: 0, done: false, ok: null, a: 1, b: 1, i: 64, yaw: -0.65, pitch: 0.42});
    const st = states.get(k); st.model = m; return [k, st];
  }

  // ------------------------------------------------------------ vector_sum
  const VO = [190, 238], VS = 62;
  const vp = p => [VO[0] + p[0] * VS, VO[1] - p[1] * VS];
  const add = (p, q) => [p[0] + q[0], p[1] + q[1]];
  const scale = (k, p) => [k * p[0], k * p[1]];
  function arrow(from, to, color, width = 3) {
    const a = vp(from), b = vp(to), dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy);
    if (L < 2) return '';
    const ux = dx / L, uy = dy / L, h = Math.min(13, L * 0.4), e = [b[0] - ux * h * 0.8, b[1] - uy * h * 0.8];
    const wing = s => [b[0] - ux * h + s * uy * h * 0.45, b[1] - uy * h - s * ux * h * 0.45];
    return `<line x1="${num(a[0], 1)}" y1="${num(a[1], 1)}" x2="${num(e[0], 1)}" y2="${num(e[1], 1)}" stroke="${color}" stroke-width="${width}" stroke-linecap="round"/>`
      + `<polygon points="${[b, wing(1), wing(-1)].map(p => num(p[0], 1) + ',' + num(p[1], 1)).join(' ')}" fill="${color}"/>`;
  }
  function vectorMiss(m, a, b) {  // how far a·u + b·v lands from the target, in the plane's units
    const w = add(scale(a, m.u), scale(b, m.v));
    return Math.hypot(w[0] - m.target[0], w[1] - m.target[1]);
  }
  function label(text, p, color, size = 19) {
    return `<text x="${num(p[0], 1)}" y="${num(p[1], 1)}" fill="${color}" font-size="${size}" font-weight="700" text-anchor="middle" class="scene-cm">${esc(text)}</text>`;
  }
  function vectorSVG(st) {
    const m = st.model, scaled = st.beat >= 1, a = scaled ? st.a : 1, b = scaled ? st.b : 1;
    let g = '';
    for (let x = -3; x <= 6; x++) g += `<line x1="${vp([x, 0])[0]}" y1="16" x2="${vp([x, 0])[0]}" y2="304" stroke="${x ? C.line : '#3a4052'}"/>`;
    for (let y = -1; y <= 4; y++) g += `<line x1="0" y1="${vp([0, y])[1]}" x2="600" y2="${vp([0, y])[1]}" stroke="${y ? C.line : '#3a4052'}"/>`;
    const au = scale(a, m.u), bv = scale(b, m.v), w = add(au, bv), o = [0, 0];
    if (st.beat === 3) {
      const t = vp(m.target);
      g += `<circle cx="${num(t[0], 1)}" cy="${num(t[1], 1)}" r="11" fill="none" stroke="${C.ink}" stroke-width="1.5" stroke-dasharray="3 4"/>`;
    }
    if (st.beat < 2) {
      g += arrow(o, au, C.cyan) + arrow(o, bv, C.pink);
      g += label(scaled ? 'au' : 'u', vp(add(au, [0.25, -0.3])), C.cyan) + label(scaled ? 'bv' : 'v', vp(add(bv, [-0.3, 0.15])), C.pink);
    } else {
      const corners = [o, au, w, bv].map(vp).map(p => num(p[0], 1) + ',' + num(p[1], 1)).join(' ');
      g += `<polygon points="${corners}" fill="rgba(98,217,227,0.06)" stroke="none"/>`;
      g += `<polyline points="${[o, bv, w].map(vp).map(p => num(p[0], 1) + ',' + num(p[1], 1)).join(' ')}" fill="none" stroke="${C.dim}" stroke-dasharray="5 6"/>`;
      g += arrow(o, au, C.cyan) + arrow(au, w, C.pink) + arrow(o, w, C.gold, 3.2) + label('w', vp(add(w, [0.1, 0.3])), C.gold, 21);
    }
    return `<svg viewBox="0 0 600 320" role="img" aria-label="Arrows u and v scaled by a and b and added to make w.">${g}</svg>`;
  }

  // ------------------------------------------------------------ surface_slice
  function project(x, y, z, yaw, pitch) {  // a turned, tilted view of the square −2..2, centred in 600×320
    const c = Math.cos(yaw), s = Math.sin(yaw), xr = x * c - y * s, yr = x * s + y * c;
    return [300 + 58 * xr, 165 - 58 * (z * Math.cos(pitch) * 0.62 + yr * Math.sin(pitch)), yr];
  }
  function surfaceSVG(st) {
    const m = st.model, [lo, hi] = m.zrange, mid = (lo + hi) / 2, k = 1.6 / Math.max(1e-9, (hi - lo) / 2);
    const zn = z => (z - mid) * k, P = (x, y, z) => project(x, y, zn(z), st.yaw, st.pitch);
    const at = i => m.grid.from + i * m.grid.step, pt = p => num(p[0], 1) + ' ' + num(p[1], 1);
    let d = '';
    for (let r = 0; r < 17; r++) {  // lines along x (fixed y) and along y (fixed x)
      d += 'M' + m.grid.z[r].map((z, c) => pt(P(at(c), at(r), z))).join('L');
      d += 'M' + m.grid.z.map((row, rr) => pt(P(at(r), at(rr), row[r]))).join('L');
    }
    let g = `<path d="${d}" fill="none" stroke="${C.cyan}" stroke-width="0.8" opacity="0.45"/>`;
    if (st.beat >= 1) {
      const y = m.at, Z = [lo - 0.2 * (hi - lo), hi + 0.2 * (hi - lo)];
      const quad = [P(-2.3, y, Z[0]), P(2.3, y, Z[0]), P(2.3, y, Z[1]), P(-2.3, y, Z[1])];
      g += `<polygon points="${quad.map(p => num(p[0], 1) + ',' + num(p[1], 1)).join(' ')}" fill="#c45a9a" fill-opacity="0.15" stroke="${C.pink}" stroke-opacity="0.5"/>`;
      g += `<path d="M${m.slice.x.map((x, i) => pt(P(x, y, m.slice.z[i]))).join('L')}" fill="none" stroke="${C.pink}" stroke-width="2.8" stroke-linecap="round"/>`;
    }
    if (st.beat >= 2) {
      const x = m.slice.x[st.i], z = m.slice.z[st.i], s = m.slice.slope[st.i], h = 0.6;
      const a = project(x - h, m.at, zn(z) - h * s * k, st.yaw, st.pitch), b = project(x + h, m.at, zn(z) + h * s * k, st.yaw, st.pitch), p = P(x, m.at, z);
      g += `<line x1="${num(a[0], 1)}" y1="${num(a[1], 1)}" x2="${num(b[0], 1)}" y2="${num(b[1], 1)}" stroke="${C.gold}" stroke-width="2.6" stroke-linecap="round"/>`;
      g += `<circle cx="${num(p[0], 1)}" cy="${num(p[1], 1)}" r="6" fill="${C.gold}" stroke="${C.bg}" stroke-width="2"/>`;
    }
    return `<svg viewBox="0 0 600 320" data-scene-drag role="img" aria-label="A surface you can turn by dragging${st.beat >= 1 ? `, sliced where y is ${num(m.at, 2)}` : ''}.">${g}</svg>`;
  }

  // ------------------------------------------------------------ the parts around the picture
  function tex(src) {
    try { if (root.katex) return root.katex.renderToString(src, {throwOnError: false}); } catch (e) { /* fall back to text */ }
    return `<span class="scene-cm">${esc(src)}</span>`;
  }
  function slider(id, name, min, max, step, value, color, text) {
    return `<label class="scene-sl" style="--scene-ac:${color}">${esc(name)} <input type="range" data-scene-input="${id}" min="${min}" max="${max}" step="${step}" value="${value}" aria-valuetext="${esc(text)}"></label>`;
  }
  function verdict(st) {  // the check: fixed words around the pack's own answer text, which the guard has read
    const m = st.model;
    if (m.kind === 'vector_sum') {
      const miss = vectorMiss(m, st.a, st.b), ok = miss < 0.15;
      return {ok, text: ok ? `Yes. ${m.answer_text}` : `Not quite: w lands ${num(miss)} from the target. ${m.answer_text}`};
    }
    const x = m.slice.x[st.i], ok = Math.abs(x - m.answer.x) <= 0.1;
    return {ok, text: ok ? `Yes. ${m.answer_text}` : `Not quite: at x = ${num(x)} the slope is ${num(m.slice.slope[st.i])}. ${m.answer_text}`};
  }
  function parts(st) {
    const m = st.model, b = st.beat, predicting = b === 3 && !st.done;
    let stage, read = '', ctl = '', formula = '';
    if (m.kind === 'vector_sum') {
      stage = vectorSVG(st);
      if (b >= 1) {
        read = `<span style="color:${C.cyan}">a = ${num(st.a)}</span><span style="color:${C.pink}">b = ${num(st.b)}</span>`;
        ctl = slider('a', 'a', m.slider.min, m.slider.max, m.slider.step, st.a, C.cyan, `a is ${num(st.a)}`)
            + slider('b', 'b', m.slider.min, m.slider.max, m.slider.step, st.b, C.pink, `b is ${num(st.b)}`);
        formula = tex(m.formula?.sum || '');
      }
    } else {
      stage = surfaceSVG(st);
      formula = tex(m.formula?.surface || '') + (st.done ? tex(m.formula?.derivative || '') : '');
      if (b >= 2) {
        read = `<span style="color:${C.gold}">slice slope = ${predicting ? '?' : num(m.slice.slope[st.i])}</span>`;
        ctl = slider('i', 'point x', 0, 80, 1, st.i, C.gold, `x is ${num(m.slice.x[st.i])}`);
      }
    }
    if (predicting) ctl += '<button type="button" class="scene-go" data-scene-check>Check</button>';
    const fb = st.done ? verdict(st) : null;
    return {stage, read, ctl, formula, line: esc(m.beats[b]), count: `${b + 1} / 4`,
            fb: fb ? `<span class="${fb.ok ? 'ok' : 'no'}">${esc(fb.text)}</span>` : ''};
  }

  function render(model) {
    if (!valid(model)) return '';
    const [k, st] = stateFor(model), p = parts(st);
    return `<figure class="scene" data-scene="${k}" aria-label="${esc(model.title)}">
      <span class="label">See it</span>
      <p class="scene-title scene-cm">${esc(model.title)}</p>
      <div class="scene-stage">${p.stage}</div>
      <div class="scene-read scene-tt" aria-live="polite">${p.read}</div>
      <div class="scene-ctl">${p.ctl}</div>
      <div class="scene-formula">${p.formula}</div>
      <p class="scene-line scene-cm">${p.line}</p>
      <p class="scene-fb scene-cm" aria-live="polite">${p.fb}</p>
      <div class="scene-foot"><button type="button" data-scene-back class="${st.beat ? '' : 'scene-off'}">Back</button>
        <span class="scene-count scene-tt">${p.count}</span>
        <button type="button" data-scene-next class="${st.beat < 3 ? '' : 'scene-off'}">Next</button></div>
    </figure>`;
  }
  function gate(model) {  // the Result waits for the prediction; class for the lesson page's result block
    return valid(model) && !stateFor(model)[1].done ? ' scene-gated' : '';
  }

  function paint(box, only) {
    const st = states.get(box.dataset.scene);
    if (!st) return;
    const p = parts(st), set = (sel, html) => { const el = box.querySelector(sel); if (el) el.innerHTML = html; };
    set('.scene-stage', p.stage); set('.scene-read', p.read);
    if (only === 'picture') return;  // a slider is moving: keep its focus, change only what it moves
    set('.scene-ctl', p.ctl); set('.scene-formula', p.formula); set('.scene-line', p.line);
    set('.scene-fb', p.fb); set('.scene-count', p.count);
    box.querySelector('[data-scene-back]')?.classList.toggle('scene-off', !st.beat);
    box.querySelector('[data-scene-next]')?.classList.toggle('scene-off', st.beat >= 3);
  }
  function step(box, by) {
    const st = states.get(box.dataset.scene);
    if (!st) return;
    st.beat = Math.max(0, Math.min(3, st.beat + by));
    paint(box);
  }
  function input(box, name, value) {
    const st = states.get(box.dataset.scene);
    if (!st || !Number.isFinite(value)) return;
    if (name === 'i') st.i = Math.max(0, Math.min(80, Math.round(value)));
    else if (name === 'a' || name === 'b') st[name] = Math.max(st.model.slider.min, Math.min(st.model.slider.max, value));
    else return;
    if (st.done) st.ok = verdict(st).ok;
    paint(box, st.done ? undefined : 'picture');
    const el = box.querySelector(`[data-scene-input="${name}"]`);
    if (el) el.setAttribute('aria-valuetext', name === 'i' ? `x is ${num(st.model.slice.x[st.i])}` : `${name} is ${num(st[name])}`);
  }
  function check(box) {
    const st = states.get(box.dataset.scene);
    if (!st) return;
    st.done = true; st.ok = verdict(st).ok;
    paint(box);
    const result = box.parentElement?.querySelector('.scene-gated');
    if (result) result.classList.remove('scene-gated');
  }

  function wire(doc) {
    const box = e => e.target.closest?.('[data-scene]');
    doc.addEventListener('click', e => {
      const b = box(e); if (!b) return;
      if (e.target.closest('[data-scene-next]')) step(b, 1);
      else if (e.target.closest('[data-scene-back]')) step(b, -1);
      else if (e.target.closest('[data-scene-check]')) check(b);
    });
    doc.addEventListener('input', e => {
      const el = e.target.closest?.('[data-scene-input]'), b = box(e);
      if (el && b) input(b, el.dataset.sceneInput, Number(el.value));
    });
    let drag = null;
    doc.addEventListener('pointerdown', e => {
      const svg = e.target.closest?.('[data-scene-drag]'), b = box(e);
      if (!svg || !b) return;
      drag = {b, x: e.clientX, y: e.clientY}; svg.setPointerCapture?.(e.pointerId);
    });
    doc.addEventListener('pointermove', e => {
      if (!drag) return;
      const st = states.get(drag.b.dataset.scene);
      st.yaw += (e.clientX - drag.x) * 0.008;
      st.pitch = Math.max(0.08, Math.min(0.9, st.pitch + (e.clientY - drag.y) * 0.006));
      drag.x = e.clientX; drag.y = e.clientY; paint(drag.b, 'picture');
    });
    doc.addEventListener('pointerup', () => { drag = null; });
  }

  const api = {valid, render, gate, parts, verdict, vectorMiss, project, step, input, check, states};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else { root.GeckoScenes = api; wire(document); }
})(typeof window === 'undefined' ? globalThis : window);
