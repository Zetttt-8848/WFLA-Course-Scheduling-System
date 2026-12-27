'use strict'

// Local Chrome or Playwright Chromium. The release is copied without any sibling assets.
const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const {mkdir,copyFile,writeFile,readFile}=require('node:fs/promises')
const {resolve,join}=require('node:path')
const {pathToFileURL}=require('node:url')

const out=resolve(process.argv[2]||'output/illinois-browser')
const file=join(out,'isolated','illinois.html')
const atWidth=[320,360,375,390,430,480,600,760,761,768,839,940,941,1024,1120,1280,1440]
async function main(){
  await mkdir(join(out,'isolated'),{recursive:true})
  await copyFile(resolve(__dirname,'../../../showcase/illinois.html'),file)
  const browser=await chromium.launch({headless:true,channel:process.env.WFLA_TEST_BROWSER||undefined})
  const errors=[], network=[]
  const results={widths:[],errors,network}
  try{
    for(const touch of [false,true]){
      const context=await browser.newContext({acceptDownloads:true,hasTouch:touch,isMobile:touch,
        viewport:{width:touch?390:1280,height:touch?844:900},reducedMotion:'reduce'})
      const page=await context.newPage()
      page.on('pageerror',err=>errors.push(err.message))
      page.on('console',event=>{if(event.type()==='error')errors.push(event.text())})
      await context.route(/^https?:/,route=>{network.push(route.request().url());return route.abort()})
      await page.goto(pathToFileURL(file).href)
      const shot=name=>page.screenshot({path:join(out,name+'.png')})
      const tap=async id=>touch?page.locator(id).tap():page.locator(id).click()
      const value=id=>page.locator('#'+id).innerText()
      const scroll=id=>page.locator(id).evaluate(el=>el.scrollIntoView({behavior:'instant',block:'start'}))
      const layout=async label=>{
        const fail=await page.evaluate(()=>{
          const faults=[]
          if(document.documentElement.scrollWidth>innerWidth+1)faults.push('page')
          for(const el of document.querySelectorAll('h1,h2,h3,button,.tag,.routes,.cal,.workspace,.panel,.booked,.route span,.definition,.run,.date-list,.list,article,.links,a:not(.skip)')){
            if(!el.offsetWidth)continue
            if(el.scrollWidth>el.clientWidth+3)faults.push([el.className||el.id||el.nodeName,el.innerText.slice(0,34),el.scrollWidth,el.clientWidth])
          }
          return faults
        })
        assert.deepEqual(fail,[],label+': '+JSON.stringify(fail))
      }
      await page.locator('#items button').first().waitFor({timeout:5000})
      assert.equal(await value('rescued'),'344 of 350')
      for(const width of (touch?atWidth.filter(w=>w<=760):atWidth.filter(w=>w>760))){
        await page.setViewportSize({width,height:touch?844:900})
        await layout('Default '+width)
        if([320,390,768,941,1280,1440].includes(width))await shot('hero-'+width)
        results.widths.push(width)
      }
      await page.setViewportSize({width:touch?390:1280,height:touch?844:900})
      const suffix=touch?'-touch':'-desktop'
      await tap('.route.lost')
      assert.ok((await value('shown')).includes('6 blocks'))
      assert.equal(await value('page'),'Page 1 of 1')
      await scroll('#inspect')
      await shot('losses'+suffix)
      await tap('#items button:first-child')
      assert.match(await value('detail'),/already booked/)
      await tap('.alternatives summary')
      assert.equal(await page.locator('.blockers li').count(),11)
      assert.match(await value('detail'),/Existing class/)
      await scroll('#detail')
      await layout('Alternatives')
      await shot('alternatives'+suffix)
      await tap('.alternatives summary')
      await tap('#detail .term summary')
      assert.ok(await page.locator('.date-list li').count())
      await scroll('#detail')
      await layout('Lost detail')
      await shot('dates'+suffix)
      await tap('#clear')
      await tap('#forward')
      assert.match(await value('page'),/^Page 2 of/)
      await tap('#back')
      await page.locator('#match').fill('no such item')
      assert.equal(await value('shown'),'0 blocks')
      await tap('#clear')
      const slug=await page.locator('.item:first-child small').innerText()
      await page.locator('#match').fill(slug.slice(0,5))
      assert.equal(await page.locator('.item').count(),1)
      await tap('#clear')
      await scroll('#compare')
      await shot('comparison'+suffix)
      assert.equal(await page.locator('.run').count(),3)
      await tap('#scope [data-scope="r"]')
      await tap('#policy [data-mode="1"]')
      await layout('Room')
      await tap('#scope [data-scope="all"]')
      assert.equal(await value('rescued'),'0 of 3,319')
      await layout('All')
      await tap('#reset')
      await tap('#next')
      await tap('#prev')
      assert.equal(await value('place'),'David Kinley Hall')
      const id=await page.evaluate(()=>{
        const v=JSON.parse(document.getElementById('records').textContent)
        return v.buildings.findIndex((name,i)=>v.blocks.some(x=>v.rooms[x.room].b===i&&x.moves[2]===null&&x.choices.some(r=>v.rooms[r].b!==i)))
      })
      await page.selectOption('#building',String(id))
      await page.selectOption('#result','why-joint_search')
      const first=await value('selected-title')
      assert.match(await value('detail'),/Competing bookings/)
      await scroll('#detail')
      await shot('clash'+suffix)
      await tap('#detail .ghost')
      assert.match(await value('detail'),/Why it fits/)
      await tap('#detail .ghost')
      assert.equal(await value('selected-title'),first)
      const [saved]=await Promise.all([page.waitForEvent('download'),tap('#download')])
      const dest=join(out,'case'+suffix+'.json')
      await saved.saveAs(dest)
      const exported=JSON.parse(await readFile(dest,'utf8'))
      assert.equal(exported.version_3_assignments.length,exported.affected_blocks)
      assert.ok(exported.version_3_assignments.some(row=>row.example_conflict))
      assert.equal(exported.pass_95,null)
      await tap('#reset')
      if(!touch){
        await page.locator('#building').focus()
        await page.keyboard.press('ArrowDown')
        assert.notEqual(await value('place'),'David Kinley Hall')
        await page.keyboard.press('ArrowUp')
        assert.equal(await value('place'),'David Kinley Hall')
        const latest=await page.evaluate(()=>JSON.parse(document.getElementById('records').textContent).events)
        let total=0
        for(let offset=0;offset<Object.keys(latest).length;offset+=12){
          total+=await page.evaluate(codes=>{
            const by=id=>document.getElementById(id)
            const d=JSON.parse(by('records').textContent)
            const set=(id,val)=>{by(id).value=String(val);by(id).dispatchEvent(new Event('change'))}
            let n=0
            for(const key of codes){
              const scope=key==='all'?'all':key[0]
              by('scope').querySelector('[data-scope="'+scope+'"]').click()
              if(scope==='b')set('building',key.slice(1))
              if(scope==='r'){
                set('building',d.rooms[Number(key.slice(1))].b)
                set('room',key.slice(1))
              }
              for(let mode=0;mode<3;mode++){
                by('policy').querySelector('[data-mode="'+mode+'"]').click()
                const t=d.events[key], value=t.runs[mode][2]
                const shown=t.count?value[0].toLocaleString('en-US')+' of '+t.count.toLocaleString('en-US'):'No dated blocks'
                if(by('rescued').textContent!==shown)throw Error('Count '+key+' / '+mode)
                if(by('items').querySelectorAll('button').length!==Math.min(6,t.count))throw Error('Pages '+key)
                if(by('destinations').querySelectorAll('button').length>5)throw Error('Routes '+key)
                if(by('runs').children.length!==3)throw Error('Method count '+key)
                n++
              }
            }
            return n
          },Object.keys(latest).slice(offset,offset+12))
        }
        results.actions=total
        assert.equal(total,1053)
      }
      await context.close()
    }
    assert.deepEqual(errors,[])
    assert.deepEqual(network,[])
    assert.equal(results.widths.length,17)
    const images=await browser.newContext({viewport:{width:1080,height:620}})
    const art=await images.newPage()
    for(const key of ['flow','time']){
      await art.goto(pathToFileURL(resolve(__dirname,'../../../showcase/illinois-'+key+'.svg')).href)
      const issues=await art.evaluate(()=>{
        const s=document.documentElement, all=Array.from(s.querySelectorAll('text'))
        const boxes=all.map(e=>e.getBBox())
        const b=s.viewBox.baseVal
        const bad=[]
        for(let i=0;i<all.length;i++){
          const a=boxes[i]
          if(a.x<0||a.y<0||a.x+a.width>b.width||a.y+a.height>b.height)bad.push(all[i].textContent)
          for(let j=0;j<i;j++){
            const c=boxes[j]
            if(a.x<c.x+c.width&&c.x<a.x+a.width&&a.y<c.y+c.height&&c.y<a.y+a.height)
              bad.push([all[i].textContent,all[j].textContent])
          }
        }
        return bad
      })
      await art.locator('svg').first().screenshot({path:join(out,key+'.png')})
      assert.deepEqual(issues,[])
    }
    await images.close()
  }finally{
    await browser.close()
    await writeFile(join(out,'summary.json'),JSON.stringify(results,null,2))
  }
  console.log(JSON.stringify(results))
}
main().catch(error=>{ console.error(error); process.exitCode=1 })
