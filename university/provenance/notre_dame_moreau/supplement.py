"""Additional source checks kept apart from the December 27 scheduling snapshot."""
from __future__ import annotations

import re
from collections import Counter
from urllib.parse import parse_qs, urlsplit

from .review import FROZEN, HERE, digest, official, read, require

CHECKED = "c8297eb0725569054cac8631a433c7d699276813308fe72bed98514794506967"


def supplemental():
    data = read(HERE / "clarifications.json")
    require(digest(data) == CHECKED and data["substrate"] == FROZEN, "Review changed clarifications")
    require(all(official("nd.edu", url) for url in data["sources"].values()), "Check source host")
    teaching = data["teaching"]
    by_title = teaching["exclusive_title_bins"]
    total = sum(by_title.values())
    require(total == teaching["directory_cards"]["faculty"]
            and total - by_title["other_title"] == teaching["overlapping_terms"]["professor"],
            "Role totals disagree")
    return data


def calendar_template(html):
    """Read only already-public timestamp parameters. Do not request the calendar service."""
    candidates = []
    for a in html.find_all("a", href=True):
        h = urlsplit(a["href"])
        if h.hostname == "calendar.google.com":
            args = parse_qs(h.query)
            if args.get("action") == ["TEMPLATE"]:
                candidates.append((args.get("dates"),args.get("ctz")))
    require(len(candidates)==1,"Review calendar template")
    return candidates[0]


def role(label):
    normalized = " ".join(label.casefold().split())
    if not re.search(r"\bprofessor\b",normalized):
        return "other_title"
    if re.search(r"\bemerit\w*\b",normalized):
        return "emeritus_wording"
    a=re.search(r"\bassistant professor\b",normalized)
    b=re.search(r"\bassociate professor\b",normalized)
    if a and b:
        return "multiple_ranks"
    if a or b:
        return "assistant" if a else "associate"
    return "other_professor_wording"


def aggregate(html):
    rows={}
    for label,expected in [("faculty","Moreau First-Year Seminar Faculty (Fall 2026)"),("peer_leaders","Peer Leaders (Fall 2026)")]:
        headers=[h for h in html.select("main h2") if h.get_text(" ",strip=True)==expected]
        require(len(headers)==1,"Review the directory date")
        ol=headers[0].find_next_sibling()
        require(ol.name=="ol" and "list-people" in ol.get("class",[]),"Review the directory structure")
        cards=ol.find_all("li",recursive=False)
        require(len(cards)==len(ol.select("li.card"))==len(ol.select("figure")),"Review role cards")
        rows[label]=len(cards)
        if label=="faculty":
            titles=[" ".join(li.select_one("p.person-title").stripped_strings) for li in cards]
            require(all(titles),"Missing title")
            ranks=Counter(map(role,titles))
            counts={t:sum(bool(re.search(r"\b"+t+r"\b",s,re.I)) for s in titles
                    ) for t in ("professor","director","dean","advisor","staff","adjunct","lecturer")}
    return dict(directory_cards=rows,exclusive_title_bins=dict(ranks),overlapping_terms=counts)
