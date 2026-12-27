"""Explain scoped room movements and distinguish bulletin dates from readiness."""

from .review import load


def markdown(result):
    days = load()["days"]
    dav, first, next_day = (days[k] for k in ("davis_0623", "cmu_0911", "cmu_0912"))
    d, c1, c2 = result["rows"]
    parts = [
        "# When a teaching room closes", "",
        "Two universities published enough information to compare the original and replacement "
        "rooms for specific meetings. We checked the listed times, classroom overlaps and gaps "
        "between successive uses of the same replacement room.", "",
        f"**UC Davis** moved {d['moves']} listed meetings out of {d['source_rooms']} rooms to "
        f"{d['destination_rooms']} rooms in {d['destination_buildings']} buildings. Its busiest "
        f"{d['peak_minutes']} minutes required {d['peak_concurrent']} simultaneous rooms. "
        f"One room had a gap of only {d['min_turnover_minutes']} minutes. "
        f"[June 23, 2008 bulletin]({dav['url']})", "",
        "**Carnegie Mellon** announced Tuesday moves after flooding in a teaching room. "
        "An initial expectation of a Wednesday reopening gave way to a second day of room changes. "
        f"[September 10, 2018]({first['url']}) and [September 11, 2018]({next_day['url']})", "",
        "**Student recovery is unknown.** A published destination establishes a room assignment. "
        "The bulletins provide neither the fixed set of students losing a complete pre-event timetable "
        "nor the number who regained one within a deadline. No campus-level acceptance rate is computed.", "",
        "这些公告能核对课堂迁移和教室占用。课程代码只用于判断是否涉及本科教学，不能确定实际学生身份。"
        "同一时段列出的多门交叉课程只算一次。时间取自校方公告，不能据此推断学生何时收到通知、"
        "课程是否如期举行或原本完整获配的学生是否恢复。", "",
        "## Meetings with an undergraduate code", "",
        "| Campus day | Moves | Origin rooms | New rooms | Peak simultaneous | Meeting minutes | Shortest reuse gap |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for rec, src in zip((d, c1, c2), (dav, first, next_day), strict=True):
        gap = rec["min_turnover_minutes"]
        campus = "Davis" if rec["school_id"] == "ucdavis.edu" else "CMU"
        parts.append(f"| [{campus} · {rec['date']}]({src['url']}) | {rec['moves']} | {rec['source_rooms']} | "
                     f"{rec['destination_rooms']} | {rec['peak_concurrent']} | {rec['minutes']:,} | "
                     f"{'No reuse' if gap is None else str(gap) + ' min'} |")
    parts += [
        "", "### Course-level screen", "",
        f"- The [UC Davis classification]({dav['level_guide']}) maps 001–099 to lower division "
        f"and 100–199 to upper division. The move list contains {d['level_counts']['L']} lower-division "
        f"and {d['level_counts']['U']} upper-division codes. The university’s summer session update "
        "described a Chemistry Building evacuation. The later reopening notice still withheld two rooms "
        "and anticipated a return to normal locations on Tuesday.",
        f"- The [CMU registrar’s September 2023 guide]({first['level_guide']}#page=8) classifies the last "
        "three digits of a five-digit number as undergraduate through 599. We treat a row containing "
        "several numbers as one meeting. Tuesday included two mixed-level rows and two with a single "
        "undergraduate code. One graduate-only move and one graduate-only cancellation due to lack of space "
        "were excluded. The Wednesday announcement listed four undergraduate moves. An exam already "
        "scheduled elsewhere was unchanged and excluded.",
        "- The Davis guide was available at review and the CMU guide postdates the announcements. "
        "We have no confirmation of the exact historical classification rules. These code screens are "
        "retrospective. Neither room changes for a whole graduate program nor student enrollment counts "
        "can be inferred from the codes. Monday’s unenumerated CMU cancellations remain uncounted.", "",
        "### Timing and overlaps", "",
        "Intervals include the start and exclude the end. Across these listed rows, neither original "
        "nor replacement rooms had overlapping meetings on the same day. Simultaneous demand is a lower "
        "bound on rooms needed at those fixed times. It ignores capacity, equipment, accessibility, existing "
        "bookings and instructor and student conflicts. An unused interval in this table does not establish "
        "an available university room.", "",
        f"The Davis relocation list appeared in a **12:10 p.m. local update**. "
        f"{dav['notice_boundaries']['past']} scheduled starts were earlier, "
        f"{dav['notice_boundaries']['same']} coincided with that time and "
        f"{dav['notice_boundaries']['future']} came later. The registrar had already announced an effort "
        "to relocate classes at 11 a.m. The bulletin times cannot establish when the rooms were actually assigned. "
        f"CMU’s announcements led the first listed undergraduate meeting on each day by "
        f"{c1['lead_from_bulletin_minutes']:,} and {c2['lead_from_bulletin_minutes']:,} minutes respectively. "
        "These intervals measure the difference between a dated update and a scheduled start.", "",
        "The following sensitivity check counts back-to-back uses of a replacement room on the **same day** "
        "whose gap is shorter than a hypothetical minimum. The schools did not supply these minima. "
        "No student travel time or missed attendance is inferred.", "",
        "| Campus day | Reuse pairs | Under 5 min | Under 10 min | Under 15 min | Under 30 min |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in result["rows"]:
        counts = " | ".join(str(r["turnover_sensitivity"][str(m)]) for m in (5, 10, 15, 30))
        parts.append(f"| {r['date']} | {r['adjacent_pairs']} | {counts} |")
    parts += [
        "", "## Data and checks", "",
        f"The [published aggregates](movements.json) were reviewed {result['checked']}. They include "
        "day-specific histograms, update times in campus local time and direct source links. "
        "The release omits raw articles, course lists, room numbers and personnel names.", "",
        "- \x60duration_minutes\x60 counts meetings by length. \x60concurrent_by_minute\x60 counts minutes by simultaneous "
        "meetings from the first start to the last end, including idle minutes. The weighted totals must agree.",
        "- \x60from_room_use\x60 and \x60to_room_use\x60 count rooms by number of uses. \x60gaps_minutes\x60 counts observed "
        "gaps between adjacent uses of the same destination. No pair means the minimum is unknown.",
        "- \x60labels\x60 uses L and U for lower and upper division at Davis, S and M for undergraduate-only "
        "and mixed codes at CMU. \x60notice_boundaries\x60 partitions starts before, at and after publication. "
        "A negative \x60notice_lead_min\x60 means the first listed start preceded the update.", "",
        "\x60\x60\x60bash",
        "python -B -m university.provenance.relocations",
        "python -B -m unittest university.provenance.relocations.test_review",
        "\x60\x60\x60", "",
        "The offline checks use the grouped data. Add \x60--out <folder>\x60 for machine-readable results. "
        "For an independent row-level check, save the three linked bulletins as HTML in the order shown "
        "above, then append \x60--html davis_0623.html cmu_0911.html cmu_0912.html\x60. "
        "The parser checks dated notices and normalized records, verifies origin and destination usage, "
        "and reconstructs time histograms by sweeping start and end events. Changed records require review.", "",
    ]
    return "\n".join(parts)
