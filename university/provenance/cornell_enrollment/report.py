"""Render only aggregate counts derived from the checked anonymous archive."""

from .review import build, load


def markdown(report=None):
    x = build() if report is None else report
    refs, _ = load()
    urls = refs["sources"]
    src = refs["source_files"]
    a = x["aggregate"]
    ug, all_levels, mix = a["level0"], a["all_levels"], a["mixed"]
    delta = x["contrasts"]
    rows = [
        "# Cornell · Ithaca · Fall 2019 enrollment evidence",
        "",
        f"The archived undergraduate group contains **{ug['people']:,} people** and "
        f"**{ug['registrations']:,} registrations** in **{ug['classes']:,} class nodes**. "
        "It includes pre-baccalaureate continuing education. Two independent counting methods "
        "agree on the shared-class and shared-student totals.",
        "",
        "该档案反映已登记的历史结果。学校并未在这份公开资料中提供选课前的个人需求、拒绝记录、"
        "时段、教学人员、教室、资格或备选课程。无法把登记成功的人数用作全校排课可行率分母。"
        "本科档还含学士前继续教育人员。下列全部数字只用于开发分析。",
        "",
        "## What is being counted?",
        "",
        "Independent sections are separate nodes. The study combines cross-listed and co-meeting "
        "classes and includes low-credit classes. It excludes study abroad, offerings away from Ithaca, "
        "12 asynchronous distance courses and specified executive education and joint programs. "
        "The archive was extracted in March 2020. The reader verifies the two level codes against "
        "the published totals. Code 0 matches the undergraduate column. Code 1 includes graduate and "
        "post-baccalaureate continuing education. The numbered descriptions in the codebook list the "
        "categories without spelling out the stored 0 and 1 codes.",
        "",
        "Each observed registration links one person and one class node. Two classes sharing a person "
        "form a class pair, weighted by the number of shared registrants. Two people sharing a class "
        "form a peer pair, weighted by the number of shared classes. Each distinct pair counts once "
        "regardless of weight. An overlap in registration does not establish a collision on a calendar.",
        "",
        "| Quantity | Undergraduate group | All levels for reconciliation |",
        "| --- | ---: | ---: |",
    ]
    for field, label in (
            ("people", "People"), ("classes", "Class nodes"), ("registrations", "Registrations"),
            ("distinct_class_pairs", "Distinct class pairs sharing a person"),
            ("class_pair_occurrences", "Class pair weights summed over people"),
            ("unique_peer_pairs", "Distinct peer pairs sharing a class"),
            ("peer_pair_occurrences", "Peer pair weights summed over classes"),
            ("excess_peer_occurrences", "Peer occurrences beyond the first per pair")):
        rows.append(f"| {label} | {ug[field]:,} | {all_levels[field]:,} |")
    rows += [
        "",
        "**A source discrepancy** · Both replays reproduce the 2020 publication’s undergraduate "
        "column. At all levels the 2020 paper reports 5,832,358 unique peer pairs. The anonymous "
        "archive gives 5,832,360, agreeing with the 2021 paper’s restatement of the 2019 graph. "
        f"The difference of {delta['original_all_level_peer_difference']} pairs remains unexplained. "
        "The original figure is preserved.",
        "",
        "## How much co-enrollment would a frequency cutoff hide?",
        "",
        "| People in common | Distinct class pairs | Sum of weights |",
        "| --- | ---: | ---: |",
    ]
    for key, row in ug["class_pair_weights"].items():
        rows.append(f"| {key} | {row['unique_class_pairs']:,} | {row['pair_occurrences']:,} |")
    rows += [
        "",
        f"Of {ug['people_with_pairs']:,} undergraduate-group participants with at least two nodes, "
        "the following numbers have some or all of their pairs below each hypothetical cutoff. "
        "A person is counted once per column and cutoff. These are sensitivity diagnostics. "
        "No pair was discarded in either graph.",
        "",
        "| Weight below | People with at least one such pair | People with every pair below |",
        "| ---: | ---: | ---: |",
    ]
    for key, row in ug["below_weight"].items():
        rows.append(f"| {key} | {row['any_pair']:,} | {row['every_pair']:,} |")
    rows += [
        "",
        "## How many courses are linked to each person?",
        "",
        "| Class nodes per person | People | Registrations | Within-person class pair occurrences |",
        "| --- | ---: | ---: | ---: |",
    ]
    for key, row in ug["course_load"].items():
        rows.append(f"| {key} | {row['people']:,} | {row['registrations']:,} | {row['pair_occurrences']:,} |")
    rows += [
        "",
        "Node counts include low-credit and co-meeting conventions. They cannot determine cognitive "
        "load, credit hours or time on campus.",
        "",
        "## Why keep registrations from other levels?",
        "",
        f"{mix['classes']:,} class nodes serve both groups. They carry {mix['registrations_level0']:,} "
        f"registrations from the undergraduate group and {mix['registrations_other']:,} from other levels. "
        "Changing only the basis used to count class size changes how many students appear in large "
        "classes. The following table keeps the same undergraduate group throughout.",
        "",
        "| Basis for at least 100 registrations | Classes | Registrations in group | People | In at least two |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for k, label in (("large_by_level0", "Group alone"),
                     ("large_by_combined_registration", "All levels"),
                     ("change_of_size_base", "Difference")):
        q = delta[k]
        rows.append(f"| {label} | {q['classes']:,} | {q['registrations']:,} | "
                    f"{q['people']:,} | {q['at_least_two']:,} |")
    rows += [
        "",
        "The threshold is descriptive, matching published size bands. The difference does not "
        "measure room shortages. Class counts cannot establish simultaneous attendance or room capacity.",
        "",
        "## Limits of a before-and-after comparison",
        "",
        "The follow-up paper’s Fall 2020 in-person network covers 11,674 Ithaca students at all levels, "
        "1,735 class nodes and 30,637 registrations. This excludes students without in-person classes. "
        "The authors explicitly could not link students across years. In the preprint metadata they "
        "state that they lacked permission to release Fall 2020 enrollment data. This review uses only "
        "the published 2020 aggregates. No across-year difference counts people losing or regaining "
        "their schedules. Both terms are excluded from independent acceptance.",
        "",
        "## Public sources",
        "",
        f"- Weeden and Cornwell, 2020. [OSF data component]({urls['data']}) and "
        f"[parent project]({urls['project']}). [Component metadata]({urls['node']}) "
        f"identifies [CC0 1.0]({urls['license']}) for the data component. Each publication has its own terms.",
        f"- [One-page codebook]({src['readme']['url']}) and "
        f"[anonymous archive metadata]({src['anonymous_graph']['metadata']}). "
        "[Local reference manifest](references.json) records file checksums, scopes and dates.",
        f"- Weeden and Cornwell, [2020 article]({urls['article_2020']}). "
        f"[Published PDF]({urls['tables_2020']}), data definitions and Tables 1 and 2 on pp. 226 and 229.",
        f"- Weeden, Cornwell and Park, [2021 article]({urls['article_2021']}). "
        f"[Published PDF]({urls['tables_2021']}), Table 1 on p. 78 and notes 1 and 5 on p. 81. "
        f"[Data availability statement]({urls['statement_2020']}) and [Cornell account]({urls['overview']}).",
        "",
        "## Reproduction",
        "",
        "The default check validates [aggregate margins](summary.json), published comparisons and fixed "
        "digests without contacting OSF. The optional replay reads the 2,788,834-byte public archive "
        "into memory. It verifies SHA-256 before parsing, discards broad field labels after checking "
        "the schema and keeps no original identifiers in the analysis output. One implementation uses "
        "weighted pairs and blocked bit sets. The second uses a SQLite join in memory, independent "
        "size thresholds and set unions. Neither exports rows, edge lists, person-level schedules or "
        "course-to-person maps. No enrichment or record linkage is attempted.",
        "",
        "~~~sh",
        "python -B -S -m unittest university.provenance.cornell_enrollment.test_review",
        "python -B -S -m university.provenance.cornell_enrollment --out output/dec27/provenance/cornell",
        "python -B -S -m university.provenance.cornell_enrollment --replay",
        "~~~",
        "",
    ]
    return "\n".join(rows)
