// Exercise the exact self-contained code shipped with the offline HTML.
import {readFileSync} from "node:fs";
import {test} from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";

const page = readFileSync(new URL("../WFLA_Corridor_Log.html", import.meta.url), "utf8");
const script = page.match(/<script id="engine">([\s\S]+?)<\/script>/)[1];
const {blank,blankRows,example,checkRow,analyze,csv,restore,compare} =
  vm.runInNewContext(script + "\nLogbook;", Object.create(null));
const copy = value => JSON.parse(JSON.stringify(value));

function halfMinute(state) {
  const rows = analyze(state).groups.map(values => values ? values.map(String) : Array(8).fill(""));
  return {...state, mode:"30s", rows};
}

test("p. 6 profiles, p. 21 totals and 30-second manual entry agree", () => {
  const state = example();
  const {groups,stats,dual} = analyze(state);
  assert.deepEqual(copy(groups.map(g => g[0])), [0,1,3,2,1,0,0,0,0,0,0,0,0,0]);
  assert.deepEqual(copy(groups.map(g => g[1])), [0,1,2,3,3,3,3,2,1,0,0,0,0,0]);
  assert.deepEqual(copy(groups.map(g => g[3])), [0,0,0,0,1,3,2,2,1,1,0,0,0,0]);
  assert.deepEqual(copy(stats),{J:100,occupied:200,overlap:80,boxes:130,single:60,crossings:68});
  assert.equal(dual,11);
  const manual = analyze(halfMinute(state));
  assert.deepEqual(manual.stats,stats);
  assert.equal(manual.dual,null);
});

test("p. 9 example and strict same-cell intersection", () => {
  const state = blank();
  state.rows.splice(0,3,["1","0","2","0","0"],["1","1","1","2","0"],["0","1","0","1","3"]);
  assert.deepEqual(copy(analyze(state).groups[0]), [2,2,3,1,1,1,3,3]);
  state.rows.splice(0,3,["1","0","0","0","0"],["0","0","2","0","0"],["0","0","2","1","0"]);
  assert.deepEqual(copy(analyze(state).groups[0]), [1,0,1,1,0,0,1,0]);
});

test("all combinations of cart, boxes, wait and movement in a three-cell interval are accepted", () => {
  const readings = [];
  for (const c of [0,1]) for (const b of [0,1]) for (const w of [0,1,2]) {
    for (const n of [0,1]) readings.push(checkRow([c,b,w,n,0].map(String),"10s").counts);
  }
  for (const a of readings) for (const b of readings) for (const c of readings) {
    const counts = a.map((x,i) => x+b[i]+c[i]);
    assert.deepEqual(checkRow(counts.map(String),"30s").counts,counts);
  }
});

test("missing values erase the whole half minute, never become zero", () => {
  for (const x of ["","?"]) {
    const state = example();
    state.rows[41][4] = x;
    const result = analyze(state);
    assert.equal(result.valid,13);
    assert.equal(result.groups[13],null);
    assert.equal(result.stats,null);
    const saved = csv(state);
    assert.ok(saved.includes('"270",'+'"",'.repeat(8)));
    assert.deepEqual(restore(saved),state);
  }
  assert.equal(analyze(blank()).valid,0);
  const allZero = blank();
  allZero.rows.forEach(row => row.fill("0"));
  assert.equal(analyze(allZero).stats.J,0);
  allZero.rows.forEach(row => { row[2]="2"; });
  assert.equal(analyze(allZero).stats.J,420);
  allZero.meta.stopped = "1";
  allZero.meta.stop_reason = "已报告";
  assert.equal(analyze(restore(csv(allZero))).stats,null);
});

test("manual impossible unions, intersections, waits and crossings are rejected", () => {
  for (const row of [
    [3,2,1,0,0,0,1,1], [1,1,3,0,0,0,1,1], [0,0,0,2,1,0,0,0], [1,2,3,2,1,0,0,0],
    [1,0,1,0,1,2,0,0], [0,0,0,3,0,1,0,0], [0,0,0,3,0,0,1,0], [4,0,0,0,0,0,0,0]
  ]) assert.ok(checkRow(row.map(String),"30s").error);
  for (const x of ["0.1","-1","1e2","2+3"," 2","00","3 ","1\n","<img>","NaN"]) {
    assert.ok(checkRow(["0","0","2",x,"0"],"10s").error);
  }
  const bad = blank();
  bad.rows[0][0] = "2";
  assert.throws(() => csv(bad));
});

test("round-trip UTF-8, quotes, newlines, spreadsheet formula guards and partial rows", () => {
  const state = {...blank(),mode:"30s",rows:blankRows("30s")};
  Object.assign(state.meta,{date:"2024-02-29",route:"'1",point:"=1+2",notes:'甲,"乙"\n丙',bell:"11:30:00"});
  state.rows[0] = ["2","?","","","","","3",""];
  const text = csv(state);
  assert.equal(text.charCodeAt(0),0xfeff);
  assert.ok(text.includes("\"'=1+2\""));
  assert.deepEqual(copy(restore(text)),copy(state));
  assert.deepEqual(copy(restore(text.slice(1).replaceAll("\r\n","\n").trimEnd())),copy(state));
  state.meta.date = "2025-02-29";
  assert.throws(() => csv(state));
});

test("CSV import rejects tampered raw data, totals, clocks, time sequence and metadata", () => {
  const text = csv(example());
  for (const [original,replacement] of [
    ['"start_s"','"x"'], ['"synthetic"','"field"'], ['"-90"','"-120"'],
    ['"270","0"','"270","1"'], ['"[[""0""','"[[""1""'],['"11:40:00"','"29:99:99"']
  ]) {
    assert.ok(text.includes(original));
    assert.throws(() => restore(text.replace(original,replacement)));
  }
  assert.throws(() => restore(text+"extra"));
  assert.throws(() => restore(text.slice(0,-3)));
  assert.throws(() => restore(text.repeat(100)));
});

test("independent observers compare only jointly complete, aligned cells", () => {
  const a = example(), b = example();
  b.rows[0][0] = "1";
  b.rows[0][2] = "2";
  a.rows[5][4] = "?";
  b.rows[7][3] = "";
  assert.deepEqual(copy(compare(a,b)),{diff:[{i:0,keys:["C","wait"]}],missing:[5,7],valid:40});
  assert.throws(() => compare(a,halfMinute(b)));
  assert.throws(() => compare(a,blank()));
  assert.throws(() => compare(blank(),blank()));
  b.meta.stopped = "1";
  assert.throws(() => compare(a,b));
  b.meta.stopped = "0";
  b.meta.bell = "11:38:00";
  assert.throws(() => compare(a,b));
});

test("numeric bounds agree with downstream paired-day reader", () => {
  const state = example();
  state.rows.slice(0,3).forEach(r => { r[3] = "1000000"; });
  assert.equal(analyze(restore(csv(halfMinute(state)))).groups[0][6],3000000);
  state.rows[1][3] = "1000001";
  assert.throws(() => csv(state));
  state.rows[1][3] = "0";
  state.meta.extra_minutes = "1000001";
  assert.throws(() => csv(state));
});
