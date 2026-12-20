// Cross-check the public term selector after it has refreshed for Fall Semester 2026.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {chromium} = require('playwright');

async function run() {
  const folder=process.argv[2];
  if(!folder) throw Error('Usage: node rice_menu.cjs <redacted-slot-cache>');
  const index=JSON.parse(fs.readFileSync(path.join(folder,'index.json'),'utf8'));
  const url='https://courses.rice.edu/courses/!SWKSCAT.cat';
  if(index.source.url!==url) throw Error('Unexpected public index');
  const options=process.env.CHROME_PATH ? {executablePath:process.env.CHROME_PATH} : {};
  const browser=await chromium.launch({headless:true,...options});
  try {
    const p=await browser.newPage();
    const response=await p.goto(url,{waitUntil:'networkidle',timeout:30000});
    if(!response.ok()) throw Error('Index unavailable');
    const subjectCodes=async()=>p.locator('select[name=p_subj_cd] option').evaluateAll(nodes=>
      nodes.map(o=>o.value).filter(Boolean));
    const before=await subjectCodes();
    if(JSON.stringify(before)!==JSON.stringify(index.facts)) throw Error('Refresh the public search index');
    await p.selectOption('select[name=p_term]','202710');
    await p.waitForLoadState('networkidle');
    await p.waitForTimeout(2500);
    const term=await p.locator('select[name=p_term] option:checked').innerText();
    const codes=await subjectCodes();
    if(term.trim()!=='Fall Semester 2026' || !codes.length ||
       codes.some(v=>!/^[A-Z0-9]+$/.test(v))) throw Error('Unrecognized listing');
    const available=index.facts.filter(s=>
      JSON.parse(fs.readFileSync(path.join(folder,s+'.json'),'utf8')).facts.length);
    if(JSON.stringify(codes)!==JSON.stringify(available)) throw Error('Reconcile the term menu against all subjects');
    const firstResponse=createHash('sha256').update(await response.body()).digest('hex');
    const source={url,term:'202710',retrieved:new Date().toISOString(),initial_sha256:firstResponse,
                  field:'p_subj_cd after p_term selection',codes};
    fs.writeFileSync(path.join(folder,'menu.json'),JSON.stringify(source),{flag:'wx'});
    console.log('initial',before.length,'term',codes.length);
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
