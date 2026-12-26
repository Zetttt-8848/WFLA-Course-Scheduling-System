"""UVA A&S historical room-use, student and workforce charts. No distribution of original images."""
from __future__ import annotations

from hashlib import sha256

from ..common import check, digest, get, source_record
from .audit import cli, progress, read

FILE = "virginia_space.json"
URL = "https://as.virginia.edu/sites/as.virginia.edu/files/inline-files/UVA%20Arts%20%26%20Sciences%20Study_DRAFT%20Report_05-11-2023%20%281%29_0.pdf"
PDF_SIZE = 41354111
PDF_SHA = "5f3588da6d6c27f1897af34b2983b7d510f6b9d7df27024f8d75e48125f4fecc"
GRAPHICS = {
    "17": [[145,1200,742,"3cc9d6f3bef1fbcd3e4662c5eb88ea6b47e3793fb63626101f95bc2e3454d828"],
           [146,1874,1082,"a3e6f424c0804e2a33d5eb1f1aaf880765a831bc4bd535e85c8ec237548cb30c"],
           [147,1874,1082,"a3e6f424c0804e2a33d5eb1f1aaf880765a831bc4bd535e85c8ec237548cb30c"]],
    "18": [[162,1200,742,"14946ead743e1bcf51d86c9a61a9dbde03b8825ce2e97514bb67cbd7b4dec8eb"],
           [164,1200,742,"8db4a38ce94527e43dbfff35d2d4c75ee2ea46096c201fbd9a69f0b397be01e5"]],
    "19": [[177,1200,742,"5de812d173238ce65b9277975c312ab9b513f04c430bfaea7f22ebc7459d1f02"],
           [178,1380,1080,"2c94f892845f9db2218ab695a2ab4483302147ade16b5cc9a89a25db69bf31ca"]],
    "22": [[208,1600,930,"b5631933fbf6a17a9e58a718c0f928ff7162b446484759f3a5e7cbb9fd170e32"]],
    "23": [[218,1600,1184,"67957f7165ddfd6efe4f1bb65e7d2e93c6326aff66435b5605643c5097913bcd"]],
}
META = {
    "school_id": "virginia.edu", "term": "2021 A&S charts",
    "title": "UVA College and Graduate School of Arts & Sciences — Strategic Space Study Playbook",
    "scope": "Historical A&S only. Classroom pages 22 and 23 marked DRAFT. Mixed course levels. No term-level coverage claim.",
    "method": "Manual reading of rendered charts. Whole file SHA-256 and page graphic stream anchors. Replay checks source identity, not manual digit recognition.",
    "units": "Capacity groups count distinct rooms. Scheduled class counts by enrollment are not distinct people or distinct catalog codes.",
    "image_stream_columns": ["PDF xref", "width", "height", "raw stream SHA-256"],
    "missing": ["meeting dates, times and rooms by course", "student intersections across courses", "unique undergraduates by class",
                "individual staff teaching load", "faculty availability", "latest enrollment", "meaning of faint marks in Null column"],
}
CUTS = [*range(10, 201, 10), *range(250, 501, 50)]
# Explicit positive labels on p.22 only, left to right by enrollment, top to bottom by room.
# '.' and trailing unlabelled cells remain unknown. The separate Null column is not quantified.
GRID = """19
203 577 12 6
112 322 101 2
81 188 131 78
51 59 66 74 25 4
17 26 63 52 48 39
2 . . 2 2 5 1
2 1 5 2 11 1 3 1
2 3 6 6 10 4 4 2 1
14 5 4 14 24 25 7 10 12 18
.
.
2 3 2 1 2 2 3 1 4 3 . 2 1
. . . . 1 . 1 1 3 . 3 2 . 4
. 1 5 2 16 1 2 3 2 1 2 5 2 2 4
4 2 . 3 . 1 3 . 3 3 4 5 . 1
1 2 3 10 9 3 2 8 5 1 3 . 3 4 4 4 6
.
.
. . . 1 . 1 . 1 2 1 4 4 1 3 1 . . 4 . 3
2 . . 1 . 2 1 1 2 1 . 2 1 3 1 2 1 2 2 1 4
. . . . 1 2 . . . 1 . 1 . 2 . . 1 . . 1 5 2
. . . . . . . . 1 . . . . . . . 1 2 . . 6 3
.
.
. . . . . . . . . 1 . 1 1 1 . . 1 3 . 1 1 4 6 3 7 2"""
ROOMS = [4,52,31,31,16,17,1,2,3,8,1,1,2,1,2,2,4,1,1,3,2,1,1,1,1,2]
CLASSES = [512,1189,398,254,149,90,27,28,35,30,16,22,9,20,10,6,10,11,2,6,16,9,6,3,7,2]


def transcription():
    cells = []
    for i, line in enumerate(GRID.splitlines()):
        for j, value in enumerate(line.split()):
            if value != ".":
                cells.append([CUTS[i], CUTS[j], int(value)])
    return {
        "graphic_streams_by_page": GRAPHICS,
        "p17": {"staff_2021_fte": 560, "faculty_2021_22": 810,
                "approx_faculty": {"tenured_and_tenure_track": 575, "general": 235},
                "division_staff_plus_faculty_2021": {"Arts": 109, "Humanities": 358, "Sciences": 553,
                                                     "Social Sciences": 292, "Other": 95},
                "position_columns": ["General Staff", "Professional Research Staff", "Teaching & Research Faculty",
                                     "Administrative & Professional Faculty", "published total"],
                "position_chart_2021": {"Arts": [27, None, 3, None, 30], "Humanities": [49, 13, 1, None, 63],
                                       "Sciences": [178, 120, 19, 2, 319], "Social Sciences": [53, 18, 9, None, 79],
                                       "Undergrad College Ops / Other": [69, 4, 26, 4, 103]}},
        "p18": {"division_all_degrees_2021": {"Arts": None, "Humanities": 1384, "Sciences": 3841,
                                             "Social Sciences": 3818, "A&S Undeclared": 4251, "Interdisciplinary": 909},
                "division_shares_percent_2021": {"Arts": 2.1, "Humanities": 9.5, "Sciences": 26.5,
                                                  "Social Sciences": 26.3, "A&S Undeclared": 29.3, "Interdisciplinary": 6.3},
                "academic_year": ["2017-18", "2018-19", "2019-20", "2020-21", "2021-22", "2022-23", "2023-24"],
                "total_undergrads": [11470, 11620, 11829, 11794, 11603, None, None],
                "first_years_engagements": [576, 745, 760, 1099, 1173, None, None],
                "projected_first_years_engagements": [None, None, None, None, None, 1900, 2800]},
        "p19": {"degree_columns": ["Bachelors", "Masters", "PhD"],
                "degree_chart_2021": [13191, None, 1080],
                "degree_shares_percent_2021": [90.9, 1.7, 7.4],
                "division_2021": {"Arts": [275, 10, 23], "Humanities": [1066, 94, 224],
                                  "Sciences": [3204, 99, 538], "Social Sciences": [3486, 37, 295]},
                "top_ten_declared_undergrad_majors_2021": {"Economics": 513, "Biology": 346, "Computer Sciences": 293,
                      "Psychology": 264, "Statistics": 241, "Cognitive Science": 214, "Foreign Affairs": 203,
                      "Media Studies": 165, "English": 153, "History": 137},
                "joint_with_engineering": "Computer Sciences"},
        "p22": {"positive_cell_columns": ["capacity_upper", "enrollment_upper", "scheduled_classes"],
                "positive_cells": cells, "annotated_example": {"room_capacity": 236, "enrollment": 78, "count": 1}},
        "p23": {"bin_upper": CUTS, "distinct_rooms": ROOMS, "scheduled_classes": CLASSES},
    }

def interval(upper):
    check(upper in CUTS, "Unlisted category")
    j = CUTS.index(upper)
    return (CUTS[j-1] + 1 if j else 1), upper


def ratio_class(capacity_upper, enrollment_upper):
    """Use only provable endpoint comparisons. No midpoints and no exact classroom fill estimate."""
    min_room, max_room = interval(capacity_upper)
    min_students, max_students = interval(enrollment_upper)
    if min_students > max_room:
        return "above_100"
    if max_students * 5 < min_room * 4:
        return "below_80"
    if min_students * 5 >= max_room * 4 and max_students <= min_room:
        return "80_to_100"
    return "indeterminate"


def controls(f):
    rooms, labels = f["p23"]["distinct_rooms"], f["p23"]["scheduled_classes"]
    check(CUTS == f["p23"]["bin_upper"] and len(rooms) == len(labels) == len(CUTS), "Histogram bins")
    cells, totals, categories = {}, dict.fromkeys(CUTS, 0), dict.fromkeys(
        ("above_100", "below_80", "80_to_100", "indeterminate"), 0)
    for cap, enr, n in f["p22"]["positive_cells"]:
        check((cap, enr) not in cells and type(n) is int and n > 0, "Repeated or invalid cell")
        categories[ratio_class(cap, enr)] += n
        cells[cap, enr] = n
        totals[enr] += n
    residuals = [a-b for a, b in zip(totals.values(), labels, strict=True)]
    check(not any(residuals), "p22 columns disagree with p23 course counts")
    ex = f["p22"]["annotated_example"]
    check(ex["count"] == cells[250, 80] == 1 and 200 < ex["room_capacity"] <= 250
          and 70 < ex["enrollment"] <= 80, "Class size annotation")
    p, s, t = f["p17"], f["p18"], f["p19"]
    positions = p["position_chart_2021"]
    parts_gap = {k: sum(x for x in row[:-1] if x is not None) - row[-1] for k, row in positions.items()}
    by_division = sum(p["division_staff_plus_faculty_2021"].values())
    bars = sum(r[-1] for r in positions.values())
    div, degree = s["division_all_degrees_2021"], t["division_2021"]
    av = {k: sum(v) for k, v in degree.items()}
    check(all(div[key] is None or av[key] == div[key] for key in degree), "p18 and p19 divisions")
    undergraduate = sum(row[0] for row in degree.values()) + div["Interdisciplinary"] + div["A&S Undeclared"]
    check(undergraduate == t["degree_chart_2021"][0] and sum(row[2] for row in degree.values()) == t["degree_chart_2021"][2],
          "p19 degree arithmetic")
    return {"positive_cells": len(cells), "room_count": sum(rooms), "class_count": sum(labels),
            "p22_minus_p23_by_enrollment_bin": residuals, "ratio_categories_from_bins": categories,
            "position_parts_minus_shown_total": parts_gap, "position_total_labels_sum": bars,
            "division_staff_plus_faculty_labels_sum": by_division, "position_total_minus_staff_figure": bars - p["staff_2021_fte"],
            "division_labels_minus_faculty_and_staff_figures": by_division - p["faculty_2021_22"] - p["staff_2021_fte"],
            "degree_row_sums": av, "bachelor_chart_minus_2021_22_undergrad_series": undergraduate-s["total_undergrads"][4],
            "top_ten_memberships": sum(t["top_ten_declared_undergrad_majors_2021"].values())}


def assemble(source):
    facts = transcription()
    return {**META, "facts": facts, "sources": {"playbook": source}, "controls": controls(facts)}


def collect():
    import pymupdf
    raw = get(URL, maximum=42_000_000)
    check(len(raw) == PDF_SIZE and sha256(raw).hexdigest() == PDF_SHA, "Report changed, visually review again")
    with pymupdf.open(stream=raw, filetype="pdf") as pdf:
        for number, evidence in GRAPHICS.items():
            images = [[i[0], i[2], i[3], sha256(pdf.xref_stream_raw(i[0])).hexdigest()]
                      for i in pdf[int(number)-1].get_images(full=True) if i[2] > 180 and i[3] > 90]
            check(images == evidence, "Graphic object changed p" + number)
    return assemble(source_record(URL, raw, transcription()))


def validate(d):
    check(all(d[k] == v for k, v in META.items()) and set(d["sources"]) == {"playbook"}, "Study scope")
    source = d["sources"]["playbook"]
    check(source["observed_sha256"] == PDF_SHA and source["bytes"] == PDF_SIZE and source["url"] == URL,
          "Document identity")
    check(d["facts"] == transcription() and source["selected_sha256"] == digest(d["facts"]), "Review chart transcription")
    stats = controls(d["facts"])
    check(stats == d["controls"], "Incorrect controls")
    return [{"term": d["term"], "reported_as_rooms": stats["room_count"], "scheduled_classes": stats["class_count"],
             "positive_joint_cells": stats["positive_cells"], "actual_class_rosters": None}]


def room_bins():
    """One record per published positive cell. Other pairs have no individual printed quantity."""
    d = read(FILE)
    validate(d)
    for cap, enr, n in d["facts"]["p22"]["positive_cells"]:
        yield {"school_id": d["school_id"], "period": "2021", "source": URL + "#page=22",
               "room_capacity_range": interval(cap), "class_enrollment_range": interval(enr),
               "scheduled_classes": n, "ratio_bound": ratio_class(cap, enr)}


def teaching_inventory():
    """Two histograms by bin. Their totals have different units and are not simultaneous constraints."""
    d = read(FILE)
    validate(d)
    h = d["facts"]["p23"]
    for upper, n, courses in zip(CUTS, h["distinct_rooms"], h["scheduled_classes"], strict=True):
        yield {"school_id": d["school_id"], "period": "2021", "source": URL + "#page=23", "range": interval(upper),
               "rooms_by_capacity": n, "classes_by_enrollment": courses, "time_available": None}


def progress_rows():
    d = read(FILE)
    yield from progress(d, validate(d), "virginia_as_historical_capacity_and_enrollment", FILE,
                        "historical_draft_mixed_levels_no_meeting_or_room_ids_no_student_assignment")


if __name__ == "__main__":
    cli(FILE, validate, collect)
