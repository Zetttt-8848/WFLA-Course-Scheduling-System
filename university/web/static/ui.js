// Small shared DOM helpers. All identifiers and imported text are escaped at the display boundary.
export const $ = (q,root=document) => root.querySelector(q)
export const $$ = (q,root=document) => Array.from(root.querySelectorAll(q))
export const h = value => String(value ?? '—').replace(/[&<>"']/g, c => (
  {'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[c]))
export const L = (map,k) => Object.hasOwn(map,k) ? h(map[k]) : h(k)
export const fmt = (x,n=1) => x==null?'—':Number(x).toLocaleString('zh-CN',{maximumFractionDigits:n})
export const pct = x => x==null?'—':fmt(x*100,2)+'%'
export const ratio = (a,b) => {
  if(!b || a==null)return '—'
  const n=100*a/b
  // Reserve the displayed threshold for ratios that actually attain it.
  if(100*a<95*b && n>=94.995)return '低于 95%'
  return pct(a/b)
}
export const sign = x => x==null?'—':(x>0?'+':'')+fmt(x)
export const join = (xs,sep='、') => xs?.length ? xs.map(h).join(sep) : '—'
export const uniq = xs => [...new Set(xs.filter(x=>x!=null && x!==''))].sort((a,b)=>String(a).localeCompare(String(b),'zh-CN',{numeric:true}))
export const time = t => String(Math.floor(t/60)).padStart(2,'0')+':'+String(t%60).padStart(2,'0')
export const date = d => Number(d.slice(5,7))+'月'+Number(d.slice(8,10))+'日'
export const add = (x,n) => new Date(Date.parse(x)+86400000*n).toISOString().slice(0,10)
export const weekday = x => (new Date(x).getUTCDay()+6)%7
export const week0 = x => add(x,-weekday(x))
export const wkdays = ['周一','周二','周三','周四','周五','周六','周日']
export const method = {
  issued:'已发放选课',fill:'保留原课 · 补排余位',
  rest:'固定名册 · 保护课间休息',
  'same-building':'同楼调配 · 保护原完整者','shared-book':'扩大教室搜索 · 保护原完整者',
  'same-building-days-11':'同楼调配后调课 · 均衡','same-building-days-21':'同楼调配后调课 · 学生优先',
  'same-building-days-12':'同楼调配后调课 · 教师优先','shared-book-days-11':'扩展搜索后调课 · 均衡',
  'shared-book-days-21':'扩展搜索后调课 · 学生优先','shared-book-days-12':'扩展搜索后调课 · 教师优先',
  published:'固定原排课',coverage:'覆盖优先',physical:'班号合并',flow:'分层选课',fair_flow:'最差组优先',exchange:'同条件调剂',decomposed:'分步排课',balanced:'师生均衡',
  'balanced-1-1':'师生均衡','balanced-2-1':'学生优先','balanced-1-2':'教师优先',
  'retime-1-1':'固定名册调课','retime-2-1':'固定名册 · 学生优先','retime-1-2':'固定名册 · 教师优先',
  'rest-1-1':'保护课间休息','rest-2-1':'保护休息 · 学生优先','rest-1-2':'保护休息 · 教师优先',
  'readiness-1-1':'预留机动空间','readiness-2-1':'机动 · 学生优先','readiness-1-2':'机动 · 教师优先',
  none:'仅撤下失效安排',local:'局部修复',global:'全局重排',imported:'外部方案',stable:'稳定优先','stable-balanced':'稳定与均衡'}
export const eventLabel = {instructor_absence:'教师请假',lab_closure:'实验室关闭',building_closure:'整栋楼停用',
  demand_surge:'必修课需求增长',section_cancelled:'班次取消',travel_delay:'通勤延长',compound:'多事件叠加'}
export const levels = {light:'轻度',medium:'中度',heavy:'重度'}
export const cases = {reference:'基准联选',smaller:'小组减至 15 人',overflow:'每组 25 人申请 20 席',
  'no-walk':'跨楼 0 分钟','walk-ten':'跨楼 10 分钟','walk-twenty':'跨楼 20 分钟','walk-heavy':'跨楼 35 分钟',
  'option-requests':'同时申请自选课','constant-intensity':'统一课堂强度 3',
  base:'基础需求',normal:'常态',low:'较低需求',high:'较高需求',delay:'转场延长',
  shared_outside:'外部占用增加',no_reserved_eligibility:'无预留资格',reduced:'容量收紧',ceiling:'席位上界',
  light:'轻量需求',surge:'需求增长',tight:'资源紧缺',travel15:'转场 15 分钟'}
export const dims = {campus:'校区',major:'专业',year:'年级',discipline:'学科',major_year:'专业 × 年级',affected:'直接受损'}
export const origins = {public_simulation:'公开课表 · 需求仿真',synthetic:'合成压力测试',real_partial:'局部数据 · 待核实',real_full:'全校申报 · 待独立核准'}
export const components = {LEC:'讲课',LAB:'实验',DIS:'讨论',REC:'习题',EXTRA:'附加课',STU:'工作室',
  LEC1:'讲课',SEM:'研讨',L:'讲课',lecture:'讲课',lab:'实验'}
export const modes = {OPTIMAL:'最优',FEASIBLE:'可行',UNKNOWN:'未判定',INFEASIBLE:'无可行解',WITHDRAWN:'已撤下',
  NO_SAFE_PLAN:'无有效课表',MODEL_INVALID:'模型无效',LIMIT:'达到上限',CHECKED:'已复核',
  CHECKED_INCUMBENT:'已有核验方案',FALLBACK:'维持原方案',OVER_BUDGET:'超出预算'}
export const reasons = {credits:'学分要求未满足',incomplete:'资料不全',hard_violation:'违反硬约束',input_hash:'输入版本不符',
  malformed:'方案格式错误',student_overlap:'学生撞课',student_travel:'学生转场不足',credit_overload:'超学分上限',
  room_overlap:'教室冲突',room_closed:'使用关闭教室',teacher_unavailable:'教师不可用',teacher_overlap:'教师撞课',
  room_capacity:'超过物理容量',room_equipment:'设备不符',unqualified:'教师资质不符',teacher_load:'教师负荷超限',
  over_capacity:'超出班次容量',under_minimum:'低于最低开班人数',reserved_seat:'预留席位冲突',missing_student:'分配缺少学生',
  unknown_student:'未登记学生',eligibility:'资格不符',section_eligibility:'不具备班次资格',accessibility:'无障碍要求不符',
  unapproved_registration_set:'班次组合未获准',registration_set_eligibility:'不具备联选组合资格',
  split_registration_group:'整组注册被拆分',
  shared_offered_limit:'开班总名额超限',shared_opening_limit:'开班数量超限',
  retroactive_enrollment:'不允许追溯选课',unauthorized_substitute:'未获准的替代',same_physical_course:'重复计同一门课',
  missing_or_incompatible_component:'组件缺失或联选不符',lost_protected:'未保障优先群体',section_lock:'锁班变动',
  required_closed:'必开班缺失',unknown_option:'无许可的安排',insufficient_contact:'教学时长不足',offering_count:'开班数不符',
  unschedulable:'班次不可排',past_time:'试图改变已授课时段',no_teaching_date:'没有有效教学日期',student_unavailable:'学生不可用',
  corequisite_group:'缺共修组',prerequisite_group:'缺先修组',exclusion:'互斥课程',unverified_demand:'请求未经确认',
  teacher_travel:'教师转场不足',cancelled:'使用了取消班次',capacity:'班次超容量',shared_capacity:'共享席位超额',
  reserve:'预留席位不足',component:'缺少必要组件',prerequisite:'先修未满足',corequisite:'共修未满足',plan_roster:'名册不一致'}
export const why = x => x?.startsWith('missing:')?'缺少请求 '+h(x.slice(8)):L(reasons,x)
export const reasonCounts = xs => Object.entries(xs||{}).map(([r,c])=>why(r)+' × '+fmt(c)).join(' · ')||'—'
export const badge = (text,cls='neutral') => `<span class="badge ${cls}">${text}</span>`
export const mark = (value,yes='达到',no='未达',na='待核验') => value==null?badge(na):value?badge(yes,'mint'):badge(no,'amber')
export const link = (href,label) => typeof href==='string' && /^https?:\/\//i.test(href)?
  `<a class="link" href="${h(href)}" target="_blank" rel="noopener noreferrer">${h(label)} ↗</a>`:h(label)
export const option = (value,label,selected) => `<option value="${h(value)}" ${String(selected)===String(value)?'selected':''}>${h(label)}</option>`
export const options = (map,val) => Object.entries(map).map(([k,v])=>option(k,v,val)).join('')
export const field = (label,id,inside,extra='') => `<label class="field">${label}<select id="${id}" ${extra}>${inside}</select></label>`
export const empty = text => `<div class="empty">${text}</div>`
export const data = s => h(JSON.stringify(s))
export const table = (head,rows,note='当前条件下没有记录',cls='',stacked=false) =>
  rows.length?`<div class="scroll ${cls}" tabindex="0"><table><thead><tr>${head.map(x=>'<th scope="col">'+x+'</th>').join('')}</tr></thead>
  <tbody>${rows.map(row=>'<tr>'+row.map((v,i)=>'<td'+(stacked?' data-label="'+h(head[i])+'"':'')+'>'+(v??'—')+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`:empty(note)
export const facts = pairs => `<dl class="facts">${pairs.map(([k,v])=>'<dt>'+k+'</dt><dd>'+(v??'—')+'</dd>').join('')}</dl>`
export const line = (a,b) => `<div class="line"><span>${a}</span><b>${b??'—'}</b></div>`
const shapes = {
  down:'m6 9 6 6 6-6', left:'m15 6-6 6 6 6',right:'m9 6 6 6-6 6',
  import:'M12 15V3m-5 5 5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5',
  export:'M12 3v12m-5-5 5 5 5-5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5',
  calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM3 10h18M8 3v4m8-4v4M9 10v11m6-11v11',
  grid:'M3 3h18v18H3zM9 3v18m6-18v18M3 9h18M3 15h18',
  list:'M8 5h13M8 12h13M8 19h13M3 5h.15M3 12h.15M3 19h.15',
  check:'m5 12 4 4 10-10', verify:'M12 2 3 6v5q.5 7 9 11 8.5-4 9-11V6ZM8.5 12l2.5 2.5 4.5-5',
  play:'M6 5q0-2 2-1l12 7q1.5 1 0 2L8 20q-2 1-2-1z', tune:'M3 7h5m4 0h9M3 17h9m4 0h5M8 5h4v4H8zM12 15h4v4h-4z',
  reset:'M3 10a9 9 0 1 1 1 7M3 4v6h6', layers:'m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  school:'m2 8 10-5 10 5M3 21h18M5 10h14M6 10v8m6-8v8m6-8v8', info:'M12 11v6m0-10v.5M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0',
  bolt:'M13 2 4 14h7l-1 8 10-12h-8z', close:'m6 6 12 12M6 18 18 6',
  user:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21q.5-7 8-7t8 7',clock:'M12 6v6l4 2M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0'
}
export const icon = key => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${shapes[key]}"/></svg>`
export const btn = (doit,label,cls='',attr='') => `<button data-do="${doit}" class="${cls}" ${attr}>${label}</button>`
export const find = (action,value,body,cls='link') => btn(action,body,cls,`data-key="${h(value)}"`)
export const kv = (k,v) => `<span class="stat"><small>${k}</small><b>${v}</b></span>`
export const view = {catalog:null,d:null,version:null,research:null,school:null,mode:'all',person:'',kind:'week',offset:null,
  role:'student',axis:'all',low:false,compare:'active',expand:false}
export function modal(name,body,wide=false){
  $('#modal-name').textContent=name
  $('#modal').classList.toggle('wide',wide)
  $('#body').innerHTML=body
  $('#body').scrollTop=0
  if(!$('#modal').open) $('#modal').showModal()
  $('#modal').querySelector('button').focus({preventScroll:true})
}
export function close(){ $('#modal').close() }
export const exportLink = (name,text,cls='btn')=>`<a download="${name}" class="${cls}" href="/export/${name}?version=${view.version}">${text}</a>`
export const scopeTitle = d => L(origins,d.evidence_type)
export function weekDates(d){
  const start=week0(d.calendar.first),last=week0(d.calendar.last)
  const all=[]
  for(let day=start;day<=last;day=add(day,7))all.push(day)
  return all
}
export function setup(next,reset=false){
  const d=next.view
  view.d=d
  view.version=next.version
  if(reset){
    view.school=d.school_id
    view.mode='all';view.person='';view.axis='all';view.low=false
  }
  if(reset || view.offset===null || d.incident){
    const list=weekDates(d), earliest=d.incident?.event.cutoff||d.calendar.first
    const first=d.sections.flatMap(s=>s.blocks.map(t=>t[0])).filter(v=>v>=earliest).sort()[0]
    view.offset=Math.max(0,list.indexOf(week0(first||earliest)))
  }
}
