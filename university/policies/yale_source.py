"""Public Yale College 2026-27 course headings and clock fields, no descriptions or names."""
import argparse
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

BASE = "https://catalog.yale.edu/ycps/courses/"
SLUG = re.compile(r"/ycps/courses/([a-z_]+)/")
CODE = re.compile(r"[A-Z&]{2,8} \d{2,5}[a-z]?(?: (?:or|and) [ab])?")
HEADER = re.compile(r"\*? ?[A-Z&]{2,8} \d{2,5}[a-z]?([a-z \d/A-Z&-]*)")
MARKER = re.compile(r"[MTWFRSuhHABTamp0-9,.: &/-]{1,100}")
TERM = re.compile(r"[A-Z&]{2,8} \d+L?(a or b|a|b)\b")


def plain(node):
    return " ".join(node.get_text(" ", strip=True).split())


def fields(soup):
    if "Yale College Programs of Study 2026–2027" not in plain(soup):
        raise ValueError("Check catalog edition")
    facts = []
    for i, item in enumerate(soup.select(".courseblock"), start=1):
        heading = item.select_one(".courseblocktitle strong")
        head = plain(heading).split(",", 1)[0].strip() if heading else ""
        if not HEADER.fullmatch(head) or not CODE.match(head.lstrip("* ")):
            head = None
        br = item.select("br")
        marker = (" ".join(br[-1].next_sibling.split()) if br and
                  isinstance(br[-1].next_sibling, str) else "")
        if not MARKER.fullmatch(marker):
            marker = None
        facts.append([i, head, marker])
    return facts


def write(path, value):
    with path.open("x", encoding="utf8") as stream:
        json.dump(value, stream, ensure_ascii=False, separators=(",", ":"))
        stream.write("\n")


def collect(folder, pause=1.0):
    """One public page at a time. Resume a same-day fetch in a new scratch folder."""
    import requests
    from bs4 import BeautifulSoup
    folder.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    client = requests.Session()
    response = client.get(urljoin(BASE, "/robots.txt"), timeout=20)
    response.raise_for_status()
    robots = RobotFileParser()
    robots.parse(response.text.splitlines())

    def read(url):
        if not all(robots.can_fetch(agent, url) for agent in ("*", "GPTBot")):
            raise ValueError("Catalog disallows access")
        time.sleep(max(pause, 1, robots.crawl_delay("*") or 0))
        r = client.get(url, timeout=28)
        r.raise_for_status()
        if r.url != url:
            raise ValueError("Unexpected redirect")
        return BeautifulSoup(r.content, "html.parser")

    pages = [SLUG.fullmatch(a["href"])[1] for a in read(BASE).select("a[href]")
             if SLUG.fullmatch(a["href"])]
    if len(set(pages)) != len(pages) or not pages:
        raise ValueError("Check subject directory")
    failed = []
    for slug in pages:
        path = folder / (slug + ".json")
        if path.is_file():
            if json.loads(path.read_text("utf8"))["retrieved"] != today:
                raise ValueError("Use a new folder for another date")
            continue
        try:
            rows = fields(read(BASE + slug + "/"))
            write(path, dict(retrieved=today, slug=slug, rows=rows))
        except (requests.RequestException, ValueError) as e:
            print(slug, str(e)[:112], flush=True)
            failed.append(slug)
            if len(failed) >= 4:
                break
    if failed:
        raise ValueError(f"Check pages {failed}")
    write(folder / "index.json", dict(retrieved=today, pages=pages, source=BASE))


def pack(folder, output):
    """Drop spring-only and undated headings. Count compound titles separately."""
    source = json.loads((folder / "index.json").read_text("utf8"))
    data = dict(term="2026-fall", source=BASE, retrieved=source["retrieved"], pages={})
    for slug in source["pages"]:
        entry = json.loads((folder / (slug + ".json")).read_text("utf8"))
        assert entry["slug"] == slug and entry["retrieved"] == data["retrieved"]
        excluded = Counter()
        rows = []
        for n, head, marker in entry["rows"]:
            if not head:
                excluded["no_valid_code"] += 1
            elif " and " in head:
                excluded["compound"] += 1
            elif TERM.match(head.lstrip("* "))[1] == "b":
                excluded["spring"] += 1
            else:
                rows.append([n, head, marker])
        data["pages"][slug] = dict(rows=rows, excluded=excluded)
    write(output, data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("new_directory", type=Path)
    cli.add_argument("--pack", type=Path)
    args = cli.parse_args()
    if args.pack:
        pack(args.new_directory, args.pack)
    else:
        collect(args.new_directory)
