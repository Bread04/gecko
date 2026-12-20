// Knowledge Graph V2 front end (gecko/playground_prototype/web/knowledge-map.js): layout, labels, navigation.
// Run: node --test tests/
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const km = require('../gecko/playground_prototype/web/knowledge-map.js');

test('due includes repairs and excludes unscheduled quick checks', () => {
  const rows = [{action:'repair', review:'due'}, {action:'review', review:'due'},
    {action:'diagnose', review:'none'}, {action:'repair', review:'scheduled'}];
  assert.deepEqual(km.reviewRows(rows, 'due'), rows.slice(0, 2));
  assert.deepEqual(km.reviewRows(rows, 'repair'), [rows[0], rows[3]]);
  assert.deepEqual(km.reviewRows(rows, 'all'), rows);
});

test('the script parses as a browser script too', () => {
  new vm.Script(fs.readFileSync('gecko/playground_prototype/web/knowledge-map.js', 'utf8'));
});

test('TEST 14: subject -> topic -> concept -> idea and back keeps the place', () => {
  const nav = km.Nav();
  nav.go({level: 'topic', id: 't1'});
  nav.go({level: 'concept', id: 'c1'});
  nav.go({level: 'idea', id: 'i1', concept: 'c1'});
  nav.go({level: 'idea', id: 'i1', concept: 'c1'});  // the same place twice is one step
  assert.equal(nav.depth, 4);
  assert.deepEqual(nav.back(), {level: 'concept', id: 'c1'});
  assert.deepEqual(nav.back(), {level: 'topic', id: 't1'});
  assert.deepEqual(nav.back(), {level: 'overview'});
  assert.deepEqual(nav.back(), {level: 'overview'});  // back never empties the stack
  nav.go({level: 'topic', id: 't1'}); nav.go({level: 'concept', id: 'c1'}); nav.go({level: 'idea', id: 'i9'});
  assert.deepEqual(nav.jump(1), {level: 'topic', id: 't1'});  // a breadcrumb returns to that level
});

test('breadcrumbs follow the hierarchy, not the clicks that reached a place', () => {
  const concept = {id: 'c1', title: "Bayes' theorem", path: [{level: 'domain', id: 'd', title: 'Mathematics'},
    {level: 'subject', id: 's', title: 'Probability'}, {level: 'topic', id: 't', title: 'Conditional probability'},
    {level: 'concept', id: 'c1', title: "Bayes' theorem"}]};
  const crumbs = km.trail({level: 'idea', id: 'i1'}, concept).map(c => c.title);
  assert.deepEqual(crumbs, ['All subjects', 'Conditional probability', "Bayes' theorem"]);
});

test('layered layout: prerequisites to the left, no two boxes overlap, same input same place', () => {
  const nodes = Array.from({length: 40}, (_, i) => ({id: 'n' + i, title: 'Idea number ' + i}));
  const edges = [];
  for (let i = 1; i < 40; i++) edges.push({from: 'n' + Math.floor((i - 1) / 3), to: 'n' + i});
  edges.push({from: 'n5', to: 'n1'});  // a cycle is cut, never looped
  const a = km.layered(nodes, edges), b = km.layered(nodes.slice().reverse(), edges);
  assert.equal(km.overlaps(a.pos), false);
  for (const e of edges.filter(e => !['n1', 'n5'].includes(e.from) || !['n1', 'n5'].includes(e.to))) assert.ok(a.pos[e.from].x < a.pos[e.to].x, `${e.from} before ${e.to}`);
  assert.deepEqual(a.pos, b.pos);
});

test('a tall layer wraps into extra columns instead of one endless column', () => {
  const nodes = Array.from({length: 30}, (_, i) => ({id: 'x' + i, title: 'Unlinked ' + i}));
  const lay = km.layered(nodes, []);
  assert.equal(km.overlaps(lay.pos), false);
  assert.ok(lay.height <= 7 * (km.NODE_H + 22) + 1);
});

test('labels wrap into two lines and end in an ellipsis; maths becomes plain symbols', () => {
  const lines = km.wrap('Integration by parts is the reverse of the product rule for derivatives', 24, 2);
  assert.equal(lines.length, 2);
  assert.ok(lines.every(l => l.length <= 24));
  assert.ok(lines[1].endsWith('…'));
  assert.equal(km.plain('$\\sigma^2/n$ and \\bar{X}'), 'σ^2/n and X̄');
});

// Review of 2026-12-20 (docs/reviews/knowledge-map-review-2026-12-20.md)
test('M1: a place survives as an address, so reload and Back keep it', () => {
  for (const place of [{level: 'overview'}, {level: 'review'}, {level: 'topic', id: 't-1'}, {level: 'concept', id: 'c-ab/12'},
                       {level: 'idea', id: 'i 9', concept: 'c-1'}]) {
    assert.deepEqual(km.placeOf(km.hashOf(place)), place);
  }
  assert.equal(km.placeOf('#elsewhere'), null);
  assert.equal(km.placeOf(''), null);
});

test('M2: adding an idea leaves the ideas already drawn where they were', () => {
  const nodes = ['a', 'b', 'c', 'd', 'e'].map(id => ({id, title: 'Idea ' + id}));
  const edges = [{from: 'a', to: 'b'}, {from: 'a', to: 'c'}, {from: 'b', to: 'd'}];
  const first = km.layered(nodes, edges);
  const added = [...nodes, {id: 'aa', title: 'Aardvark comes first by title'}];
  const second = km.layered(added, [...edges, {from: 'a', to: 'aa'}], {prior: km.extendOrder(null, first.order)});
  for (const n of nodes) assert.deepEqual([second.pos[n.id].x, second.pos[n.id].y], [first.pos[n.id].x, first.pos[n.id].y], n.id);
  assert.equal(km.overlaps(second.pos), false);
  const order = km.extendOrder(km.extendOrder(null, first.order), second.order);
  assert.ok(order.aa > Math.max(...nodes.map(n => order[n.id])));  // the new idea ranks after every known one
});

test('M2: rows start at the top, so a longer column never moves the first row', () => {
  const one = km.layered([{id: 'x', title: 'x'}], []), three = km.layered(['x', 'y', 'z'].map(id => ({id, title: id})), []);
  assert.equal(one.pos.x.y, 0);
  assert.equal(three.pos.x.y, 0);
});

test('overview circles: dots inside topics inside subjects, nothing overlapping, same input same place', () => {
  const groups = [];
  for (let s = 0; s < 6; s++) groups.push({id: `s${s}`, title: `Subject ${s}`, topics: Array.from({length: 2 + s * 3}, (_, t) => ({
    id: `s${s}t${t}`, title: `Topic ${t}`, nodes: Array.from({length: 1 + (t * 7 + s) % 9}, (_, c) => ({id: `s${s}t${t}c${c}`, ideas: 1 + (c * 13 + t) % 40}))}))});
  const lay = km.orbits(groups), inside = (a, b, slack = 0.01) => Math.hypot(a.x - b.x, a.y - b.y) + a.r <= b.r + slack;
  const apart = list => { for (let i = 0; i < list.length; i++) for (let j = i + 1; j < list.length; j++)
    assert.ok(Math.hypot(list[i].x - list[j].x, list[i].y - list[j].y) >= list[i].r + list[j].r - 0.01, `${i},${j}`); };
  apart(Object.values(lay.subjects));
  for (const g of groups) {
    const tops = g.topics.map(tp => lay.topics[tp.id]);
    apart(tops);
    for (const tp of g.topics) {
      assert.ok(inside(lay.topics[tp.id], lay.subjects[g.id]), tp.id + ' in its subject');
      const dots = tp.nodes.map(n => lay.dots[n.id]);
      apart(dots);
      dots.forEach((d, i) => assert.ok(inside(d, lay.topics[tp.id]), tp.nodes[i].id + ' in its topic'));
    }
  }
  assert.deepEqual(km.orbits(groups), lay);  // deterministic
  assert.ok(Object.values(lay.subjects).every(s => Math.hypot(s.x, s.y) + s.r <= lay.extent + 0.01));
});

test('labels that would collide are hidden, the most important kept', () => {
  const keep = km.labelsThatFit([{id: 'a', x: 0, y: 0, w: 40, h: 10, rank: 1}, {id: 'b', x: 10, y: 2, w: 40, h: 10, rank: 0},
                                 {id: 'c', x: 100, y: 0, w: 40, h: 10, rank: 2}]);
  assert.deepEqual(keep.sort(), ['b', 'c']);
});

test('local graph: concepts within the chosen number of links, nearest distance kept', () => {
  const links = [{source: 'a', target: 'b'}, {source: 'b', target: 'c'}, {source: 'c', target: 'd'}, {source: 'a', target: 'c'}, {source: 'x', target: 'y'}];
  assert.deepEqual(km.neighbourhood(links, 'a', 1), {a: 0, b: 1, c: 1});
  assert.deepEqual(km.neighbourhood(links, 'a', 2), {a: 0, b: 1, c: 1, d: 2});
  assert.deepEqual(km.neighbourhood(links, 'lonely', 3), {lonely: 0});  // no links: just itself
});

test('reasoning chain: premises come before what they give, the goal last, a second route marked as an alternative', () => {
  const leaf = id => ({id, title: id, routes: []});
  const mid = {id: 'm', title: 'm', routes: [{step: 's1', relation: 'DERIVED_FROM', premises: [leaf('p1'), leaf('p2')], explanation: 'add them'}]};
  const goal = {id: 'g', title: 'g', routes: [{step: 's2', relation: 'DERIVED_FROM', premises: [mid], explanation: 'then'},
                                              {step: 's3', relation: 'DERIVED_FROM', premises: [leaf('q')], explanation: 'or'}]};
  const steps = km.reasoningSteps([goal]);
  assert.deepEqual(steps.map(s => s.conclusion.id), ['m', 'g', 'g']);
  assert.deepEqual(steps[0].premises.map(p => p.id), ['p1', 'p2']);
  assert.deepEqual(steps.map(s => s.alternative), [false, false, true]);
  assert.deepEqual(km.reasoningSteps([goal, goal]).length, 3);  // a shared step is listed once
  assert.deepEqual(km.reasoningSteps(null), []);
});

test('learning route: each concept gets its weakest role, the target is the target, next is the earliest gap', () => {
  const path = {steps: [{concepts: ['a'], state: 'SOLID'}, {concepts: ['a'], state: 'SHAKY'}, {concepts: ['b'], state: 'UNCHECKED'},
                        {concepts: ['c'], state: 'SOLID', review: 'due'}, {concepts: ['t'], state: 'SHAKY'}]};
  const weak = {gaps: [{concepts: ['t']}, {concepts: ['t', 'b']}, {concepts: ['a']}]};
  const r = km.routeRoles(path, weak, 't');
  assert.deepEqual(r.roles, {a: 'weak', b: 'unchecked', c: 'due', t: 'target'});
  assert.equal(r.next, 'b');
  assert.deepEqual(km.routeRoles(null, null, 't'), {roles: {t: 'target'}, next: null, gap: null});
});

test('framing keeps the box inside the area the panels leave clear', () => {
  const box = {x0: 0, y0: 0, x1: 100, y1: 50}, ins = {l: 290, r: 424, t: 70, b: 40};
  const [x, y, w, h] = km.frameBox(box, 1366, 768, ins, 9);
  const toScreen = (px, py) => [(px - x) * 1366 / w, (py - y) * 768 / h];
  const [l, t] = toScreen(0, 0), [r, b] = toScreen(100, 50);
  assert.ok(l >= ins.l - 0.5 && r <= 1366 - ins.r + 0.5 && t >= ins.t - 0.5 && b <= 768 - ins.b + 0.5, [l, t, r, b].join());
  assert.ok(Math.abs((l + r) / 2 - (ins.l + (1366 - ins.l - ins.r) / 2)) < 0.5);  // centred in the clear area
  assert.ok(Math.abs(w / h - 1366 / 768) < 1e-9);  // never stretched
  assert.equal(km.frameBox(box, 1366, 768, ins, 1.5)[2], 1366 / 1.5);  // zoom capped
});

test('packing with links puts linked circles next to each other, still without overlap and the same every time', () => {
  const items = Array.from({length: 9}, (_, i) => ({id: `t${i}`, r: 20 + (i * 7) % 15}));
  const links = {'t0|t8': 9, 't3|t8': 4};  // t8 is the smallest: packed by size alone it would land far from t0
  const plain = km.packCircles(items, 8), linked = km.packCircles(items, 8, links);
  const gap = (lay, a, b) => Math.hypot(lay.pos[a].x - lay.pos[b].x, lay.pos[a].y - lay.pos[b].y) - items.find(i => i.id === a).r - items.find(i => i.id === b).r;
  // it nestles between both of the circles it links to, so it is next to each, not necessarily touching
  assert.ok(gap(linked, 't0', 't8') < 8 + 5 && gap(linked, 't3', 't8') < 8 + 5, 'linked circles side by side: ' + gap(linked, 't0', 't8'));
  assert.ok(gap(plain, 't0', 't8') > 40, 'and they were not before');
  for (let i = 0; i < items.length; i++) for (let j = i + 1; j < items.length; j++) assert.ok(gap(linked, items[i].id, items[j].id) >= 8 - 1e-6);
  assert.deepEqual(km.packCircles(items, 8, links), linked);
  assert.deepEqual(km.packCircles(items, 8, {}), plain);  // no links: the plain packing
});

test('a concept filed under two topics: one dot in the first, a copy in the second', () => {
  const groups = [{id: 's1', title: 'S1', topics: [{id: 'a', title: 'A', nodes: [{id: 'x', ideas: 4}, {id: 'y', ideas: 2}]}]},
                  {id: 's2', title: 'S2', topics: [{id: 'b', title: 'B', nodes: [{id: 'z', ideas: 3}, {id: 'x', ideas: 4, copy: true}]}]}];
  const lay = km.orbits(groups, [{source: 'x', target: 'z', count: 2}]);
  assert.deepEqual(Object.keys(lay.dots).sort(), ['x', 'y', 'z']);
  assert.equal(lay.dots.x.topic, 'a');
  const copy = lay.copies['b|x'];
  assert.equal(copy.of, 'x'); assert.equal(copy.topic, 'b'); assert.equal(copy.subject, 's2');
  assert.ok(Math.hypot(copy.x - lay.topics.b.x, copy.y - lay.topics.b.y) + copy.r <= lay.topics.b.r + 0.01, 'the copy sits in its topic');
});

test('links between topics gather into one bundle per pair of topics and kind', () => {
  const at = {a1: {topic: 'A', subject: 'S'}, a2: {topic: 'A', subject: 'S'}, b1: {topic: 'B', subject: 'S'}, c1: {topic: 'C', subject: 'T'}};
  const edges = [{from: 'a1', to: 'b1', kind: 'req', count: 3}, {from: 'b1', to: 'a2', kind: 'req', count: 2}, {from: 'a1', to: 'a2', kind: 'req', count: 5},
                 {from: 'a1', to: 'c1', kind: 'req'}, {from: 'a1', to: 'b1', kind: 'rel', count: 1}];
  const b = km.topicBundles(edges, at);
  assert.deepEqual(b.map(x => [x.a, x.b, x.kind, x.count, x.edges, x.cross]),
    [['A', 'B', 'req', 5, [0, 1], false], ['A', 'B', 'rel', 1, [4], false], ['A', 'C', 'req', 1, [3], true]]);  // inside one topic: no bundle
});

test('concept offers a single primary action and can start the exact due idea', () => {
  const due = {id:'x', state:'SOLID', review:'due'};
  assert.equal(km.conceptAction([{state:'SHAKY'}, due]).idea, due);
  assert.equal(km.conceptAction([{state:'SHAKY'}]).kind, 'teach');
  assert.equal(km.conceptAction([{state:'UNCHECKED'}]).kind, 'test');
  assert.equal(km.conceptAction([{state:'SOLID'}]).kind, 'practise');
});
test('the review action says how many ideas are due', () => {
  assert.equal(km.conceptAction([{state:'SOLID', review:'due'}]).label, 'Review 1 idea');
  assert.equal(km.conceptAction([{state:'SOLID', review:'due'}, {state:'SHAKY', review:'due'}, {state:'SOLID'}]).label, 'Review 2 ideas');
});
test('a link names how the other concept relates to the selected one', () => {
  const req = {from: 'pre', to: 'dep', kind: 'req'};  // pre is needed before dep
  assert.equal(km.linkWord(req, 'dep'), 'needs');
  assert.equal(km.linkWord(req, 'pre'), 'leads to');
  const rel = {from: 'a', to: 'b', kind: 'rel', type: 'APPLIES_TO'};
  assert.equal(km.linkWord(rel, 'a'), 'applies to');
  assert.equal(km.linkWord(rel, 'b'), 'is applied in');
  assert.equal(km.linkWord({from: 'a', to: 'b', kind: 'rel', type: 'CONTRASTS_WITH'}, 'b'), 'contrasts with');
  assert.equal(km.linkWord(req, 'elsewhere'), '');
});
test('the colour of a concept comes with the reason, in words from its counts', () => {
  const c = o => ({ideas: 0, SOLID: 0, LEARNING: 0, SHAKY: 0, UNCHECKED: 0, due: 0, misconceptions: 0, ...o});
  assert.equal(km.dominantState(c({ideas: 4, SOLID: 3, SHAKY: 1})), 'SHAKY');
  assert.equal(km.stateReason(c({ideas: 4, SOLID: 3, SHAKY: 1})),
    '1 of 4 ideas is shaky: a recent answer was missed, guessed or showed a misconception.');
  assert.equal(km.stateReason(c({ideas: 3, UNCHECKED: 3})), 'No graded answers yet, so Gecko cannot tell what you know.');
  assert.equal(km.stateReason(c({ideas: 5, SOLID: 5})), 'Every idea was recalled on a later day without hints.');
  assert.equal(km.stateReason(c({ideas: 5, SOLID: 3, LEARNING: 2})), '3 of 5 ideas were recalled on a later day without hints.');
  assert.equal(km.stateReason(c({ideas: 4, LEARNING: 3, UNCHECKED: 1})),
    '3 of 4 ideas have answers, but none is recalled on a later day without hints yet.');
});
test('path links restore the target and suggest a step on the selected route', () => {
  const p = {level:'path', id:'c-123'};
  assert.deepEqual(km.placeOf(km.hashOf(p)), p);
  const steps = [{id:'a', state:'SOLID'}, {id:'b', state:'UNCHECKED'}, {id:'c', state:'SHAKY'}];
  assert.equal(km.suggestedStep(steps).id,'c');
  assert.equal(km.suggestedStep(steps.slice(0,2)).id,'b');
  assert.equal(km.suggestedStep([]), undefined);
});

test('objective selection restores a supporting task or prioritises current evidence', () => {
  const support = {id:'s', ideas:[{id:'s', state:'UNCHECKED'}]};
  const tasks = [{id:'a', ideas:[{id:'a', state:'SOLID'}], support:[support]},
    {id:'b', ideas:[{id:'b', state:'SHAKY'}], support:[]}];
  assert.equal(km.objectiveChoice(tasks, 's'), support);
  assert.equal(km.objectiveChoice(tasks, 'a'), tasks[0]);
  assert.equal(km.objectiveChoice(tasks, 'removed'), tasks[1]);
});

test('adaptive panel selects the due local idea inside a supporting objective', () => {
  const due = {id:'b', state:'SHAKY', review:'due'};
  const other = {id:'a', state:'UNCHECKED'};
  const child = {id:'child', ideas:[due]};
  const task = {id:'main', ideas:[{id:'outside',review:'due'}, other], support:[child]};
  const pick = km.panelChoice([other,due], [task]);
  assert.equal(pick.task, child);
  assert.equal(pick.idea, due);
  assert.equal(pick.kind, 'review');
  assert.equal(km.panelChoice([other], [task]).idea, other);
});

test('adaptive panel handles sparse subjects, ongoing learning and solid ideas', () => {
  assert.equal(km.panelChoice([], []), null);
  const pick = state => km.panelChoice([{id:'a', state}], []);
  assert.equal(pick('UNCHECKED').kind, 'teach');
  assert.equal(pick('SHAKY').kind, 'teach');
  assert.equal(pick('LEARNING').kind, 'test');
  assert.equal(pick('SOLID').kind, 'practise');
  assert.equal(pick('UNCHECKED').task, undefined);
});

test('concepts default to the compact panel without flags and preserve full reading and idea links', () => {
  for (const subject of ['Biology', 'Algebra', 'History', undefined]) {
    assert.equal(km.compactConcept({subject}), true);
    assert.equal(km.compactConcept({subject, wide:true}), false);
    assert.equal(km.compactConcept({subject, idea:'linked-idea'}), false);
  }
});
