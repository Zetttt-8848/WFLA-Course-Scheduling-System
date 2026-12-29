"""Travel follow-up CLI. A release uses run, collect, verify and export, in that order."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from ...campus.runner import read, save
from .archive import RELEASE, generate, replay


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run", "collect", "verify", "export"])
    parser.add_argument("--archive", type=Path, default=RELEASE)
    parser.add_argument("--folder", type=Path)
    args = parser.parse_args()
    if args.action != "verify" and not args.folder:
        parser.error("Specify a checkpoint or export directory")
    if args.action == "export":
        from .report import export
        return export(read(args.archive), args.folder)
    if args.action == "verify":
        data = read(args.archive)
        rows = [row for _, _, row, _ in replay(data)]
    else:
        data = generate(args.folder, args.action == "run")
        rows = data["payload"]["rows"]
        if args.action == "collect":
            save(args.archive, data)
    print(data["hash"], len(rows), Counter(r["result"]["state"] for r in rows))


if __name__ == "__main__":
    main()
