"""Extract structured map attributes, never descriptions or personal information."""
from __future__ import annotations

from collections import Counter
import re
from urllib.parse import urljoin

from ...plans.parse import text
from ...verify import require

INDEX = "https://advising.grainger.illinois.edu/degree-programs/curriculum-maps"
ROOT = "https://grainger.illinois.edu/academics/undergraduate/majors-and-minors/"
PHYSICS = "https://physics.illinois.edu/academics/undergraduates/physics"
PHYSICS_MAP = "https://physics.illinois.edu/academics/undergraduates/curriculum-map"
SBE = "Synthetic Biological Engineering"
SBE_SLUG = "abe-sbe-fa2024"
SEMESTERS = [season + " " + year + " Year" for year in ("First", "Second", "Third", "Fourth")
             for season in ("Fall", "Spring")]
COURSE = re.compile(r"([A-Z&]+) (\d{3}[A-Z]*)")
LEGEND_CLASSES = ["prereq", "prereq immediate", "prereq immediate coreq", "coreq", "postreq"]


def document(raw):
    from lxml import html
    return html.fromstring(raw.decode("utf-8"))


def listing(raw):
    entries = []
    for heading in document(raw).xpath("//h3"):
        for link in heading.xpath("following-sibling::*[1]//a[@href]"):
            url = urljoin(INDEX, link.get("href"))
            status = ("direct" if url.startswith(ROOT) else
                      "via_sibling" if text(link) == SBE else "outside_map_host")
            entries.append({"index_row": len(entries) + 1, "program": text(heading),
                            "label": text(link), "url": url, "status": status})
    return entries


def year_links(doc, origin):
    for link in doc.xpath("//main//a[@href]"):
        url = urljoin(origin, link.get("href"))
        label = text(link)
        if url.startswith(ROOT) and re.search(r"Academic Catalog [Yy]ears?\b.*20\d\d", label):
            yield label, url


def discover(entries, get):
    """Reconcile a broken relative link through another indexed map and isolate old editions."""
    direct = [r for r in entries if r["status"] == "direct"]
    extra = {}
    for row in direct:
        for label, url in year_links(document(get(row["url"])), row["url"]):
            if any(t["url"] == url for t in direct):
                continue
            if url in extra:
                require(extra[url][0] == row["program"] and extra[url][1] == label, "two parent labels")
            else:
                extra[url] = (row["program"], label, row["url"])
    abe = next(r for r in entries if r["status"] == "via_sibling")
    parent, label, page = extra.pop(ROOT + SBE_SLUG)
    require(parent == abe["program"] and label.startswith(SBE) and abe["url"].endswith(SBE), "SBE link")
    specs = [{**r, "via": INDEX} for r in direct]
    specs.append({**abe, "url": ROOT + SBE_SLUG, "via": page})
    for url, (program, label, via) in extra.items():
        require(re.search(r"prior to |2022 and 2023|2021-2022$", label), "review additional map")
        specs.append({"program": program, "via": via, "url": url, "index_row": None,
                      "status": "historical", "label": label})
    return specs


def tokens(value):
    values = value.split()
    require(all(re.fullmatch(r"[A-Z0-9&/-]+", t) for t in values), "reference token")
    return values


def edge_groups(item):
    """One row per distinct map token. No implication that all listed options are required."""
    pre, co = item["pre"], item["co"]
    return {"pre_only": list(dict.fromkeys(t for t in pre if t not in co)),
            "co_only": list(dict.fromkeys(t for t in co if t not in pre)),
            "credit_or_concurrent": list(dict.fromkeys(t for t in pre if t in co))}


def credits(value):
    require(re.fullmatch(r"\d+(\.5)?", value), "credit scale")
    return float(value) if "." in value else int(value)


def item(div):
    key = div.get("data-id")
    label = div.get("data-label")
    require(key == label.replace(" ", "") and re.fullmatch(r"[A-Za-z0-9&/-]+", key), "item identifier")
    result = {"id": key, "credit": [credits(div.get("data-credits-" + k)) for k in ("min", "max")],
              "pre": tokens(div.get("data-pre")), "co": tokens(div.get("data-co"))}
    if div.get("class") == "item course":
        require(COURSE.fullmatch(label), "course label")
        result["code"] = label
    else:
        require(div.get("class") == "item elective" and not COURSE.fullmatch(label), "placeholder label")
        result["category"] = div.get("data-name").strip()
    return result


def terms(doc):
    table, = doc.xpath('//table[@id="courseTable"]')
    names = [text(th) for th in table.xpath('.//tr[@class="semester"]/th')]
    require(names == SEMESTERS, "year or season labels changed")
    cells = table.xpath('.//td[@data-semester][div]')
    require([c.get("data-semester") for c in cells] == list("12345678"), "not an eight-term map")
    result = []
    for i, cell in enumerate(cells):
        items = [item(d) for d in cell.xpath("./div")]
        require(items, "empty term")
        result.append({"year": i // 2 + 1, "season": names[i].split()[0].lower(), "items": items,
                       "display_sum": [sum(t["credit"][j] for t in items) for j in range(2)]})
    return result


def annotations(doc, ids):
    """Reviewable first-sentence examples only. An unparsed note is not a blank requirement."""
    rows = []
    for n, tag in enumerate(doc.xpath("//li[@data-target]"), 1):
        targets = tag.get("data-target").split("|")
        line = text(tag)
        row = {"n": n, "targets": targets}
        if not set(targets) <= ids:
            row["unmatched"] = True
        if re.search(r"\bodd\b", line, re.I):
            if re.search(r"(SP|Spring) if UIN is odd|Odd UIN is Spring", line, re.I):
                row["odd_season"] = "spring"
            elif re.search(r"FA if UIN is odd", line, re.I):
                row["odd_season"] = "fall"
            else:
                raise ValueError("rotation needs review")
            if re.search(r"SP if UIN is even", line, re.I):
                row["even_season"] = "spring"
            if re.search(r"Even (?:UIN )?is Fall", line, re.I):
                row["even_season"] = "fall"
            subject = re.match(r"(RHET 105|ME 470|SE 494 and SE 495)\b", line)
            require(subject, "rotation subject")
            row["rotation_courses"] = subject[1].split(" and ")
            if [c.replace(" ", "") for c in row["rotation_courses"]] != targets[:len(row["rotation_courses"])]:
                row["unmatched"] = True
        if line.startswith("This optional course"):
            row["optional"] = True
        if re.search("substitut|instead of|external transfer", line, re.I):
            row["substitution_note"] = True
            sentence = line.split(".")[0]
            codes = [a + " " + b for a, b in COURSE.findall(sentence.upper()) if a + b not in targets]
            if codes:
                row["mentioned"] = codes
            # Only encode reviewed constructions with a single, exact on-map target.
            if len(targets) == 1 and "unmatched" not in row:
                if line.startswith("External transfer students") and targets == ["ENG100"] and codes == ["ENG 300"]:
                    row["for_external_transfer"] = codes
                elif sentence == "Combination of ECE 496 and ECE 499 may be substituted" and targets == ["ECE445"]:
                    row["bundles"] = [["ECE 496", "ECE 499"]]
                elif sentence == "ECE 110 and either ECE 210 or ECE 211 may be substituted" and targets == ["ECE205"]:
                    row["bundles"] = [["ECE 110", "ECE 210"], ["ECE 110", "ECE 211"]]
                elif codes and ("may be substituted" in sentence or "may substitute" in sentence or
                                "can substitute" in sentence or "instead of" in sentence):
                    require(" and " not in sentence and len(codes) == len(set(codes)), "alternative logic")
                    row["bundles"] = [[c] for c in codes]
                    if "minor" in sentence:
                        scope = re.search(r"the (CS|PHYS) minor", sentence)
                        require(scope, "minor applicability")
                        row["minor_context"] = scope[1]
        rows.append(row)
    return rows


def edition(doc, spec):
    h1 = " ".join(text(t) for t in doc.xpath("//main//h1|//h1"))
    caption = text(doc.xpath('//table[@id="courseTable"]//caption')[0])
    fields = {"h1": h1, "caption": caption}
    for label, url in year_links(doc, spec["url"]):
        if url == spec["url"]:
            fields["self_link"] = re.split(r"Academic Catalog [Yy]ears? ", label)[-1]
    if spec["status"] == "historical":
        fields["parent_link"] = re.split(r"Academic Catalog [Yy]ears? ", spec["label"])[-1]
    for heading in doc.xpath("//main//h2|//main//h3"):
        marker = text(heading)
        if re.match(r"Academic Catalog [Yy]ears? .*20\d\d", marker):
            fields["heading"] = re.split(r"Academic Catalog [Yy]ears? ", marker)[-1]
    years = {k: int(m[0]) for k, label in fields.items() if (m := re.search(r"20\d\d", label))}
    fields["year_status"] = ("conflict" if len(set(years.values())) > 1 else
                             "labeled" if years else "unspecified")
    return fields


def parse(raw, spec):
    doc = document(raw)
    legend = doc.xpath('//*[@id="legend_container"]//li')
    require([e.get("class") for e in legend] == LEGEND_CLASSES, "legend class")
    require("Credit or concurrent registration required" == text(legend[2]), "overlap legend")
    grid = terms(doc)
    ids = Counter(i["id"] for t in grid for i in t["items"] if "code" in i)
    return {**spec, "edition": edition(doc, spec), "terms": grid, "path_id": spec["url"].split("/")[-1],
            "repeated_courses": sorted(k for k, v in ids.items() if v > 1),
            "notes": annotations(doc, {i["id"] for t in grid for i in t["items"]})}
