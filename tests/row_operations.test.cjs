const {test}=require('node:test');
const assert=require('node:assert/strict');
const visual=require('../gecko/playground_prototype/web/row-operations.js');
const model={kind:'row_operations',title:'Shared solutions',description:'Keep both equations.',original:['x + y = 3','x - y = 1'],point:[2,1],
  frames:Array.from({length:11},(_,i)=>{const t=(i-4)/2;return {multiple:t,equation:[1+t,t-1,1+3*t],label:`${1+t}x + (${t-1})y = ${1+3*t}`,forward:'Add the multiple to the second.',undo:'Subtract that multiple to undo.',check:'Both equations still hold.'};})};
test('all row visual positions show a genuine line through the same shared solution',()=>{
  for(const frame of model.frames){
    const [a,b,c]=frame.equation;
    assert.equal(2*a+b,c);assert.equal(b-a,-2);
    const ends=visual.endpoints(a,b,c);assert.equal(ends.length,2);
    for(const [x,y] of ends){assert.ok(Math.abs(a*x+b*y-c)<1e-9);assert.ok(x>=-1-1e-8&&x<=5+1e-8&&y>=-2-1e-8&&y<=4+1e-8);}
    const svg=visual.chart(frame);assert.ok(svg.includes('role="img"')&&svg.includes('stroke-dasharray="9 5"')&&svg.includes('(2, 1)'));
  }
});
test('the visual includes keyboard controls and refuses an invalid frame model',()=>{
  const html=visual.render(model);assert.ok(html.includes('type="range"')&&html.includes('data-row-undo')&&html.includes('for="row-visual-'));
  const bad=structuredClone(model);bad.frames[0].equation[2]=99;assert.equal(visual.render(bad),'');
});
test('visual labels are text, never executable author HTML',()=>{
  const html=visual.render({...model,title:'<img src=x onerror=alert(1)>'});
  assert.ok(html.includes('&lt;img')&&!html.includes('<img'));
});
test('moving the slider and undoing it update the equation and accessible value',()=>{
  const html=visual.render(model),id=html.match(/data-row-operations="([^"]+)"/)[1];
  const attrs={},slider={value:'8',setAttribute(k,v){attrs[k]=v;}},frame={innerHTML:''};
  const box={dataset:{rowOperations:id},querySelector(selector){return selector==='input'?slider:frame;}};
  visual.update(box,6);assert.equal(slider.value,'6');assert.equal(attrs['aria-valuetext'],'1 times the first equation');
  assert.ok(frame.innerHTML.includes('2x + (0)y = 4')); // vertical line is handled, no division by zero
  visual.update(box,4);assert.equal(slider.value,'4');assert.ok(frame.innerHTML.includes('1x + (-1)y = 1'));
  const before=frame.innerHTML;visual.update(box,100);assert.equal(frame.innerHTML,before);
});
