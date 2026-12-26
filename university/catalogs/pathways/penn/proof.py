"""Review a local set of public Penn catalog hits, using only exact title + URL matches."""
from collections import defaultdict

from . import parse
from ..illinois.proof import save, load, seals  # campus-neutral shard format and CRLF checksums
from ...model import digest
from ...plans.collect import candidates
from ...verify import require

QUERIES = {
    1: '"Fall of 2026" "Course Units"',
    2: '"Plan of Study" "Year"',
    3: '"{directory_title}" "Course Units"',
    4: 'Course Units',
    5: '"Plan of Study Grid" "Fourth Year"',
    6: '"sample" "degree requirements" "fall"',
    7: '"Plan of Study Grid"',
    8: '"Sample Plan of Study" "Fall"',
    9: '"Degree Requirements" "Plan of Study Grid"',
    10: '"Plan of Study Grid" "Freshman"',
}


def directory():
    return {r["program_id"]: r for r in candidates(parse.SCHOOL)}


def valid(row, ref):
    return (row["title"] == ref["name"] and row["via"] == ref["url"]
            and row["source"].removesuffix("index.html") == row["via"]
            and row["source"].startswith(parse.ROOT) and row["profile"] in QUERIES
            and row["cohort"] in {None, parse.COHORT, "2026-27"}
            and all(type(i) is int and i > 0 and k in parse.POLICIES for i, k in row["policies"]))


def chosen(hits):
    refs = {u["url"]: u for u in directory().values() if u["url"].startswith(parse.ROOT)}
    by_url = defaultdict(list)
    for row in hits:
        ref = refs.get(row["via"])
        if not ref or not valid(row, ref):
            continue
        result = parse.parse_hit(row)
        plans = result["plans"]
        rank = (sum(p["ordered_eight"] for p in plans), sum(p["verified_cu"] for p in plans),
                sum(len(p["terms"]) for p in plans), -sum(p["kind"] == "fragment" for p in plans),
                bool(row["cohort"]), len(result["rules"]), -row["profile"])
        rules = (len({c for r in result["rules"] for c in r["codes"]}), len(result["rules"]),
                 bool(row["cohort"]), -row["profile"])
        by_url[row["via"]].append((row, rank, rules))
    for url, choices in sorted(by_url.items()):
        main = max(choices, key=lambda t: t[1])[0]
        other = max(choices, key=lambda t: t[2])[0]
        # Policy references stay attached to their own source and projection.
        observed, locators = set(), []
        for source in [main] + sorted([v[0] for v in choices], key=lambda v: v["profile"]):
            for i, k in source["policies"]:
                if k not in observed:
                    locators.append([source["source"], source["profile"], i, k])
                    observed.add(k)
        yield {"url": url, **main, "rules_source": other if other != main else None,
               "policy_locators": sorted(locators)}


def rebuild(root):
    """Files PROFILE/SHA256(directory URL).txt contain one result each. No network or raw text redistribution."""
    def hits():
        for profile in QUERIES:
            for filename in sorted((root / str(profile)).glob("*.txt")):
                raw = filename.read_text(encoding="utf8")
                url = raw.splitlines()[0].rsplit(" (", 1)[-1].removesuffix(")").removesuffix("index.html")
                require(filename.stem == digest(url.encode()), "input filename")
                yield parse.index_hit(raw, via=url, profile=profile)
    yield from chosen(hits())
