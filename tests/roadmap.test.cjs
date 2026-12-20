const {test}=require('node:test');
const assert=require('node:assert/strict');
const map=require('../gecko/playground_prototype/web/knowledge-map.js');
const road=require('../gecko/playground_prototype/web/roadmap.js');

test('all nine roadmap addresses round trip and the overview lands on the current phase',()=>{
  assert.equal(road.phases.length,9);
  assert.equal(road.steps.length,5);
  assert.deepEqual(map.placeOf('#km/roadmap'),{level:'roadmap',id:'9'});
  for(let i=1;i<=9;i++){
    const phase={level:'roadmap',id:String(i)};
    assert.deepEqual(map.placeOf(map.hashOf(phase)),phase);
  }
  assert.equal(map.placeOf('#km/roadmap/0'),null);
});

test('the roadmap selects a main objective and keeps examples in sync',()=>{
  const tasks=[{id:'s',support:[]},{id:'a',count:3,support:['s']},{id:'b',count:5,support:[]}];
  assert.equal(road.featured(tasks,'s').id,'a');
  assert.equal(road.featured(tasks,'b').id,'b');
  assert.equal(road.featured([],null),undefined);
  assert.equal(road.figures(4,{},tasks[2])[0][0],5);
  assert.deepEqual(road.figures(9,{assigned:9,main:2,support:1}).map(c=>c[0]),[9,2,1]);
  assert.equal(road.figures(4,{},undefined).length,0);
});
