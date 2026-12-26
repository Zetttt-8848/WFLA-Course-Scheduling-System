"""Cornell-specific validation. Select a single projection for each exact program, degree and URL suffix."""
from collections import defaultdict

from . import parse
from ..illinois.proof import save, load, seals
from ...model import digest
from ...plans.collect import candidates
from ...verify import require

QUERIES = {1: '"Program Requirements"', 2: '"Course" "Credits"', 3: '"Plan of Study Grid"',
           11: '"Program Requirements"'}
OMITTED = parse.ROOT + "business-analytics-bana-ms/"


def directory():
    rows = candidates(parse.SCHOOL)
    by_url = {x["url"]: x for x in rows}
    require(len(rows) == len(by_url), "ambiguous Cornell listing")
    return by_url


def valid(hit, ref):
    u = ref["url"]
    profile = hit["profile"]
    src = hit["url"].removesuffix("index.html")
    return (profile in QUERIES and src == (u if profile < 10 else u.replace(parse.ROOT, parse.ALT, 1))
            and ref["name"] == hit["title"] and hit["via"] == u and u.startswith(parse.ROOT))


def chosen(rows):
    directory_rows = directory()
    choices = defaultdict(list)
    for hit in rows:
        u = hit["via"]
        if u not in directory_rows or u == OMITTED or not valid(hit, directory_rows[u]):
            continue
        if not any(r[1] == "program" for r in hit["fields"]):
            continue
        data = parse.parse(hit["fields"])
        plans = data["plans"]
        terms = [t for p in plans for t in p["terms"]]
        labels = {c for r in data["rules"] if r["kind"] != "embedded" for c in r["codes"]}
        key = (len({(t["year"], t["season"]) for t in terms}), len(labels),
               len(data["classifications"]), len(data["rules"]), len(data["quantities"]), -hit["profile"])
        choices[u].append((key, hit))
    for u in sorted(choices):
        yield max(choices[u], key=lambda pair: pair[0])[1]


def rebuild(root):
    """Inputs: PROFILE/SHA256(exact source URL).txt, header, metadata, then body text."""
    def rows():
        for profile in QUERIES:
            for path in sorted((root / str(profile)).glob("*.txt")):
                hit = parse.parse_hit(path.read_text(encoding="utf8"), profile)
                require(digest(hit["url"].encode()) == path.stem, "unexpected filename")
                yield hit
    yield from chosen(rows())
