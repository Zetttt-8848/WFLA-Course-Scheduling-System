"""Restore the *final* snapshot and compare every regenerated case, offline."""
import argparse
import hashlib
import json
import zipfile
from collections import defaultdict
from pathlib import Path

from university.benchmark import simulate

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf8", newline="\n")


def normalize(records):
    groups = defaultdict(list)
    for r in records:
        groups[r["id"], r["subject"], r["ref"]].append(r)
        if r["start"]:
            def minutes(t):
                h, m = map(int, t.split(":"))
                return h * 60 + m
            r["minutes"] = minutes(r["end"]) - minutes(r["start"])
            if r["minutes"] <= 0 or not r["days"]:
                raise ValueError("Invalid time")
        elif r["end"] or r["days"]:
            raise ValueError("Incomplete time")
    for rows in groups.values():
        if len({m["course"] for m in rows}) != 1:
            raise ValueError("Ambiguous section")
        for i, r in enumerate(rows, 1):
            r.update(index=i, total=len(rows), complete=all(m["start"] for m in rows))
    return records


def payload():
    spec = read("sources.json")
    records = []
    for line in (HERE / "times.jsonl").read_text(encoding="utf8").splitlines():
        r = dict(zip(spec["columns"], json.loads(line), strict=True))
        if r["note"] is None:
            del r["note"]
        r["url"] = spec["urls"][f"{r['id']}/{r['subject']}"]
        records.append(r)
    return {"schools": read("schools.json"), "detail": normalize(records),
            "benchmark": read("history.json")["benchmark"]}


def population():
    """Use the documented threshold, include ties, reject divergent name mappings."""
    rank = read("ranking.json")
    data = read("schools.json")
    by_id = {r["school_id"]:r for r in rank["ranks"]}
    if (len(by_id) != len(rank["ranks"]) or len({s["domain"] for s in data}) != len(data)
            or set(by_id) != {s["domain"] for s in data}):
        raise ValueError("Missing or duplicate school")
    for s in data:
        r = by_id[s["domain"]]
        if not s["rank"] == r["forward"] == r["preps"]:
            raise ValueError(f"Rank differs: {s['domain']}")
    return [s for s in data if s["rank"] <= rank["threshold"]]


def regression(data, dest):
    dest.mkdir(exist_ok=True, parents=True)
    results = simulate(data["detail"], dest)
    if results != data["benchmark"]:
        raise ValueError("Historic totals diverged")
    for filename, expected in read("history.json")["cases"].items():
        if hashlib.sha256((dest / filename).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Witness rows differ in {filename}")
    write(dest / "benchmark.json", results)
    return sum(r["cases"] for r in results)


def build(dest, quick=False):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    data = payload()
    population()
    write(dest / "payload.json", data)
    write(dest / "plus_notes.json", read("sources.json")["other"])
    write(dest / "schools.json", data["schools"])
    write(dest / "meetings.json", data["detail"])
    template = (HERE / "explorer.html").read_text(encoding="utf8")
    if template.count("__DATA__") != 1:
        raise ValueError("Invalid template")
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (dest / "explorer.html").write_text(template.replace("__DATA__", raw), encoding="utf8")
    from .workbook import report
    report(data, dest / "baseline.xlsx")
    if not quick:
        count = regression(data, dest / "experiment")
        print(count, "legacy time-only cases, exact match including selected section IDs")
        with zipfile.ZipFile(dest / "research-kit.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for name in ("README.md", "timetable.py", "benchmark.py", "plan.py",
                         "sample.json", "test_timetable.py"):
                z.write(HERE.parent / name, name)
            for name in ("schools.json", "meetings.json"):
                z.write(dest / name, name)
            for name in [*read("history.json")["cases"], "benchmark.json"]:
                z.write(dest / "experiment" / name, "results/" + name)
    print("Updated", dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="output/legacy")
    parser.add_argument("--quick", action="store_true", help="skip 4 Cartesian grids and kit")
    opts = parser.parse_args()
    build(opts.out, opts.quick)
