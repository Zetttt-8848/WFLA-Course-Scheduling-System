"""Join original program IDs, count anchors and check every displayed semester subtotal."""
from __future__ import annotations

from collections import Counter, defaultdict

from ...verify import require
from . import source

SEASONS = ("fall","spring")
ORDER = {v:k for k,v in enumerate(["one","two","fall","spring",None])}


def program(page,item):
    anchors = [r for r in page["rows"] if r["codes"]]
    years = sorted({r["year"] for r in anchors})
    seasonal = sorted({r["year"] for r in anchors if r["term"] in SEASONS})
    return dict(program_id=item["program_id"],program=item["name"],degree=item["degree"],
                evidence_scope=page["scope"],source_url=page["canonical"],
                archived_address_differs=item["url"] != page["canonical"],
                entry_notice=page["entry_notice"],verified_open_for_new_students=None,
                distinct_page_code_mentions=len(page["course_tokens"]) if page["scope"]=="bachelor" else None,
                study_outlines=len({a["track"] for a in page["rows"]}),
                printed_years_with_code=" ".join(map(str,years)),
                explicit_season_years_with_code=" ".join(map(str,seasonal)),
                optional_research_rows=len(page["options"]),confirmed_availability=None,verified_student_count=None)


def positions(page):
    groups = defaultdict(list)
    for r in page["rows"]:
        groups[(r["track"],r["year"],r["term"])].append(r)
    for (track,year,term),rows in sorted(groups.items(),key=lambda x:(x[0][0],x[0][1],ORDER[x[0][2]])):
        headings = [r["printed_total"] for r in rows if r["printed_total"] is not None]
        items = [r for r in rows if r["printed_total"] is None]
        require(len(headings) <= 1 and items,"Invalid position group")
        amount = sum(r["units"] for r in items) if headings and all(r["units"] is not None for r in items) else None
        total = headings[0] if headings else None
        if total is not None:
            require(amount == total,f"Heading mismatch {page['path']} {track} {year} {term}")
        yield dict(path=page["path"],track=track,year=year,position=term if term in ("one","two") else None,
                   printed_season=term if term in SEASONS else None,lines=len(items),
                   lines_with_code=sum(bool(r["codes"]) for r in items),
                   shared_row_lines=sum("shared_row" in r["flags"] for r in items),
                   shared_row_codes_unassigned=sum(len(r["codes"]) for r in items if "shared_row" in r["flags"]),
                   printed_units=total,sum_of_lines=amount,student_units=None,teaching_minutes=None)


def review(items):
    pages,programs = source.directory()
    joined,terms,rules = [],[],[]
    for page,old in zip(items,pages,strict=True):
        entries = programs[old["url"]]
        require(page["path"] == source.key(old["url"])
                and page["scope"] == source.scope(page["path"],entries), "Mismatched page")
        joined.extend(program(page,entry) for entry in entries)
        terms.extend(positions(page))
        for row in page["options"]:
            rules.append(dict(row,path=page["path"],prior_options=" | ".join(row["prior_options"]),
                              mandatory_for_program=None,term=None))
    coded = [p for p in joined if p["printed_years_with_code"]]
    graded = [p for p in terms if p["printed_units"] is not None]
    report = dict(school_id=source.SCHOOL,checked="2026-12-27",archive_accessed="2026-12-20",
                  current_bulletin="2026-27",page_specific_edition=None,individual_effective_edition=None,
                  primary_records=len(joined),archived_addresses=len(items),
                  canonical_sources=len({p["canonical"] for p in items}),
                  canonical_substitutions=sum(i["canonical"]!=p["url"] for i,p in zip(items,pages,strict=True)),
                  entry_closed_by_program=dict(Counter(p["entry_notice"] for p in joined if p["entry_notice"])),
                  scope_by_program=dict(Counter(p["evidence_scope"] for p in joined)),
                  bachelor_pages_with_code_mentions=sum(bool(p["course_tokens"]) for p in items),
                  bachelor_records_with_page_mentions=sum(bool(r["distinct_page_code_mentions"]) for r in joined),
                  direct_bachelor_code_tokens=sum(sum(p["course_tokens"].values()) for p in items),
                  distinct_direct_bachelor_code_tokens=len({k for p in items for k in p["course_tokens"]}),
                  sources_with_year_series=sum(bool(i["rows"]) for i in items),
                  records_with_year_codes=len(coded),
                  records_with_all_four_year_codes=sum(r["printed_years_with_code"]=="1 2 3 4" for r in coded),
                  records_with_explicit_season_code=sum(bool(r["explicit_season_years_with_code"]) for r in coded),
                  outlines=len({(t["path"],t["track"]) for t in terms}),
                  printed_credit_checks=len(graded),semester_amounts=dict(sorted(Counter(str(t["printed_units"])
                      for t in graded).items())),
                  research_programs=sum(bool(p["optional_research_rows"]) for p in joined),
                  conditional_research_rows=len(rules),demand=None,staff_capacity=None,observed_sections=None,
                  student_assignment=None,N=None,K=None,pass_95=None,hard_violations=None)
    return report,joined,terms,rules
