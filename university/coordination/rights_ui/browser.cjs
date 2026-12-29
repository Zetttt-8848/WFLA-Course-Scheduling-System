"use strict";

// Offline browser regression. Copy only the exported file outside the repository
// tree. A successful run with the reference viewport also produces the two
// unmodified screenshots used in the public GitHub article.
const assert = require("node:assert/strict");
const {mkdir, copyFile, readFile, writeFile} = require("node:fs/promises");
const {resolve, join} = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

const source = resolve(__dirname, "../../../showcase/rights/index.html");
const folder = resolve(process.argv[2] || "output/rights-ui-browser");
const offline = join(folder,"standalone","case.html");
const widths = [320,350,359,360,375,390,430,540,570,571,720,768,900,901,960,1024,
                1060,1061,1110,1111,1280,1440,1920];
const report = {network:[],errors:[],checks:{},dimensions:[]};

async function open(browser, phone=false) {
  const viewport=phone?{width:390,height:844}:{width:1280,height:990};
  const ctx=await browser.newContext({viewport,hasTouch:phone,isMobile:phone,
    deviceScaleFactor:1,acceptDownloads:true,reducedMotion:"reduce",offline:true});
  const page=await ctx.newPage();
  page.setDefaultTimeout(10000);
  page.on("pageerror",e=>report.errors.push(String(e)));
  page.on("console",m=>{if(m.type()==="error")report.errors.push(m.text());});
  page.on("request",r=>{if(/^https?:/.test(r.url()))report.network.push(r.url());});
  await page.goto(pathToFileURL(offline).href);
  await page.locator("#groupRows button").first().waitFor();
  assert.equal(await page.locator("#after").textContent(),"72");
  return page;
}

async function capture(page) {
  await page.evaluate(()=>document.fonts.ready);
  // Take clips straight from the live UI. The sticky banner has its own
  // space above the second section and no control sits beneath it.
  const bottom = await page.locator(".notice").evaluate(x=>Math.ceil(x.getBoundingClientRect().bottom));
  assert(bottom <= 990);
  await page.screenshot({path:join(folder,"comparison.png"),clip:{x:0,y:0,width:1280,height:bottom}});
  await page.evaluate(()=>{
    const top=document.getElementById("work").getBoundingClientRect().top+scrollY;
    scrollTo(0,top-Math.ceil(document.querySelector(".notice").getBoundingClientRect().height));
  });
  const box=await page.locator("#work").boundingBox();
  assert(box.y>0 && box.y+box.height<990);
  await page.screenshot({path:join(folder,"workload.png"),clip:{
    x:0,y:0,width:1280,height:Math.ceil(box.y+box.height)}});
  await page.evaluate(()=>scrollTo(0,0));
  await page.screenshot({path:join(folder,"desktop.png")});
  await page.screenshot({path:join(folder,"all.png"),fullPage:true});
}

async function practical(page, touch=false) {
  const choose=async(k,v)=>page.locator("#"+k).selectOption(v);
  const txt=id=>page.locator("#"+id).innerText();
  const click=selector=>touch?page.locator(selector).tap():page.locator(selector).click();
  if(touch) {
    await page.screenshot({path:join(folder,"phone.png")});
  } else {
    await page.keyboard.press("Tab");
    assert(await page.locator(".skip").evaluate(e=>document.activeElement===e));
    await page.locator("#highlight").focus();
    await page.keyboard.press("Space");
    assert(await page.locator("#highlight").isChecked());
    await page.keyboard.press("Space");
    await page.locator('#protect [data-mode="people"]').focus();
    await page.keyboard.press("Enter");
    assert.match(await txt("maximum"),/2 of 34/);
  }
  await click('#protect [data-mode="others"]');
  assert.match(await txt("maximum"),/2 of 34/);
  await click('#protect [data-mode="total"]');
  assert.match(await txt("maximum"),/34 of 34/);
  await choose("axis","year");
  await click('#groupRows button:nth-child(3)');
  assert.match(await txt("maximum"),/Year 3 can reach 32 of 32/);
  await click(touch?"#tryFromList":"#tryGroup");
  assert.equal(await page.locator("#plan").inputValue(),"coverage");
  assert.equal(await txt("gained"),"38");
  assert.equal(await txt("lost"),"38");
  await click('[data-rule="Q"]');
  await click('[data-code="credits"]');
  assert.match(await txt("partial"),/1,080/);
  await click("#tryFixed");
  assert.equal(await page.locator("#impactPlan").inputValue(),"Q-credits");
  assert.match(await page.locator("#peopleRows .big").first().innerText(),/^36 /);
  await click("#guard");
  assert.match(await txt("partial"),/stay at 1,020/);
  assert.equal(await page.locator("#plan").inputValue(),"Q+-credits");
  assert(await page.locator("#highlight").isDisabled());
  await click("#moreWork summary");
  assert(await page.locator("#measures").isVisible());
  await choose("impactPlan","P-request_units");
  assert.equal(await page.locator("#plan").inputValue(),"P-request_units");
  assert.match(await txt("workNote"),/12 students/);
  assert(!await page.locator("#guard").isChecked());
  await click('[data-method="published"]');
  assert.equal(await txt("after"),"64");
  assert.equal(await txt("gained"),"32");
  assert.equal(await txt("lost"),"40");
  await choose("school","uchicago.edu");
  assert.match(await txt("calendarDates"),/end date was inferred/);
  await choose("school","utexas.edu");
  await choose("axis","major_year");
  await click("#reset");
  assert.equal(await page.locator("#school").inputValue(),"illinois.edu");
  assert.match(await txt("lead"),/Speech & Hearing Science/);
  assert.equal(await txt("neither"),"24");
  const event=page.waitForEvent("download");
  await click("#save");
  const file=await event, out=join(folder,touch?"phone.json":"desktop.json");
  await file.saveAs(out);
  const saved=JSON.parse(await readFile(out,"utf8"));
  assert.equal(saved.pass_95,null);
  assert.equal(saved.evidence_type,"synthetic");
  assert.equal(saved.comparison.witness,"group-9");
  assert.equal(saved.school.official.status,"unverified");
  assert.equal(saved.school.official.K,null);
  assert.equal(saved.group.limit.maximum,34);
  assert.equal(saved.school.summary.target,122);
  await click("#moreWork summary");
}

async function measurements(page) {
  // Evaluate every protected maximum, plus every displayed plan and chart.
  // DOM values are compared against the embedded, independently checked data.
  return page.evaluate(()=>{
    const $=id=>document.getElementById(id);
    const raw=JSON.parse($("data").textContent);
    const equal=(a,b,k)=>{if(a!==b)throw Error(k+" expected "+b+" got "+a);};
    const change=(id,value)=>{
      $(id).value=value;
      $(id).dispatchEvent(new Event("change",{bubbles:true}));
    };
    const value=id=>Number($(id).textContent.replaceAll(",",""));
    const stats={schools:0,plans:0,menus:0,groups:0,protectedGroups:0,policies:0,marks:0,roles:0};
    function countMarks(n,before,after) {
      const board=$("chart");
      const g=board.getContext("2d");
      const both=g.getImageData(0,0,board.width,board.height).data;
      const filled=[0,0];
      for(let i=0;i<n;i++) {
        const x=(i%16+.5)*30, y=(Math.floor(i/16)+.5)*30+4;
        for(let side=0;side<2;side++) {
          const alpha=both[4*(y*board.width+x+side*(16*30+68))+3];
          if(alpha) filled[side]++;
          stats.marks++;
        }
      }
      equal(filled[0],before,"Reference marks");
      equal(filled[1],after,"Comparison marks");
    }
    equal($("school").options.length,Object.keys(raw.schools).length,"school menu");
    for(const [school,s] of Object.entries(raw.schools)) {
      change("school",school);
      equal($("calendarName").textContent,s.name,school);
      const n=s.summary.N, k=s.summary.old_verified_K;
      stats.schools++;
      for(const row of $("methodRows").children) {
        const key=row.querySelector("button").dataset.method;
        const trial=s.plans[key];
        for(const [i,f] of ["count","gained","lost"].entries())
          equal(Number(row.cells[i+1].textContent),trial[f][0],school+" "+key+" "+f);
      }
      const seen=new Set();
      for(const option of $("plan").options) {
        const key=option.value;
        change("plan",key);
        equal($("impactPlan").value,key,"Selectors diverge");
        const match=key.match(/^([PQ]\+?)-(.+)$/);
        const name=match ? s.fixed[match[1]][match[2]].plan : key;
        const trial=s.plans[name];
        const totals=trial.totals, observed=$("academic").querySelector("tbody").rows;
        const academic=[totals.request_units,totals.first_choice_units,
          totals.request_units-totals.first_choice_units,totals.mandatory_units];
        for(const [i,metric] of academic.entries())
          equal(Number(observed[i].cells[2].textContent.replaceAll(",","")),metric,"Academic total");
        equal($("auditStatus").textContent.includes("0 hard violations"),true,"Synthetic hard audit");
        const gain=trial.gained[0], loss=trial.lost[0], a=trial.count[0];
        for(const [id,expected] of Object.entries({before:k,after:a,lost:loss,gained:gain,
          neither:n-k-gain, both:k-loss})) equal(value(id),expected,school+" "+key+" "+id);
        if(!seen.has(name))countMarks(n,k,a);
        seen.add(name);
        for(const [i,role] of ["student","instructor"].entries()) {
          const panel=$("peopleRows").children[i];
          equal(Number(panel.querySelector(".big strong").textContent),trial[role].trends.peak.higher,role);
          const summary=$("distribution").children[i];
          equal(Number(summary.tBodies[0].rows[3].cells[2].textContent.replaceAll(",","")),trial[role].peak.p95,"P95");
          stats.roles++;
        }
        if(match) {
          const active=$("fixedRows").querySelector("tr.selected");
          equal(active.querySelector("button").dataset.code,match[2],"Wrong objective");
          equal(Number(active.cells[2].textContent.replaceAll(",","")),s.fixed[match[1]][match[2]].maximum,"Maximum");
          stats.policies++;
        }
        stats.menus++;
      }
      equal(seen.size,Object.keys(s.plans).length,"Dropped authorized plan");
      stats.plans+=seen.size;
      for(const axis of $("axis").options) {
        change("axis",axis.value);
        const rows=s.groups.filter(g=>g.axis===axis.value);
        equal($("groupRows").children.length,rows.length,"Group labels");
        stats.groups+=rows.length;
        for(const b of $("protect").children) {
          b.click();
          for(const [i,group] of rows.entries()) {
            const el=$("groupRows").children[i];
            const bound=group[b.dataset.mode].maximum;
            equal(el.querySelector(".bound").textContent,bound+" / "+group.N,school+" bound");
            equal(Math.round(parseFloat(el.querySelector("i").style.width)*group.N/100),bound,"Bar length");
            stats.protectedGroups++;
          }
        }
      }
    }
    return stats;
  });
}

async function layout(page) {
  await page.locator("#reset").click();
  await page.locator("#moreWork summary").click();
  for(const width of widths) {
    await page.setViewportSize({width,height:width===390?844:990});
    for(const school of ["illinois.edu","utexas.edu","mit.edu"]) {
      await page.locator("#school").selectOption(school);
      if (school==="utexas.edu") await page.locator("#axis").selectOption("major_year");
      const marks=await page.evaluate(()=>{
        const scroll=Math.max(document.documentElement.scrollWidth,document.body.scrollWidth);
        const seen=document.querySelectorAll("a,button,table,tr,p,h1,h2,h3,select,.notice,canvas,summary,legend");
        const bad=[];
        for(const e of seen){
          if(!e.getClientRects().length || e.classList.contains("skip")) continue;
          const box=e.getBoundingClientRect();
          if(box.left < -1 || box.right > innerWidth+1 || (e.tagName!=="SELECT" && e.clientWidth && e.scrollWidth > e.clientWidth+2)) {
            bad.push([e.tagName,e.id,e.className,box.x,box.width,e.clientWidth,e.scrollWidth]);
          }
        }
        return {scroll,bad};
      });
      report.dimensions.push({width,school,...marks});
      assert.equal(marks.scroll,width,"Overflow at "+width+" for "+school);
      assert.deepEqual(marks.bad,[],"Clipped content at "+width+" for "+school+" "+JSON.stringify(marks.bad));
      if (school==="illinois.edu" && [320,390,768,901,1280,1440].includes(width)) {
        await page.evaluate(()=>scrollTo(0,0));
        await page.screenshot({path:join(folder,"w"+width+".png")});
      }
      if(school==="utexas.edu" && width===320) {
        await page.screenshot({path:join(folder,"long-labels.png"),fullPage:true});
      }
    }
  }
}

async function keyboard(page, width) {
  await page.setViewportSize({width,height:width===320?670:990});
  // Keep the reset control enabled. Include every visible control in DOM
  // order and reverse order, including the longest list of group buttons.
  const expected = await page.evaluate(()=>{
    const axis=document.getElementById("axis");
    axis.value="major_year";
    axis.dispatchEvent(new Event("change",{bubbles:true}));
    const all=Array.from(document.querySelectorAll("a[href],button,input,select,summary"));
    return all.map((e,i)=>e.getClientRects().length && !e.disabled ? i : -1).filter(i=>i>=0);
  });
  const traverse = async (direction, order) => {
    for(const expectedIndex of order) {
      await page.keyboard.press(direction);
      const focus = await page.evaluate(()=>{
        const el=document.activeElement, box=el.getBoundingClientRect();
        const x=box.left+box.width/2, y=box.top+box.height/2;
        const all=Array.from(document.querySelectorAll("a[href],button,input,select,summary"));
        return {index:all.indexOf(el),id:el.id||el.textContent.trim().slice(0,25),y,
          visible:el.contains(document.elementFromPoint(x,y)),
          outline:el.matches(":focus-visible")&&parseFloat(getComputedStyle(el).outlineWidth)>=2};
      });
      assert(focus.index===expectedIndex && focus.visible && focus.outline,
        "Keyboard focus at "+width+" with "+direction+" expected "+expectedIndex+" got "+JSON.stringify(focus));
    }
    return order.length;
  };
  const forward=await traverse("Tab",expected);
  const reverse=await traverse("Shift+Tab",expected.slice(0,-1).reverse());
  await page.keyboard.press("Enter");
  assert.equal(new URL(page.url()).hash,"#compare");
  await page.keyboard.press("Tab");
  assert.equal(await page.evaluate(()=>document.activeElement.id),"reset");
  return {width,forward,reverse};
}

async function run() {
  await mkdir(join(folder,"standalone"),{recursive:true});
  await copyFile(source,offline);
  const browser=await chromium.launch({headless:true,channel:process.env.WFLA_TEST_BROWSER||undefined});
  try {
    report.browser=browser.version();
    const page=await open(browser);
    await capture(page);
    await practical(page);
    report.checks=await measurements(page);
    await layout(page);
    await page.context().close();
    const touch=await open(browser,true);
    await practical(touch,true);
    await touch.context().close();
    report.keyboard=[];
    for(const width of [1280,320]) {
      const page=await open(browser);
      report.keyboard.push(await keyboard(page,width));
      await page.context().close();
    }
    assert.deepEqual(report.network,[]);
    assert.deepEqual(report.errors,[]);
    console.log(JSON.stringify({browser:report.browser,checks:report.checks,views:report.dimensions.length,
      keyboard:report.keyboard,errors:report.errors.length,network:report.network.length}));
  } finally {
    await writeFile(join(folder,"qa.json"),JSON.stringify(report,null,2));
    await browser.close();
  }
}

run().catch(error=>{console.error(error);process.exitCode=1;});
