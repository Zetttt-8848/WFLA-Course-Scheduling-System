'use strict'

const get = id => document.getElementById(id)
const data = JSON.parse(get('records').textContent)
const {blocks,rooms,buildings} = data
const {describe,match,code,blocked,denials,flattened,exportView,when,time,policies,roomName} = makeModel(data)
const fmt = v => v.toLocaleString('en-US')
const amount = (v,noun) => fmt(v)+' '+noun+(v===1?'':'s')
const size = n => n ? fmt(n)+' places' : 'Size unknown'
const titleCase = s => s.slice(0,1).toUpperCase()+s.slice(1)
const reasons = {
  no_action:'No repair requested', all_closed:'All sites closed', origin_closed:'Building unavailable',
  joint_search:'Competing bookings', no_equivalent:'No equivalent room', uncertain_dates:'Dates unknown',
  prior_booking:'Prior bookings', closed_or_out_of_scope:'Outside this search'
}
const nPerPage = 6
let scope='b', mode=2, view, selected, visible=[], page=0, historyBlock=null

function element(tag,cls,text) {
  const node = document.createElement(tag)
  if (cls) node.className = cls
  if (text!==undefined) node.textContent = text
  return node
}
function addOption(id,name,value) { get(id).add(new Option(name,String(value))) }
function button(cls,handler) {
  const b=element('button',cls)
  b.type='button'
  b.addEventListener('click',handler)
  return b
}
function radio(group,property,val) {
  get(group).querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[property]===String(val))))
}
function key() {
  return scope==='all'?'all':scope+(scope==='b'?get('building').value:get('room').value)
}
function makeRooms() {
  get('room').replaceChildren()
  rooms.forEach((r,i)=>{
    if (r.b===Number(get('building').value)) addOption('room',r.number+' · '+size(r.capacity),i)
  })
}
function focusAt(node) {
  node.focus({preventScroll:true})
  node.scrollIntoView({block:'start',behavior:'instant'})
}
function jump() { focusAt(get('match')) }
function explain() {
  if (!mode) return 'No alternative room is assigned. Existing classes outside the closure stay in place.'
  if (scope==='all') return 'All '+rooms.length+' listed rooms close at once. There is no open destination.'
  if (scope==='b' && mode===1) return 'Every room in this building is closed. A same-building search cannot offer another room.'
  if (mode===1) return 'Only rooms in the same building may be used. Their previous bookings stay fixed.'
  return 'All other bookings stay fixed. Only rooms with matching type, size and available dates can be used.'
}
function makeLabels() {
  const n=view.trial.count
  const total=view.trial.minutes
  const section = view.place+' · '+policies[mode]
  for (const id of ['location','comparison-name']) get(id).textContent=section
  get('place').textContent=view.place
  get('rule').textContent=explain()
  get('rescued').textContent=n?fmt(view.moved)+' of '+fmt(n):'No dated blocks'
  get('unit').textContent=n?(n===1?'block moved':'blocks moved'):''
  get('minutes').textContent=n?fmt(view.kept)+' of '+fmt(total)+' room minutes preserved.':'No recovery rate can be calculated.'
  const message = !n?'Check the original listings before inferring availability.':
    view.lost ? fmt(view.lost)+(view.lost===1?' block has':' blocks have')+' no replacement.':
      'All dated blocks have a replacement at their original times.'
  const doubt = view.trial.pending
  get('exception').textContent=doubt ? message+' '+amount(doubt,'listing')+' with uncertain dates excluded.':message
  get('see').hidden=!n
  get('see').firstChild.nodeValue='Inspect the blocks '
  get('empty').hidden=!!n
  get('diagram-title').hidden=!n
  get('river').parentElement.hidden=!n
  get('match').disabled=!n
  get('result').disabled=!n
}

function filters() {
  get('result').replaceChildren()
  addOption('result','All blocks ('+fmt(view.trial.count)+')','any')
  addOption('result','Moved ('+fmt(view.moved)+')','moved')
  addOption('result','Without a room ('+fmt(view.lost)+')','lost')
  const counts = {}
  for (const r of view.records) if (r.cause) counts[r.cause]=(counts[r.cause]||0)+1
  for (const id of Object.keys(counts)) addOption('result',reasons[id]+' ('+fmt(counts[id])+')','why-'+id)
  for (const [b,n] of view.rank) addOption('result',buildings[b]+' ('+fmt(n)+')','d'+b)
  if (view.grouped.size) addOption('result',view.grouped.size+' other buildings','more')
}
function svg(tag,props) {
  const x=document.createElementNS('http://www.w3.org/2000/svg',tag)
  for (const [key,val] of Object.entries(props)) x.setAttribute(key,val)
  return x
}
function markRoute() {
  get('destinations').querySelectorAll('button').forEach(b=>{
    const on=b.dataset.route===get('result').value
    b.setAttribute('aria-pressed',String(on))
    if (on) b.setAttribute('aria-current','true')
    else b.removeAttribute('aria-current')
  })
}
function routes() {
  const river=get('river'), list=get('destinations'), rows=view.routes
  river.replaceChildren()
  list.replaceChildren()
  if (!rows.length) return
  const step=290/rows.length, scale=.71*step/Math.max(...rows.map(v=>v.n))
  let top=(290-view.trial.count*scale)/2
  river.append(svg('rect',{x:0,y:top,width:5,height:view.trial.count*scale,fill:'#173d42',rx:1}))
  const colors=['#086c5f','#267e72','#3f8d80','#73a99c','#54988c']
  rows.forEach((r,i)=>{
    const h=r.n*scale, center=step*(i+.5), y=center-h/2, lost=r.value==='lost'
    const color=lost?'#bf642e':colors[i]
    const path='M5 '+top+' C54 '+top+' 69 '+y+' 122 '+y+' v'+h+' C69 '+(y+h)+' 54 '+(top+h)+' 5 '+(top+h)+' Z'
    const shape=svg('path',{d:path,fill:color,'fill-opacity':lost ? 0.85 : 0.67})
    river.append(shape,svg('rect',{x:121,y:center-Math.max(4,h)/2,width:5,height:Math.max(4,h),fill:color,rx:1}))
    const pick=button('route'+(lost?' lost':''),()=>{
      get('match').value=''
      get('result').value=r.value
      filter()
      jump()
    })
    pick.dataset.route=r.value
    pick.setAttribute('aria-label',r.label+', '+amount(r.n,'block')+'. Inspect these blocks.')
    pick.append(element('span','',r.label),element('strong','',fmt(r.n)))
    const highlight = () => shape.setAttribute('fill-opacity','1')
    const reset = () => shape.setAttribute('fill-opacity',lost?'.85':'.67')
    pick.addEventListener('mouseenter',highlight)
    pick.addEventListener('focus',highlight)
    pick.addEventListener('mouseleave',reset)
    pick.addEventListener('blur',reset)
    list.append(pick)
    top+=h
  })
}
function dayView(b) {
  const node=element('div','term')
  const intervals=flattened(b), days=new Set(intervals.map(x=>x[0]))
  const h=element('div','term-head')
  h.append(element('h4','','Original meeting dates'),element('span','',amount(days.size,'day')+' · '+fmt(blocks[b].minutes)+' min'))
  const grid=element('div','cal')
  grid.setAttribute('role','img')
  grid.setAttribute('aria-label','Sixteen weeks, Monday to Sunday. '+days.size+' teaching dates from '+when(intervals[0][0])+' to '+when(intervals.at(-1)[0])+'.')
  grid.append(element('span'))
  for (let week=0;week<16;week++) {
    const weekStart=new Date(Date.parse(data.first+'T00:00:00Z')+week*7*86400000)
    const first=week===0 || weekStart.getUTCDate()<8
    grid.append(element('b','',first?['Aug','Sep','Oct','Nov','Dec'][weekStart.getUTCMonth()-7]:''))
  }
  const holidays = new Set([14,89,90,91,92,93,94,95,96,97])
  for (let day=0;day<7;day++) {
    grid.append(element('span','',['M','T','W','T','F','S','S'][day]))
    for (let week=0;week<16;week++) {
      const d=week*7+day
      const cls=d>107?'out':days.has(d)?'book':holidays.has(d)?'break':''
      const dot=element('i',cls)
      if (d<=107) dot.title=when(d)+(days.has(d)?' · '+intervals.filter(s=>s[0]===d).map(s=>time(s[1],s[2])).join(', '):holidays.has(d)?' · Break':'')
      grid.append(dot)
    }
  }
  const key=element('p','cal-legend')
  key.append(element('span','','Teaching date'),element('span','striped','Break'))
  const detail=element('details'), list=element('ul','date-list')
  list.tabIndex=0
  list.setAttribute('aria-label','All meeting times in campus local time')
  for (const [d,a,z] of intervals) {
    const item=element('li')
    item.append(element('span','',when(d)),element('span','',time(a,z)))
    list.append(item)
  }
  detail.append(element('summary','','All dates and times · local time'),list)
  node.append(h,grid,key,detail)
  return node
}
function roomBox(index,kind,title) {
  const box=element('div',kind)
  box.append(element('small','',title))
  if (index===null) {
    box.append(element('strong','','No replacement'),element('small','','Block unresolved'))
  } else {
    box.append(element('strong','',roomName(index)),element('small','',size(rooms[index].capacity)))
  }
  return box
}

function why(row) {
  const b=blocks[row.i], r=rooms[b.room]
  if (row.dest!==null) {
    const diff=rooms[row.dest].capacity-r.capacity
    const options=amount(row.eligible.length,'room')
    return ['Why it fits',titleCase(options)+' matched this block before competition. '+
      (diff?'The new room is larger by '+amount(diff,'place')+'. ':'Room size stays the same. ')+
      'Every dated interval fits around existing classes and the other moves in this case.']
  }
  const statements={
    no_action:'This comparison leaves the affected classes without an assigned replacement. Try the on-campus option to see what can move.',
    all_closed:'Every listed classroom is closed in this extreme scenario.',
    origin_closed:'Every room in the selected building is unavailable. Switch to an on-campus search to consider other buildings.',
    no_equivalent:'The directory contains no other room with a confirmed matching type and sufficient listed capacity.',
    uncertain_dates:'The otherwise suitable rooms have uncertain bookings. The study reserves them for the entire term.',
    prior_booking:'Every suitable room with known dates is already booked for at least one of these meeting times. Existing bookings cannot move.',
    closed_or_out_of_scope:'The individually available rooms are inside the closed area or outside the selected search.',
    joint_search:'This block has '+amount(row.eligible.length,'option')+' in isolation. Other moved blocks occupy those rooms in this solution. A different optimum might protect a different block.'
  }
  return [reasons[row.cause],statements[row.cause]]
}
function showDetails(row) {
  const detail=get('detail')
  detail.replaceChildren()
  const heading=element('h3','','')
  heading.id='selected-title'
  if (!row) {
    heading.textContent=view.trial.count?'No matching blocks':'No dated blocks'
    detail.append(heading,element('p','note',view.trial.count?'Change the course, room or filter to see another result.':'The observed calendar does not establish that the space is unused.'))
    return
  }
  const i=row.i, b=blocks[i], r=rooms[b.room]
  heading.textContent=b.labels.join(' · ')
  const pair=element('div','booked'), arrow=element('span','','→')
  arrow.setAttribute('aria-hidden','true')
  pair.append(roomBox(b.room,'','Original room'),arrow,roomBox(row.dest,row.dest===null?'lost':'kept','After closure'))
  detail.append(element('p','kicker','Block '+code(i)),heading,
    element('p','note',(r.kind||'Room type not recorded')+' · '+fmt(b.ug)+' minutes with course numbers 100–399'),pair)
  const [title,note]=why(row)
  detail.append(element('h4','',title),element('p','narrative',note))
  const alternatives=denials(row,view)
  if (alternatives.length) {
    const drawer=element('details','alternatives')
    const list=element('ul','blockers')
    list.tabIndex=0
    list.setAttribute('aria-label','One reason for each comparable destination')
    for (const z of alternatives) {
      const item=element('li')
      const name=element('strong','',roomName(z.room)+' · '+size(rooms[z.room].capacity))
      const status=z.reason==='another_move'?'Proposed move':'Existing class'
      const reason=z.reason==='dates_unknown'?'Some room reservations have no confirmed dates.':
        status+' · '+code(z.i)+' · '+blocks[z.i].labels.join(' / ')+' · '+when(z.day)+' · '+time(z.start,z.end)
      item.append(name,element('span','',reason))
      list.append(item)
    }
    drawer.append(element('summary','','Check '+amount(alternatives.length,'alternative room')),
      element('p','note','Every matching room in this search, with one conflict or a missing date for each. Times show the overlap.'),list)
    detail.append(drawer)
  }
  const conflict=blocked(row,view)
  if (conflict) {
    const {day,start,end,room,i:other}=conflict
    detail.append(element('p','note',roomName(room)+' is used by '+code(other)+' on '+when(day)+' from '+time(start,end)+'.'))
    const go=button('ghost',()=>{
      historyBlock={i,query:get('match').value,kind:get('result').value}
      get('match').value=''
      get('result').value='any'
      filter(other,true)
      focusAt(detail)
    })
    go.textContent='Inspect '+code(other)+' →'
    detail.append(go)
  } else if (historyBlock) {
    const go=button('ghost',()=>{
      const prev=historyBlock
      get('match').value=prev.query
      get('result').value=prev.kind
      filter(prev.i)
      focusAt(detail)
    })
    go.textContent='← Back to '+code(historyBlock.i)
    detail.append(go)
  }
  detail.append(dayView(i))
}
function showPage() {
  const list=get('items'), end=Math.min((page+1)*nPerPage,visible.length)
  const current=visible.slice(page*nPerPage,end)
  list.replaceChildren()
  if (visible.length===0) list.append(element('p','empty',view.trial.count?'No blocks match the current filters.':'There are no dated blocks for this closure.'))
  if (!current.some(x=>x.i===selected)) selected=current[0]?.i
  for (const r of current) {
    const b=blocks[r.i], moved=r.dest!==null
    const pick=button('item'+(moved?'':' lost'),()=>{
      selected=r.i
      historyBlock=null
      list.querySelectorAll('.item').forEach(x=>x.setAttribute('aria-pressed',String(x===pick)))
      showDetails(r)
      if (window.matchMedia('(max-width:940px)').matches) focusAt(get('detail'))
    })
    pick.dataset.id=String(r.i)
    pick.setAttribute('aria-pressed',String(selected===r.i))
    const names=element('span')
    names.append(element('strong','',b.labels.join(' · ')),
      element('small','',code(r.i)+' · Room '+rooms[b.room].number+' · '+fmt(b.minutes)+' min'))
    pick.append(names,element('span','',moved?'Moved':'Unplaced'))
    list.append(pick)
  }
  get('shown').textContent=visible.length?fmt(page*nPerPage+1)+'–'+fmt(end)+' of '+amount(visible.length,'block'):'0 blocks'
  get('back').disabled=page===0
  get('forward').disabled=end>=visible.length
  get('page').textContent=visible.length?'Page '+(page+1)+' of '+Math.ceil(visible.length/nPerPage):'No results'
  showDetails(current.find(x=>x.i===selected))
}
function filter(pick,keepHistory=false) {
  const q=get('match').value.trim().toLowerCase().replace(/\s+/g,'')
  const kind=get('result').value
  if (!keepHistory) historyBlock=null
  visible=view.records.filter(r=>match(r,kind,view,q))
  selected=pick
  page=Math.floor(Math.max(0,visible.findIndex(r=>r.i===selected))/nPerPage)
  markRoute()
  showPage()
}

function comparison() {
  const list=get('runs'), series=view.runs
  list.replaceChildren()
  const elapsed=v=>v===0?'0':v<.001?'<0.001':v.toFixed(3)
  const names=['Direct search','Pruned options','Checked bounds']
  const techniques=[
    'Consider every replacement that fits each block in isolation.',
    'Remove choices that can always be replaced by a better or equal one.',
    'Check the price of each room conflict against a schedule using exact fractions.'
  ]
  const [old,mid,last]=series
  const details=[]
  if (!view.trial.count) {
    details.push('No known teaching block is affected. The comparisons below record the work of checking for an impact.')
  } else if (!last[0]) {
    details.push(mode ? 'None of the three searches can place a teaching block under this closure and room policy.' :
      'No moves are allowed. Each comparison records the same initial loss.')
  } else {
    if (series.every(r=>r[2]===last[2])) {
      details.push('All three searches found a schedule preserving '+fmt(last[2])+' room minutes.')
    } else {
      details.push('The third search preserved '+fmt(last[2])+' room minutes, compared with '+fmt(old[2])+' in the first candidate.')
    }
    if (!old[7]) details.push('The first result missed its deadline and earns no on-time credit.')
    if (mid[4]>last[4]) details.push('The final search reduced excess room size by '+fmt(mid[4]-last[4])+' places across moves compared with the second.')
    else if (old[4]>last[4]) details.push('The final search used '+fmt(old[4]-last[4])+' fewer excess places than the first.')
    else details.push('Excess size counts the added room capacity for each move, even if the same room is used twice.')
  }
  get('comparison-story').textContent=details.join(' ')
  const maximum=Math.max(11, ...series.map(r=>r[5]*1.07))
  series.forEach(([moved,ug,total,cross,extra,seconds,delivery,ok,status,proof,peak],i)=>{
    const section=element('article','run')
    const headline=element('p','sub','0'+(i+1)+'  /  '+(ok?'On time':'Over limit'))
    if (!ok) headline.classList.add('late')
    const metric=element('div','time'+(ok?'':' late'),elapsed(seconds))
    metric.append(element('small','',' s search'))
    const track=element('div','track'+(ok?'':' late'))
    track.setAttribute('aria-hidden','true')
    const bar=element('b'), line=element('i')
    bar.style.width=100*seconds/maximum+'%'
    line.style.left=100*data.search_limit/maximum+'%'
    track.append(bar,line)
    const dl=element('dl')
    const verdict=!view.trial.count?'No exposure':proof?'Bound matched':status==='OPTIMAL'?
      'Solver optimum':status==='DIRECT'?'Direct':'Unresolved'
    for (const [k,v] of [['Through review',elapsed(delivery)+' s'],['Peak memory',peak.toFixed(1)+' MiB'],
      ['Blocks moved',fmt(moved)],
      ['Minutes kept',fmt(total)],['100–399 minutes',fmt(ug)],['Building changes',fmt(cross)],
      ['Excess places',fmt(extra)],['Evidence',verdict]]) {
      const row=element('div')
      row.append(element('dt','',k),element('dd','',v))
      dl.append(row)
    }
    section.append(headline,element('h3','',names[i]),metric,track,dl,element('p','note',techniques[i]))
    list.append(section)
  })
}

function resetFilter() {
  get('match').value=''
  get('result').value='any'
  filter()
}
function render() {
  view=describe(key(),mode)
  radio('scope','scope',scope)
  radio('policy','mode',mode)
  get('building-field').hidden=scope==='all'
  get('room-field').hidden=scope!=='r'
  makeLabels()
  filters()
  routes()
  resetFilter()
  comparison()
}
function shift(delta) {
  get('building').selectedIndex=(get('building').selectedIndex+buildings.length+delta)%buildings.length
  makeRooms()
  render()
}
function pageShift(step) {
  page+=step
  selected=undefined
  historyBlock=null
  showPage()
  if (window.matchMedia('(max-width:940px)').matches) focusAt(get('items').querySelector('button'))
}
function download() {
  const output=exportView(view)
  const blob=new Blob([JSON.stringify(output,null,2)+'\n'],{type:'application/json'})
  const link=element('a')
  link.href=URL.createObjectURL(blob)
  link.download='illinois-fall-2026-'+view.key+'-'+['fixed','local','campus'][mode]+'.json'
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}
function reset() {
  scope='b'
  mode=2
  get('building').value=data.default.slice(1)
  makeRooms()
  render()
}

buildings.forEach((b,i)=>addOption('building',b,i))
get('limits').textContent='Of '+fmt(data.postings)+' public meeting records, '+fmt(data.matched)+
  ' matched a listed room, dates and time. The model uses '+fmt(rooms.length)+' rooms across '+
  buildings.length+' buildings. It withholds '+rooms.filter(r=>r.uncertain).length+
  ' rooms with incomplete dates from all replacement choices.'
get('scope').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{
  scope=b.dataset.scope
  render()
}))
get('policy').querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{
  mode=Number(b.dataset.mode)
  render()
}))
get('building').addEventListener('change',()=>{makeRooms();render()})
get('room').addEventListener('change',render)
get('prev').addEventListener('click',()=>shift(-1))
get('next').addEventListener('click',()=>shift(1))
get('reset').addEventListener('click',reset)
get('match').addEventListener('input',()=>filter())
get('result').addEventListener('change',()=>filter())
get('clear').addEventListener('click',resetFilter)
get('back').addEventListener('click',()=>pageShift(-1))
get('forward').addEventListener('click',()=>pageShift(1))
get('download').addEventListener('click',download)
reset()
