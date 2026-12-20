// Optional, public Rice FA26 section detail collector. No login or raw page files.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {chromium} = require('playwright');
const endpoint='https://courses.rice.edu/courses/!SWKSCAT.cat?p_action=COURSE&p_term=202710&p_crn=';
const sleep=ms=>new Promise(done=>setTimeout(done,ms));

function publicFields(ref) {
  const cleaned=s=>s.replace(/\s+/g,' ').trim();
  const text=x=>x ? cleaned(x.textContent) : '';
  const labels=new Map(Array.from(document.querySelectorAll('b'),b=>[text(b),b.parentElement]));
  const get=k=>text(labels.get(k)).replace(k,'').trim();
  const number=k=>{
    const match=get(k).match(/^(\d+)(?: \(permission required\)(?: [A-Za-z ]+ Permission Required)?)?$/i);
    return match ? Number(match[1]) : null;
  };
  const title=Array.from(document.querySelectorAll('h2')).map(text)
    .find(v=>v.includes('(CRN: '+ref+')'));
  if(!title || !Array.from(document.querySelectorAll('h2')).map(text)
      .includes('Course Schedule - Fall Semester 2026')) return null;
  const meetings=[];
  if(labels.has('Meeting:')) meetings.push(get('Meeting:'));
  let el=labels.get('Meetings:')?.nextElementSibling;
  while(el && el.tagName==='DIV' && !el.querySelector('b')) {
    meetings.push(text(el)); el=el.nextElementSibling;
  }
  const crossHead=document.querySelector('.crosslisted-courses-heading');
  const refs=head=>[...new Set(Array.from(head?.nextElementSibling?.querySelectorAll('a[href]')||[])
    .map(a=>new URL(a.href).searchParams.get('p_crn')).filter(v=>/^\d{5}$/.test(v)&&v!==ref))].sort();
  const restrictions=labels.get('Restrictions:');
  let t=restrictions?.nextElementSibling;
  const conditions=[get('Restrictions:')], levels=[];
  while(t && !t.querySelector('b') && t.tagName==='DIV') {
    conditions.push(text(t));
    for(const label of t.querySelectorAll('div')) {
      if(!/^Must be enrolled in one of the following Level\(s\):$/i.test(text(label))) continue;
      for(let a=label.nextElementSibling;a;a=a.nextElementSibling) {
        const level=text(a);
        if(!/^(?:Undergraduate Professional|Visiting Undergraduate|Visiting Graduate|Professional|Undergraduate|Graduate|Doctoral|Masters)$/.test(level)) break;
        if(!levels.includes(level)) levels.push(level);
      }
    }
    t=t.nextElementSibling;
  }
  const raw=conditions.join(' ').trim();
  const flags=[];
  if(/permission required/i.test(get('Section Max Enrollment:'))) flags.push('permission_required');
  if(raw) flags.push('restrictions');
  if(/major/i.test(raw)) flags.push('major');
  if(/class(?:ification)?\b/i.test(raw)) flags.push('classification');
  if(/permission|approval/i.test(raw)) flags.push('permission');
  if(Array.from(labels.keys()).some(x=>/pre-?req/i.test(x))) flags.push('prerequisite');
  if(Array.from(labels.keys()).some(x=>/co-?req/i.test(x))) flags.push('corequisite');
  return {
    ref, code:title.split(' (CRN:')[0], meetings,
    section_max:number('Section Max Enrollment:'),
    group_max:number('Total Cross-list Max Enrollment:'),
    cross_list:refs(crossHead), other_sections:refs(document.querySelector('.additional-sections-heading')),
    level_list:levels, flags, type:get('Course Type:'), mode:get('Method of Instruction:'),
    as_of:get('Enrollment data as of:'), enrolled:number('Section Enrolled:')
  };
}

async function run(){
  const [cache,...subjects]=process.argv.slice(2);
  const linked=subjects[0]==='--linked';
  if(linked) subjects.shift();
  if(!cache || !subjects.length || subjects.some(s=>!/^[A-Z0-9]+$/.test(s)))
    throw Error('Usage: node rice_sections.cjs <redacted-slot-cache> CMOR ECON COMP');
  const dir=path.join(cache,'verified');
  fs.mkdirSync(dir,{recursive:true});
  const options=process.env.CHROME_PATH ? {executablePath:process.env.CHROME_PATH} : {};
  const browser=await chromium.launch({headless:true,...options});
  const page=await browser.newPage();
  try {
    for(const subject of subjects){
      const source=JSON.parse(fs.readFileSync(path.join(cache,subject+'.json'),'utf8'));
      let candidates=source.facts.filter(x=>x.slots.some(s=>/\d+:\d\d[AP]M/.test(s)));
      if(linked){
        const ids=new Set(candidates.flatMap(x=>JSON.parse(
          fs.readFileSync(path.join(dir,x.ref+'.json'),'utf8')).facts.cross_list));
        const menu=JSON.parse(fs.readFileSync(path.join(cache,'menu.json'),'utf8'));
        candidates=menu.codes.flatMap(s=>{
          if(!/^[A-Z0-9]+$/.test(s)) throw Error('Unexpected subject code');
          return JSON.parse(fs.readFileSync(path.join(cache,s+'.json'),'utf8')).facts;
        }).filter(x=>ids.has(x.ref));
      }
      const total={calls:0,numerator:0,denominator:0};
      let failed=0, cached=0;
      for(const [j,item] of candidates.entries()) {
        const ref=item.ref;
        if(!/^\d{5}$/.test(ref)) throw Error('Invalid section code');
        const file=path.join(dir,ref+'.json');
        if(fs.existsSync(file)){cached++;continue;}
        await sleep(1500);
        const url=endpoint+ref;
        let ok=false;
        for(let attempt=0;attempt<2;attempt++){
          try{
            if(attempt) await sleep(6500);
            const response=await page.goto(url,{waitUntil:'networkidle',timeout:30000});
            if([401,403,429].includes(response.status())) throw Error('STOP: request declined');
            if(!response.ok()) throw Error('HTTP error');
            const data=await page.evaluate(publicFields,ref);
            if(!data || data.code!==item.code) throw Error('Record mismatch');
            if(data.group_max!==null && !data.cross_list.length) throw Error('Check cross-list details');
            const {enrolled,...facts}=data;
            if(!facts.meetings.length || facts.meetings.some(x=>!/^[\dA-Z :()./-]+$/.test(x)) ||
               !/^[A-Za-z (),/&.-]*$/.test(facts.type+facts.mode) ||
               !/^[\dA-Z :/-]*$/.test(facts.as_of)) throw Error('Review details before export');
            if(enrolled!==null && facts.section_max!==null){
              total.calls++;
              total.numerator+=enrolled;
              total.denominator+=facts.section_max;
            }
            const source={url,retrieved:new Date().toISOString(),
                          sha256:createHash('sha256').update(await response.body()).digest('hex')};
            fs.writeFileSync(file,JSON.stringify({source,facts}),{flag:'wx'});
            console.log(subject,j+1,candidates.length,ref,facts.cross_list.length);
            ok=true;break;
          }catch(err) {
            if(err.message.startsWith('STOP:')) throw err;
            if(attempt) console.log('Missing',subject,ref,err.message.split('\n')[0].slice(0,80));
          }
        }
        if(!ok && ++failed>=4) throw Error('Review missing sections before continuing');
      }
      // No per-section enrollment counts are written, even in local cache.
      if(!linked && !cached && !failed && total.calls===candidates.length && total.calls>=10 && total.numerator>=10)
        fs.writeFileSync(path.join(dir,subject+'-total.json'),JSON.stringify(total),{flag:'wx'});
    }
  } finally {await browser.close();}
}
run().catch(error=>{console.error(error.message);process.exitCode=1;});
