import {$,h,L,fmt,pct,ratio,time,date,add,weekday,wkdays,weekDates,uniq,view,btn,mark,method,icon,find,kv,join,
        components,modes,field,option,options,facts,table,link,empty,line,modal,badge,why,reasonCounts,dims} from './ui.js'

import {accessStrip} from './fill.js'

const filters={all:'全部班次',campus:'校区',major:'专业',discipline:'学科',year:'年级',student:'学生',instructor:'教师',room:'教室',course:'课程'}
const attr={major:'majors',discipline:'disciplines',year:'year',campus:'campus',fig:'fig'}
const attributes=(p,x)=>{
  const labels=[p[attr[x]]].flat().map(k=>String(k||'(unknown)'))
  return labels.length?labels:['(unknown)']
}
const asSet=items=>new Set(items.flatMap(p=>p.sections||[]))
const legendColor=(d,code)=>'c'+(d.courses.findIndex(x=>x.id===code)+3)%7
const action=(s,txt)=>find('section',s.id,txt)
const held=sec=>sec.choice?fmt(sec.seats?.assigned)+' / '+fmt(sec.seats?.capacity):'—'
const teacher=(d,k)=>d.teachers.find(t=>t.id===k)
const room=(d,k)=>d.rooms.find(t=>t.id===k)
const personal=(k,id)=>find(k,id,h(id))
function filter(d){
  const mode=view.mode, v=view.person
  const people=d.students
  let values=[], ids=null, group=null, selected=null
  if(Object.hasOwn(attr,mode)) values=uniq(people.flatMap(p=>attributes(p,mode)))
  if(mode==='student') values=people.map(p=>p.id)
  if(mode==='instructor') values=d.teachers.map(p=>p.id)
  if(mode==='room') values=d.rooms.map(r=>r.id)
  if(mode==='course') values=d.courses.map(c=>c.id)
  const pick=values.includes(v)?v:(values[0]??'')
  view.person=pick
  if(mode==='student'){
    selected=people.find(p=>p.id===pick)
    ids=asSet(selected?[selected]:[])
  }else if(mode==='instructor'){
    selected=teacher(d,pick)
    ids=asSet(selected?[selected]:[])
  }else if(Object.hasOwn(attr,mode)){
    selected=people.filter(p=>attributes(p,mode).includes(pick))
    ids=asSet(selected)
    group=mode==='fig'?d.fig?.groups.find(g=>g.id===pick):d.groups.find(x=>x.axis===mode&&x.labels[0]===pick)
  }
  const rows=d.sections.filter(s=>ids?ids.has(s.id):mode==='room'?s.choice?.room===pick:mode==='course'?s.course===pick:true)
  return {pick,values,rows,selected,group}
}
function filterBar(d,chosen) {
  const {pick,values,selected,group}=chosen
  const which=view.mode
  const individual=which==='student'||which==='instructor'
  const label=k=>which==='year'?k==='(unknown)'?'未知年级':k+' 年级':k
  const available=d.fig?{...filters,all:'全部候选班',fig:'联选组'}:filters
  const next=values.length?`<select id="pick" aria-label="${h(available[which])}标识">${values.map(k=>option(k,label(k),pick)).join('')}</select>`:''
  const info=selected&&individual?`<div class="detail-quick">${which==='student'?
    mark(selected.complete,'完整获配','部分或缺课','待分配')+' '+fmt(selected.credits)+' 学分':
    '授课 '+fmt(selected.sections?.length)+' 班'}<span>峰值 ${fmt(selected.load?.peak)} 强度分钟</span>
    ${d.stats?.valid?btn('daily','逐日负荷 '+icon('right'),'link'):''}</div>`:
    group?`<div class="detail-quick">组内完整 ${group.K} / ${group.N} · ${ratio(group.K,group.N)}</div>`:''
  return `<div class="filters"><div class="chooser"><span class="selectlead">${icon('layers')}<select id="mode" aria-label="课表范围">${options(available,which)}</select></span>${next}</div>
    ${info}<div class="seg" aria-label="展示方式">
    ${btn('week',icon('calendar')+'周视图',view.kind==='week'?'chosen':'',`aria-pressed="${view.kind==='week'}"`)}
    ${btn('list',icon('list')+'清单',view.kind==='list'?'chosen':'',`aria-pressed="${view.kind==='list'}"`)}</div></div>`
}
function pager(d,weeks,date0){
  const last=Math.min(6,Math.floor((Date.parse(d.calendar.last)-Date.parse(date0))/86400000))
  return `<div class="pager">${btn('back',icon('left'),'icon',`aria-label="上一周" ${view.offset===0?'disabled':''}`)}
    <label class="datepick"><b>${date(date0)} – ${date(add(date0,last))}</b> <span>第 ${view.offset+1} 周</span>${icon('down')}
      <select id="week" aria-label="选择教学周">${weeks.map((x,i)=>option(i,'第 '+(i+1)+' 周 · '+date(x),view.offset)).join('')}</select>
    </label>${btn('next',icon('right'),'icon',`aria-label="下一周" ${view.offset>=weeks.length-1?'disabled':''}`)}</div>`
}
// All intersecting components in a day are partitioned into independent columns.
// A dense cluster becomes an accessible list to avoid covering short or simultaneous classes.
export function arrange(events){
  const batches=[]
  for(const event of events.slice().sort((a,b)=>a.a-b.a||a.b-b.b||a.sec.id.localeCompare(b.sec.id))){
    let g=batches.at(-1)
    if(!g||event.a>=g.b){
      g={a:event.a,b:event.b,items:[],ends:[]}
      batches.push(g)
    }
    let col=g.ends.findIndex(x=>x<=event.a)
    if(col<0)col=g.ends.length
    g.ends[col]=event.b
    g.b=Math.max(g.b,event.b)
    g.items.push({...event,col})
  }
  return batches
}
function spread(d,rows){
  const weeks=weekDates(d)
  view.offset=Math.min(weeks.length-1,Math.max(0,view.offset))
  const start=weeks[view.offset]
  const events=rows.flatMap(sec=>sec.blocks.filter(b=>b[0]>=start&&b[0]<add(start,7)).map(([day,a,b])=>({day,a,b,sec})))
  const days=events.some(e=>weekday(e.day)>4)||d.calendar.first>add(start,4)?7:5
  const min=events.length?Math.max(0,Math.floor((Math.min(...events.map(x=>x.a))-10)/60)):8
  const max=events.length?Math.min(24,Math.max(min+4,Math.ceil((Math.max(...events.map(x=>x.b))+5)/60))):17
  const height=Math.max(58,Math.min(88,575/(max-min)))
  const y=a=>((a/60-min)*height).toFixed(2)+'px'
  const tall=(a,b)=>Math.max(17,(b-a)*height/60-3).toFixed(2)+'px'
  const columns=Array.from({length:days},(_,j)=>add(start,j))
  const times=Array.from({length:max-min},(_,j)=>min+j)
  const occupied=uniq(events.map(x=>x.sec.course))
  const chip=(sec,start,end,n,i)=>{
    const stamp=time(start)+'–'+time(end)
    const color=legendColor(d,sec.course)
    const title=h([sec.course,'#'+sec.id,stamp,sec.choice?.room,...(sec.choice?.teachers||[])].filter(Boolean).join(' · '))
    const short=(end-start)*height/60<42
    const block=`top:${y(start)};height:${tall(start,end)};width:calc(${100/n}% - 5px);left:calc(${100*i/n}% + 3px)`
    return btn('section',`<strong>${h(sec.course)}</strong>
      ${(!short?'<small>'+stamp+(n===1?' · '+h(sec.choice?.room||sec.id):'')+'</small>':'')}
      ${n===1 && end-start>=68?'<small>'+L(components,sec.component)+' · '+held(sec)+' 人</small>':''}`,
      `course ${color} ${n>1?'narrow':''} ${short?'short':''}`,
      `data-key="${h(sec.id)}" style="${block}" title="${title}" aria-label="${title}"`)
  }
  const grid=columns.map(day=>{
    const off=d.calendar.breaks?.find(x=>x.first<=day&&day<=x.last)
    const skipped=day<d.calendar.first||day>d.calendar.last
    const clusters=arrange(events.filter(x=>x.day===day))
    const items=clusters.map((batch,j)=>{
      const n=batch.ends.length
      if(n>2 || batch.items.some(e=>(e.b-e.a)*height/60<20)){
        const unique=uniq(batch.items.map(e=>e.sec.course))
        const same=unique.length===1
        const text=same?unique[0]:batch.items.length+' 个时段'
        const attr=`data-key="${day}" data-part="${j}" style="top:${y(batch.a)};height:${tall(batch.a,batch.b)}"`
        return btn('cluster',`<strong>${h(text)}${same?' × '+batch.items.length:''}</strong>
         <small>${time(batch.a)}–${time(batch.b)} · 查看全部</small>`,
         'course cluster '+(same?legendColor(d,unique[0]):'c6'),attr)
      }
      return batch.items.map(e=>chip(e.sec,e.a,e.b,n,e.col)).join('')
    }).join('')
    return `<div data-date="${day}" class="day ${off||skipped?'holiday':''}">${items}${off?'<span>'+h(off.name||'停课')+'</span>':''}</div>`
  }).join('')
  const cs=`--days:${days};--step:${height}px;--hours:${max-min}`
  const holidayTag=columns.map(day=>d.calendar.overrides?.find(x=>x.date===day)).filter(Boolean)
  return `<div class="weekbar">${pager(d,weeks,start)}<small>${events.length} 次授课 · 当地时间</small></div>
    <div class="cal-wrap" style="${cs}" tabindex="0"><div class="cal">
    <div class="day-head"><small>时间</small>${columns.map(day=>`<div data-date="${day}">${wkdays[weekday(day)]} <span>${Number(day.slice(-2))}</span></div>`).join('')}</div>
    <div class="weekgrid"><div class="times">${times.map(hour=>`<span style="top:${y(hour*60)}">${time(hour*60)}</span>`).join('')}</div>
    ${grid}${!events.length?`<div class="no-time">本周没有匹配的定时授课。可切换教学周或查看清单。</div>`:''}</div></div></div>
    ${holidayTag.length?'<p class="wrap-note">按特殊教学日上课 '+join(holidayTag.map(x=>x.date+' · '+x.follows))+'</p>':''}
    <div class="legend">${occupied.map(k=>find('course',k,`<i></i>${h(k)}`,'legend-key '+legendColor(d,k))).join('')}
    ${view.mode!=='all'?btn('reset-filter','清除筛选','link'):''}</div>`
}
function list(rows){
  return `<div class="weekbar"><b>全学期 · ${rows.length} 个候选班</b><small>班号可查看详情</small></div>`+
    table(['班号','课程','组件','教师','教室','已分配 / 容量','状态'],rows.map(s=>[
      action(s,h(s.id)),h(s.course),L(components,s.component),join(s.choice?.teachers),h(s.choice?.room),
      held(s),s.choice?badge(s.blocks.length?'已排':'异步','mint'):badge(s.cancelled?'已取消':s.status==='tba'?'待定':'未开班')]),'未找到匹配班次','limit-table')
}
export function cluster(day,j){
  const {rows}=filter(view.d)
  const events=rows.flatMap(sec=>sec.blocks.filter(b=>b[0]===day).map(([day,a,b])=>({day,a,b,sec})))
  const z=arrange(events)[j]
  modal(date(day)+' · 同期班次',table(['时间','课程','班号','教师','房间','获配 / 容量'],z.items.map(({sec:s,a,b})=>[
    time(a)+'–'+time(b),h(s.course),action(s,h(s.id)),join(s.choice.teachers),h(s.choice.room),held(s)])),true)
}
export function section(k){
  const d=view.d, sec=d.sections.find(x=>x.id===k), op=sec.choice
  if(!sec)return
  const course=d.courses.find(x=>x.id===sec.course)
  const patterns={}
  for(const [day,a,b] of sec.blocks){
    const name=wkdays[weekday(day)]+' '+time(a)+'–'+time(b)
    ;(patterns[name]??=[]).push(day)
  }
  const roomData=room(d,op?.room)
  const rules=[sec.locked?'锁定班次':'',sec.required?'必开班次':'',sec.cancelled?'取消':''].filter(Boolean)
  const persons=d.students.filter(p=>p.sections?.includes(k))
  const pools=sec.pools.map(code=>[h(code),fmt(d.pools[code]?.assigned),fmt(d.pools[code]?.external),fmt(d.pools[code]?.capacity)])
  const about=`<div class="stack">
    <div class="row">${mark(Boolean(op),'已排入','未排入')}${badge(L(components,sec.component))}${badge(fmt(course?.credits)+' 学分')}
      ${rules.map(r=>badge(r,'amber')).join('')}${sec.source?link(sec.source,'公开班级页'):''}</div>
    ${facts([['班号',h(sec.id)],['授课教师',op?op.teachers.map(k=>personal('instructor',k)).join('、'):'—'],
      ['房间',op?.room?personal('room',op.room)+' · '+h(roomData?.building)+' · 物理容量 '+fmt(roomData?.capacity):'—'],
      ['分配 / 班额',held(sec)+' · 外部占用 '+fmt(sec.seats?.external)],
      ...(d.stats?.seat_expansion?[
         ['额外许可席位',fmt(d.stats.seat_expansion.by_section[k]??0)+' 席 · 本方案已启用 '+
           fmt(d.stats.seat_expansion.activated)+' / '+fmt(d.stats.seat_expansion.limit)]
      ]:[]),
      ['预留',Object.entries(sec.reserves||{}).map(([k,v])=>h(k)+' '+fmt(v)).join('、')||'无已登记预留'],
      ['必需组件',join(course?.components)],['联选标识',h(sec.link)],['跨列课号',join(course?.aliases)],
      ['许可组合',h(op?.id)+' · 共 '+fmt(sec.choices)+' 个'],
      ['课堂强度',fmt(sec.intensity)+' · '+h(sec.intensity_source)],
      ['作业 / 备课 / 批改', [sec.homework_minutes,sec.prep_minutes,sec.grading_minutes].map(x=>fmt(x)).join(' / ')+' 分钟']])}
    ${pools.length?'<h3>共享名额</h3>'+table(['名额组','已分配','外部','上限'],pools):''}
    <h3>实际教学日 · ${sec.blocks.length} 次</h3>
    ${table(['星期与时刻','首次','末次','次数'],Object.entries(patterns).map(([k,x])=>[k,h(x[0]),h(x.at(-1)),x.length]),sec.status==='async'?'异步教学':'没有已核验的授课时段')}
    ${sec.blocks.length?`<details><summary>查看全部教学日</summary>${table(['日期','星期','时间'],sec.blocks.map(([day,a,b])=>[h(day),wkdays[weekday(day)],time(a)+'–'+time(b)]))}</details>`:''}
    <details><summary>已分配学生 · ${persons.length} 人</summary><div class="tags">${persons.map(p=>personal('student',p.id)).join('')}</div></details></div>`
  modal(sec.course+' · '+sec.id,about)
}
export function lookup(role){
  if(!view.d.stats?.valid)return
  modal('逐人负荷',`<div class="stack">
    <p class="sub">按最高强度分钟排序。列出全部匿名人员，含未完整获配的学生和未排课的教师。</p>
    <div class="lookup-fields">
      ${field('人员','lookup-role',options({student:'学生',instructor:'教师'},role))}
      <label class="field">匿名标识<input id="lookup-query" type="search" autocomplete="off" spellcheck="false" placeholder="输入完整或部分代号"></label>
    </div>
    <div id="lookup-count" role="status"></div>
    <div id="lookup-people" class="lookup-people" data-size="${window.innerHeight<900?6:8}"></div>
    <div class="row between lookup-pager" hidden>
      ${btn('lookup-prev',icon('left')+'上一页')}${btn('lookup-next','下一页'+icon('right'))}
    </div>
  </div>`)
  filterPeople()
  $('#lookup-query').focus({preventScroll:true})
}
export function filterPeople(delta=0){
  const role=$('#lookup-role').value
  const student=role==='student'
  const query=$('#lookup-query').value.trim().toLocaleLowerCase()
  const list=$('#lookup-people')
  const pool=student?view.d.students:view.d.teachers
  const people=pool.filter(p=>p.id.toLocaleLowerCase().includes(query))
    .sort((a,b)=>b.load.peak-a.load.peak||b.load.adjacent_high-a.load.adjacent_high||a.id.localeCompare(b.id))
  const size=Number(list.dataset.size)
  const start=delta?Math.max(0,Math.min(Number(list.dataset.start)+delta*size,
    Math.floor((people.length-1)/size)*size)):0
  list.dataset.start=String(start)
  const shown=people.slice(start,start+size)
  $('#lookup-count').textContent=people.length?
    '第 '+fmt(start+1)+'–'+fmt(start+shown.length)+' 位，共匹配 '+fmt(people.length)+' / '+fmt(pool.length)+' 人':
    '未匹配到'+(student?'学生':'教师')+'，请检查代号或切换人员类型。'
  list.innerHTML=shown.map(p=>{
    const status=student?(p.complete?'完整获配':'未完整获配'):(fmt(p.sections.length)+' 个班')
    return find('lookup-day',p.id,`<span><b>${h(p.id)}</b><small>${status}</small></span>
      <span><b>${fmt(p.load.peak)} 强度分钟</b><small>高负荷相邻 ${fmt(p.load.adjacent_high)} 次</small></span>
      ${icon('right')}`,'lookup-person')
  }).join('')
  list.hidden=!shown.length
  $('.lookup-pager').hidden=people.length<=size
  $('[data-do="lookup-prev"]').disabled=start===0
  $('[data-do="lookup-next"]').disabled=start+size>=people.length
  if(delta){
    list.querySelector('button')?.focus({preventScroll:true})
    $('#body').scrollTop=0
  }
}
export function daily(x,role){
  const load=x.load
  const cur=Object.entries(load.daily).sort((a,b)=>a[0].localeCompare(b[0]))
  const tally=`<div class="tiles">${kv('峰值 · 强度分钟',fmt(load.peak))}${kv('高负荷相邻',fmt(load.adjacent_high)+' 次')}
    ${kv('最长连续上课',fmt(load.longest_run)+' 分钟')}${kv('忙碌天数',fmt(load.days))}</div>`
  const req=x.requests?`<h3>已登记请求</h3>${table(['编号','获准课程','需求数','分配'],x.requests.map(r=>[
    h(r.id),join(r.courses),fmt(r.count??1),join((x.assignments?.[r.id]||[]).map(t=>t.course+' · '+t.sections.join(' + ')))]),
    '没有已登记请求','person-requests',true)}`:''
  const rows=cur.map(([day,p])=>[h(day),join(p.sections),p.class_minutes,p.intensity_minutes,p.longest_run,p.adjacent_high,
        p.meal_window,p.travel_minutes,p.prep_window??'—'])
  const peak=cur.find(([day,d])=>d.intensity_minutes===load.peak)
  const jump=peak?btn('peak-week',icon('calendar')+'查看该周课表','compact',
    `data-key="${h(x.id)}" data-role="${h(role)}" data-day="${h(peak[0])}"`):''
  const message=peak?('最早的峰值日为 '+h(peak[0])+'，上课 '+fmt(peak[1].class_minutes)+' 分钟。'):
    '当前没有定时教学日。'
  modal(x.id+' · 逐日负荷',`<div class="stack">
    <div class="row between">${badge(role==='student'?'学生':'教师','sky')}
      ${find('lookup',role,'查找其他人','link')}</div>
    ${tally}
    <div class="row between peak-day"><span>${message}</span>${jump}</div>
    ${x.baseline?'<p class="sub">上版单日峰值 '+fmt(x.baseline.peak)+' · 当前 '+fmt(load.peak)+'</p>':''}
    ${req}<h3>每日授课与通勤</h3><p class="sub">时长单位为分钟。课堂强度乘时长按当日累加。未注明具体日期的课外工作量单列。</p>
    ${table(['日期','班号','课堂','强度分钟','最长连堂','相邻高负荷','用餐窗口','通勤','备课窗口'],rows,'没有定时授课日','daily-load')}
    ${facts([['作业分钟',fmt(load.homework_minutes)],['备课 / 批改',fmt(load.prep_minutes)+' / '+fmt(load.grading_minutes)],
       ['偏好满足',pct(load.preference_rate)],['不受欢迎时段',fmt(load.unpopular)],['长空档',fmt(load.long_gaps)]])}
    </div>`,true)
}
function side(d){
  const s=d.stats,N=d.meta.N,K=s?.K,ok=s?.valid
  const missing=K==null?null:N-K
  const goal=d.cuts.target
  const gap=K==null?null:Math.max(0,goal-K)
  const summary=`<aside class="stack">
    <section class="card metrics" tabindex="-1" id="results">
      <div class="titleline"><h2>排课结果</h2>${ok?mark(s.hard_violations===0,icon('verify')+'硬约束通过','违规'):badge(s?'无有效方案':'待求解')}</div>
      <p class="sub">本次输入的完整获配人数 / 冻结需求</p>
      <div class="score"><span><b>${fmt(K)}</b> / ${fmt(N)}</span><strong>${ratio(K,N)}</strong></div>
      <div class="meter" role="img" aria-label="获配比例 ${ratio(K,N)}"><i style="width:${N&&K!=null?100*K/N:0}%" class="${gap?'low':''}"></i><em></em></div>
      <div class="row between note"><span>95% 需 ${fmt(goal)} 人</span>
        ${!N?'无法评估':gap?'<b class="warn">还差 '+fmt(gap)+' 人</b>':'未完整 '+fmt(missing)+' 人'}</div>
      <div class="stats">${kv('硬约束违规',fmt(s?.hard_violations))}${kv('开班 / 候选',fmt(s?.open_count)+' / '+fmt(d.sections.length))}
        ${kv('必修满足率',pct(s?.required_rate))}${kv('授课教师',fmt(s?.teachers_used))}</div>
      ${d.incident?line('应急联合条件',mark(s?.change?.combined_threshold)) : ''}
      ${s?.probe?line('同时可用额外课包',fmt(s.probe.simultaneous_probes)):''}
      ${d.access_counts?line('零门 / 恰好一门',fmt(d.access_counts.zero)+' / '+fmt(d.access_counts.one)+' 人'):''}
      ${d.fig?.upper!=null?`<p class="notice">联选与转场上界 ${fmt(d.fig.upper)} 人。未确认场地或时刻的组件不予排入。</p>`:
        d.cuts.proved_below?`<p class="notice">单项容量上界为 ${fmt(d.cuts.K_upper)} 人，当前预算无法达到 95%。</p>`:''}
      ${btn('diagnostics','查看缺口与约束 '+icon('right'),'link more')}
    </section>
    <section class="card plan">
    <div class="titleline"><h2>${d.incident?'应急方案':'求解设置'}</h2>${icon('tune')}</div>
    ${d.incident?`<p>${L(method,d.incident.active)} · ${L(modes,s?.log.status)}</p>
      <a href="#incident" class="btn primary wide">比较恢复方案</a>`:
      `<div class="row between"><span class="sub">当前策略</span><b>${L(method,s?.label)}</b></div>
       ${s?.log.status?`<div class="row between"><span class="sub">求解状态</span><span>${L(modes,s.log.status)} · ${fmt(s.log.runtime_s,2)} 秒</span></div>`:''}
       ${btn('solver',icon('play')+(d.stats?'重新排课':'开始排课'),'primary wide')}
       ${d.previous?btn('previous',icon('reset')+'切回'+L(method,d.previous.label),'compact wide'):''}`}
    ${btn('audit',icon('verify')+'独立复核课表','wide')}
    </section>
    <section class="card evidence-card"><div class="row">${icon('info')}<b>真实全校 · 尚无法验证</b></div>
    <p class="sub">${d.evidence_type==='public_simulation'?'仅使用部分公开班次。学生请求与可用教学资源含仿真假设。':
      d.evidence_type==='synthetic'?'仅用于模拟。师生、需求和教学资源为合成设定。':'本机导入数据仅作排课和复核。全校人数、权限及覆盖范围仍须独立核实。'}</p>
    ${btn('meta','查看输入与口径 '+icon('right'),'link')}</section>
  </aside>`
  return summary
}
function uscCoverage(d){
  const u=d.usc
  if(!u)return ''
  const need=Math.max(0,u.target-u.K)
  const budget=u.increase==null?'固定教室':u.increase?'假设换室 · 各增 '+fmt(u.increase)+' 席':'可换室 · 原班额'
  const issue=u.obstruction==='clock'?'转场与钟点冲突。周三只剩 10 点能排数学，周五同一时段与讨论课重叠。':
    !u.edits.length?'公布时段下，80 组数学配对都存在冲突。调整前不能同时取得四门课。':
    u.upper<u.cohort?'ISE 382 的讲课与讨论必须同时获得，扣除锁班后最多覆盖 '+fmt(u.seats)+' 人。':
    '四门课需同时获得全部组件。未指定的 '+fmt(u.optional)+' 学分可选位置另行核对。'
  const counter=(name,k,n,danger=false)=>`<div class="ise-count ${danger?'short':''}"><small>${name}</small>
    <strong>${fmt(k)} <span>/ ${fmt(n)}</span></strong><span>${ratio(k,n)}</span></div>`
  return `<section id="ise-coverage" class="card ise-strip" aria-labelledby="ise-caption">
    <div><div class="ise-title"><h2 id="ise-caption">工业工程 · 三年级秋季</h2>${badge('仿真')}</div>
    <p>16 学分 · 转场 ${fmt(u.gap)} 分钟 · ${u.edits.length?'改动 '+fmt(u.edits.length)+' 个班':'原班表'}</p>
    <b class="ise-budget ${u.increase?'increased':''}">${budget}</b></div>
    <div class="ise-numbers">
    ${counter('工业工程组',u.K,u.cohort,need>0)}
    ${u.other?counter('锁班组',u.other_k,u.other,u.other_k<u.other):''}
    ${counter('合计',d.stats.K,d.meta.N,100*d.stats.K<95*d.meta.N)}</div>
    <div class="ise-explain"><b>${need?'工业工程组还差 '+fmt(need)+' 人达到 95%':'工业工程组达到 95%'}</b>
    <p>${issue}</p>
    <div class="ise-actions">${u.missing?find('student',u.missing,'查看未排上者'):''}
    ${u.example?find('student',u.example,'查看完整课表'):''}
    <a class="link" href="#groups">分组核对</a></div></div>
    <details><summary>核对上界与允许的改动</summary>
    <p>工业工程组当前资源与时段规则下最多 ${fmt(u.upper)} 人，95% 至少需 ${fmt(u.target)} 人。
    ${u.edits.length?'改动班号 '+u.edits.map(id=>find('section',id,h(id))).join('、')+'。':''}
    ${u.moved.length?'换到 THH-208 的班号为 '+join(u.moved)+'。':''}</p>
    <p>若允许共用 THH-208，ISE 382 讲课和讨论达到 95% 各需增 ${fmt(u.threshold_cost)} 席，全员获配各需增 ${fmt(u.all_cost)} 席。
    这份方案的讲课上限增加 ${fmt(u.used['31628'])} 席，讨论上限增加 ${fmt(u.used['31629'])} 席。</p>
    <p>${link(u.chart,'本科培养图')} 的另外 ${fmt(u.optional)} 学分可选项未评估。转场为压力条件。需求、教室权限、教学岗位及数学联选关系均为假设，未核实际先修和接触课时例外。</p>
    </details></section>`
}
export function schedule(){
  const d=view.d, chosen=filter(d)
  const warning=d.attempt?`<div class="notice">最近一次求解未取得有效新方案，保留原状态。${L(modes,d.attempt.status)} · ${h(d.attempt.reason||'请检查需求及可用资源')}</div>`:''
  const banner=d.incident?`<p class="notice">应急预览 · ${L(method,d.incident.active)}。${d.stats?.valid?'显示已独立复核的剩余教学安排。':'没有可安全使用的课表。'} <a class="link" href="#incident">查看事故与影响 →</a></p>`:''
  const small=`<div class="phone-status">
    ${d.stats?.valid?mark(d.stats.hard_violations===0,'硬违规 0','有违规'):badge('暂无有效方案')}
    ${btn('results','排课结果 '+icon('down'),'link')}</div>`
  const cohort=view.mode==='fig'?d.fig?.groups.find(g=>g.id===chosen.pick):null
  const fig=d.fig?`<div class="notice neutral">首年联选仿真 · ${d.fig.groups.length} 组 · ${d.fig.blocked} 个组件待核。
    ${cohort?h(cohort.id)+' 申请 '+join(cohort.courses)+'。':'个人课表只显示已分配的教学活动。'}
    <a class="link" href="#groups">查看每组缺口和分班变化 →</a></div>`:''
  return `${warning}${banner}${fig}${uscCoverage(d)}${accessStrip(d)}${small}<div class="layout"><section class="card timetable">
    ${filterBar(d,chosen)}
    ${view.kind==='list'?list(chosen.rows):d.stats?.valid?spread(d,chosen.rows):empty((d.incident?'该策略没有可核验的课表。':'尚未生成有效课表。')+
      '<br>'+btn(d.incident?'go-incident':'solver',d.incident?'查看其他方案':'设置与求解','primary'))}
    </section>${side(d)}</div>`
}
export function diagnostics(d){
  const s=d.stats
  const missing=d.students.filter(x=>x.complete===false)
  const low=d.groups.filter(x=>!x.threshold_met)
  modal('缺口与约束',`<div class="stack"><div class="tiles">${kv('冻结人数',fmt(d.meta.N))}${kv('目标人数',fmt(d.cuts.target))}
    ${kv('当前完整人数',fmt(s?.K))}${kv('单项容量上界',fmt(d.cuts.K_upper))}</div>
    ${d.fig?.upper!=null?`<p class="notice neutral">同时考虑联选、时刻、转场与组内预留后，最多 ${fmt(d.fig.upper)} 人。上界未扣除组间竞争。单项容量检查只取一项最强限制，结果可能更高。</p>`:''}
    <p class="notice ${d.cuts.proved_below?'':'neutral'}">${d.cuts.proved_below?
      '在原资格和班次许可下，至少还缺 '+fmt(d.cuts.additional_seats_lower_bound)+' 个可用席位。只加名额不一定能解决，调整后须重新验证。':
      '容量检查未发现足以否定目标的单项缺口。时空、资格、联选和预留仍需整表验证。'}</p>
    ${d.cuts.cuts.some(x=>x.registration_cut)?`<h3>受联选资格限制的人群</h3>
    <p class="sub">下列人群必须修读同一课程，按许可只能使用列出的班号。各行可能包含同一学生，缺额不可相加。</p>
    ${table(['课程','组件','所需人数','可选班号及容量','至少缺额'],d.cuts.cuts.filter(x=>x.registration_cut).map(x=>[
      h(x.course),L(components,x.component),fmt(x.forced_people),
      Object.entries(x.by_section).map(([id,seats])=>h(id)+' × '+fmt(seats)).join('、')||'无可用组合',
      fmt(x.forced_people-x.authorized_capacity_upper)]))}`:''}
    <h3>必需组件的容量上界</h3>
    ${table(['课程','组件','必须参加','许可席位上界','完整人数上界','达线所缺'],d.cuts.cuts.map(x=>[
      h(x.course)+(x.registration_cut?' · 受限组':''),L(components,x.component),fmt(x.forced_people),fmt(x.authorized_capacity_upper),fmt(x.K_upper),fmt(x.shortfall_to_target)]))}
    <h3>未完整学生 · ${s?.valid?missing.length:'—'}</h3>
    ${table(['学生','专业','已获学分','最低学分','未满足项'],missing.map(p=>[personal('student',p.id),join(p.majors),fmt(p.credits),fmt(p.min_credits),
      p.reasons.map(why).join('、')]),s?.valid?'当前需求均完整获配':'无有效课表，无法统计')}
    <h3>低于 95% 的分组</h3>
    ${table(['维度','标签','K / N','未满足项'],low.map(x=>[L(dims,x.axis),join(x.labels),x.K+' / '+x.N,reasonCounts(x.reasons)]),s?.valid?'已评估分组均达到样本算术线':'尚未评估')}
    ${d.attempt?.excluded?`<details><summary>上次求解的排除项</summary><pre>${h(JSON.stringify(d.attempt.excluded,null,2))}</pre></details>`:''}</div>`,true)
}
