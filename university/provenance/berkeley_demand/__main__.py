"""Validate the saved aggregates or replay the 2025 Senate PDF in memory."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from time import sleep
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

from .extract import URL, alternate, extract, require
from .metrics import HERE, load, summarize, verify
from .report import markdown


def fetch():
    """One allowlisted public file, no cookies, forms, redirects or persisted original."""
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, *args):
            raise ValueError("Redirect refused")

    name = "WFLA-Course-Evidence/1.0"
    client = build_opener(NoRedirect())

    def read(url, size):
        with client.open(Request(url, headers={"User-Agent": name}), timeout=90) as response:
            require(response.status == 200 and response.geturl() == url, "Unsupported response")
            body = response.read(size + 1)
            require(0 < len(body) <= size, "Response size")
            return body

    policy = RobotFileParser()
    rules = read("https://academic-senate.berkeley.edu/robots.txt", 262144)
    policy.parse(rules.decode("utf8").splitlines())
    require(policy.can_fetch(name, URL), "Access not allowed by robots policy")
    sleep(max(1.2, policy.crawl_delay(name) or 0))
    return read(URL, 2 * 1024 * 1024)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--pdf", type=Path, help="Local copy of the 22-page public memo")
    source.add_argument("--fetch", action="store_true", help="Check access and fetch the public memo once")
    parser.add_argument("--parser", choices=("pymupdf", "pdfplumber", "both"), default="pymupdf")
    parser.add_argument("--out", type=Path, help="Write aggregate-only JSON and Markdown")
    args = parser.parse_args()
    report = load()
    if args.pdf or args.fetch:
        body = args.pdf.read_bytes() if args.pdf else fetch()
        rows = alternate(body) if args.parser == "pdfplumber" else extract(body)
        if args.parser == "both":
            require(rows == alternate(body), "Independent parser mismatch")
        replay = summarize(rows)
        verify(replay)
        require(replay == report, "PDF replay differs from published aggregates")
    else:
        require(args.parser == "pymupdf", "A parser comparison needs a PDF")
    text = markdown(report)
    require((HERE / "README.md").read_text("utf8") == text, "Stale summary")
    if args.out:
        require(args.out.resolve() != HERE.resolve(), "Preserve the reviewed release")
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "derived.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(text, encoding="utf8", newline="\n")
    print(json.dumps(dict(mode=args.parser if args.pdf or args.fetch else "aggregate_only",
                          terms={r["term"]: r["appendix"]["course_terms"] for r in report["term_reviews"]},
                          contents=report["extraction"]["field_digest"], pass_95=None)))


if __name__ == "__main__":
    main()
