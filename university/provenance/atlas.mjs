// Design and recalculate the source atlas in an Artifact Tool workspace.
// Run with atlas.json, an output directory, and an optional directory for previews.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const [src, outDir, previews] = process.argv.slice(2);
const data = JSON.parse(await fs.readFile(src, "utf8"));
const {campuses, sources, observations} = data;
assert.deepEqual([campuses.length, sources.length, observations.length], [41, 202, 203]);
const book = Workbook.create();
const index = book.worksheets.add("Campuses");
const pages = book.worksheets.add("Sources");
const notes = book.worksheets.add("Observations");
const body = {name:"Arial", size:10, color:"#152C46"};
const heading = {...body, bold:true, color:"#FFFFFF"};
const ink = "#23385D";
const link = "#0759A3";
const area = ["Access", "Timetables", "Rooms", "Instructors", "Measures"];
const date = iso => new Date(iso + "T00:00:00Z");
const n = campuses.length + 6, p = sources.length + 1, m = observations.length + 1;

function table(sheet, name, widths, header, rows, start, frozen, heights) {
  sheet.showGridLines = false;
  const last = String.fromCharCode(64 + widths.length);
  const end = start + rows.length;
  const ref = "A" + start + ":" + last + end;
  const region = sheet.getRange(ref);
  region.values = [header, ...rows];
  const t = sheet.tables.add(ref, true, name);
  t.showFilterButton = true;
  t.style = "TableStyleLight1";
  sheet.freezePanes.freezeRows(start);
  sheet.freezePanes.freezeColumns(frozen);
  region.format.font = body;
  region.format.verticalAlignment = "center";
  region.format.wrapText = true;
  const head = sheet.getRangeByIndexes(start - 1, 0, 1, header.length);
  head.format.fill = ink;
  head.format.font = heading;
  head.format.horizontalAlignment = "center";
  head.format.rowHeightPx = 34;
  head.format.borders = {insideVertical:{color:"#FFFFFF",style:"thin"}};
  widths.forEach((w, i) => {
    sheet.getRangeByIndexes(start - 1, i, 1, 1).format.columnWidthPx = w;
  });
  rows.forEach((row,i) => {
    const line = sheet.getRangeByIndexes(i + start, 0, 1, header.length);
    line.format.rowHeightPx = heights(row);
    line.format.fill = i % 2 ? "#F0F4FA" : "#FFFFFF";
  });
}

function span(row, cols, widths) {
  // Account for Chinese glyphs and line breaks at word boundaries.
  return Math.max(...cols.map((j,i) => {
    const text = row[j] || "";
    const units = [...text].reduce((t, c) => t + (c.charCodeAt(0) > 255 ? 1.9 : 1), 0);
    return Math.ceil(units * 8 / (widths[i] - 30));
  }));
}
const links = (sheet, address) => {
  const range = sheet.getRange(address);
  range.format.font = {...body, color:link, bold:true};
};
const numeric = (sheet, address) => {
  const range = sheet.getRange(address);
  range.setNumberFormat("#,##0");
  range.format.horizontalAlignment = "right";
};
const setDates = (sheet, address) => {
  const range = sheet.getRange(address);
  range.setNumberFormat("yyyy-mm-dd");
  range.format.horizontalAlignment = "right";
};

const siteRows = sources.map(s => [s.school_id, s.areas.join(", "), s.label, s.source_id,
                                  null, date(s.checked), s.url]);
const widths = [148,164,370,188,90,125,445];
table(pages, "UniversitySources", widths,
      ["School key", "Areas", "Page or section", "Source key", "Notes", "Reviewed", "Original URL"],
      siteRows, 1, 1,
      r => 14 + Math.max(2, span(r, [2,6],[widths[2],widths[6]])) * 20);
links(pages, "G2:G" + p);
numeric(pages, "E2:E" + p);
setDates(pages, "F2:F" + p);
pages.getRange("F2:F" + p).format.horizontalAlignment = "center";
pages.getRange("E2:E" + p).formulas = sources.map((s,i) =>
  ["=COUNTIFS('Observations'!$I$2:$I$" + m + ",D" + (i+2) + ")"]);

const noteRows = observations.map(t => [t.school_id, t.area, t.finding, t.scope, t.locator,
  t.follow_up, t.tag, date(t.checked), t.source_id, t.page_title, t.as_of, t.method]);
const noteWidths = [148,132,432,247,310,290,162,125,188,330,220,195];
table(notes, "ResearchNotes", noteWidths,
      ["School key","Area","Observation 原页观察","Scope 适用范围","Section or table",
       "Unverified detail 待核条件","Source category","Reviewed","Source key","Recorded page title",
       "Edition note","Review method"],
      noteRows, 1, 2,
      r => 18 + Math.max(2, span(r, [2,3,4,5,9],[432,247,310,290,330])) * 20);
links(notes, "I2:I" + m);
setDates(notes, "H2:H" + m);
notes.getRange("H2:H" + m).format.horizontalAlignment = "center";

const schoolRows = campuses.map(c => [c.name,c.school_id,null,null,null,null,null,null,null,
                                      c.city + ", " + c.state,c.cn,c.unitid,c.term_scope]);
table(index, "CampusReview",
      [315,148,84,84,92,118,93,118,112,172,240,107,405],
      ["Institution","School key","URLs","Notes",...area,"Location","学校","UNITID","Fall 2026 calendar scope"],
      schoolRows,6,1,r => 10 + Math.max(2,span(r,[0,10,12],[315,240,405])) * 20);
index.tabColor = ink;
index.getRange("A1:M5").format.font = body;
index.getRange("A1:M5").format.verticalAlignment = "center";
index.getRange("A1").format.rowHeightPx = 8;
index.getRange("A2").values = [["University scheduling sources"]];
index.getRange("A2").format.font = {...body, color:ink, bold:true, size:15};
index.getRange("A2").format.rowHeightPx = 36;
index.getRange("B2").values = [[date(data.checked)]];
setDates(index, "B2");
index.getRange("A2:M2").format.borders = {bottom:{style:"thin",color:"#6280A3"}};
index.getRange("A3").values = [["Counts refer to this review. A zero under Measures means no extra registration study was included for that school."]];
index.getRange("A4").values = [["Course requests and resources remain unlinked. Campus-wide feasibility is unknown. Select a source key on Observations to open the university page."]];
index.getRange("A3:A4").format.font = {...body,color:"#425D78"};
index.getRange("A3:A4").format.rowHeightPx = 24;
index.getRange("A5").values = [["Institutions in this review"]];
index.getRange("B5").formulas = [["=COUNTA(B7:B" + n + ")"]];
index.getRange("C5:I5").formulas = [[...("CDEFGHI")].map(col =>
  "=SUM(" + col + "7:" + col + n + ")")];
index.getRange("A5:I5").format.fill = "#DFE9F6";
index.getRange("A5:I5").format.font = {...body,bold:true,color:ink};
index.getRange("A5:I5").format.rowHeightPx = 31;
numeric(index, "B5:I5");
numeric(index, "C7:I" + n);
index.getRange("C7:I" + n).formulas = campuses.map((c,i) => {
  const row = i + 7;
  return ["=COUNTIFS('Sources'!$A$2:$A$" + p + ",$B" + row + ")",
          "=COUNTIFS('Observations'!$A$2:$A$" + m + ",$B" + row + ")",
          ...[..."EFGHI"].map(col =>
            "=COUNTIFS('Observations'!$A$2:$A$" + m + ",$B" + row +
            ",'Observations'!$B$2:$B$" + m + "," + col + "$6)")];
});
index.getRange("C7:D" + n).format.font = {...body,bold:true,color:ink};

// A reversible missing-campus check confirms that totals read from observation keys.
const saved = notes.getRange("A2").values[0][0];
notes.getRange("A2").values = [[null]];
book.recalculate();
assert.equal(index.getRange("D5").values[0][0], observations.length - 1);
notes.getRange("A2").values = [[saved]];
book.recalculate();
assert.deepEqual(index.getRange("B5:I5").values[0], [41,202,203,48,45,41,41,28]);
assert.deepEqual(index.getRange("C7:I" + n).values,
  campuses.map(c => [c.sources,c.notes, ...area.map(a => c.counts[a])]));
assert.deepEqual(pages.getRange("E2:E" + p).values, sources.map(s => [s.areas.length]));
const check = await book.inspect({kind:"table", range:"Campuses!A5:I8", include:"values,formulas",
                                  tableMaxRows:4,tableMaxCols:9,maxChars:900});
console.log(check.ndjson);
const errors = await book.inspect({kind:"match", searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
                                    options:{useRegex:true,maxResults:100},maxChars:500});
console.log(errors.ndjson);
if (previews) {
  await fs.mkdir(previews,{recursive:true});
  for (const [s, view] of [[index,"A1:I13"],[pages,"A1:G7"],[notes,"A1:F6"],
                         [index,"J6:M12"],[notes,"G1:L6"]]) {
    const png = await book.render({sheetName:s.name,range:view,scale:1,format:"png"});
    await fs.writeFile(path.join(previews,s.name+view.split(":")[0]+".png"),new Uint8Array(await png.arrayBuffer()));
  }
}
await fs.mkdir(outDir,{recursive:true});
await (await SpreadsheetFile.exportXlsx(book)).save(path.join(outDir,"atlas-design.xlsx"));
