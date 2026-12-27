"""Check the historical context and optionally write a grouped reference report."""

import argparse
import json
from pathlib import Path

from .report import markdown
from .review import HERE, build, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = build()
    text = markdown(report)
    require((HERE / "README.md").read_text("utf8") == text, "Source index is stale")
    if args.out:
        require(args.out.resolve() != HERE, "Preserve the reviewed source files")
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "events.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(text, encoding="utf8", newline="\n")
    print(json.dumps(dict(screened=len(report["matrix"]), contexts=len(report["cases"]),
                          campuses=report["selected_campuses"], sources=report["selected_urls"],
                          measures=report["measurements"], pass_95=None, recovered=None)))


if __name__ == "__main__":
    main()
