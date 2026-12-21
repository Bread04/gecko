/* A verified row-operation model supplied by the maths pack, rendered without author HTML. */
(function(root) {
  'use strict';
  let serial=0;
  const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const px=x=>48+(x+1)*54, py=y=>286-(y+2)*42;
  function endpoints(a,b,c) {
    const points=[];
    const push=(x,y)=>{if(x>=-1-1e-8&&x<=5+1e-8&&y>=-2-1e-8&&y<=4+1e-8&&!points.some(p=>Math.hypot(p[0]-x,p[1]-y)<1e-8))points.push([x,y]);};
    if(Math.abs(b)>1e-10){push(-1,(c+a)/b);push(5,(c-5*a)/b);}
    if(Math.abs(a)>1e-10){push((c+2*b)/a,-2);push((c-4*b)/a,4);}
    return points.slice(0,2);
  }
  function chart(frame) {
    const line=(a,b,c,color,dash)=>{const p=endpoints(a,b,c);return p.length===2?`<line x1="${px(p[0][0])}" y1="${py(p[0][1])}" x2="${px(p[1][0])}" y2="${py(p[1][1])}" stroke="${color}" stroke-width="3" stroke-dasharray="${dash}"/>`:'';};
    let grid='';
    for(let x=-1;x<=5;x++)grid+=`<line x1="${px(x)}" x2="${px(x)}" y1="34" y2="286" stroke="${x===0?'#91a296':'#e5ebe4'}"/><text x="${px(x)}" y="309" text-anchor="middle">${x}</text>`;
    for(let y=-2;y<=4;y++)grid+=`<line x1="48" x2="372" y1="${py(y)}" y2="${py(y)}" stroke="${y===0?'#91a296':'#e5ebe4'}"/><text x="33" y="${py(y)+4}" text-anchor="end">${y}</text>`;
    return `<svg viewBox="0 0 420 330" role="img" aria-label="${esc(frame.label)}; the shared intersection is (2, 1)."><g fill="currentColor" font-size="13">${grid}<text x="392" y="206">x</text><text x="100" y="20">y</text></g>${line(1,1,3,'#12684d','none')}${line(...frame.equation,'#b45027','9 5')}<circle cx="${px(2)}" cy="${py(1)}" r="6" fill="#242e2a" stroke="white" stroke-width="2"/><rect x="${px(2)+9}" y="${py(1)-28}" width="62" height="24" rx="4" fill="white"/><text x="${px(2)+14}" y="${py(1)-11}" fill="#242e2a" font-size="16">(2, 1)</text></svg>`;
  }
  function valid(model) {
    return model?.kind==='row_operations'&&model.frames?.length===11&&model.frames.every((f,i)=>
      f.multiple===(i-4)/2&&Array.isArray(f.equation)&&f.equation.length===3&&
      f.equation.every(Number.isFinite)&&f.equation[0]===1+f.multiple&&f.equation[1]===f.multiple-1&&f.equation[2]===1+3*f.multiple);
  }
  function body(model,index) {
    const frame=model.frames[index];
    return `<div class="row-equation">${esc(model.original[0])}<br>${esc(frame.label)}</div>${chart(frame)}<p>${esc(frame.forward)}</p><p>${esc(frame.undo)}</p><p>${esc(frame.check)}</p>`;
  }
  const models=new Map();
  function render(model) {
    if(!valid(model))return '';
    const id=`row-visual-${++serial}`;models.set(id,model);
    return `<figure class="row-visual" data-row-operations="${id}"><figcaption><strong>${esc(model.title)}</strong><p>${esc(model.description)}</p></figcaption><div class="row-panels"><section><h4>Original system</h4><div class="row-equation">${model.original.map(esc).join('<br>')}</div>${chart(model.frames[4])}</section><section><h4>Changed system</h4><div class="row-frame" aria-live="polite">${body(model,8)}</div></section></div><p class="row-legend">Green solid line: unchanged first equation. Orange dashed line: second equation. Black dot: shared solution.</p><label for="${id}">Multiple added to the second equation</label><input id="${id}" type="range" min="0" max="10" step="1" value="8" aria-valuetext="2 times the first equation"><button type="button" data-row-undo>Undo the change</button><p>The individual line changes, but the point satisfying both equations stays fixed. This diagram is a worked example, not a check of your understanding.</p></figure>`;
  }
  function update(box,index) {
    const model=models.get(box.dataset.rowOperations);
    if(!model||!Number.isInteger(index)||index<0||index>=model.frames.length)return;
    box.querySelector('.row-frame').innerHTML=body(model,index);
    const slider=box.querySelector('input');slider.value=String(index);
    slider.setAttribute('aria-valuetext',`${model.frames[index].multiple} times the first equation`);
  }
  function wire(doc) {
    doc.addEventListener('input',event=>{const slider=event.target.closest('[data-row-operations] input[type="range"]');if(slider)update(slider.closest('[data-row-operations]'),Number(slider.value));});
    doc.addEventListener('click',event=>{const button=event.target.closest('[data-row-undo]');if(button)update(button.closest('[data-row-operations]'),4);});
  }
  const api={endpoints,chart,render,update,wire};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else{root.GeckoRowOperations=api;wire(document);}
})(typeof window==='undefined'?globalThis:window);
