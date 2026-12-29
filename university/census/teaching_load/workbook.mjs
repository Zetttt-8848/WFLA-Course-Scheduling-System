// Optional display workbook. Run the Python checks first. Inputs are the two reviewed JSON files.
import { Workbook, SpreadsheetFile } from "@oai/artifact-tool";
import fs from "node:fs/promises";
import path from "node:path";
import assert from "node:assert/strict";

const [source, out, previews] = process.argv.slice(2);
const data = JSON.parse(await fs.readFile(path.join(source, "facts.json"), "utf8"));
const files = JSON.parse(await fs.readFile(path.join(source, "sources.json"), "utf8"));
const book = Workbook.create();
const sheets = ["Sections", "Faculty", "Majors", "Core", "Sizes"].map(n => book.worksheets.add(n));
const [sections, faculty, majors, core, sizes] = sheets;
const ink = "#223F62";
const type = { name: "Arial", size: 10, color: "#16324A" };
const warn = { fill: "#FCE5D6", font: { color: "#7B2F14", bold: true } };
const letter = i => String.fromCharCode(65 + i);
const school = r => files[r.source].school_id;
const ref = (r, kind) => [files[r.source].locators[kind], files[r.source].landing_url];
const fmt = (sheet, range, pattern = "#,##0") => sheet.getRange(range).setNumberFormat(pattern);
const title = (sheet, heading, note, cols) => {
  sheet.getRange("A1").format.rowHeightPx = 10;
  const line = sheet.getRange("A2:" + cols + "2");
  line.format.borders = { bottom: { color: "#9DAFC6", style: "thin" } };
  line.format.font = { ...type, size: 15, color: ink, bold: true };
  line.format.rowHeightPx = 38;
  sheet.getRange("A2").values = [[heading]];
  sheet.getRange("A3").values = [[note]];
  sheet.getRange("A3").format.font = { ...type, italic: true };
  sheet.getRange("A3").format.rowHeightPx = 26;
  sheet.getRange("A4").format.rowHeightPx = 6;
};
function table(sheet, heading, note, widths, header, rows, height = 32) {
  sheet.showGridLines = false;
  const last = letter(widths.length - 1);
  const end = 5 + rows.length;
  const region = sheet.getRange("A5:" + last + end);
  assert.equal(header.length, widths.length);
  for (const r of rows) assert.equal(r.length, widths.length);
  region.values = [header, ...rows];
  const t = sheet.tables.add("A5:" + last + end, true, sheet.name + "Entries");
  t.showFilterButton = true;
  t.style = "TableStyleLight1";
  region.format.font = type;
  region.format.wrapText = true;
  region.format.verticalAlignment = "center";
  const head = sheet.getRange("A5:" + last + "5");
  head.format.font = { ...type, color: "#FFFFFF", bold: true };
  head.format.horizontalAlignment = "center";
  head.format.fill = ink;
  head.format.borders = { insideVertical: { style: "thin", color: "#FFFFFF" } };
  head.format.rowHeightPx = 42;
  widths.forEach((w, i) => { sheet.getCell(4, i).format.columnWidthPx = w; });
  rows.forEach((_, i) => {
    const line = sheet.getRangeByIndexes(5 + i, 0, 1, widths.length);
    line.format.rowHeightPx = height;
    line.format.fill = i % 2 === 0 ? "#FFFFFF" : "#EEF3F7";
  });
  sheet.getRange(last + "6:" + last + end).format.font = { ...type, color: "#12578C" };
  title(sheet, heading, note, last);
  if (rows.length > 18) sheet.freezePanes.freezeRows(5);
  return end;
}

const locator = ["PDF page and item", "Report index"];
const sizeData = [];
for (const r of data.skills) {
  for (const g of r.groups) {
    const base = [school(r), r.term, g.page, g.group, g.table];
    for (const [label, count] of Object.entries(g.sizes)) {
      sizeData.push([...base, Number(label), count, null, null, files[r.source].landing_url]);
    }
    if (g.dashes) sizeData.push([...base, null, g.dashes, null, null, files[r.source].landing_url]);
  }
}
const last = table(sizes, "Reported enrollment by class size",
  "Each row counts entries with the same size. A blank size represents a dash in the report.",
  [137, 134, 93, 173, 117, 94, 112, 130, 138, 545],
  ["Institution", "Term", "PDF page", "Subject", "Table", "Size", "Entries", "Numeric cells", "Size × entries", "Report index"],
  sizeData, 36);
sizes.getRange("H6:I6").formulas = [['=IF(COUNT(F6:G6)=2,G6,"")', '=IF(COUNT(F6:H6)=3,F6*H6,"")']];
sizes.getRange("H6:I" + last).fillDown();
fmt(sizes, "C6:C" + last);
fmt(sizes, "F6:I" + last);

sections.tabColor = ink;
const totalRows = data.skills.map(r => [
  school(r), r.term, r.cells, null, null, r.stated_total, null, r.repeated.length, ...ref(r, "skills"),
]);
const stop = table(sections, "Journalism skills courses",
  "The sums include repeated keys. A gap equals the visible sum minus the reported total. Blank totals were unavailable.",
  [132, 122, 105, 109, 120, 117, 103, 117, 212, 545],
  ["Institution", "Term", "Cells", "Numeric cells", "Visible sum", "Reported total", "Gap", "Repeated keys", ...locator],
  totalRows, 40);
const sumByTerm = column => "SUMIFS(Sizes!$" + column + "$6:$" + column + "$" + last
  + ",Sizes!$A$6:$A$" + last + ",$A6,Sizes!$B$6:$B$" + last + ",$B6)";
sections.getRange("D6").formulas = [["=" + sumByTerm("H")]];
sections.getRange("E6").formulas = [['=IF(D6=0,"",' + sumByTerm("I") + ")"]];
sections.getRange("G6").formulas = [['=IF(COUNT(E6:F6)=2,E6-F6,"")']];
for (const col of ["D", "E", "G"]) sections.getRange(col + "6:" + col + stop).fillDown();
fmt(sections, "C6:H" + stop);
sections.getRange("G6:G" + stop).conditionalFormats.addCustom("=AND(ISNUMBER(G6),G6<>0)", warn);
sections.getRange("H6:H" + stop).conditionalFormats.add("cellIs", {
  operator: "greaterThan", formula: 0, format: warn,
});

const period = r => r.term === "2021-22-visit-term-unspecified" ? "2021–22 visit, term unknown" : r.term;
const rankData = [];
for (const r of data.faculty) {
  for (const [title, value] of Object.entries(r.ranks)) {
    rankData.push([school(r), period(r), "Full-time roster", title, value,
      r.flagged_full_reduction?.[title] ?? null, ...ref(r, "faculty")]);
  }
}
for (const r of data.program_faculty) {
  rankData.push([school(r), period(r), r.meaning, r.area, r.faculty, null, ...ref(r, "program_faculty")]);
}
for (const r of data.adjunct) {
  const add = (term, basis, detail, count) =>
    rankData.push([school(r), term, basis, detail, count, null, ...ref(r, "adjunct")]);
  if (r.printed_rows) {
    r.terms.forEach((term, i) => add(term, "Adjunct list", "Printed rows, including repeats", r.printed_rows[i]));
  } else if (r.planned) {
    add(r.terms[0], "Planned", "Adjunct and part-time", r.planned);
  } else {
    add("Spring 2023 to Spring 2024", "Combined report", "Adjunct faculty, three terms", r.combined_as_reported);
  }
}
const endFaculty = table(faculty, "Faculty by reporting unit",
  "Program counts can overlap with rank counts. Full reductions appear only in the Texas report. No hours are inferred.",
  [134, 161, 194, 274, 103, 122, 240, 545],
  ["Institution", "Period", "Measure", "Rank or area", "Count", "Full reductions", ...locator],
  rankData, 45);
fmt(faculty, "E6:F" + endFaculty);
const majorData = [];
for (const r of data.majors) {
  for (const [program, value] of Object.entries(r.programs)) {
    majorData.push([school(r), period(r), "Program or unit", program, null, value, ...ref(r, "majors")]);
    for (const [track, count] of Object.entries(r.tracks[program] ?? {})) {
      majorData.push([school(r), period(r), "Track", program, track, count, ...ref(r, "majors")]);
    }
  }
}
const endMajors = table(majors, "Undergraduate major entries",
  "Tracks are included in their parent totals. UNC includes pre-majors. These entries do not measure course requests.",
  [132, 169, 147, 274, 244, 102, 163, 545],
  ["Institution", "Period", "Level", "Program", "Track", "Entries", ...locator], majorData, 42);
fmt(majors, "F6:F" + endMajors);
const shareRows = data.shares.filter(r => r.source === "uf").map(r => [
  r.term, r.basis, r.denominator, r.percent_tenths / 1000, null, null, ...ref(r, "shares"),
]);
const endShares = table(core, "Florida core and required teaching",
  "A match means that one whole count could yield the published share after rounding. It does not identify the actual numerator.",
  [149, 124, 151, 140, 159, 164, 166, 480],
  ["Academic year", "Basis", "Total", "Full-time share", "Nearest count", "One-step match", ...locator],
  shareRows, 38);
core.getRange("E6").formulas = [['=IF(COUNT(C6:D6)=2,ROUND(C6*D6,0),"")']];
core.getRange("F6").formulas = [['=IF(AND(COUNT(C6:E6)=3,C6>0),IF(ROUND(E6/C6,3)=D6,"Yes","No"),"")']];
for (const col of ["E", "F"]) core.getRange(col + "6:" + col + endShares).fillDown();
core.getRange("F6:F" + endShares).conditionalFormats.add("containsText", {text:"No",format:warn});
fmt(core, "C6:C" + endShares);
fmt(core, "D6:D" + endShares, "0.0%");
fmt(core, "E6:E" + endShares);

book.recalculate();
assert.deepEqual(sections.getRange("D6:E" + stop).values,
  data.skills.map(r => [r.numeric, r.sum_printed_sizes]));
assert.deepEqual(sections.getRange("G6:G" + stop).values,
  data.skills.map(r => [r.residual ?? ""]));
assert.deepEqual(core.getRange("F6:F" + endShares).values,
  data.shares.filter(r => r.source === "uf").map(r => [r.compatible_if_integer.length ? "Yes" : "No"]));
const review = await book.inspect({
  kind: "table", range: "Sections!A5:H11", include: "values,formulas", tableMaxRows: 7, tableMaxCols: 8,
});
console.log(review.ndjson.slice(0, 820));
const errors = await book.inspect({
  kind: "match", searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 10 },
});
console.log(errors.ndjson.slice(0, 350));
if (previews) {
  await fs.mkdir(previews, { recursive: true });
  for (const [index, sheet] of sheets.entries()) {
    const range = ["A1:J11", "A1:H14", "A1:H17", "A1:H11", "A1:J14"][index];
    const blob = await book.render({ sheetName: sheet.name, range, scale: 1, format:"png" });
    await fs.writeFile(path.join(previews, sheet.name + ".png"), new Uint8Array(await blob.arrayBuffer()));
  }
}
await fs.mkdir(out, { recursive: true });
const file = await SpreadsheetFile.exportXlsx(book);
await file.save(path.join(out, "journalism-teaching.xlsx"));
