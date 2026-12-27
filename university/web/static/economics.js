// Read-only public simulation. All data is reconstructed from the selected frozen records.
import {$,h,fmt,ratio,sign,time,badge,option,icon} from './ui.js'

const labels={
  withdrawn:'不修复',local:'仅修复受损者',global:'全局重排',
  approval:'最低增额',same_limits:'原班增额 · 优化负荷',same_budget:'等额调剂 · 优化负荷',
  two:'峰值和紧邻长课',protect_days:'两项加上课天数',eight:'八项 · 不限天数',
  eight_14_days:'八项 · 最多多 14 天',eight_one_day:'八项 · 最多多 1 天',nine:'九项全部保护'
}
const notes={
  withdrawn:'撤下失效的整套课表，其他人不动。',
  local:'只重排受损者，可调整他们的另一门课。',
  global:'允许其他人换班，保留所有原已完整获配的未受损者。',
  approval:'只换被撤讨论班。若目标不可达，展示最多可恢复人数及其增额。',
  same_limits:'保留最低增额方案的获配名单和逐班增额，优先减少峰值或相邻长课增加的人数。',
  same_budget:'保留同一批获配者与增额总数，允许在有余量的讨论班之间重新分配增额。',
  two:'每个人的单日峰值和紧邻长课次数都不能增加。',
  protect_days:'保护峰值、紧邻长课次数和整学期的上课天数。',
  eight:'除上课天数外，其余八项均不能变差。',
  eight_14_days:'保护八项，每人全学期允许增加最多 14 个上课日。',
  eight_one_day:'保护八项，每人全学期允许增加最多 1 个上课日。',
  nine:'九项逐人比较，包括上课天数。任何一项均不能增加。'
}
const guardOrder=['two','protect_days','eight','eight_14_days','eight_one_day','nine']
const last=['global','two']
const days={M:'周一',T:'周二',W:'周三',R:'周四',F:'周五',S:'周六',U:'周日'}
const policies={isolate:'隔离两间争议教室',lower_reported:'取较小公布容量'}
const byKey=(map,key)=>Object.hasOwn(map,key)?map[key]:key
const clock=v=>Array.from(v.days,x=>byKey(days,x)).join('、')+' '+time(v.instruction)+'–'+time(v.end)
const name=v=>v.course+' · '+(v.kind==='DIS'?'讨论':'讲授')+' '+v.section
const delta=(a,b)=>a!=null&&b!=null?sign(b-a):'—'
const pretty=x=>x==null?'—':fmt(x)
const names={peak:'单日峰值 · 分',adjacent:'紧邻长课 · 次',continuous:'最长连续 · 分',
  long_gaps:'长空档 · 次',missed_lunch:'午餐不足 · 天',building_changes:'跨楼 · 次',
  days:'上课天数',outside_9_17:'早晚课 · 分',distinct_daily_courses:'单日最多门数'}
const choices=(items,value)=>items.map(([k,x])=>option(k,x,value)).join('')
const pick=(id,label,items,value)=>`<label><span>${h(label)}</span><select id="econ-${id}">${choices(items,value)}</select></label>`
const current=()=>location.hash==='#economics'
const start={tag:'econ-050-walk00-isolate',ccn:'21857',target:'95'}
const attendanceExample={tag:'econ-050-walk15-isolate',ccn:'26166',target:'95'}
let state=null, mode='global', person='', waiting=false, fail='', api, refresh, notify
let requested=null

export function openEconomics(call,draw,say){
  api=call
  refresh=draw
  notify=say
  if(!state&&!waiting&&!fail)load(start)
}
async function load(query,focus=''){
  if(waiting)return
  waiting=true
  fail=''
  requested=query
  if(state)refresh()
  try{
    state=await api('economics?'+new URLSearchParams(query))
    person=''
  }catch(error){
    fail=error.message
    if(state&&current())notify(fail,true)
  }finally{
    waiting=false
    if(current()){
      refresh()
      if(focus)$('#'+focus)?.focus({preventScroll:true})
    }
  }
}

function controls(d){
  const unique=col=>[...new Set(d.contexts.map(v=>v[col]))]
  return `<div class="ec-filter card">
    ${pick('share','模拟同修比例',unique('pair_share').map(k=>[k,k+'%']),d.case.pair_share)}
    ${pick('walk','跨楼间隔',unique('gap').map(k=>[k,k+' 分钟']),d.case.gap)}
    ${pick('room','室容口径',unique('policy').map(k=>[k,byKey(policies,k)]),d.case.policy)}
    ${pick('ccn','撤销的讨论班 · CCN',d.choices.map(r=>[r.ccn,r.course+' · '+r.section+' / '+r.ccn+'  ('+r.affected+' 人)']),d.ccn)}
    ${pick('target','增额恢复目标',[[95,'至少 95%'],[100,'全部恢复']],d.target)}
  </div>`
}

function metric(title,reading,subtitle,level=''){
  return `<div class="ec-figure ${level}"><span>${title}</span><strong>${reading}</strong><small>${subtitle}</small></div>`
}

function comparison(d,v){
  const safe=!!v.guarded
  const subset=safe?guardOrder.map(k=>d.strategies.find(s=>s.mode===k)):d.strategies.filter(s=>!s.guarded)
  const preview=subset.map((s,j)=>{
    const w=d.affected?100*s.recovered/d.affected:0
    const meets=d.affected&&100*s.recovered>=d.target*d.affected
    return `${!safe&&j===3?'<div class="ec-group">假设批准增额 · 仅换被撤讨论班</div>':''}
      <button data-eco="mode" data-value="${h(s.mode)}" id="ec-view-${s.mode}" aria-pressed="${s===v}"
          class="ec-method">
        <span class="ec-method-name">${h(byKey(labels,s.mode))}</span>
        <span class="ec-rate ${meets?'':'ec-low'}"><b>${d.affected?s.recovered+' / '+d.affected:'不适用'}</b>
          <span class="ec-track"><i style="width:${w}%"></i></span></span>
        <span>${safe?s.more_days:s.moved}</span><span>${s.extra}</span><span>${safe?s.primary_after:s.peak_worse}</span>
      </button>`
  }).join('')
  return `<section class="card ec-panel">
    <div class="ec-row"><h2>方案对照</h2>${badge('已逐人核验','sky')}</div>
    <div class="ec-tabs" role="group" aria-label="方案类别">
      <button id="ec-base" data-eco="mode" data-value="${last[0]}" aria-pressed="${!safe}">恢复与增额</button>
      <button id="ec-guard" data-eco="mode" data-value="${last[1]}" aria-pressed="${safe}">个人负荷保护</button>
    </div>
    <div class="ec-columns"><span>${safe?'保护条件':'原登记上限'}</span><span>受损恢复</span><span>${safe?'天数增加':'旁人改班'}</span><span>增额</span><span>${safe?'负荷上升':'峰值升高'}</span></div>
    <div id="ec-methods">${preview}</div>
    <div class="ec-explain"><strong>${h(byKey(labels,v.mode))}</strong> · ${h(byKey(notes,v.mode))}
    ${safe?`<p>与最低增额方案相比，获配名单和增额总数不变。上课天数增加 ${v.more_days} 人，减少 ${v.fewer_days} 人。天数按整学期计。</p>
      <p>负荷上升按撤班前的课表比较，指单日峰值或紧邻长课增加的恢复人数。</p>
      ${d.tag===attendanceExample.tag&&d.ccn===attendanceExample.ccn&&d.target===95?'':'<button class="ec-example" id="ec-example" data-eco="example">查看上课天数有变化的实例 · 26166 →</button>'}`:
      '<p>旁人改班只计原已获配且未受损者。峰值升高与撤班前共同获配者逐人比较。</p>'}</div>
    <details class="ec-fold"><summary>核对最差请求组与运行记录</summary>
      <dl class="ec-dl">
        <div><dt>最差请求组</dt><dd>${h(v.worst)} · ${v.worst_K}/${v.worst_N}</dd></div>
        <div><dt>低于 95% 的请求组</dt><dd>${v.below}</dd></div>
        <div><dt>原未排者新获配</dt><dd>${v.newly_served} 人</dd></div>
        <div><dt>旁人失去完整课表</dt><dd>${v.lost} 人</dd></div>
        <div><dt>紧邻长课增加</dt><dd>${v.adjacent_worse} 人</dd></div>
        <div><dt>学生 / 已署名教师 P95</dt><dd>${v.workload_p95} / ${v.teaching_p95} 分</dd></div>
        <div><dt>独立复核的硬违规</dt><dd>${v.hard_violations}</dd></div>
        <div><dt>该步骤计算与复核</dt><dd>${fmt(v.elapsed*1000,3)} 毫秒</dd></div>
        ${v.primary_before==null?'':`<div><dt>峰值或紧邻长课增加</dt><dd>${v.primary_before} → ${v.primary_after} 人</dd></div>
          <div><dt>调至其他班的增额</dt><dd>${v.shifted} 席</dd></div>`}
      </dl><p class="note">每种处理的计时不含共用索引。负荷优化从最低增额方案开始，时间单列。课堂峰值按实际教学分钟估计，作业和批改用时未知。</p>
    </details>
  </section>`
}

function courseCell(d,k,cls){
  if(!k)return '<div class="ec-blank">未完整获配</div>'
  const r=d.classroom[k]
  return `<div class="ec-unit ${cls}"><b>${h(name(r))}</b><span>${h(clock(r))}</span>
     <small>${h(r.room)} · ${h(k)}</small></div>`
}

function student(d,v){
  if(!v.changes.length)return `<section class="card ec-panel"><h2>逐人复盘</h2><p class="ec-none">原课表中无人持有该班。<br>受损组恢复率不适用。</p></section>`
  const selected=v.changes.find(x=>x.sid===person)||v.changes[0]
  const comparison=v.guarded?d.strategies.find(s=>s.mode==='approval').changes.find(x=>x.sid===selected.sid):null
  const before=comparison?comparison.now:selected.before, after=selected.now
  const reference=comparison?'最低增额':'撤班前'
  const extract=(route,g)=>route?.sections.find(k=>d.classroom[k].course===g&&d.classroom[k].kind==='DIS')
  const courses=selected.group.map(g=>{
    const a=extract(before,g),b=extract(after,g)
    if(!a&&!b)return ''
    return `<div class="ec-slot">${courseCell(d,a,a===d.ccn?'ec-cancel':'')}
     <span aria-hidden="true">→</span>${courseCell(d,b,b!==a?'ec-repair':'')}</div>`
  }).join('')
  const lines=Object.entries(names).map(([key,title])=>{
    const a=before?.loads[key], b=after?.loads[key]
    return `<tr><td>${title}</td><td>${pretty(a)}</td><td>${pretty(b)}</td>
       <td class="${b>a?'ec-alert':b<a?'ec-good':''}">${delta(a,b)}</td></tr>`
  }).join('')
  const list=[...new Set([...(before?.sections||[]),...(after?.sections||[])])].map(k=>{
    const s=d.classroom[k]
    return `<li><a href="${h(s.source)}" target="_blank" rel="noopener noreferrer">${h(name(s))} · ${h(k)} ↗</a>
      <small>${h(clock(s))} · ${h(s.room)} · ${s.dates.length} 次</small>
      <small>授课署名 · ${h(s.teaching.join(' / ')||'未公开')} · 预约自 ${time(s.start)}</small></li>`
  }).join('')
  return `<section class="card ec-panel">
    <div class="ec-row"><h2>逐人复盘</h2>${badge(selected.direct?'直接受损':selected.before?'联动换班':'原未获配','neutral')}</div>
    <div class="ec-pick">${pick('person','模拟学生',v.changes.map(x=>[x.sid,x.sid+' · '+(x.direct?'受损':x.before?'联动':'新增')]),selected.sid)}
       <div><small>请求组合</small><b>${h(selected.group.join(' + '))}</b></div></div>
    <div class="ec-slot ec-slot-label"><span>${reference}</span><span></span><span>${h(byKey(labels,v.mode))}</span></div>
    ${courses}
    <div class="ec-micro">
     ${['peak','adjacent','days'].map(k=>`<div><span>${names[k]}</span>
        <b>${pretty(before?.loads[k])} → ${pretty(after?.loads[k])}</b></div>`).join('')}
    </div>
    ${after?'':'<p class="ec-alert">该请求没有恢复，空白负荷不计为改善。</p>'}
    <details class="ec-fold"><summary>完整班号、地点与九项负荷</summary>
      <ul class="ec-routes">${list}</ul>
      <table class="ec-table"><thead><tr><th>指标</th><th>${reference}</th><th>复盘</th><th>变化</th></tr></thead><tbody>${lines}</tbody></table>
      <p class="note">授课署名为公开标签的匿名索引。课堂用通常起始时间，逐次日期随复盘文件导出。负荷变化只在两份完整课表间比较。</p>
    </details>
  </section>`
}

function approvals(d,v){
  const table=Object.keys(d.classroom).filter(k=>d.classroom[k].parent===d.classroom[d.ccn].parent&&d.classroom[k].kind==='DIS')
   .sort().map(k=>{
    const x=d.classroom[k]
    const diff=v.changes.reduce((n,r)=>n+Number(!!r.now?.sections.includes(k))-Number(!!r.before?.sections.includes(k)),0)
    return `<tr><td>${h(k)}${d.ccn===k?' · 已撤':''}</td><td>${h(x.room)}</td><td>${x.held}</td><td>${x.held+diff}</td>
       <td>${k===d.ccn?'—':x.ceiling}</td><td>${k===d.ccn?'—':v.additions[k]||0}</td>
       <td>${pretty(d.max_approvals[k])}</td></tr>`
   }).join('')
  return `<details class="card ec-ledger"><summary>同课讨论班的席位账本与来源</summary>
     <p>固定其他课时，原上限最多恢复 ${d.free_bound} 人，允许假设增额后最多恢复 ${d.physical_bound} 人。
        ${!d.affected?'本次无人受损。':d.target_possible?'达到所选目标最少需要 '+d.target_cost+' 个新增名额。':'即使增额到上限，也还差 '+(d.required-d.physical_bound)+' 人。'}
        上限来自额外名额实验，不能用于限制允许其他课程一起调动的全局方案。</p>
     <div class="ec-scroll"><table class="ec-table"><thead><tr><th>CCN</th><th>教室</th><th>原分班</th><th>新分班</th>
        <th>原限额</th><th>本次增额</th><th>增额上限</th></tr></thead><tbody>${table}</tbody></table></div>
     <p>分班数来自模拟。当前情景只核算公开 ECON 子集，未证校方允许扩班或教师能承接额外工作。
        课程目录含 ${d.teacher_labels} 个已有授课标签，${d.missing_labels} 个班次没有可核署名。未计入全校真实可行率。</p>
     <a target="_blank" rel="noopener noreferrer" href="${h(d.classroom[d.ccn].source)}">校方讨论班面板 ↗</a>
     <p>所选完整方案 SHA-256</p><code>${h(v.assignment_hash)}</code>
  </details>`
}

export function economics(){
  if(!state)return fail?`<p class="empty">${h(fail)} <button data-eco="retry">重试</button></p>`:
      '<div class="pending" role="status">正在核对撤班前的完整课表、席位和负荷记录…</div>'
  const d=state, v=d.strategies.find(s=>s.mode===mode), event=d.classroom[d.ccn]
  const alert=d.affected&&100*v.recovered<d.affected*d.target
  return `<section class="ec-view" aria-busy="${waiting}">
    <div class="overview"><div class="headline">
      <div class="row"><h1>Berkeley · 讨论班复盘</h1>${badge('2026 秋季','neutral')}</div>
      <div class="row subtype">${badge('公开课表仿真','sky')} <span>模拟学生 · 不计入全校验收 · 不改工作区</span></div>
    </div><button data-eco="download" class="dark">${icon('export')} 导出复盘</button></div>
    <fieldset class="ec-scope" ${waiting?'disabled':''}>
      ${controls(d)}
      ${waiting?'<div class="ec-wait" role="status">正在逐人核验新情景…</div>':''}
      <div class="ec-band">
        <div class="ec-event"><span>撤销 · ${h(event.ccn)}</span><strong>${h(name(event))}</strong><small>${h(clock(event))} · ${h(event.room)}</small></div>
        ${metric('直接受损',fmt(d.affected)+' 人',d.affected?'目标至少恢复 '+d.required+' 人':'恢复率不适用')}
        ${metric('本方案恢复',d.affected?ratio(v.recovered,d.affected):'—',v.recovered+' / '+d.affected+' 人',alert?'ec-alert':'ec-good')}
        ${metric('完整获配',ratio(v.K,d.N),fmt(v.K)+' / '+fmt(d.N)+' 人')}
        ${metric('新增登记名额',fmt(v.extra)+' 席',v.extra?'须另获批准':'原登记上限')}
      </div>
      <div class="ec-grid">${comparison(d,v)}${student(d,v)}</div>
      ${approvals(d,v)}
    </fieldset>
  </section>`
}

function download(){
  const body={...state,selected_strategy:mode,notice:'Simulated public course data. No institutional assignment.'}
  const file=new Blob([JSON.stringify(body,null,2)],{type:'application/json'})
  const url=URL.createObjectURL(file)
  const a=document.createElement('a')
  a.download='berkeley-'+state.tag+'-ccn'+state.ccn+'-'+state.target+'.json'
  a.href=url
  a.click()
  setTimeout(()=>URL.revokeObjectURL(url),3000)
}
document.addEventListener('click',e=>{
  const button=e.target.closest('[data-eco]')
  if(!button||!current()||waiting)return
  const action=button.dataset.eco
  if(action==='retry')return load(requested||start)
  if(action==='download')return download()
  if(action==='example'){
    mode=last[1]='eight'
    return load(attendanceExample,'ec-view-eight')
  }
  if(action==='mode'){
    mode=button.dataset.value
    last[guardOrder.includes(mode)?1:0]=mode
    refresh()
    document.getElementById(button.id)?.focus({preventScroll:true})
  }
})
document.addEventListener('change',e=>{
  const id=e.target.id
  if(!id.startsWith('econ-')||!current()||waiting)return
  if(id==='econ-person'){
    person=e.target.value
    refresh()
    $('#econ-person')?.focus({preventScroll:true})
    return
  }
  const criteria=state.contexts.find(x=>x.pair_share===Number($('#econ-share').value)&&x.gap===Number($('#econ-walk').value)&&x.policy===$('#econ-room').value)
  load({tag:criteria.scenario_id,ccn:$('#econ-ccn').value,target:$('#econ-target').value},id)
})
