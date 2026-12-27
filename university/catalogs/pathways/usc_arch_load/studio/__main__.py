"""Check local inputs and every derived report, with optional public replay and export."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ....verify import require
from . import evidence, report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--online", action="store_true", help="read the two public degree examples once")
    cli.add_argument("--out", type=Path, help="copy checked outputs into a new directory")
    args = cli.parse_args()
    files = report.files()
    for key,value in files.items():
        require((evidence.ROOT / key).read_text(encoding="utf-8") == value, key + " differs")
    if args.online:
        require(evidence.online() == evidence.verify(), "new school pages or course array")
        print("Both degree objects, course arrays and line observations match")
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        for key,value in files.items():
            with (args.out/key).open("x",encoding="utf-8",newline="") as f:
                f.write(value)
    study = json.loads(files["review.json"])
    print(study["status_counts"],study["common_order_observations"])


if __name__ == "__main__":
    main()
