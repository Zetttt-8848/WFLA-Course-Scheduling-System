"""Run, collect or replay the registered ECON v3b sensitivity grid."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from ...campus.runner import read, save
from .archive import RELEASE, execute, replay


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("run", "collect", "verify", "export"))
    p.add_argument("--folder", type=Path)
    p.add_argument("--archive", type=Path, default=RELEASE)
    args = p.parse_args()
    if args.action != "verify" and args.folder is None:
        p.error("Specify a checkpoint or export folder")
    if args.action == "export":
        from .report import export
        export(read(args.archive), args.folder)
        return
    if args.action == "verify":
        archive = read(args.archive)
        rows = [row for row, _ in replay(archive)]
    else:
        archive = execute(args.folder, args.action == "run")
        rows = archive["payload"]["rows"]
        if args.action == "collect":
            save(args.archive, archive)
    print(archive["hash"], len(rows), Counter(r["attempt"]["log"]["status"] for r in rows))


if __name__ == "__main__":
    main()
