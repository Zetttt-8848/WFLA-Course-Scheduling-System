"""Recheck or regenerate the Ann Arbor Winter 2027 study."""
import argparse
from pathlib import Path
import json

from . import report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    if args.out is not None:
        data = report.files()
        args.out.mkdir(exist_ok=True,parents=True)
        for name,text in data.items():
            (args.out/name).write_text(text,encoding="utf-8",newline="\n")
    else:
        print(json.dumps(report.verify(),indent=2,sort_keys=True))


if __name__ == "__main__":
    main()
