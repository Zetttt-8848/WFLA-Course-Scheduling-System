import {L,fmt,btn,join,icon,mark,table,dims,exportLink} from './ui.js'

function measure(label,values){
  const {N,K,partial,zero}=values
  const parts=[['done',K],['part',partial],['none',zero]]
  return `<div class="access-bar">
    <strong>${label}</strong>
    <span class="access-meter" aria-hidden="true">${parts.map(([name,n])=>n?
      `<i class="${name}" style="flex:${Number(n)} 0 0"></i>`:'').join('')}</span>
    <span>${fmt(K)} / ${fmt(N)} 完整</span></div>
  <div class="access-key"><span><i class="done"></i>完整 ${fmt(K)}</span>
    <span><i class="part"></i>部分 ${fmt(partial)}</span><span><i class="none"></i>零门 ${fmt(zero)}</span></div>`
}

export function accessStrip(d){
  if(d.incident||!d.stats?.valid)return ''
  const x=d.fill
  if(!x){
    if(d.stats.label!=='issued')return ''
    return `<section class="card access-invite" aria-labelledby="access-title">
      <div><h2 id="access-title">保留已选课程，还能帮多少人排上课？</h2>
      <p>两个课号共用讲课席位，并须联选实验。30 席中有 5 席限定资格，另有 24 个研讨课名额。</p></div>
      <div>${measure('已发放',{...d.access_counts,N:d.stats.N,K:d.stats.K})}</div>
      ${btn('fill-settings','补排余位 '+icon('right'),'primary')}</section>`
  }
  const change=x.new_complete? '新增 '+fmt(x.new_complete)+' 份完整课表' :
    x.first_service?'首次有课 '+fmt(x.first_service)+' 人': x.changed?'补入课程 '+fmt(x.changed)+' 人':'本次没有新增课程'
  const message=x.finished?'固定班次下求解结束':'限时内的已核验方案，最优性未定'
  return `<section class="card access-compare" aria-label="余位补排对照">
    <div class="access-summary">
      <span class="access-tag">余位补排 · ${message}</span>
      <h2>${change}</h2>
      <p>首次有课 ${fmt(x.first_service)} 人，仍有 ${fmt(x.after.zero)} 人一门未获。原有选课均已保留。</p>
    </div>
    <div class="access-bars">${measure('补排前',x.before)}${measure('补排后',x.after)}</div>
    <div class="access-links"><a class="link" href="#groups">分组与负荷 ${icon('right')}</a>
      ${exportLink('bundle.zip','下载复核包 '+icon('export'),'link')}</div>
  </section>`
}

const transition=(x,k)=>fmt(x.before[k])+' → '+fmt(x.after[k])
const checks={adjacent_high:'高负荷连排',high_same_day:'同日高负荷集中',missed_meals:'错过用餐窗口',long_gaps:'长空档'}
export function accessReport(d){
  const x=d.fill
  if(!x)return ''
  const groups=x.access_groups.map(g=>[
    L(dims,g.axis),join(g.labels,' · '),fmt(g.N),fmt(g.before_K)+' → '+fmt(g.after_K),
    fmt(g.before_zero)+' → '+fmt(g.after_zero),fmt(g.before_one)+' → '+fmt(g.after_one),
    fmt(g.before_zero_primary)+' → '+fmt(g.after_zero_primary),fmt(g.first_service),fmt(g.new_complete)])
  const desc=Object.keys(checks).map(k=>`<li>${mark(x.risks[k]===0,'未增加','需检查')} ${checks[k]}</li>`).join('')
  const primary=x.after.inferred_primary_people
  return `<section class="card access-details" aria-labelledby="access-groups-heading">
    <div class="titleline"><h2 id="access-groups-heading">原有选课与新增机会</h2>
      ${exportLink('summary.xlsx','导出逐人对照 '+icon('export'),'link')}</div>
    <div class="access-split">
      <div><h3>相同 ${fmt(x.after.N)} 人 · 补排前后</h3>
        <dl>${[['一门未获','zero'],['恰好一门','one'],['未获首选','zero_primary'],
            ['必修获配门次','required_met'],['完整获配','K']].map(([title,key])=>
          '<div><dt>'+title+'</dt><dd>'+transition(x,key)+'</dd></div>').join('')}</dl>
        <p>恰好一门的人可能已满足全部需求。首次有课与新增完整可以重叠。${primary?
          '有 '+fmt(primary)+' 人的首选由选项顺序推定。':''}</p></div>
      <div><h3>逐人保护</h3>
        <ul>${desc}</ul>
        <p>新增课程也会增加负荷。单日峰值上升 ${fmt(x.risks.peak)} 人，最长连续上课时间增加 ${fmt(x.risks.longest_run)} 人，通勤时间增加 ${fmt(x.risks.travel_minutes)} 人。</p>
        <p>教学安排不变。教师峰值上升 ${fmt(x.instructor_peak)} 人。新增学生带来的额外批改量尚未测量。</p>
      </div>
    </div>
    <details><summary>逐组核对零门、一门与完整获配 · ${fmt(groups.length)} 组</summary>
      <p>按补排后的完整获配比例从低到高排序。双专业和学科组可能重叠，全体人数去重计算。</p>
      ${table(['维度','组别','人数','完整获配','零门','一门','无首选','首次有课','新增完整'],groups,'暂无记录','access-table',true)}
    </details>
  </section>`
}
