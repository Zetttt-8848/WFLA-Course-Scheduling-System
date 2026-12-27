"""Read the pinned public PDFs in memory. Never store pages or identities."""

from hashlib import sha256
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from ..atlanta_honors.fetch import AGENT, download
from .matrix import HERE, digest, extract, load, read, reconstruct, require

SYLLABI = "0d7a1cfb32c72d01718a5ec2a051d5c3ffd5f8bc96ce12ac599182d2868329d1"


def documents():
    d = read(HERE / "syllabi.json")
    require(digest(d) == SYLLABI, "Syllabus claims changed")
    return d


def _pdf(uri, file_hash, policies):
    host = urlsplit(uri).hostname
    require(host in {"registrar.gatech.edu", "syllabus.gatech.edu"} and uri.startswith(f"https://{host}/")
            and uri.endswith(".pdf"), "Unexpected document source")
    if host not in policies:
        robots = RobotFileParser()
        robots.parse(download(f"https://{host}/robots.txt", 6, "text/plain").decode("utf8").splitlines())
        policies[host] = robots
    rules = policies[host]
    require(rules.can_fetch(AGENT, uri), "Review source terms")
    delay = max(6, (rules.crawl_delay(AGENT) or 0) + 1)
    rate = rules.request_rate(AGENT)
    if rate:
        delay = max(delay, rate.seconds + 1)
    raw = download(uri, delay, "application/pdf")
    require(raw.startswith(b"%PDF-") and sha256(raw).hexdigest() == file_hash, "PDF changed. Retain old sources.")
    import pymupdf

    doc = pymupdf.open(stream=raw, filetype="pdf")
    require(not doc.needs_pass, "Public document no longer available")
    return doc


def replay():
    d = load()
    policies = {}
    for edition, info in d["source_versions"].items():
        with _pdf(info["url"], info["file_sha256"], policies) as doc:
            require(len(doc) == 1, "Matrix layout changed")
            spans = [(s["bbox"][0], s["bbox"][1], s["color"], s["text"].strip())
                     for b in doc[0].get_text("dict")["blocks"] if "lines" in b
                     for line in b["lines"] for s in line["spans"] if s["text"].strip()]
            result = extract(spans, edition)
            require(result == reconstruct(d, edition), "Review revised matrix entries")
            print(edition, len(result["regular"]), flush=True)
    for course, claim in documents()["documents"].items():
        info = claim["source"]
        with _pdf(info["url"], info["file_sha256"], policies) as doc:
            require(len(doc) == info["pages"], "Syllabus length changed")
            first = " ".join(doc[0].get_text("text").split()).lower()
            require(course in first and "fall 2026" in first, "Check course and term")
            notes = " ".join(doc[p - 1].get_text("text") for p in claim["pages"][1:]).lower()
            notes = " ".join(notes.split())
            require("exam" in notes or "midterm" in notes, "Check assessment page")
            if claim["assessment_minutes"] is not None:
                require(str(claim["assessment_minutes"]) in notes, "Check assessment duration")
            for day in claim["dates"] or []:
                month, dd = day.split("-")[1:]
                label = {"09": "september", "10": "october", "11": "november"}[month]
                require(label + " " + str(int(dd)) in notes, "Check syllabus dates")
            print(course, "verified source bytes and page markers", flush=True)


if __name__ == "__main__":
    replay()
