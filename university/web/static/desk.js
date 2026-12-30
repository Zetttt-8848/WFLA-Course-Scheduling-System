import {$,$$,h,L,fmt,view,btn,mark,method,icon,badge,scopeTitle,cases,setup,close,modal,weekDates,week0} from './ui.js'
import {schedule,section,cluster,daily,diagnostics,lookup,filterPeople} from './schedule.js'
import {analysis,research,filterPrograms} from './analysis.js'
import {incident,choiceDetails,incidentValues} from './incident.js'
import * as forms from './forms.js'
import {economics,openEconomics} from './economics.js'
import {openRuns} from './runs.js'

const key=$('meta[name=desk]').content
const tab=()=>['schedule','groups','incident','research','economics'].includes(location.hash.slice(1))?location.hash.slice(1):'schedule'
const holder=$('#workspace')
let lastFile=null, timer, busy=false, peakDate=null
function say(text,isError=false){
  const box=$('#toast')
  ;($('#modal').open?$('#modal'):document.body).appendChild(box)
  box.classList.toggle('bad',isError)
  box.textContent=text
  box.hidden=false
  clearTimeout(timer)
  timer=setTimeout(()=>box.hidden=true,isError?7600:4000)
}
async function api(path,obj){
  const write=obj!==undefined, binary=obj instanceof File
  const headers={'X-WFLA-Desk':key}
  if(write){
    headers['If-Match']=String(view.version)
    headers['Content-Type']=binary?'application/octet-stream':'application/json'
  }
  const res=await fetch('/api/'+path,{method:write?'POST':'GET',headers,
    body:write?(binary?obj:JSON.stringify(obj)):undefined,cache:'no-store'})
  let data
  try {data=await res.json()} catch {throw new Error('本机服务未返回有效数据，请检查运行窗口。')}
  if(!res.ok)throw new Error(data.error||'操作失败，请检查输入。')
  return data
}
async function waiting(label,fn){
  if(busy)return
  busy=true
  const meter=$('#busy')
  ;($('#modal').open?$('#modal'):document.body).appendChild(meter)
  const start=performance.now()
  $('#busy span').textContent=label
  $('#busy small').textContent=''
  const wait=setTimeout(()=>meter.hidden=false,200)
  const elapsed=setInterval(()=>$('#busy small').textContent='本机处理 · '+Math.floor((performance.now()-start)/1000)+' 秒',1000)
  $('#modal').setAttribute('aria-busy','true')
  $('#toast').hidden=true
  try{return await fn()}
  catch(err){say(err.message,true)}
  finally{
    clearInterval(elapsed)
    clearTimeout(wait)
    busy=false
    meter.hidden=true
    document.body.appendChild(meter)
    $('#modal').removeAttribute('aria-busy')
  }
}
function workflow(d,active){
  const valid=Boolean(d.stats?.valid)
  const context=d.incident?'应急预览':valid?'当前方案':'已冻结输入'
  const people=valid?'完整获配 '+fmt(d.stats.K)+' / '+fmt(d.meta.N)+' 人':'待排需求 '+fmt(d.meta.N)+' 人'
  const toggle=d.incident?
    (active==='incident'?'<a class="flow-action" href="#schedule">'+icon('calendar')+'查看课表</a>':
      '<a class="flow-action" href="#incident">'+icon('bolt')+'修复方案</a>'):
    btn('solver',icon('tune')+(valid?'求解设置':'开始排课'),'flow-action'+(valid?'':' next'))
  return `<section class="workflow" aria-label="当前输入的排课操作" tabindex="-1">
    <div class="flow-status">
      <b>${context} · ${people}</b>
      <span>真实全校尚未验证</span>
    </div>
    <div class="flow-actions">
      ${btn('meta',icon('layers')+'核对输入','flow-action')}
      ${toggle}
      ${btn('audit',icon('verify')+'独立复核','flow-action')}
      ${btn('lookup',icon('user')+'逐人负荷','flow-action',valid?'':'disabled title="取得有效课表后查看"')}
    </div>
  </section>`
}
function top(active){
  const d=view.d,t=d.term.match(/^(\d{4})-(fall|spring|winter|summer)$/)
  const term=t?t[1]+' '+({fall:'秋季',spring:'春季',winter:'冬季',summer:'夏季'})[t[2]]:h(d.term)
  const name=d.identity.kind==='example'?d.identity.title:d.school?.cn||d.school_id
  const info=d.identity.kind==='local'?'本机导入':d.identity.kind==='example'?'虚构案例':L(cases,d.identity.case)
  return `<div class="overview"><div class="headline"><div class="row">
    <h1>${btn('demo',h(name)+icon('down'),'switch-school')}</h1>
    <span class="term">${term}</span></div>
    <div class="row subtype">${badge(scopeTitle(d),'sky')}<span>${info}</span>${d.school?'<span class="en">'+h(d.school.en)+'</span>':''}
     ${d.incident?badge('应急预览','amber'):''}</div></div>
    <div class="row actions">${btn('import',icon('import')+'导入数据') }${btn('export',icon('export')+'导出','dark')}</div>
    </div>${workflow(d,active)}`
}
function draw(){
  if(!view.d)return
  const active=tab()
  for(const node of $$('nav a')){
    if(node.dataset.nav===active)node.setAttribute('aria-current','page')
    else node.removeAttribute('aria-current')
  }
  document.title=({schedule:'课表工作台',groups:'分组与负荷',incident:'应急重排',research:'院校证据',economics:'撤班复盘'})[active]+' · WFLA'
  const render=({schedule,groups:analysis,incident,research,economics})[active]
  holder.innerHTML=(['research','economics'].includes(active)?'':top(active))+render()
  if(active==='economics')openEconomics(api,draw,say)
  if(active==='incident'&&$('#event'))choiceDetails()
  if(active==='research'&&!view.research)loadData()
  else if(active==='research')openRuns(api)
}
async function loadData(){
  try{
    view.research=await api('research?view=summary')
    if(tab()==='research')draw()
  }catch(err){
    if(tab()==='research')holder.innerHTML='<div class="empty">'+h(err.message)+'<br>'+btn('retry','重试')+'</div>'
  }
}
function focusMain(){
  holder.focus({preventScroll:true})
  window.scrollTo(0,0)
  if(!peakDate)return
  const day=peakDate
  peakDate=null
  // Keep the requested column visible even when the time gutter is sticky.
  const head=$$('.day-head [data-date]').find(el=>el.dataset.date===day)
  const target=$$('.weekgrid [data-date]').find(el=>el.dataset.date===day)
  if(!head||!target)return
  const calendar=$('.cal-wrap')
  const gutter=$('.day-head>small')
  const start=gutter.getBoundingClientRect().right
  const width=calendar.getBoundingClientRect().right-start
  const bounds=head.getBoundingClientRect()
  calendar.scrollLeft+=bounds.left-start-Math.max(0,(width-bounds.width)/2)
  head.classList.add('peak')
  target.classList.add('peak')
  head.append(' · 峰值日')
  if(window.innerWidth<=900)$('.timetable').scrollIntoView({block:'start'})
  calendar.setAttribute('aria-label',day+' 为当前人员最早的峰值日')
  calendar.focus({preventScroll:true})
}
function navigate(name){
  close()
  if(tab()===name){draw();focusMain()}
  else location.hash=name
}
function change(route,obj,label,msg,reset=false,where=''){
  return waiting(label,async()=>{
    const result=await api(route,obj)
    close()
    setup(result,reset)
    if(where)navigate(where)
    else {
      draw()
      if(route==='switch'||route==='incident'){
        const summary=$('#incident-comparison')
        summary?.focus({preventScroll:true})
        summary?.scrollIntoView({block:'start'})
      }else focusMain()
    }
    const fail=view.d.action==='no_candidate'
    if(fail||!['incident','switch'].includes(route))say(fail?'没有可核验的新方案，原有记录已保留。':msg,fail)
  })
}
function file(id){
  const f=$(id).files[0]
  if(!f||!f.size)throw new Error('请选择非空文件。')
  if(f.size>48*1024*1024)throw new Error('文件超过 48 MiB。')
  return f
}
function person(id,role){
  return waiting('正在核对个人逐日负荷',async()=>daily(await api('person',{id,role}),role))
}
function load(spec){
  return change('demo',spec,'正在重建原始分配与教学日','课表已从原始输入重建',true,'schedule')
}
function fromEvidence(kind,confirmed=false){
  const methods=view.catalog.public.find(x=>x.key===view.school&&x.case==='base')?.methods
  const spec={kind,key:view.school,method:kind==='published'&&!methods?.includes('balanced-1-1')?'coverage':'balanced-1-1'}
  if(!confirmed&&(view.d.identity.kind==='local'||view.d.incident||view.d.action!=='opened')){
    return modal('替换工作区',`<div class="stack"><p>打开该校样例将替换当前数据。请先保存所需文件。</p>
      <div class="row between">${btn('export','导出当前数据') }${btn('accept-'+kind,'确认打开','primary')}</div></div>`)
  }
  load(spec)
}
async function act(node){
  const task=node.dataset.do,value=node.dataset.key
  if(busy)return
  if(['student','instructor','room','major','year','discipline','campus','course','fig'].includes(task)){
    view.mode=task
    view.person=value
    view.kind='week'
    return navigate('schedule')
  }
  switch(task){
    case 'retry': return start()
    case 'close': return close()
    case 'demo': return forms.demo()
    case 'load': return load(forms.demoSpec())
    case 'import': return forms.upload()
    case 'upload': return change('import',file('#upload-file'),'正在校验名册、日历与资源','已冻结输入，尚未求解',true,'schedule')
    case 'export': return forms.exports()
    case 'solver': return forms.solve()
    case 'fill-settings': return forms.solve('fill')
    case 'solve': return change('solve',forms.solveSpec(),'正在求解并独立校验','课表已更新，可在分组与负荷中比较')
    case 'meta': return forms.meta()
    case 'privacy': return forms.privacy()
    case 'clear': return waiting('清空工作区',async()=>{await api('clear',{});location.replace(location.pathname)})
    case 'audit': lastFile=null;return forms.audit()
    case 'audit-current':
    case 'audit-external':return waiting('正在重建占用和分配',async()=>{
      lastFile=task==='audit-current'?null:await file('#audit-file').text()
      const x=await api('audit',lastFile===null?{}:{raw_table:lastFile})
      forms.auditResult(x,lastFile!==null)
    })
    case 'activate':if(lastFile!==null)return change('activate',{raw_table:lastFile},'复核后载入','已载入核验通过的外部方案')
      return
    case 'previous':return change('previous',{},'复核对照方案','当前方案与对照已对调')
    case 'diagnostics':return diagnostics(view.d)
    case 'results': $('#results').focus();$('#results').scrollIntoView({block:'start'});return
    case 'section':return section(value)
    case 'cluster':return cluster(value,Number(node.dataset.part))
    case 'daily':return person(view.person,view.mode)
    case 'profile':return person(value,view.role)
    case 'lookup':return lookup(value||(
      tab()==='schedule'&&['student','instructor'].includes(view.mode)?view.mode:view.role))
    case 'lookup-prev':return filterPeople(-1)
    case 'lookup-next':return filterPeople(1)
    case 'lookup-day':return person(value,$('#lookup-role').value)
    case 'peak-week':{
      const offset=weekDates(view.d).indexOf(week0(node.dataset.day))
      if(offset<0)return
      view.offset=offset
      peakDate=node.dataset.day
      view.mode=node.dataset.role
      view.person=value
      view.kind='week'
      return navigate('schedule')
    }
    case 'reset-filter':view.mode='all';view.person='';break
    case 'week':case 'list':view.kind=task;break
    case 'back':view.offset--;break
    case 'next':view.offset++;break
    case 'role':view.role=value;break
    case 'inject':
      if(!$('#cutoff').reportValidity())return
      return change('incident',incidentValues(),'冻结受损组，比较三种恢复策略','恢复对照已生成。请检查各策略的违规和缺口。')
    case 'strategy':return change('switch',{strategy:value},'正在核对当前策略','已切换预览，不影响原基线')
    case 'rollback':return forms.rollback()
    case 'restore':return change('restore',{restored:$('#restored').checked},'核验原始输入和课表','已恢复至事件前课表',true,'schedule')
    case 'go-incident':return navigate('incident')
    case 'open-panel':return fromEvidence('panel')
    case 'open-published':return fromEvidence('published')
    case 'accept-panel':return fromEvidence('panel',true)
    case 'accept-published':return fromEvidence('published',true)
    default:return
  }
  const following=new Set(['list','week','role','next','back'])
  draw()
  if(following.has(task)){
    const match=$$('[data-do]',holder).find(b=>b.dataset.do===task&&b.dataset.key===value)
    const target=match?.disabled?$('#week'):match
    target?.focus({preventScroll:true})
  }
}
document.addEventListener('click',event=>{
  if(event.target.closest('.skip')){event.preventDefault();return focusMain()}
  const node=event.target.closest('[data-do]')
  if(node&&view.d)act(node).catch(e=>say(e.message,true))
  else if(node?.dataset.do==='retry')start()
})
document.addEventListener('input',event=>{
  if(event.target.id==='program-query')filterPrograms()
  if(event.target.id==='lookup-query')filterPeople()
})
document.addEventListener('change',event=>{
  const el=event.target,k=el.id
  if(k==='program-filter'||k==='program-period')return filterPrograms()
  if(k==='lookup-role')return filterPeople()
  if(k==='upload-file')return forms.fileState()
  if(k==='kind'||k==='key'||k==='case')return forms.dataset(k)
  if(k==='audit-file'){
    lastFile=null
    $('#audit-result').replaceChildren()
    return
  }
  if(k==='solve-mode')return forms.updateMode()
  if(k==='event'||k==='manual'||k==='level')return choiceDetails(k==='level')
  if(k==='restored'){$('[data-do="restore"]').disabled=!el.checked;return}
  if(k==='clear-check'){$('[data-do="clear"]').disabled=!el.checked;return}
  if(k==='mode'){view.mode=el.value;view.person=''}
  else if(k==='pick')view.person=el.value
  else if(k==='week')view.offset=Number(el.value)
  else if(k==='low')view.low=el.checked
  else if(['school','axis','compare'].includes(k))view[k]=el.value
  else return
  draw()
  $('#'+k)?.focus({preventScroll:true})
})
$('#modal').addEventListener('cancel',e=>{if(busy)e.preventDefault()})
$('#modal').addEventListener('close',()=>{
  lastFile=null
  if($('#modal').contains($('#toast')))document.body.appendChild($('#toast'))
  if(!$('#modal').open)$('#body').replaceChildren()
})
window.addEventListener('hashchange',()=>{draw();focusMain()})
async function start(){
  try{
    const [catalog,state]=await Promise.all([api('catalog'),api('state')])
    view.catalog=catalog
    setup(state,true)
    draw()
  }catch(err){
    holder.innerHTML=`<div class="empty">${h(err.message)}<br>${btn('retry','重新读取')}</div>`
  }
}
start()
