import {h,L,fmt,pct,ratio,sign,view,btn,mark,method,icon,find,kv,join,field,option,options,facts,table,link,empty,
        badge,why,reasonCounts,dims,eventLabel,levels,cases,origins} from './ui.js'

import {runCard} from './runs.js'
import {accessReport} from './fill.js'

const metrics={peak:'峰值 · 强度分钟',adjacent_high:'相邻高负荷次数',high_same_day:'同日高负荷',longest_run:'最长连续分钟',
  missed_meals:'缺少用餐窗口',long_gaps:'长空档次数',gap_minutes:'空档分钟',fragmented_gaps:'碎片空档',
  early:'早课',late:'晚课',travel_minutes:'通勤分钟',building_changes:'跨楼次数',campus_changes:'跨校区次数',days:'到校天数',
  class_minutes:'授课总分钟',prep_variety:'备课种类',prep_window_min:'连续备课窗口下限',preference_rate:'偏好满足比例',
  unpopular:'不受欢迎时段',async_minutes:'异步分钟',homework_minutes:'作业分钟',prep_minutes:'备课分钟',grading_minutes:'批改分钟'}
const asMetric=(metric,val)=>metric==='preference_rate'?pct(val):fmt(val)
const colHead=(text,more='')=>`<div class="titleline"><h2>${text}</h2>${more}</div>`
function groups(d){
  const axes=Object.fromEntries([['all','所有维度'],...Object.entries(dims).filter(([k])=>d.groups.some(g=>g.axis===k))])
  if(!Object.hasOwn(axes,view.axis))view.axis='all'
  const visible=d.groups.filter(g=>(view.axis==='all'||g.axis===view.axis)&&(!view.low||!g.threshold_met))
  return `<section class="card stack">
    ${colHead('分组覆盖',badge(d.stats.groups_below+' 个组低于 95%',d.stats.groups_below?'amber':'mint'))}
    <div class="row between"><select aria-label="选择分组维度" id="axis">${options(axes,view.axis)}</select>
      <label class="check"><input id="low" type="checkbox" ${view.low?'checked':''}>只看未达线分组</label></div>
    ${table(['维度','分组','完整 / 总数','完整率','组内 95%','未完整原因'],visible.map(g=>{
      const name=join(g.labels,' · ')
      const key=g.axis==='major_year'?'major':g.axis
      return [L(dims,g.axis),g.axis==='affected'||g.labels[0]==='(unknown)'?name:find(key,g.labels[0],name),
        fmt(g.K)+' / '+fmt(g.N),`<div class="fraction"><i style="--ratio:${100*g.rate}%"></i>${ratio(g.K,g.N)}</div>`,mark(g.threshold_met),reasonCounts(g.reasons)]
    }),'当前筛选中没有分组','limit-table')}
    <p class="sub">按完整率从低到高排列。双专业进入两个分组，总人数只计一次。未完整原因可重叠。点击标签查看对应课表。</p></section>`
}
function loads(d){
  const pair=d.paired
  const role=view.role
  const stats=d.stats[role]
  const pop=stats[view.compare]
  const ref=pair?.[role]
  const primary=ref?.paired.peak
  const people=(role==='student'?d.students:d.teachers).filter(p=>view.compare==='all'||(role==='student'?p.complete:p.sections?.length))
  const keys=Object.keys(metrics).filter(k=>pop[k]?.n)
  const rows=keys.map(k=>{
    const v=pop[k]
    return [metrics[k],fmt(v.n),...['mean','median','p90','p95','max'].map(z=>asMetric(k,v[z]))]
  })
  const exact=Object.keys(metrics).filter(k=>ref?.paired?.[k]?.before.n).map(k=>{
    const v=ref.paired[k]
    return [metrics[k],fmt(v.before.n),asMetric(k,v.before.mean),asMetric(k,v.after.mean),asMetric(k,v.before.p95),
      asMetric(k,v.after.p95),sign(v.difference.median),sign(v.difference.p90),sign(v.difference.p95),fmt(v.improved),fmt(v.worse)]
  })
  people.sort((a,b)=>b.load.peak-a.load.peak||b.load.adjacent_high-a.load.adjacent_high||a.id.localeCompare(b.id))
  return `<section class="card stack">
    ${colHead('师生负荷',`<div class="seg" role="group" aria-label="负荷角色">${['student','instructor'].map(k=>
      btn('role',k==='student'?'学生':'教师',role===k?'chosen':'',`data-key="${k}" aria-pressed="${role===k}"`)).join('')}</div>`)}
    <div class="row between"><select aria-label="负荷统计对象" id="compare">${options({active:role==='student'?'完整获配学生':'实际授课教师',all:'名册全体'},view.compare)}</select>
      <span class="sub">共 ${fmt(people.length)} 人</span></div>
    <div class="tiles">${kv('单日峰值 P95',fmt(pop.peak.p95))}${kv('最重单日峰值',fmt(pop.peak.max))}
      ${kv('相邻高负荷总次',fmt(pop.adjacent_high.total))}${kv('连续最长 · 分钟',fmt(pop.longest_run.max))}</div>
    <p class="sub">课堂强度 × 分钟按日求和，取每人最高值再计算分位数。强度 ≥ 4 且间隔不超过 15 分钟计一次相邻。未观测的作业和备课量留空。</p>
    ${table(['指标','有效人数','均值','中位数','P90','P95','最大值'],rows)}
    ${pair?`<h3>相同人员的配对变化</h3>
      <div class="row">${badge(L(method,d.previous.label)+' → '+L(method,d.stats.label))}
        ${mark(pair.no_loss_guard,'通过保护检查','存在退化')}
        ${mark(pair.both_primary_improved,'师生峰值双降','未同时改善')}</div>
      <p class="sub">共同活跃 ${fmt(ref.common)} 人。峰值改善 ${fmt(primary.improved)} 人，恶化 ${fmt(primary.worse)} 人。
      学生原完整者失配 ${fmt(pair.lost.length)} 人，已获必修数下降 ${fmt(pair.mandatory_losses.length)} 人。</p>
      ${table(['指标','人数','原均值','新均值','原P95','新P95','差值中位数','差值P90','差值P95','改善','恶化'],exact)}
      <p class="sub">差值为新减原。到校天数等指标没有统一的改善方向。保护检查同时比较全体与共同人群的最大峰值、相邻高负荷总数、获配和必修。</p>
      <details><summary>查看失配与必修退化人员</summary>
      <p>失配 · ${join(pair.lost)}</p><p>必修减少 · ${join(pair.mandatory_losses)}</p></details>`:
      '<p class="sub">保留同一批人员的上一版课表后可查看配对变化。</p>'}
    <div class="titleline"><h3>个人明细</h3>${find('lookup',role,icon('user')+'查找匿名人员','compact')}</div>
    ${table(['匿名标识','峰值','连续分钟','相邻高负荷','缺用餐窗口','通勤分钟','到校天数','逐日'],people.map(p=>[
      find(role,p.id,h(p.id)),...[p.load.peak,p.load.longest_run,p.load.adjacent_high,p.load.missed_meals,p.load.travel_minutes,p.load.days].map(n=>fmt(n)),
      find('profile',p.id,'查看')]),'当前对象无可用记录','limit-table')}
  </section>`
}
function figGroups(d){
  if(!d.fig)return ''
  const rows=d.fig.groups
  const deficit=rows.filter(x=>x.K*100<x.N*95)
  const gains=rows.filter(x=>x.previous!=null&&x.K>x.previous)
  const causes={specialized_room_unverified:'实验场地未确认',meridian_missing:'时刻上下午不明',online_time_unknown:'线上时刻未确认',
    walk:'楼间转场不足',overlap:'上课重叠',reserved_limit:'预留名额不足'}
  const paint=x=>x.K*100<x.N*95?'short':x.previous!=null&&x.previous<x.K?'gain':'full'
  const squares=rows.map(g=>{
    const desc=g.id+' · '+g.K+' / '+g.N+' · '+g.courses.join('、')
    return btn('fig',h(g.id.slice(4))+'<small>'+g.K+'/'+g.N+'</small>','cohort-cell '+paint(g),
      'data-key="'+h(g.id)+'" aria-label="'+h(desc)+'" title="'+h(desc)+'"')
  }).join('')
  const lines=[...rows].sort((x,y)=>x.K/x.N-y.K/y.N||x.id.localeCompare(y.id)).map(g=>{
    const known=[...new Set([...g.blocked,...g.bounds])]
    const gap=g.K===g.N?'—':known.length?known.map(v=>L(causes,v)).join('、'):'需复核共享资源及开班约束'
    return [find('fig',g.id,h(g.id)),join(g.courses),fmt(g.previous),fmt(g.K)+' / '+fmt(g.N),fmt(g.upper),
      g.previous==null?'—':sign(g.K-g.previous),gap,g.students.length?find('student',g.students[0],h(g.students[0])):'—']
  })
  return `<section class="card stack" id="cohort-ledger">
    ${colHead('首年联选 · 逐组获配',badge(deficit.length+' 组低于 95%',deficit.length?'amber':'mint'))}
    <p class="sub">每格为组号和完整人数 / 申请人数。选择组号查看该组实际课表。分母共 ${fmt(d.fig.total)} 人，主修未知。新增需求仅在获得组别许可时列入组内。</p>
    <div class="row cohort-key"><span>达线</span><span class="gain">达线且获配增加</span><span class="short">低于 95%</span>
      ${d.previous||d.incident?'<small>获配人数增加的组共 '+gains.length+' 个</small>':''}</div>
    <div class="cohort-grid">${squares}</div>
    <details><summary>核对每组的原始要求与阻塞原因</summary>
    ${table(['组号','原始课程','此前完整','当前完整','组内上界','增减','已知缺口','首名申请者'],lines,'未登记','limit-table')}</details>
  </section>`
}
export function analysis(){
  const d=view.d, s=d.stats
  if(!s?.valid)return empty('本方案尚无可独立核验的课表。<br><a href="#schedule" class="btn primary">返回工作台</a>')
  return `<div class="stack">
    <section class="card tiles">${kv('完整获配',fmt(s.K)+' / '+fmt(s.N))}${kv('已满足必修',fmt(s.required_met)+' / '+fmt(s.required))}
    ${kv('原首选',fmt(s.first_choices)+' / '+fmt(s.choice_total))}${kv('获准替代',fmt(s.approved_alternatives)+' / '+fmt(s.choice_total))}</section>
      ${accessReport(d)}${figGroups(d)}${groups(d)}${loads(d)}</div>`
}
const sc=x=>x.split('.').map((k,i)=>k==='normal'?'常态':L(i?levels:eventLabel,k)).join(' · ')
const runTable=series=>table(['场景','方法','K / N','硬违规','低覆盖组','样本线','学生 P95','教师 P95','运行秒'],
  series.map(x=>[L(cases,x.setting||x.scenario_id),L(method,x.method||x.run_id),fmt(x.K)+' / '+fmt(x.N),
    fmt(x.hard_violations),fmt(x.groups_below),mark(x.threshold_met,'达到','未达','未评估'),fmt(x.student_load_p95),
    fmt(x.instructor_load_p95),fmt(x.runtime_s,2)]))
const programTags=['关联资料','具名课单','培养样表','年级课号','同表四年课号']
const editionNames={current:'含 2026–27 依据',historical_only:'仅旧版',future_only:'未来项目',
  undated_only:'未标学年',cohort_only:'指定旧届起',historical_undated:'历史及未标年',
  cohort_undated:'旧届起及未标年',excluded:'仍未关联'}
const gaps={excluded:'本科范围外',index_only:'仅有索引',unresolved:'归属待核'}
function termLabel(ref){
  if(ref.period==='future')return ref.edition==='2027-spring'?'拟 2027 春':'最早 2027 秋'
  if(ref.period==='cohort')return ref.edition.replace('-fall-onward',' 秋起')
  return ref.edition||'未标学年'
}
function semesterCheck(plan){
  if(!plan)return ''
  const fall=plan.fall
  const rows=plan.terms.map((x,i)=>{
    const detail=x.check==='unexplained'?'列项 '+x.minimum+'，差异待核':
      x.check==='within_range'?'范围 '+x.minimum+'–'+x.maximum:'相符'
    const url=fall?.examples[i]
    const sample=url?link(url.url,url.number):''
    return `<li><span>第${x.year}年 · 第${x.semester}学期</span><b>${x.printed} 学分</b>
      <span class="${x.check==='equal'?'':'unit-alert'}">${detail}</span>${sample}</li>`
  }).join('')
  const n=plan.terms.filter(t=>t.check==='unexplained').length
  const gap=fall?.gap
  const example=fall?`<div class="transfer-observation">
    <strong>培养示例 · 第${gap.year}年 · 第${gap.semester}学期</strong>
    <p>样表把 ${h(gap.before)} 和 ${h(gap.after)} 列在同一学期，未指定季节。</p>
    <strong>2026 秋班表 · 周一间隔 ${gap.minutes} 分钟</strong>
    <p>若两班同一周上课，${h(gap.before)} 在 ${h(gap.end)} 结束，${h(gap.after)} 在 ${h(gap.start)} 开始。
    教室位置未知，通勤仍待核实。</p>
    <p>ARCH 588 属研究生号段，本科计分所需的任课教师同意、主修系批准、书面通知与 GPA 条件均未核实。</p>
    ${link(fall.source,'秋季班表')} · ${link(fall.bands,'课号说明')} · ${link(fall.policy,'手册第 69 页')}</div>
    <p class="program-note">下表每学期列一个课号示例。另用样表中全部 ${fall.summary.printed_architecture_numbers}
    个建筑课号核对秋季班表，${fall.summary.with_fall_display} 个精确匹配。</p>`:''
  return `<details class="program-more unit-review"><summary>学期学分核对 · ${h(plan.edition)}${n?' · '+n+' 期待核':''}</summary>
    <p class="program-note">${link(plan.source,'校方学分表')} · 表头合计 ${plan.units} 学分。
    学期序号不推为秋春，也不计入上方培养样表统计。</p>
    ${example}<ol>${rows}</ol></details>`
}
function programSources(p,query){
  if(!p.urls.length){
    const candidate=p.edition?.review
    const citation=candidate?link(candidate.url,candidate.access==='index'?'候选索引 · 未计入':'候选资料 · 未计入'):''
    return p.edition?.reason?`<span class="source-gap">${gaps[p.edition.status]||'归属待核'}</span><small>${h(p.edition.reason)}</small>${citation}`:
      p.links[0]===null?'本项尚未核验':'本轮未找到资料'
  }
  const list=p.edition?.references.map(ref=>p.urls.indexOf(ref.url))??p.urls.map((_,i)=>i)
  const named=n=>p.edition?.references.find(x=>x.url===p.urls[n])
  const match=n=>p.source_titles?.[n].find(s=>s.toLocaleLowerCase().includes(query))
  const score=n=>Boolean(match(n)||[named(n)?.section,named(n)?.observation,...(named(n)?.codes??[])]
    .join(' ').toLocaleLowerCase().includes(query))
  if(query)list.sort((a,b)=>Number(score(b))-Number(score(a)))
  const source=n=>{
    const url=p.urls[n]
    const ref=named(n)
    const name=ref?ref.label+' · '+termLabel(ref):match(n)||p.source_titles?.[n][0]||
      (p.urls.length>1?'资料 '+(n+1)+' · ':'')+url.split('/')[2]
    const supported=programTags.slice(1).filter((_,i)=>p.links[i+1]?.includes(n))
    const label=supported.length?supported.join(' · '):
      ref?.period==='future'?'未来项目，仅计资料链接':
      p.links.slice(1).every(x=>x==null)?'已关联项目，其余四项未核':'仅关联项目资料'
    const cells=ref?.sample?.map(([year,term,code])=>
      '大'+['','一','二','三','四'][year]+({fall:'秋',winter:'冬',spring:'春',summer:'夏'}[term])+' '+code)
    const trace=cells?.length?`<details class="program-more plan-trace"><summary>查看 ${cells.length} 个学期课号</summary>
      <ol>${cells.map(x=>'<li>'+h(x)+'</li>').join('')}</ol></details>`:''
    return `<div class="program-ref">${link(url,name)}<span>${h(label)}</span>
      ${ref?.observation&&ref.observation!==p.edition.finding?`<p class="program-note">${h(ref.observation)}</p>`:''}${trace}</div>`
  }
  return list.slice(0,2).map(source).join('')+(list.length>2?
    `<details class="program-more"><summary>另有 ${list.length-2} 份资料</summary>${list.slice(2).map(source).join('')}</details>`:'')
}
function programList(programs,query=''){
  return table(['招生项目与目录单位','校方来源与支持范围'],programs.map(p=>{
    const units=p.units.length?`<span>${join(p.units,' · ')}</span>`:''
    const status=p.semester_check&&p.edition?.scope==='historical_only'?'目录关联仅旧版':
      p.edition?.scope!=='excluded'&&editionNames[p.edition?.scope]
    const note=p.edition?.finding&&p.urls.length?`<p class="program-note">${h(p.edition.finding)}</p>`:''
    return [`<div class="program-name">${link(p.page,p.name)}${status?badge(status,'amber'):''}</div>${units}${note}
      <small class="program-id">${h(p.id)}</small>`,programSources(p,query)+semesterCheck(p.semester_check)]
  }),'没有符合条件的目录记录。可清空关键词或切换筛选条件。','limit-table program-rows')
}
export function filterPrograms(){
  const $=id=>document.getElementById(id)
  const query=$('program-query').value.toLocaleLowerCase().trim()
  const condition=$('program-filter').value
  const period=$('program-period')?.value||'all'
  const programs=view.research.schools[view.school].programs
  const matches=programs.filter(p=>{
    const reviewed=['reach14','reach15'].includes(p.edition?.batch)
    if(period==='added'&&!(reviewed&&p.edition.references.length))return false
    if(period==='reviewed'&&!reviewed)return false
    if(period==='followup'&&p.edition?.batch!=='reach15')return false
    if(period==='ordinal'&&!p.semester_check)return false
    if(period==='prior'&&p.edition?.batch!=='reach13')return false
    if(editionNames[period]&&p.edition?.scope!==period)return false
    if(condition==='absent'&&p.links[0]?.length!==0)return false
    if(condition==='partial'&&!(p.links[0]?.length&&p.links[2]?.length===0))return false
    if(condition==='uncertain'&&!p.links.includes(null))return false
    if(/^\d$/.test(condition)){
      const positions=p.links[+condition]
      if(!positions?.length)return false
      if(period==='current'&&!p.edition.references.some(ref=>ref.period==='current'&&positions.includes(p.urls.indexOf(ref.url))))return false
    }
    const refs=p.edition?.references.flatMap(r=>[r.label,r.edition,termLabel(r),r.section,r.observation,...(r.codes??[])])??[]
    const plan=p.semester_check
    const courses=plan?.fall?.courses.flatMap(c=>[c.code,c.section])??[]
    return [p.id,p.name,p.code,p.degree,p.campus,...p.units,p.edition?.finding,...refs,
      plan?.title,plan?.degree,plan?.edition,...courses,...(p.source_titles?.flat()??[])]
      .join(' ').toLocaleLowerCase().includes(query)
  })
  $('program-count').textContent=fmt(matches.length)+' / '+fmt(programs.length)
  $('program-table').innerHTML=programList(matches,query)
}
function programPeriods(info){
  if(!info)return ''
  const choices={all:'全部目录记录'}
  if(info.semester_checks)choices.ordinal='另列学分表 · '+info.semester_checks
  if(info.reviewed)choices.reviewed='原缺口清单 · '+info.reviewed
  if(info.added)choices.added='补有资料 · '+info.added
  if(info.followup)choices.followup='本次再核 · '+info.followup
  if(info.prior_added)choices.prior='第十三版新增 · '+info.prior_added
  for(const [key,name] of Object.entries(editionNames))if(info[key])choices[key]=name+' · '+info[key]
  return `<select id="program-period" aria-label="筛选复核批次或资料学年" aria-controls="program-table">${options(choices,'all')}</select>`
}
function programAdditions(info){
  if(!info)return ''
  const title=info.reviewed?`原先缺少资料的 ${info.reviewed} 项中，${info.added} 项已有依据`:'逐项核查'
  const earlier=info.prior_added?'第十三版另有 '+info.prior_added+' 项关联。':''
  const check=info.followup?'本次再核 '+info.followup+' 项，补到 '+info.newly_linked+' 项。':''
  const terms=info.semester_checks?'选「另列学分表」核对三个建筑学位，含一组周一仅隔 10 分钟的秋季班次。':''
  const caution=info.future_only?'未来项目只计资料链接。':''
  const table=Object.entries(editionNames).filter(([k])=>info[k]).map(([k,name])=>
    `<span>${name} <b>${info[k]}</b></span>`).join('')
  return `<div class="program-update"><strong>${title}</strong>${table}
    <p>${check}${earlier}学年筛选只针对目录关联，不含单列的学分表。${caution}${terms}</p></div>`
}
function directory(p){
  const choices={all:'全部证据状态',absent:'未关联资料',partial:'有关联但未找到样表',uncertain:'有未核项'}
  const metrics=programTags.map((tag,n)=>option(n,'有'+tag,'all')).join('')
  return `${programAdditions(p.new_editions)}
    <details id="programs"><summary>检索 ${fmt(p.programs.length)} 条目录记录与来源</summary>
    <p class="sub" id="program-help">点击项目名查看招生目录。可搜专业、课号或核对说明。来源下的学期课号是样表定位，不能证明实际选课。未标年份的资料请参照原文。</p>
    <div class="program-controls"><input id="program-query" type="search" aria-label="检索专业、院系或方向" aria-controls="program-table" placeholder="专业、院系、方向或 ID">
    <select id="program-filter" aria-label="筛选培养证据" aria-controls="program-table">${options(choices,'all')}${metrics}</select>
    ${programPeriods(p.new_editions)}
    <output id="program-count" aria-live="polite">${fmt(p.programs.length)} / ${fmt(p.programs.length)}</output></div>
    <div id="program-table">${programList(p.programs)}</div></details>`
}
function bands(z){
  const titles=['2–9','10–19','20–29','30–39','40–49','50–99','100+']
  const max=Math.max(...z.section_counts)
  return `<section class="card stack" id="band-profile">
   ${colHead('有本科生参与的主班',badge(h(z.fall_year)+' 秋'))}
   <p class="sub">按班内人数分档，共 ${fmt(z.sections)} 个主班。条长按最大档缩放。</p>
   <div class="band-chart" role="list">${titles.map((t,i)=>`<div role="listitem" aria-label="${t} 人，${z.section_counts[i]} 个班">
    ${t}<span aria-hidden="true"><i style="--portion:${100*z.section_counts[i]/max}%"></i></span><b>${fmt(z.section_counts[i])}</b></div>`).join('')}</div>
   <p class="sub">${z.confirmed_subsections==null?'同年附属班分档不全。':'另有 '+fmt(z.confirmed_subsections)+' 个附属班。'}人数含同班其他层次的学生，无法据此判断余座。</p>
   ${z.header_year_conflict?'<p class="notice">表头与题干年份不一致，此处按分档题干标记。</p>':''}
   ${z.manual_web_read?'<p class="sub">已人工核读历史表。后期公开表缺少可核分档。</p>':''}
   ${link(z.source_url,'查看校方 I3 原表')}</section>`
}
function changesPanel(p){
  const revisions=p.revised.filter(x=>x.required)
  const label={release:'只放余座',floor:'允许扩容',one_short:'少一个名额'}
  return `<details><summary>相同事故与预算下的再测 · ${revisions.filter(x=>x.combined_threshold).length} / ${revisions.length} 个规定情景达到联合门槛</summary>
    <p class="sub">独立列出重排版本。首次尝试和失败记录保留，不对同一人合并不同解。</p>
    ${table(['场景','首轮 K','复测 K / N','恢复 / 受损','新增 K / N','改班 / 限制','恢复秒','复测联合'],p.revised.map(x=>[
       (x.required?'':'极端 · ')+sc(x.scenario_id),fmt(x.previous_K),fmt(x.K)+' / '+fmt(x.N),
       x.affected?fmt(x.recovered)+' / '+fmt(x.affected):'—',x.new_N?fmt(x.new_K)+' / '+fmt(x.new_N):'—',
       fmt(x.changed_sections)+' / '+fmt(x.ceiling),fmt(x.recovery_s,2),mark(x.combined_threshold)]))}
    </details><h3>新增需求的覆盖上限</h3>
    <p class="sub">改用预留完整课包的常态表，保住已完整获配者。每个组件名额只供一个学生使用，讲课和实验分别计数。</p>
    ${table(['情景','完整 / 总数','完整上限','新增完整 / 新增','新增上限','至少补组件名额','仅放余座后至少再补'],p.bounds.map(x=>[
      sc(x.scenario_id),fmt(x.K)+' / '+fmt(x.N),fmt(x.K_upper),fmt(x.new_K)+' / '+fmt(x.new_N),fmt(x.new_upper),
      fmt(x.extra_lower_bound),fmt(x.outside_existing_rooms_floor)]))}
    ${p.intake.length?`<details><summary>单独的扩容假设与少一席对照</summary>
     <p class="sub">另验新增人群完整率 ≥ 95%。相同输入引用一次测量，资源增量与原结果分开。改班额也计入改班数。</p>
     ${table(['情景','条件','完整 / 总数','新增完整 / 新增','新增组件席','房间增量','改班 / 限制','联合及新增'],p.intake.map(x=>[
        sc(x.scenario_id),L(label,x.condition)+(x.repeat_of?' · 同'+L(label,x.repeat_of):''),fmt(x.K)+' / '+fmt(x.N),
        fmt(x.new_K)+' / '+fmt(x.new_N),fmt(x.activated),fmt(x.additional_places),
        fmt(x.changed_sections)+' / '+fmt(x.edit_limit),mark(x.joint_plus_entry)]))}</details>`:''}`
}
function institutionalSupply(p){
  const flags={anchor:'主参考',earlier:'早期版',supplement:'补充',example:'既有示例',context:'背景'}
  const a=p.reference
  const order=Object.keys(flags)
  const supply=p.offerings.slice().sort((x,y)=>order.indexOf(x.coverage_role)-order.indexOf(y.coverage_role))
  return `<div class="stack" id="offering-evidence"><h3>开课证据</h3>
    <p class="sub">各组分别记录班号、课程或时段。同一班可有多条时段，有时刻的条数可能大于课程数。早期表和补充资料不可直接相加。</p>
    ${table(['用途','来源组','单位','规模','有时刻','有本科依据且有时刻'],supply.map(x=>[
      L(flags,x.coverage_role),link(x.source_example,x.scope),h(x.unit),fmt(x.records),fmt(x.timed),fmt(x.ug_timed)]))}
    ${supply.filter(x=>x.level_reference).map(x=>`<div class="notice neutral" id="level-review">
      <b>本科层次补证</b> · ${fmt(x.ug_timed)} 条时段有课号或校方层次依据。
      ${x.level_breakdown.ug_guidance?`另有 ${fmt(x.level_breakdown.ug_guidance)} 条只有一般指引，未计入。`:''}
      未核实个人许可。 ${x.level_reference.map((url,j)=>link(url,'依据 '+(j+1))).join(' · ')}
    </div>`).join('')}
    <details><summary>去重方法与逐项限制</summary>
      ${facts([['主参考去重键',h(a.anchor_key_basis)],['不同键数',fmt(a.anchor_ids)],
        ['有时刻的参考键',fmt(a.anchor_ids_with_clock)],['可比较来源组',fmt(a.comparable_sources)],
        ['不可直接比较来源组',fmt(a.incomparable_sources)],['可比各版键的并集',fmt(a.historical_ids)]])}
      <ul>${supply.map(x=>'<li>'+h(x.scope)+' · '+h(x.limitations)+'</li>').join('')}</ul>
    </details></div>`
}
function advancePanel(p){
  const base=p.callup.find(x=>x.scenario_id==='normal')
  if(!base)return ''
  const arrivals=p.callup.filter(x=>x!==base)
  const earlier=p.standby.filter(x=>x.scenario_id!=='normal')
  const label={rotations:'扩展时段',standby:'授权备用班'}
  const ratioText=(a,b)=>fmt(a)+' / '+fmt(b)
  const data=(name,record)=>[sc(record.scenario_id),name,ratioText(record.K,record.N),
     ratioText(record.new_K,record.new_N),ratioText(record.changed_sections,record.max_edits??record.edit_limit),
     fmt(record.recovery_s,3),fmt(record.hard_violations),mark(record.strict??record.joint_plus_entry)]
  return `<section class="card stack" id="callup">
    ${colHead('新增需求 · 延后启用',badge('合成回归','sky'))}
    <p class="sub">预先安排四种可选方向，空班暂缓授课。教师和房间必须保留。下表只检验已登记的三档新增需求。</p>
    ${base.room_change?'<div class="notice">本轮另获同楼教室共用权限。原权限下，讲课教室不足以承诺所有新增组合。</div>':''}
    <div class="tiles">${kv('预备人数 / 目标',ratioText(base.certified,base.H))}${kv('暂缓班 / 可暂缓班',ratioText(base.inactive,base.eligible))}
      ${kv('仍需保留的房间',fmt(base.held_rooms))}${kv('仍需保留的教师',fmt(base.held_instructors))}</div>
    <div class="held-time">
      <div><b>开学时授课</b><span>${fmt(base.staffed_minutes)} / ${fmt(base.active_minutes)} 分钟</span></div>
      <meter min="0" max="${h(base.active_minutes)}" value="${h(base.staffed_minutes)}" aria-label="启用后的授课时间占全开班时间"></meter>
      <small>全开班对照 · 暂缓 ${fmt(base.deferred)} 分钟，${fmt(base.held_seats)} 个组件席位仍须保留。</small>
    </div>
    ${table(['强度','新增完整','启用 / 限额','受扰教师','受扰原有学生','恢复秒','联合及新增'],arrivals.map(x=>[
      L(levels,x.scenario_id.split('.')[1]),ratioText(x.new_K,x.new_N),ratioText(x.changed_sections,x.max_edits),
      fmt(x.previously_unaffected_instructors_changed),fmt(x.previously_unaffected_students_changed),fmt(x.recovery_s,3),mark(x.strict)]))}
    <details id="callup-compare"><summary>对照原时段扩展、备用表与本轮结果</summary>
      <p class="sub">联合门槛同时检查常态、全体和新增人群完整率、硬约束、受损恢复、原有保障、恢复时间与改班上限。改动上限取新旧开班数较小者计算。</p>
      ${table(['情景','条件','全体完整','新增完整','改班 / 限额','恢复秒','硬违规','联合及新增'],arrivals.flatMap(x=>[
        ...earlier.filter(y=>y.scenario_id===x.scenario_id).map(y=>data(L(label,y.condition),y)),data('延后启用',x)]))}
      ${arrivals.some(x=>x.parent_bound_excludes)?'<p class="notice">即使允许换班，只要原有学生仍完整获配，原备用权限下就有事件因教室时段不足而无法达到新增人数门槛。详见工作簿内的教室证明。</p>':''}
      ${table(['强度','本次启用班号','相对全开班降低峰值的教师','相对全开班升高峰值的教师'],arrivals.map(x=>[
        L(levels,x.scenario_id.split('.')[1]),x.direct?join(x.activated):'需联合重排',fmt(x.vs_active?.instructor_better),fmt(x.vs_active?.instructor_worse)]))}
      <p class="sub">常态下，与上一轮备用方案配对，${fmt(base.instructor_better)} 位教师的单日峰值降低，${fmt(base.instructor_worse)} 位升高。双方主要指标同时改善 ${mark(base.both_primary_improved)}。</p>
    </details></section>`
}
function enrollment(b){
  const labels=['首次入学一年级','其他一年级','其他攻读学位','其他修学分']
  const modes={published_archive:'原表摘录',direct:'原表摘录',official_pdf_text_transcription:'校方 PDF 转录',
    totals_only_earlier_review:'此前仅核实总量'}
  const rows=labels.map((label,i)=>[label,fmt(b.full_time[i]),fmt(b.part_time[i]),fmt(b.all[i])])
  rows.push(['本科合计',...b.totals.map(x=>fmt(x)),fmt(b.undergraduates)])
  const delta=b.uc_delta==null?'':`<p class="sub">同期 UC 校区统计减去 B1 全体为 ${sign(b.uc_delta)} 人，减去攻读学位人数为 ${sign(b.degree_delta)} 人。两种口径分别保留。</p>`
  return `<section id="cds-entry" class="card stack">
    ${colHead('本科入学身份',badge(h(b.term)))}
    <p class="sub">Common Data Set · B1 · ${L(modes,b.mode)}。与上方 IPEDS 分期列示。</p>
    ${table(['身份','全日制','非全日制','合计'],rows)}
    <p class="sub">${b.unknown?`8 个分项中有 ${b.unknown} 个未核到，保留空值。分项合计须两种时制都有数字。`:'两种时制下的四个分项均有数字。'}入学身份不能直接确定学籍年级或选课请求。</p>
    ${delta}
    <details><summary>核对口径与原始来源</summary>
      ${facts([['学校表格',link(b.url,b.locator)],['核读日期',h(b.accessed)],['统计期',h(b.note)],
        ['攻读学位',fmt(b.degree)],['本科合计减同年 IPEDS',b.ipeds_delta==null?'未单列':sign(b.ipeds_delta)]])}
    </details>
  </section>`
}
export function research(){
  const db=view.research
  if(!db)return empty('正在核对本地进度表…')
  const list=view.catalog.schools
  if(!Object.hasOwn(db.schools,view.school))view.school=list[0].key
  const p=db.schools[view.school], c=p.headcount,cat=p.catalog
  const unverified=p.confirmation.filter(x=>x.pass_95==null)
  const emergency=p.emergency.filter(x=>x.required)
  const names={scale_normal:'规模常态',scale_lab_tight:'实验室紧缺',scale_room_floor:'补实验室',scale_one_short:'少一间',
    scale_delay:'调整时段',scale_combined:'补室并改时'}
  const rounds={'scale-redesign-v1':'第一轮','scale-balance-v2':'第二轮','scale-protect-v3':'第三轮 · 逐人保护'}
  const sums=p.curriculum
  return `<div class="research-head"><div><h1>院校证据</h1>
    <p class="sub">U.S. News 2027 暂定研究名单 · 名次不超过 40，保留并列 · ${list.length} 个报告单位</p></div>
    <select aria-label="选择院校证据" id="school">${list.map(x=>option(x.key,'#'+x.rank+'  '+x.cn,view.school)).join('')}</select></div>
    <div class="layout evidence">
    <div class="stack"><section class="card stack">
      ${colHead(h(p.info.cn),badge('真实全校 · 尚无法验证','amber'))}
      <p class="sub">${h(p.info.en)} · ${h(c.scope)} · ${h(c.enrollment_year)} 年 IPEDS</p>
      <div class="tiles">${kv('在册学生',fmt(c.students_total))}${kv('本科在册',fmt(c.undergraduates))}
        ${kv('教学人员',fmt(c.instructional_total))}${kv('教学助理',fmt(c.teaching_assistants))}</div>
      <p class="sub">教学人员包含全职与兼职。按报告单位计数，不能直接换算为当期本科授课人数或可用工时。</p>
      <details><summary>学生分层与全职职级</summary>
        ${facts([['首次入学',fmt(c.first_time)],['转入',fmt(c.transfer_in)],['继续就读',fmt(c.continuing)],['非学位',fmt(c.non_seeking)],
          ['教学人员 FTE',fmt(c.instructional_fte)],['全职 / 兼职',fmt(c.instructional_full_time)+' / '+fmt(c.instructional_part_time)],
          ['教授 / 副教授',fmt(c.professors)+' / '+fmt(c.associate_professors)],['助理教授',fmt(c.assistant_professors)],
          ['Instructor / Lecturer',fmt(c.instructors)+' / '+fmt(c.lecturers)]])}
      </details>
      <div class="notice">真实全校的 ${db.required} 个规定场景中有 ${unverified.length} 个尚未核验。完整需求、资格、可用岗位、教室及实际席位未齐，分母和分子均未确认。</div>
      <details><summary>逐场景查看真实验收状态</summary>
      ${table(['学期','情景','K','N','验证'],p.confirmation.map(x=>[h(x.term),sc(x.scenario_id),fmt(x.K),fmt(x.N),mark(x.pass_95,'通过','未通过','尚无法验证')]))}</details>
    </section>
    ${enrollment(p.entry)}
    <section class="card stack">
      ${colHead('专业与培养路径',badge(h('目录 '+p.directory_version.split('-').at(-1)+(cat.term?' · '+cat.term:''))))}
      <p>${h(cat.scope)}</p>
      <div class="tiles">${kv('原目录总数',fmt(cat.official_total))}${kv('目录记录数',fmt(cat.verified_programs))}
        ${kv('培养依据关联',fmt(sums.evidence))}${kv('含四年课号',fmt(sums.sample_with_four_year_codes))}</div>
      ${facts([['目录统计单位',h(cat.official_measure)],['具名课程清单',fmt(sums.named_list)],['示例计划',fmt(sums.sample)],
       ['含年级及课号',fmt(sums.sample_with_year_code)],['覆盖限制',h(cat.gaps)]])}
      <p class="sub">空值表示此批材料未核实该项。关联的课程清单与年级计划不代表已为该专业的所有在读学生排课。</p>
      ${directory(p)}
      ${institutionalSupply(p)}
    </section>
    ${runCard(p.simulations)}
    ${advancePanel(p)}
    <section class="card stack">${colHead('合成压力测试',badge('仅仿真','sky'))}
      <p class="sub">院校规则小规模面板，按合成需求计算。首轮全局重排有 ${emergency.filter(x=>x.combined_threshold).length} / ${emergency.length} 个规定情景同时达到覆盖、恢复、变动和运行预算线。</p>
      ${runTable(p.normal)}
      <details><summary>全局重排逐场景结果与极端测试</summary>
      ${table(['场景','K / N','恢复 / 受损','新增 K / N','改班','恢复秒','联合检查'],p.emergency.map(x=>[
        (x.required?'':'极端 · ')+sc(x.scenario_id),fmt(x.K)+' / '+fmt(x.N),x.affected?fmt(x.recovered)+' / '+fmt(x.affected):'—',
        x.new_N?fmt(x.new_K)+' / '+fmt(x.new_N):'—',fmt(x.changed_sections),fmt(x.recovery_s,2),
        mark(x.combined_threshold,'达到','未达','无解记录')]))}</details>
      ${changesPanel(p)}
      <h3>标称人数下的课程网络</h3>
      <p class="sub">仅以公开在册人数及四个入学层校准。使用合成请求、同质教学资源和固定课程网络。</p>
      ${runTable(p.scale.map(x=>({...x,method:'分组联合分配',setting:names[x.scenario_id]})))}
      <details><summary>实验室与时段条件的三轮比较</summary>
        <p class="sub">峰值 P95 采用活跃者的单日最高课堂分钟，与前表的强度加权负荷单位不同。第三轮要求保留第一轮完整获配者。</p>
        ${runTable(p.sensitivity.map(x=>({...x,method:rounds[x.run_id],setting:names[x.scenario_id]})))}</details>
    </section></div>
    <aside class="stack">
      <section class="card stack"><h2>教学制度</h2>
        ${facts([['制度',L({semester:'学期制',quarter:'学季制',trimester:'三学期制'},p.info.system)],
        ['起止',h(p.calendar.first)+' 至 '+h(p.calendar.last)],['时段模板',fmt(p.templates)],['停课区间',fmt(p.calendar.breaks.length)]])}
        ${btn('open-panel',icon('calendar')+'打开该校合成课表','primary wide')}
        ${view.catalog.public.some(x=>x.key===view.school)?btn('open-published','打开公开课表仿真','wide'):''}
      </section>
      ${bands(p.bands)}
      <section class="card stack"><h2>规则与缺口</h2>
        ${p.rules.map(r=>`<p class="rule"><b>${h(r.kind)}</b>${h(r.detail)}</p>`).join('')}
        <p class="sub">${join(p.calendar_gaps)}</p>
      </section>
      <section class="card stack"><h2>核查来源</h2>
        ${link('https://nces.ed.gov/ipeds/datacenter/DataFiles.aspx','NCES · IPEDS 数据文件')}
        ${p.sources.map(x=>`<div class="source">${link(x.url,x.source)}<small>${x.kind==='policy'?'教学规则':'专业目录'} · ${h(x.date)}</small></div>`).join('')}
      </section></aside></div>`
}
