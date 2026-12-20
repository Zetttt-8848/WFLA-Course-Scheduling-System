"""Selectors for the archived publication scopes. Parse only public headings, labels
and links. Never execute embedded pages or derive a program from a course number.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlsplit

from .model import clean


def txt(node):
    return clean(node.get_text(" ", strip=True)) if node else ""


def bare(node):
    return clean(node.get_text()) if node else ""


def link(node):
    return node.get("href") if node else None


def match(pattern, label):
    result = re.search(pattern, label, re.I)
    return result[1] if result else None


def comma_degree(title):
    return match(r",\s*((?:B[A-Z.]+|Bachelor of [A-Za-z &]+)(?: or B[A-Z.]+)?)(?=:|$)", title)


def trailing_degree(title):
    return match(r"\(((?:[A-Z]+-)?B[A-Z.,/ +\-]+)\)$", title)


def secondary(title):
    return bool(re.search(r"second(ary)? major|supplementa(?:ry|l) major|adjunct major|co-major", title, re.I))


def kind_of(title, fallback="major"):
    """Only for listings in a directory known to mix these types."""
    if re.search(r"\bMinor\b", title, re.I):
        return "minor"
    if re.search(r"\bCertificate\b", title, re.I):
        return "certificate"
    if re.search(r"\bUndeclared\b", title, re.I):
        return "undeclared"
    if secondary(title):
        return "secondary"
    return fallback


def indexed(p, values, refs):
    for row in values:
        name = row[0]
        if p.school_id == "umich.edu":
            kind = "track" if "Sub-major" in name else kind_of(name)
            uid = p.unit(row[1])
            p.add(name, kind, units=[uid], identity=row[1], locator=name + " | " + row[1])
        elif p.source_id.endswith("/departments"):
            p.unit(name, "subject", parent=p.unit("School of Arts and Sciences"))
        elif p.school_id == "vanderbilt.edu":
            p.add(name, "joint" if "Blair-to-Peabody" in name else "degree",
                  locator=name + " / " + row[1])
        elif p.school_id == "princeton.edu":
            units = refs.get((name, row[1]), ())
            p.add(name, "major", row[1], units=units, locator=name + " | " + row[1])
        else:
            p.add(name, "degree", row[1], locator=name + " | " + row[1])


def facts(p, s, refs):
    # Count-only evidence. Do not synthesize missing rows to force reconciliation.
    pass


def title_key(name):
    return re.sub(r"[^a-z0-9]", "", name.lower().replace("&", "and"))


def princeton_units(p, s, refs):
    school = p.unit("School of Engineering and Applied Science")
    for a in s.select("main a[href]"):
        name = txt(a).replace(" & ", " and ")
        if name.endswith(" Engineering") and name.startswith(("Q and A", "What")):
            continue
        if name == "Computer Science" or name.endswith(" Engineering"):
            unit = p.unit(name, "subject", parent=school, href=link(a))
            refs[(name, "B.S.E.")] = [school, unit]


def caltech_divisions(p, s, refs):
    group = next(t.find_parent("ul") for t in s.select("a[href]") if txt(t) == "Biology and Biological Engineering")
    for a in group.select("a[href]"):
        p.unit(txt(a), "division", href=link(a))


def virginia_schools(p, s, refs):
    for a in s.select("a.related-news-item[title]"):
        if "Undergraduate" in txt(a.select_one("p.category")):
            host = urlsplit(link(a)).hostname.removeprefix("www.")
            refs.setdefault("uva", {})[host] = p.unit(a["title"], href=link(a))


def yale_subjects(p, s, refs):
    for a in s.select("#textcontainer li a[href]"):
        path = urlsplit(urljoin(p.url, link(a))).path.rstrip("/")
        if "/ycps/subjects-of-instruction/" in path and txt(a):
            refs.setdefault(path, p.unit(txt(a), "subject", href=link(a)))


def duke_subjects(p, s, refs):
    for row in s.select("main table tr"):
        fields = row.select("td")
        if len(fields) != 3 or not txt(fields[0]):
            continue
        college = p.unit("Trinity College of Arts & Sciences")
        subject = p.unit(txt(fields[0]), "subject", parent=college)
        for a in fields[1].select("a"):
            key = title_key(re.sub(r", (?:BA|BS)$", "", txt(a)))
            refs.setdefault("trinity", {})[key] = [college, subject]


def penn_college(p, s, refs):
    prefix = urlsplit(p.url).path.rstrip("/").rsplit("/", 1)[0] + "/"
    label = txt(s.select_one(f'a[href="{prefix}"]'))
    unit = p.unit(label, href=prefix)
    for a in s.select('div[id$="textcontainer"] a[href^="/undergraduate/programs/"]'):
        refs.setdefault(link(a), set()).add(unit)


def penn_joint(p, s, refs):
    for h in s.select("#textcontainer h2"):
        sibling = h.find_next_sibling()
        units = []
        if sibling and sibling.name == "h3":
            for label in txt(sibling).split("/"):
                name = label.replace("Engineering & Applied", "Engineering and Applied")
                units.append(p.unit(name))
        p.add(txt(h), "joint", units=units)


def brown_contacts(p, s, refs):
    for article in s.select('article[data-type="program"]'):
        name = txt(article.select_one(".component_title_link"))
        degrees = [txt(t) for t in article.select("span.component_label_post")]
        if not degrees or "Certificate" in degrees:
            continue
        key = title_key(name.removesuffix(" Concentration"))
        refs.setdefault("brown", {})[key] = (degrees, article, p)


def unc_units(p, s, refs):
    label = txt(s.select_one("h1"))
    unit = p.unit(label, "department" if "Department" in label else "subject")
    for a in s.select('div[id$="textcontainer"] a[href^="/undergraduate/programs-study/"]'):
        refs.setdefault(link(a), set()).add(unit)


def mit(p, s, refs):
    for a in s.select("#undergraduatedegreestextcontainer a[href]"):
        name = txt(a)
        if not name or "Degree Requirements" in name:
            continue
        header = txt(a.find_previous("h3"))
        units = [] if "Programs" in header else [p.unit(header)]
        p.add(name, kind_of(name), code=match(r"\((?:Course )?([^()]+)\)$", name),
              href=link(a), units=units, locator=header + " / " + name)


def harvard(p, s, refs):
    for row in s.select("li.c-accordion-item.views-row"):
        units = [p.unit(d, "division") for d in txt(row.select_one(".division")).split(", ") if d]
        p.add(txt(row.select_one(".title")), "concentration", txt(row.select_one(".degrees")),
              units=units, href=link(row.select_one("a")))


def yale(p, s, refs):
    for row in s.select("#textcontainer .hangindent"):
        name = txt(row)
        href = link(row.select_one("a"))
        p.add(name, kind_of(name), match(r"\((B\..+)\)$", name), href=href,
              units=[refs.get(href.rstrip("/"))] if href else [])


def caltech(p, s, refs):
    for a in s.select('a[href*="/graduation-requirements-all-options/"]'):
        name = txt(a)
        code = match(r"(?:Option(?: and Minor)?|Minor) \(([A-Za-z]+)\)", name)
        if code:
            p.add(name, "major" if "Option" in name else "minor", code=code, href=link(a))


def stanford(p, s, refs):
    title = txt(s.select_one("h1"))
    head = s.select_one(".flex-col-reverse .font-serif")
    if head and "Major: Bachelor" in title:
        school = txt(head.find_next_sibling("div"))
        p.add(txt(head), "major", title.split(": ", 1)[1], units=[p.unit(school)],
              locator=txt(head) + " / " + title, identity=p.url)


def penn(p, s, refs):
    for a in s.select('.az_sitemap li a[href^="/undergraduate/programs/"]'):
        name = txt(a)
        if "Post-Baccalaureate" in name:
            continue
        degree = comma_degree(name)
        kind = "degree_track" if degree and ": " in name else ("degree" if degree else "unresolved")
        p.add(name, kind_of(name, kind), degree, href=link(a), units=refs.get(link(a), ()))


def duke(p, s, refs):
    for row in s.select(".academic-paths-item"):
        name = txt(row.select_one(".path-title"))
        types = [txt(x).rstrip(",") for x in row.select(".degree-type")]
        awards = [d for d in types if d.startswith("B.")]
        if awards:
            kind = "major"
        elif "Co-major" in types:
            kind = "secondary"
        elif name.startswith("Interdepartmental Major:"):
            kind = "joint"
        else:
            kind = kind_of(" ".join(types), "unresolved")
        units = refs.get("trinity", {}).get(title_key(name), ()) if kind == "major" else ()
        p.add(name, kind, " / ".join(awards), href=link(row.select_one(".path-title a")),
              locator=name + " " + " ".join(types), units=units)


def jhu(p, s, refs):
    for row in s.select(".item-container"):
        if "Bachelor's" not in {txt(t) for t in row.select(".keyword")}:
            continue
        name = txt(row.select_one(".title"))
        units = [p.unit(txt(t)) for t in row.select(".divisions li")]
        degree = comma_degree(name) or match(r"^(Bachelor of .+?) in ", name)
        joint = any(token in name for token in ("/Master", "B.A./M.A.", "B.S./M.S."))
        p.add(name, "joint" if joint else "degree", degree, units=units, href=link(row.find_parent("a")))


def path_map(p, s, refs):
    """Only map named, published school links. URL segments alone are insufficient."""
    labels = {}
    for a in s.select("a[href]"):
        path = urlsplit(link(a)).path
        if path.endswith("/") and txt(a) and path not in labels:
            labels[path] = txt(a)
    refs[p.school_id] = (p, labels)


def mapped(p, refs, href, pattern):
    path = match(pattern, urlsplit(href).path)
    if not path:
        return []
    ref, labels = refs.get(p.school_id, (None, {}))
    if path in labels:
        return [ref.unit(labels[path], "subject" if p.school_id == "wfu.edu" else "school", href=path)]
    return [p.unit(path.strip("/").split("/")[-1], "section", locator=path)]


def northwestern(p, s, refs):
    for a in s.select('.az_sitemap li a[href^="/undergraduate/"]'):
        name = txt(a)
        if "for " in name and "Students" in name:
            fallback = "unresolved"
        elif re.search(r"\bBA/M[A-Z]", name):
            fallback = "joint"
        elif name.endswith("Degree"):
            fallback = "degree"
        elif name.endswith("Major") or " Major, BS" in name:
            fallback = "major"
        else:
            fallback = "unresolved"
        p.add(name, kind_of(name, fallback), href=link(a),
              units=mapped(p, refs, link(a), r"^(/undergraduate/[^/]+/)"))


def chicago(p, s, refs):
    header = next(x for x in s.select("#content h2, #content h3") if txt(x) == "List of Majors")
    for a in header.find_next("p").select("a"):
        p.add(txt(a), href=link(a), units=[p.unit("The College")])


def columbia_gs(p, s, refs):
    for row in s.select("#textcontainer li"):
        header = txt(row.find_previous("h3"))
        kind = {"Majors": "major", "Minors": "minor", "Special Programs": "special",
                "Concentrations and Special Concentrations": "track"}.get(header)
        if kind:
            p.add(txt(row), kind, href=link(row.select_one("a")), units=[p.unit("School of General Studies")],
                  identity="GS", locator=header + " / " + txt(row))


def columbia_units(p, s, refs):
    school = "Columbia College" if "/columbia-college/" in p.url else "Columbia Engineering"
    for a in s.select("#textcontainer li a[href]"):
        if "Key to Course" in txt(a):
            continue
        parent = p.unit(school)
        child = p.unit(txt(a), "subject", parent=parent, href=link(a))
        refs[link(a)] = (school, [parent, child])


def columbia_programs(p, s, refs):
    path = urlsplit(p.url).path
    if path.endswith("/undergraduate-programs/"):
        path = path.removesuffix("undergraduate-programs/")
        _, units = refs[path]
        for a in s.select('#programstextcontainer a[href]'):
            title = txt(a)
            degree = trailing_degree(title)
            if "Double Major" in title or "Integrated B.S." in title or "BS/MS" in title:
                kind = "joint"
            elif degree:
                kind = "degree"
            else:
                continue
            p.add(title, kind, degree, href=link(a), units=units)
        return
    school, units = refs[path]
    title = txt(s.select_one("h1"))
    # Normalize duplicated cross-list headings only within Columbia College.
    aliases = {"history and theory of architecture": "History and Theory of Architecture",
               "visual arts and art history": "Art History+Visual Arts"}
    for h in s.select("#requirementstextcontainer h2, #requirementstextcontainer h3"):
        label = txt(h)
        name = match(r"^(?:(?:The|Joint|Combined|Special) )?Major in (.+)$", label)
        if not name and label in {"Major Requirements", "Major Requirements:", "Requirements for the Major"}:
            name = title
        if not name and label in {"GAPP Major Requirements", "Requirements for the Education Studies Major"}:
            name = "Education Studies" if "Education" in label else title
        if name:
            name = re.sub(r"\s*[–-]\s*", "-", name)
            name = aliases.get(name.lower(), name)
            kind = "joint" if name == "Art History+Visual Arts" else "major"
            if name == "CLASSICS":
                name = "Classics"
        else:
            name = match(r"^(?:Special )?Concentration in (.+)$", label)
            kind = "track"
        if name:
            p.add(name, kind, units=units, identity=school, locator=title + " / " + label)


def cmu(p, s, refs):
    prefix = "/admission/majors-programs/"
    labels = {link(a): txt(a) for a in s.select(f'a[href^="{prefix}"]')
              if "program-finder__program" not in a.get("class", ()) and 1 < len(txt(a)) < 110}
    for row in s.select("a.grid__box.program-finder__program"):
        title = txt(row.select_one("h2.program-finder__program__title"))
        badge = txt(row.select_one("span.icon-concentration"))
        kind = {"Major": "major", "Minor": "minor", "Concentration": "track"}[badge]
        path = urlsplit(link(row)).path.rstrip("/")
        parent = None
        units = []
        for path in [path.rsplit("/", 1)[0], path]:
            if path.startswith(prefix) and path in labels:
                label = labels[path]
                parent = p.unit(label, "school" if "School" in label or "College" in label else "subject",
                                href=path, parent=parent)
                units.append(parent)
        p.add(title, kind, href=link(row), units=units, locator=title + " | " + badge)


def cornell(p, s, refs):
    for a in s.select("#programsbycollegeschooltextcontainer ul li a"):
        name = txt(a)
        degree = trailing_degree(name)
        header = txt(a.find_previous(["h2", "h3"]))
        if header in {"Graduate School", "Law School", "College of Veterinary Medicine"}:
            continue
        if not degree and not name.endswith("(Minor)"):
            continue
        p.add(name, "degree" if degree else "minor", degree, href=link(a),
              units=[p.unit(header)], locator=header + " / " + name)


def brown(p, s, refs):
    for a in s.select("#textcontainer li a"):
        lookup = refs.get("brown", {}).get(title_key(txt(a)))
        degree, units = None, []
        if lookup:
            degrees, article, source = lookup
            degree = " / ".join(degrees)
            units = [source.unit(txt(t), "subject", href=link(t))
                     for t in article.select(".contact_item_org_link") if txt(t)]
        p.add(txt(a), "concentration", degree, href=link(a), units=units)


def rice(p, s, refs):
    college = department = None
    for row in s.select("#textcontainer table tr"):
        if row.select_one("th"):
            label = txt(row)
            college = p.unit(label, "school" if re.search("School|College", label) else "section")
            department = None
        elif "areaheader" in row.get("class", ()):
            department = p.unit(txt(row), "subject", parent=college)
        else:
            for a in row.select("td a"):
                name = txt(a)
                role = "degree_track" if "Major Concentration" in name else "degree"
                p.add(name, kind_of(name, role), match(r"\((B[^)]+)\)", name),
                      href=link(a), units=[college, department])


def vanderbilt(p, s, refs):
    for row in s.select("table tbody tr"):
        name = txt(row.select_one("td.column-1"))
        major = row.select_one("td.column-2 a")
        minor = row.select_one("td.column-3 a")
        if name and (major or minor):
            p.add(name, "major" if major else "minor", href=link(major or minor),
                  units=[p.unit("College of Arts and Science")])


def washu(p, s, refs):
    division = p.url.split("/")[4]
    school = {"arch": "Architecture", "architecture": "Architecture", "art": "Art",
              "artsci": "Arts & Sciences", "business": "Business", "engineering": "Engineering",
              "caps": "Continuing & Professional Studies"}[division]
    for a in s.select('#textcontainer a[href^="/undergrad/"]'):
        name = txt(a)
        degree = comma_degree(name)
        if division == "caps" and not degree:
            continue
        kind = "track" if "Specialization" in name else ("degree" if degree else "major")
        p.add(name, kind_of(name, kind), degree, href=link(a), units=[p.unit(school, "division")])


def li_label(li):
    """Text of one list item without swallowing its child programs."""
    text = " ".join(str(t) for t in li.find_all(string=True) if t.find_parent("li") is li)
    return clean(text).split(" also offered")[0].strip(" *")


def berkeley(p, s, refs):
    for button in s.select("button.collapsible-head"):
        school = txt(button.select_one(".title-wrap"))
        group = s.find(id=button["aria-controls"])
        for li in group.select("li"):
            name = li_label(li)
            parent = li.find_parent("li")
            header = li_label(parent) if parent and group in parent.parents else ""
            if not name:
                continue
            kind = "major"
            if header:
                kind = ("joint" if "M.E.T." in header else
                        "major" if header == "Engineering Science Programs" else "track")
                name = header + " / " + name
            if name == "Engineering Science Programs" or (not header and "M.E.T." in name):
                kind = "special"
            p.add(name, kind_of(name, kind), units=[p.unit(school)],
                  locator=school + " / " + name, identity="" if kind == "joint" else school)


def ucla(p, s, refs):
    for row in s.select("table.js-sortable tbody tr"):
        title, code, department, division, status = map(txt, row.select("td"))
        kind = "premajor" if re.search(r"pre[- ]?major", title, re.I) else "major"
        if status != "Active":
            kind = "inactive"
        units = [p.unit(department, "department")] if department else []
        if division:
            units.append(p.unit(division, "code"))
        p.add(title, kind, match(r"\b(B[A-Z]{1,4})\b", title), units=units, code=code,
              locator=code + " / " + title, note=status)


def nd(p, s, refs):
    for a in s.select('#textcontainer table a[href^="/undergraduate/"]'):
        name = txt(a)
        if "/courses/" in link(a) or "Department of " in name or "Institute for " in name:
            continue
        kind = kind_of(name, "major" if "(Major)" in name else "unresolved")
        p.add(name, kind, href=link(a), units=mapped(p, refs, link(a), r"^(/undergraduate/[^/]+/)"))


def emory(p, s, refs):
    for row in s.select("details"):
        summary = row.select_one("summary span span")
        if summary is None:
            continue
        name = clean(" ".join(summary.find_all(string=True, recursive=False)))
        badges = {txt(x) for x in summary.select("a")}
        if not badges.intersection({"Major", "Minor", "Bachelor's"}):
            continue
        fields = {txt(t).rstrip(":"): [txt(v).rstrip(",") for v in t.find_next("ul").select("li")]
                  for t in row.select("h3") if txt(t) in {"Degree:", "School:"}}
        if {"Bachelor's", "Master's"} <= badges:
            kind = "joint"
        elif "Major" in badges:
            kind = "major"
        elif "Area Depth" in badges or "Concentration" in badges:
            kind = "track"
        elif "Minor" in badges:
            kind = "minor"
        elif "Bachelor's" in badges:
            kind = "joint" if "Master's" in badges else "degree"
        else:
            continue
        p.add(name, kind, " / ".join(fields.get("Degree", [])),
              href=link(summary.select_one("a")), units=[p.unit(t) for t in fields.get("School", ())],
              locator=txt(summary))


def georgetown(p, s, refs):
    college = "College of Arts & Sciences"
    business = "McDonough School of Business"
    sfs = "Walsh School of Foreign Service"
    joint = {
        "Business and Global Affairs": (None, [sfs, business]),
        "International Business, Language, and Culture": (None, [college, business]),
        "Public Policy": ("Bachelor of Arts", [college, "McCourt School of Public Policy"]),
        "Environment and Sustainability": ("Bachelor of Science", [college, "Earth Commons Institute"]),
    }
    degrees = {sfs: "BSFS", business: "BSBA", "School of Health": "Bachelor of Science"}
    for item in s.select("main li"):
        department = txt(item.find_previous("h2"))
        name = bare(item).split(":")[0].split(" is a major")[0].split("(Joint degree")[0].strip()
        if name in joint:
            degree, labels = joint[name]
            p.add(name, "joint", degree, units=[p.unit(label) for label in labels],
                  locator=department + " / " + name)
        else:
            p.add(name, "major", degrees.get(department), units=[p.unit(department)],
                  href=link(item.select_one("a")), locator=department + " / " + name)
    nursing = "Bachelor of Science in Nursing"
    heading = next(h for h in s.select("main h2") if "School of Nursing" in txt(h))
    if nursing in txt(heading.find_next("p")):
        p.add(nursing, "degree", "BS", units=[p.unit(txt(heading))])


def virginia(p, s, refs):
    for li in s.select("ul.majors-list li"):
        header = txt(li.find_previous(["h2", "h3"]))
        if header == "Undergraduate Majors and Minors":
            name = txt(li)
            kind = kind_of(name, "special" if "Scholars Program" in name else "major")
            href = link(li.select_one("a"))
            host = (urlsplit(href).hostname or "").removeprefix("www.")
            units = [uid for domain, uid in refs.get("uva", {}).items()
                     if host == domain or host.endswith("." + domain)]
            p.add(name, kind, href=href, units=units)


def unc(p, s, refs):
    for a in s.select('#programsaztextcontainer li a[href^="/"]'):
        name = txt(a)
        if name.startswith("Doctor of "):
            continue
        degree = match(r"\b(B\.[A-Za-z.]+)", name)
        kind = "degree_track" if degree and re.search(r"Concentration| Track", name) else "major"
        p.add(name, kind_of(name, kind), degree, href=link(a), units=refs.get(link(a), ()))


def usc(p, s, refs):
    items = s.select("main .item-title")
    if not items:
        raise ValueError(f"unexpected USC listing layout: {p.source_id}")
    p.inventory.sources[p.source_id]["cards"] = len(items)
    for item in items:
        row = item.find_parent("li")
        name = txt(item)
        category, _, unit = txt(row.select_one("h4")).partition("|")
        kind = {"Bachelor's Degree": "degree", "Minor": "minor", "Dual Degree": "joint",
                "Combined Major": "joint", "Joint Degree": "joint",
                "Undergraduate Certificate": "certificate", "Diploma": "special"}.get(
                    category.strip(), "unresolved")
        degree = trailing_degree(name.rstrip("* "))
        if category.strip() in {"Dual Degree", "Joint Degree"} and not degree:
            continue
        unit_kind = "school" if "School" in unit or "College" in unit else "subject"
        p.add(name, kind, degree, units=[p.unit(unit, unit_kind)] if unit.strip() else [],
              identity=clean(unit), locator=txt(row.select_one("h4")) + " / " + name)


def gatech(p, s, refs):
    for node in s.select(".views-col h5"):
        title = txt(node)
        if "Dual BS" in title:
            kind = "joint"
        elif "Option" in title:
            kind = "track"
        else:
            kind = "major"
        p.add(title, kind_of(title, kind), "BS" if "BS)" in title else None, href=link(node.find_parent("a")),
              units=[p.unit(txt(node.find_previous(["h2", "h3"])))])


def ucsd(p, s, refs):
    for row in s.select("h4 + ul li"):
        name = txt(row)
        header = txt(row.find_previous("h4"))
        degree = match(r"\b(BA(?:/MIA|/MPP|/BS)?|BS)\b", name)
        kind = "joint" if degree in {"BA/MIA", "BA/MPP"} else "degree"
        p.add(name, kind, degree, units=[p.unit(header, "subject")], locator=header + " / " + name)


def bc(p, s, refs):
    for item in s.select("main li"):
        head = txt(item.find_previous("h3"))
        if not head.startswith(("Majors", "Minors")) or not item.select_one("a"):
            continue
        school = txt(item.find_previous("h2"))
        if not school:
            continue
        name = bare(item)
        kind = "minor" if head.startswith("Minors") else "major"
        if "co-concentration" in name:
            kind = "track"
        p.add(name, kind, match(r":\s*(B\..+?)\**$", name), units=[p.unit(school)],
              href=link(item.select_one("a")), locator=school + " / " + head + " / " + name)


def nyu(p, s, refs):
    for a in s.select('li.item a[href^="/undergraduate/"]'):
        title = txt(a.select_one(".title"))
        degree = trailing_degree(title) or match(r"\((BS)\) \(.*\)$", title)
        kind = "joint" if degree and "/" in degree else "degree" if degree else "unresolved"
        campus = link(a).split("/")[2]
        external = campus in {"abu-dhabi", "shanghai"}
        p.add(title, "outside" if external else kind_of(title, kind), degree, href=link(a),
              campus=campus if external else None, units=mapped(p, refs, link(a), r"^(/undergraduate/[^/]+/)"))


def tufts(p, s, refs):
    schools = {"arts_sciences": "School of Arts & Sciences", "engineering": "School of Engineering",
               "museum_fine_arts": "School of the Museum of Fine Arts at Tufts"}
    for item in s.select(".js-program"):
        classes = item.get("class", [])
        kind = "major" if "major" in classes else "minor"
        units = [p.unit(label) for prefix, label in schools.items() if prefix + "_" + kind in classes]
        p.add(txt(item.select_one("h3.program_finder_heading")), kind, units=units)


def bu(p, s, refs):
    for row in s.select(".letter li"):
        for a in row.select("a[href]"):
            degree = txt(a)
            if not degree.startswith("B") and degree not in {"UND Cert", "minor"}:
                continue
            kind = "minor" if degree == "minor" else "certificate" if degree == "UND Cert" else "degree"
            if re.search(r"[- ]to[- ]|/", degree):
                kind = "joint"
            name = txt(row).rsplit("(", 1)[0].strip()
            if row.select_one("a"):
                name = txt(row).split("( " + txt(row.select_one("a")))[0].strip()
            p.add(name, kind, degree if degree.startswith("B") else None, href=link(a),
                  locator=name + " / " + degree, units=mapped(p, refs, link(a), r"^(/academics/[^/]+/)"))


def texas(p, s, refs):
    for table, kind in [("text", "degree"), ("dualdegreeprogramstext", "joint"),
                        ("integratedprogramstext", "joint")]:
        for row in s.select("#" + table + "container table tbody tr"):
            fields = [txt(t) for t in row.select("td")]
            if len(fields) != 2 or not fields[1].startswith("B"):
                continue
            name, degree = fields
            units = [p.unit(txt(row.find_previous("h2")))] if kind == "degree" else []
            p.add(name, kind, degree, units=units, locator=table + " / " + name + " / " + degree)


def davis(p, s, refs):
    sections = {link(a): txt(a) for a in s.select('#departmentstextcontainer li a[href^="/"]')}
    for a in s.select('#programsanddegreestextcontainer li a[href^="/"]'):
        name = txt(a)
        degree = match(r"(Bachelor of .+)$", name)
        if not degree and not name.endswith("Minor"):
            continue
        header = link(a).rstrip("/").rsplit("/", 1)[0] + "/"
        units = [p.unit(sections[header], "subject", href=header)] if header in sections else []
        kind = "joint" if degree and "/Master" in degree else "degree"
        p.add(name, kind_of(name, kind), degree, units=units, href=link(a))


def irvine(p, s, refs):
    for a in s.select("#textcontainer li a"):
        if "alphabetically" not in txt(a.find_previous("h2")):
            continue
        title = txt(a)
        degree = comma_degree(title)
        p.add(title, kind_of(title, "degree" if degree else "special"), degree, href=link(a),
              units=mapped(p, refs, link(a), r"^(/[^/]+/)"))


def florida(p, s, refs):
    for item in s.select(".filter-items li.item"):
        title = txt(item.select_one(".text--title .title"))
        if not title:
            continue
        kind = txt(item.select_one(".text--title .type"))
        href = link(item.select_one("a.learn-more"))
        online = "UF Online" in kind
        role = kind.partition(" | ")[0]
        if role == "UF Online":
            role = "degree" if "Bachelor" in title else "unresolved"
        p.add(title, role, href=href, units=mapped(p, refs, href, r"^(/UGRD/colleges-schools/[^/]+/)"),
              campus="UF Online" if online else None, locator=title + " / " + kind)


def illinois(p, s, refs):
    labels = {txt(row.select_one("td.column0")): txt(row.select_one("td.column1"))
              for row in s.select("table.tbl_legend_schools tbody tr")}
    for row in s.select("#textcontainer table:first-of-type tbody tr"):
        title = txt(row.select_one("td.column0"))
        code = txt(row.select_one("td.column1"))
        for a in row.select("td.column2 a"):
            degree = txt(a)
            if degree.upper() == "MINOR":
                kind = "minor"
            elif degree == "CONC":
                kind = "track"
            elif degree == "NONE":
                kind = "undeclared"
            else:
                kind = "joint" if re.search(r"[-+]\s*M", degree) else "degree"
            codes = [part for part in re.split(r"[, ]+", code) if part]
            units = [
                p.unit(labels[c], locator=c + " / " + labels[c]) if c in labels else p.unit(c, "code")
                for c in codes
            ]
            p.add(title, kind, degree if degree.startswith("B") else None, href=link(a),
                  units=units, locator=title + " / " + code + " / " + degree)


def wisconsin(p, s, refs):
    labels = {link(a): txt(a) for a in s.select('#schoolsandcollegestextcontainer a[href^="/"]')}
    for h3 in s.select("#majorscertificatestextcontainer span.title.list h3"):
        title = txt(h3)
        href = link(h3.find_parent("a"))
        prefix = match(r"^(/undergraduate/[^/]+/)", href)
        units = [p.unit(labels[prefix], href=prefix)] if prefix in labels else []
        degree = match(r", ((?:B|JB)[A-Z ]+)(?: \(.+\))?$", title)
        p.add(title, kind_of(title, "degree" if degree else "major"), degree, href=href, units=units)


def wake(p, s, refs):
    for a in s.select('.az_sitemap li a[href^="/undergraduate/"]'):
        name = txt(a)
        degree = comma_degree(name)
        kind = ("degree_track" if degree and "Concentration" in name else "track" if "Concentration" in name
                else "degree" if degree else "unresolved")
        units = mapped(p, refs, link(a), r"^(/undergraduate/departments-programs/[^/]+/)")
        if link(a).startswith("/undergraduate/school-business/"):
            units = [p.unit("School of Business")]
        p.add(name, kind_of(name, kind), degree, href=link(a), units=units)
