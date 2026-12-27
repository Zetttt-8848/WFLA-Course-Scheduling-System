import {h,fmt,view,field,option,badge,table,btn,mark,L,cases,method} from './ui.js'

const outcomes={all:'全部结果',below:'样本低于 95% 或有违规',reached:'样本达到 95%',unknown:'样本未评分',impossible:'已证无法保留全部原获配者',impact:'存在直接受损者'}
let serial=0

export function runCard(spec){
  if(!spec?.count)return ''
  const versions=option('','全部 '+fmt(spec.versions.length)+' 个版本','')+
      spec.versions.map(([name,n])=>option(name,name+' · '+fmt(n),'')).join('')
  return `<section id="simulation-list" class="card stack" aria-labelledby="simulation-title">
    <div class="titleline"><h2 id="simulation-title">公开课表 · 模拟分配</h2>${badge('局部研究','sky')}</div>
    <p class="sub">共 ${fmt(spec.count)} 条记录。下方 95% 仅比较各次运行的 K / N 并检查硬违规。受损组的恢复情况另列，真实全校验收见页首。</p>
    <form id="run-find" role="search" aria-label="检索模拟分配">
      <label class="field">搜索场景或班号<input id="run-text" type="search" maxlength="96" autocomplete="off" placeholder="输入场景、学期或版本"></label>
      ${field('运行版本','run-version',versions)}
      ${field('筛选范围','run-outcome',Object.entries(outcomes).map(([k,v])=>option(k,v,'all')).join(''))}
      <button class="primary" type="submit">查询</button>
    </form>
    <div id="run-pane" class="stack" aria-busy="true"><p class="sub">读取本校记录…</p></div>
  </section>`
}

function resultPage(data){
  const evidence=x=>x.retention?
    '<small>原获配 '+fmt(x.retention.original)+' 人，最多保留 '+fmt(x.retention.upper)+' 人，至少失去 '+fmt(x.retention.minimum_loss)+' 人</small>':
    x.coverage_upper!=null?'<small>已达到本次容量上界</small>':''
  const nav=(delta,label)=>btn('public-page',label,'','data-key="'+(data.page+delta)+'" '+
     ((delta<0?data.page<=1:data.page>=data.pages)?'disabled':''))
  const range=data.matches?fmt((data.page-1)*data.page_size+1)+'–'+fmt((data.page-1)*data.page_size+data.rows.length):'0'
  return `<div class="run-tools">
    <div role="status">匹配 <b>${fmt(data.matches)}</b> 条 <span>·</span> 当前显示 ${range}</div>
    <div class="row">${nav(-1,'上一页')}
      <span>${fmt(data.page)} / ${fmt(data.pages)}</span>${nav(1,'下一页')}</div>
    </div>
    ${table(['学期及场景','方法及版本','K / N','样本线','硬违规','恢复 / 受损','低覆盖组','学生 P95','教师 P95','运行秒'],
      data.rows.map(x=>[
        '<small>'+h(x.term)+'</small>'+L(cases,x.setting||x.scenario_id)+(x.setting?'<small>'+h(x.scenario_id)+'</small>':'')+evidence(x),
        L(method,x.method||x.run_id)+(x.method?'<small>'+h(x.run_id)+'</small>':''),
        fmt(x.K)+' / '+fmt(x.N),mark(x.outcome==='unknown'?null:x.outcome==='reached','达到','未达','未评估'),
        fmt(x.hard_violations),x.affected==null?'—':x.affected===0?'无受损':fmt(x.recovered)+' / '+fmt(x.affected),
        fmt(x.groups_below),fmt(x.student_load_p95),fmt(x.instructor_load_p95),fmt(x.runtime_s,2)
      ]),'没有符合条件的记录。请调整版本或场景。')}`
}

export function openRuns(api){
  const form=document.getElementById('run-find')
  if(!form)return
  const school=view.school, pane=document.getElementById('run-pane')
  const query=form.querySelector('#run-text')
  let filters
  async function load(page){
    const id=++serial
    if(page===1||!filters){
      filters={school,q:query.value,version:form.querySelector('#run-version').value,
               outcome:form.querySelector('#run-outcome').value}
    }
    const params=new URLSearchParams({...filters,p:String(page)})
    pane.setAttribute('aria-busy','true')
    try{
      const data=await api('public-runs?'+params.toString())
      if(id!==serial||!pane.isConnected||view.school!==school||data.school!==school)return
      pane.innerHTML=resultPage(data)
    }catch(e){
      if(id===serial&&pane.isConnected)pane.innerHTML='<div class="notice">'+h(e.message)+' 请重新查询。</div>'
    }finally{
      if(id===serial)pane.setAttribute('aria-busy','false')
    }
  }
  form.addEventListener('submit',e=>{e.preventDefault();load(1)})
  form.addEventListener('change',e=>{if(e.target.matches('select'))load(1)})
  query.addEventListener('search',()=>{if(!query.value)load(1)})
  pane.addEventListener('click',e=>{
    const link=e.target.closest('[data-do="public-page"]')
    if(link&&!link.disabled){e.stopPropagation();load(Number(link.dataset.key))}
  })
  load(1)
}
