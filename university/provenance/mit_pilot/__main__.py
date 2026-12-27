"""Recompute partial-identification bounds from the historical MIT pilot."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .bounds import HERE, build
from .report import markdown


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--html", nargs=2, type=Path, metavar=("FACULTY", "NEWS"))
    source.add_argument("--fetch", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.html or args.fetch:
        from .extract import fetch, verify
        verify(fetch() if args.fetch else dict(zip(("faculty", "news"), (p.read_bytes() for p in args.html))))
    result = build()
    text = markdown(result)
    if (HERE / "README.md").read_text("utf8") != text:
        raise ValueError("MIT pilot summary changed")
    if args.out:
        if args.out.resolve() == HERE:
            raise ValueError("Keep the release intact")
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "README.md").write_text(text, encoding="utf8", newline="\n")
        (args.out / "bounds.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf8", newline="\n")
    print(json.dumps(dict(verified_original_html=bool(args.fetch or args.html),
                          tool_users=result["distinct_pilot_users"], pass_95=None,
                          waiting_people_observed=result["waitlisted_people_observed"],
                          rounded_offer_overlap_basis_points=result["nearest_envelope"]["multiple_with_offer"])))


if __name__ == "__main__":
    main()
