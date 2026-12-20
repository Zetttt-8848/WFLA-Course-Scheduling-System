"""USC Fall 2026 registrar sessions. No default session assignment for any section."""
import argparse
from collections import Counter
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.robotparser import RobotFileParser

DATA = Path(__file__).with_name("usc-sessions.json")
INDEX = "https://arr.usc.edu/schedule-of-classes/"
URL = "https://arr.usc.edu/wp-content/uploads/schedule-of-classes-session-codes_fall.pdf"
FIELDS = ("first", "register_by", "withdraw_unmarked", "drop_with_w",
          "break_first", "break_last", "last", "finals_first", "finals_last")
REFERENCES = {"001": "General UPC", "046": "General HSC", "014": "Viterbi DEN", "034": "Viterbi DEN",
              "048": "Viterbi graduate programs", "278": "Viterbi"}


def sessions():
    data = json.loads(DATA.read_text("utf8"))
    if data["source"] != URL or data["edition"] != "20263":
        raise ValueError("Review session edition")
    seen = set()
    for r in data["rows"]:
        if not re.fullmatch(r"[0-9]{3}", r["session"]) or r["session"] in seen:
            raise ValueError("Review session identity")
        seen.add(r["session"])
        for field in FIELDS:
            if r[field]:
                date.fromisoformat(r[field])
        if r["first"] > r["last"] or r["finals_first"] > r["finals_last"]:
            raise ValueError("Check source date order")
        yield dict(r, school_id="usc.edu", term="2026-fall", source=URL, retrieved=data["retrieved"],
                   as_of=data["as_of"], section_mapping=None)


def _rows(pdf):
    for p in pdf:
        text = p.get_text()
        if not re.search(r"SESS\s*20263", text) or "Updated 9/16/26" not in text:
            raise ValueError("Check session edition")
        words = p.get_text("words")
        for x, y, _, _, token, *_ in words:
            if not (70 <= x < 88 and re.fullmatch(r"\d{3}", token)):
                continue
            def col(left, right, *, optional=False):
                result = [s for a, b, _, _, s, *_ in words if left <= a < right and abs(b-y) < 1.8]
                if not result and optional:
                    return None
                value, = result
                return value
            row = dict(session=token, page=p.number + 1, scope=REFERENCES.get(token), weeks=int(col(300, 330)))
            edges = [340, 391, 460, 550, 610, 680, 750, 809, 860, 934]
            for field, low, high in zip(FIELDS, edges, edges[1:]):
                v = col(low, high, optional=field.startswith("break_"))
                row[field] = datetime.strptime(v, "%m/%d/%Y").date().isoformat() if v else None
            yield row


def capture():
    import pymupdf
    import requests
    robot = RobotFileParser()
    resp = requests.get("https://arr.usc.edu/robots.txt", timeout=20)
    if resp.status_code != 404:
        resp.raise_for_status()
    robot.parse(resp.text.splitlines() if resp.ok else [])
    if not all(robot.can_fetch(who, URL) for who in ("*", "GPTBot")):
        raise ValueError("Check site policy")
    doc = requests.get(URL, timeout=25)
    doc.raise_for_status()
    with pymupdf.open(stream=doc.content, filetype="pdf") as pdf:
        rows = list(_rows(pdf))
    return dict(index=INDEX, source=URL, retrieved=date.today().isoformat(), as_of="2026-09-16",
                edition="20263", pdf_sha256=sha256(doc.content).hexdigest(), rows=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--capture", type=Path)
    target = cli.parse_args().capture
    if target:
        result = capture()
        with target.open("x", encoding="utf8") as out:
            json.dump(result, out, indent=2)
            out.write("\n")
    else:
        values = list(sessions())
        print(json.dumps(dict(count=len(values), published_lengths=Counter(r["weeks"] for r in values),
                              distinct_ranges=len({(r["first"], r["last"]) for r in values}))))
