// Exercise the guarded addition workflow against a local, disposable server.
'use strict'
const {chromium}=require('playwright')
const {mkdir,readFile}=require('node:fs/promises')
const {join}=require('node:path')
const assert=require('node:assert/strict')

async function check(browser,origin,output,width){
  const p=await browser.newPage({viewport:{width,height:width<640?850:1050},
    locale:'zh-CN',hasTouch:width<640,acceptDownloads:true})
  const errors=[]
  const control=[],application=[]
  let baseline=true
  p.setDefaultTimeout(45000)
  p.on('pageerror',error=>errors.push(error.message))
  p.on('response',r=>{if(!r.ok())errors.push([r.status(),r.url()])})
  await p.route(/^https?:/,route=>{
    if(route.request().url().startsWith(origin+'/'))return route.continue()
    const r=route.request()
    if(r.method()!=='GET'||r.resourceType()!=='script'||r.postData())errors.push('unexpected external data')
    const seen=baseline?control:application
    const u=new URL(r.url())
    seen.push([u.origin,u.pathname,r.method(),r.resourceType(),Boolean(r.postData())].join(' '))
    return route.abort()
  })
  const choose=k=>p.locator('[data-do="'+k+'"]:visible').first()
  const act=k=>width<640?choose(k).tap():choose(k).click()
  async function press(k,path){
    const response=p.waitForResponse(r=>r.url()===origin+'/api/'+path&&r.request().method()==='POST')
    await act(k)
    const r=await response
    assert(r.ok(),path+' '+r.status())
    const answer=await r.json()
    await p.locator('#modal[aria-busy="true"]').waitFor({state:'detached'})
    await p.locator('#busy').waitFor({state:'hidden'})
    return answer.view
  }
  async function inspect(selector,name){
    const block=p.locator(selector)
    await block.waitFor({state:'visible'})
    const fits=await p.evaluate(selector=>document.body.scrollWidth<=innerWidth+1 &&
      [...document.querySelectorAll(selector+',.access-bar,.access-key,.access-links,.access-split,.access-meter')]
        .every(el=>!el.clientWidth||el.scrollWidth<=el.clientWidth+1),selector)
    assert(fits,'Overflow '+name+' at '+width)
    await block.screenshot({path:join(output,name+'-'+width+'.png'),animations:'disabled'})
  }
  try {
    const blank=await p.goto(origin+'/static/guide.html')
    assert(!/<script\b/i.test(await readFile(join(__dirname,'static','guide.html'),'utf8')))
    const delivered=await blank.text()
    assert(delivered.includes('本机导入与复核'))
    console.log('Guide script count in source / served document:',0,(delivered.match(/<script\b/ig)||[]).length)
    baseline=false
    await p.goto(origin)
    await p.locator('.course').first().waitFor()
    await act('demo')
    await p.selectOption('#kind','example')
    await p.selectOption('#key','issued')
    const prior=await press('load','demo')
    assert.equal(prior.stats.K,3)
    await inspect('.access-invite','issued')
    await act('fill-settings')
    assert.equal(await p.inputValue('#solve-mode'),'fill')
    assert(await p.locator('#keep-box').isHidden())
    assert.match(await p.innerText('#solve-explain'),/全部原课/)
    const after=await press('solve','solve')
    assert.equal(after.fill.first_service,12)
    assert.equal(after.fill.new_complete,21)
    assert.equal(after.fill.risks.peak,12)
    assert.equal(after.access_counts.zero,7)
    await inspect('.access-compare','added')
    await p.evaluate(()=>scrollTo({top:0,behavior:'instant'}))
    await p.screenshot({path:join(output,'board-'+width+'.png'),animations:'disabled'})
    const got=p.waitForEvent('download')
    await p.locator('.access-links [download="bundle.zip"]').click()
    await (await got).saveAs(join(output,'bundle-'+width+'.zip'))
    await p.locator('.access-links a[href="#groups"]').click()
    const detail=p.locator('.access-details')
    await detail.locator('summary').press('Enter')
    assert.equal(await detail.locator('tbody tr').count(),after.fill.access_groups.length)
    if(width<=740)assert(await detail.locator('.access-table').evaluate(x=>
      x.scrollWidth<=x.clientWidth+1&&getComputedStyle(x.querySelector('td'),'::before').content!=='none'))
    assert.match(await detail.innerText(),/单日峰值上升 12 人/)
    await p.locator('#toast').waitFor({state:'hidden',timeout:8000})
    await inspect('.access-details','groups')
    await p.locator('nav a[data-nav="schedule"]').click()
    await p.locator('.access-compare').waitFor()
    if(width<740)await act('results')
    assert.equal((await press('previous','previous')).stats.K,3)
    await p.locator('.access-invite').waitFor()
    assert.equal((await press('previous','previous')).stats.K,24)
    await p.locator('.access-compare').waitFor()
    console.log('Blocked off-host requests on guide / application:',control.length,application.length)
    if(application.length && JSON.stringify(control.sort())!==JSON.stringify(application.sort()))
      errors.push('Unexpected request compared with script-free guide')
    assert.deepEqual(errors,[])
    console.log('Verified guarded additions, download and reversal at',width)
  } catch(e){
    await p.screenshot({path:join(output,'error-'+width+'.png')})
    console.error(errors)
    throw e
  } finally { await p.close() }
}

async function main(){
  const port=Number(process.argv[2]||5058)
  assert(Number.isInteger(port)&&port>0&&port<65536)
  const output=process.argv[3]||'output/research/web-additions'
  await mkdir(output,{recursive:true})
  const browser=await chromium.launch({headless:true,channel:process.env.WFLA_TEST_BROWSER||undefined})
  try {
    for (const width of [1440,390,320,768,1024]) {
      await check(browser,'http://127.0.0.1:'+port,output,width)
    }
  } finally { await browser.close() }
}

main().catch(e=>{console.error(e);process.exitCode=1})
