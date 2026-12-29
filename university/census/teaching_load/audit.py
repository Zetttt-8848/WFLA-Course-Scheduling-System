"""Independent arithmetic and schema checks. Standard library, no PDF engine."""

from collections import Counter, defaultdict
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json

from . import read


FACTS_SHA256 = "ea76406ff73dd8ffec9a22d3ebb27b857dd343871a3c8021a3d84cdec52d1c0a"
SOURCES_SHA256 = "158cedf5dce9edbca23b3c726d1ef60953b137abb3980d328bb3604412e9eb8c"


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    body = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(body.encode("ascii")).hexdigest()


def number(n):
    check(type(n) is int and n >= 0, "Expected a non-negative integer count")
    return n


def check_labels(row, rows):
    sizes = row["distinct"]
    check(len(rows) == len(sizes) in (2, 3), "roster group count")
    check(all(number(n) <= number(limit) for n, limit in zip(sizes, rows)), "label multiplicity")
    for n in row["pairs"]:
        number(n)
    if len(sizes) == 2:
        a, b = sizes
        ab, = row["pairs"]
        check(row["triple"] is None, "pair-only roster")
        regions = [ab, a - ab, b - ab]
    else:
        a, b, c = sizes
        ab, ac, bc = row["pairs"]
        abc = number(row["triple"])
        regions = [abc, ab - abc, ac - abc, bc - abc,
                   a - ab - ac + abc, b - ab - bc + abc, c - ac - bc + abc]
    check(min(regions) >= 0 and sum(regions) == number(row["union"]), "inconsistent label overlaps")


def check_skill(row):
    school = row["source"]
    cells = missing = unknown = known_without_id = 0
    bins, available = Counter(), Counter()
    group_ids = set()
    for group in row["groups"]:
        key = (group["page"], group["table"], group["group"])
        check(key not in group_ids, "duplicate page and group")
        group_ids.add(key)
        n, absent = number(group["rows"]), number(group["dashes"])
        unknown_id, matched = number(group["missing_key"]), number(group["sized_missing_key"])
        check(matched <= min(unknown_id, n - absent) and unknown_id - matched <= absent,
              "missing section identifier")
        check(sum(number(v) for v in group["sizes"].values()) + absent == n, "numeric cells plus dashes")
        for label, frequency in group["sizes"].items():
            size = number(int(label))
            bins[size] += frequency
            available[group["page"], group["table"], size] += frequency
        cells += n
        missing += absent
        unknown += unknown_id
        known_without_id += matched
    check(cells == number(row["cells"]) and cells - missing == number(row["numeric"]), "skill row count")
    total = sum(size * count for size, count in bins.items())
    check(total == number(row["sum_printed_sizes"]), "skills weighted sum")
    check(sum(v for k, v in bins.items() if k > 20) == number(row["more_than_twenty"]), "size threshold")
    stated = row["stated_total"]
    check((stated is not None) == (school == "unc"), "published skills control")
    residual = total - number(stated) if stated is not None else None
    check(residual == row["residual"], "skills residual")
    repeats = set()
    conflict = excess = 0
    for entry in row["repeated"]:
        key = (entry["course"], entry["section"])
        occurrences = entry["occurrences"]
        check(key not in repeats and len(occurrences) > 1, "duplicate or singleton collision")
        repeats.add(key)
        excess += len(occurrences) - 1
        conflict += len({n for _, _, n in occurrences}) > 1
        for occurrence in occurrences:
            available[tuple(occurrence)] -= 1
    check(min(available.values()) >= 0, "collision outside page histogram")
    check(cells - unknown - excess == number(row["distinct_complete_keys"]), "keys minus missing and repeats")
    return dict(skills_cells=cells, numeric_cells=cells - missing, sum_of_visible_entries=total,
                dashes=missing, numeric_without_section_id=known_without_id,
                repeated_keys=len(repeats), inconsistent_repeated_sizes=conflict,
                visible_minus_reported=residual)


def arithmetic(facts, sources):
    schools = {s["school_id"] for s in sources.values()}
    check(set(facts["missing"]) == schools, "institution mapping")
    check(all(fields and all(value is None for value in fields.values())
              for fields in facts["missing"].values()), "missing inputs must remain null")
    result = defaultdict(dict)

    def add(block, row, **values):
        source = sources[row["source"]]
        check(block in source["locators"], "missing page reference")
        out = result[source["school_id"], row["term"]]
        check(not out.keys() & values.keys(), "duplicate coverage field")
        out.update(values)

    for row in facts["majors"]:
        cells = row["programs"]
        count = sum(number(v) for v in cells.values())
        check(count == number(row["counted"]), "major total")
        if row["reported"] is not None:
            check(count == number(row["reported"]), "major control")
        tracks = row["tracks"]
        if row["source"] == "uf_site":
            check(set(tracks) == set(cells), "track parents")
        for major, detail in tracks.items():
            check(sum(number(v) for v in detail.values()) == cells[major], "track total")
        add("majors", row, undergraduate_major_entries=count, tracks=sum(map(len, tracks.values())))

    for row in facts["faculty"]:
        cells = row["ranks"]
        count = sum(number(v) for v in cells.values())
        check(count == number(row["counted"]), "rank total")
        if row["reported"] is not None:
            check(count == number(row["reported"]), "faculty control")
        flags = row["flagged_full_reduction"]
        if flags is not None:
            check(row["source"] == "tx" and set(flags) == set(cells)
                  and all(number(n) <= cells[rank] for rank, n in flags.items()), "course reductions")
        add("faculty", row, full_time_rank_entries=count, rank_categories=len(cells),
            explicitly_full_reduction=sum(flags.values()) if flags is not None else None)

    for row in facts["program_faculty"]:
        number(row["faculty"])
        check(row["faculty"] > 0, "faculty denominator")
        if row["majors"] is not None:
            number(row["majors"])
            number(row["stated_students_per_faculty"])
        else:
            check(row["stated_students_per_faculty"] is None, "missing ratio")
    for source in ("usc", "unc"):
        rows = [row for row in facts["program_faculty"] if row["source"] == source]
        check(len(rows) == len({row["area"] for row in rows}) == 2, "faculty areas")
        add("program_faculty", rows[0], faculty_areas=len(rows))

    for row in facts["adjunct"]:
        source, terms = row["source"], row["terms"]
        if source == "usc":
            check(number(row["journalism"]) + number(row["public_relations_and_advertising"])
                  == number(row["combined_as_reported"]), "combined adjunct report")
            add("adjunct", dict(row, term="2023-spring-to-2024-spring"),
                adjunct_combined_reported=row["combined_as_reported"])
        elif source == "uf":
            add("adjunct", dict(row, term=terms[0]), planned_adjunct=number(row["planned"]))
        else:
            counts = row["printed_rows"]
            check_labels(row["labels"], counts)
            check(len(counts) == len(terms), "adjunct periods")
            if source == "tx":
                check_labels(row["if_p9_continues_left_column"], [counts[0] + counts[2], counts[1]])
                check(row["if_p9_continues_left_column"]["union"] == row["labels"]["union"],
                      "Texas regrouping")
            if source == "uf_site":
                check_labels(row["unordered_comma_fields"], counts)
                check(row["headings"] == row["labels"]["distinct"], "Florida roster controls")
            if source == "unc":
                check(all(number(v) <= n for v, n in zip(row["marked_graduate_rows"], counts)),
                      "graduate flags")
            for i, term in enumerate(terms):
                add("adjunct", dict(row, term=term), adjunct_list_rows=counts[i],
                    adjunct_distinct_strings=row["labels"]["distinct"][i])

    for row in facts["skills"]:
        add("skills", row, **check_skill(row))
    for row in facts["means"]:
        check(all(number(v) > 0 for v in row["averages"].values()), "skills averages")
        add("means", row, ba_programs_with_mean=len(row["averages"]))
    for row in facts["shares"]:
        if row["source"] == "usc":
            check(row["denominator"] is None, "denominator unstated")
            add("shares", row, full_time_undergraduate_course_share_upper_percent=number(row["upper_percent"]))
        else:
            den = number(row["denominator"])
            check(den > 0 and row["basis"] in ("courses", "sections"), "core denominator")
            share = Decimal(number(row["percent_tenths"])) / 10
            possible = [n for n in range(den + 1)
                        if (Decimal(100 * n) / den).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP) == share]
            check(possible == row["compatible_if_integer"], "single-step rounding test")
            add("shares", row, **{"core_" + row["basis"]: den})
    norms = facts["norms"]
    for basis in ("scholarly", "professional"):
        check(sum(number(g["faculty"]) for g in norms["groups"] if g["group"] == basis)
              == number(norms[basis]), "workload group")
    check(norms["scholarly"] + norms["professional"] == number(norms["reported"]),
          "faculty in workload narrative")
    check(all(g["observed_assignments"] is None for g in norms["groups"]), "norms cannot produce assignments")
    add("norms", norms, teaching_norm_categories=len(norms["groups"]))
    return dict(result)


def verify(facts=None):
    sources = read("sources.json")
    check(digest(sources) == SOURCES_SHA256, "source list changed")
    facts = read("facts.json") if facts is None else facts
    result = arithmetic(facts, sources)
    check(digest(facts) == FACTS_SHA256, "release differs from reviewed aggregate selection")
    return result
