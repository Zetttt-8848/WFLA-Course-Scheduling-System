"use strict";
(() => {
  const data = JSON.parse(document.getElementById("data").textContent);
  const $ = id => document.getElementById(id);
  const fmt = x => x == null ? "Unknown" : x.toLocaleString("en-US",{maximumFractionDigits:2});
  const say = (id, value) => { $(id).textContent = value; };
  const plural = (n, text) => fmt(n)+" "+text+(n===1 ? "" : "s");
  const button = (txt, action) => {
    const b = document.createElement("button");
    b.type = "button"; b.textContent = txt;
    b.addEventListener("click", action); return b;
  };
  const element = (tag, txt, cls) => {
    const node = document.createElement(tag);
    if (txt != null) node.textContent = txt;
    if (cls) node.className = cls;
    return node;
  };
  const cell = (tr, val, head=false) => {
    const td = element(head ? "th" : "td");
    if (head) td.scope = "row";
    if (val instanceof Node) td.append(val); else td.textContent = val;
    tr.append(td); return td;
  };
  const pressed = (b, on) => b.setAttribute("aria-pressed", String(on));
  const controls = {
    blind:"Reference", published:"Published grid", coverage:"Coverage first",
    decomposed:"Decomposed", "balanced-1-1":"Balance 1 to 1",
    "balanced-2-1":"Balance 2 to 1", "balanced-1-2":"Balance 1 to 2"
  };
  const ruleNames = {"P":"Add only", "Q":"Allow swaps", "P+":"Add only with workload limits", "Q+":"Swaps with workload limits"};
  const criteria = {request_units:"Requests", mandatory_units:"Required units", credits:"Credits",
                    components:"Components", first_choice_units:"First choices"};
  const measures = {peak:"Peak load", adjacent_high:"Adjacent intense classes", high_same_day:"Extra intense classes on a day",
                    gap_minutes:"Time in gaps", class_minutes:"Class minutes", travel_minutes:"Travel minutes"};
  const part = {student:"Students", instructor:"Instructors"};
  const nameOf = g => g.axis==="year" ? "Year "+g.labels[0] : g.labels.join(" · Year ");
  const timeLabel = s => new Date(s+"T00:00:00Z").toLocaleDateString("en-US",{month:"short",day:"numeric",timeZone:"UTC"});
  const integerGap = (n,k) => Math.max(0,n-k);
  const issue = g => g.axis===data.focus[0] && g.labels[0]===data.focus[1];
  const isTrial = key => key.startsWith("group-");
  let item, ref, view, id, context, selection, focus, compareMode, rule, criterion;
  let lookup;
  const mode = () => rule+($("guard").checked?"+":"");
  const current = () => item.groups[selection];
  const ids = axis => item.groups.map((g,i)=>g.axis===axis?i:null).filter(v=>v!==null);

  function choices() {
    lookup = new Map();
    const opts = [];
    const addList = (label, entries) => {
      if (!entries.length) return;
      const group = element("optgroup"); group.label = label;
      for (const [code, title, key=code, mode=null, objective=null] of entries) {
        lookup.set(code, {title, key, mode, objective});
        group.append(new Option(title, code));
      }
      opts.push(group);
    };
    const attempts = Object.keys(item.plans).filter(isTrial);
    addList("Focus on one group", attempts.map(k=>{
      const group = item.groups.find(g=>g.total.plan===k);
      return [k, "Prioritize "+nameOf(group)];
    }));
    addList("Keep the timetable fixed", data.regimes.map(m=>[
      m+"-request_units",ruleNames[m],item.fixed[m].request_units.plan,m,"request_units"
    ]));
    addList("Other scheduling methods", data.methods.map(k=>[k,controls[k]]));
    for (const m of data.regimes) {
      addList(ruleNames[m]+" · maximize", Object.keys(criteria).filter(c=>c!=="request_units").map(c=>[
        m+"-"+c,ruleNames[m]+" · "+criteria[c].toLowerCase(),item.fixed[m][c].plan,m,c
      ]));
    }
    for (const key of ["plan","impactPlan"]) $(key).replaceChildren(...opts.map(g=>g.cloneNode(true)));
  }

  function comparison(code) {
    context = lookup.get(code);
    if (!context) throw Error("Unknown plan");
    view = item.plans[context.key];
    id = code;
    if (context.mode) {
      rule=context.mode[0]; criterion=context.objective; $("guard").checked=context.mode.endsWith("+");
    }
    $("plan").value = code; $("impactPlan").value=code;
    $("saved").textContent="";
    drawHero(); drawMethods(); drawWork(); drawRights(); drawGroups();
  }

  function setSchool(domain) {
    item = data.schools[domain]; ref = item.plans.blind;
    $("school").value = domain;
    say("schoolFull",item.name);
    $("highlight").checked=false;
    $("axis").value="major";
    compareMode="total"; rule="P"; criterion="request_units"; $("guard").checked=false;
    focus=item.groups.find(issue);
    selection=focus ? item.groups.indexOf(focus) : ids("major")[0];
    choices();
    buildGroupButtons(); buildTables();
    const initial = domain===data.default ? focus.total.plan : "published";
    comparison(initial);
  }

  function drawHero() {
    const n=item.summary.N, k=ref.count[0], next=view.count[0];
    const gained=view.gained[0], lost=view.lost[0], switchers=gained+lost;
    say("before",fmt(k)); say("after",fmt(next));
    $("target").replaceChildren(element("span",fmt(n)+" students"),element("span",fmt(item.summary.target)+" for 95%"));
    say("gained",fmt(gained)); say("lost",fmt(lost));
    say("both",fmt(k-lost)); say("neither",fmt(n-k-gained));
    $("highlight").disabled = !switchers;
    if (!switchers) $("highlight").checked=false;
    const gap = integerGap(item.summary.target, next);
    const outcome = gap ? fmt(gap)+" short of the 95% target." : "The selected plan meets the numeric target.";
    const move = switchers===0 ? "Everyone keeps the same completion status." :
      k===next ? "Same total. "+fmt(switchers)+" students change status." :
      fmt(gained)+" gain a full schedule and "+fmt(lost)+" lose one.";
    say("takeaway",move+" "+outcome);
    if (isTrial(id)) {
      const g=item.groups.find(x=>x.total.plan===id);
      say("lead",nameOf(g)+" goes from "+g.K+" to "+view.count[g.index]+" full schedules out of "+g.N+". Who gives up a place?");
      say("planInfo","This alternative protects the total number of full schedules. It can change who gets one.");
    } else if (context.mode) {
      const plus = view.totals.request_units-ref.totals.request_units;
      say("lead",plus ? plural(plus,"extra request")+" fit. How many more students finish with every requirement met?" :
        "Keep the timetable fixed and protect students with full schedules. What can still change?");
      say("planInfo","Maximize "+criteria[criterion].toLowerCase()+". "+(mode().endsWith("+") ?
        "Personal workload limits also apply." : "Only students with incomplete schedules can receive changes."));
    } else {
      say("lead","Compare two plans for the same "+n+" students. A full schedule includes every required course, component and credit.");
      say("planInfo",({blind:"The reference is shown on both sides. Its solver receives no suggested timetable.",
        published:"The simulated starting grid fixes class placements. The reference can choose new placements.",
        coverage:"This method gives priority to complete schedules.",decomposed:"This method solves placement and student allocation in stages."})[id] ||
        "The ratio weights student and instructor comfort, in that order.");
    }
    say("planFull",context.title);
    say("context",item.school+" · "+context.title);
    $("reset").disabled=item.school===data.default && id===focus.total.plan && $("axis").value==="major" &&
      current()===focus && compareMode==="total" && !$("highlight").checked && mode()==="P" && criterion==="request_units";
    paint();
  }

  function paint() {
    // Each pair of marks has the same position in this comparison. No identity
    // is stored or implied across comparisons. Sizes never encode a rate.
    const chart=$("chart"), g=chart.getContext("2d");
    const n=item.summary.N, lost=view.lost[0], gained=view.gained[0];
    const together=ref.count[0]-lost;
    const cols=16, rows=Math.ceil(n/cols), size=30, w=cols*size;
    chart.width=2*w+68; chart.height=rows*size+8;
    const dim=$("highlight").checked;
    for (let i=0;i<n;i++) {
      const type=i<together ? "kept" : i<together+lost ? "lost" : i<together+lost+gained ? "gained" : "neither";
      const x=(i%cols+.5)*size, y=(Math.floor(i/cols)+.5)*size+4;
      for (let side=0;side<2;side++) {
        const cx=x+side*(w+68);
        g.fillStyle=type==="kept" ? "#143e42" : type==="lost" ? "#b24e25" : "#13775a";
        const filled=type==="kept" || (side===0 && type==="lost") || (side===1 && type==="gained");
        const quiet=dim && (type==="kept" || type==="neither");
        if (quiet) g.fillStyle="#d9e2df";
        g.beginPath();
        if(type==="lost" || type==="gained") g.roundRect(cx-11,y-11,22,22,4);
        else g.arc(cx,y,11,0,Math.PI*2);
        if (filled) g.fill();
        else {
          g.lineWidth=type==="neither" ? 3 : 3.8;
          g.strokeStyle=type==="neither" ? (quiet ? "#e1e8e5":"#849995") : g.fillStyle;
          g.stroke();
        }
      }
    }
    chart.setAttribute("aria-label",together+" students have full schedules in both plans. "+
      lost+" lose a full schedule. "+gained+" gain one. "+(n-together-lost-gained)+" have neither.");
  }

  function buildGroupButtons() {
    const list=$("groupRows"); list.replaceChildren();
    for(const i of ids($("axis").value)){
      const row=item.groups[i];
      const b=button("",()=>{selection=i; drawGroups(); drawHero();});
      b.className="rate"; b.dataset.index=i;
      const name=element("span",nameOf(row),"name");
      const prior=element("span","","value");
      const result=element("strong","","bound");
      const track=element("span",null,"track"); track.append(element("i"));
      b.append(name,prior,result,track); list.append(b);
    }
  }

  function drawGroups() {
    const s=item.summary, n=s.N, k=s.old_verified_K;
    const cap=item.capacity.find(r=>r[0]==="Core" && r[1]==="LEC");
    const gap=integerGap(s.target,k);
    say("ceiling",gap ?
      "Individually, "+item.groups[0].H+" students could finish. Together they can complete at most "+s.raw+
      " schedules. The 95% target requires "+s.target+"." :
      "The reference already gives every one of the "+n+" simulated students a full schedule. Each group starts at its ceiling.");
    say("why",gap && cap ?
      "Every complete schedule requires a core lecture. At most "+cap[2]+" places fit on any compatible timetable. The other "+
      item.statuses.partial+" students have partial schedules." :
      "Matching a total still leaves room for different course choices and teaching loads.");
    for(const b of $("protect").children) pressed(b,b.dataset.mode===compareMode);
    say("scope",({total:"Keep the same total number of full schedules. The recipients can change.",
      people:"Keep every previously complete student’s entire enrollment.",
      others:"Keep the total and prevent any other group’s full count from falling."})[compareMode]);
    const picked=current(), limit=picked[compareMode], gapGroup=limit.maximum-picked.K;
    say("maximum",nameOf(picked)+" can reach "+limit.maximum+" of "+picked.N+".");
    const winning=item.plans[limit.plan];
    const price=winning.lost[0];
    const claim=gapGroup ?
      "That is "+gapGroup+" more than the reference. In this plan, "+price+" students across the roster lose a full schedule. "+
      "Fulfilled requests change from "+ref.totals.request_units+" to "+winning.totals.request_units+"." :
      "The reference already reaches this limit.";
    say("explain",claim+" The group needs "+picked.target+" for 95%.");
    say("tryGroup",limit.plan==="blind" ? "Show the reference" : "Compare that plan");
    say("tryFromList",limit.plan==="blind" ? "Show the reference" : "Compare the best plan");
    say("selectedGroup",nameOf(picked)+" · "+picked.target+" needed for 95%. "+
      (gapGroup ? "Its best plan costs "+price+" students across the roster their full schedules." :
                 "The reference reaches this limit."));
    for(const b of $("groupRows").children){
      const r=item.groups[Number(b.dataset.index)], cap=r[compareMode].maximum;
      pressed(b,r===picked);
      b.querySelector(".value").textContent=r.K+" → "+view.count[r.index];
      b.querySelector(".bound").textContent=cap+" / "+r.N;
      b.querySelector("i").style.width=(100*cap/r.N)+"%";
      b.setAttribute("aria-label",nameOf(r)+". Reference "+r.K+". Comparison "+view.count[r.index]+
        ". Best "+cap+" of "+r.N+". Target "+r.target+".");
    }
    const gains=compareMode==="total"?s.A_can_gain:compareMode==="others"?s.others_can_gain:0;
    say("groupNote",s.below+" of "+s.nominal+" groups fall short in the reference. "+
      (gains ? gains+" could each gain on a separate timetable." : "No group can gain under this rule."));
  }

  function buildTables() {
    $("methodRows").replaceChildren(); $("fixedRows").replaceChildren();
    for (const key of Object.keys(criteria)) {
      const b=button(criteria[key],()=>comparison(mode()+"-"+key));
      b.dataset.code=key;
      const tr=element("tr"); cell(tr,b,true); cell(tr,fmt(ref.totals[key])); cell(tr,"");
      $("fixedRows").append(tr);
    }
    for(const key of data.methods) {
      const p=item.plans[key];
      const b=button(controls[key],()=>comparison(key));
      b.dataset.method=key;
      const tr=element("tr");cell(tr,b,true); cell(tr,p.count[0]);cell(tr,p.gained[0]);cell(tr,p.lost[0]);
      $("methodRows").append(tr);
    }
  }

  function drawRights() {
    const m=mode(), bounds=item.fixed[m], checked=bounds[criterion], p=item.plans[checked.plan];
    for (const b of $("switch").children) pressed(b,b.dataset.rule===rule);
    const ruleText=rule==="P" ?
      "Keep every enrolled course and section. Add only missing requests." :
      "Allow hypothetical swaps of unissued choices. Keep signed items and each student’s academic totals.";
    say("ruleHelp",ruleText+($("guard").checked ?
      " Also preserve meeting counts and class minutes, and prevent increases in daily peak load or gaps." :
      " A student’s daily load may increase."));
    for (const tr of $("fixedRows").children) {
      const b=tr.querySelector("button"), k=b.dataset.code;
      pressed(b,k===criterion);tr.classList.toggle("selected",k===criterion);
      tr.lastElementChild.textContent=fmt(bounds[k].maximum);
    }
    const previous=ref.totals[criterion], now=checked.maximum, added=now-previous;
    say("partial",criteria[criterion]+(added ? " rise from "+fmt(previous)+" to "+fmt(now)+"." :
      " stay at "+fmt(previous)+"."));
    const effects = p.people, higher=p.student.trends.peak.higher;
    const swap=effects.partial_exchange ? " "+effects.partial_exchange+" involve a swap." : "";
    say("consequence",added ? plural(effects.partial_changed,"partial schedule")+" change."+swap+
      " "+higher+" students have a higher daily peak. Nobody gains a full schedule." :
      "The reference already achieves the maximum under these rules. No further full schedule is possible.");
    say("tryFixed",added ? "See this plan’s workload" : "See the reference workload");
  }

  function drawMethods() {
    const s=item.summary;
    const baseline=item.plans.published;
    const diff=ref.count[0]-baseline.count[0];
    say("controlNote",diff ?
      "On the published grid, "+baseline.gained[0]+" students gain a full schedule and "+
        baseline.lost[0]+" lose one. That leaves "+diff+" fewer complete schedules." :
      "The published grid and the reference have the same total. "+(baseline.gained[0]+baseline.lost[0])+" students change completion status.");
    say("refNote","Current comparison · "+context.title+". "+view.count[0]+" of "+s.N+" have a full schedule.");
    const r=item.reference;
    const a=ref.totals, b=view.totals;
    $("academic").replaceChildren(table("Outcomes for the same roster",["Requests","Reference","Comparison"],[
      ["Met out of "+r.choice_total,a.request_units,b.request_units],
      ["First choices",a.first_choice_units,b.first_choice_units],
      ["Approved alternatives",a.request_units-a.first_choice_units,b.request_units-b.first_choice_units],
      ["Required units out of "+r.required,a.mandatory_units,b.mandatory_units]
    ]));
    say("auditStatus","Synthetic audit · "+view.hard_violations+" hard violations in the comparison. Campus-wide violations remain unknown.");
    say("resourceNote","The reference uses "+r.teachers_used+" of "+ref.instructor.n+" instructors and opens "+r.open_count+" sections.");
    say("calendarName",item.name);
    const d=item.dates;
    say("calendarDates",timeLabel(d.first)+" – "+timeLabel(d.last)+", 2026 · "+d.system+
      " · "+item.split+" set. "+d.assumed+" of "+d.templates+" time patterns assumed."+
      (d.inferred_end ? " The end date was inferred." : ""));
    for(const b of $("methodRows").querySelectorAll("button")) {
      const active=id===b.dataset.method;
      pressed(b,active);
      b.closest("tr").classList.toggle("selected",active);
    }
  }

  function table(title, headings, rows) {
    const t=element("table");
    t.append(element("caption",title));
    const head=t.createTHead().insertRow();
    for(const h of headings) {
      const th=element("th",h); th.scope="col"; head.append(th);
    }
    const body=t.createTBody();
    for (const [label,...numbers] of rows) {
      const tr=body.insertRow();cell(tr,label,true);
      for(const n of numbers)cell(tr,fmt(n));
    }
    return t;
  }

  function drawWork() {
    const grid=$("peopleRows");
    grid.replaceChildren();$("distribution").replaceChildren();$("measures").replaceChildren();
    say("direction",item.school+" · Reference compared with "+context.title+". Counts include everyone with partial schedules.");
    for(const role of Object.keys(part)) {
      const title=part[role], a=ref[role], b=view[role], changes=b.trends.peak;
      const heading=element("div",null,"line");
      heading.append(element("h3",title),element("span",b.n+" people","muted"));
      const panel=element("div",null,"workCard");
      const amount=element("p",null,"big");
      amount.append(element("strong",fmt(changes.higher)),document.createTextNode(" with a higher daily peak"));
      const series=element("div",null,"segments");series.setAttribute("aria-hidden","true");
      const legend=element("div",null,"legend");
      for(const [key,label,n] of [["lower","Lower",changes.lower],["stable","Same",b.n-changes.higher-changes.lower],["higher","Higher",changes.higher]]) {
        const seg=element("span",null,key);
        seg.style.width=(100*n/b.n)+"%"; series.append(seg);
        const text=element("span",label+" ","label "+key);text.append(element("strong",n));legend.append(text);
      }
      const peak=element("div",null,"line peak");
      peak.append(element("span","Peak load · P95"),element("strong",fmt(a.peak.p95)+" → "+fmt(b.peak.p95)));
      const missing=role==="student" ? "Homework time is unknown for "+b.missing.homework_minutes+" students." :
        "Preparation time is unknown for "+b.missing.prep_minutes+" instructors and grading time for "+b.missing.grading_minutes+".";
      panel.append(heading,amount,series,legend,peak,element("p",missing,"muted")); grid.append(panel);
      $("distribution").append(table(title+" · daily peak load",["Statistic","Reference","Comparison"],
        [["mean","Mean"],["median","Median"],["p90","P90"],["p95","P95"]].map(([key,label])=>[label,a.peak[key],b.peak[key]])));
      $("measures").append(table(title+" · people changing",["Term measure","Lower","Same","Higher"],
        Object.keys(measures).map(k=>{
          const v=b.trends[k];return [measures[k],v.lower,b.n-v.lower-v.higher,v.higher];
        })));
    }
    const person=view.student.trends, teacher=view.instructor;
    let note=fmt(person.adjacent_high.higher)+" students have more intense classes back to back. "+
       fmt(person.gap_minutes.higher)+" have more time between classes.";
    if(teacher.peak.p95<ref.instructor.peak.p95 && teacher.trends.peak.higher) {
      note="Instructor P95 falls, yet "+teacher.trends.peak.higher+" instructors carry a higher peak.";
    } else if (view.student.peak.p95===ref.student.peak.p95 && person.peak.higher) {
      note="Student P95 stays at "+fmt(view.student.peak.p95)+", even as "+person.peak.higher+" students take on a higher peak.";
    }
    say("workNote",note);
    const harmed=view.fewer_mandatory;
    const affected=view.student.trends.adjacent_high.higher;
    const detail=view.lower ?
      "The number of full schedules falls in "+view.lower+" groups. "+harmed+" students receive fewer required units." :
      "No group’s completion count falls.";
    const more=affected ? " "+affected+" students have more back-to-back intense classes." : "";
    say("trade",detail+(note.startsWith("Instructor") || note.startsWith("Student") ? more : ""));
  }

  function save() {
    const file={
      evidence_type:data.evidence_type, term:data.term, pass_95:null, releases:data.releases,
      direction:"From reference (blind) to the selected comparison. All people and assignments are synthetic.",
      comparison:{choice:id,display:context.title,witness:context.key},
      group:{axis:current().axis,labels:current().labels,protection:compareMode,limit:current()[compareMode]},
      fixed_timetable:{regime:mode(),criterion,limit:item.fixed[mode()][criterion]},
      caveat:"Group maxima and fixed-timetable objectives are separate. Do not pool separate schedules.",
      school:item
    };
    const link=element("a");
    const url=URL.createObjectURL(new Blob([JSON.stringify(file,null,2)+"\n"],{type:"application/json"}));
    link.href=url;link.download="synthetic-"+item.school+"-"+id+".json";
    document.body.append(link);link.click();link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1500);
    say("saved","Download requested for "+item.school+" · "+context.title+".");
  }

  const schools=Object.values(data.schools);
  for (const x of schools.sort((a,b)=>a.name.localeCompare(b.name,"en"))) {
    $("school").add(new Option(x.name,x.school));
  }
  const transfer=schools.filter(x=>x.split==="transfer").length;
  say("scopeCount","This study reuses "+schools.length+" calendar profiles, with "+(schools.length-transfer)+
    " development cases and "+transfer+" previously observed transfer cases. No new holdout was tested.");
  $("school").addEventListener("change",e=>setSchool(e.target.value));
  for(const id of ["plan","impactPlan"]) $(id).addEventListener("change",e=>comparison(e.target.value));
  $("highlight").addEventListener("change",drawHero);
  $("reset").addEventListener("click",()=>setSchool(data.default));
  $("axis").addEventListener("change",e=>{
    const indices=ids(e.target.value);
    selection=indices.find(i=>item.groups[i].K<item.groups[i].target) ?? indices[0];
    buildGroupButtons();drawGroups();drawHero();
  });
  for (const b of $("protect").children) b.addEventListener("click",()=>{
    compareMode=b.dataset.mode; drawGroups();drawHero();
  });
  $("tryGroup").addEventListener("click",()=>comparison(current()[compareMode].plan));
  $("tryFromList").addEventListener("click",()=>comparison(current()[compareMode].plan));
  for(const b of $("switch").children) b.addEventListener("click",()=>{
    rule=b.dataset.rule;comparison(mode()+"-"+criterion);
  });
  $("guard").addEventListener("change",()=>comparison(mode()+"-"+criterion));
  $("tryFixed").addEventListener("click",()=>comparison(mode()+"-"+criterion));
  $("save").addEventListener("click",save);
  setSchool(data.default);
})();
