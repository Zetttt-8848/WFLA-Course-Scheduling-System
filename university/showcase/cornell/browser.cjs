"use strict";
const assert=require("node:assert/strict");
const {mkdir,copyFile,readFile,writeFile}=require("node:fs/promises");
const {resolve,join}=require("node:path");
const {pathToFileURL}=require("node:url");
const {chromium}=require("playwright");

const source=resolve(__dirname,"../../../showcase/cornell/index.html");
const dir=resolve(process.argv[2] || "output/cornell-browser");
const path=join(dir,"standalone","cornell.html");
const quick=process.argv[3]==="--quick";
const report={errors:[],network:[],layout:[],exports:[],keyboard:[]};
const widths=[320,350,360,370,371,375,390,430,540,625,626,720,768,800,801,900,960,1024,1030,1031,1100,1280,1440,1920];

async function open(browser,width=1280,touch=false) {
  const context=await browser.newContext({viewport:{width,height:width<625?844:1200},offline:true,
    deviceScaleFactor:1,isMobile:touch,hasTouch:touch,locale:"en-US",acceptDownloads:true,reducedMotion:"reduce"});
  const page=await context.newPage();
  page.setDefaultTimeout(8000);
  page.on("request",r=>{if(!/^(data|blob|file):/.test(r.url()))report.network.push(r.url());});
  page.on("pageerror",e=>{report.errors.push(e.message);console.error(e.message);});
  page.on("console",m=>{if(m.type()==="error"){report.errors.push(m.text());console.error(m.text());}});
  await page.goto(pathToFileURL(path).href);
  await page.waitForSelector("#check-result h3");
  return page;
}
async function capture(page) {
  await page.evaluate(()=>document.fonts.ready);
  const y=await page.locator("#merge").evaluate(el=>Math.ceil(el.getBoundingClientRect().bottom)+15);
  assert(y<1200);
  await page.screenshot({path:join(dir,"merge.png"),clip:{x:0,y:0,width:1280,height:y}});
  for(const key of ["history","capacity"]) {
    const clip=await page.evaluate(key=>{
      const s=document.getElementById(key);
      s.scrollIntoView({block:"start"});
      const top=Math.floor(s.getBoundingClientRect().top);
      const bottom=Math.ceil(s.querySelector(".split").getBoundingClientRect().bottom)+15;
      return {x:0,y:top,width:1280,height:bottom-top};
    },key);
    assert(clip.y>=0 && clip.height>450 && clip.y+clip.height<1200);
    await page.screenshot({path:join(dir,key==="history"?"versions.png":"loads.png"),clip});
  }
  await page.evaluate(()=>scrollTo(0,0));
}

async function layouts(page) {
  for(const width of (quick?[320,390,1280]:widths)) {
    await page.setViewportSize({width,height:width<625?844:1050});
    for(const scope of ["joint","bracket"]) {
      await page.locator("#scope-menu").selectOption(scope);
      await page.evaluate(()=>{for(const d of document.querySelectorAll("details"))d.open=false;scrollTo(0,0);});
      if([320,390,1280].includes(width)) {
        await page.screenshot({path:join(dir,scope+"-"+width+".png"),fullPage:true});
      }
      const info=await page.evaluate(()=>{
        for(const d of document.querySelectorAll("details"))d.open=true;
        const overlap=Array.from(document.querySelectorAll("button:not(#bars button), .sheet, .board, .row, label, .switch, .controls, .result, .split, .lead, .caution, h1, h2, h3, dt, th, td, .legend, #versions>div, .plot"))
          .filter(el=>el.clientWidth>0 && el.scrollWidth-el.clientWidth>2)
          .map(el=>[el.id||el.className||el.nodeName,el.textContent.trim().slice(0,25),el.scrollWidth-el.clientWidth]);
        return {body:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,overlap};
      });
      report.layout.push({width,scope,...info});
    }
  }
}

async function checkCases(page) {
  report.cases=await page.evaluate(()=>{
    const $=id=>document.getElementById(id);
    const data=JSON.parse($("study").textContent);
    const n=v=>v.toLocaleString("en-US");
    const read=el=>el.textContent;
    const select=(id,v)=>{$(id).value=v;$(id).dispatchEvent(new Event("change"));};
    const need=(ok,message)=>{if(!ok)throw Error(message);};
    const c={merges:0,loads:0,budgets:0,controls:0,audits:0};
    for(const [scope,rows] of Object.entries(data.scopes)) {
      select("scope-menu",scope);
      need($("archive").querySelectorAll("tbody tr").length===55,"Lost a trial");
      need([...$("versions").querySelectorAll("strong")].map(read).join("|")===
        rows.bounds.map(a=>a.join("–")).join("|"),"Bounds");
      for(const p of rows.plans) {
        select("budget",p.slots);
        const badge=$("change").querySelector(".kicker").textContent;
        need(badge===(p.slots<rows.bounds.at(-1)[0]?"Ruled out by the lower bound":
          p.affected?"Still unresolved":"Clash-free assignment"),"Incorrect status");
        const changes=Array.from($("change").querySelectorAll("dd")).map(read);
        need(changes.join("|")===[p.gained,p.lost,p.edges,p.pairs].map(n).join("|"),"Gains and losses");
        for(const [j,g] of Object.values(p.cells).entries()) {
          const cells=[...$("groups").querySelectorAll("tbody tr")[j].querySelectorAll("td")].map(read);
          need(cells.join("|")===[g.people,g.gained,g.lost,g.affected].map(n).join("|"),"Group");
        }
        c.budgets++;
        if(!p.merges)continue;
        select("plan",p.slots);
        need($("bars").children.length===p.slots,"Bar count");
        let position=0;
        for(let i=0;i<p.slots-1;i++) {
          select("a",i);
          for(let j=i+1;j<p.slots;j++) {
            $("bars").children[j].click();
            const [affected,edges]=p.merges[position++];
            const info=$("consequence");
            need(info.querySelector(".big").textContent===n(affected)+"people double-booked","Wrong losses");
            need(info.querySelector("strong").textContent===n(edges)+" distinct class conflicts","Distinct pairs");
            const totals=[...info.querySelectorAll("dd")].map(read);
            need(totals[0]===n(p.classes[i]+p.classes[j]) && totals[1]===n(p.load[i]+p.load[j]) &&
              totals[2]===n(p.load[i]+p.load[j]-affected),"Registration or class total");
            need(Number($("a").value)===i && Number($("b").value)===j &&
              $("bars").children[j].getAttribute("aria-pressed")==="true","Slot state");
            c.merges++;
          }
        }
        need(position===p.merges.length,"Pair coverage");
        for(const id of ["fewest","most","edges","classes"]) {
          $(id).click();
          need($(id).getAttribute("aria-pressed")==="true","Shortcut state");
          c.controls++;
        }
        const limits=new Set([Number($("limit").min),Number($("limit").max),p.floor-1,p.floor,p.floor+1,
          ...p.load.flatMap(v=>[v-1,v,v+1])]);
        for(const cap of limits) {
          if(cap<Number($("limit").min) || cap>Number($("limit").max))continue;
          $("limit").value=cap;
          $("limit").dispatchEvent(new Event("input"));
          const excess=p.load.map(v=>Math.max(v-cap,0));
          const rows=[...$("roster").querySelectorAll("tbody tr")];
          need(rows.length===p.slots,"Roster length");
          rows.forEach((tr,j)=>{
            const fields=Array.from(tr.querySelectorAll("td")).map(read);
            need(fields.join("|")===[p.classes[j],p.load[j],excess[j]].map(n).join("|"),"Column total");
          });
          need($("capacity-result").querySelector(".big").textContent===
            n(excess.reduce((v,x)=>v+x,0))+"excess registrations","Excess total");
          c.loads++;
        }
      }
    }
    for(const [fault,pattern] of Object.entries({seat:"Registration totals",pair:"overlap",lower:"integer bound",
       status:"Clashes",none:"Aggregate checks passed"})) {
      select("fault",fault);
      $("run").click();
      need($("check-result").textContent.includes(pattern),"Damaged copy "+fault);
      c.audits++;
    }
    return c;
  });
  assert.equal(report.cases.merges,2360);
  assert.equal(report.cases.budgets,16);
}

async function actions(page,touch) {
  const press=async selector=>touch?page.locator(selector).tap():page.locator(selector).click();
  const match=async (selector,regex)=>assert.match(await page.locator(selector).textContent(),regex);
  const choose=async (id,v)=>page.locator("#"+id).selectOption(String(v));
  const save=async key=>{
    const ready=page.waitForEvent("download");
    await press("#save");
    const f=await ready;
    const value=JSON.parse(await readFile(await f.path(),"utf8"));
    assert.equal(value.scope,key);
    assert.deepEqual(value.official,{N:null,K:null,hard_violations:null,pass_95:null,status:"unverified"});
    assert.equal(value.starting.merges,undefined);
    report.exports.push(key);
    return value;
  };
  await match("#consequence",/492people/);
  await press("#edges");
  await match("#consequence",/569people/);
  await press("#most");
  await match("#consequence",/1,601people/);
  await press("#fewest");
  await match("#capacity-result",/1,523excess/);
  await press("#enough");
  await match("#capacity-result",/0excess/);
  await press("#below");
  await match("#capacity-result",/1excess/);
  await press("#average");
  await match("#capacity-result",/1,523excess/);
  const saved=await save("joint");
  assert.equal(saved.merge.affected,492);
  assert.equal(saved.merge.first,1);
  assert.equal(saved.merge.second,23);
  await press('[name="scope"][value="bracket"]+span');
  await match("#consequence",/712people/);
  await choose("plan",24);
  await match("#consequence",/did not test 23/);
  await choose("plan",20);
  await choose("a",0);
  await press('#bars [data-j="1"]');
  await match("#consequence",/2,507people/);
  await choose("budget",15);
  await match("#change",/Ruled out/);
  await press("#integers summary");
  await match("#proof",/649,860/);
  await choose("fault","pair");
  await press("#run");
  await match("#check-result",/Check failed/);
  const second=await save("bracket");
  assert.equal(second.merge.affected,2507);
  assert.equal(second.separate_repair_attempt.slots,15);
  await choose("scope-menu","joint");
  await choose("budget",28);
  await match("#change",/Clash-free/);
  await press("#reset");
  await match("#consequence",/492people/);
}

async function keys(page,width) {
  await page.setViewportSize({width,height:width===320?844:920});
  const key=k=>page.keyboard.press(k);
  await key("Tab");
  assert.equal(await page.locator(":focus").getAttribute("href"),"#merge");
  await key("Enter");
  await page.waitForFunction(()=>document.activeElement.id==="merge");
  const seen=new Set();
  for(let i=0;i<60;i++) {
    await key("Tab");
    const item=await page.evaluate(()=>{
      const el=document.activeElement;
      const ring=el.type==="radio"?el.nextElementSibling:el;
      const css=getComputedStyle(ring),box=ring.getBoundingClientRect();
      return {id:el.id||el.name||el.parentElement?.id+"-"+el.nodeName,
        visible:box.top<innerHeight && box.bottom>0 && box.left>=0 && box.right<=innerWidth,
        ring:css.outlineStyle!=="none" && parseFloat(css.outlineWidth)>=2};
    });
    assert(item.visible && item.ring,"Focus "+JSON.stringify(item));
    seen.add(item.id);
    if(item.id==="scope") {
      await key("ArrowRight");
      assert.equal(await page.locator("#plan").inputValue(),"20");
      await key("ArrowLeft");
      assert.equal(await page.locator("#plan").inputValue(),"28");
    }
    if(item.id==="bars-BUTTON") {
      await key("ArrowRight");
      assert.equal(await page.locator("#b").inputValue(),"23");
      await key("End");
      assert.equal(await page.locator("#b").inputValue(),"27");
      await key("Home");
      assert.equal(await page.locator("#b").inputValue(),"1");
    }
    if(item.id==="limit") {
      await key("End");
      assert.match(await page.locator("#capacity-result").textContent(),/0excess/);
      await key("Home");
      assert.match(await page.locator("#capacity-result").textContent(),/redistribution/);
    }
    if(item.id.endsWith("-SUMMARY")) {
      await key("Enter");
      assert(await page.locator(":focus").evaluate(el=>el.parentElement.open));
      await key("Enter");
    }
    if(item.id==="save") break;
  }
  for(const id of ["scope","a","b","bars-BUTTON","limit","scope-menu","budget","fault","run","save"]) assert(seen.has(id),id);
  report.keyboard.push({width,controls:seen.size});
}


async function run() {
  await mkdir(join(dir,"standalone"),{recursive:true});
  await copyFile(source,path);
  const browser=await chromium.launch({headless:true,channel:process.env.WFLA_TEST_BROWSER||undefined});
  try {
    report.browser=browser.version();
    const page=await open(browser);
    await capture(page);
    await layouts(page);
    await page.context().close();
    if(!quick) {
      const desktop=await open(browser);
      await actions(desktop,false);
      await checkCases(desktop);
      await desktop.context().close();
      const phone=await open(browser,390,true);
      await actions(phone,true);
      await phone.context().close();
      for(const width of [320,1280]) {
        const tab=await open(browser,width);
        await keys(tab,width);
        await tab.context().close();
      }
    }
    assert.deepEqual(report.layout.filter(d=>d.width<d.body || d.overlap.length),[]);
    assert.deepEqual(report.errors,[]);
    assert.deepEqual(report.network,[]);
    console.log(JSON.stringify({...report,layout:report.layout.length}));
  } finally {
    await writeFile(join(dir,"qa.json"),JSON.stringify(report,null,2));
    await browser.close();
  }
}
run().catch(e=>{console.error(e); process.exitCode=1;});
