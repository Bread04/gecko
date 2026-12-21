const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {distribution, bins, chart} = require('../gecko/playground_prototype/web/learning.js');

test('app scripts parse', () => {
  const html = fs.readFileSync('gecko/playground_prototype/app.html', 'utf8');
  for (const match of html.matchAll(/<script>([\s\S]*?)<\/script>/g)) new vm.Script(match[1]);
});
for (const n of [1, 2, 10, 100]) {
  test(`n=${n}: probabilities, centre and variance agree with the analytic results`, () => {
    const points = distribution(n);
    assert.ok(Math.abs(points.reduce((s,v) => s+v.p,0)-1) < 1e-12);
    assert.ok(Math.abs(points.reduce((s,v) => s+v.p*v.mean,0)-3.5) < 1e-12);
    assert.ok(Math.abs(points.reduce((s,v) => s+v.p*(v.mean-3.5)**2,0)-35/12/n) < 1e-12);
    assert.equal(points[0].mean,1); assert.equal(points.at(-1).mean,6);
  });
  test(`n=${n}: histogram area preserves all the probability`, () => {
    assert.ok(Math.abs(bins(n).reduce((s,b) => s+b.width*b.density,0)-1) < 1e-12);
    assert.ok(bins(n).every(b => b.density <= 2.5));
    assert.ok(chart(n, 'test').includes('viewBox="0 0 680 265"'));
  });
}
test('two dice have six ways to average 3.5 and one way to average 6', () => {
  const points = distribution(2);
  assert.ok(Math.abs(points.find(p => p.mean===3.5).p-6/36) < 1e-12);
  assert.ok(Math.abs(points.find(p => p.mean===6).p-1/36) < 1e-12);
});

function appContext() {
  const html = fs.readFileSync('gecko/playground_prototype/app.html', 'utf8');
  const source = html.match(/<script>([\s\S]*?)<\/script>/)[1]
    .replace(/\nnewSession\("guide"\);\s*loadKnowledge\(\);/, '\n');
  const elements = new Map();
  const context = vm.createContext({
    document: {getElementById(id) { if(!elements.has(id)) elements.set(id, {}); return elements.get(id); },
      querySelectorAll() { return []; }, addEventListener() {}},
    localStorage: {getItem() {return null;}}, window: {},
    GeckoLearning: require('../gecko/playground_prototype/web/learning.js'),
    GeckoRowOperations: require('../gecko/playground_prototype/web/row-operations.js'),
  });
  vm.runInContext(source, context);
  return context;
}
function renderLesson(lesson) {
  return vm.runInContext(`lessonHTML(${JSON.stringify(lesson)}, 'maths')`, appContext());
}
const focused = {title:'Variance scaling', question:'What happens when every distance is halved?', notes:'Halving each distance quarters its square.'};
test('a focused lesson renders without optional material', () => {
  const html = renderLesson(focused);
  assert.ok(html.includes(focused.notes));
  assert.ok(!html.includes('<details'));
});
test('supplements are collapsed by default, while a repair opens its misconception', () => {
  const lesson = {...focused, derivation:[{line:'V(aX)=a^2V(X)',why:'Distances scale before squaring.'}],
    example:{steps:[{step:'Halve the distances.',why:'The scale factor is one half.'}]},
    misconceptions:[{wrong:'Variance halves.',why:'It is squared distance that is averaged.'}]};
  const html = renderLesson(lesson);
  assert.equal((html.match(/<details/g)||[]).length,3);
  assert.ok(!html.includes('class="supplement" open'));
  assert.equal((renderLesson({...lesson,mistake:'concept'}).match(/class="supplement" open/g)||[]).length,1);
});
test('generated lesson text cannot insert executable HTML', () => {
  const html = renderLesson({...focused,notes:'<img src=x onerror=alert(1)>'});
  assert.ok(!html.includes('<img'));
  assert.ok(html.includes('&lt;img'));
});
test('a prose rule remains prose while an equation remains display maths', () => {
  const ctx=appContext();
  ctx.window.katex=ctx.katex={renderToString(tex,options){return `<math data-display="${options.displayMode}">${tex}</math>`;}};
  const prose=vm.runInContext(`lessonHTML({notes:'A reversible step.',result:{kind:'rule',statement:'Each row operation can be undone.'}},'maths')`,ctx);
  assert.ok(prose.includes('<div class="stmt">Each row operation can be undone.</div>'));
  const equation=vm.runInContext(`lessonHTML({notes:'A formula.',result:{kind:'derived',statement:'A X = I'}},'maths')`,ctx);
  assert.ok(equation.includes('<math data-display="true">A X = I</math>'));
});
test('a correct pick with unresolved reasoning is not displayed as understood', () => {
  const ctx=appContext();
  assert.match(vm.runInContext('gradedMark({correct:true,reasoning_required:true,reasoning_correct:null})',ctx),/reasoning/);
  assert.match(vm.runInContext('gradedMark({correct:true,reasoning_required:true,reasoning_correct:false})',ctx),/reason/);
  assert.ok(!vm.runInContext('gradedMark({correct:true,reasoning_required:true,reasoning_correct:false})',ctx).includes('✓ right'));
});
test('an explanation follow-up is a writable card with no choice buttons',()=>{
  const ctx=appContext();
  const html=vm.runInContext(`current={role:'teacher',liveMode:'learn',mode:'learn'};cardHTML({kind:'explain',prompt:'Explain the undo step.',choices:[]})`,ctx);
  assert.ok(html.includes('<textarea')&&html.includes('Submit answer')&&html.includes('Explain the undo step.'));
});
test('goal choices invite free text without confidence scores or right-answer framing', () => {
  const context = appContext();
  const html = vm.runInContext(`current={role:'goal_setter',liveMode:'learn',mode:'learn'};
    cardHTML({kind:'choice',prompt:'What would make this useful?',choices:['Explain the idea','Solve unfamiliar problems']})`, context);
  assert.ok(html.includes('Or describe your own goal') && html.includes('Use this goal'));
  assert.ok(!html.includes('id="conf"') && !html.includes("I don't know") && !html.includes('Submit answer'));
});
test('saving a clarified goal preserves another tab\'s newer session', () => {
  const context = appContext();
  let saved;
  context.localStorage = {
    getItem() { return JSON.stringify([{id:'existing',updated:20,transcript:['new answer']},{id:'other',updated:15}]); },
    setItem(key,value) { saved=JSON.parse(value); },
  };
  vm.runInContext(`sessions=[{id:'existing',updated:10,transcript:['old answer']},{id:'goal-session',updated:30}];save()`,context);
  assert.deepEqual(saved.find(s=>s.id==='existing').transcript,['new answer']);
  assert.ok(saved.some(s=>s.id==='other') && saved.some(s=>s.id==='goal-session'));
});

test('only a current map check takes over the reading view, keeping earlier responses accessible', () => {
  const context = appContext();
  const state = {mapReturn:'#km/path/c-1',mode:'learn',liveMode:'learn',role:'prober',transcript:[
    {who:'student',text:'Earlier <answer>'},
    {who:'gecko',message:{card:{kind:'recall',prompt:'Which root?',choices:[]}}}
  ]};
  const html = vm.runInContext('current='+JSON.stringify(state)+';readingDoc(current).h',context);
  assert.match(html,/one-question/);
  assert.match(html,/Earlier responses/);
  assert.match(html,/id="skip-recall"/);
  assert.doesNotMatch(html,/id="conf"/);
  assert.equal(html.split('Which root?').length,2);
  assert.doesNotMatch(html,/Finding where you are|<answer>/);
  assert.equal(vm.runInContext('focusedQuestion({...current,mapReturn:null},current.transcript.at(-1))',context),false);
  assert.equal(vm.runInContext('focusedQuestion({...current,role:"teacher"},current.transcript.at(-1))',context),false);
});
test('coaching invites an ungraded reply and offers help', () => {
  for (const kind of ['explore','guide','support']) {
    const html = vm.runInContext(`current={mode:"learn", liveMode:"learn", role:"teacher"};
      cardHTML({kind:"${kind}", prompt:"What changes?", choices:[]})`, appContext());
    assert.match(html, /Ungraded/);
    assert.match(html, /Explain another way/);
    assert.doesNotMatch(html, /confidence|Submit answer|Recall in your own words/i);
  }
});
