// Observe the same View More panels available on USC's public schedule.
// No credentials, hidden endpoints, network interception, enrollment numerators or instructor data.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');
const site = 'https://classes.usc.edu';
const term = site + '/term/20263/catalogue/program/';
const courses = {
  CSCI: ['ENGV', '170', '201', '270', '102', '103', '104'],
  ENGR: ['ENGV', '102'],
  MATH: ['DRNS', '125'],
  EE: ['ENGV', '109'],
  WRIT: ['DRNS', '150', '340'],
};
// Separate dated cohorts. Repeated requests across the three lists reuse
// a single program visit and a section can be captured at most once.
const cohorts = {
  pressure: {ISE:['ENGV','315','370','382'], MATH:['DRNS','226','229']},
  biomedical: {BISC:['DRNS','320'], HBIO:['DRNS','301'], EE:['ENGV','348','354'], BME:['ENGV','413','445A']},
  extras: {PHYS:['DRNS','152'], EE:['ENGV','457','460','451'], CSCI:['ENGV','467']},
};

function selectedCourses(requested) {
  const plan = {};
  for (const key of requested) {
    if (!Object.hasOwn(courses,key) && !Object.hasOwn(cohorts,key)) throw Error('Review program or batch');
    const items = Object.hasOwn(courses,key) ? {[key]:courses[key]} : cohorts[key];
    for (const [program,[school,...numbers]] of Object.entries(items)) {
      const [prior,...old] = plan[program] || [school];
      if (prior!==school) throw Error('Review program identity');
      plan[program] = [school,...new Set([...old,...numbers])];
    }
  }
  return plan;
}

function datesOnly(dialog) {
  const title = dialog.querySelector('.subtitle')?.innerText || '';
  const code = title.match(/^Session (\d{3})\b/)?.[1];
  if (!code) throw Error('Unverified session label');
  const dates = {};
  const roles = {
    first: /Classes Begin/i,
    last: /Classes End/i,
    register_by: /Last Day to Register or Add Classes/i,
    change_to_pnp: /Last Day to Change to Pass\/No Pass/i,
    withdraw_unmarked: /Last Day to Drop without a ["“]W["”] on Transcript/i,
    drop_with_w: /Last Day to Drop with a ["“]W["”]/i,
    break: /Session Break/i,
    finals: /\bFinals\b/i,
  };
  const lines = [...dialog.querySelectorAll('.important-dates-table .row')];
  for (const line of lines) {
    const visible = line.innerText.trim();
    const matches = visible.split('\n')[0].match(/[A-Z][a-z]{2} \d{1,2}, (?:2026|2027)/g);
    if (!matches) throw Error('Unknown calendar format');
    const days = matches.map(d=>new Date(d+' UTC').toISOString().slice(0,10));
    for (const [key, re] of Object.entries(roles)) if (re.test(visible)) {
      if (key==='break' || key==='finals') {
        if (days.length!==2) throw Error('Review calendar window');
        dates[key+'_first']=days[0];
        dates[key+'_last']=days[1];
      } else {
        dates[key]=days[0];
      }
    }
  }
  if (!dates.first || !dates.last) throw Error('Review public dates');
  const syl = dialog.querySelector('.syllabus-link-container');
  const syllabus = syl?.querySelector('a[href]')?.href || '';
  const allowed = /^https:\/\/[A-Za-z0-9.-]*\.usc\.edu\/(?:[A-Za-z0-9_.-]+\/)*20263\/\d{5}\.pdf$/;
  const status = /data fetch error/i.test(syl?.innerText||'')?'fetch_error':syllabus?'link_shown':'not_observed';
  return {session:code,dates,calendar_rows:lines.length,syllabus_status:status,
          syllabus_pdf:allowed.test(syllabus)?syllabus:null};
}

async function capture() {
  const [out,...requested] = process.argv.slice(2);
  if (!out || !requested.length) {
    throw Error('Usage: node usc_detail_source.cjs OUTPUT_DIR CSCI ENGR MATH EE WRIT pressure biomedical extras');
  }
  const plan=selectedCourses(requested);
  fs.mkdirSync(out,{recursive:true});
  const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});
  try {
    const page=await browser.newPage();
    const robots=await page.request.get(site+'/robots.txt',{timeout:25000});
    if(robots.status()!==404) throw Error('Review site policy before proceeding');
    for (const [program,[school,...numbers]] of Object.entries(plan)) {
      const snapshot=JSON.parse(fs.readFileSync(path.join(__dirname,'usc-fall',school+'_'+program+'.json'),'utf8'));
      const source=term+program+'/school/'+school;
      const expected=numbers.map(number=>snapshot.records.find(c=>c.course===program+' '+number));
      if (expected.some(c=>!c)) throw Error('Unknown course');
      const output=sid=>path.join(out,sid+'.json');
      if (expected.every(c=>c.rows.every(r=>fs.existsSync(output(r.section))))) continue;
      await page.waitForTimeout(5000);
      const response=await page.goto(source,{waitUntil:'domcontentloaded',timeout:70000});
      if(!response.ok()) throw Error('Check status '+response.status());
      await page.locator('.item-description').first().waitFor({state:'visible',timeout:40000});
      if (!page.url().startsWith(source) || !/Fall 2026/.test(await page.title())) throw Error('Check edition');
      for (const record of expected) {
        if (record.rows.every(r=>fs.existsSync(output(r.section)))) continue;
        const title=page.locator('.item-description',{hasText:new RegExp('^'+record.course+'\\s+[-–]')});
        const panel=page.locator('mat-expansion-panel').filter({has:title});
        if(await panel.count()!==1) throw Error('Review course labels');
        const header=panel.locator('.mat-expansion-panel-header');
        if(await header.getAttribute('aria-expanded')!=='true') await header.click({timeout:13000});
        await page.waitForTimeout(3000);
        const rows=panel.locator('mat-row:not(.extra-details-row)');
        const ordered=await rows.evaluateAll(rows=>rows.map(r=>r.querySelector('.mat-column-section').innerText.trim()));
        if (JSON.stringify(ordered)!==JSON.stringify(record.rows.map(r=>r.section))) throw Error('Section order changed');
        const related=await panel.evaluate(el=>[...el.querySelectorAll('a[href*="/course/"]')]
          .filter(a=>a.getClientRects().length).map(a=>a.innerText.trim()).filter(v=>/^[A-Z]+ ?\d+[a-zA-Z]*$/.test(v)));
        for (let i=0;i<record.rows.length;i++) {
          const {section}=record.rows[i], file=output(section);
          if(fs.existsSync(file)) continue;
          await page.waitForTimeout(5000);
          const link=rows.nth(i).locator('.view-more-link');
          await link.click({timeout:15000});
          const dialog=page.locator(".cdk-overlay-pane").filter({has:page.locator('.important-dates-table')});
          await dialog.locator(".important-dates-table .row").first().waitFor({state:'visible',timeout:22000});
          await page.waitForTimeout(550);
          const evidence=await dialog.evaluate(datesOnly);
          const captured={course:record.course,section,program,school,row:i+1,source,related,
                          retrieved:new Date().toISOString(),...evidence};
          fs.writeFileSync(file,JSON.stringify(captured)+'\n',{flag:'wx'});
          console.log(program,record.course.split(' ')[1],section,evidence.session,evidence.syllabus_status);
          await page.keyboard.press('Escape');
          if (await dialog.count()) {
            try { await dialog.waitFor({state:'hidden',timeout:1500}); }
            catch { await dialog.locator('.sticky-header button').first().click({timeout:7000}); }
          }
          await dialog.waitFor({state:'hidden',timeout:12000});
        }
      }
    }
  } finally {await browser.close();}
}
capture().catch(e=>{console.error(e.message.split('\n')[0].slice(0,105));process.exitCode=1;});
