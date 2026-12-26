// Use the public course search UI only. Requires Playwright; no login, private data,
// external API key, interception, hidden endpoints or text/instructor exports.
'use strict';
const fs = require("node:fs");
const path = require("node:path");
const { chromium } = require("playwright");
const host = "https://courses.jhu.edu/";
const term = "Fall 2026";
const levels = {lower:"Lower Level Undergraduate",upper:"Upper Level Undergraduate"};

function projection(rows, level) {
  return rows.map(tr => {
    const line = tr.previousElementSibling;
    const cells = [...line.children];
    const shownTerm=cells[1]?.innerText.trim();
    if (cells.length !== 7 || !/^(?:PY Fall 2026|Fall 2026(?: Full Session| Session (?:I|II|III|IV))?)$/.test(shownTerm)) throw Error("Term or column changed");
    const key = cells[0].innerText.trim().split("\n").at(-1).match(/^([A-Z]{2,4}\.\d{3}\.[A-Z0-9]{3,5})\s*\(([A-Z0-9]{1,5})\)$/);
    if (!key) throw Error("Review course number or section");
    const info = tr.querySelector(".detail-border-green")?.innerText.split("\n").map(t=>t.trim()).filter(Boolean) || [];
    const flags = tr.querySelector(".detail-border-red")?.innerText || "";
    const school = tr.querySelector(".detail-border-blue")?.innerText.split("\n")[0].trim() || "";
    const head = school.match(/^([A-Za-z ,&.'-]{3,95})\s*>\s*([A-Z]{2,4} [A-Za-z0-9 ,:/.&()'’-]{2,460})$/);
    const field = name => {const i=info.indexOf(name);return i===-1 ? "" : info[i+1]||"";};
    if (!info.includes(level)) throw Error("Check explicit level");
    const schedule = [];
    let at = info.indexOf("Schedule");
    if (at>=0) {
      for (const raw of info.slice(at+1)) {
        if (/^(Level|Areas?|Classroom|Instruction Method|Enrollment Limit|Location|Fees?|Campus|Prerequisites?)$/.test(raw)) break;
        const parts = raw.split(/\s*\|\s*/);
        const dates = parts[0].match(/^(\d\d-\d\d-\d{4}) to (\d\d-\d\d-\d{4})$/);
        const time = parts[1]?.match(/^([MTWFhSaun]+)\s+(\d{1,2}:\d{2} [AP]M)\s*-\s*(\d{1,2}:\d{2} [AP]M)$/);
        const label = parts[2]?.match(/^(?:Lecture|Laboratory|Lab|Independent Study|Independent Work|Seminar|Discussion|Discussion Section|Recitation|Research|Practicum|Tutorial|Internship|Studio|Workshop|Clinical|Online|Other|Field ?Work|Conference|Individual Instruction|Lecture\/Lab|Class|TBA)$/i);
        if (!dates) continue;
        schedule.push({first:dates[1],last:dates[2],days:time?.[1]||null,
          start:time?.[2]||null,end:time?.[3]||null,component:label?.[0]||null,
          tba:/\bTBA\b/i.test(parts[1]||""), extra:parts.length>3});
      }
    }
    const componentHint = /(?:must|also|required).{0,50}(?:enroll|register|co-register|take).{0,55}(?:lab|discussion|recitation|section|lecture)/i.test(flags);
    const cap = field("Enrollment Limit").match(/^(\d{1,5}) students?$/i);
    const method = field("Instruction Method");
    const credit = cells[5].innerText.trim();
    const location = cells[2].innerText.trim();
    const status = cells[6].innerText.trim();
    const named = {};
    for (const [label,re] of Object.entries({
      notes:/^Special Notes$/m, restricted:/^Course Restrictions$/m,
      prerequisites:/^Pre-?requisites?/im, corequisites:/^Co-?requisites?/im,
      reserved:/\breserv(?:ed|ation|e)\b/i, consent:/permission|consent|approval/i,
      crosslist:/cross[- ]?list/i, linked_hint:/linked|co-?register/i,
      exclusions:/may not|not available to/i
    })) if (re.test(flags)) named[label]=true;
    if (componentHint) named.component_hint=true;
    return {course:key[1],section:key[2],...(shownTerm==="Fall 2026"?{}:{subterm:shownTerm}),
      school:head?.[1].trim()||(school==="Carey Business School"?school:null),
      departments:head?.[2].trim().split(/,\s*(?=[A-Z]{2,4} )/)||[],
      location:/^[A-Za-z0-9.,/& '()-]{1,90}$/.test(location)?location:null,
      method:/^(?:In-person|In Person|Online|Hybrid|Blended|Remote|Distance|Off-Campus|Asynchronous|Synchronous|Online - Asynchronous|Online - Synchronous|Online - Hybrid)$/i.test(method)?method:null,
      credits:/^\d{1,3}(?:\.\d+)?(?:\s*-\s*\d{1,3}(?:\.\d+)?)?$/.test(credit)?credit:null,
      limit:cap?Number(cap[1]):null,status:/^(?:Open|Waitlist|Waitlisted|Closed|Canceled|Cancelled)$/i.test(status)?status:null,
      schedule, flags:Object.keys(named), display_schedule:at>=0,
      heading_clocks:(cells[3].innerText.match(/\d{1,2}:\d\d\s*[AP]M/gi)?.length || 0)/2};
  });
}

function publicURL(level,page) {
  const u = new URL(host);
  if (page>1) u.searchParams.set("page",String(page));
  u.searchParams.set("levels",level);
  u.searchParams.set("terms",term);
  return u.href;
}

async function capture() {
  const [out,...keys] = process.argv.slice(2);
  const prior = keys[0]==="--review" ? keys.splice(0,2)[1] : null;
  if (prior && path.resolve(prior)===path.resolve(out)) throw Error("Use separate review directory");
  if (!out || !keys.length || keys.some(k=>!Object.hasOwn(levels,k))) throw Error("Usage: OUTPUT_DIR lower upper");
  fs.mkdirSync(out,{recursive:true});
  const b = await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});
  try {
    const p = await b.newPage();
    const robots=await p.request.get(host+"robots.txt",{timeout:20000,maxRedirects:0});
    if (robots.status()!==404) throw Error("Review public access rules");
    let denied=false;
    p.on("response",r=>{if ([401,403,429].includes(r.status())) denied=true;});
    for (const key of keys) {
      const level=levels[key];
      let total=0;
      for(let number=1;number===1||(number-1)*30<total;number++) {
        const file=path.join(out,key+"-"+String(number).padStart(3,"0")+".json");
        const source=publicURL(level,number);
        if(fs.existsSync(file)){
          const saved=JSON.parse(fs.readFileSync(file,"utf8"));
          if(saved.source!==source || saved.level!==level || !Number.isInteger(saved.total) ||
             total && saved.total!==total) throw Error("Wrong cache");
          total=saved.total;
          continue;
        }
        let previous;
        if(prior) {
          const previousFile=path.join(prior,path.basename(file));
          previous=JSON.parse(fs.readFileSync(previousFile,"utf8"));
          if(previous.source!==source || previous.level!==level || !Number.isInteger(previous.total) ||
             total && previous.total!==total) throw Error("Wrong prior page");
          total=previous.total;
          // Revisit incomplete labels only. PY Fall uses a clock-only
          // schedule format, so its component labels remain unavailable.
          if (!previous.rows.some(r=>!r.method || !r.school ||
              (r.subterm!=="PY Fall 2026" && r.schedule.some(t=>!t.component && t.days)))) {
            fs.copyFileSync(previousFile,file,fs.constants.COPYFILE_EXCL);
            continue;
          }
        }
        if (denied) throw Error("Check permission");
        if (!p.url().startsWith(host+"?") || p.url()!==publicURL(level,number-1) || number===1) {
          await p.waitForTimeout(6500);
          const res=await p.goto(source,{waitUntil:"domcontentloaded",timeout:39000});
          if(!res.ok()) throw Error("Review document status "+res.status());
        } else {
          await p.waitForTimeout(6500);
          await p.getByRole("button",{name:"Next Page",exact:true}).first().click({timeout:12000});
        }
        await p.waitForFunction(n=>new RegExp("(?:^|\\n)"+n+"-\\d+ of [\\d,]+ results\\b").test(document.body.innerText),(number-1)*30+1,{timeout:26000});
        await p.waitForTimeout(1400);
        if(denied || p.url()!==source) throw Error("Review displayed page");
        const body=await p.locator("body").innerText();
        const result=body.match(/\b(\d+)-(\d+) of ([\d,]+) results\b/);
        if(!result || (total && total!==Number(result[3].replaceAll(",","")))) throw Error("Check pagination");
        total=Number(result[3].replaceAll(",",""));
        const first=Number(result[1]), last=Number(result[2]);
        if(total<1 || total>5000 || first!==(number-1)*30+1 || last!==Math.min(total,number*30)) throw Error("Review row range");
        if (await p.getByRole("button",{name:"Expand all",exact:true}).count()) {
          await p.getByRole("button",{name:"Expand all",exact:true}).click({timeout:9000});
          await p.waitForTimeout(850);
        }
        const desc=p.locator("tr.table-row-description:visible");
        if (await desc.count()!==last-first+1) throw Error("Incomplete detail panels");
        const rows=await desc.evaluateAll(projection,level);
        if(denied) throw Error("Review access before saving");
        if(previous) {
          if(previous.rows.length!==rows.length) throw Error("Changed row count");
          for (let i=0;i<rows.length;i++) {
            const old=previous.rows[i], view=JSON.parse(JSON.stringify(rows[i]));
            if(!old.method) view.method=null;
            if(!old.school) {view.school=null; view.departments=[];}
            view.schedule.forEach((v,j)=>{if(!old.schedule[j]?.component) v.component=null;});
            if(JSON.stringify(view)!==JSON.stringify(old)) throw Error("Timing or identities changed");
          }
        }
        const snapshot={term,level,source,number,total,first,last,retrieved:new Date().toISOString(),rows};
        fs.writeFileSync(file,JSON.stringify(snapshot)+"\n",{flag:"wx"});
        console.log(key,number,last,total,rows.filter(r=>r.limit!==null).length,
                    rows.filter(r=>r.schedule.length).length,rows.filter(r=>r.school).length);
      }
    }
  }finally{await b.close();}
}
capture().catch(e=>{console.error(e.message.split("\n")[0].slice(0,100));process.exitCode=1;});
