"""Feed real CSV bytes from the standalone HTML engine to the Python day-pair analysis."""
import json
from pathlib import Path
import shutil
import subprocess

import pytest

from scenario.pairs import evaluate, read_log


ROOT = Path(__file__).resolve().parents[1]
ENGINE = r"""
const html = require("node:fs").readFileSync("WFLA_Corridor_Log.html", "utf8");
const script = html.match(/<script id="engine">([\s\S]+?)<\/script>/)[1];
const log = require("node:vm").runInNewContext(script + "\nLogbook;", Object.create(null));
function manual(record) {
  const rows = log.analyze(record).groups.map(group => group.map(String));
  return {...record, mode:"30s", rows};
}
const sample = log.example();
Object.assign(sample.meta, {route:'路线, "乙"', notes:'双人复核\n"试记", A', last_handoff:"11:45:30"});
const files = {raw:log.csv(sample), manual:log.csv(manual(sample))};
const guarded = log.example();
Object.assign(guarded.meta, {point:"@M",route:"'+001",pair:"+A",plan:"=1+2",timetable:"-v2",
  left_ref:"＠西",right_ref:"＝东",notes:"  =备注",stopped:"1",stop_reason:"＋模拟中止"});
files.guarded = log.csv(guarded);
for (const mode of ["10s","30s"]) {
  const record = mode === "10s" ? log.example() : manual(log.example());
  const original = record.rows[1][1];
  record.rows[1][1] = "?";
  files[mode+"-missing"] = log.csv(record);
  Object.assign(record.meta, {stopped:"1", stop_reason:"观察中止，已报告"});
  files[mode+"-partial-stop"] = log.csv(record);
  record.rows[1][1] = original;
  files[mode+"-full-stop"] = log.csv(record);
}

// Construct four independent sheets per pair. Only the published p.13 differences
// matter here. The absolute neighbor times and zero side counts are test fixtures.
const cases = [[100,60,0],[70,50,10],[60,70,0],[90,50,30],[80,50,0]];
cases.forEach(([before,after,neighborDelta],i) => {
  for (const trial of [false,true]) for (const neighbor of [false,true]) {
    const record = log.example(), pair = "ABCDE"[i];
    const j = neighbor ? 20+(trial ? neighborDelta : 0) : (trial ? after : before);
    record.rows.forEach((row,k) => { row.fill("0"); if (k<j/10) row[2]="2"; });
    const date = "2026-11-"+String(2+i+(trial ? 7 : 0)).padStart(2,"0");
    Object.assign(record.meta, {date,pair,plan:trial ? "乙" : "甲",point:neighbor ? "N" : "M",
      arm:trial ? "trial" : "baseline",role:neighbor ? "neighbor" : "main",bell:"12:00:00",
      last_handoff:trial && pair==="D" ? "12:07:00" : "12:05:00",
      late_classes:"0",extra_minutes:"0",rework:"0"});
    files[pair+record.meta.arm+record.meta.point] = log.csv(neighbor ? manual(record) : record);
    if (pair==="A" && !trial && neighbor) {
      record.meta.plan = "丙";
      files.wrong_plan = log.csv(record);
    }
  }
});
process.stdout.write(JSON.stringify(files));
"""


@pytest.fixture(scope="module")
def files():
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed to run the actual browser CSV exporter")
    result = subprocess.run([node, "-e", ENGINE], cwd=ROOT, capture_output=True, timeout=20)
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
    return {k: v.encode("utf-8") for k, v in json.loads(result.stdout).items()}


def test_example_and_manual_have_identical_profiles(files):
    raw = read_log(files["raw"])
    assert raw == read_log(files["manual"])
    assert raw["route"] == '路线, "乙"'
    assert raw["notes"] == '双人复核\n"试记", A'
    assert raw["source"] == "synthetic" and raw["j"] == 100 and raw["last"] == 330
    assert raw["counts"] == dict(C=7, B=18, U=20, D=10, H=8, S=6, L=42, R=26)
    result = evaluate([raw])
    assert not result["pairs"] and len(result["excluded"]) == 1
    assert len(result["profiles"]) == 1
    profile = result["profiles"][0]
    assert profile["基线天数"] == 1 and profile["0"] == 3 and profile["-120"] == 0


def test_spreadsheet_protection_is_reversed_exactly_once(files):
    text = files["guarded"].decode("utf-8-sig")
    assert '"\'=1+2"' in text and '"\'\'+001"' in text
    day = read_log(files["guarded"])
    assert (day["point"], day["route"], day["pair"], day["plan"]) == ("@M", "'+001", "+A", "=1+2")
    assert (day["timetable"], day["view"]) == ("-v2", ("＠西", "＝东"))
    assert day["notes"] == "  =备注" and day["reason"] == "＋模拟中止"


def test_wrong_neighbor_plan_and_corrupted_summary_are_rejected(files):
    with pytest.raises(ValueError, match="方案"):
        evaluate([read_log(files["AbaselineM"]), read_log(files["wrong_plan"])])
    # Drop just the cart field, leaving the other seven summary values present.
    corrupt = files["raw"].replace(b'"-120","0",', b'"-120","",', 1)
    with pytest.raises(ValueError, match="部分"):
        read_log(corrupt)


@pytest.mark.parametrize("mode", ["10s", "30s"])
@pytest.mark.parametrize("status", ["missing", "partial-stop", "full-stop"])
def test_incomplete_or_stopped_day_is_never_a_zero_baseline(files, mode, status):
    day = read_log(files[f"{mode}-{status}"])
    assert day["j"] is None and all(x is None for x in day["counts"].values())
    assert day["bins"].count(None) == (0 if status == "full-stop" else 1)
    result = evaluate([day])
    assert result["excluded"] and not result["pairs"] and not result["profiles"]
    if status == "missing":
        assert not result["risks"]
    else:
        assert len(result["risks"]) == 1 and "观察中止，已报告" in result["risks"][0]


def test_five_pairs_keep_the_neighbor_and_last_handoff_penalties(files):
    days = [read_log(files[pair + arm + point])
            for pair in "ABCDE" for arm in ("baseline", "trial") for point in "MN"]
    limits = dict(minimum_pairs=5, improvement=20, neighbor=10, last=0, late=0, work=0)
    result = evaluate(days, limits)
    assert len(result["days"]) == 20 and not result["excluded"]
    assert [p["差值秒"] for p in result["pairs"]] == [-40, -20, 10, -40, -30]
    assert (result["improved"], result["median"], result["low"], result["high"]) == (4, -30, -40, 10)
    d = result["pairs"][3]
    assert (d["配对"], d["邻点变化秒"], d["末班变化秒"]) == ("D", 30, 120)
    assert len(result["warnings"]) == 2 and all("D" in s for s in result["warnings"])
    assert len(result["profiles"]) == 2 and all(p["基线天数"] == 5 for p in result["profiles"])
