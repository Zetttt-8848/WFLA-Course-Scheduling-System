'use strict';

// No lookup by person or class. Every number below is an aggregate published by the two studies.
(() => {
  const $ = id => document.getElementById(id);
  const text = (id, copy) => { $(id).textContent = copy; };
  const make = (tag, cls, value) => {
    const item = document.createElement(tag);
    if (cls) item.className = cls;
    if (value !== undefined) item.textContent = value;
    return item;
  };
  const fmt = n => n.toLocaleString('en-US');
  const pct = (a,b) => (100*a/b).toFixed(2)+'%';
  const people = n => fmt(n)+(n===1 ? ' person' : ' people');
  const count = n => fmt(n)+(n===1 ? ' class' : ' classes');
  const caption = id => id === 'any' ? 'All loads' : id.replace('-','–')+' classes';
  const study = JSON.parse($('data').textContent);
  const {budgets, graphs, groups} = study;
  const state = {scope:'joint', band:'any', limit:budgets.indexOf(20), unit:'registrations', probe:31, active:0};
  const source = () => graphs[state.scope];
  const entry = () => source().paired[budgets[state.limit]];
  const probe = () => source().probes.find(p => p.slots === state.probe);
  const press = (field, key) => $(field).querySelectorAll('button').forEach(b =>
    b.setAttribute('aria-pressed', String(b.dataset[key] === state[key])));

  function svg(tag, attrs, copy) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key, value);
    if (copy!==undefined) node.textContent=copy;
    return node;
  }

  function strands(r) {
    const root=$('strands');
    const {gained:g,lost:l,prior,after}=r;
    const both=prior-g;
    const total=prior+l;
    const sentence=fmt(g)+' gained a clear schedule, '+fmt(both)+' had a clash in both, and '+
      fmt(l)+' lost a clear schedule.';
    root.setAttribute('aria-label',sentence);
    root.replaceChildren(svg('title',{},sentence));
    if (!total) {
      root.append(svg('path',{d:'M 0 83 H 117 M 403 83 H 520',stroke:'#94b5a9','stroke-width':1.5}),
        svg('text',{x:260,y:91,fill:'#13775a','text-anchor':'middle','font-size':23,
          'font-family':'Georgia,serif'},'No clashes in either plan'));
      return;
    }

    // On the left, gains and persistent conflicts form the affected bar.
    // On the right, only persistent conflicts and losses form that bar.
    // Each strip has the exact same scale on both sides.
    const unit = 132/total;
    const gap=24;
    const left = [5, 5+g*unit, 5+prior*unit+gap];
    const right = [5, 5+g*unit+gap, 5+prior*unit+gap];
    const weights = [g,both,l];
    const colors=['#178163','#7b969b','#b35a31'];
    const defs=svg('defs',{});
    root.append(defs);
    for (let i=0; i<3; i++) {
      const a=left[i], b=right[i], h=unit*weights[i];
      if (!weights[i]) continue;
      const id='tint-'+i;
      const grad=svg('linearGradient',{id,x1:'0%',x2:'100%',y1:'0%',y2:'0%'});
      const opacity=[[0.53,0.97],[0.49,0.64],[0.92,0.55]][i];
      opacity.forEach((alpha,n) => grad.append(svg('stop',{offset:n*100+'%',
        'stop-color':colors[i],'stop-opacity':alpha})));
      defs.append(grad);
      const path='M 9 '+a+' C 207 '+a+' 313 '+b+' 511 '+b+' V '+(b+h)+
        ' C 313 '+(b+h)+' 207 '+(a+h)+' 9 '+(a+h)+' Z';
      root.append(svg('path',{d:path,fill:'url(#'+id+')'}));
    }
    const segments=[
      [0,5,prior,'#153e43'], [0,left[2],l,colors[2]],
      [511,5,g,colors[0]], [511,right[1],after,'#153e43']
    ];
    for (const [x,y,v,fill] of segments) {
      if (v) root.append(svg('rect',{x,y,width:9,height:v*unit,fill,rx:Math.min(2,v*unit/2)}));
    }
    const label = (x,y,align,value,color) => root.append(svg('text',{
      x,y,'text-anchor':align,fill:color,'font-family':'Arial,sans-serif',
      'font-size':14,'font-weight':600},value));
    if (g) label(518,5+g*unit+16,'end','Now clear','#106648');
    if (l) label(2,5+prior*unit+16,'start','Was clear','#98421f');
  }

  function compare() {
    const {band,limit,scope}=state;
    const graph=source(), pop=graph.population;
    const records=entry(), r=records[band], n=budgets[limit];
    const net=r.prior-r.after, always=r.people-r.prior-r.lost;
    $('slots').value=String(limit);
    $('slots').setAttribute('aria-valuetext',n+' time slots, test '+(limit+1)+' of '+budgets.length);
    $('less').disabled=limit===0;
    $('more').disabled=limit===budgets.length-1;
    $('band').value=band;
    $('reset').disabled=band==='any';
    press('scope','scope');
    text('budget',n);
    for (const field of ['prior','after','gained','lost']) text(field,fmt(r[field]));
    text('same',fmt(r.prior-r.gained));
    strands(r);
    const change = net===0 ? 'The same number of people have a clash.' :
      fmt(Math.abs(net))+(net>0?' fewer':' more')+
      (Math.abs(net)===1?' person has':' people have')+' a clash.';
    const switched = r.gained+r.lost;
    text('narrative',change+' '+(switched?people(switched)+' changed status.':'Nobody changed status.'));
    text('always',fmt(always)+' of '+people(r.people)+' stayed clear in both plans.'+
      (r.prior+r.lost?' Only people with a clash in either plan appear in the flows.':''));
    text('scopeText',fmt(pop.registrations)+' registrations · '+people(pop.people)+' · '+
      count(pop.classes)+(scope==='joint'?' across all levels':', including pre-baccalaureate continuing education'));

    const worst=groups.slice(1).reduce((w,key) =>
      records[key].after*records[w].people>records[w].after*records[key].people ? key:w,groups[1]);
    const target=records[worst];
    text('groupText',records.any.after ?
      'At '+n+' slots, '+pct(target.after,target.people)+' of those with '+caption(worst)+
      ' still have a clash. Across all loads, the share is '+pct(records.any.after,records.any.people)+'.' :
      'The people-first plan leaves no clash across any of the four registration groups at '+n+' slots.');
    text('ratesContext','People first · '+n+' slots · '+(scope==='joint'?'all levels':'undergraduate group'));
    $('rateBars').querySelectorAll('button').forEach(button=>{
      const k=button.dataset.band, row=records[k];
      button.setAttribute('aria-pressed', String(k===band));
      button.querySelector('.ratio').textContent=fmt(row.after)+' / '+fmt(row.people);
      button.querySelector('b').textContent=pct(row.after,row.people);
      button.querySelector('i').style.width=100*row.after/row.people+'%';
    });
    const omit=study.removal['people/'+n][band];
    text('omission',caption(band)+' · With all levels present, '+fmt(omit.prior)+' of '+people(omit.people)+
      ' have a clash. With other levels removed, '+fmt(omit.after)+' remain affected. '+
      fmt(omit.gained)+' gain a clear plan and '+fmt(omit.lost)+' lose one.');
    text('pairA',fmt(r.pairs[0]));
    text('pairB',fmt(r.pairs[1]));
    text('onSelect',band==='any'?
      'Select a row to see its gains and losses. Each bar uses the full headcount of that group.':
      caption(band)+' · '+fmt(r.gained)+' gained a clear schedule. '+fmt(r.lost)+' lost one. '+
      fmt(r.prior-r.gained)+' had a clash in both plans.');
    text('pairText',caption(band)+' · A person with three simultaneous classes contributes three pairs. '+
      'That person counts just once in the affected headcount. Neither search proves an optimum.');
  }

  function rates() {
    for (const key of groups.slice(1)) {
      const button = make('button','rate');
      button.type='button';
      button.dataset.band=key;
      button.setAttribute('aria-controls','strands narrative pairA pairB omission');
      const line=make('span','line'), value=make('span','score');
      value.append(make('span','ratio'),document.createTextNode(' '),make('b'));
      line.append(make('span','name',caption(key)),value);
      const background=make('span','track');
      background.append(make('i'));
      button.append(line,background);
      button.addEventListener('click',()=>{
        state.band = state.band===key?'any':key;
        compare();
      });
      $('rateBars').append(button);
    }
  }

  function focusSlot(index, focus=false) {
    const p=probe();
    state.active=Math.min(p.slots-1,Math.max(0,index));
    $('previous').disabled=state.active===0;
    $('next').disabled=state.active===p.slots-1;
    [...$('occupancy').children].forEach((b,i)=>{
      const current=i===state.active;
      b.tabIndex=current?0:-1;
      b.setAttribute('aria-pressed',String(current));
      if (focus && current) b.focus({preventScroll:true});
    });
    text('detail','Slot '+(state.active+1)+' · '+fmt(p.registrations[state.active])+
      ' registrations · '+count(p.classes[state.active]));
  }

  function occupancy() {
    const p=probe(), arr=p[state.unit], n=p.slots, scale=Math.max(...arr);
    press('units','unit');
    $('occupancy').replaceChildren();
    const label=state.unit==='classes'?'classes':'registrations';
    text('tableTitle',n+' time slots · '+(state.scope==='joint'?'All levels':'Undergraduate group'));
    $('allSlots').replaceChildren();
    for (let i=0;i<n;i++) {
      const button=make('button'), ink=make('i');
      button.type='button';
      const name='Slot '+(i+1)+', '+fmt(p.registrations[i])+' registrations and '+count(p.classes[i]);
      button.setAttribute('aria-label',name);
      button.title=name;
      button.addEventListener('click',()=>focusSlot(i));
      button.addEventListener('focus',()=>focusSlot(i));
      button.addEventListener('pointerenter',e=>{
        if (e.pointerType==='mouse' && !$('occupancy').contains(document.activeElement)) focusSlot(i);
      });
      button.addEventListener('keydown',event=>{
        const targets={ArrowRight:i+1,ArrowLeft:i-1,ArrowDown:i+1,ArrowUp:i-1,Home:0,End:n-1};
        if (Object.hasOwn(targets,event.key)) {
          event.preventDefault();
          focusSlot(targets[event.key],true);
        }
      });
      ink.style.height=(100*arr[i]/scale)+'%';
      button.append(ink);
      $('occupancy').append(button);
      const tr=make('tr'), k=make('th','',i+1);
      k.scope='row';
      tr.append(k,make('td','',fmt(p.registrations[i])),make('td','',fmt(p.classes[i])));
      $('allSlots').append(tr);
    }
    focusSlot(arr.indexOf(scale));
    text('barHint',n+' slots · Bar height shows '+label+'.');
    let notes;
    if (state.unit==='registrations') {
      notes='Splitting all registrations evenly needs at least '+fmt(p.peakFloor)+
        ' in one slot. The busiest slot went from '+fmt(p.unbalanced)+' to '+fmt(p.peak)+'. '+
        (p.even?'The largest and smallest slots differ by at most one registration.':
         'Some slots carry more registrations than others.');
    } else {
      notes='The busiest slot holds '+count(scale)+'. Their enrollments can differ. '+
        'The search tries to spread registrations, so class counts can remain uneven.';
    }
    text('meaning',notes+' Each bar starts at zero and scales to this run’s peak. '+
      'A slot is an abstract label, with no room or instructor assigned.');
  }

  function renderProbe() {
    const p = probe(), g = source(), joint=state.scope==='joint';
    text('interval','For '+(joint?'all levels':'the undergraduate group')+', the smallest conflict-free '+
      'schedule found uses '+g.upper+' slots. At least '+g.lower+' are necessary because that many '+
      'classes all share people pairwise. The exact minimum remains open.');
    for (const b of $('palettes').children) {
      b.setAttribute('aria-pressed',String(Number(b.dataset.n)===state.probe));
    }
    const result=make('strong','',p.clear?
      'All '+people(g.population.people)+' are clear in this projection.' :
      people(p.people)+(p.people===1?' still has':' still have')+' a clash in this run.');
    $('probeSummary').replaceChildren(result,document.createTextNode(
      'Overlapping class pairs went from '+fmt(p.initialEdges)+' to '+fmt(p.edges)+
      '. '+fmt(p.gained)+' gained a clear schedule and '+fmt(p.lost)+' lost one.'+
      (p.clear?'':' A remaining clash does not rule out a better schedule.')));
    const jointNote = 'With 30 slots, the search stopped with one clashing class pair affecting seven people. '+
      'At 31 slots, it found a clear arrangement. These two runs alone do not prove that 31 is necessary.';
    const bracketNote = 'The first search found a clear arrangement in 21 slots for this group. In the '+
      'second search, 21 slots left 294 people with clashes, and even 24 left 26. A different ordering can '+
      'lose a solution already in hand. Both results are preserved.';
    text('controlText',joint?jointNote:bracketNote);
    occupancy();
  }

  function palettes() {
    const container=$('palettes');
    container.replaceChildren();
    for (const item of source().probes) {
      const button=make('button','',item.slots);
      button.type='button';
      button.dataset.n=item.slots;
      button.setAttribute('aria-label',item.slots+' slots, '+fmt(item.people)+' affected');
      button.addEventListener('click',()=>{
        state.probe=item.slots;
        renderProbe();
      });
      container.append(button);
    }
    renderProbe();
  }

  function changeLimit(index) {
    state.limit=Math.max(0,Math.min(budgets.length-1,index));
    compare();
  }
  $('less').addEventListener('click',()=>changeLimit(state.limit-1));
  $('previous').addEventListener('click',()=>focusSlot(state.active-1));
  $('next').addEventListener('click',()=>focusSlot(state.active+1));
  $('more').addEventListener('click',()=>changeLimit(state.limit+1));
  $('slots').min=0;
  $('slots').max=budgets.length-1;
  $('slots').addEventListener('input',event=>changeLimit(+event.target.value));
  $('scope').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{
    if (state.scope===b.dataset.scope) return;
    state.scope=b.dataset.scope;
    state.probe=source().upper;
    compare();
    palettes();
  }));
  $('units').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{
    state.unit=b.dataset.unit;
    occupancy();
  }));
  $('band').addEventListener('change',event=>{
    state.band=event.target.value;
    compare();
  });
  $('reset').addEventListener('click',()=>{
    state.band='any';
    compare();
  });
  $('download').addEventListener('click',()=>{
    const a=make('a');
    const blob=new Blob([JSON.stringify(study,null,2)+'\n'],{type:'application/json'});
    a.href=URL.createObjectURL(blob);
    a.download='cornell-registration-comparisons.json';
    document.body.append(a);
    a.click();
    a.remove();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  });
  rates();
  compare();
  palettes();
})();
