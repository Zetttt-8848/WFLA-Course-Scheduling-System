"""External diagnostic only. Two versions of one Purdue study, no progress rows."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

from .access_check import obtain
from ..relocations.review import require

PAPERS = {
    "IZA": ("https://docs.iza.org/dp16859.pdf",
            "e6d49de37518ba17c69eb3f7c3ed72a814951108da255a4b100d1b92dec25c17", 60),
    "AEA": ("https://www.aeaweb.org/conference/2025/program/paper/Y5Z9YibH",
            "8de85e1318c8feca3e26c1fdb435424344247e989fc5765b65ae5c39b116f2eb", 61),
}
# Page totals only. No person, title, course or individual request records are stored.
APPENDIX = ((120, 31879, 14769), (72, 11687, 5233))
DOC = Path(__file__).resolve().with_name("EXTERNAL.md")


def compatible(n, hundredths):
    """Integer numerator bounds when an average rounds half up to two decimals."""
    require(type(n) is int and n > 0 and type(hundredths) is int and hundredths >= 0,
            "Invalid sample size or mean")
    lo = max(0, ((2 * hundredths - 1) * n + 199) // 200)
    hi = ((2 * hundredths + 1) * n - 1) // 200
    require(lo <= hi, "Rounded mean has no integer solution")
    return lo, hi


def summary():
    total, analyzed, any_loss, no_loss = 8566, 7646, 4241, 3405
    require(total - sum([213, 108, 588, 5, 6]) == analyzed == any_loss + no_loss,
            "Study cohorts do not reconcile")
    a, b = compatible(analyzed, 67), compatible(any_loss, 120)
    common = (max(a[0], b[0]), min(a[1], b[1]))
    require(common[0] <= common[1], "Means disagree")
    rows, requests, losses = map(sum, zip(*APPENDIX))
    return dict(rows=rows, requests=requests, losses=losses,
                full_people=compatible(total, 51), full_losses=compatible(total, 62),
                analysis_losses=common, observed_share=100 * any_loss / analyzed)


def text_pairs(text):
    lines = text.split("Shutouts\n")[-1].strip().splitlines()[:-1]
    require(lines and len(lines) % 3 == 0, "Unexpected text table")
    require(all(not title.isdigit() for title in lines[::3]), "Unexpected numeric title")
    return [(int(r), int(s)) for r, s in zip(lines[1::3], lines[2::3])]


def layout_pairs(words):
    """Second reading by rotated page coordinates. Exclude numbers in titles and page footers."""
    labels = [(s, x, (a+b)/2) for x, a, _, b, s, *_ in words if s in {"Requests", "Shutouts"}]
    require([z[0] for z in labels] == ["Requests", "Shutouts"]*3, "Missing column label")
    pairs = {}
    for x, y, _, b, token, *_ in words:
        if not token.isdigit() or x <= labels[0][1]:
            continue
        # 'Requests' is the second word in the centered header 'Course Requests'.
        distances = [abs((y+b)/2 - v - (13 if name == "Requests" else 0))
                     for name, _, v in labels]
        if min(distances) > 1:
            continue
        i = distances.index(min(distances))
        pair = pairs.setdefault((round(x, 1), i//2), [None, None])
        require(pair[i % 2] is None, "Repeated numeric cell")
        pair[i % 2] = int(token)
    require(all(None not in v for v in pairs.values()), "Incomplete pair")
    return [tuple(v) for v in pairs.values()]


def verify(name, raw):
    import pymupdf

    _, fingerprint, first = PAPERS[name]
    require(sha256(raw).hexdigest() == fingerprint, "Different paper edition")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        def page(n):
            return " ".join(doc[n-1].get_text().split())

        text = page(33 if name == "IZA" else 32)
        require("8,566 7,646 4,241 3,405" in text and "0.62 0.67 1.20 0.00" in text
                and "Any shutouts 0.51 0.55" in text, "Different Table 1")
        require("15,112 student-course observations in 241" in page(8 if name == "IZA" else 6),
                "Different text count")
        if name == "AEA":
            require("Observations 15,121 15,121 15,121" in page(33)
                    and "Observations 15,184 6,566 8,618" in page(42), "Different table bases")
        counts = Counter()
        for offset, expected in enumerate(APPENDIX):
            p = doc[first + offset - 1]
            pairs = text_pairs(p.get_text())
            require(Counter(pairs) == Counter(layout_pairs(p.get_text("words"))),
                    "Text order and layout disagree")
            require(all(0 <= s <= r for r, s in pairs), "Invalid course totals")
            require((len(pairs), *map(sum, zip(*pairs))) == expected, "Different Appendix B totals")
            counts.update(pairs)
        return counts


def report():
    r = summary()
    a, b = r["full_people"]
    lo, hi = r["full_losses"]
    s, t = r["analysis_losses"]
    return f"""# External diagnostic · Purdue, fall 2018

Reviewed 2026-12-29. Purdue is outside the project population. This diagnostic contributes
zero school results or progress rows. The [March IZA paper]({PAPERS["IZA"][0]}) and
[September conference paper]({PAPERS["AEA"][0]}) are two 2024 editions of *College Course
Shutouts*. They describe one study. The [university account](https://www.rcac.purdue.edu/news/6954)
also describes research simulations using registration preferences. Simulation runs supply
no additional observed cohorts.

## Check the unit before interpreting a percentage

The conference paper covers first-year entry. PDF pages 6–7 describe up to nine ranked
preferences, an analysis limited to the first six and exclusion of adviser-designated required
requests. Its Table 1 on PDF page 32 removes 213, 108, 588, 5 and 6 people for the five reported
exclusions. The difference from 8,566 to 7,646 reconciles exactly. In the latter group
4,241 had at least one shutout and 3,405 had none. That is {r["observed_share"]:.3f}% with a
shutout in the analysis sample. Those counts do not include every submitted preference,
other undergraduate years or an approved-substitution audit.

Assume ordinary half-up rounding of the displayed Table 1 means to hundredths. For a group of
size n, an integer total k compatible with displayed h hundredths satisfies
(2h−1)n ≤ 200k < (2h+1)n. The resulting intervals describe rounding uncertainty only.

| Table 1 base | Printed statistic | Compatible integer total |
|---|---|---:|
| 8,566 first-year students | Any shutout, 0.51 | {a:,}–{b:,} people |
| Same cohort | Shutouts per person, 0.62 | {lo:,}–{hi:,} shutouts |
| 7,646 analyzed and 4,241 reporting one or more | Means 0.67 and 1.20, common numerator | {s:,}–{t:,} shutouts |

## What the course appendix can establish

Both editions give the same multiset of numeric pairs in Table B.1. The two aggregate columns
are transcribed as labeled. Displayed entries can combine offerings or use a different scope.

| IZA / conference PDF pages | Displayed entries | Requests | Shutouts |
|---|---:|---:|---:|
| 60 / 61 | {APPENDIX[0][0]} | {APPENDIX[0][1]:,} | {APPENDIX[0][2]:,} |
| 61 / 62 | {APPENDIX[1][0]} | {APPENDIX[1][1]:,} | {APPENDIX[1][2]:,} |
| Total | {r["rows"]} | {r["requests"]:,} | {r["losses"]:,} |

The appendix total exceeds the highest compatible first-year shutout count by
**{r["losses"]-hi:,}**. It cannot be a breakdown of that same count under these assumptions.
The study description mentions 241 oversubscribed courses and 15,112 student–course
observations. Conference Table 2 on page 33 reports 15,121 observations. Table 11 on
page 42 reports 15,184, matching its two subgroups of 6,566 and 8,618. Without a crosswalk
of scopes, aggregation and exclusions, none of these differences identifies omitted records.
The published appendix cannot determine how many unique students received complete bundles.

## Reproduction

Run the following from the repository root. The optional network check reads two public PDFs
in memory and verifies hashes, table anchors and page totals. It compares numeric pairs from
the text stream with an independent grouping by rotated table coordinates, avoiding digits
in course titles. The two versions are never added together.

~~~sh
python -m university.provenance.empirical_requests.external
python -m pytest -q university/provenance/empirical_requests/test_external.py
python -m university.provenance.empirical_requests.external --fetch
~~~
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.fetch:
        a, b = [verify(key, obtain(url, sha)) for key, (url, sha, _) in PAPERS.items()]
        require(a == b, "Paper editions differ")
        print("Both editions and extraction methods agree on all aggregate pairs.")
    else:
        DOC.write_text(report(), encoding="utf8", newline="\n")
