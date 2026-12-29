// Execute in the Artifact Tool workspace. Input is generated from the checked registrar and staff tables.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [source,dir]=process.argv.slice(2);
assert(source && dir && process.argv.length===4,"Supply an input JSON file and a new output directory");
const d=JSON.parse(await fs.readFile(source,"utf8"));
assert.deepEqual([d.years.length,d.programs.length,d.entries.length,d.faculty.length,d.sources.length],
                 [10,908,554,9,44]);
const book=Workbook.create();
const reg=book.worksheets.add("Enrollment");
const majors=book.worksheets.add("Programs");
const totals=book.worksheets.add("Major counts");
const staff=book.worksheets.add("Faculty");
const units=book.worksheets.add("Affiliations");
const iso=book.worksheets.add("Composition");
const policy=book.worksheets.add("Calendar");
const library=book.worksheets.add("Sources");
const guide=book.worksheets.add("Notes");
const ink="#123E42", green="#11674F", line="#D5E3DC", tone="#E5F0EA", gray="#4A6265";
const clay="#92401D", paper="#FBFAF5", link="#175B9A";
const body={name:"Arial",size:10,color:ink};
const strong={...body,bold:true};
const col=index=>String.fromCharCode(64+index);

function frame(s,size,title,summary,rights){
  const last=col(size);
  s.showGridLines=false;
  for (const [i,t,h,bg,fg,sz] of [
    [1,title,46,ink,"#FFFFFF",17],
    [2,summary,32,tone,ink,11],
    [3,rights,29,paper,gray,10]
  ]) {
    const area=s.getRange("A"+i+":"+last+i);
    area.format.fill=bg;
    area.format.font={name:"Arial",bold:i<3,color:fg,size:sz};
    area.format.rowHeightPx=h;
    area.format.verticalAlignment="center";
    area.format.horizontalAlignment="left";
    s.getRange("A"+i).values=[["  "+t]];
  }
}

function table(s,name,header,rows,widths,fixed,height=28) {
  assert.equal(widths.length,header.length);
  assert(rows.every(r=>r.length===header.length));
  const end=rows.length+4;
  const ref="A4:"+col(header.length)+end;
  const bodyRange=s.getRange(ref);
  bodyRange.values=[header,...rows];
  const t=s.tables.add(ref,true,name);
  t.showFilterButton=true;
  t.style="TableStyleLight1";
  s.freezePanes.freezeRows(4);
  s.freezePanes.freezeColumns(fixed);
  bodyRange.format.font=body;
  bodyRange.format.wrapText=true;
  bodyRange.format.verticalAlignment="center";
  const head=s.getRange("A4:"+col(header.length)+4);
  head.format.fill=ink;
  head.format.font={...strong,color:"#FFFFFF"};
  head.format.horizontalAlignment="center";
  head.format.rowHeightPx=46;
  head.format.borders={insideVertical:{style:"thin",color:"#D0DED7"}};
  widths.forEach((w,i)=>{s.getRangeByIndexes(3,i,1,1).format.columnWidthPx=w+14;});
  const zone=s.getRange("A5:"+col(header.length)+end);
  zone.format.rowHeightPx=height;
  zone.format.fill="#FFFFFF";
  for(let i=1;i<rows.length;i+=2){
    s.getRangeByIndexes(i+4,0,1,header.length).format.fill="#F0F5F1";
  }
  s.getRange("A5:A"+end).format.font=strong;
  if(typeof rows[0][0]==="number")s.getRange("A5:A"+end).format.horizontalAlignment="center";
  return end;
}

function formulas(s,range,rows,fn){
  const r=s.getRange(range);
  r.formulas=rows.map((v,i)=>fn(i+5,v));
  r.format.font={...strong,color:green};
  r.format.fill=tone;
  r.setNumberFormat("#,##0;[Red](#,##0);0");
}


const grouped = '#,##0;[Red](#,##0);0';
const amount=(s,range)=>s.getRange(range).setNumberFormat(grouped);
const keys=(s,range)=>{
  s.getRange(range).format.font={...strong,color:link};
  if(s!==library)s.getRange(range).format.horizontalAlignment="center";
};
const light=(s,range)=>{
  const q=s.getRange(range);
  q.format.fill="#FFF1DF";q.format.font={...strong,color:clay};
};
const refCol=(tab,c,last)=>"'" + tab.name+"'!$"+c+"$5:$"+c+"$"+last;
frame(majors,15,"02    MIT  /  Program enrollment by standing",
      "A primary program and a second major are separate records. Only one copy of a shared program enters a total.",
      "Source rows count from one, including headings and spacers. Year 5 is only available for primary enrollment.");
const pe=table(majors,"ProgramRecords",["Fall","Record type","Code","Program","School","Reported total",
  "Year 2","Year 3","Year 4","Year 5","Source","Table row","Also listed by","Other row","Blank years¹"],
  d.programs,[88,122,115,380,285,99,83,83,83,83,107,93,285,93,112],3,52);
amount(majors,"F5:J"+pe); keys(majors,"K5:K"+pe);
majors.getRange("L5:L"+pe).format.horizontalAlignment="center";
majors.getRange("N5:N"+pe).format.horizontalAlignment="center";

frame(totals,5,"03    MIT  /  Separate major counts",
      "The Registrar also counts program entries by code. Labels may split or combine.",
      "Use the annual comparisons on Enrollment. A blank cell is an unreported count.");
const me=table(totals,"MajorEntries",["Fall","Program code","Primary entries","Second major entries","Source"],
  d.entries,[103,210,173,196,158],2);
amount(totals,"C5:D"+me);
d.entries.forEach((r,i)=>{for(const j of [2,3]) if(r[j]!==null&&!Number.isInteger(r[j]))
  totals.getRange(col(j+1)+(i+5)).setNumberFormat("#,##0.00");});
keys(totals,"E5:E"+me);

frame(reg,23,"01    MIT  /  Undergraduate enrollment, 2017–2026",
      "Count people once. A second major adds a record. Undeclared sophomores are already in Year 2.",
      "Select a blue key for the source. Green columns at right show differences. Blanks mean the source does not give a value.");
const re=table(reg,"EnrollmentHistory",
  ["Fall","Undergrads","Graduates","All students","Second majors","Entries incl. second",
   "Year 1","Year 2","Year 3","Year 4","Year 5","Special UG","Undeclared in year 2","Standing","Second","Counts",
   "Years less UG","Levels less all","UG + second less entries","Programs less declared","Programs less second","Counts less declared","Counts less second"],
  d.years.map(r=>[...r,...Array(7).fill(null)]),
  [91,124,122,125,114,126,91,91,91,91,91,111,138,103,99,101,103,104,128,139,128,132,126],1,34);
amount(reg,"B5:M"+re);keys(reg,"N5:P"+re);
reg.getRange("B5:B"+re).format.font=strong;
const programSum=(c,i)=>"SUMIF("+refCol(majors,"K",pe)+",$"+c+i+","+refCol(majors,"F",pe)+")";
const majorSum=(c,i)=>"SUMIF("+refCol(totals,"A",me)+",$A"+i+","+refCol(totals,c,me)+")";
formulas(reg,"Q5:W"+re,d.years,i=>[
  "=SUM(G"+i+":L"+i+")-B"+i,"=B"+i+"+C"+i+"-D"+i,"=B"+i+"+E"+i+"-F"+i,
  "="+programSum("N",i)+"-B"+i+"+G"+i+"+SUM(L"+i+":M"+i+")",
  "="+programSum("O",i)+"-E"+i,
  "="+majorSum("C",i)+"-B"+i+"+G"+i+"+SUM(L"+i+":M"+i+")",
  "="+majorSum("D",i)+"-E"+i
]);

frame(staff,12,"04    MIT  /  Teaching roles in October",
      "Faculty includes the three professor ranks. Instructional staff includes all six role columns.",
      "The published counts give no section assignments or available teaching hours. See Notes for role definitions and dates.");
const fe=table(staff,"InstructionalStaff",["October","Faculty","Professors","Associate professors","Assistant professors",
  "Lecturers & emeriti","Instructors","Practice & adjunct","Instructional staff","Source","Ranks less faculty","Roles less staff"],
  d.faculty.map(r=>[...r.slice(0,9),r[17],null,null]),[96,112,120,134,134,124,120,126,132,102,112,112],1,34);
amount(staff,"B5:I"+fe);keys(staff,"J5:J"+fe);
formulas(staff,"K5:L"+fe,d.faculty,i=>["=SUM(C"+i+":E"+i+")-B"+i,"=SUM(C"+i+":H"+i+")-I"+i]);

frame(units,13,"05    MIT  /  Faculty with more than one affiliation",
      "Computing shares appointments with other schools. In 2025 the adjustment spans five schools.",
      "Published schools and Other appear at left. The difference at right compares the adjusted total with Faculty.");
const ue=table(units,"FacultyUnits",["October","Engineering","Science","Humanities, arts & social sciences","Computing",
  "Management","Architecture & planning","Other","Shared","Source","Affiliations","Adjusted","Difference"],
  d.faculty.map(r=>[r[0],...r.slice(9),null,null,null]),[98,129,114,185,129,131,160,101,104,100,126,119,121],1,34);
amount(units,"B5:I"+ue);keys(units,"J5:J"+ue);
formulas(units,"K5:M"+ue,d.faculty,i=>[
  "=SUM(B"+i+":H"+i+")","=K"+i+"-SUM(I"+i+")",
  "=L"+i+"-SUMIF("+refCol(staff,"A",fe)+",$A"+i+","+refCol(staff,"B",fe)+")"
]);


frame(iso,7,"06    MIT  /  Compare two counts in 2019–20",
  "The International Students Office and the Registrar report different totals. The reason is unresolved.",
  "The indexed ISO table was legible. A direct request returned 403. The six published rows appear below.");
const ie=table(iso,"CompositionRows",["ISO category","International","US citizens","US permanent residents","Total","Source","Row difference"],
  d.iso.map(r=>[...r,"ISO",null]),[218,146,144,169,117,108,128],1,32);
amount(iso,"B5:E"+ie);keys(iso,"F5:F"+ie);
formulas(iso,"G5:G"+ie,d.iso,i=>["=SUM(B"+i+":D"+i+")-E"+i]);
const scale=iso.getRange("A12:G12");
scale.format.fill=ink;scale.format.font={...strong,color:"#FFFFFF"};scale.format.rowHeightPx=37;
scale.format.verticalAlignment="center";
iso.getRange("A12").values=[["  Excluding exchange and visiting students    /    ISO minus the Registrar"]];
const picks=[
  ["Undergraduate","Undergraduate","Special UG",2019,null,null,null],
  ["Graduate","Graduate","Special G",2019,null,null,null],
  ["All levels","Total","Exchange/Visiting",2019,null,null,null]
];
const sub=iso.getRange("A13:G16");
sub.values=[["Level","Base row","Adjustment row","Registrar fall","ISO adjusted","Registrar","Difference"],...picks];
sub.format.fill="#EFF4F1";sub.format.font=body;sub.format.rowHeightPx=34;
sub.format.verticalAlignment="center";sub.format.wrapText=true;
iso.getRange("A13:G13").format.fill="#CFDED7";iso.getRange("A13:G13").format.font=strong;
const isoPart=(c,i)=>"SUMIF($A$5:$A$"+ie+",$"+c+i+",$E$5:$E$"+ie+")";
const checked=iso.getRange("E14:G16");
checked.formulas=picks.map((v,i)=>{
  const r=i+14;
  return ["="+isoPart("B",r)+(i===2?"-":"+")+isoPart("C",r),
          "=SUMIF("+refCol(reg,"A",re)+",$D"+r+","+refCol(reg,col(i+2),re)+")",
          "=E"+r+"-F"+r];
});
checked.format.font={...strong,color:green};checked.setNumberFormat(grouped);light(iso,"G14:G16");

frame(policy,9,"07    MIT  /  Calendar policy comparison",
  "The percentages count modeled course requirements. A person may have several requirements.",
  "Barnhart et al., Table 3. MIT retained two semesters. The three-term options are modeled alternatives.");
const rows=d.policy.map(r=>[r[0],({major_year:"Major and year",year:"Year",flexible:"Flexible"})[r[1]],
    ...r.slice(2,5).map(t=>t/100),r[5],r[6]===null?null:r[6]/100,"Study",null]);
const ce=table(policy,"CalendarStudy",["Terms","Grouping","On campus","Off campus","Unmet","Minutes","Reported gap","Source","Total share"],
  rows,[93,190,141,141,111,109,137,127,118],2,35);
policy.getRange("C5:E"+ce).setNumberFormat("0%");policy.getRange("G5:G"+ce).setNumberFormat("0.0%");
keys(policy,"H5:H"+ce);
formulas(policy,"I5:I"+ce,rows,i=>["=SUM(C"+i+":E"+i+")"]);
policy.getRange("I5:I"+ce).setNumberFormat("0%");
const cautions=[
  "How to interpret the calendar comparison",
  "Historical enrollment and added prerequisites stand in for course demand. The study modeled 4,287 people and 620 courses.",
  "Published minutes are rounded. A blank gap is unreported. No cell answers how many students received every request.",
  "MIT News reported the two-semester decision in June and fall attendance priorities in July. See Sources for both announcements."
];
for (let k=0;k<cautions.length;k++){
  let at=13+k,band=policy.getRange("A"+at+":I"+at);
  band.format.fill=k?paper:ink;
  band.format.font={...body,bold:!k,color:k?gray:"#FFFFFF"};
  band.format.rowHeightPx=k?30:36;band.format.verticalAlignment="center";
  policy.getRange("A"+at).values=[["  "+cautions[k]]];
}

frame(library,7,"08    MIT  /  Source index",
  "Use the key on each sheet to locate a specific table, report or public announcement.",
  "The review date is in UTC. Where recorded, the checksum represents a normalized table or the original PDF.");
const dataSources=d.sources.map(([id,label,where,unit,day,url,sha])=>
  [id,label,where,unit,new Date(day.slice(0,10)+"T00:00:00Z"),url,sha]);
const se=table(library,"ResearchSources",["Key","Publisher","Table or page","Unit","Reviewed","Original URL","SHA-256"],
   dataSources,[106,195,310,233,136,465,306],1,76);
library.getRange("E5:E"+se).setNumberFormat("yyyy-mm-dd");keys(library,"F5:F"+se);
library.getRange("E5:E"+se).format.horizontalAlignment="center";
library.getRange("G5:G"+se).format.font={name:"Consolas",size:9,color:gray};


const notes=[
 ["Scope","People, programs and requests","Use the Registrar undergraduate census to describe enrollment. Original requests, eligibility and section resources remain unknown. No whole-campus percentage is available.","Totals"],
 ["Enrollment","Headcount","Fall is the first year of the academic session. All students include graduate students. Undeclared sophomores are a subset of Year 2. Special undergraduates have no published standing.","P2019"],
 ["Enrollment","Major entries","The broad total includes second majors and administrative categories. Declared primary equals undergraduates less Year 1, special undergraduates and undeclared sophomores.","M2019"],
 ["Enrollment","Annual differences","The last seven columns compare source totals with school, level, program and entry subtotals. Only displayed values enter arithmetic. An unreported field stays blank.","Totals"],
 ["Programs","Shared programs","Primary covers published years 2–5. Secondary covers years 2–4. School names follow the tables. A repeat appears in the other-school columns only after an equality check.","P2020"],
 ["Programs","¹ Blank years","38 rows in 2018 list explicitly blank years. From 2024 this field was not collected separately. A blank numeric cell carries no observed count, including in Year 5.","S2018"],
 ["Major counts","Code comparisons","School shares may split a program. The codes XXIV-1 and XXIV-2 may appear together as XXIV on Programs. The year of an individual split entry is unknown.","M2020"],
 ["Major counts","Music and Theater Arts","For 2021, Programs reports 6 primary entries under XXI-M. Major counts reports 5 under XXI-M plus 1 under XXI-M2. Keep both original labels.","M2021"],
 ["Major counts","Engineering","In 2022 the fourth-year second major appears under I-ENG on Programs. Major counts has one extra X-ENG and no secondary value under I-ENG. No transfer can be inferred.","M2022"],
 ["Faculty","Observation date","The October headcount usually appears in the next print edition. For 2017 and 2018 the date on the faculty table also applies to the adjacent role table.","F2017"],
 ["Faculty","Additional categories",d.roles.slice(3,6).join("   /   ")+". An appointment supplies no course-specific teaching authority.","F2025"],
 ["Affiliations","October 2020","The 131 shared appointments link Computing with Engineering. Earlier reports show no separate Computing column. The comparison subtracts reported overlaps only.","F2020"],
 ["Affiliations","October 2025","Computing shares 146 with Engineering, 7 with Humanities, Arts, and Social Sciences, 3 with Science, 2 with Architecture and Planning and 1 with Management.","F2025"],
 ["Composition","Different scopes","Add special cases within each level. Subtract exchange and visiting students from the ISO total. The remaining difference could involve coverage or timing. Its source is unresolved.","ISO"],
 ["Calendar","Unit of analysis","One course requirement is a single item in a modeled set. A person can have several such items. The separate Sloan case has a different population and resource base.","Study"],
 ["Calendar","Actual decision","MIT retained two semesters. In July it described priority for seniors and students unable to study elsewhere. The calendar comparisons in the paper do not document adoption.","July"],
 ["Sources","Reading the links","P refers to primary enrollment, S to second majors, M to major counts and F to faculty. The 2024–26 enrollments come from an earlier extraction. PDF pages include the cover.","June"]
];
frame(guide,4,"09    MIT  /  Reading the tables",
      "Compare like units. A departmental affiliation, a teaching assignment and a person are different records.",
      "Additional reproduction details and a source dictionary accompany the workbook in METHOD.md.");
const ge=table(guide,"ReadingNotes",["Sheet","Topic","Definition or limit","Example source"],
  notes,[155,198,663,132],1,68);
keys(guide,"D5:D"+ge);
const known=new Set(d.sources.map(r=>r[0]));
assert.equal(known.size,44);
for (const row of notes) assert(known.has(row[3]));
const expectZeros=(sheet,range)=>assert(sheet.getRange(range).values.flat().every(v=>v===0),
  sheet.name+" "+range+" "+JSON.stringify(sheet.getRange(range).values));
function checkBook(){
  book.recalculate();
  expectZeros(reg,"Q5:W14");expectZeros(staff,"K5:L13");
  expectZeros(units,"M5:M13");expectZeros(iso,"G5:G10");
  assert.deepEqual(units.getRange("K5:L13").values,d.faculty.map(r=>[
    r.slice(9,16).reduce((a,b)=>a+(b??0),0),r[1]]));
  assert.deepEqual(iso.getRange("E14:G16").values,[[4541,4530,11],[6996,6990,6],[11537,11520,17]]);
  assert(policy.getRange("I5:I10").values.flat().every(t=>Math.abs(t-1)<1e-9));
}
checkBook();
function probe(source,cell,temp,out,result,expected){
  const changing=source.getRange(cell);
  const original=changing.values[0][0];
  try{
    changing.values=[[temp]]; book.recalculate();
    assert.equal(out.getRange(result).values[0][0],expected,cell+" -> "+out.name+"!"+result);
  }finally{changing.values=[[original]]}
  checkBook();
}
probe(majors,"F5",null,reg,"T5",-d.programs[0][5]);
probe(majors,"K5","S2017",reg,"U5",d.programs[0][5]);
probe(totals,"D558",2,reg,"W14",1);
probe(reg,"G7",1108,reg,"Q7",1);
probe(staff,"B8",1063,units,"M8",1);
probe(units,"I13",146,units,"M13",13);
probe(iso,"E7",0,iso,"G14",-3);
probe(policy,"C8",0.95,policy,"I8",0.99);
const view=await book.inspect({kind:"table",range:"Enrollment!A4:H10",include:"values,formulas",
                              tableMaxRows:7,tableMaxCols:8,maxChars:850});
console.log(view.ndjson);
const issues=await book.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
                               options:{useRegex:true,maxResults:120},maxChars:580});
console.log(issues.ndjson);
await fs.mkdir(path.dirname(dir),{recursive:true});
await fs.mkdir(dir);
await (await SpreadsheetFile.exportXlsx(book)).save(path.join(dir,"mit-design.xlsx"));
console.log("9 sheets, 44 sources, 8 reversible checks");
