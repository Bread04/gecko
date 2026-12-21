const {test} = require('node:test');
const assert = require('node:assert/strict');
const scenes = require('../gecko/playground_prototype/web/scenes.js');
const fixture = require('./fixtures/scenes.json');  // built by the maths pack (tests/test_scenes.py keeps it current)
const fresh = kind => structuredClone({...fixture[kind], title: fixture[kind].title + ' ' + Math.random()});
const box = html => ({dataset: {scene: html.match(/data-scene="([^"]+)"/)[1]}, querySelector: () => null, parentElement: null});

test('a pack-built scene draws, and a tampered one draws nothing', () => {
  for (const kind of ['vector_sum', 'surface_slice']) {
    const html = scenes.render(fresh(kind));
    assert.ok(html.includes('<svg') && html.includes('1 / 4') && html.includes('data-scene-next'));
  }
  const bad = fresh('surface_slice'); bad.slice.slope[3] = 'x';
  assert.equal(scenes.render(bad), '');
  const short = fresh('vector_sum'); short.beats = short.beats.slice(0, 3);
  assert.equal(scenes.render(short), '');
  assert.equal(scenes.render({kind: 'die_mean'}), '');
});

test('scene text is escaped, never author HTML', () => {
  const m = fresh('vector_sum'); m.beats[0] = '<img src=x onerror=alert(1)>';
  const html = scenes.render(m);
  assert.ok(html.includes('&lt;img') && !html.includes('<img'));
});

test('the predict beat hides the slope until the student checks, then reveals the pack\'s answer', () => {
  const m = fresh('surface_slice'), b = box(scenes.render(m));
  for (let i = 0; i < 3; i++) scenes.step(b, 1);
  let p = scenes.parts(scenes.states.get(b.dataset.scene));
  assert.ok(p.read.includes('slice slope = ?') && p.ctl.includes('data-scene-check') && p.fb === '');
  scenes.input(b, 'i', 40);  // x = 0, where the pack says the slice is flat
  scenes.check(b);
  const st = scenes.states.get(b.dataset.scene);
  p = scenes.parts(st);
  assert.ok(p.read.includes('slice slope = 0.00') && p.fb.includes('Yes.') && p.fb.includes(m.answer_text));
  scenes.input(b, 'i', 64);  // x = 1.2
  assert.ok(scenes.parts(st).fb.includes('Not quite: at x = 1.20 the slope is 1.20'));
});

test('vectors: landing w on the target passes, anywhere else does not', () => {
  const m = fresh('vector_sum');
  assert.ok(scenes.vectorMiss(m, m.answer.a, m.answer.b) < 1e-9);
  assert.ok(scenes.vectorMiss(m, 1, 1) > 0.15);
  const b = box(scenes.render(m)), st = scenes.states.get(b.dataset.scene);
  st.beat = 3; scenes.input(b, 'a', m.answer.a); scenes.input(b, 'b', m.answer.b); scenes.check(b);
  assert.equal(st.ok, true);
  scenes.input(b, 'a', 99);  // clamped to the slider, not taken as given
  assert.equal(st.a, m.slider.max);
});

test('beats stay between 1 and 4 and the result waits for the prediction', () => {
  const m = fresh('vector_sum'), b = box(scenes.render(m)), st = scenes.states.get(b.dataset.scene);
  scenes.step(b, -1); assert.equal(st.beat, 0);
  for (let i = 0; i < 9; i++) scenes.step(b, 1);
  assert.equal(st.beat, 3);
  assert.equal(scenes.gate(m), ' scene-gated');
  scenes.check(b);
  assert.equal(scenes.gate(m), '');
  assert.ok(scenes.render(m).includes('4 / 4'));  // drawn again, the scene keeps its place
});

test('the view turns but stays inside the frame', () => {
  for (const yaw of [-3, -1, 0, 1, 3]) for (const pitch of [0.08, 0.6, 0.9]) {
    const [x, y] = scenes.project(2, 2, 1.6, yaw, pitch);
    assert.ok(x > 0 && x < 600 && y > 0 && y < 320, `${yaw}, ${pitch}`);
  }
});
