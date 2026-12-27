"""Audit aggregated Fall 2019 registrations. Never equate enrollment with requested schedules."""

from __future__ import annotations

from math import comb
from pathlib import Path

from ...campus.protocol import digest
from ..relocations.review import NONE, read, require
from .aggregate import CSV_SHA, CSV_URL, LOAD_BANDS, PAIR_BANDS, SIZE, SIZE_BANDS


HERE = Path(__file__).resolve().parent
EVIDENCE = "2e8ca269fe7390d5d3e6293ecf2a28199a4915530eeaeb7d79959534f0d627b2"
FROZEN = "2f1aad35d6e66b750873b6afe98dbc4849c0f6921ea7ab57f93b9b5e0a172e06"


def load():
    refs = read(HERE / "references.json")
    require(digest(refs) == EVIDENCE, "Revisit the public reference scope")
    source = refs["source_files"]["anonymous_graph"]
    require((source["url"], source["sha256"], source["bytes"]) == (CSV_URL, CSV_SHA, SIZE),
            "Source or checksum changed")
    return refs, read(HERE / "summary.json")


def _positive_counts(d):
    if isinstance(d, dict):
        for value in d.values():
            _positive_counts(value)
    else:
        require(type(d) is int and d >= 0, "Nonaggregate field")


def _band_sums(rows, bands, total, label, amount):
    require(set(rows) == {name for _, name in bands}, "Unknown bands")
    require(sum(v[label] for v in rows.values()) == total, "Group count mismatch")
    for i, (low, name) in enumerate(bands):
        row = rows[name]
        require(low * row[label] <= row[amount], "Band lower limit")
        if i + 1 < len(bands):
            require(row[amount] <= (bands[i + 1][0] - 1) * row[label], "Band upper limit")


def _check_graph(g):
    loads, pairs = g["course_load"], g["class_pair_weights"]
    _band_sums(loads, LOAD_BANDS, g["people"], "people", "registrations")
    _band_sums(pairs, PAIR_BANDS, g["distinct_class_pairs"], "unique_class_pairs", "pair_occurrences")
    require(sum(v["registrations"] for v in loads.values()) == g["registrations"], "Registration count")
    require(sum(v["pair_occurrences"] for v in pairs.values()) == g["class_pair_occurrences"]
            == sum(v["pair_occurrences"] for v in loads.values()), "Pair marginals disagree")
    require(g["distinct_class_pairs"] <= comb(g["classes"], 2)
            and g["unique_peer_pairs"] <= comb(g["people"], 2)
            and g["peer_pair_occurrences"] - g["unique_peer_pairs"] == g["excess_peer_occurrences"],
            "Projection counts disagree")
    any_pair = every_pair = 0
    require(g["people_with_pairs"] <= g["people"], "Unexpected pair population")
    for k in ("2", "5", "10"):
        row = g["below_weight"][k]
        require(every_pair <= row["every_pair"] <= row["any_pair"] <= g["people_with_pairs"]
                and any_pair <= row["any_pair"], "Invalid nested coverage")
        any_pair, every_pair = row["any_pair"], row["every_pair"]


def _check_sizes(by_size, g, own):
    bins, large = by_size["bands"], by_size["at_least_100"]
    require(set(bins) == {k for _, k in SIZE_BANDS}, "Class size bands")
    require(sum(r["classes"] for r in bins.values()) == g["classes"]
            and sum(r["registrations"] for r in bins.values()) == g["registrations"],
            "Class size margins disagree")
    if own:
        _band_sums(bins, SIZE_BANDS, g["classes"], "classes", "registrations")
    for r in [*bins.values(), large]:
        require(r["at_least_two"] <= r["people"] <= g["people"]
                and r["people"] + r["at_least_two"] <= r["registrations"], "Impossible union count")
    a, b = bins["100–199"], bins["200+"]
    require(a["registrations"] + b["registrations"] == large["registrations"]
            and max(a["people"], b["people"]) <= large["people"] <= a["people"] + b["people"],
            "Invalid large-class union")
    return {"classes": a["classes"] + b["classes"], **large}


def compare(refs, data):
    _positive_counts(data)
    ug, all_levels = data["level0"], data["all_levels"]
    require(data["field_categories"] == 6 and refs["rows"] == data["records"] == all_levels["registrations"],
            "Archive scope changed")
    for key in ("level0", "all_levels"):
        _check_graph(data[key])
        comparison = refs["published_2019"][key]
        require(all(data[key][k] == v for k, v in comparison.items()
                    if key == "level0" or k != "unique_peer_pairs"), "Original aggregate mismatch")
    require(all(all_levels[k] == v for k, v in refs["published_2021"]["restated_2019"].items()),
            "Restated all-level graph mismatch")
    published = refs["published_2019"]["all_levels"]["unique_peer_pairs"]
    own = _check_sizes(data["level0_by_own_size"], ug, True)
    full = _check_sizes(data["level0_by_combined_size"], ug, False)
    paper_sizes = refs["published_2019"]["level0_sizes"]
    require(data["level0_by_own_size"]["bands"]["100–199"]["classes"] == paper_sizes["from_100_to_199"]
            and data["level0_by_own_size"]["bands"]["200+"]["classes"] == paper_sizes["at_least_200"],
            "Published large-class counts differ")
    require(all(own[k] <= full[k] for k in own), "Adding enrollment cannot shrink this union")
    mixed = data["mixed"]
    require(mixed["classes"] <= ug["classes"] and mixed["registrations_level0"] <= ug["registrations"]
            and mixed["registrations_other"] <= all_levels["registrations"] - ug["registrations"],
            "Mixed course totals")
    return {"original_all_level_peer_difference": all_levels["unique_peer_pairs"] - published,
            "large_by_level0": own, "large_by_combined_registration": full,
            "change_of_size_base": {k: full[k] - own[k] for k in own}}


def build():
    refs, data = load()
    contrast = compare(refs, data)
    require(digest(data) == FROZEN, "Aggregate snapshot drift")
    return dict(schema=refs["schema"], school_id=refs["school_id"], term=refs["term"],
                checked=refs["checked"], evidence_type="real_partial", status="reference_only",
                holdout_eligible=False, archive_sha256=CSV_SHA, reference_digest=EVIDENCE,
                snapshot_digest=FROZEN, aggregate=data, contrasts=contrast, **NONE)


def reproduce(chunk=2048):
    """One opt-in download and two independent passes over the same public release."""
    from .aggregate import fetch_raw, from_bytes
    from .independent import independent

    expected = build()
    data = fetch_raw()
    calculated = from_bytes(data, chunk)
    require(calculated == expected["aggregate"], "Primary replay differs")
    independent(data, calculated)
    return expected


def progress_rows():
    x = build()
    ug = x["aggregate"]["level0"]
    coverage = {k: ug[k] for k in ("people", "classes", "registrations", "distinct_class_pairs",
                                   "class_pair_occurrences", "unique_peer_pairs")}
    coverage["scope"] = "ithaca_undergraduate_plus_pre_baccalaureate_continuing_education_enrollments"
    yield dict(school_id=x["school_id"], term=x["term"], run_id=x["schema"],
               scenario_id="published_enrollment_projection", coverage=coverage,
               evidence_type=x["evidence_type"], status=x["status"], **NONE,
               blocker="observed_registration_without_initial_demand_times_rooms_or_eligibility",
               artifact_path="university/provenance/cornell_enrollment/README.md")
