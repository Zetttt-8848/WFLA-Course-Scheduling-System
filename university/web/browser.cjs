// Optional local UI check. npm install --no-save playwright, then install its chromium binary.
'use strict'
const {chromium}=require('playwright')
const {mkdir,readFile}=require('node:fs/promises')
const {join}=require('node:path')
const assert=require('node:assert/strict')

async function main(){
  const port=Number(process.argv[2]||5058)
  assert(Number.isInteger(port)&&port>0&&port<65536)
  const origin='http://127.0.0.1:'+port
  const output=process.argv[3]||'output/research/web'
  await mkdir(output,{recursive:true})
  const browser=await chromium.launch({headless:true,channel:process.env.WFLA_TEST_BROWSER||undefined})
  const errors=[]
  const p=await browser.newPage({viewport:{width:1440,height:965},locale:'zh-CN',acceptDownloads:true})
  p.setDefaultTimeout(60000)
  p.on('pageerror',e=>errors.push(e.message))
  p.on('response',r=>{if(!r.ok())errors.push([r.status(),r.url()])})
  // Observe an inert, same-origin HTML control with zero script tags. Block
  // every non-loopback HTTP request in both runs, including browser add-ons.
  let control=true
  const ambient=[],outside=[]
  await p.route(/^https?:/,route=>{
    if(route.request().url().startsWith(origin+'/'))return route.continue()
    const r=route.request()
    const target=new URL(r.url())
    const signature=[target.origin,target.pathname,r.method(),r.resourceType(),Boolean(r.postData())]
    if(r.method()!=='GET'||r.resourceType()!=='script'||r.postData())errors.push('Unexpected external data request')
    ;(control?ambient:outside).push(JSON.stringify(signature))
    return route.abort()
  })
  const act=k=>p.locator('[data-do="'+k+'"]:visible').first().click()
  const nav=k=>p.locator('nav a[data-nav="'+k+'"]').click()
  const visible=s=>p.locator(s).first().waitFor({state:'visible'})
  const text=s=>p.locator(s).first().innerText()
  const snap=async(name)=>{
    assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),'Page exceeds viewport')
    await p.screenshot({path:join(output,name+'.png'),fullPage:true})
  }
  const run=async(task,path)=>{
    const wait=p.waitForResponse(r=>r.url()===origin+'/api/'+path&&r.request().method()==='POST')
    await act(task)
    const resp=await wait
    let v
    if(['audit','person'].includes(path)||!resp.ok())v=await resp.json()
    else v=await p.evaluate(async()=>{
      const token=document.querySelector('meta[name=desk]').content
      const current=await fetch('/api/state',{headers:{'X-WFLA-Desk':token}})
      return current.json()
    })
    assert(resp.ok(),JSON.stringify(v).slice(0,600))
    // The visual spinner is delayed by 200 ms. Even a quick round trip must
    // wait for setup and redraw before another UI click can be accepted.
    await p.locator('#modal[aria-busy="true"]').waitFor({state:'detached'})
    await p.locator('#busy').waitFor({state:'hidden'})
    return v.view||v
  }
  const file=async(name)=>{
    const got=p.waitForEvent('download')
    await p.locator('a[download="'+name+'"]').click()
    const item=await got
    await item.saveAs(join(output,name))
  }
  try{
    const guide=await p.goto(origin+'/static/guide.html')
    assert((await guide.text()).includes('本机导入与复核'))
    control=false
    await p.goto(origin)
    await visible('.course')
    assert.match(await text('.score'),/195/)
    await snap('01-schedule')
    await act('cluster')
    assert.equal(await p.locator('dialog tr').count(),4)
    await act('close')
    await act('section')
    await visible('dialog .facts')
    await snap('02-section')
    await act('close')
    await act('next')
    assert.match(await text('.datepick b'),/8月31/)
    await act('back')
    for(const mode of ['major','year','campus','discipline','student','instructor','room','course']){
      await p.selectOption('#mode',mode)
      await visible('#pick')
      if(['student','instructor'].includes(mode)){
        const daily=await run('daily','person')
        assert(Object.keys(daily.load.daily).length>0)
        await visible('#body table')
        await act('close')
      }
    }
    await p.selectOption('#mode','all')
    await act('list')
    await visible('main tbody')
    assert.equal(await p.locator('main tbody tr').count(),17)
    await act('week')
    await nav('groups')
    await visible('#compare')
    await act('role')
    await snap('03-groups')
    await nav('research')
    await visible('#school')
    const keys=await p.locator('#school option').evaluateAll(o=>o.map(x=>x.value))
    for(const key of keys){
      await p.selectOption('#school',key)
      assert.equal(await p.inputValue('#school'),key)
      assert.match(await text('main'),/尚无法验证/)
      assert.equal(await p.locator('.evidence section:first-child details:nth-of-type(2) tbody tr').count(),22)
        assert.equal(await p.locator('#band-profile [role=listitem]').count(),7)
        assert(await p.locator('#program-table tbody tr').count()>0)
        assert.equal(await p.locator('#callup meter').count(),1)
        assert.match(await text('#offering-evidence'),/主参考/)
        assert.equal(await p.locator('#callup-compare tbody tr').count(),12)
    }
      await p.selectOption('#school','harvard.edu')
      await p.locator('#callup-compare summary').click()
      assert(await p.locator('#callup-compare .scroll').first().evaluate(n=>n.scrollHeight<=n.clientHeight+1))
      assert(await p.locator('.skip').evaluate(n=>n.getBoundingClientRect().height<=1))
      assert.match(await text('#callup'),/同楼教室共用/)
      assert.match(await text('#callup'),/6 \/ 7/)
      assert.match(await text('#callup'),/71 \/ 71/)
      await p.locator('#callup').scrollIntoViewIfNeeded()
      await p.locator('#callup').screenshot({path:join(output,'09-callup.png')})
    await p.selectOption('#school','stanford.edu')
    assert.match(await text('#level-review'),/47 条/)
    assert.match(await text('#level-review'),/13 条只有一般指引/)
    await p.selectOption('#school','usc.edu')
      assert.match(await text('#offering-evidence'),/9,630/)
      assert.match(await text('#offering-evidence'),/4,578/)
      await p.locator('#programs summary').click()
      await p.fill('#program-query','computer science')
      await p.selectOption('#program-filter','4')
      assert(await p.locator('#program-table tbody tr').count()>0)
      assert.match(await text('#program-table'),/Computer Science/i)
      assert(await p.locator('#program-table a[href^="https://"]').count()>=2)
      await p.locator('#programs').scrollIntoViewIfNeeded()
      await p.screenshot({path:join(output,'08-degrees.png')})
      await p.fill('#program-query','no-such-degree-12345')
      assert.equal(await p.locator('#program-table tbody tr').count(),0)
      assert.match(await text('#program-count'),/^0 /)
      await p.selectOption('#school','jhu.edu')
      assert.match(await text('#band-profile'),/2022/)
    await p.selectOption('#school','rice.edu')
    await snap('04-research')
    await nav('incident')
    await visible('#event')
    await snap('05-incident')
    const damaged=await run('inject','incident')
    assert.equal(damaged.incident.impact.affected.length,130)
    assert.equal(damaged.stats.K,65)
    assert.equal(damaged.stats.hard_violations,0)
    await visible('[data-do=rollback]')
    await snap('06-comparison')
    await run('strategy','switch')
    await act('rollback')
    assert(await p.locator('[data-do=restore]').isDisabled())
    await p.check('#restored')
    const restored=await run('restore','restore')
    assert.equal(restored.stats.K,195)
    await visible('.score')
    await act('export')
    await file('plan.json')
    await file('bundle.zip')
    await file('summary.xlsx')
    await act('close')
    await act('audit')
    assert((await run('audit-current','audit')).valid)
    const tampered=JSON.parse(await readFile(join(output,'plan.json'),'utf-8'))
    delete tampered.assignments[Object.keys(tampered.assignments)[0]]
    await p.setInputFiles('#audit-file',{name:'tampered.json',mimeType:'application/json',
                          buffer:Buffer.from(JSON.stringify(tampered))})
    const rejection=await run('audit-external','audit')
    assert(!rejection.valid&&rejection.errors.some(e=>e.code==='missing_student'))
    await snap('07-rejection')
    await act('close')
    await act('demo')
    await p.selectOption('#kind','example')
    await p.selectOption('#key','registration')
    const limited=await run('load','demo')
    assert.equal(limited.meta.N,14)
    assert.equal(limited.stats.K,12)
    assert.equal(limited.cuts.K_upper,12)
    await act('diagnostics')
    assert.match(await text('dialog'),/受联选资格限制的人群/)
    assert.match(await text('dialog'),/A1 × 10/)
    await p.screenshot({path:join(output,'10-eligibility.png')})
    await act('close')
    await act('demo')
    await p.selectOption('#kind','example')
    await p.selectOption('#key','redistribute')
    assert.equal((await run('load','demo')).stats.K,12)
    await act('solver')
    await p.selectOption('#solve-mode','physical')
    const transferred=await run('solve','solve')
    assert.equal(transferred.stats.K,14)
    assert.equal(transferred.stats.hard_violations,0)
    await act('demo')
    await p.selectOption('#kind','example')
    await p.selectOption('#key','comfort')
    const d=await run('load','demo')
    assert.equal(d.meta.N,12)
    await act('export')
    await file('baseline.xlsx')
    await act('close')
    await act('import')
    await p.setInputFiles('#upload-file',join(output,'baseline.xlsx'))
    const opened=await run('upload','import')
    assert.equal(opened.meta.input_hash,d.meta.input_hash)
    assert.equal(opened.stats,null)
    await act('solver')
    await p.selectOption('#solve-mode','published')
    const fixed=await run('solve','solve')
    assert.equal(fixed.stats.K,12)
    await act('solver')
    await p.uncheck('#protect')
    const balanced=await run('solve','solve')
    assert(balanced.paired.both_primary_improved)
    await run('previous','previous')
    await act('demo')
    await p.selectOption('#kind','fig')
    assert.equal(await p.locator('#case option').count(),9)
    assert.equal(await p.inputValue('#method'),'same-building')
    const fig=await run('load','demo')
    assert.equal(fig.stats.K,880)
    assert.equal(fig.previous.K,840)
    assert.equal(fig.meta.N,1320)
    await nav('groups')
    await visible('#cohort-ledger')
    assert.equal(await p.locator('.cohort-cell').count(),66)
    assert.equal(await p.locator('.cohort-cell.gain').count(),2)
    assert.equal(await p.locator('.cohort-cell.short').count(),22)
    await p.locator('#cohort-ledger').screenshot({path:join(output,'fig-groups.png')})
    for(const width of [390,320,768,1280]){
      await p.setViewportSize({width,height:850})
      assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),'FIG grid overflow')
    }
    await p.locator('.cohort-cell[data-key="FIG-02"]').click()
    await visible('#pick')
    assert.equal(await p.inputValue('#pick'),'FIG-02')
    assert.equal(await p.inputValue('#mode'),'fig')
    await p.selectOption('#week','1')
    await visible('.course')
    await p.locator('#toast').waitFor({state:'hidden'})
    await snap('fig-recovered')
    await act('demo')
    await p.selectOption('#kind','published')
    await p.selectOption('#key','rice.edu')
    await run('load','demo')
    for(const width of [390,320,768,1280]){
      await p.setViewportSize({width,height:850})
      for(const [zone,selector] of [['schedule','.course'],['groups','#axis'],['research','#school'],['incident','#event']]){
        await nav(zone)
        await visible(selector)
        assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),zone+' overflows at '+width)
          if(zone==='research'){
            await p.locator('#programs summary').click()
            await p.fill('#program-query','computer')
            assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),'Program lookup overflows')
            await p.locator('#programs summary').click()
          }
        if(width===390)await snap('mobile-'+zone)
      }
    }
    console.log('Non-local requests blocked, script-free control vs application',ambient.length,outside.length)
    assert(outside.length===0||JSON.stringify(ambient.sort())===JSON.stringify(outside.sort()),
           'The application introduced an external request')
    assert.deepEqual(errors,[])
    console.log('Browser verification passed',keys.length,'schools and 4 breakpoints')
  }catch(e){
    console.error(errors,await p.locator('#toast').textContent({timeout:1000}).catch(()=>null))
    await p.screenshot({path:join(output,'failed.png')}).catch(()=>{})
    throw e
  }finally{
    await p.evaluate(async()=>{
      const token=document.querySelector('meta[name=desk]')?.content
      if(!token)return
      const h={'X-WFLA-Desk':token}
      const state=await fetch('/api/state',{headers:h})
      if(!state.ok)return
      const version=(await state.json()).version
      await fetch('/api/clear',{method:'POST',headers:{...h,'If-Match':String(version)}})
    }).catch(()=>{})
    await browser.close()
  }
}
main().catch(e=>{console.error(e);process.exitCode=1})
