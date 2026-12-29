"""Read five pinned public reports. Names exist only in local, transient variables."""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from contextlib import ExitStack
from itertools import combinations
import re
from urllib.request import Request, urlopen

from . import read


def require(condition, context):
    if not condition:
        raise ValueError(f"Unexpected source layout or content at {context}")


def bytes_for(key, source, cache):
    if cache is None:
        request = Request(source["url"], headers={"User-Agent": "University research replication/1.0"})
        with urlopen(request, timeout=45) as response:
            if response.geturl() != request.full_url:
                raise ValueError(f"Changed URL for {key}")
            body = response.read(8_000_001)
    else:
        body = (cache / f"{key}.pdf").read_bytes()
    if hashlib.sha256(body).hexdigest() != source["sha256"]:
        raise ValueError(f"Source bytes changed for {key}. Review the new edition separately.")
    return body


class Document:
    """One-based PDF pages. Coordinates use rounded points from top left."""

    def __init__(self, doc):
        self.doc = doc

    def lines(self, page):
        return [" ".join(s.split()) for s in self.doc[page - 1].get_text(sort=True).splitlines()
                if s.strip()]

    def words(self, page):
        return [(round(x), round(y), token)
                for x, y, _, _, token, *_ in self.doc[page - 1].get_text("words")]

    def column(self, slices, x, margin=0):
        result = []
        for page, low, high in slices:
            for block in self.doc[page - 1].get_text("dict")["blocks"]:
                for line in block.get("lines", ()):
                    left, top = map(round, line["bbox"][:2])
                    if abs(left - x) <= margin and low < top < high:
                        value = " ".join("".join(s["text"] for s in line["spans"]).split())
                        if value:
                            result.append(value)
        return result

    def numbers(self, page, pattern):
        matches = [m for s in self.lines(page) if (m := re.search(pattern, s))]
        require(len(matches) == 1, f"page {page}, {pattern}")
        return [int(t.replace(",", "")) for t in matches[0].groups()]


def majors(d):
    def row(source, term, total, programs, tracks=None):
        return dict(source=source, term=term, reported=total, counted=sum(programs.values()),
                    programs=programs, tracks=tracks or {})

    tx = d["tx"].numbers(4, r"^(\d+) \(Fall 2021.*Moody College Census")[0]
    unc = d["unc"]
    usc = d["usc"]
    output = [
        row("tx", "2021-fall", tx, {"Unit total only": tx}),
        row("unc", "2021-22-visit-term-unspecified", unc.numbers(5, r"^Total ([0-9,]+)$")[0],
            {name: unc.numbers(5, "^" + name + r" (\d+)$")[0]
             for name in ("Journalism", "Advertising/Public Relations", "Pre-major")}),
        row("usc", "2023-fall", usc.numbers(3, r"^Total (\d+)$")[0],
            {name: usc.numbers(3, "^" + name + r" (\d+)$")[0]
             for name in ("BA/Journalism", "BA/Public Relations and Advertising")}),
    ]
    uf = d["uf_site"]
    table = {
        "Advertising": ("Advertising Total", ["Agency Track", "Persuasive Messaging Track"]),
        "Journalism": ("Journalism Total", ["Journalism Track", "Journalism Sports and Media"]),
        "Media Production, Management, and Technology": (
            "Media Production,", ["Production Track", "Media & Society Track", "Management Track", "No Track"]),
        "Public Relations": ("Public Relations*", ["Public Relations", "Corporate Track", "Public Interest Track"]),
    }
    require("Specialty Majors (Spring Majors (Fall 2024)" in uf.lines(6), "Florida majors columns")
    for column, term in enumerate(("2025-spring", "2024-fall")):
        def cell(name):
            return uf.numbers(6, "^" + re.escape(name) + r" (\d+) (\d+)$")[column]

        reported = uf.numbers(5, r"^and ([\d,]+) undergraduate")[0] if column == 0 else None
        output.append(row("uf_site", term, reported,
                          {k: cell(total) for k, (total, _) in table.items()},
                          {k: {label: cell(label) for label in labels}
                           for k, (_, labels) in table.items()}))
    return output


def faculty(d):
    tx, unc, usc, uf = (d[key] for key in ("tx", "unc", "usc", "uf_site"))
    ranks, released = Counter(), Counter()
    for line in tx.column([(7, 490, 769), (8, 20, 455)], 58):
        match = re.search(r", ((?:associate |assistant )?professor)(?: and director)?(\*)?$", line)
        require(match, "Texas full-time faculty rank")
        rank = match[1].title()
        ranks[rank] += 1
        if match[2]:
            released[rank] += 1
    require(any("not teaching in Fall 2021 due to a 100% course reduction" in s
                for s in tx.lines(8)), "Texas footnote")
    tarheel = {}
    for rank, slices in {
        "Full Professors": [(8, 280, 521)],
        "Associate Professors": [(8, 524, 743), (9, 45, 185)],
        "Assistant Professors": [(9, 190, 287)],
        "Full-time Fixed Term Faculty": [(9, 290, 414)],
    }.items():
        rows = unc.column(slices, 72)
        require(all(s.startswith("•") for s in rows), "Chapel Hill bullet column")
        tarheel[rank] = len(rows)

    # Smaller parentheticals sit on different baselines from the actual names.
    def count(page, low, high, column="both"):
        positions = defaultdict(set)
        words = usc.words(page)
        starts = {y for x, y, _ in words if x == 54}
        for x, y, _ in words:
            if low < y < high:
                positions[y].add("right" if x > 235 else "left")
        return sum(len(cols) if column == "both" else int(column in cols)
                   for y, cols in positions.items() if y in starts)

    trojan = {
        "Professors": count(4, 500, 580),
        "Associate Professors": count(4, 595, 650),
        "Assistant Professor": count(4, 675, 692),
        "Professors of Professional Practice": count(5, 80, 200),
        "Associate Professors of Professional Practice": count(5, 230, 267),
        "Assistant Professor of Professional Practice": count(5, 295, 308, "left"),
        "Research Professor of Comm./Journalism": count(5, 295, 308, "right"),
        "Lecturers": count(5, 330, 360),
    }
    florida = {m[1]: int(m[2]) for p in (17, 18) for line in uf.lines(p)
               if (m := re.fullmatch(r"([A-Z ]+) \((\d+) faculty members?\)", line))}
    fall = {m[1]: int(m[2]) for p in (3, 4) for line in d["uf"].lines(p)
            if (m := re.fullmatch(r"([A-Z][a-zA-Z -]+) (\d+) \d+%", line)) and m[1] != "TOTAL"}

    def row(source, term, report, cells, flags=None):
        return dict(source=source, term=term, reported=report, counted=sum(cells.values()),
                    ranks=dict(cells), flagged_full_reduction=flags)

    return [
        row("tx", "2021-fall", tx.numbers(23, r"employs (\d+) full-time faculty")[0], ranks, dict(released)),
        row("unc", "2021-fall", None, tarheel),
        row("usc", "2024-spring", usc.numbers(4, r"has (\d+) full-time faculty")[0], trojan),
        row("uf", "2024-fall", d["uf"].numbers(4, r"^TOTAL (\d+) 100%$")[0], fall),
        row("uf_site", "2025-spring", uf.numbers(17, r"^SPRING 2025 \(Total: (\d+) faculty")[0], florida),
    ]


def program_faculty(d):
    usc = d["usc"]
    primary, programs = usc.numbers(4, r"About (\d+) primarily teach journalism courses. (\d+)$")
    result = [
        dict(source="usc", term="2024-spring", area="Journalism", faculty=primary,
             meaning="approximate primary teaching", majors=None, stated_students_per_faculty=None),
        dict(source="usc", term="2024-spring", area="Public Relations and Advertising",
             faculty=programs, meaning="teaching in degree programs", majors=None,
             stated_students_per_faculty=None),
    ]
    ap, n, ratio = d["unc"].numbers(23, r"Advertising/Public Relations with (\d+) majors to (\d+) faculty, (\d+)$")
    jr, m, other = d["unc"].numbers(23, r"Journalism, with (\d+) majors and (\d+) faculty, has (\d+) students")
    for area, majors, count, printed in (("Advertising/Public Relations", ap, n, ratio),
                                         ("Journalism", jr, m, other)):
        result.append(dict(source="unc", term="2021-22-visit-term-unspecified", area=area,
                           faculty=count, meaning="faculty used in visit ratio", majors=majors,
                           stated_students_per_faculty=printed))
    return result


def overlap(records, reorder=False):
    """String diagnostics only. No identity resolution or staffing inferences."""
    groups = []
    for labels in records:
        strings = [" ".join(label.strip("•* ").lower().split()) for label in labels]
        require(all(strings), "empty label")
        if reorder:
            strings = [tuple(sorted(part.strip() for part in value.split(","))) for value in strings]
        groups.append(set(strings))
    return {
        "distinct": [len(group) for group in groups],
        "pairs": [len(a & b) for a, b in combinations(groups, 2)],
        "triple": len(set.intersection(*groups)) if len(groups) == 3 else None,
        "union": len(set.union(*groups)),
    }


def adjunct(d):
    tx = d["tx"]
    unc = d["unc"]
    uf = d["uf_site"]
    tx_rows = [tx.column([(8, 549, 754)], 58), tx.column([(8, 549, 754)], 274),
               tx.column([(9, 23, 239)], 58)]
    unc_rows = [unc.column([(9, 470, 743), (10, 45, 432)], 72),
                unc.column([(10, 478, 743), (11, 32, 245)], 72)]
    require(all(s.startswith("•") for group in unc_rows for s in group), "Chapel Hill adjunct list")
    uf_rows = [
        uf.column([(19, 165, 740)] + [(p, 35, 745) for p in range(20, 23)], 59, 6),
        uf.column([(23, 65, 740), (24, 35, 745), (25, 35, 745), (26, 35, 203)], 59, 6),
        uf.column([(26, 215, 742), (27, 33, 507)], 59, 6),
    ]

    def group(source, terms, rows, **extra):
        return dict(source=source, terms=terms, printed_rows=list(map(len, rows)),
                    labels=overlap(rows), **extra)

    n, jour = d["usc"].numbers(5, r"we had (\d+) adjunct faculty members, (\d+) in journalism")
    pr = d["usc"].numbers(5, r"^(\d+) in public relations and advertising")
    return [
        group("tx", ["2021-spring", "2021-fall", "p9-unlabelled-continuation"], tx_rows,
              if_p9_continues_left_column=overlap([tx_rows[0] + tx_rows[2], tx_rows[1]])),
        group("unc", ["2021-fall", "2021-spring"], unc_rows,
              marked_graduate_rows=[sum("*" in l for l in part) for part in unc_rows]),
        group("uf_site", ["2024-fall", "2025-spring", "online-period-unspecified"], uf_rows,
              headings=[uf.numbers(p, r"^.*? \((\d+) total\)$")[0] for p in (19, 23, 26)],
              unordered_comma_fields=overlap(uf_rows, reorder=True)),
        dict(source="usc", terms=["2023-spring", "2023-fall", "2024-spring"],
             combined_as_reported=n, journalism=jour, public_relations_and_advertising=pr[0]),
        dict(source="uf", terms=["2024-fall"],
             planned=d["uf"].numbers(7, r"there will be (\d+) part")[0]),
    ]


def crosscheck(doc, page, lines, x0, x1, bottom=800):
    # Read the printed numeric column a second way. Ignore the footer and Florida p16 notes.
    numbers = [v for x, y, v in sorted(doc.words(page), key=lambda word: word[1])
               if x0 <= x <= x1 and y < bottom and re.fullmatch(r"\d{1,2}|-", v)]
    require(lines == numbers, f"page {page}, column {x0}–{x1}")


def skills(d):
    rows = defaultdict(list)
    stated = {}

    def record(key, page, course, section, size, category="Unit", listing="main"):
        rows[key].append((page, category, listing, course, None if section == "-" else section,
                          None if size == "-" else int(size)))

    tx = d["tx"]
    for page in range(4, 8):
        term = "2021-spring" if page < 6 else "2021-fall"
        if page in (4, 6):
            require(term.split("-")[1].title() + " 2021 Skills Courses" in tx.lines(page), "Texas term")
        lines = [s.split() for s in tx.lines(page) if re.match(r"^\d{4} (?:COM|J) ", s)]
        crosscheck(tx, page, [s[-1] for s in lines], 300, 370)
        for line in lines:
            record(("tx", term), page, line[1] + line[2], line[0], line[-1])

    unc = d["unc"]
    require("Course Title Catalog Class Spring Fall" in unc.lines(6), "Chapel Hill term order")
    totals = unc.numbers(7, r"^Total ([\d,]+) ([\d,]+)$")
    for page in (6, 7):
        lines = [m.groups() for s in unc.lines(page)
                 if (m := re.search(r"(\d{3}) (\d{3}|-) (\d+|-) (\d+|-)$", s))]
        for idx, term in enumerate(("2021-spring", "2021-fall")):
            key = ("unc", term)
            stated[key] = totals[idx]
            x = (403, 499)[idx]
            crosscheck(unc, page, [s[2 + idx] for s in lines], x - 1, x + 1)
            for line in lines:
                record(key, page, line[0], line[1], line[2 + idx])

    uf = d["uf_site"]
    heading = re.compile(r"(ADVERTISING|JOURNALISM|PUBLIC RELATIONS|MPMT) "
                         r"(FALL|SPRING) (2024|2025)( \(Online\))?")
    term = None
    for page in range(7, 17):
        lines = uf.lines(page)
        counts = []
        for idx, line in enumerate(lines):
            m = heading.fullmatch(line.replace("2 02", "202"))
            if m:
                category, season, year, mode = m.groups()
                term = year + "-" + season.lower()
                listing = "online-only" if mode else "main"
            if not re.match(r"^[A-Z]{3}\d{3}", line):
                continue
            require(term, "Florida table header")
            course, *_, section, size = line.split()
            course = course.rstrip("*")
            suffix = lines[idx + 1] if idx + 1 < len(lines) else ""
            if len(course) == 6 or suffix in ("C", "L"):
                course += suffix
            require(re.fullmatch(r"[A-Z]{3}\d{4}[A-Z]?", course)
                    and re.fullmatch(r"[A-Za-z0-9]+", section), "Florida course and section")
            counts.append(size)
            record(("uf_site", term), page, course, section, size, category, listing)
        crosscheck(uf, page, counts, 455, 533, 620 if page == 16 else 800)

    output = []
    for (source, term), observations in rows.items():
        pages, keys = defaultdict(list), defaultdict(list)
        for page, category, listing, course, section, size in observations:
            pages[page, category, listing].append((section, size))
            if section is not None:
                keys[course, section].append([page, listing, size])
        collisions = [dict(course=course, section=section, occurrences=entries)
                      for (course, section), entries in keys.items() if len(entries) > 1]
        detail = []
        for (page, category, listing), entries in pages.items():
            hist = Counter(str(n) for _, n in entries if n is not None)
            detail.append(dict(page=page, group=category, table=listing, rows=len(entries),
                               dashes=sum(n is None for _, n in entries),
                               sizes=dict(hist),
                               missing_key=sum(code is None for code, _ in entries),
                               sized_missing_key=sum(code is None and n is not None for code, n in entries)))
        counts = [r[-1] for r in observations if r[-1] is not None]
        printed = stated.get((source, term))
        output.append(dict(source=source, term=term, cells=len(observations),
                           numeric=len(counts), sum_printed_sizes=sum(counts),
                           stated_total=printed, residual=sum(counts) - printed if printed is not None else None,
                           more_than_twenty=sum(n > 20 for n in counts), groups=detail,
                           distinct_complete_keys=len(keys), repeated=collisions))
    return output


def shares_and_norms(d):
    uf = d["uf"]
    reported = []
    for line in uf.lines(15):
        m = re.fullmatch(r"(\d{4})–(\d{4}) (\d+) (\d+)\.(\d)%", line)
        if m:
            year, end, denominator, percent, tenth = map(int, m.groups())
            value = percent * 10 + tenth
            # Half-up rounding of a nonnegative percentage to one decimal.
            compatible = [n for n in range(denominator + 1)
                          if (2 * value - 1) * denominator <= 2000 * n < (2 * value + 1) * denominator]
            basis = "courses" if len(reported) < 3 else "sections"
            reported.append(dict(source="uf", term=f"{year}-{end}", basis=basis,
                                 denominator=denominator, percent_tenths=value,
                                 compatible_if_integer=compatible))
    upper = d["usc"].numbers(24, r"taught (\d+)% or fewer of all undergraduate courses")[0]
    reported.append(dict(source="usc", term="three-years-preceding-2024-visit",
                         basis="all undergraduate courses", upper_percent=upper, denominator=None))

    lines = uf.lines(14)
    totals = [int(m[1]) for line in lines if (m := re.search(r"\(N=(\d+)\)$", line))]
    members = [int(m[1]) for line in lines if (m := re.search(r"n=(\d+)$", line))]
    descriptions = (
        ("scholarly", "Tenured/tenure-track", "two courses per semester", 2, "standard", "courses"),
        ("scholarly", "STEM", "one course per semester", 1, "common", "courses"),
        ("professional", "Lecturers", "at least three courses per semester", 3, "usually at least", "courses"),
        ("professional", "Clinical Professors", "two classes a semester", 2, "standard", "classes"),
        ("professional", "Assistant In and Associate In", "at least the equivalent of two courses a semester",
         2, "usually at least", "course equivalents"),
    )
    norms = []
    require(len(totals) == 2 and len(members) == len(descriptions), "Florida workload groups")
    for (group, rank, text, n, qualifier, unit), count in zip(descriptions, members):
        require(text in " ".join(lines), "Florida workload explanation")
        norms.append(dict(group=group, title=rank, faculty=count, per_semester=n,
                          qualifier=qualifier, unit=unit, observed_assignments=None))
    effort = {
        "Tenured and tenure-track": uf.numbers(9, r"spend (\d+)%–(\d+)% of their time teaching"),
        "Professional": uf.numbers(9, r"spend (\d+)% of their time in teaching"),
    }
    return reported, dict(source="uf", term="2018-2024-self-study-period-unspecified",
                          reported=uf.numbers(13, r"All (\d+) faculty in the CJC")[0],
                          scholarly=totals[0], professional=totals[1], groups=norms,
                          expected_teaching_effort_percent=effort)


def collect(cache=None):
    import pymupdf

    manifest = read("sources.json")
    with ExitStack() as stack:
        d = {key: Document(stack.enter_context(pymupdf.open(
            stream=bytes_for(key, source, cache), filetype="pdf")))
            for key, source in manifest.items()}
        shares, norms = shares_and_norms(d)
        terms = ["2023-spring", "2023-fall", "2024-spring"]
        means = [dict(source="usc", term=term, averages={
            label: d["usc"].numbers(4, "^" + label + r" (\d+) (\d+) (\d+)$")[i]
            for label in ("BA/Journalism", "BA/Public Relations and Advertising")})
            for i, term in enumerate(terms)]
        return {"schema": "journalism-teaching-v1", "majors": majors(d), "faculty": faculty(d),
                "program_faculty": program_faculty(d), "adjunct": adjunct(d),
                "skills": skills(d), "means": means, "shares": shares,
                "norms": norms, "missing": {
                    school: {field: None for field in (
                        "distinct_undergraduate_learners_by_class_year", "unique_undergraduate_instructors",
                        "faculty_fte", "unique_undergraduate_instructors_by_major", "verified_assignable_hours",
                        "available_seats", "original_requests", "campus_catalog_total",
                        "campus_coverage", "K", "N", "pass_95")}
                    for school in sorted({s["school_id"] for s in manifest.values()})}}
