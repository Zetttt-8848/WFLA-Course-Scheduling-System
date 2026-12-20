"""MIT degree chart rows, local option groups and general institute requirements."""
from __future__ import annotations

from collections import defaultdict
import re

from ..model import clean
from .mit_subjects import NUMBER, number, text

COUNTS = {k: i for i, k in enumerate("zero one two three four five six seven eight nine ten".split())}
VALUE = r"(?:\d+|" + "|".join(COUNTS) + r")"
CHOICE = re.compile(r"(?:select |choose )?(?:a minimum of |at least )?(" + VALUE +
                    r")(?:(?: to |-|\u2013)(" + VALUE + r"))? (units?|subjects?|of the following)\b", re.I)
TOTALS = {"Units in Major": "major", "Unrestricted Electives": "unrestricted",
          "Units in the Major": "major", "Units in Unrestricted Electives": "unrestricted",
          "Unrestrictive Electives": "unrestricted",
          "Units in Major That Also Satisfy the GIRs": "overlap",
          "Total Units Beyond the GIRs Required for SB Degree": "beyond",
          "Total Units": "total"}


def interval(label):
    if not label:
        return None
    match = re.fullmatch(r"\(?(\d+)(?:[-–](\d+))?\)?", label)
    if not match:
        raise ValueError(f"Unexpected MIT units {label}")
    return [int(match[1]), int(match[2] or match[1])]


def first(seq):
    return seq[0] if seq else None


def subjects(cell):
    values = []
    for node in cell.xpath('.//a[contains(concat(" ", normalize-space(@class), " "), " code ")]'):
        display = text(node)
        if not NUMBER.fullmatch(display):
            display = node.get("title", "")
        if not NUMBER.fullmatch(display):
            raise ValueError(f"unrecognized MIT subject reference {display!r}")
        values.append(number(display))
    return values


def quantity(label):
    """Only extract an explicit quantity. An open list still needs source review."""
    def count(raw):
        return int(raw) if raw.isdigit() else COUNTS[raw]
    match = CHOICE.match(label.lower())
    if not match:
        return None
    low, high, basis = match.groups()
    return {"measure": "units" if basis.startswith("unit") else "subjects",
            "range": [count(low), count(high or low)],
            "minimum": bool(re.search("at least|a minimum", match[0]))}


def row_record(row, index):
    cell = row.xpath("./td")[0]
    footnotes = [text(s) for s in row.xpath(".//sup")]
    label = clean(" ".join(cell.xpath(".//text()[not(ancestor::sup)]")))
    flags = row.get("class", "").split()
    hours = text(first(row.xpath('./td[@class="hourscol"]')))
    rec = {"row": index}
    if hours:
        rec["units"] = interval(hours)
    if footnotes:
        rec["notes"] = footnotes
    if cell.xpath('./div[contains(@style, "margin-left")]'):
        rec["indent"] = True
    if label in TOTALS:
        rec.update(kind="summary", name=TOTALS[label])
    elif "codecol" in cell.get("class", "").split():
        bundle = subjects(cell)
        if not bundle and NUMBER.fullmatch(label):
            bundle = [number(label)]
            rec["plain_text"] = True
        if not bundle or len(bundle) != label.count("&") + 1:
            raise ValueError(f"unexpected MIT subject combination: {label}")
        rec.update(kind="bundle", all=bundle)
        if "orclass" in flags:
            rec["or_previous"] = True
        if re.search(r"\bCI-M\b", text(row)):
            rec["ci_m"] = True
        if any(not NUMBER.fullmatch(text(anchor)) for anchor in cell.xpath(".//a")):
            rec["via_title"] = True
    else:
        if "areaheader" in flags:
            rec.update(kind="heading", name=label)
        else:
            rec.update(kind="text", review=True)
        if q := quantity(label):
            rec["quantity"] = q
        if refs := sorted(set(NUMBER.findall(label))):
            rec["mentions"] = refs
        # Preserve only short field classifications from narrative rows.
        for name, pattern in (
                ("approval", r"approv|permission|consult"),
                ("electives", r"elective"),
                ("track", r"track"),
                ("ci_m", r"CI-M|communication.intensive"),
                ("each_area", r"one (?:subject )?from each (?:of the )?(?:area|categor)"),
                ("prerequisite", r"prerequisite"),
                ("laboratory", r"laboratory")):
            if re.search(pattern, label, re.I):
                rec[name] = True
    return rec, label


def option_groups(rows, labels):
    """Encode row references explicitly. Never promote free text to an exhaustive menu."""
    groups = []
    for i, r in enumerate(rows):
        if r.get("or_previous") and "or_group" not in r:
            if not i or rows[i - 1]["kind"] != "bundle":
                raise ValueError("or without a preceding subject")
            members = [i]
            for b in rows[i:]:
                if not b.get("or_previous"):
                    break
                members.append(b["row"])
                b["or_group"] = i
            groups.append({"rule": "one_bundle", "at": i, "options": members})
        if r["kind"] not in {"text", "heading"}:
            continue
        label = labels[i]
        members = []
        for b in rows[i + 1:]:
            if not b.get("indent") or b["kind"] != "bundle":
                break
            members.append(b["row"])
        if not members:
            continue
        # Close only explicitly bounded, uninterrupted lists with no trailing
        # alternative prose. Other scopes are visible as unclassified menus.
        following = rows[i + 1 + len(members):i + 2 + len(members)]
        trailing_option = bool(following and following[0].get("indent") and following[0]["kind"] == "text")
        closed = (not trailing_option and "quantity" in r
                  and bool(re.fullmatch(r"(?:select|choose) [a-z0-9]+ (?:units )?of the following"
                                        r"(?: [^,:()]+)?:", label, re.I)))
        group = {"rule": "select" if closed else "list_only", "at": r["row"], "options": members}
        if closed:
            group.update(r["quantity"])
            r.pop("review", None)
        groups.append(group)
    # In an explicit choose-one-per-area pattern, keep membership in each
    # category. Repeated IDs do not authorize double counting.
    for i, r in enumerate(rows):
        if not r.get("each_area"):
            continue
        area = []
        for b in rows[i + 1:]:
            if b["kind"] == "heading":
                found = next((g for g in groups if g["at"] == b["row"] and g["rule"] == "list_only"), None)
                if not found:
                    break
                area.append(found["at"])
            elif not b.get("indent") or b["kind"] != "bundle":
                break
        if len(area) > 1:
            groups.append({"rule": "each_area", "at": r["row"], "headings": area, "review": True})
    return groups


def chart_record(code, ids, raw):
    from lxml import html
    doc = html.fromstring(raw.decode("utf-8"))
    tables = []
    for pos, table in enumerate(doc.xpath('//table[@class="sc_courselist"]'), 1):
        heading = first(table.xpath('preceding::*[self::h2 or self::h3 or self::h4 or self::h5][1]'))
        section = table.xpath('ancestor::div[contains(@id,"textcontainer")]')[-1]
        rows, labels = zip(*(row_record(r, i) for i, r in enumerate(table.xpath(".//tr"), 1)))
        is_main = rows[-1].get("name") == "beyond"
        record = {"table": pos, "tab": section.get("id"), "role": "award" if is_main else "supplement",
                  "label": clean(" ".join(heading.xpath(".//text()[not(ancestor::sup)]"))),
                  "rows": rows, "groups": option_groups(rows, labels)}
        if is_main:
            record["degree"] = text(first(section.xpath('.//h2')))
            record["gir_mentions"] = {}
            for r in section.xpath('.//table[contains(@class,"tbl_girs")]//tr'):
                for title in ("Science", "Humanities", "Restricted Electives", "Laboratory"):
                    if text(r).startswith(title) and (refs := subjects(r)):
                        record["gir_mentions"][title] = refs
        tables.append(record)
    if not any(t["role"] == "award" for t in tables):
        raise ValueError(f"No degree totals in {code}")
    return {"code": code, "program_ids": sorted(ids), "source": "degree/" + code, "tables": tables}


def gir_lists(raw):
    """Courses explicitly identified in the science, REST and laboratory tables."""
    from lxml import html
    doc = html.fromstring(raw.decode("utf-8"))
    pools = defaultdict(list)
    for part in ("science", "rest", "laboratory"):
        pool = part
        locator = f'//div[@id="{part}requirementtextcontainer"]//tr'
        for i, row in enumerate(doc.xpath(locator), 1):
            if "areaheader" in row.get("class", "") and part == "science":
                pool = "@gir:" + text(row).removesuffix(" (GIR)")
                continue
            if not (codes := subjects(row)):
                continue
            credit = int(text(first(row.xpath('./td[@class="hourscol"]'))))
            item = {"row": i, "all": codes, "units": credit}
            if part == "laboratory":
                limited = re.search(r"(\d+) units of laboratory credit", text(row))
                item["lab_units"] = int(limited[1]) if limited else credit
            if "[J]" in text(row):
                item["joint_designator"] = True
            pools[pool].append(item)
    if len(pools) != 8:
        raise ValueError("unexpected GIR structure")
    return dict(pools)
