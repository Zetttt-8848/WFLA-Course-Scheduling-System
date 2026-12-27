"""Check the grouped release or reproject the local historical observation."""

import argparse
import json
from pathlib import Path

from ..registry import _decoded
from .project import project, require
from .report import markdown
from .review import HERE, build, load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="Exact historical local observation")
    parser.add_argument("--out", type=Path, help="Output folder for the grouped result")
    args = parser.parse_args()
    obs = load()
    if args.snapshot:
        require(project(_decoded(args.snapshot)) == obs, "Local reduction differs")
    r = build(obs)
    summary = markdown(r)
    require((HERE / "README.md").read_text("utf8") == summary, "Summary changed")
    if args.out:
        require(args.out.resolve() != HERE, "Preserve the release")
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "summary.json").write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n",
                                               encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(summary, encoding="utf8", newline="\n")
    print(json.dumps(dict(verified_historical_observation=bool(args.snapshot),
                          lecture=r["lecture_ceiling"], conditional=r["mixed_ceiling"],
                          holdout_eligible=False, pass_95=None, aggregate_digest=r["aggregate_digest"])))


if __name__ == "__main__":
    main()
