"""Read two complete undergraduate samples. Retain each unit-bearing line exactly once."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import unicodedata
from urllib.parse import urljoin, urlsplit

from ....model import digest, packed, read_json
from ....verify import require
from ...reach15 import ordinal, usc
from .. import index

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "line_facts.json"
DEGREES = ("BArch", "BSAS")
SHA256 = "452a9e82f28725be4d9881572cb7008db1c783416a2b3130c050ded03285db8d"


def labels(text):
    """Only punctuation, spacing, case and typographic variants may differ."""
    return "".join(x for x in unicodedata.normalize("NFKC", text).casefold() if x.isalnum())


def linked(fragment, plain, courses):
    paths = []
    for href in re.findall(r'href\s*=\s*"([^"]+)"', fragment, re.I):
        address = urlsplit(urljoin(index.HOST, href))
        if (address.scheme, address.netloc) != ("https", "arch.usc.edu") or not address.path.startswith("/courses/"):
            continue
        require(not address.query and not address.fragment, "ambiguous linked course path")
        paths.append(address.path.removeprefix("/courses/"))
    if not paths:
        return None
    slug, = paths
    require(re.fullmatch(r"[a-z0-9-]+", slug), "unexpected school course slug")
    found = [c for c in courses if c.get("slug") == slug]
    require(len(found) <= 1, "duplicate course metadata at the same path")
    token = re.match(r"^(?:ARCH\s+)?(\d{3}[a-z]*)\b", plain, re.I)
    require(token, "printed number missing by course link")
    name = re.split(r"\(\d+(?:[-–]\d+)?\s+units?\)", plain[token.end():], flags=re.I)[0]
    item = found[0] if found else {}
    return dict(printed=token[1], path=slug, index_number=item.get("number"), index_units=item.get("units"),
                title_match=labels(item["name"]) == labels(name) if item else None)


def capture(stream, known):
    """Verify the two original degrees and the course array before reading individual lines."""
    prefix = stream.read(index.PREFIX)
    courses, signature = index.course_index(prefix)
    require(signature == index.INDEX_HASH, "changed course array")
    slug = known["source"].rsplit("/", 1)[-1]
    page, sha = usc.object_from_page(index._ReusePrefix(prefix, stream), slug=slug, title=known["title"])
    require(sha == known["page_object_sha256"] and ordinal.read_plan(page, known) == known["terms"],
            "changed edition, program, or semester units")
    track, = [b for b in page["blocks"].values() if b["name"] == "curriculum-track"]
    facts = []
    for term, fields in zip(known["terms"], track["content"]["rows"], strict=True):
        number = 0
        for fragment in re.split(r"</p>|<br\s*/?>|</li>", fields["content"], flags=re.I):
            plain = ordinal.norm(fragment)
            if not plain or plain.startswith("*"):
                continue
            matches = re.findall(r"\((\d+)(?:[-–](\d+))?\s+units?\)", plain, re.I)
            require(matches and len(set(matches)) == 1, "uncertain unit range")
            one, two = matches[0]
            number += 1
            fact = dict(year=term["year"], semester=term["semester"], line=number,
                        minimum=int(one), maximum=int(two or one), choice=bool(re.search(r"\bor\b", plain, re.I)),
                        course=linked(fragment, plain, courses))
            if not fact["course"] and re.search(r'href="[^"]*/courses/', fragment, re.I):
                label = re.match(r"^(\d{3}[a-z]*)\b", plain, re.I)
                require(label, "unidentified non-school course target")
                # Keep only the printed number. Never fetch, rewrite or publish the rejected address.
                fact["excluded_printed_number"] = label[1]
            facts.append(fact)
    return dict(program=known["program_id"], degree=known["degree"], source=known["source"],
                page_sha256=sha, index_sha256=signature, lines=facts)


def plans():
    return [known for known in ordinal.verify() if known["degree"] in DEGREES]


def check(rows):
    require(tuple(row["degree"] for row in rows) == DEGREES, "wrong degree scope")
    for row, known in zip(rows, plans(), strict=True):
        require(row["program"] == known["program_id"] and row["source"] == known["source"] and
                row["page_sha256"] == known["page_object_sha256"] and row["index_sha256"] == index.INDEX_HASH,
                "school or release mismatch")
        keys = []
        for term in known["terms"]:
            y, s = term["year"], term["semester"]
            entries = [r for r in row["lines"] if (r["year"], r["semester"]) == (y, s)]
            actual = Counter((r["minimum"], r["maximum"]) for r in entries)
            expected = Counter({(lo, hi): n for lo, hi, n in term["unit_groups"]})
            require(actual == expected and sum(e["choice"] for e in entries) == term["alternatives"],
                    "changed semester groups")
            keys.extend((y, s, i) for i in range(1, len(entries)+1))
        require(keys == [(r["year"], r["semester"], r["line"]) for r in row["lines"]],
                "missing or repeated line")
        for r in row["lines"]:
            item = r["course"]
            if item:
                require(re.fullmatch(r"[a-z0-9-]+", item["path"]) and
                        re.fullmatch(r"\d{3}[a-zA-Z]*", item["printed"]), "invalid linked course")
    require(sum(len(row["lines"]) for row in rows) == 74, "wrong line count")
    return rows


def verify():
    rows = read_json(INPUT)
    require(digest(packed(rows).encode()) == SHA256, "changed numeric observations")
    return check(rows)


def online():
    """Read each original school program page once without navigating sublinks."""
    from time import sleep
    result = []
    for plan in plans():
        if result:
            sleep(3)
        result.append(usc.read_public_page(plan["source"], lambda stream: capture(stream, plan)))
    return check(result)
