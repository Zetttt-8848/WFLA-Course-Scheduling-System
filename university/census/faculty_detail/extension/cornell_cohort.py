"""Aggregate historical student-pair and class-pair checks with no identities or named requests."""
from __future__ import annotations

from fractions import Fraction
from math import ceil, floor
import re
import unicodedata

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "cornell_cohort.json"
URLS = {"study": "https://sociologicalscience.com/article/176518.pdf",
        "followup": "https://sociologicalscience.com/article/176542.pdf"}
SAMPLES = ["all", "undergraduate", "liberal_arts"]
FOLLOW = ["fall19_all", "fall20_at_least_one_in_person", "fall20_ithaca", "fall20_all"]
FIELDS = ["Humanities, Arts, and Design", "Social Sciences", "STEM", "Multidisciplinary or Mixed",
          "Undeclared", "Business and Law"]
META = {
    "school_id": "cornell.edu", "term": "Fall 2019",
    "sources_by_page": {"study": "10.15195/v7.a9 pp.224–226,229 Tables 1–2",
                        "followup": "10.15195/v8.a4 pp.75,78,81 Table 1"},
    "sample_order": SAMPLES, "followup_order": FOLLOW, "major_order": FIELDS,
    "source_type": "Published research on Cornell transcript aggregates, not an official current timetable",
    "populations": {
        "all": "Ithaca including graduate, professional and continuing education. Excludes study abroad, off-site, "
               "12 asynchronous sections, executive education and joint MBA. Includes low-credit classes.",
        "undergraduate": "Only undergraduates counted. Includes classes shared with graduate students.",
        "liberal_arts": "Only liberal arts undergraduates, only Arts and Sciences plus cross-college undergraduate biology.",
    },
    "class_unit": "Independent sections count separately. Co-meeting and cross-listed courses merged. "
                  "Mandatory attached lecture discussions not counted separately.",
    "followup_population": "Only in-person and hybrid classroom registrations in Fall 2020, all levels. "
                           "Denominators overlap and include nondegree. The repeated Fall 2019 all column is a check.",
    "interpretation": "Mean co-enrolled students (Table 1) is not unique peers (Table 2). "
                      "Student pairs counted once in unique_pairs even if sharing multiple classes.",
    "model_bound": "Derived inclusive outer bounds using rounded SD +/-0.05, population or sample definition. "
                   "Class pairs count occurrences across students, not distinct catalog pairs.",
    "missing": ["course codes", "pair-by-course counts", "class-year composition", "audit status", "requests",
                "specific term capacity", "actual attendance", "current individual or teaching schedules"],
}


def split_row(text, before, after):
    check(text.count(before) == 1 and after in text.split(before)[1], before)
    return text.split(before)[1].split(after)[0].strip()


def row(text, before, after, n=3, *, decimal=False):
    data = split_row(text, before, after).replace(",", "").replace("(", "").replace(")", "").split()
    check(len(data) == n and all(re.fullmatch(r"\d+(?:\.\d)?", v) for v in data), before)
    return data if decimal else list(map(int, data))


def indexed(data, names):
    check(all(len(v) == len(names) for v in data.values()), "Column count")
    return {name: {key: vec[i] for key, vec in data.items()} for i, name in enumerate(names)}


def study(pages):
    check(len(pages) == 20 and "Ithaca campus" in pages[2] and "combine co-meeting courses" in pages[2]
          and "mandatory weekly discussion sections" in pages[3] and "cross-college undergraduate" in pages[3],
          "Cornell section definitions")
    one, two = pages[4], pages[7]
    check("Table 1: Characteristics of students" in one and "Cornell University, Fall 2019" in one
          and "Table 2: Characteristics" in two and all("University Undergraduate Liberal Arts College" in p
          for p in (one, two)) and "Standard deviations" in one, "Study terms and columns")
    facts = {"students": row(one, "Number of students (n)", "Majors (%)"),
             "classes": row(one, "Number of courses (m)", "Mean size"),
             "registrations": row(two, "Number of edges (l)", "Network density"),
             "unique_pairs": row(two, "Number of unique edges (l)", "Network density"),
             "median_load": row(one, "Median courses per student", "Mean co-enrolled"),
             "median_class": row(one, "Median size", "90th percentile"),
             "p90_class": row(one, "90th percentile", "Number with 100"),
             "classes_100_199": row(one, "Number with 100–199 students", "Number with 200+"),
             "classes_200_plus": row(one, "Number with 200+ students", "Notes:")}
    check(facts["students"] == row(two, "Number of students (n)", "Number of courses") and
          facts["classes"] == row(two, "Number of courses (m)", "Number of edges"), "Tables 1 and 2 margins")
    for field, before, after in [("load", "Mean courses per student", "Median courses"),
                                 ("coenrolled", "Mean co-enrolled students", "Median co-enrolled"),
                                 ("class", "Mean size", "Median size")]:
        vec = row(one, before, after, 6, decimal=True)
        facts["mean_" + field], facts["sd_" + field] = vec[:3], vec[3:]
    # The rightmost cell is blank in the PDF. It must not become zero.
    facts["median_coenrolled"] = [*row(one, "Median co-enrolled students", "Courses", 2), None]
    panel = split_row(one, "Majors (%)", "Mean courses per student")
    by_field = [row(panel + " END", field, following, decimal=True)
                for field, following in zip(FIELDS, [*FIELDS[1:], "END"], strict=True)]
    facts["major_percent"] = [list(values) for values in zip(*by_field, strict=True)]
    return indexed(facts, SAMPLES)


def followup(pages):
    page = pages[5]
    check(len(pages) == 10 and "Table 1: The structure of co-enrollment networks, 2019 and 2020" in page
          and "Fall 2019: Fall 2020: Fall 2020: Fall 2020:" in page and
          "students in all enrolled enrollment enrollment residence students" in page and
          "nondegree students" in pages[2] and "entirely or partially in person" in pages[2], "Follow-up")
    return indexed({"students": row(page, "Number of students (n)", "Number of in-person", 4),
                    "classes": row(page, "Number of in-person classes (m)", "Number of edges", 4),
                    "registrations": row(page, "Number of edges (l)", "Network density", 4),
                    "unique_pairs": row(page, "Network number of unique edges (l)", "Network density", 4)}, FOLLOW)


def pair_interval(count, total, sd):
    """For sum(x)=total and rounded std(x)=sd, enclose sum(x*(x-1)//2)."""
    check(type(count) is int and count >= 2 and type(total) is int and total >= 0 and
          re.fullmatch(r"\d+\.\d", sd), "Pair bound input")
    center = Fraction(total**2, count) - total
    low, high = max(0, Fraction(sd) - Fraction(1, 20)), Fraction(sd) + Fraction(1, 20)
    bounds = [ceil((center + (count - 1) * low**2) / 2), floor((center + count * high**2) / 2)]
    check(0 <= bounds[0] <= bounds[1], "Incompatible rounded SD")
    return bounds


def counts_ok(facts):
    n, m, total, pairs = [facts[k] for k in ("students", "classes", "registrations", "unique_pairs")]
    check(all(type(k) is int and k > 0 for k in (n, m, total, pairs)) and m <= total <= m*n and
          2*pairs <= n*(n-1), "Pair/registration totals")


def controls(facts):
    x, y = facts["study"], facts["followup"]
    check(set(x) == set(SAMPLES) and set(y) == set(FOLLOW), "Samples")
    for line in [*x.values(), *y.values()]:
        counts_ok(line)
    for metric in ("students", "classes", "registrations", "unique_pairs"):
        a, u, c = [x[k][metric] for k in SAMPLES]
        b, i, r, t = [y[k][metric] for k in FOLLOW]
        check(a > u > c and (b == a or metric == "unique_pairs"), metric)
        check((i < r < t if metric == "students" else i == r == t), "Repeated 2020 margins")
    out = {"2019_unique_pairs_followup_minus_study": y[FOLLOW[0]]["unique_pairs"] - x["all"]["unique_pairs"],
           "study": {}}
    for sample, f in x.items():
        n, m, total, links = [f[k] for k in ("students", "classes", "registrations", "unique_pairs")]
        for key, denom in (("load", n), ("class", m)):
            check(abs(Fraction(f["mean_" + key]) - Fraction(total, denom)) <= Fraction(1, 20), "Published mean")
        shares = list(map(Fraction, f["major_percent"]))
        check(len(shares) == len(FIELDS) and all(0 <= v <= 100 for v in shares) and
              abs(sum(shares) - 100) <= Fraction(3, 10), "Field percentages")
        check(0 < f["median_class"] <= f["p90_class"] < 100 and
              0 < f["classes_100_199"] + f["classes_200_plus"] <= m//10, "Size distribution")
        pairs = pair_interval(n, total, f["sd_load"])
        all_links = pair_interval(m, total, f["sd_class"])
        check(all_links[1] >= links, "Shared-class pair count")
        out["study"][sample] = {
            "mean_unique_peers": round(2*links/n, 6),
            "class_pair_registrations_bounds": pairs,
            "student_pair_occurrences_bounds": all_links,
            "extra_occurrences_beyond_unique_bounds": [max(0, p - links) for p in all_links],
        }
    return out


def collect():
    import pymupdf
    sources, facts = {}, {}
    for name, url in URLS.items():
        raw = get(url, maximum=30_000_000)
        with pymupdf.open(stream=raw, filetype="pdf") as doc:
            pages = [" ".join(unicodedata.normalize("NFKC", p.get_text()).split()) for p in doc]
        facts[name] = (study if name == "study" else followup)(pages)
        sources[name] = source_record(url, raw, facts[name])
    data = {**META, "facts": facts, "sources": sources, "controls": controls(facts)}
    validate(data)
    return data


def validate(data):
    check(all(data[key] == val for key, val in META.items()), "Cornell scope")
    facts = data["facts"]
    check(set(facts) == set(data["sources"]) == set(URLS), "Cornell papers")
    for name, url in URLS.items():
        source = data["sources"][name]
        check(source["url"] == url and source["selected_sha256"] == digest(facts[name]), name)
    decoded = controls(facts)
    check(data["controls"] == decoded, "Cornell derived bounds")
    keep = ["students", "classes", "registrations", "unique_pairs"]
    out = [{"term": "Fall 2019", "population": sample, **{k: facts["study"][sample][k] for k in keep},
            "class_pair_interval": decoded["study"][sample]["class_pair_registrations_bounds"]}
           for sample in SAMPLES]
    out.append({"term": "Fall 2020", "population": FOLLOW[1], **facts["followup"][FOLLOW[1]],
                "2019_unique_pair_discrepancy": decoded["2019_unique_pairs_followup_minus_study"]})
    return out


def progress_rows():
    data = read(FILE)
    for row in validate(data):
        yield from progress(data, [row], "cornell_coenrollment_" + row["population"], FILE,
                            "historical_overlapping_samples_no_class_codes_or_current_requests")


if __name__ == "__main__":
    cli(FILE, validate, collect)
