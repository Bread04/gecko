// Static product history is kept separate from the student's current map.
(function(root) {
  "use strict";
  const phases = [
    ["Audit ideas", "Offline review", "Count the original ideas", "The audit checks each active idea against the draft and flags missing, repeated or renamed entries. Your original wording and assessment history stay in place.", "playground_prototype/k1_audit.py · audit"],
    ["Draft the curriculum", "Editorial review", "Give related ideas a shared goal", "The first curated draft grouped ideas by what a learner could demonstrate. It became a reference for comparing later proposals.", "playground_prototype/k1_audit.py · build"],
    ["Classify knowledge", "Automatic", "Identify the role of each idea", "Gecko keeps existing classifications. When a role is missing, it uses wording and notation to suggest one. For example, a condition tells you when a method applies.", "core/canon/curriculum.py · classify"],
    ["Write objectives", "Automatic", "Turn a topic into a task", "Gecko looks for a representative learning action. If the notes have no usable objective, it drafts one from the title, role and shared concept.", "core/canon/curriculum.py · _objective"],
    ["Connect prerequisites", "Automatic", "Find ways into an objective", "Gecko groups related claims and follows recorded dependencies. Different routes can reach the same conclusion. A route that would create a cycle is held for review.", "core/canon/refinement.py · _dependencies"],
    ["Handle new material", "Automatic + review", "Add new ideas without losing progress", "When you open a path, Gecko compares the current map with the approved index. New or changed groups appear as suggestions. Possible duplicates stay separate for review.", "core/canon/active.py · project, additions"],
    ["Test across subjects", "Offline evaluation", "Check whether grouping transfers", "A test set covers cartography, photography, linguistics, archaeology, theatre and oceanography. Each pair below represents two ideas meant to be learned together.", "tests/test_refinement.py · benchmark"],
    ["Refine the groups", "Offline + editorial", "Separate different skills", "A local sentence model compares meaning. Editorial review then separates broad tasks, places supporting knowledge and writes specific success checks.", "core/canon/refinement.py · refine  /  core/canon/revision.py · revise"],
    ["Learn one objective", "In the app", "Study one objective at a time", "Choose an objective and check one idea. Open the success criteria or bring in a supporting task when you need it. Each answer counts toward the idea you practised.", "core/canon/active.py · for_path  /  playground_prototype/web/knowledge-map.js · objectivePanel"]
  ];
  const steps = [
    ["Compare meaning", "MiniLM compares titles, claims and objectives locally during offline review."],
    ["Separate the wording", "A short title, a learning action and a success check each have a distinct purpose."],
    ["Check routes", "Keep alternative routes separate and withhold missing, circular or self-referencing steps."],
    ["Test unfamiliar topics", "Repeat the six-subject benchmark with topic links removed."],
    ["Compare drafts", "Check missing or regrouped ideas against both the curated draft and the first automatic pass."]
  ];
  function featured(tasks, id) {
    const children = new Set(tasks.flatMap(t => t.support));
    const main = tasks.filter(t => !children.has(t.id));
    return main.find(t => t.id === id) || main.find(t => t.support.length && !t.suggested) || main[0];
  }
  function figures(n, data, item) {
    switch(n) {
      case 1: return [[data.ideas,"active ideas"],[data.assigned,"in objectives"],[data.ideas-data.assigned,"unplaced"]];
      case 2: return [[350,"original ideas"],[89,"curated objectives"]];
      case 3: return [[data.ideas,"active ideas"],[data.classified,"stored roles"],[data.ideas-data.classified,"without a role"]];
      case 4: return item ? [[item.count,"ideas in this task"],[1,"learning objective"]] : [];
      case 6: return [[data.tasks.filter(t=>!t.suggested).length,"approved tasks"],[data.tasks.filter(t=>t.suggested).length,"suggested tasks"]];
      case 8: return [[139,"first pass"],[110,"refined"],[105,"main objectives"]];
      case 9: return [[data.assigned,"ideas in use"],[data.main,"main objectives"],[data.support,"supporting tasks"]];
      default: return [];
    }
  }
  function add(parent,tag,text,cls="") {
    const node=document.createElement(tag);
    node.textContent=text; node.className=cls; parent.append(node); return node;
  }
  function button(parent,label,fn,cls="") {
    const node=add(parent,"button",label,cls); node.type="button"; node.onclick=fn; return node;
  }
  function chart(parent) {
    add(parent,"p","Expected pairs recovered · 72 possible","rm-note");
    const table=add(parent,"div","","rm-chart");
    for(const [name,value] of [["Broad topics",58],["No topic labels",35]]) {
      const row=add(table,"div","","rm-row");
      add(row,"span",name);
      const track=add(row,"div","","rm-track");
      add(track,"div","").style.width=(100*value/72)+"%";
      add(row,"b",value+" / 72");
    }
    add(parent,"p","The model also grouped 3 extra pairs with topics and 7 without. These results cover a small English-language sample.","rm-note");
  }
  function example(parent,data,mode,api,item) {
    const children=new Set(data.tasks.flatMap(t=>t.support));
    const main=data.tasks.filter(t=>!children.has(t.id));
    const row=add(parent,"div","","rm-example");
    add(row,"label","Try an objective","rm-label").htmlFor="rm-choice";
    const select=add(row,"select",""); select.id="rm-choice";
    const subjects=[...new Set(main.map(t=>t.subject))].sort();
    for (const subject of subjects) {
      const group=add(select,"optgroup",""); group.label=subject;
      for (const t of main.filter(t=>t.subject===subject)) {
        const option=add(group,"option",t.title); option.value=t.id;
      }
    }
    select.value=item.id;
    const details=add(row,"div","","rm-context");
    const action=button(row,"Open learning path →",()=>{
      const chosen=featured(data.tasks,select.value);
      api.open(chosen.concept,chosen.id);
    },"km-btn primary");
    async function update() {
      const chosen=featured(data.tasks,select.value);
      mode.example=chosen.id;
      details.replaceChildren();
      add(details,"p",chosen.subject+" · "+chosen.count+(chosen.count===1?" idea":" ideas")+(chosen.suggested?" · Suggested":""),"rm-note");
      if(mode.phase===4) parent.querySelector(".rm-figures b").textContent=chosen.count;
      const links=data.tasks.filter(t=>chosen.support.includes(t.id));
      for(const t of links)add(details,"p","↳  "+t.title,"rm-support");
      action.setAttribute("aria-label","Open learning path for "+chosen.title);
      if(mode.phase===4 || mode.phase===5) {
        const evidence=add(details,"div","","rm-evidence");
        try {
          const path=await api.get("/app/knowledge/path?id="+encodeURIComponent(chosen.concept));
          const task=path.objectives?.find(t=>t.id===chosen.id);
          if(!task) return;
          if(mode.phase===4){
            add(evidence,"div",task.objective);
            const d=add(evidence,"details","");
            add(d,"summary","See the "+task.ideas.length+" source "+(task.ideas.length===1?"idea":"ideas"));
            const list=add(d,"ul","");
            task.ideas.forEach(i=>add(list,"li",i.title));
          }else{
            const route=path.steps.find(s=>task.ids.includes(s.id)&&s.needs.length);
            if(!route)add(evidence,"p","No incoming route recorded for this task on the selected path.","rm-note");
            else {
              add(evidence,"div",route.title);
              add(evidence,"p","Starts with · "+route.needs.join(" + "),"rm-note");
              route.alternatives.forEach(a=>add(evidence,"p","Alternative · "+a.premises.join(" + "),"rm-note"));
            }
          }
        }catch{add(evidence,"p","Could not load this example.","rm-note")}
      }
    }
    select.onchange=update; update();
  }
  async function render(container,mode,api) {
    const frame=add(container,"div","","rm-frame");
    add(frame,"div","Gecko  /  K1","rm-label");
    add(frame,"h2","Curriculum roadmap");
    const layout=add(frame,"div","","rm-layout");
    const rail=add(layout,"nav","","rm-rail");
    rail.setAttribute("aria-label","Curriculum phases");
    const detail=add(layout,"section","","rm-detail"); detail.setAttribute("aria-live","polite");
    const buttons=phases.map(([name],i)=>{
      const tab=button(rail,"",()=>show(i+1),"rm-step");
      tab.setAttribute("aria-label","K1."+(i+1)+" "+name);
      add(tab,"span","K1."+(i+1)); add(tab,"span",name);add(tab,"small",i+1);
      return tab;
    });
    let data=null,failed=false;
    function show(n,move=false) {
      if(mode.phase!==n)container.scrollTop=0;
      mode.phase=n; api.address();
      buttons.forEach((b,i)=>b.setAttribute("aria-current",i+1===n?"step":"false"));
      const tab=buttons[n-1];
      if(move)tab.focus({preventScroll:true});
      if(rail.scrollWidth>rail.clientWidth)rail.scrollLeft=tab.offsetLeft-(rail.clientWidth-tab.offsetWidth)/2;
      detail.replaceChildren();
      const [,status,title,copy,source]=phases[n-1];
      const info=add(detail,"div","","rm-line");
      add(info,"b","K1."+n+"   /   "+status,"rm-label");
      const arrows=add(info,"div","","rm-arrows");
      for(const dir of [-1,1]){
        const a=button(arrows,dir===1?"→":"←",()=>show(n+dir,true));
        a.disabled=!phases[n-1+dir];
        a.setAttribute("aria-label",dir===1?"Next phase":"Previous phase");
      }
      add(detail,"h3",title);add(detail,"p",copy,"rm-copy");
      const item=data&&featured(data.tasks,mode.example);
      if(n===7)chart(detail);
      else if(n===5){
        const route=add(detail,"div","","rm-route");
        const left=add(route,"div","");
        add(left,"span","Route A · two premises");add(left,"span","Route B · another method");
        add(route,"b","→");add(route,"span","Same objective");
        add(detail,"p","Illustration · You can follow either route. Route A needs both premises.","rm-note");
      }else if(data){
        const numbers=figures(n,data,item);
        if(numbers.length){
          const group=add(detail,"div","","rm-figures");
          for(const [number,label] of numbers){
            const col=add(group,"div","");add(col,"b",number);add(col,"span",label);
          }
        }
        if(n===2||n===8)add(detail,"p",n===2?"Initial K1 project snapshot":"K1 review history · 14 more tasks became optional support.","rm-note");
        else if(n===6)add(detail,"p",data.duplicates+" open duplicate reviews in My Knowledge.","rm-note");
        else if(!item)add(detail,"p","No active curriculum is available. The original concept paths are still accessible.","rm-note");
      }
      if(n===8){
        const sub=add(detail,"div","","rm-sub");
        steps.forEach(([name,desc],i)=>{
          const d=add(sub,"details","");add(d,"summary","K1.8"+String.fromCharCode(97+i)+"　"+name);
          add(d,"p",desc,"rm-note");
        });
      }
      if(!data&&failed){
        add(detail,"p","Live map data is unavailable.","rm-note");
        button(detail,"Try again",()=>{container.replaceChildren();render(container,mode,api)},"km-link");
      }else if(!data&&n!==7)add(detail,"p","Reading your map…","rm-note");
      if(item&&[4,5,9].includes(n))example(detail,data,mode,api,item);
      if(n===6&&data)button(detail,"Review decisions →",api.inbox,"km-btn primary");
      if(n===1&&data)button(detail,"Import notes →",api.importNotes,"km-btn primary");
      const implementation=add(detail,"details","","rm-code");
      add(implementation,"summary","Where this runs");
      add(implementation,"code",source.startsWith("tests/")?source:"gecko/"+source);
    }
    show(mode.phase);
    try{data=await api.get("/app/knowledge/roadmap")}catch{failed=true}
    if(container.isConnected)show(mode.phase);
  }
  const moduleApi={render,phases,steps,figures,featured};
  if(typeof module!=="undefined"&&module.exports)module.exports=moduleApi;
  else root.GeckoRoadmap=moduleApi;
})(typeof window!=="undefined"?window:globalThis);
