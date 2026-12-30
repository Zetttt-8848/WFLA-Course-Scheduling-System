"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const nodes = selector => [...document.querySelectorAll(selector)];
  const raw = $("study").textContent;
  const data = JSON.parse(raw);
  const text = (id, value) => { $(id).textContent = value; };
  const html = (id, contents) => { $(id).innerHTML = contents; };
  const listen = (id, handler, event="change") => $(id).addEventListener(event, handler);
  const click = (id, handler) => listen(id,handler,"click");
  const options = (id, pairs, current) => {
    $(id).replaceChildren(...pairs.map(([key,label]) => new Option(label,key)));
    $(id).value = current;
  };
  const fmt = new Intl.NumberFormat("en-US");
  const n = v => v == null ? "—" : fmt.format(v);
  const sum = a => a.reduce((x,y) => x+y,0);
  const span = (v, cls) => '<span class="'+cls+'">'+v+'</span>';
  const interval = r => r.join("–");
  const slot = v => String(v+1).padStart(2,"0");
  const indices = k => Array.from({length:k},(_,i) => i);
  const tick = (j,k) => j===0 || j===k-1 || ((j+1)%5===0 && k-j>3);
  const headline = (label, value, unit, warn=false) =>
    '<div class="kicker'+(warn?" warn":"")+'">'+label+'</div><p class="big">'+n(value)+'<span>'+unit+'</span></p>';
  const stats = pairs => '<dl>'+pairs.map(([k,v]) => '<div><dt>'+k+'</dt><dd>'+v+'</dd></div>').join("")+'</dl>';
  const grid = (name, headers, rows) => '<table><caption class="sr">'+name+'</caption><thead><tr>'+
    headers.map(h=>'<th scope="col">'+h+'</th>').join("")+'</tr></thead><tbody>'+
    rows.map(([term,...rest])=>'<tr><th scope="row">'+term+'</th>'+
      rest.map((v,i)=>'<td data-label="'+headers[i+1]+'">'+v+'</td>').join("")+'</tr>').join("")+'</tbody></table>';
  const scopeText = {joint:"Both levels",bracket:"Undergraduate code"};
  let key, scope, plan, tests, pair, presets, selected;

  function merges(plan) {
    const rows=[];
    for (let a=0;a<plan.slots;a++) {
      for (let b=a+1;b<plan.slots;b++) {
        const [affected,edges]=plan.merges[rows.length];
        const total=plan.load[a]+plan.load[b];
        rows.push({a,b,affected,edges,total,distinct:total-affected,
          classes:plan.classes[a]+plan.classes[b]});
      }
    }
    return rows;
  }
  function by(a,b) {
    return tests.find(t=>t.a===Math.min(a,b) && t.b===Math.max(a,b));
  }
  function menu(id,except,current) {
    options(id,indices(plan.slots).filter(i=>i!==except).map(i=>[i,slot(i)]),current);
  }
  function hover(j) {
    const a=Number($("a").value);
    if(j===a) j=Number($("b").value);
    text("hover","Slots "+slot(a)+" + "+slot(j)+" · "+n(by(a,j).affected));
  }
  function bars(a,b) {
    const points=indices(plan.slots).map(j=>j===a?0:by(a,j).affected);
    const high=Math.ceil(Math.max(...points)/200)*200;
    html("scale", [high,high/2,0].map(v=>"<span>"+n(v)+"</span>").join(""));
    html("bars",points.map((value,j)=>{
      const label="Slot "+slot(j)+(j===a?", first slot":", "+n(value)+" shared registrants");
      const style=j===a?"first":j===b?"second":"other";
      return '<button class="'+style+'" data-j="'+j+'" tabindex="'+(j===b?"0":"-1")+'" '+
        (j===a?'disabled':'aria-pressed="'+(j===b)+'"')+' aria-label="'+label+'">'+
        '<i style="height:'+(j===a?100:100*value/high)+'%"></i>'+
        '<span class="'+(tick(j,points.length)?"tick":"")+'">'+slot(j)+'</span></button>';
    }).join(""));
    hover(b);
  }
  function pairView(a,b) {
    pair=by(a,b);
    $("a").value=a;
    menu("b",a,b);
    bars(a,b);
    const k=plan.slots;
    const direct=scope.plans.find(p=>p.slots===k-1);
    const rank=tests.filter(t=>t.affected<pair.affected).length;
    html("consequence", headline(k+" → "+(k-1)+" slots · fixed merge", pair.affected,"people double-booked",true)+
      '<p>These people each have a class in both slots. The merger creates <strong>'+n(pair.edges)+
      ' distinct class conflicts</strong>. Everyone keeps their registrations.</p>'+
      stats([["Classes now together",n(pair.classes)],["Registrations in merged slot",n(pair.total)],
        ["Distinct people there",n(pair.distinct)],["Pairs affecting fewer people",n(rank)+" / "+n(tests.length)]])+
      '<p class="note">'+(direct?'A separate '+(k-1)+'-slot search moved classes freely and left <strong>'+n(direct.affected)+
      ' people with a clash</strong>.'+(direct.affected?" Its result leaves feasibility open.":" It found a clear arrangement."):
      'The repair study did not test '+(k-1)+' slots. It found a clear plan at '+scope.bounds.at(-1)[1]+' slots.')+'</p>');
    Object.entries(presets).forEach(([id,t])=>$(id).setAttribute("aria-pressed",String(pair===t)));
    text("context","Across all "+n(tests.length)+" pairs in this arrangement, a direct merger affects "+
      n(presets.fewest.affected)+"–"+n(presets.most.affected)+" people. "+
      "The comparison holds every other slot fixed. It is a follow-up test, outside the registered search.");
  }
  listen("a",()=>{
    const next=Number($("a").value),old=Number($("b").value);
    pairView(next,next===old ? (next===pair.a?pair.b:pair.a) : old);
  });
  listen("b",()=>pairView(Number($("a").value),Number($("b").value)));
  click("bars",e=>{
    const bar=e.target.closest("button");
    if(bar && !bar.disabled) pairView(Number($("a").value),Number(bar.dataset.j));
  });
  listen("bars",e=>{
    const bar=e.target.closest("button");
    if(bar) hover(Number(bar.dataset.j));
  },"pointerover");
  listen("bars",()=>hover(Number($("b").value)),"pointerleave");
  listen("bars",e=>{
    const delta={ArrowLeft:-1,ArrowRight:1,ArrowUp:1,ArrowDown:-1}[e.key];
    if(!delta && !["Home","End","Enter"," "].includes(e.key)) return;
    e.preventDefault();
    const a=Number($("a").value);
    const allowed=indices(plan.slots).filter(i=>i!==a);
    const j=allowed.indexOf(Number(e.target.dataset.j));
    const next=e.key==="Home"?allowed[0]:e.key==="End"?allowed.at(-1):allowed[(j+(delta||0)+allowed.length)%allowed.length];
    pairView(a,next);
    $("bars").querySelector('[tabindex="0"]').focus({preventScroll:true});
  },"keydown");
  ["fewest","edges","most","classes"].forEach(id=>click(id,()=>{
    const t=presets[id];
    pairView(t.a,t.b);
  }));

  function drawCapacity() {
    const cap=Number($("limit").value);
    const peak=plan.peak;
    const count=plan.load.filter(v=>v>cap).length;
    const excess=sum(plan.load.map(v=>Math.max(0,v-cap)));
    const floor=Math.max(0,scope.graph.registrations-plan.slots*cap);
    const max=Number($("limit").max);
    text("limit-value",n(cap));
    html("loads",plan.load.map((v,i)=>'<div><div class="load" style="height:'+100*v/max+'%">'+
      '<i style="height:'+100*Math.max(0,v-cap)/v+'%"></i></div>'+
      '<span class="'+(tick(i,plan.slots)?"tick":"")+'">'+slot(i)+'</span></div>').join("")+
      '<div id="ceiling" style="bottom:'+100*cap/max+'%"></div>');
    const explanation=floor?"Even perfect redistribution would leave "+n(floor)+
      " registrations above the total allowance.":excess?
      "There are enough places in total, but they are unevenly distributed. A different assignment might fit.":
      "This limit covers the peak in the recorded plan. It says nothing about room size, availability or teaching permission.";
    html("capacity-result",headline("Before merging · "+n(count)+" slots over limit",excess,"excess registrations",excess>0)+
      "<p>"+explanation+"</p>"+stats([["Rounded average",n(plan.floor)],["Peak before balancing",n(plan.unbalanced)],
        ["Peak after balancing",n(peak)],["Most simultaneous classes",n(Math.max(...plan.classes))]])+
      '<p class="note">A registration counts once in its slot. A person can appear across several slots. Excess registrations do not measure unique people or denied requests.</p>');
    html("roster",grid("Slot counts",["Slot","Classes","Registrations","Above limit"],
      plan.load.map((v,i)=>[slot(i),n(plan.classes[i]),n(v),n(Math.max(0,v-cap))])));
  }
  const setLimit=v=>{$("limit").value=v;drawCapacity();};
  listen("limit",drawCapacity,"input");
  click("average",()=>setLimit(plan.floor));
  click("below",()=>setLimit(plan.peak-1));
  click("enough",()=>setLimit(plan.peak));
  function changePlan() {
    plan=scope.plans.find(p=>p.slots===Number($("plan").value));
    tests=merges(plan);
    const best=(field,sign=1)=>tests.reduce((a,t)=>sign*t[field]<sign*a[field]?t:a);
    presets={fewest:best("affected"),most:best("affected",-1),classes:best("classes"),edges:best("edges")};
    const t=presets.fewest;
    menu("a",null,t.a);
    pairView(t.a,t.b);
    text("premise","All "+n(scope.graph.people)+" recorded registrants fit in "+plan.slots+
      " abstract slots without a clash. Combine two slots and see how many people would have to be in two classes at once.");
    text("population",n(scope.graph.classes)+" classes · "+n(scope.graph.registrations)+" registrations");
    text("load-kicker",scopeText[key]+" · "+plan.slots+" original slots");
    text("peak","Peak "+n(plan.peak));
    $("limit").min=Math.floor(plan.floor*0.8);
    $("limit").max=Math.ceil(plan.peak*1.08);
    text("limit-min",n(Number($("limit").min)));
    text("limit-max",n(Number($("limit").max)));
    setLimit(plan.floor);
    const direct=scope.plans.find(t=>t.slots===plan.slots-1);
    $("budget").value=direct?.slots ?? scope.bounds.at(-1)[1]-1;
    inspect();
  }
  listen("plan",changePlan);

  function inspect() {
    const k=Number($("budget").value);
    const p=scope.plans.find(x=>x.slots===k);
    selected=p;
    const prior=scope.refined.find(x=>x.slots===k);
    const [low,high]=scope.bounds.at(-1);
    const excluded=k<low;
    const label=excluded?"Ruled out by the lower bound":p.affected?"Still unresolved":"Clash-free assignment";
    const reason=excluded?"The integer bound rules out this budget independently of the search.":
      p.affected?"This attempt still has clashes. Another schedule might remove them.":
      "Every recorded registration is present. Each person has distinct slot labels across their classes.";
    const initial=scope.first.filter(x=>x.slots===k);
    const names={greedy:"Greedy",people:"People first",pairs:"Pairs first",source:"Input order",
      degree:"Degree",smallest_last:"Smallest last",saturation:"Saturation"};
    const heights=[prior.affected,p.control,p.affected];
    const top=Math.max(...heights,1);
    const labels=["Earlier refinement","Repair control","Final repair"];
    html("stages",'<div class="study-bars"><strong>People with a clash</strong>'+
      heights.map((v,i)=>'<div class="row"><span>'+labels[i]+'</span><b>'+n(v)+'</b></div>'+
        '<div class="track"><i style="width:'+100*v/top+'%"></i></div>').join("")+'</div>'+
      '<p class="note">'+(initial.length?
        "Initial study at "+k+" slots · "+initial.map(z=>names[z.method]+" "+n(z.affected)).join(" · ")+
        " affected.":"No initial study result at this exact budget.")+
        " The three bars above come from separate assignments. Only the last two form the matched repair comparison.</p>");
    html("change",headline(label,p.affected,"people still affected",p.affected>0)+"<p>"+reason+"</p>"+
      stats([["Gained a clear schedule",n(p.gained)],["Lost a clear schedule",n(p.lost)],
        ["Clashing class pairs",n(p.edges)],["Pair occurrences",n(p.pairs)]])+
      '<p class="note">'+n(p.control)+" originally affected − "+n(p.gained)+" gains + "+n(p.lost)+" losses = "+n(p.affected)+
      ". The control was the better of two deterministic starts.</p>");
    html("groups",grid("Matched registrations",["Code / classes","People","Gained","Lost","Affected"],
      Object.entries(p.cells).map(([k,g])=>[k,n(g.people),n(g.gained),n(g.lost),n(g.affected)])));
  }
  function historyView() {
    const {bounds,clique,weights}=scope;
    text("history-kicker",scopeText[key]+" · historical evidence");
    text("history-summary",key==="joint"?"Both enrollment codes use the same slot pool.":
      "The undergraduate code includes pre-baccalaureate continuing education.");
    const notes = key==="joint"?[
      "A group of 24 mutually conflicting classes sets the floor. An unrestricted search fits 33 slots.",
      "A 31-slot plan clears every clash and reaches the lowest possible peak of 3,817 registrations.",
      "Integer weights leave the existing lower bound at 24.",
      "The new search clears 28 slots. The 27-slot attempt leaves two people with clashes."
    ]:[
      "A 15-class clique supplies the first floor. The saturation search finds a 21-slot plan.",
      "A separate 21-slot attempt leaves 294 people with clashes. The earlier clear result still stands.",
      "Two independent selections of 144 classes raise the lower bound to 16.",
      "All retained registrations fit in 20 slots. Two people have clashes in the 19-slot attempt."
    ];
    html("versions",bounds.map((r,j)=>'<div><span class="fine">0'+(j+1)+" &nbsp; "+
      ["Initial","Refinement","Weights","Repair"][j]+'</span><strong>'+interval(r)+'</strong><p>'+notes[j]+'</p></div>').join(""));
    const old=scope.refined.find(x=>x.slots===31);
    const fresh=scope.plans.find(x=>x.slots===31);
    text("counter",key==="joint"?
      "Keep both 31-slot plans. The earlier one peaks at "+n(old.peak)+" registrations. The repair version peaks at "+
      n(fresh.peak)+". Both are clear. A smaller minimum known slot count can coexist with a worse peak at a specific budget.":
      "The two scopes answer different questions. Excluding the other "+n(data.scopes.joint.graph.people-scope.graph.people)+
      " registrants removes their scheduling constraints. No full-campus comparison can use the smaller population as a substitute.");
    options("budget",scope.plans.map(x=>[x.slots,x.slots]),bounds.at(-1)[1]-1);
    const firstCodes={source:"Input order",degree:"Degree",smallest_last:"Smallest last",saturation:"Saturation",
      greedy:"Greedy",pairs:"Pairs first",people:"People first"};
    const line=(label,x)=>[label,n(x.slots),n(x.affected),n(x.edges),n(x.peak)];
    html("archive",grid("All numeric scheduling trials",["Method","Slots","Affected","Edges","Peak"],
      [...scope.first.map(x=>line("Initial · "+firstCodes[x.method],x)),
        ...scope.refined.map(x=>line("Refinement",x)),...scope.plans.map(x=>line("Repair",x))]));
    const proof=weights.find(x=>x.method==="anchored" && x.size===144);
    text("proof","A clique of "+clique.size+" classes has all "+n(clique.covered_edges)+" possible links. Each pair shares a registrant, so these classes require different slots. "+
      "The weight test assigns nonnegative integers to selected classes and zero elsewhere. If the total is W and a clash-free slot holds at most B, at least ⌈W / B⌉ slots are required. "+
      (key==="bracket"?"Here, 15 × "+n(proof.B)+" falls "+n(proof.W-15*proof.B)+" short of "+n(proof.W)+". ":
      "The 144-node core selection’s linear program stopped unresolved. Its independently checked integer bound of 14 is weaker than 24. ")+
      "The weights are dimensionless. They do not count seats.");
    html("weights",grid("All lower-bound tests",["Selection","Nodes","Weight W","Limit B","Floor"],
      weights.map(w=>[w.method==="anchored"?"Anchored":"Core",w.size,n(w.W),n(w.B),n(w.bound)])));
  }
  function showScope(v) {
    key=v;
    scope=data.scopes[key];
    document.querySelector('input[name="scope"][value="'+key+'"]').checked=true;
    $("scope-menu").value=key;
    const clear=scope.plans.filter(x=>x.merges);
    options("plan",clear.map(p=>[p.slots,p.slots+" slots"]),clear[0].slots);
    historyView();
    changePlan();
  }
  listen("budget",inspect);
  listen("scope-menu",()=>showScope($("scope-menu").value));
  nodes('[name="scope"]').forEach(e=>e.addEventListener("change",()=>showScope(e.value)));
  click("reset",()=>{
    showScope("joint");
    $("fault").value="none";
    audit();
    nodes("details").forEach(d=>{d.open=false;});
  });

  // This pass recomputes every aggregate from the embedded data. It cannot
  // establish the hidden node assignment without the opt-in source replay.
  function checkAll(study) {
    const enforce=(test,reason)=>{if(!test) throw Error(reason);};
    const count={plans:0,proofs:0,pairs:0,mergers:0};
    enforce(study.formal.status==="unverified" &&
      ["N","K","hard_violations","pass_95"].every(k=>study.formal[k]===null),"Campus result was filled.");
    for(const s of Object.values(study.scopes)) {
      const graph=s.graph;
      enforce(sum(Object.values(graph.levels))===graph.people,"Enrollment code counts changed.");
      enforce(s.clique.size*(s.clique.size-1)===2*s.clique.covered_edges,"Incomplete clique.");
      const low=s.clique.size;
      const best=rows=>Math.min(...rows.filter(v=>v.affected===0).map(v=>v.occupied));
      const high=best(s.first);
      const second=Math.min(high,best(s.refined));
      for(const t of s.weights) {
        enforce(t.W>0 && t.B>0 && (t.bound-1)*t.B<t.W && t.W<=t.bound*t.B,"An integer bound is overstated.");
        count.proofs++;
      }
      const floor=Math.max(low,...s.weights.map(t=>t.bound));
      const bounds=[[low,high],[low,second],[floor,second],[floor,Math.min(second,best(s.plans))]];
      for(const t of [...s.refined,...s.plans]) {
        enforce(t.load.length===t.slots && sum(t.load)===graph.registrations,"Registration totals changed.");
        enforce(t.classes.length===t.slots && sum(t.classes)===graph.classes,"Class counts changed.");
        enforce(Math.max(...t.load)===t.peak,"Peak differs from the slot totals.");
        enforce((t.affected===0)===(t.edges===0) && (t.pairs===0)===(t.edges===0),"Clashes were suppressed.");
      }
      enforce(JSON.stringify(bounds)===JSON.stringify(s.bounds),"Version endpoints do not reconcile.");
      for(const p of s.plans) {
        enforce(p.control+p.lost-p.gained===p.affected,"Changes do not match the control.");
        enforce(p.floor===Math.ceil(graph.registrations/p.slots),"The arithmetic floor is incorrect.");
        const cells=Object.values(p.cells);
        for(const k of ["people","registrations","affected","gained","lost"]) {
          enforce(sum(cells.map(o=>o[k]))===(graph[k]??p[k]),"The group breakdown is inconsistent.");
        }
        count.plans++;
        if(p.merges===null) {
          enforce(p.affected>0,"Mergers are missing for a clear row.");
          continue;
        }
        count.mergers++;
        const list=merges(p);
        enforce(!p.affected && p.slots>=floor && list.length===p.merges.length,"Inconsistent clear plan.");
        enforce(sum(list.map(v=>v.affected))===graph.weighted,"An overlap was counted incorrectly.");
        enforce(sum(list.map(v=>v.edges))===graph.edges,"Class conflicts do not reconcile.");
        for(const t of list) {
          enforce(0<=t.edges && t.edges<=t.affected && t.affected<=Math.min(p.load[t.a],p.load[t.b]) &&
            t.distinct<=graph.people && t.edges<=p.classes[t.a]*p.classes[t.b],"Invalid slot pair.");
          count.pairs++;
        }
      }
    }
    return count;
  }
  function audit() {
    const sample=JSON.parse(raw);
    const plan=sample.scopes.joint.plans.find(x=>x.merges);
    switch ($("fault").value) {
      case "seat": plan.load[0]--; break;
      case "pair": plan.merges[0][0]++; break;
      case "lower": sample.scopes.bracket.weights[3].bound++; break;
      case "status": sample.scopes.joint.plans[0].affected=0; break;
    }
    try {
      const result=checkAll(sample);
      html("check-result",'<h3>Aggregate checks passed</h3>'+stats([
        ["Plans with full repair records",n(result.plans)],["Integer lower bounds",n(result.proofs)],
        ["Clash-free repair plans",n(result.mergers)],["Slot pairs",n(result.pairs)]])+
        '<p class="note">All official counts and the institutional verdict remain blank.</p>');
    } catch(e) {
      html("check-result",'<h3 class="warn">Check failed</h3><p id="problem"></p><p class="note">Only the temporary audit copy was tested. The displayed schedules are unchanged.</p>');
      text("problem",e.message);
    }
  }
  listen("fault",()=>text("check-result","Run the checks to test this input."));
  click("run",audit);
  click("save",()=>{
    const {merges:unused,...starting}=plan;
    const {merges:excluded,...attempt}=selected;
    const output={study:"Cornell historical incidence",term:data.term,evidence_type:data.evidence_type,
      scope:key,population:scope.graph,official:data.formal,bounds:scope.bounds,
      stages:["initial","refinement","weights","repair"],starting,
      merge:{first:Number($("a").value)+1,second:Number($("b").value)+1,
        affected:pair.affected,distinct_class_pairs:pair.edges,total_registrations:pair.total,
        distinct_people:pair.distinct,simultaneous_classes:pair.classes},
      seats_per_original_slot_tested:Number($("limit").value),separate_repair_attempt:attempt,
      archives:data.archives,replay:data.replay,source:data.source,
      caveat:"One-based slot positions. Post hoc hypothetical merger. No actual seats or teaching periods. No university-wide rate."};
    const url=URL.createObjectURL(new Blob([JSON.stringify(output,null,2)+"\n"],{type:"application/json"}));
    const a=document.createElement("a");
    a.download="ithaca-"+key+"-"+plan.slots+"-slots.json";
    a.href=url;
    a.click();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  });
  html("digests",Object.entries({source:data.source,...data.archives,replay:data.replay}).map(([name,hash])=>
    '<p><strong>'+name+'</strong> <code>'+hash+'</code></p>').join(""));
  nodes(".refs a").forEach(el=>{el.target="_blank";el.rel="noopener noreferrer";});
  showScope("joint");
  audit();
})();
