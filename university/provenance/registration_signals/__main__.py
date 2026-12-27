"""Check the source review and optionally export a linked summary and JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .report import markdown
from .review import HERE, build


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Export the report outside this package")
    args = parser.parse_args()
    result = build()
    summary = markdown(result)
    if (HERE / "README.md").read_text("utf8") != summary:
        raise ValueError("Registration review is stale")
    if args.out:
        if args.out.resolve() == HERE:
            raise ValueError("Select another directory to keep the release intact")
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "registration_signals.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(summary, encoding="utf8", newline="\n")
    print(json.dumps(dict(schools=len(result["rows"]), outcomes=result["outcome_sources"],
                          methods=result["methods"], overlap=result["atlas_overlap"],
                          source_digest=result["source_digest"], pass_95=None)))


if __name__ == "__main__":
    main()
