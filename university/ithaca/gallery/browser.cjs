'use strict';

// Playwright. Open only the exported file after moving a copy away from its build tree.
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const {mkdir,copyFile,writeFile,readFile} = require('node:fs/promises');
const {resolve,join} = require('node:path');
const {pathToFileURL} = require('node:url');

const target = resolve(process.argv[2] || 'output/ithaca-browser');
const isolated = join(target,'standalone','ithaca.html');
const widths = [320,360,361,375,390,430,480,570,571,720,768,900,901,963,1024,1060,1061,1110,1280,1440];
const format = n => n.toLocaleString('en-US');

async function run() {
  await mkdir(join(target,'standalone'),{recursive:true});
  await copyFile(resolve(__dirname,'../../../showcase/ithaca.html'),isolated);
  const browser=await chromium.launch({headless:true,channel:process.env.WFLA_TEST_BROWSER||undefined});
  const report={views:[],observed:0,barChecks:0,runs:0,mistakes:[],network:[]};
  try {
    for (const touch of [false,true]) {
      const ctx=await browser.newContext({acceptDownloads:true,hasTouch:touch,isMobile:touch,
        viewport:touch?{width:390,height:844}:{width:1440,height:960},reducedMotion:'reduce'});
      const page=await ctx.newPage();
      page.setDefaultTimeout(9000);
      page.on('pageerror',x=>report.mistakes.push(String(x)));
      page.on('console',m=>{if(m.type()==='error') report.mistakes.push(m.text());});
      await ctx.route(/^https?:/,route=>{report.network.push(route.request().url());return route.abort();});
      await page.goto(pathToFileURL(isolated).href);
      const click = async id=>touch?page.locator(id).tap():page.locator(id).click();
      const val = async id=>page.locator('#'+id).innerText();
      const shot = async (name,fullPage=false) => page.screenshot({path:join(target,name+'.png'),fullPage});
      await page.waitForSelector('#occupancy button');
      const inputs = JSON.parse(await page.locator('#data').textContent());
      assert.equal(await val('prior'),'759');
      assert.equal(await val('after'),'746');
      assert.equal(await val('budget'),'20');
      assert.equal(await val('same'),'636');
      assert.match(await val('narrative'),/233 people/);
      assert.match(await val('always'),/21,182/);
      assert.equal(await page.locator('#allSlots tr').count(),31);
      if (!touch) {
        await shot('desktop',true);
        await page.locator('#slots').focus();
        await page.keyboard.press('End');
        assert.equal(await val('budget'),'48');
        assert(await page.locator('#more').isDisabled());
        await page.keyboard.press('Home');
        assert(await page.locator('#less').isDisabled());
        for(let i=0;i<3;i++) await page.keyboard.press('ArrowRight');
        assert.equal(await val('budget'),'20');
        await click('#occupancy button:nth-of-type(5)');
        await page.keyboard.press('End');
        assert.match(await val('detail'),/^Slot 31 /);
        await page.keyboard.press('Home');
        await page.keyboard.press('ArrowRight');
        assert.match(await val('detail'),/^Slot 2 /);
        await page.keyboard.press('ArrowLeft');
        assert.match(await val('detail'),/^Slot 1 /);
        await page.locator('summary').click();
        assert(await page.locator('#allSlots').isVisible());
        await page.locator('summary').click();
      } else {
        await shot('mobile',true);
        await click('#more');
        assert.equal(await val('budget'),'24');
        await click('#less');
        await click('#rateBars button:last-child');
        assert.equal(await val('after'),'224');
        await click('#reset');
        await click('[data-scope=bracket]');
        assert.equal(await val('prior'),'474');
        assert.equal(await val('lost'),'39');
        await click('#palettes button[data-n="15"]');
        assert.match(await val('probeSummary'),/2,234/);
        await click('[data-unit=classes]');
        await click('#occupancy button:nth-of-type(5)');
        assert.match(await val('detail'),/^Slot 5 /);
        await click('#next');
        assert.match(await val('detail'),/^Slot 6 /);
        await click('#previous');
        assert.match(await val('detail'),/^Slot 5 /);
      }
      if (!touch) {
        const results=await page.evaluate(()=>{
          const data=JSON.parse(document.querySelector('#data').textContent);
          let observed=0,runs=0,barChecks=0;
          const txt=id=>document.getElementById(id).textContent;
          const num=id=>Number(txt(id).replaceAll(',',''));
          const ok=(a,b)=>{if(!a) throw Error(b);};
          for (const scope of Object.keys(data.graphs)) {
            document.querySelector('[data-scope="'+scope+'"]').click();
            const records=data.graphs[scope];
            for (let i=0;i<data.budgets.length;i++) {
              const slider=document.querySelector('#slots');
              slider.value=String(i);
              slider.dispatchEvent(new Event('input'));
              const n=data.budgets[i];
              for (const key of data.groups) {
                const band=document.querySelector('#band');
                band.value=key;
                band.dispatchEvent(new Event('change'));
                const v=records.paired[n][key];
                ok(num('budget')===n && num('prior')===v.prior && num('after')===v.after &&
                  num('lost')===v.lost && num('gained')===v.gained && num('same')===v.prior-v.gained &&
                  num('pairA')===v.pairs[0] && num('pairB')===v.pairs[1],scope+n+key);
                const strips=[...document.querySelectorAll('#strands path[fill]')];
                const masses=[v.gained,v.prior-v.gained,v.lost].filter(Boolean);
                ok(strips.length===masses.length,'Missing flow strip');
                for(let j=0;j<strips.length;j++){
                  const points=strips[j].getAttribute('d').split(' ');
                  const height=+points[11]- +points[9];
                  ok(Math.abs(height-132*masses[j]/(v.prior+v.lost))<1e-6,'Incorrect flow thickness');
                }
                observed++;
              }
            }
            for(const v of records.probes){
              document.querySelector('#palettes button[data-n="'+v.slots+'"]').click();
              const totals=[...document.querySelectorAll('#allSlots tr')].map(tr=>
                [...tr.cells].map(c=>Number(c.textContent.replaceAll(',',''))));
              for (const key of ['registrations','classes']){
                document.querySelector('[data-unit="'+key+'"]').click();
                const buttons=[...document.querySelectorAll('#occupancy button')];
                ok(totals.length===v.slots&&buttons.length===v.slots,'Missing bars');
                for(let j=0;j<v.slots;j++){
                  const values=v[key];
                  ok(totals[j][0]===j+1&&totals[j][1]===v.registrations[j]&&
                    totals[j][2]===v.classes[j],'Table mismatch');
                  const height=parseFloat(buttons[j].firstElementChild.style.height);
                  ok(Math.abs(height-100*values[j]/Math.max(...values))<.001,'Incorrect bar');
                  barChecks++;
                }
                runs++;
              }
            }
          }
          return {observed,runs,barChecks};
        });
        Object.assign(report,results);
        assert.equal(results.observed,100);
        assert.equal(results.runs,52);
        const download=page.waitForEvent('download');
        await click('#download');
        const delivery=await download;
        const raw=JSON.parse(await readFile(await delivery.path(),'utf8'));
        assert.deepEqual(raw,inputs);
        assert.equal(raw.pass_95,null);
        await page.reload();
        await page.waitForSelector('#occupancy button');
        await page.evaluate(()=>window.scrollTo(0,0));
      }
      for(const width of widths.filter(w=>touch?w<=570:w>570)){
        await page.setViewportSize({width,height:touch?850:990});
        await page.evaluate(()=>window.scrollTo(0,0));
        for(const scope of ['bracket','joint']){
          const bounds=await page.evaluate(s=>{
            // Measure the skip link while it is visible, then return it to the clipped state.
            const skip=document.querySelector('.skip');
            skip.focus({preventScroll:true});
            if (skip.clientWidth<32 || skip.scrollWidth>skip.clientWidth+2 ||
                skip.getBoundingClientRect().right>document.documentElement.clientWidth+2)
              throw Error('Skip link not visible on focus');
            skip.blur();
            document.querySelector('[data-scope="'+s+'"]').click();
            const slider=document.querySelector('#slots');
            slider.value=s==='joint'?'3':'0';
            slider.dispatchEvent(new Event('input'));
            const band=document.querySelector('#band');
            band.value='any';
            band.dispatchEvent(new Event('change'));
            const width=document.documentElement.clientWidth;
            const nodes=[...document.querySelectorAll('button,a:not(.skip),h1,h2,h3,p,select,.rate,.panel,.wordmark,.keys b')];
            return {width,scrollWidth:document.body.scrollWidth,
              errors:nodes.filter(n=>n.clientWidth && (n.scrollWidth-n.clientWidth>2 ||
                n.getBoundingClientRect().right>width+2 || n.getBoundingClientRect().left< -2))
                .map(x=>x.outerHTML.slice(0,90))};
          },scope);
          report.views.push({width,scope,...bounds});
        }
        if ([320,390,900,901,1024,1280].includes(width)) await shot('w'+width);
      }
      await ctx.close();
    }
  } finally {
    await browser.close();
    await writeFile(join(target,'checks.json'),JSON.stringify(report,null,2));
  }
  assert.deepEqual(report.network,[]);
  assert.deepEqual(report.mistakes,[]);
  assert.equal(report.views.length,40);
  assert.deepEqual(report.views.filter(r=>r.errors.length || r.scrollWidth>r.width),[]);
  console.log(report.observed,report.runs,report.barChecks,report.views.length,'checks with zero remote requests');
}
run().catch(e=>{console.error(e);process.exitCode=1;});
