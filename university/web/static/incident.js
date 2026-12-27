import {$,$$,h,L,fmt,pct,ratio,time,sign,uniq,view,btn,mark,method,icon,find,kv,join,modes,field,option,options,facts,table,empty,
        badge,why,eventLabel,levels,line} from './ui.js'

const scenarioFields={
  instructor_absence:'teachers',lab_closure:'rooms',building_closure:'buildings',
  demand_surge:'new_students',section_cancelled:'sections',travel_delay:'minutes'}
const labels={teachers:'请假教师',rooms:'关闭实验室',buildings:'停用楼宇',sections:'取消班次'}
export function choiceDetails(levelOnly=false){
  const d=view.d
  const e=$('#event').value,explicit=$('#manual').checked,lev=view.catalog.levels[$('#level').value]
  const required=e==='compound'?Object.values(scenarioFields):[scenarioFields[e]]
  const input={teachers:d.teachers.map(x=>x.id),rooms:d.laboratories,buildings:uniq(d.rooms.map(x=>x.building)),sections:d.sections.filter(x=>x.choice).map(x=>x.id)}
  const items=required.map(k=>{
    if(k==='minutes')return `<label class="field">各楼之间增加的分钟数<input id="minutes" type="number" min="0" max="1440" value="${e==='compound'?0:lev.delay_minutes}"></label>`
    if(k==='new_students')return `<label class="field">新增学生 · 匿名 JSON 数组<textarea id="new_students" rows="4" spellcheck="false" placeholder="[]"></textarea></label>
        <small>沿用输入模板的 students 结构。使用新的匿名代号，提交后先登记再重排。</small>`
    const ids=uniq(input[k])
    return `<details ${e!=='compound'?'open':''}><summary>${labels[k]} · ${ids.length} 项可选</summary>
      <div class="choices">${ids.map(x=>`<label class="check"><input type="checkbox" name="${k}" value="${h(x)}">${h(x)}</label>`).join('')||
       '<span class="sub">此输入没有对应的资源。</span>'}</div></details>`
  }).join('')
  const assumptions=[required.some(k=>Object.hasOwn(labels,k))?'受影响资源比例 '+pct(lev.targeted_share):'',
    required.includes('new_students')?'新增 '+pct(lev.new_share)+' 需求':'',
    required.includes('minutes')?'跨楼增加 '+lev.delay_minutes+' 分钟':''].filter(Boolean)
  // Changing the budget must not erase the hand-entered scope or demand.
  if(!explicit||!levelOnly)$('#spec').innerHTML=explicit?items:`<p class="sub">按登记种子选择资源。${join(assumptions)}。班次实际变更数按原开班数检查。</p>`
  const maxChanges=Math.floor(Math.round(lev.max_changed_share*100)*(d.stats?.open_count||0)/100)
  $('#quick-bounds').textContent='每种策略限时 '+lev.recovery_seconds+' 秒，最多调整 '+maxChanges+' 个班。'
  $('#bounds').innerHTML=[line('恢复时限',lev.recovery_seconds+' 秒 / 策略'),
    line('改班上限',maxChanges+' 班 · '+pct(lev.max_changed_share)),
    line('新增原未受损者失配上限','0 人')].join('')
}
export function incidentValues(){
  const out={event:$('#event').value,level:$('#level').value,cutoff:$('#cutoff').value,explicit:$('#manual').checked}
  if(out.explicit){
    for(const k of Object.keys(labels))out[k]=$$('input[name="'+k+'"]:checked').map(x=>x.value)
    out.minutes=Number($('#minutes')?.value||0)
    if($('#new_students')?.value.trim()) out.roster_json=$('#new_students').value
  }
  return out
}
function incidentForm(d){
  if(!d.stats?.valid)return empty('先获取并独立核验常态课表。<br><a href="#schedule" class="btn primary">前往排课</a>')
  const local=d.identity.kind==='local'
  const choices=view.catalog.events.map(k=>`<option value="${k}" ${k==='lab_closure'&&!d.laboratories.length?'disabled':''}>${eventLabel[k]}${k==='lab_closure'&&!d.laboratories.length?' · 无实验室标识':''}</option>`).join('')
  return `<div class="layout incident-form"><section class="card stack">
    <div class="titleline"><h2>登记突发事件</h2>${badge(local?'本机输入':'模拟事件','sky')}</div>
    <p class="sub">各策略都从同一基线独立出发。生效日前的授课冻结，资源限制持续至学期结束。登记后只生成本机预览。</p>
    <div class="incident-baseline"><b>事件前完整获配 ${fmt(d.stats.K)} / ${fmt(d.stats.N)} 人</b>
      <span id="quick-bounds" role="status"></span></div>
    <div class="two">${field('事件类型','event',choices)}${field('事件强度','level',options(levels,'light'))}</div>
    <label class="field">生效日<input type="date" id="cutoff" min="${h(d.calendar.first)}" max="${h(d.calendar.last)}" value="${h(d.calendar.first)}" required></label>
    <label class="check"><input type="checkbox" id="manual" ${local?'checked disabled':''}>指定受影响资源或新增请求</label>
    <div id="spec" class="stack"></div>
    <h3>将独立比较三种处理方式</h3>
    <div class="steps">
      <div><b>仅撤下失效安排</b><p>不增加任何新安排，保留原冲突记录。</p></div>
      <div><b>局部修复</b><p>冻结无关班次与未波及学生，只在受影响范围内调整。</p></div>
      <div><b>全局重排</b><p>开放许可范围内的选择，保留硬性锁定和原未受损完整者。</p></div>
    </div>
    <div class="row end">${btn('inject',icon('bolt')+'登记并比较修复方案','primary')}</div>
  </section><aside class="stack">
    <section class="card stack"><h2>事件前基线</h2>
      ${line('人数',fmt(d.stats.K)+' / '+fmt(d.stats.N))}
      ${line('启用班次',fmt(d.stats.open_count))}
      ${line('授课教师',fmt(d.stats.teachers_used))}
      ${line('硬约束违规',fmt(d.stats.hard_violations))}
      <div class="divider"></div><h3>恢复限制</h3>
      <div class="stack dense" id="bounds"></div></section>
    <section class="card stack"><h3>谁算受损</h3>
      <p class="sub">事前完整获配、事件发生后原安排失效的人。限时恢复率始终按同一批人计算。没有受损者时不计算恢复率。</p>
      <p class="sub">切换策略只更改预览。恢复原表前必须确认受限资源已恢复，再次核验后方可回滚。</p></section>
  </aside></div>`
}
const summary=z=>z?join([...(z.teachers||[]),z.room||'异步',z.pattern||'无时段'],' · '):'—'
function outcome(d,z){
  const {event:e,impact:i}=z
  const options=Object.entries(z.options)
  const a=z.options[z.active]
  const c=a.change
  const affected=join([...e.teachers,...e.rooms,...e.buildings,...e.sections])
  const scores=options.map(([key,x])=>{
    const y=x.change
    return [`<b>${L(method,key)}</b>`,x.valid?fmt(x.K)+' / '+fmt(x.N):'无有效方案',fmt(x.hard_violations),
      y.affected?fmt(y.recovered)+' / '+fmt(y.affected):'不适用',y.new_N?fmt(y.new_K)+' / '+fmt(y.new_N):'无新增',
      fmt(y.newly_unserved),fmt(y.changed_sections),fmt(y.recovery_s,2),mark(y.combined_threshold,'达到','未达'),
      key===z.active?badge('当前预览','sky'):btn('strategy','查看','compact',
        `data-key="${h(key)}" aria-label="查看${L(method,key)}策略"`)]
  })
  const changes=(c.edits||[]).map(t=>{
    const sec=d.sections.find(x=>x.id===t.section)
    return [find('section',t.section,h(t.section)),h(sec.course),summary(sec.before),summary(sec.choice)]
  })
  const staff=Object.entries(c.instructor_effects||{}).map(([id,x])=>[find('instructor',id,h(id)),x.previously_affected?'是':'否',
     fmt(x.conflicts),sign(x.minutes),sign(x.peak),sign(x.unpopular),pct(x.preference_loss)])
  const people={affected_ids:'固定受损人群',recovered_ids:'限时恢复',unrecovered_ids:'未及时恢复',newly_unserved_ids:'原本未受损却失配',new_ids:'新增请求人群',
    reallocated_ids:'原名册安排变动',unserved_ids:'当前未完整'}
  return `<div class="stack">
    <section id="incident-comparison" tabindex="-1" class="card stack">
      <div class="titleline"><h2>${L(eventLabel,e.event)} · ${L(levels,e.level)}</h2>${btn('rollback',icon('reset')+'核对与回滚','compact')}</div>
      <p class="sub">${h(e.cutoff)} 起生效 · ${e.basis==='explicit_local'?'手动登记':'仿真'} · 原完整 ${fmt(d.original.K)}/${fmt(d.original.N)}
         · 限时 ${fmt(c.limit_s)} 秒 · 改班上限 ${pct(c.max_changed_share)}</p>
      <div class="tiles">${kv('固定受损人群',fmt(i.affected.length))}${kv('新增请求人数',fmt(e.added))}
        ${kv('失效班次',fmt(i.displaced.length))}${kv('通勤增加',fmt(e.minutes)+' 分钟')}</div>
      <p class="sub">受影响资源 · ${affected}</p>
      <details><summary>事发后原表的冲突 · ${fmt(z.error_count)} 项</summary>
        ${table(['类型','标识','班号','说明'],z.errors.map(r=>[why(r.code),h(r.entity),join(r.sections),h(r.detail)]),'无原表硬冲突')}
        ${z.error_count>z.errors.length?'<small>只显示前 150 项。</small>':''}</details>
      <p class="preview-hint" role="status">当前预览为<b>${L(method,z.active)}</b>。切换策略保留原始基线，本机不会发布课表。请核查各方案的违规和缺口。</p>
      ${table(['策略','完整 / 总数','硬违规','恢复 / 受损','新增完整 / 新增','新增失配','改班','用时（秒）','联合检查','预览'],scores,'暂无策略','strategy-results',true)}
      <p class="sub">联合检查包含总体获配、受损恢复、原完整未受损者保护、改班与预算限制。新人覆盖单列，不能用总体结果代替。</p>
    </section>
    <section class="card stack">
      <div class="titleline"><h2>${L(method,z.active)} · 影响明细</h2>${a.valid?'<a href="#schedule" class="btn">打开预览课表</a>':''}</div>
      ${a.valid?`<div class="tiles">${kv('限时恢复',c.affected?pct(c.recovery_rate):'不适用') }
      ${kv('新增完整比例',c.new_N?ratio(c.new_K,c.new_N):'无新增')}
      ${kv('波及无关学生',fmt(c.previously_unaffected_students_changed))}
      ${kv('波及无关教师',fmt(c.previously_unaffected_instructors_changed))}</div>
      <div class="row">${mark(c.within_deadline,'时限内','超出时限或内存') }${mark(c.within_change_limit,'变更合规','超出改班限制')}
         ${mark(c.victim_threshold,'受损组达到恢复线','受损组未达线','无人受损')}
         ${c.new_N?mark(100*c.new_K>=95*c.new_N,'新增组达到 95%','新增组低于 95%'):''}</div>
      <h3>变更班次</h3>${table(['班号','课程','原教师 · 教室 · 时段','新教师 · 教室 · 时段'],changes,'未变更班次')}
      <h3>教师影响</h3>${table(['教师','直接受损','新增冲突','课时分钟变化','峰值变化','不受欢迎变化','偏好满足损失'],staff,'没有教师波及记录')}
      <h3>匿名人员</h3>${Object.entries(people).map(([k,label])=>`<details><summary>${label} · ${fmt(c[k]?.length)}</summary>
        <div class="tags">${(c[k]||[]).map(id=>find('student',id,h(id))).join('')||'无'}</div></details>`).join('')}`:
      `<p class="notice">该方法没有有效分配。求解状态为 ${L(modes,a.log.status)}。不能导出无效课表，也不能把未核实的恢复人数填成零。</p>
       <p>固定受损人群 · ${join(i.affected)}</p>`}
    </section></div>`
}
export function incident(){
  const d=view.d
  return d.incident?outcome(d,d.incident):incidentForm(d)
}
