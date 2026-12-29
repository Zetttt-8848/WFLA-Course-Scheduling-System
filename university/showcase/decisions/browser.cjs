"use strict";

// Local-only, real browser replay. Run from the repository root after the build.
// The page is copied to an isolated folder, then opened offline via file://.
const assert = require("node:assert/strict");
const {mkdir, copyFile, readFile, writeFile} = require("node:fs/promises");
const {resolve, join} = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require("playwright");

const source = resolve(__dirname, "../../../showcase/decisions/index.html");
const folder = resolve(process.argv[2] || "output/decisions-browser");
const offline = join(folder, "standalone", "index.html");
const widths = [320,350,359,365,366,375,390,430,540,650,651,720,768,800,801,900,960,1024,1030,1031,1100,1280,1440,1920];
const cases = ["berkeley", "austin", "irvine"];
const report = {errors: [], network: [], views: [], exports: [], keyboard: []};

async function open(browser, width=1280, touch=false) {
  const context = await browser.newContext({
    viewport: {width, height: width<500 ? 844 : 1100}, offline: true,
    deviceScaleFactor: 1, acceptDownloads: true, reducedMotion: "reduce",
    hasTouch: touch, isMobile: touch, locale: "en-US"
  });
  const page = await context.newPage();
  page.setDefaultTimeout(6000);
  page.on("pageerror", e => {report.errors.push(e.message); console.error(e.message);});
  page.on("console", m => {if (m.type()==="error") { report.errors.push(m.text()); console.error(m.text()); }});
  page.on("request", r => {if (!/^(file|data|blob):/.test(r.url())) report.network.push(r.url());});
  await page.goto(pathToFileURL(offline).href);
  await page.waitForSelector("#berkeley:not([hidden])");
  return page;
}

async function visit(page, key, touch=false) {
  const link = page.locator('nav a[href="#' + key + '"]');
  if (!await link.getAttribute("aria-current")) {
    if (touch) await link.tap(); else await link.click();
  }
  await page.waitForSelector("#" + key + ":not([hidden])");
  await page.evaluate(() => { scrollTo(0, 0); return document.fonts.ready; });
}

async function capture(page) {
  for (const key of cases) {
    await visit(page, key);
    const bottom = await page.locator("#"+key+" .limit").evaluate(el => Math.ceil(el.getBoundingClientRect().bottom));
    assert(bottom<1080, key+" clip too tall");
    await page.screenshot({path: join(folder, key === "irvine" ? "counts.png" : key+".png"),
      clip: {x:0, y:0, width:1280, height:bottom+16}});
    if (key === "irvine") {
      await page.evaluate(() => document.getElementById("reserve").scrollIntoView());
      const clip = await page.evaluate(() => {
        const top = Math.floor(document.getElementById("reserve").getBoundingClientRect().top);
        const bottom = Math.ceil(document.getElementById("seminar").getBoundingClientRect().bottom)+18;
        return {x:0, y:top, width:1280, height:bottom-top};
      });
      assert(clip.y >= 0 && clip.y+clip.height <= 1100 && clip.height > 500);
      await page.screenshot({path:join(folder, "irvine.png"), clip});
    }
  }
  await visit(page, "berkeley");
}

async function layout(page, sizes) {
  for (const width of sizes) {
    await page.setViewportSize({width, height:width<650 ? 844 : 960});
    for (const key of cases) {
      await visit(page, key);
      const info = await page.evaluate(() => {
        const overlap = Array.from(document.querySelectorAll("button, a, .row, th, td, .control, label, .numbers>div, .station, .tools, .clock, .route, .split, .limit, .result, h1, h2, .blue, .kicker"))
          .filter(el => el.clientWidth>0 && el.scrollWidth-el.clientWidth>2)
          .map(el=>[el.id || el.className || el.nodeName, el.textContent.trim().slice(0,25),el.scrollWidth-el.clientWidth]);
        return {body: document.documentElement.scrollWidth, height:document.documentElement.scrollHeight, overlap};
      });
      report.views.push({width,key,...info});
      if (width === 320 || width === 390 || width === 1280) {
        await page.screenshot({path:join(folder, key+"-"+width+".png"), fullPage:true});
      }
    }
  }
}

async function practical(page, touch) {
  const click = async selector => touch ? page.locator(selector).tap() : page.locator(selector).click();
  const check = async (selector, pattern) => assert.match(await page.locator(selector).textContent(),pattern);
  const choose = async (id, value) => page.locator("#"+id).selectOption(String(value));
  const radio = async (name, value) => click('input[name="'+name+'"][value="'+value+'"] + span');
  const download = async key => {
    const promise = page.waitForEvent("download");
    await click("#download");
    const file = await promise;
    const data = JSON.parse(await readFile(await file.path(), "utf8"));
    assert.equal(data.case, key);
    assert.deepEqual(data.university_wide, {N:null,K:null,hard_violations:null,pass_95:null,status:"unverified"});
    assert.equal(Object.keys(data.source_payload_sha256).length,5);
    assert.equal(file.suggestedFilename(), "wfla-"+key+"-comparison.json");
    report.exports.push(key);
    return data;
  };
  await visit(page, "berkeley", touch);
  await check("#b-result", /13failed transfers/);
  await radio("clock0", 1200);
  await check("#b-result", /4,565keep full schedules/);
  await check("#b-result", /finishing later450/);
  await radio("day", "MW");
  await radio("clock1",1200);
  await check("#b-result", /26room conflicts/);
  await radio("day","W");
  await check("#b-result", /13room conflicts/);
  await click("#swap");
  await check("#b-result", /90protected places short/);
  await click("#evans");
  await check("#b-result", /ECON 271/);
  await click("#wheeler");
  await check("#b-result", /24registrants/);
  await click("#late");
  await check("#b-result", /finishing later450/);
  await click("#original");
  await check("#b-result", /13failed transfers/);
  await choose("parent",53);
  await check("#starting", /4,898 of 5,431/);
  await click("#berkeley [data-reset]");
  await click('#ledger button[data-code="W-1110-1200"]');
  await check("#b-result", /finishing later673/);
  let data = await download("berkeley");
  assert.equal(data.starting_plan.id,222);
  assert.equal(data.trial.student.students_more_long_gaps,120);
  await click("#next");
  await page.waitForSelector("#austin:not([hidden])");
  await check("#a-result", /32 \/ 120complete/);
  await radio("stage","freeze");
  await check("#a-result", /0 \/ 120complete/);
  await radio("stage","reselect");
  await check("#a-result", /16 \/ 120complete/);
  await choose("quota",15);
  await check("#ticket-result", /15 of 16/);
  data = await download("austin");
  assert.equal(data.selected_stage,"reselect");
  assert.equal(data.matched_by_time_only,15);
  await choose("edition","direct");
  await choose("N",48);
  await choose("q",8);
  await choose("walk",0);
  await choose("rotation","meeting_index");
  assert.equal(await page.locator("#dots i").count(),48);
  await click("#austin [data-reset]");
  await check("#a-result", /32 \/ 120complete/);
  await visit(page,"irvine",touch);
  await check("#u-result", /21,758sum/);
  await radio("count","repeated");
  await check("#u-result", /51,778sum/);
  await radio("date","2014-02-28");
  await check("#u-result", /Waitlist entries2,097/);
  await click("#newcomers");
  const x=Number(await page.locator("#newcomers").inputValue());
  assert(x>0 && x<54);
  data = await download("irvine");
  assert.equal(data.seminar.continuing_conditional,36+x);
  assert.equal(data.snapshot.date, "2014-02-28");
  await click("#irvine [data-reset]");
  await check("#u-result", /Waitlist entries—/);
  assert.equal(await page.locator("#newcomers").inputValue(),"0");
  await click("#next");
  await page.waitForSelector("#berkeley:not([hidden])");
  await check("#b-result", /finishing later673/);
  await click("#berkeley [data-reset]");
  await check("#b-result", /13failed transfers/);
}

async function keyboard(page, width) {
  const key = k => page.keyboard.press(k);
  const checked = name => page.locator('input[name="'+name+'"]:checked').inputValue();
  await key("Tab");
  assert.equal(await page.locator(":focus").getAttribute("href"),"#story");
  await key("Enter");
  await page.waitForFunction(() => document.activeElement.id==="story");
  await key("Tab");
  assert.equal(await page.locator(":focus").getAttribute("id"),"parent");
  for (const item of cases) {
    await visit(page,item);
    if (item==="berkeley") await key("Shift+Tab");
    const count = await page.evaluate(() => Array.from(document.querySelectorAll("main a, main select, main button, main input:not([type=radio]), main input[type=radio]:checked"))
      .filter(el=>el.getClientRects().length).length);
    const seen=new Set();
    for (let i=0;i<count;i++) {
      await key("Tab");
      const info = await page.evaluate(() => {
        const el=document.activeElement;
        const radio=el.type==="radio";
        const ring=radio?el.nextElementSibling:el;
        const style=getComputedStyle(ring);
        const r=ring.getBoundingClientRect();
        return {key:el.name||el.id||el.dataset.code||el.href||el.closest("section")?.id+"-reset",
          ring:style.outlineStyle, width:parseFloat(style.outlineWidth), visible:r.bottom>0 && r.top<innerHeight &&
          r.left>=0 && r.right<=innerWidth};
      });
      assert(info.ring!=="none" && info.width>=2 && info.visible, item+" focus "+JSON.stringify(info));
      seen.add(info.key);
      if (info.key==="clock0") { await key("ArrowRight"); assert.equal(await checked("clock0"),"1110"); }
      if (info.key==="stage") { await key("ArrowLeft"); assert.equal(await checked("stage"),"reselect"); }
      if (info.key==="date") { await key("ArrowLeft"); assert.equal(await checked("date"),"2014-02-28"); }
      if (info.key==="newcomers") {
        await key("End");
        assert.equal(await page.locator("#new-value").textContent(),"54");
        await key("Home");
        assert.equal(await page.locator("#new-value").textContent(),"0");
      }
    }
    assert.equal(count,seen.size,item+" tab sequence");
    assert(seen.has("download") && seen.has("next"));
    report.keyboard.push({width,item,count});
    await key("Enter");
    await page.waitForFunction(key=>document.querySelector("main section:not([hidden])").id!==key,item);
  }
}


// Walk every archived choice using native control events. Independent checks
// below read text and marks from the DOM, never the app's private variables.
async function everyChoice(page) {
  await visit(page, "berkeley");
  const clocks=await page.evaluate(() => {
    const $=id=>document.getElementById(id);
    const data=JSON.parse($("records").textContent).berkeley;
    const n=v=>v==null?"—":v.toLocaleString("en-US");
    const labels={room_overlap:"Room overlap",teaching_conflict:"Transfer too short",
      membership_shortfall:"Protected places lost",outside_eligibility_unknown:"Approval unknown",
      conditional_only:"Retained conditionally"};
    let count=0;
    for (const plan of data.parents) {
      $("parent").value=plan.id;
      $("parent").dispatchEvent(new Event("change"));
      const choices=Array.from($("ledger").querySelectorAll("button"));
      if (choices.length!==19 || !$("starting").textContent.includes(n(plan.N))) throw Error("Missing parent");
      for (let j=0;j<choices.length;j++) {
        const r=plan.trials[j], btn=choices[j];
        if(r.days==="room") $(r.code==="to_evans_648"?"evans":"wheeler").click();
        else {
          for (const [name,v] of [["day",r.days],["clock0",r.a],["clock1",r.m]]) {
            document.querySelector('input[name="'+name+'"][value="'+v+'"]').click();
          }
        }
        const result=$("b-result");
        const verify=(ok,key)=>{if(!ok) throw Error("Parent "+plan.id+" "+r.code+" "+key);};
        verify(btn.dataset.code===r.code && btn.getAttribute("aria-pressed")==="true", "selection");
        verify($("elapsed").textContent===r.gap+" min", "gap");
        verify(result.querySelector(".kicker").textContent===labels[r.state], "outcome");
        const primary=r.rooms || r.transfers || r.match?.deficit || r.conditional || 24;
        verify(result.querySelector(".big").textContent.startsWith(n(primary)), "headline");
        const ledger=Array.from(btn.children).slice(2).map(x=>x.lastChild.textContent);
        verify(ledger.join("|")===[r.conditional,r.student?.students_later,r.student?.students_more_long_gaps].map(n).join("|"),"ledger");
        if (r.student) {
          verify(result.querySelector("dd").textContent===n(r.student.students_later), "delays");
          verify(result.lastElementChild.textContent.includes(r.student.groups_below+" request"), "groups");
        } else verify(result.textContent.includes("Student outcome unavailable"), "blocked score");
        count++;
      }
    }
    $("berkeley").querySelector("[data-reset]").click();
    return count;
  });
  assert.equal(clocks,1026);
  await visit(page,"austin");
  const stages=await page.evaluate(() => {
    const $=id=>document.getElementById(id);
    const a=JSON.parse($("records").textContent).austin;
    let stages=0, tickets=0;
    for (const [i,c] of a.cells.entries()) {
      for (const key of ["edition","rotation","walk","N","q"]) $(key).value=c[key];
      $("N").dispatchEvent(new Event("change"));
      if (!$("a-sample").textContent.includes(" "+(i+1)+" /")) throw Error("Sample "+i);
      for (const [key,r] of Object.entries(c.stages)) {
        document.querySelector('input[name="stage"][value="'+key+'"]').click();
        const check=(ok,k)=>{if(!ok)throw Error("Sample "+i+" "+key+" "+k);};
        const count=cl=>$("dots").querySelectorAll(cl).length;
        check(count("i")===c.N && count(".again")===r.recovered && count(".first")===r.first &&
          count(".waiting")===r.pending && count(".stable")===c.before-c.affected &&
          count(".none")===c.N-c.before-r.first,"marks");
        check($("a-result").querySelector(".big").textContent===r.complete+" / "+c.N+"complete","headline");
        const rows=Array.from($("work").querySelectorAll("tbody tr"));
        check(rows.length===(r.recovered?8:0),"metrics");
        rows.forEach((tr,k)=>{
          const v=c.work[k];
          const cells=Array.from(tr.querySelectorAll("td")).map(td=>Number(td.textContent.replaceAll(",","")));
          check(cells.join("|")===[v.first,v.before,v.after,v.worse].join("|"),"workload "+k);
        });
        stages++;
      }
      if ($("tickets").hidden!==!c.ticket.demand) throw Error("Ticket visibility "+i);
      for (const [q,m] of c.ticket.trials) {
        $("quota").value=q;
        $("quota").dispatchEvent(new Event("change"));
        if (!$("ticket-result").textContent.startsWith(c.ticket.demand?m+" of "+c.ticket.demand:"No mandatory")) throw Error("Window "+i);
        tickets++;
      }
    }
    $("austin").querySelector("[data-reset]").click();
    return {stages,tickets};
  });
  assert.equal(stages.stages,864);
  await visit(page,"irvine");
  const irvine=await page.evaluate(() => {
    const $=id=>document.getElementById(id);
    const u=JSON.parse($("records").textContent).irvine;
    let sums=0, scenarios=0;
    for (const d of u.dates) {
      document.querySelector('input[name="date"][value="'+d.date+'"]').click();
      for (const method of ["once","repeated"]) {
        document.querySelector('input[name="count"][value="'+method+'"]').click();
        const result=$("u-result");
        const shown=result.querySelector(".big").textContent;
        const list=Array.from(result.querySelectorAll("dd")).map(el=>el.textContent);
        if(shown!==d["aligned_"+method+"_sum"].toLocaleString("en-US")+"sum of maxima" ||
          list.join("|")!==[d.requests,d.own,d.below,d.wl_sum].map(v=>v===null?"—":v.toLocaleString("en-US")).join("|"))
          throw Error("Snapshot "+d.date);
        sums++;
      }
    }
    for (let x=0;x<=54;x++) {
      $("newcomers").value=x;
      $("newcomers").dispatchEvent(new Event("input"));
      const count=cl=>$("open").querySelectorAll(cl).length;
      if (count("i")!==180 || count(".stable")!==54 || count(".reserve")!==90-x || count(".again")!==36+x ||
        $("reserve-result").querySelector(".big").textContent!==(36+x)+"continuing students") throw Error("Hold "+x);
      scenarios++;
    }
    return {sums,scenarios};
  });
  assert.deepEqual(irvine,{sums:8,scenarios:55});
  report.comparisons={clocks,...stages,...irvine};
}


async function run() {
  await mkdir(join(folder, "standalone"), {recursive:true});
  await copyFile(source, offline);
  const browser = await chromium.launch({headless:true, channel:process.env.WFLA_TEST_BROWSER || undefined});
  try {
    report.browser = browser.version();
    const page = await open(browser);
    await capture(page);
    await layout(page, process.argv[3]==="--quick" ? [320,390,1280] : widths);
    if (process.argv[3]!=="--quick") {
      await page.setViewportSize({width:1280,height:960});
      await practical(page,false);
      await everyChoice(page);
      const mobile=await open(browser,390,true);
      await practical(mobile,true);
      await mobile.context().close();
      for(const width of [320,1280]) {
        const tab=await open(browser,width);
        await keyboard(tab,width);
        await tab.context().close();
      }
    }
    await page.context().close();
    const bad = report.views.filter(v => v.body>v.width || v.overlap.length);
    assert.deepEqual(bad, []);
    assert.deepEqual(report.network, []);
    assert.deepEqual(report.errors, []);
    console.log(JSON.stringify({...report, views:report.views.length}));
  } finally {
    await writeFile(join(folder,"qa.json"), JSON.stringify(report,null,2));
    await browser.close();
  }
}
run().catch(err => {console.error(err); process.exitCode=1;});
