// Build the filter tables and formula caches from the reviewed aggregate files.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";

const [root, out] = process.argv.slice(2);
assert(root && out, "Use book.mjs SOURCE_FOLDER NEW_OUTPUT_FOLDER");
const read = async file => JSON.parse(await fs.readFile(path.join(root, file), "utf8"));
const [study, units] = await Promise.all([read("snapshots.json"), read("directory.json")]);
const dates = study.archive;
assert.equal(study.status,"reference_only");
assert.equal(study.pass_95,null);
assert.equal(dates.length,4);
assert(dates.every(d => units.length===d.by_page.length));

const book = Workbook.create();
const sheets = [];
const dark = "#123D43", green = "#10745F", muted = "#49676A", link = "#1B5F98";
const tone = "#E0F0E9", amber = "#FBE9D9", plain = "#F2F6F4";
const ink = {name:"Arial",size:10,color:dark};
const col = n => String.fromCharCode(65+n);
const num = "#,##0;[Red](#,##0);0";
function frame(tab,title,subtitle,guide,header,widths,rows,options={}){
  const sheet=book.worksheets.add(tab);
  const tail=col(header.length-1), end=4+rows.length;
  sheet.showGridLines=false;
  assert.equal(header.length,widths.length);
  assert(rows.length>0 && rows.every(r=>r.length===header.length));
  for (const [at,body,size,color,fill,h] of [
      [1,"  "+title,16,"#FFFFFF",dark,44],
      [2,"  "+subtitle,11,dark,tone,30],
      [3,"  "+guide,10,muted,"#FFFBF4",32]]){
    const rail=sheet.getRange("A"+at+":"+tail+at);
    rail.format.fill=fill;
    rail.format.font={name:"Arial",size,bold:at!==3,color};
    rail.format.verticalAlignment="center";
    rail.format.rowHeightPx=h;
    sheet.getRange("A"+at).values=[[body]];
  }
  const extent="A4:"+tail+end;
  const area=sheet.getRange(extent);
  area.values=[header,...rows];
  const table=sheet.tables.add(extent,true,"Uci"+tab);
  table.style="TableStyleLight1";
  table.showFilterButton=true;
  area.format.font=ink;
  area.format.wrapText=true;
  area.format.verticalAlignment="center";
  area.format.rowHeightPx=options.height||29;
  const banner=sheet.getRange("A4:"+tail+"4");
  banner.format.font={...ink,bold:true,color:"#FFFFFF"};
  banner.format.horizontalAlignment="center";
  banner.format.rowHeightPx=44;
  banner.format.fill=dark;
  banner.format.borders={insideVertical:{style:"thin",color:"#B6D1CC"}};
  widths.forEach((w,j)=>{sheet.getCell(3,j).format.columnWidthPx=w;});
  sheet.getRange("A5:"+tail+end).format.fill="#FFFFFF";
  for(let j=1;j<rows.length;j+=2)sheet.getRangeByIndexes(j+4,0,1,header.length).format.fill=plain;
  if(options.number)sheet.getRange(options.number+"5:"+tail+end).setNumberFormat(num);
  if(header[1]==="Page")sheet.getRange("B5:B"+end).format.horizontalAlignment="center";
  if(options.link){
    const mark=sheet.getRange(options.link+"5:"+options.link+end);
    mark.format.font={...ink,color:link,bold:true};
  }
  sheet.freezePanes.freezeRows(4);
  sheet.freezePanes.freezeColumns(options.fixed||1);
  sheets.push([sheet, "A1:"+tail+Math.min(end,options.preview||13)]);
  return sheet;
}

function compute(sheet,ref,rows,formula){
  const zone=sheet.getRange(ref);
  zone.formulas=rows.map((r,i)=>formula(i+5,r));
  zone.format.font={...ink,color:green,bold:true};
  zone.format.fill=tone;
  zone.setNumberFormat(num);
}
const warn=(sheet,ref)=>sheet.getRange(ref).conditionalFormats.add("cellIs",{
  operator:"greaterThan",formula:0,format:{fill:amber,font:{color:"#793912",bold:true}},
});
const vals=(t,keys)=>keys.split(" ").map(k=>t[k]);
const core=(p)=>vals(p,"codes lower upper recreation other own requests below tba_any");
const lead = (d,i)=>[d.date,i+1,units[i][3]];
const make=(cb)=>dates.flatMap(d=>d.by_page.map((p,i)=>cb(d,p,i)));
const sumRows = dates.map(d=>[d.date,...Array(11).fill(null)]);
const term=frame("Quarter","UC Irvine   /   Spring 2014","01    Four snapshots of the same term. Each observation counts class codes, including linked components.",
  "Select a blue date for the registrar index. Green cells recalculate from Subjects. The check should equal zero. No entry counts individual applicants.",
  ["Archive","All codes","Lower","Upper","UG codes","Recreation","Other levels","UG Enr","UG Req","Req below Enr","Time or room TBA","Count check"],
  [129,95,85,85,99,107,92,103,105,95,103,96],sumRows,{link:"A",number:"B",height:39});
const listing=make((d,p,i)=>[...lead(d,i),units[i][2],units[i][1],...core(p),null]);
const subjects=frame("Subjects","Published subjects   /   496 page observations",
  "02    Filter an archive and subject together. A blue subject code opens its original WebSOC page.",
  "Two units use CSE and two use Psych. The page number follows the printed directory. All five measures at right refer to UG codes.",
  ["Archive","Page","Subject","Printed subject","Directory unit","All codes","Lower","Upper","Recreation","Other levels","UG Enr","UG Req","Req below Enr","Time or room TBA","UG codes"],
  [120,65,104,240,258,78,80,80,97,88,92,92,89,97,86],listing,
  {number:"F",link:"C",fixed:3,height:43});
compute(subjects,"O5:O"+(listing.length+4),listing,n=>["=G"+n+"+H"+n]);
const last=listing.length+4;
compute(term,"B5:L8",sumRows,n=>{
  const addresses="FGHOIJKLMN".split("");
  const calls=addresses.map(v=>"=SUMIF('Subjects'!$A$5:$A$"+last+",$A"+n+",'Subjects'!$"+v+"$5:$"+v+"$"+last+")");
  return [...calls,"=B"+n+"-E"+n+"-F"+n+"-G"+n];
});
const unitRows=dates.flatMap(d=>Object.entries(d.by_unit).map(([u,t])=>[d.date,u,...core(t),null]));
const unitsSheet=frame("Units","Units   /   Seventeen published headings",
  "03    Snapshot totals by organizational heading, including unaffiliated listings. A subject belongs to one heading in this archive.",
  "UG codes add lower and upper levels. A zero here means no such printed code in this unit. It does not establish zero undergraduate teaching.",
  ["Archive","Unit","All codes","Lower","Upper","Recreation","Other levels","UG Enr","UG Req","Req below Enr","Time or room TBA","UG codes"],
  [120,291,84,80,80,103,92,98,98,95,98,88],unitRows,{link:"A",fixed:2,height:43,number:"C"});
compute(unitsSheet,"L5:L"+(4+unitRows.length),unitRows,n=>["=D"+n+"+E"+n]);
const byType=dates.flatMap(d=>Object.entries(d.by_type).map(([name,r])=>[d.date,name,...vals(r,"ug zero_units own requests below shared marked tba_any")]));
frame("Types","Instruction   /   Academic undergraduate codes",
  "04    Lectures, laboratories and discussions are activity types. Several components may belong to the same student.",
  "Zero units is a literal display. Keep these meetings when testing a student's schedule. With note counts outgoing same-class references.",
  ["Archive","Type","UG codes","Zero units","UG Enr","UG Req","Req below Enr","With note","Rstr shown","Time or room TBA"],
  [138,104,115,119,111,117,111,114,118,120],byType,{link:"A",number:"C",fixed:2});

const queueRows=make((d,p,i)=>[...lead(d,i),...vals(p,"ug open full waiting new_only queue_visible queue_nonzero queue_off queue_na wl_sum nor_sum"),null,null]);
const queue=frame("Queues","Published limits   /   Queue and reservation visibility",
  "05    A blank sum means no numeric observations. An off marker identifies a disabled list. NewOnly limits new enrollment to incoming students.",
  "Each section can have its own queue. Summing registrations or waitlists cannot recover a count of distinct students. The last two checks should be zero.",
  ["Archive","Page","Subject","UG codes","OPEN","FULL","Waitl","NewOnly","WL numeric","WL positive","WL off","WL n/a","Numeric WL sum","Nor sum","Status check","WL check"],
  [122,72,100,83,81,78,82,98,91,95,80,78,101,90,90,86],
  queueRows,{link:"C",number:"D",fixed:3});
compute(queue,"O5:P"+last,queueRows,n=>["=D"+n+"-SUM(E"+n+":H"+n+")","=D"+n+"-I"+n+"-K"+n+"-L"+n]);
warn(queue,"K5:K"+last);
const rights=make((d,p,i)=>[...lead(d,i),...vals(p,"ug marked grades grad_rule major permission prerequisite shared max_zero max_999 own_above_max")]);
const rules=frame("Rules","Restrictions   /   Overlapping indicators",
  "06    Select a blue subject for the original sections. A published restriction alone cannot establish an individual's eligibility.",
  "Several indicators can occur in one listing, sometimes as alternatives. Keep the three final columns separate from any seat authorization.",
  ["Archive","Page","Subject","UG codes","Rstr shown","Class E–J","Graduate K","Major L–O","Consent B or X","Prereq A","With note","Max 0","Max 999","Own Enr > Max"],
  [121,68,100,84,86,90,98,96,94,93,84,80,85,109],rights,{link:"C",fixed:3,number:"D"});
warn(rules,"N5:N"+last);

const groupRows=dates.map(d=>{
  const t=d.links.undergraduate;
  return [d.date,d.total.shared,t.ug_incoming_only,t.closed,t.across_units,t.missing_references,
    t.declared_flags.peer_mismatch||0,t.declared_flags.different_cap||0,t.declared_flags.enrollment_residual||0,
    t.aligned_max,t.aligned_repeated_sum,t.aligned_once_sum,null];
});
const groups=frame("Links","Same-class notices   /   Undergraduate cross-list groups",
  "07    A group closes when every printed member names the same complete set of peers. Unresolved references stay visible.",
  "The last three columns use only groups with matching maxima. Repetition measures arithmetic duplication. It does not identify vacant seats.",
  ["Archive","Codes with note","Named only","Closed groups","Across units","Absent codes","One-way groups","Conflicting Max","Enr mismatch","Agreed Max groups","Max repeated","Max once","Difference"],
  [129,92,90,90,88,96,99,98,97,109,103,99,106],groupRows,{link:"A",height:41,number:"B"});
compute(groups,"M5:M8",groupRows,n=>["=K"+n+"-L"+n]);
warn(groups,"F5:I8");

const changes=study.changes.map((v,i)=>[dates[i].date,dates[i+1].date,...vals(v,
  "earlier_codes later_codes stable earlier_only later_only reassigned clock room clock_or_room cap restrictions requests_down"),null,null]);
const paired=frame("Changes","What changed between publications?",
  "08    A matching class keeps its page, course number, code, component type, section and units. A topic or instructor may have changed.",
  "Clock and room changes overlap. New information can resolve a TBA. These records cannot establish which students changed classes.",
  ["Earlier","Later","Earlier UG","Later UG","Matching","Earlier only","Later only","Key changed","Clock","Place","Either","Max","Rstr","Req down","Early check","Late check"],
  [123,123,87,85,98,83,87,93,74,74,76,70,76,88,82,85],changes,{link:"B",number:"C",height:44,fixed:2});
compute(paired,"O5:P7",changes,n=>["=C"+n+"-E"+n+"-F"+n+"-H"+n,"=D"+n+"-E"+n+"-G"+n+"-H"+n]);

const f=study.reservations.february;
const holds=f.by_status_enrollment.map(([s,e,n])=>[dates[2].date,s,e,n,Number(Object.keys(f.max_histogram)[0]),f.held_each,null,null,null]);
const sample=frame("Reserve","Continuing students   /   A conditional range",
  "09    University Studies 7. The lower and upper columns test a hypothetical new-student minimum in 12 seminars. No seats are authorized.",
  "Own Enr, Max and Nor are per code. Counts in the last three columns apply to the whole row. Unknown eligibility or timing may preclude an assignment.",
  ["Archive","Status","Own Enr","Codes","Max","Nor","Nominal gap","Ordinary lower","Ordinary upper"],
  [132,125,106,99,110,104,147,149,146],holds,{link:"A",number:"C",height:40});
compute(sample,"G5:I"+(4+holds.length),holds,n=>[
  "=(E"+n+"-C"+n+")*D"+n,
  '=IF(B'+n+'="NewOnly",0,MAX(0,E'+n+'-C'+n+'-F'+n+')*D'+n+')',
  '=IF(B'+n+'="NewOnly",0,MIN(E'+n+'-C'+n+',E'+n+'-F'+n+')*D'+n+')',
]);
const s=study.sources;
const sourceRows=[
  ["Master","Registrar","Spring 2014 directory dates","Index of quarterly schedules",s.master],
  ["Numbering","General Catalogue","2013–14, PDF page 14","1–99 lower, 100–199 upper. Course level does not determine class year.",s.numbering],
  ["Fields","Registrar","Code through Status","Meaning of displayed enrollment, requests, new-only reserve and restrictions.",s.glossary],
  ["Windows","Registrar","Spring column, 2013–14","Choice windows, instruction dates and waitlist closure.",s.calendar],
  ...dates.map(d=>[d.date,"Registrar","All 124 subject pages","All codes in the printed directory. Select a subject code in Subjects for its dated page.",d.directory]),
  ["Recreation","Campus Recreation","May 2, opening comments","Activities are noncredit. They remain in the index total.",dates[3].directory+"CampRec_85.html"],
  ["WL off","Registrar","February 28, footer","Off is a disabled list. Numbers in parentheses remain outside the numeric WL sum.",dates[2].directory+"CBEMS_77.html"],
  ["February quota","University Studies","University Studies 7","The 12 seminars with positive new-student reserves in this snapshot.",dates[2].directory+"Uni_Stu_08.html"],
  ["May quota","University Studies","University Studies 7","The same codes show 196 enrollments and an aggregate maximum of 120. No Nor column.",dates[3].directory+"Uni_Stu_08.html"],
];
frame("Sources","Provenance   /   University of California, Irvine",
  "10    Public source review on "+study.as_of+" UTC. Four snapshots of one quarter. Real partial evidence only.",
  "Blue cells open official sources. Additional restrictions, demand, student rights and instructor availability remain unknown. A 95% decision is unavailable.",
  ["Source","Office","Locator","Reading guide","Official link"],
  [156,175,210,365,495],sourceRows,{link:"E",height:58,preview:16});

book.recalculate();
assert.deepEqual(term.getRange("B5:L8").values,
  dates.map(d=>[...vals(d.total,"codes lower upper ug recreation other own requests below tba_any"),0]));
assert(queue.getRange("O5:P"+last).values.every(r=>r[0]===0 && r[1]===0));
assert(paired.getRange("O5:P7").values.every(r=>r[0]===0 && r[1]===0));
assert.deepEqual(sample.getRange("G5:I9").values.reduce((a,r)=>a.map((v,i)=>v+r[i]),[0,0,0]),
  [f.max_sum-f.enrollments,study.reservations.model.continuing_min,study.reservations.model.continuing_max]);
const tablePreview=await book.inspect({kind:"table",range:"Quarter!A4:L8",include:"values,formulas",tableMaxRows:5,tableMaxCols:12});
console.log(tablePreview.ndjson.slice(0,900));
const errors=await book.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:8}});
console.log(errors.ndjson.slice(0,450));
await fs.mkdir(out,{recursive:true});
for (const [sheet,range] of sheets){
  const img=await book.render({sheetName:sheet.name, range, scale:1, format:"png"});
  await fs.writeFile(path.join(out,sheet.name+".png"),new Uint8Array(await img.arrayBuffer()));
}
const file=await SpreadsheetFile.exportXlsx(book);
await file.save(path.join(out,"irvine-design.xlsx"));
