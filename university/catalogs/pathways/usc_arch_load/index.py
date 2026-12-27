"""Inspect only the public USC course index and the specified BSA+IT plan."""
from __future__ import annotations

import codecs
import gzip
import io
import json
from pathlib import Path
import re
from time import sleep
from urllib.request import Request, build_opener

from ...model import digest, packed, read_json
from ...verify import require
from ..reach15 import fall, ordinal, usc

ROOT = Path(__file__).resolve().parent
OBSERVATIONS = ROOT / "observations.json"
CHECKS = ROOT / "example_checks.json"
HOST = "https://arch.usc.edu/courses/"
INDEX_HASH = "013901380c6c5b37ced8c3150b016972c22108b7981266a769b2f3bd1ef58290"
FACT_HASH = "124b514d67c3c3582a43ecd6282e92ba2524e77349a806c4ab222dca449c892a"
CHECK_HASH = "01cdcc42df897ef193246eefe591e7e3dd65e3b9f92e996bf597f4d5d26300ee"
PREFIX = 640 * 1024


def course_index(prefix):
    """The public Angular response begins with a shared array, even on a course page."""
    require(0 < len(prefix) <= PREFIX, "invalid index prefix")
    start = re.search(rb'<script\b(?=[^>]*\bid="usc-arch-state")(?=[^>]*\btype="application/json")[^>]*>',
                      prefix, re.I)
    require(start, "USC course index missing")
    raw = prefix[start.end():].split(b"</script", 1)[0]
    decoded = codecs.getincrementaldecoder("utf-8")().decode(raw, final=False)
    view = re.sub(r"&([qsgla]);", lambda m: dict(q='"', s="'", g=">", l="<", a="&")[m[1]], decoded)
    marker = '"courses":'
    require(marker in view and view.startswith('{"data":{'), "course array missing")
    branch = view.split(marker, 1)[1]
    entries, end = json.JSONDecoder().raw_decode(branch)
    require(type(entries) is list and all(type(x) is dict for x in entries), "course list expected")
    return entries, digest(branch[:end].encode())


class _ReusePrefix:
    """Read a bounded response once. Do not save the site's HTML to disk."""
    def __init__(self, prefix, stream):
        self.first = io.BytesIO(prefix)
        self.stream = stream

    def read(self, count):
        chunk = self.first.read(count)
        return chunk + self.stream.read(count - len(chunk)) if len(chunk) < count else chunk


def fetch_plan(stream):
    prefix = stream.read(PREFIX)
    rows, signature = course_index(prefix)
    page, program_hash = usc.object_from_page(_ReusePrefix(prefix, stream))
    require(program_hash == usc.PAGE_OBJECT and fall.page_numbers(page) == fall.NUMBERS,
            "plan differs from the release 15 sample")
    return extract(rows, signature, page)


def extract(rows, signature, page):
    sample = usc.verify()
    track, = [b for b in page["blocks"].values() if b["name"] == "curriculum-track"]
    results = []
    for row, term in zip(track["content"]["rows"], sample["terms"], strict=True):
        linked = []
        for fragment in re.split(r"</p>|<br\s*/?>|</li>", row["content"], flags=re.I):
            urls = re.findall(r'href="(https://arch\.usc\.edu/courses/[^"]+)"', fragment, re.I)
            if not urls:
                continue
            url, = urls
            label = ordinal.norm(fragment)
            number = re.match(r"^(\d+[a-z]*)\b", label, re.I)
            units = re.findall(r"\((\d+)\s+units?\)", label, re.I)
            require(number and len(units) == 1, "ambiguous linked line")
            slug = url.removeprefix(HOST)
            item, = [x for x in rows if x.get("slug") == slug]
            seasons = item.get("semesters") or []
            require(type(seasons) is list and all(set(s) == {"semester"} for s in seasons),
                    "course season representation changed")
            linked.append(dict(year=term["year"], semester=term["semester"], printed=number[1].upper(),
                               plan_units=int(units[0]), index_number=item["number"], index_units=item["units"],
                               slug=slug, index_seasons=[s["semester"] for s in seasons],
                               example=term["course_url"] == url))
        results.extend(sorted(linked, key=lambda x: x["printed"]))
    return dict(program=sample["program_id"], plan_sha256=usc.PAGE_OBJECT, index_size=len(rows),
                index_sha256=signature, courses=results)


def check_example(url):
    """Read a direct public link. Equality of the shared array alone cannot verify UI rendering."""
    require(url in {t["course_url"] for t in usc.verify()["terms"]}, "course URL outside the sample")
    req = Request(url, headers={"Accept-Encoding": "gzip"})
    with build_opener(usc.SamePage).open(req, timeout=30) as response:
        require(response.status == 200 and response.geturl() == url and
                response.headers.get_content_type() == "text/html", "unexpected course response")
        coding = response.headers.get("Content-Encoding", "").lower()
        require(coding in ("", "identity", "gzip"), "unsupported response encoding")
        body = gzip.GzipFile(fileobj=response) if coding == "gzip" else response
        rows, signature = course_index(body.read(PREFIX))
        present = [c for c in rows if c.get("slug") == url.removeprefix(HOST)]
        require(signature == INDEX_HASH and len(present) == 1, "course index mismatch")
        return present[0]["number"], present[0]["units"]


def recheck_examples(snapshot):
    for item in snapshot["courses"]:
        if item["example"]:
            sleep(3)
            current = check_example(HOST + item["slug"])
            require(current == (item["index_number"], item["index_units"]), "course metadata changed")


def validate(sample):
    require(sample["index_size"] == 194 and sample["index_sha256"] == INDEX_HASH and
            sample["program"] == usc.PID and sample["plan_sha256"] == usc.PAGE_OBJECT,
            "wrong school index or degree")
    examples = usc.verify()["terms"]
    rows = sample["courses"]
    require(len(rows) == len({r["slug"] for r in rows}) == 21, "expected 21 distinct course links")
    for row in rows:
        require(re.fullmatch(r"[0-9]{3}[a-z]*-[a-z0-9-]+", row["slug"]) and
                row["printed"][:3] == row["index_number"][:3] == row["slug"][:3],
                "invalid ARCH slug or course line")
        require(all(type(row[k]) is int and row[k] > 0 for k in ("plan_units", "index_units"))
                and type(row["example"]) is bool, "invalid unit observations")
        labels = row["index_seasons"]
        # ARCH 229 contains one blank label. It is preserved in the source log.
        require(type(labels) is list and (labels == [""] or
                set(labels) <= {"spring", "summer", "fall"}), "unrecognized course season")
    for term, numbers in zip(examples, fall.NUMBERS, strict=True):
        linked = [r for r in rows if (r["year"], r["semester"]) == (term["year"], term["semester"])]
        require(tuple(r["printed"] for r in linked) == numbers and
                sum(r["plan_units"] for r in linked) <= term["units"], "incomplete or excessive sample")
        picked, = [r for r in linked if r["example"]]
        require(HOST + picked["slug"] == term["course_url"] and picked["printed"] == term["example_number"],
                "inconsistent course example")
    return sample


def verify():
    value = read_json(OBSERVATIONS)
    require(digest(packed(value).encode()) == FACT_HASH, "USC observation facts changed")
    validate(value)
    read_checks(value)
    return value


def read_checks(value):
    log = read_json(CHECKS)
    require(digest(packed(log).encode()) == CHECK_HASH and log["checked"] == "2026-12-27",
            "direct link observation log changed")
    urls = {}
    examples = [row for row in value["courses"] if row["example"]]
    for row, entry in zip(examples, log["observations"], strict=True):
        url = HOST + row["slug"]
        require(entry["url"] == url and entry["status"] == 200 and entry["number"] == row["index_number"] and
                entry["units"] == row["index_units"] and entry["index_size"] == value["index_size"] and
                entry["index_sha256"] == value["index_sha256"], "example response mismatch")
        urls[url] = entry["status"]
    require(len(urls) == 8, "direct checks repeated or missing")
    return urls
