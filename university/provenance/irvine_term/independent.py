"""Second read of printed facts and a separate relational reconciliation.

Neither aggregation nor physical-group construction from the production
path is used here. Both readers share input text and the page catalogue.
"""
from __future__ import annotations

from collections import Counter
import re
import sqlite3

from ..relocations.review import require


def second_read(lines, page, actual):
    # Start each block from the row header, then read counts from the right.
    marker = re.compile(r"^Code\s*\|")
    printed = re.compile(r"^[0-9]{5}\s*\|")
    boundary = [i for i, s in enumerate(lines) if marker.search(s.strip())]
    indices = [i for i, s in enumerate(lines) if printed.search(s.strip())]
    require(len(indices) == len(actual), "Independent row count")
    keys = set()
    for pos, (start, row) in enumerate(zip(indices, actual, strict=True)):
        header_at = max(i for i in boundary if i < start)
        before = max((i for i in indices[:pos] if i < header_at), default=-1)
        found = []
        for line in lines[before+1:header_at]:
            label = " ".join(line.strip(" |").split())
            lead = page.abbreviation+" "
            if not label.startswith(lead):
                continue
            token, separator, rest = label[len(lead):].partition(" ")
            if (separator and token.isalnum() and any(c.isdecimal() for c in token)
                    and rest.split(" ")[0].lower() not in {"course:", "courses:", "is", "and", "or"}
                    and (rest[-1] not in ".:" or rest.isupper())):
                found.append(token)
        require(found == [row.token], f"Independent title check in {page.stem}")
        keys.add(header_at)
        labels = [t.strip() for t in lines[header_at].split("|")]
        end = indices[pos+1] if pos+1 < len(indices) else len(lines)
        chunk, i = lines[start], start+1
        while len(chunk.split("|")) < len(labels) and i < end:
            chunk += " "+lines[i]
            i += 1
        cols = [" ".join(t.split()) for t in chunk.split("|")]
        require(len(cols) == len(labels), "Second read cannot find the full row")
        start_tail = 1 + int("Nor" in labels)
        terms = cols[-(7+start_tail):]
        require(terms[0] == str(row.cap), "Max from right")
        paired = [int(k) for k in terms[1].split("/")]
        require(paired == ([row.own] if row.combined is None else [row.own, row.combined]),
                "Enr from right")
        wl = str(row.queue) if row.queue is not None else (
            "n/a" if row.switched_off is None else f"off({row.switched_off})")
        require(terms[2].lower() == wl and int(terms[3]) == row.requests,
                "Queue type or Req from right")
        require(row.reserved == (None if "Nor" not in labels or terms[4].lower() == "n/a"
                                 else int(terms[4])), "Nor from right")
        require(cols[0:4] == [row.code, row.kind, row.section, row.units]
                and cols[5:7] == [row.clock, row.place] and cols[-4] == row.limit
                and cols[-1] == row.status, "Identity, clock or status")
        peers = []
        for line in lines[i:end]:
            note = line.strip(" |")
            if note.lower().startswith("(same as "):
                peers.extend(re.findall(r"\b[0-9]{5}\b", note))
        require(sorted(peers) == list(row.peers), "Second read of cross-list note")
    require(keys == set(boundary), "Unused heading in independent parse")


def division(page, token):
    if page.abbreviation == "CampRec":
        return "recreation"
    first = next(i for i, c in enumerate(token) if c.isdigit())
    number = 0
    for ch in token[first:]:
        if not ch.isdigit():
            break
        number = number*10 + int(ch)
    require(number, "Unnumbered course")
    return "other" if number >= 200 else "upper" if number >= 100 else "lower"


def relational(pages, records, report):
    """Run GROUP BY on each page and rebuild closed link sets by equality."""
    db = sqlite3.connect(":memory:")
    try:
        db.execute("""CREATE TABLE printed(
            code TEXT PRIMARY KEY, slot INTEGER, level TEXT, cap INTEGER,
            own INTEGER, joint INTEGER, q INTEGER, off INTEGER, req INTEGER,
            protected INTEGER, status TEXT, kind TEXT, units TEXT, restriction TEXT,
            clock TEXT, room TEXT, linked INTEGER)""")
        blocks = {}
        for row in records:
            level = division(pages[row.page-1], row.token)
            db.execute("INSERT INTO printed VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (row.code, row.page, level, row.cap, row.own, row.combined, row.queue,
                        row.switched_off, row.requests, row.reserved, row.status, row.kind,
                        row.units, row.limit, row.clock, row.place, int(bool(row.peers))))
            if row.peers:
                key = frozenset((row.code, *row.peers))
                blocks.setdefault(key, {})[row.code] = row
        page_totals = db.execute("SELECT slot, count(*) FROM printed GROUP BY slot").fetchall()
        require(dict(page_totals) == {p.ordinal: m["codes"] for p, m in
                zip(pages, report["by_page"], strict=True) if m["codes"]}, "Index GROUP BY failed")
        query = """SELECT slot, count(*) AS ug, sum(level='lower') AS lower, sum(level='upper') AS upper,
            sum(cap=0) AS max_zero, sum(cap=999) AS max_999, sum(own>cap) AS own_above_max,
            sum(req<own) AS below, sum(req=own) AS equal, sum(req>own) AS above,
            sum(max(own-req,0)) AS shortfall, sum(own) AS own, sum(req) AS requests,
            sum(status='OPEN') AS open, sum(status='Waitl') AS waiting, sum(status='FULL') AS full,
            sum(status='NewOnly') AS new_only, count(q) AS queue_visible, count(off) AS queue_off,
            sum(q IS NULL AND off IS NULL) AS queue_na, sum(q) AS wl_sum,
            count(protected) AS nor_visible, sum(protected) AS nor_sum,
            sum(units='0') AS zero_units, sum(kind IN ('Lab','Dis')) AS lab_or_disc,
            sum(units='0' AND kind IN ('Lab','Dis')) AS zero_lab_or_disc,
            sum(restriction<>'') AS marked, sum(restriction GLOB '*[EFGHIJ]*') AS grades,
            sum(restriction GLOB '*[LMNO]*') AS major,
            sum(restriction GLOB '*[BX]*') AS permission,
            sum(restriction GLOB '*A*') AS prerequisite,
            sum(clock LIKE '%TBA%') AS tba_clock, sum(room LIKE '%TBA%') AS tba_place,
            sum(clock LIKE '%TBA%' OR room LIKE '%TBA%') AS tba_any,
            sum(room LIKE '%ON LINE%') AS online_place, sum(linked) AS shared
            FROM printed WHERE level IN ('lower','upper') GROUP BY slot"""
        result = db.execute(query)
        fields = [col[0] for col in result.description]
        found = set()
        for entry in result:
            idx = entry[0]
            found.add(idx)
            rollup = report["by_page"][idx-1]
            for k, v in zip(fields[1:], entry[1:], strict=True):
                require(rollup[k] == v, f"SQL disagrees in page {idx} / {k}")
        require(found == {i+1 for i, rollup in enumerate(report["by_page"]) if rollup["ug"]},
                "UG groups do not match")
        closed = [list(by_id.values()) for key, by_id in blocks.items() if key == set(by_id)]
        totals = report["links"]["all"]
        named = set().union(*blocks)
        incoming_ug = sum(row.code in named and not row.peers
                          and division(pages[row.page-1], row.token) in ("lower", "upper")
                          for row in records)
        require(incoming_ug == totals["ug_incoming_only"], "One-way links lost")
        require(len(closed) == totals["closed"] and sum(map(len, closed)) == totals["closed_codes"],
                "Second closed-set count")
        diag = Counter()
        for group in closed:
            for field in ("cap", "combined", "clock", "place", "kind", "status", "units"):
                if any(getattr(t, field) != getattr(group[0], field) for t in group[1:]):
                    diag["different_"+field] += 1
            enrollment = sum(r.own for r in group)
            if any(r.combined != enrollment for r in group):
                diag["enrollment_residual"] += 1
        for tag in ("different_cap", "different_combined", "different_clock", "different_place",
                    "different_kind", "different_status", "different_units", "enrollment_residual"):
            require(diag[tag] == totals["declared_flags"].get(tag, 0), "Second peer check "+tag)
    finally:
        db.close()
