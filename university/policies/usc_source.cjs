// Capture public rendered FALL 2026 registrar tables only. No account or sign-in.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');

const SITE = 'https://classes.usc.edu';
const TERM = SITE + '/term/20263';
const CATALOGUE = TERM + '/catalogue';
const sleep = ms => new Promise(resolve=>setTimeout(resolve,ms));
const today = () => new Date().toISOString().slice(0,10);

async function navigate(page,url) {
  if (!url.startsWith(TERM+'/')) throw Error('Unapproved term');
  const response = await page.goto(url,{waitUntil:'domcontentloaded',timeout:55000});
  if(!response.ok()) throw Error('Public page returned HTTP ' + response.status());
  await page.getByText('Fall 2026 Courses',{exact:true}).first().waitFor({state:'visible',timeout:50000});
  if (!page.url().startsWith(TERM+'/')) throw Error('Check edition or host');
}

async function listing(page) {
  await navigate(page,CATALOGUE);
  await page.getByText('By Program',{exact:true}).first().click();
  const links=page.locator('a[href*="program/"]');
  await links.first().waitFor({state:'visible',timeout:45000});
  await sleep(1500);
  const items=await links.evaluateAll(nodes=>nodes.map(n=>({href:n.href, key:n.innerText.split('\n').pop().trim()})));
  const programs=items.map(({href,key})=>{
    const matched=href.match(/\/program\/([A-Z0-9_-]+)\/school\/([A-Z0-9_-]+)$/);
    if(!matched || !href.startsWith(TERM+'/') || matched[1]!==key) throw Error('Unexpected program key');
    return {program:key,school:matched[2],source:href};
  });
  if(programs.length<200 || new Set(programs.map(p=>p.source)).size!==programs.length) throw Error('Review program index');
  return {source:page.url(),retrieved:new Date().toISOString(),programs};
}

// Only whitelisted fields ever cross from the browser. The numerator is
// retained exclusively as a sufficiently large, program-page aggregate.
function extract(nodes) {
  const records=[];
  let numerator=0,denominator=0,observations=0,zeroLimits=0,capacityUnknown=0;
  const seen=new Set();
  for(const panel of nodes) {
    const heading = panel.querySelector('.item-description')?.innerText?.trim() || '';
    const prefix = heading.split(/\s+[-–]\s+/)[0].replace(/\s+/g,' ');
    const code = prefix.match(/^([A-Z0-9_-]+ \d+[A-Za-z0-9_-]*)(?: \(([A-Z0-9_-]+ \d+[A-Za-z0-9_-]*)\))?$/);
    if(!code) throw Error('Check displayed course code');
    const course = code[1];
    const rows=[];
    for(const n of panel.querySelectorAll('mat-row:not(.extra-details-row)')) {
      const cell = key => n.querySelector('.mat-column-'+key);
      const value = key => cell(key)?.innerText?.trim() || '';
      const id = value('section').match(/^\d{5}$/)?.[0];
      if(!id) throw Error('Check displayed section code');
      const component = value('type');
      const credit = value('units');
      const time = value('schedule').replace(/\s+/g,' ');
      const count = cell('registered')?.querySelector('div')?.innerText?.match(/^\s*(\d+)\s*\/\s*(\d+)\s*$/);
      const place = value('location');
      const dIcon = cell('section').querySelector('.d-clearance-icon');
      const clearance = !!(dIcon && dIcon.getClientRects().length && getComputedStyle(dIcon).visibility!=='hidden');
      const validType = /^[a-zA-Z/ .&()-]{1,45}$/.test(component);
      const validCredit = /^[\d. ,/-]{1,40}$/.test(credit);
      const validClock = /^(?:(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun|TBA|am|pm|[0-9:,. /()-])+)?$/i.test(time) && time.length<250;
      const capacity = count?Number(count[2]):null;
      if(!count) capacityUnknown++;
      if(capacity===0) zeroLimits++;
      if(count && !seen.has(id)) {
        numerator+=Number(count[1]);denominator+=capacity;observations++;
      }
      seen.add(id);
      rows.push({section:id,component:validType?component:null,units:validCredit?credit:null,
        schedule:validClock?time:null,limit:capacity,clearance_icon:clearance,
        place_display:place==='Sign In to View'?'sign_in':place?'other_not_saved':'empty'});
    }
    records.push({course,also_listed:code[2]||null,rows});
  }
  const eligible = observations>=10 && numerator>=10 && denominator>=10;
  return {records,zero_limits:zeroLimits,missing_limits:capacityUnknown,
    aggregate:eligible?{observations,numerator,denominator}:null};
}

async function readProgram(page, entry) {
  // Use each public catalogue link in turn. Navigating within this page
  // avoids downloading the entire application for each new program.
  const suffix='/program/'+entry.program+'/school/'+entry.school;
  await page.locator('a[href$="'+suffix+'"]').first().click({timeout:18000});
  await page.waitForURL(u=>[TERM+suffix,CATALOGUE+suffix].includes(u.href),{timeout:20000});
  const header = page.locator('.item-description').first();
  const empty = page.getByText('No Courses',{exact:true}).first();
  // Skeleton panels are visible well before courses have actually loaded.
  await header.or(empty).first().waitFor({state:'visible',timeout:35000});
  if(await empty.isVisible()) {
    await sleep(2500);
    if(await empty.isVisible() && !await header.isVisible()) {
      if(![TERM+suffix,CATALOGUE+suffix].includes(page.url()) || !/Fall 2026/.test(await page.title()))
        throw Error('Unverified term');
      return {...entry,displayed_url:page.url(),retrieved:new Date().toISOString(),notice:'No Courses'};
    }
  }
  await header.waitFor({state:'visible',timeout:15000});
  const panel = page.locator('mat-expansion-panel');
  const expand = page.getByText('Expand All',{exact:true}).first();
  if(await expand.isVisible()) {
    await expand.click({timeout:25000});
  } else if(await panel.count()===1) {
    const header = panel.first().locator('.mat-expansion-panel-header');
    if(await header.getAttribute('aria-expanded')!=='true') await header.click({timeout:15000});
  } else {
    throw Error('Check expansion controls');
  }
  await sleep(2200);
  const result=await panel.evaluateAll(extract);
  if(!result.records.length || !result.records.some(r=>r.rows.length)) throw Error('Check empty program');
  if(result.records.some(r=>!r.course.startsWith(entry.program+' '))) throw Error('Check program labels');
  return {...entry,displayed_url:page.url(),retrieved:new Date().toISOString(),...result};
}

async function run() {
  const [folder,...requested] = process.argv.slice(2);
  if(!folder || !requested.length) throw Error('Usage: node usc_source.cjs OUTPUT_DIR ENGL ECON ... | ALL');
  fs.mkdirSync(folder,{recursive:true});
  const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});
  try {
    const page=await browser.newPage();
    const robots=await page.request.get(SITE+'/robots.txt',{timeout:20000});
    if(robots.status()!==404) throw Error('Robots file changed. Check site policies before recapture.');
    const dest=path.join(folder,'index.json');
    const write=(file,data)=>fs.writeFileSync(file,JSON.stringify(data)+'\n',{flag:'wx'});
    const publicIndex=await listing(page);
    if(!fs.existsSync(dest)) write(dest,publicIndex);
    const index=JSON.parse(fs.readFileSync(dest,'utf8'));
    if(!index.source.startsWith(CATALOGUE) || !index.retrieved.startsWith(today())) throw Error('Use a new dated output folder');
    const urls=set=>set.programs.map(p=>p.source).sort().join('\n');
    if(urls(index)!==urls(publicIndex)) throw Error('Program list changed. Review before resuming.');
    const reviews=path.join(folder,'reviews');
    fs.mkdirSync(reviews,{recursive:true});
    const all=requested.includes('ALL');
    const queue=index.programs.filter(p=>all || requested.includes(p.program));
    const order=p=>requested.includes(p.program)?requested.indexOf(p.program):requested.length;
    queue.sort((a,b)=>order(a)-order(b));
    let failures=0;
    for(const entry of queue) {
      const {program,school,source}=entry;
      if(!/^[A-Z0-9_-]+$/.test(program)||!/^[A-Z0-9_-]+$/.test(school)||
         source!==TERM+'/program/'+program+'/school/'+school) throw Error('Check index entries');
      const file=path.join(folder,school+'_'+program+'.json');
      const review=path.join(reviews,school+'_'+program+'.json');
      if(fs.existsSync(file) || fs.existsSync(review)) continue;
      if(!index.retrieved.startsWith(today())) throw Error('Review new day');
      await sleep(5000);
      try {
        const facts=await readProgram(page,entry);
        if(facts.notice) {
          write(review,facts);
          console.log(school,program,facts.notice);
        } else {
          write(file,facts);
          console.log(school,program,facts.records.length,facts.records.reduce((n,r)=>n+r.rows.length,0));
        }
        failures=0;
      } catch(e) {
        const message=e.message.split('\n')[0].slice(0,99);
        console.log('Review',school,program,message);
        fs.appendFileSync(path.join(reviews,'attempts.jsonl'),JSON.stringify({...entry,
          retrieved:new Date().toISOString(),outcome:e.name==='TimeoutError'?'timeout':'unverified'})+'\n');
        if(++failures>=3 || /HTTP (401|403|429)|host/.test(message)) throw Error('Stopped for review');
      }
      if(page.url()!==publicIndex.source) await page.goBack({waitUntil:'domcontentloaded',timeout:20000});
      await page.locator('a[href*="program/"]').first().waitFor({state:'visible',timeout:25000});
    }
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e.message.split('\n')[0].slice(0,120));process.exitCode=1;});
