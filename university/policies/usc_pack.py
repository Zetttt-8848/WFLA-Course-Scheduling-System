"""Validate a USC public-field cache and publish dated, checksummed, append-only program shards."""
import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

TERM = "https://classes.usc.edu/term/20263"
INDEX = TERM + "/catalogue/program"
MAX_BYTES = 800 * 1024
PILOT = "engineering"
BASE = Path(__file__).with_name("usc-fall")


def check_index(data):
    if data["source"] != INDEX or set(data) != {"programs", "retrieved", "source"}:
        raise ValueError("Check program index")
    datetime.fromisoformat(data["retrieved"].replace("Z", "+00:00"))
    seen = set()
    for p in data["programs"]:
        if set(p) != {"school", "program", "source"} or not all(
                re.fullmatch(r"[A-Z0-9_-]{1,12}", p[key]) for key in ("school", "program")):
            raise ValueError("Invalid school or program")
        url = f"{TERM}/program/{p['program']}/school/{p['school']}"
        if p["source"] != url or url in seen:
            raise ValueError("Check listed program URL")
        seen.add(url)


def check_page(data, p):
    if set(data) != set(p) | {"displayed_url", "retrieved", "records", "zero_limits", "missing_limits", "aggregate"}:
        raise ValueError("Unexpected page fields")
    if any(data[k] != v for k, v in p.items()) or data["displayed_url"] != p["source"].replace(
            TERM + "/program", INDEX):
        raise ValueError("Program source mismatch")
    datetime.fromisoformat(data["retrieved"].replace("Z", "+00:00"))
    count = {}
    missing, zero = 0, 0
    for item in data["records"]:
        if set(item) != {"course", "also_listed", "rows"} or not item["course"]:
            raise ValueError("Check course shape")
        for code in (item["course"], item["also_listed"]):
            if code is not None and not re.fullmatch(r"[A-Z0-9_-]{1,15} \d+[A-Za-z0-9_-]{0,10}", code):
                raise ValueError("Check course code")
        for row in item["rows"]:
            if set(row) != {"section", "component", "units", "schedule", "limit", "clearance_icon", "place_display"}:
                raise ValueError("Unexpected section fields")
            if (not re.fullmatch(r"\d{5}", row["section"]) or
                    type(row["clearance_icon"]) is not bool or
                    row["place_display"] not in ("sign_in", "empty", "other_not_saved") or
                    row["limit"] is not None and (type(row["limit"]) is not int or row["limit"] < 0)):
                raise ValueError("Check section fields")
            for key, pattern in [
                ("component", r"[a-zA-Z/ .&()-]{1,45}"),
                ("units", r"[\d. ,/-]{1,40}"),
                ("schedule", r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun|TBA|am|pm|[0-9:,. /()-])*"),
            ]:
                if row[key] is not None and not re.fullmatch(pattern, row[key], re.I):
                    raise ValueError("Unrecognized column content")
            if row["section"] not in count:
                count[row["section"]] = row["limit"]
            missing += row["limit"] is None
            zero += row["limit"] == 0
    if data["zero_limits"] != zero or data["missing_limits"] != missing:
        raise ValueError("Review missing or zero limits")
    stats = data["aggregate"]
    if stats is not None:
        if (set(stats) != {"numerator", "denominator", "observations"} or
                not all(type(n) is int and n >= 10 for n in stats.values()) or
                sum(v is not None for v in count.values()) != stats["observations"] or
                sum(v or 0 for v in count.values()) != stats["denominator"]):
            raise ValueError("Review program-level aggregation")


def _json_bytes(data):
    return (json.dumps(data, separators=(",", ":"), sort_keys=True) + "\n").encode("ascii")


def _save(folder, name, data):
    if len(data) > MAX_BYTES:
        raise ValueError("Use smaller shards")
    path = folder / name
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError("Different capture exists. Use a new dated folder")
    else:
        with path.open("xb") as handle:
            handle.write(data)
    return dict(file=name, sha256=sha256(data).hexdigest())


def pack(cache, output, edition):
    if not re.fullmatch(r"[a-z0-9-]+", edition):
        raise ValueError("Check edition key")
    output.mkdir(parents=True, exist_ok=True)
    index = json.loads((cache / "index.json").read_text("utf8"))
    check_index(index)
    included = []
    for p in index["programs"]:
        if edition == PILOT and p["school"] != "ENGV" and p["program"] not in ("MATH", "ENGL", "ECON"):
            continue
        key = p["school"] + "_" + p["program"] + ".json"
        source = cache / key
        if not source.exists():
            if edition == PILOT:
                raise ValueError("Missing pilot page")
            continue
        raw = json.loads(source.read_text("utf8"))
        check_page(raw, p)
        included.append(_save(output, key, _json_bytes(raw)))
    summary = dict(school_id="usc.edu", term="2026-fall", edition=edition,
                   index=_save(output, "index.json", _json_bytes(index)), programs=included)
    return _save(output, "manifest-" + edition + ".json", _json_bytes(summary))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--edition", default=PILOT)
    args = cli.parse_args()
    print(json.dumps(pack(args.cache, args.output, args.edition)))
