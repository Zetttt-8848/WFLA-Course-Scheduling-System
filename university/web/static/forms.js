import {$,h,L,fmt,view,btn,mark,method,icon,find,kv,join,modes,field,option,options,facts,table,empty,
        badge,why,levels,line,modal,close,scopeTitle,cases,exportLink} from './ui.js'

const policyMethods=['published','coverage','decomposed','balanced-1-1','balanced-2-1','balanced-1-2']
const initial=()=>view.d.identity
const exitNote=()=>view.d.identity.kind==='local'||view.d.action!=='opened'||view.d.incident?
  `<p class="notice">打开新数据将替换本机当前版本。${view.d.stats?.valid?exportLink('bundle.zip','先导出当前方案','link'):exportLink('input.json','先导出当前输入','link')}</p>`:''
export function demo(){
  const i=initial()
  const kinds={published:'公开课表与仿真需求',usc:'USC · 工业工程三年级仿真',fig:'UW–Madison · 首年联选仿真',panel:'院校规则 · 合成压力测试',example:'教学与验收反例'}
  modal('切换数据集',`<div class="stack">${exitNote()}
    ${field('数据类别','kind',options(kinds,i.kind==='local'?'published':i.kind))}
    <div id="demo-key"></div><div id="demo-case"></div><div id="demo-method"></div>
    <p id="demo-note" class="sub"></p>
    <div class="row between">${btn('import','从本机导入','link') }${btn('load','打开数据集 '+icon('right'),'primary')}</div></div>`)
  dataset('kind')
}
export function dataset(changed){
  const i=initial(),kind=$('#kind').value, catalog=view.catalog
  const datasets=kind==='usc'?catalog.usc:kind==='fig'?catalog.fig:catalog.public
  if(changed==='kind'){
    const data=kind==='example'?catalog.demos:catalog.schools.filter(x=>kind==='panel'||datasets.some(a=>a.key===x.key))
    const current=i.kind===kind?i.key:kind==='published'?'rice.edu':view.d.school?.key
    $('#demo-key').innerHTML=field(kind==='example'?'案例':'学校','key',data.map(x=>option(x.key,x.label||x.cn+' · '+x.en,current)).join(''))
  }
  const key=$('#key').value
  const list=datasets.filter(x=>x.key===key)
  if(changed!=='case'){
    const show=['published','fig','usc'].includes(kind)
    const chosen=kind===i.kind&&key===i.key?i.case:kind==='fig'?'reference':kind==='usc'?'ise-38-minutes-10-shared':'base'
    $('#demo-case').innerHTML=show?field('情景','case',list.map(x=>option(x.case,
      kind==='usc'?x.cohort+' 人 · 转场 '+x.gap+' 分钟 · 锁班 '+x.other+' 人':(cases[x.case]||x.case)+' · '+x.N+' 人',chosen)).join('')):''
    $('#demo-case').hidden=!show
  }
  const x=list.find(t=>t.case===$('#case')?.value)
  const choices=kind==='panel'?policyMethods:x?.methods||[]
  const caption=k=>{
    if(kind!=='usc')return method[k]
    const m=x.moves[k]
    if(!m)return '固定教室 · '+method[k]
    const label=m.increase?'假设各增 '+m.increase+' 席 · '+(m.complete?'全员':'95%')+' 下界':'可换室 · 原班额'
    return label+' · '+(m.mode==='flow'?'联合排课':'休息保护')
  }
  $('#demo-method').innerHTML=kind==='example'?'':field('核验已归档方案','method',choices.map(k=>option(k,caption(k),
    key===i.key&&i.kind===kind&&choices.includes(i.method)?i.method:kind==='fig'?'same-building':kind==='usc'?'flow':choices.includes('balanced-1-1')?'balanced-1-1':'coverage')).join(''))
  $('#demo-method').hidden=kind==='example'
  $('#demo-note').textContent=kind==='panel'?'使用该校校历与时段规则构造小型联合排课面板。所有分班、资源及占用均为仿真。':
    kind==='usc'?'四门同修共 16 学分。可换室方案允许 ISE 382 与 315 共用一间教室。增额方案分别提高 382 讲课和讨论的报名上限。学生、联选、师资和场地许可均为假设。':
    kind==='fig'?'每组 '+x.each+' 人，跨楼 '+x.transfer+' 分钟。联选组合取自校方，学生、任课岗位和教室可用性为假设。组内必须同时获配，未确认时段或实验场地仍计入缺口。':
    kind==='example'&&key==='issued'?'34 人已领到 18 门次。保留原课和原有联选实验，看看余位能让多少人首次有课。数据均为合成。':
    kind==='example'?'仅用匿名虚构数据核对硬约束和边界。打开后可在工作台更换求解策略。':
    '基于部分公开班次重建。需求、供给和资格含假设。每次打开都从原始输入复核一次。'
}
export const demoSpec=()=>({kind:$('#kind').value,key:$('#key').value,case:$('#case')?.value,method:$('#method')?.value})
export function upload(){
  modal('导入学校与学期',`<div class="stack">${exitNote()}<p>先在本机将师生信息替换为匿名代号。请勿导入姓名、联系方式、原始学号或未经授权的记录。</p>
    <p class="notice neutral">导入成功后先冻结需求。请核对人数与资料缺口，再选择求解或载入外部方案。</p>
    <div class="file-box"><label class="field">匿名输入 · campus-1 JSON 或 exchange-1 Excel<input id="upload-file" type="file" accept=".xlsx,.json"></label>
    <small>最大 48 MiB。工作簿内的公式、宏或外部引用均不接受。</small>
    <div role="status" id="file-state"></div></div>
    <div class="row">${exportLink('blank.xlsx',icon('export')+'空白模板') }
      ${exportLink('baseline.xlsx','当前输入示例')}</div>
    <details><summary>字段与核对方法</summary><p>先配置校历、通勤、教学资源和班次许可，再填写全部学生及获准课程。保留缺资料者与所有难排学生。导入后查看冻结需求、零需求说明及在册差额，再选择排课策略。</p></details>
    <div class="row between"><a href="/static/guide.html" class="link" target="_blank" rel="noopener">完整填写说明 ↗</a>${btn('upload','检查并导入','primary','disabled')}</div></div>`)
}
export function fileState(){
  const f=$('#upload-file').files[0]
  const issue=!f?'请选择本机文件。':!f.size?'文件为空，请重新选择。':
    f.size>48*1024*1024?'文件超过 48 MiB，请检查输入。':''
  $('#file-state').textContent=issue||'已选择文件。点击后在本机检查格式和名册。'
  $('[data-do="upload"]').disabled=Boolean(issue)
}
export function solve(preferred=''){
  const d=view.d
  const variants={balanced:'联合排课 · 师生均衡',coverage:'联合排课 · 覆盖优先',physical:'联合排课 · 按班号合并时段选项',
    flow:'联合排课 · 分层选课',fair_flow:'分层选课 · 改善最差组',decomposed:'分步排课'}
  if(d.has_published)variants.published='固定原有时段再分班'
  if(d.stats?.valid&&!d.incident)variants.fill='补排余位 · 保留全部已选课程'
  if(d.stats?.valid)variants.retime='固定名册 · 调整上课时间'
  if(d.stats?.valid)variants.rest='固定名册 · 保护课间休息'
  if(d.stats?.valid)variants.exchange='固定开班 · 发布前组间调剂'
  if(['synthetic','public_simulation'].includes(d.evidence_type))variants.readiness='联合排课 · 预置余量'
  modal('求解设置',`<div class="stack">
    <div class="row">${scopeTitle(d)} · ${fmt(d.meta.N)} 人 · ${fmt(d.sections.length)} 个候选班</div>
    ${d.meta.incomplete || d.meta.unaccounted ? `<p class="notice">资料不完整仍计入 ${fmt(d.meta.incomplete)} 人，在册差额 ${fmt(d.meta.unaccounted)} 人。请先核对输入范围。</p>`:''}
    ${field('排课策略','solve-mode',options(variants,preferred||(d.stats?.label==='issued'?'fill':'balanced')))}
    <div id="weight-box">${field('均衡权重 · 学生 / 教师','weights',options({equal:'1 / 1 · 同等权重',student:'2 / 1 · 倾向学生',teacher:'1 / 2 · 倾向教师'},'equal'))}</div>
    <div id="keep-box" ${d.stats?.valid?'':'hidden'}><label class="check"><input type="checkbox" id="protect" ${d.stats?.valid?'checked':''}>保护当前完整获配者</label>
      <small id="keep-note"></small></div>
    <div id="solve-explain" class="notice neutral"></div>
    <p class="sub">交互求解预算为 20 秒、单线程和 768 MiB。无新方案时保留当前课表。达到时间或内存限制的结果会单列。</p>
    <div class="row end">${btn('solve',icon('play')+'开始求解','primary')}</div></div>`)
  updateMode()
}
export function updateMode(){
  const mode=$('#solve-mode').value
  $('#weight-box').hidden=!['balanced','readiness','retime','rest'].includes(mode)
  $('#keep-box').hidden=!view.d.stats?.valid||!['coverage','physical','flow','fair_flow','balanced','readiness','exchange'].includes(mode)
  $('#keep-note').textContent=mode==='readiness'?'机动余量模式仅保留原完整者。必修得失按人另查。':
    mode==='exchange'?'总量固定时，保护全部原完整者将保留原方案。只有在比较未公布的备选草案时才可取消保护。':
    '同时保护每位学生各项必修的既有获配数量。服务目标相同时，减少班次和个人变化优先于舒适度。'
  $('#solve-explain').textContent={
    fill:'保留每人的全部原课、班号和配套实验，冻结日期、教室、教师与席位。先补足完整课表，再改善必修、首次有课和最差分组。每人的高负荷连排、同日集中、错过用餐和长空档均不得增加。个人单日峰值可能上升。',
    balanced:'在硬约束、完整获配、必修等服务目标基础上优化高负荷集聚。分别比较共同人群与全体师生。',
    exchange:'只在请求、资格和可用时间等条件完全相同的人之间交换整份分班结果。先提高最差组比例，再减少低于 95% 的分组数，最后尽量减少个人变动。总获配人数、每班人数和师资场地不变。变动者可能失去原完整安排，务必查看配对结果。',
    retime:'锁定全部学生的班号、教室、师资、席位和总课时。只用原有时段选项，先压低最高负荷，再考虑师生 P95 和改班数。每个人的峰值和相邻高负荷次数均不得上升。用餐、空档和早晚课仍须单独查看。',
    rest:'固定原班号、师资和教室，同时保护每个人的峰值、连堂、用餐、长空档、碎片化间隔、通勤与已登记偏好。保留每班上课次数。未指定到校天数偏好时，天数仍可改变。',
    coverage:'在许可组合内联合确定开班、教师、时段、教室和人员分配，以完整获配为首要目标。',
    physical:'同一班的多种日期、师资和教室共用一条分班记录。求解器同时决定实际安排，逐人检查可用时间和通勤。适合班号少而可选安排多的课表。',
    flow:'适合每门课有多种班次、组合数很大的情形。依次处理课程，把后续可选条件相同的路径合并。所有组共用师资、场地和席位。优先完整获配，求解后可用保护课间休息继续调课。',
    fair_flow:'先优化完整人数和必修等目标，再提高校区、年级、学科、专业及专业与年级交叉组中最低的完整获配比例。保护已获配者会限制改进空间。新排课可能改变谁能入班，请检查逐人变化后再决定是否使用。',
    published:'保留输入中的原教学安排，仅在原开班中重新分配。若原时段违反硬约束，可能没有方案。',
    decomposed:'先安排教学资源，再分配学生。两步共享最终核验器，第一步的时段选择会限制后续分班。',
    readiness:'在现有预算内测试各等价请求组同时多容纳一份完整课包的可能性。探针不计入真实分配与分母。'
  }[mode]
}
export const solveSpec=()=>({mode:$('#solve-mode').value,weights:({equal:[1,1],student:[2,1],teacher:[1,2]})[$('#weights').value],
                            protect:!$('#keep-box').hidden&&$('#protect').checked})
export function exports(){
  const d=view.d
  const choices=[['blank.xlsx','空白导入模板','附 13 张数据表及填写说明。'],['baseline.xlsx','常态输入表','可编辑的学校、学期、资源与请求。'],
    ['input.json','当前输入','含当前事故对剩余教学安排的限制。']]
  if(d.stats?.valid) choices.unshift(['bundle.zip','完整复核包',d.fill?'包括原选课、补排课表、前后对照和运行记录。':'输入、冻结名册、课表、运行日志与适用的事故基线。'],
    ['summary.xlsx','课表与分组','逐次授课、学生分班、个人负荷与受影响人员。'],
    ['plan.json','分配方案','配合相同输入与名册在本机重新校验。'],['manifest.json','冻结名册','含评测版本、匿名编号、指纹和资源预算。'])
  modal('导出本机文件',`<div class="stack">
    <p class="sub">导出的逐人文件仅限已授权环境使用。生成前会再次复核当前分配。</p>
    <div class="downloads">${choices.map(([f,title,note])=>exportLink(f,`<span><b>${title}</b><small>${note}</small></span>
      <span class="row">${f.split('.').pop().toUpperCase()} ${icon('export')}</span>`,'download')).join('')}</div>
    <details><summary>独立重放命令</summary><pre>python -m university.web.verify bundle.zip</pre>
    <p>重建逐人分配和约束，不能单凭此包核实原始资料授权、完整性或计时。</p></details></div>`)
}
export function audit(){
  modal('独立复核课表',`<div class="stack"><p class="sub">从输入重新展开教学日期、人员、房间和席位占用。外部文件必须与当前输入哈希一致。无效课表不会替换当前版本。</p>
    ${view.d.stats?.valid?btn('audit-current',icon('verify')+'复核当前方案','primary wide'):''}
    <div class="file-box stack"><label class="field">外部方案 · plan.json<input type="file" id="audit-file" accept=".json"></label>
    ${btn('audit-external','检查外部方案','wide')}</div><div id="audit-result" role="status" tabindex="-1"></div></div>`)
}
export function auditResult(x,isFile){
  $('#audit-result').innerHTML=`<section class="stack">
    <div class="titleline">${mark(x.valid,'独立复核通过','复核未通过')}<span>${fmt(x.hard_violations)} 项硬违规</span></div>
    ${x.valid?line('完整获配',fmt(x.K)+' / '+fmt(x.N)):table(['问题','对象','班号','说明'],x.errors.map(r=>[
        why(r.code),h(r.entity),join(r.sections),h(r.detail)]))}
    <p class="sub">${x.valid?'该结论仅适用于当前冻结输入和候选课表，真实全校覆盖尚未验证。':
      '本次复核未通过，工作区保持原样。请按问题清单核对输入与课表。'}</p>
    ${x.valid&&!isFile?btn('lookup',icon('user')+'查看逐人负荷','wide'):''}
    <small>输入 SHA-256</small><code>${h(x.input_hash)}</code>
    ${isFile&&x.valid&&!view.d.incident?btn('activate','使用已核验方案','primary'):''}
    ${isFile&&view.d.incident?'<p class="sub">事件期间仅可检查，不能替换基线。</p>':''}</section>`
  const box=$('#audit-result')
  box.focus({preventScroll:true})
  box.scrollIntoView({block:'nearest'})
}
export function meta(){
  const d=view.d,m=d.meta,s=d.stats
  modal('输入与分母核对',`<div class="stack"><div class="row">${badge(scopeTitle(d),'sky')}${badge(h(d.term))}</div>
    ${facts([['学校标识',h(d.school_id)],['场景',h(d.scenario)],['校历',h(d.calendar.first)+' 至 '+h(d.calendar.last)],
      ['在册人数',fmt(m.enrolled)],['已分类独立人数',fmt(m.classified)],['在册差额',fmt(m.unaccounted)],
      ['完全相同重复项',fmt(m.duplicates)],['有理由的零需求',fmt(m.zero)],['需求不完整仍计入',fmt(m.incomplete)],
      ['冻结需求 N',fmt(m.N)],['完整获配 K',fmt(s?.K)],['硬约束违规',fmt(s?.hard_violations)],
      ['原始首选',fmt(s?.first_choices)+' / '+fmt(s?.choice_total)],['获准替代',fmt(s?.approved_alternatives)+' / '+fmt(s?.choice_total)],
      ['候选用时',fmt(s?.log.candidate_s,3)+' 秒'],['进程峰值',fmt(s?.log.peak_mib)+' MiB'],
      ['预算',s?fmt(s.limits.seconds)+' 秒 · '+fmt(s.limits.memory_mib)+' MiB':'—'],
      ['方案状态',L(modes,s?.log.status)],['样本与预算线',mark(s?.threshold,'达到','未达','未评估')],['真实全校验收','尚无法验证']])}
    ${s?.log.flow_nodes!=null?'<h3>分层选课</h3>'+facts([
      ['相同需求组',fmt(s.log.groups)],['中间节点与起点',fmt(s.log.flow_nodes)],['决策边',fmt(s.log.flow_arcs)],['最宽一层',fmt(s.log.max_flow_width)],
      ['组内路径数合计',s.log.routes!=null?fmt(s.log.routes):s.log.represented_paths?h(s.log.represented_paths):fmt(s.log.path_count_bits)+' 位二进制']
    ])+'<p class="sub">路径包括部分获配和未选课选项。不同组之间还需协调共享资源。路径总数不能当作全校可行课表数量。</p>':''}
    ${s?.log.exchange_audit?'<h3>发布前组间调剂</h3>'+facts([
      ['调剂前低于线的组',fmt(s.log.exchange_audit.prior_below)],['调剂后低于线的组',fmt(s.log.exchange_audit.below)],
      ['新完整获配',fmt(s.log.exchange_audit.gained)],['失去完整获配',fmt(s.log.exchange_audit.lost)],
      ['分班改变人数',fmt(s.log.exchange_audit.changed)]])+ '<p class="sub">分组有重叠。已复核每班占用和所有教学安排不变。</p>':''}
    <small>输入 SHA-256</small><code>${h(m.input_hash)}</code><small>需求 SHA-256</small><code>${h(m.demand_hash)}</code>
    ${d.identity.revision?'<small>初始样例运行版本</small><code>'+h(d.identity.revision)+'</code>':''}
    <p class="sub">只计完整取得要求组合的独立学生。逐校单独比较 100K 与 95N，不能用显示的百分数判定。</p></div>`)
}
export function rollback(){
  modal('回滚到事件前课表',`<div class="stack"><p>恢复后将退出本次事故预览。仍有关闭或请假的资源时不得使用原表。</p>
    <label class="check"><input id="restored" type="checkbox">已确认原资源恢复，本次限制已解除</label>
    <div class="row end">${btn('restore','复核后回滚','primary','disabled')}</div></div>`)
}
export function privacy(){
  modal('本机工作区',`<div class="stack"><p>运行在本机回环地址。当前课表和匿名输入暂存在进程内，不自动写入学校系统。复核 Excel 生成期间会使用本机临时目录。</p>
    <p>同一浏览器的标签页共享此工作区。空闲一小时后再次访问或退出服务器会失去本次状态。已下载的文件由你保管。</p>
    <p class="sub">页面使用本地代码与样式。只有主动打开来源链接时才会访问外部资料。</p>
    <label class="check"><input type="checkbox" id="clear-check">确认删除本次工作区内存中的数据</label>
    <div class="row end">${btn('clear','清空本机工作区','danger','disabled')}</div></div>`)
}
