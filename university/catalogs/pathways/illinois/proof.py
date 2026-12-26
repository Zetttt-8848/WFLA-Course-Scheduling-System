"""Build a compact, locally reproducible release from reviewed public search hits."""
from collections import defaultdict
from pathlib import Path

from . import parse
from .sequence import parse as sections
from ...model import digest, packed, read_rows, write_rows
from ...plans.collect import candidates
from ...verify import require

QUERIES = {
    1: '"sample sequence" "year" "semester"',
    2: '"Fourth Year" "Total Hours" "2026-2027"',
    3: 'Degree Requirements',
    4: '"sample sequence" "Fourth Year"',
}

INDIVIDUAL = parse.HOST + "las/individual-plans-study/"
SPECIAL = {
    "url": INDIVIDUAL, "title": "Individual Plans of Study, BALAS or BSLAS",
    "locator": "Major Plan of Study Form and minimum graduation hours",
    "normal_major_supporting_hours": [51, 70], "minimum_degree_hours": 120,
    "form_due_before_end_of_semester": 5, "semester_hours_to_date": [60, 75],
}


def directories():
    grouped = defaultdict(list)
    for p in candidates(parse.SCHOOL):
        grouped[p["url"]].append(p)
    return grouped


def canonical(url):
    """Resolve five exact title matches and an index document alias."""
    path = url.removeprefix(parse.HOST).removesuffix("index.html")
    if path == "ahs/kinesiology-bs/.BA/BS":
        path = "ahs/kinesiology-bs/"
    if path in {"eng_aces/computer-science-animal-sciences-bs-mansc/",
                "eng_aces/computer-science-animal-sciences-bs/",
                "eng_aces/computer-science-crop-sciences-bs/",
                "eng_aces/computer-science-crop-sciences-bs-ms/"}:
        path = path.replace("eng_aces/", "aces/")
    return parse.HOST + path


def chosen(sources):
    """Choose one intact projection each for rules and examples, never splice terms."""
    directories_set = {canonical(u) for u in directories()}
    choices = defaultdict(list)
    for source in sources:
        key = canonical(source["url"])
        if not any(key.startswith(d) for d in directories_set):
            continue
        if not source["fields"]:
            continue
        evidence = sections(source["fields"])
        candidates = evidence["plans"]
        ranked = [p for p in candidates if p["sample"]] or candidates
        terms = [t for p in ranked for t in p["terms"]]
        score = (any(p["sample"] for p in ranked), len(terms),
                 sum(t["balance"] == "exact" for t in terms),
                 sum(p["hours"] is not None for p in ranked), len(source["fields"]))
        rules = evidence["rules"]
        rule_score = len({c for row in rules for c in row["codes"]}), len(rules)
        choices[key].append((score, rule_score, source))
    for key, hits in sorted(choices.items()):
        main = max(hits, key=lambda t: t[0])[2]
        best = max(hits, key=lambda t: t[1])
        second = best[2] if best[1][0] and best[2] != main else None
        require(not second or second["title"] == main["title"], "title mismatch")
        yield {**main, "rules_source": second}


def rebuild(root):
    """Expect one UTF-8 text hit per input, named with the full directory URL digest.

    Hit line 1 is the full title and URL, line 2 metadata, subsequent lines body.
    Optional parallel .url file names the original university URL in the query.
    Incomplete or different editions can be staged separately for review. No
    direct network request or publication of body text occurs here.
    """
    def inputs():
        for profile in range(1, 5):
            for path in sorted((root / str(profile)).glob("*.txt")):
                text = path.read_text(encoding="utf8")
                url = text.splitlines()[0].rsplit(" (", 1)[-1].removesuffix(")")
                require(path.stem == digest(url.encode("utf8")), "mismatched input")
                via = path.with_suffix(".url")
                source = parse.extract(text, url, profile=profile)
                yield {**source, "via": via.read_text(encoding="utf8").strip() if via.is_file() else url}
    yield from chosen(inputs())


def save(folder, sources):
    require(not folder.exists(), "choose a new folder")
    folder.mkdir(parents=True)
    seen, group, used, no = set(), [], 0, 0
    for record in sources:
        size = len(packed(record).encode()) + 1
        require(record["url"] not in seen and size < 420000, "duplicate or oversized record")
        seen.add(record["url"])
        if used + size > 420000:
            no += 1
            write_rows(folder / f"fields-{no:02d}.jsonl", group)
            group, used = [], 0
        group.append(record)
        used += size
    if group:
        write_rows(folder / f"fields-{no+1:02d}.jsonl", group)


def load(folder):
    for part in sorted(Path(folder).glob("fields-*.jsonl")):
        yield from read_rows(part)


def seals(folder):
    return {f.name: digest(f.read_bytes().replace(b"\r\n", b"\n")) for f in sorted(folder.glob("fields-*.jsonl"))}
