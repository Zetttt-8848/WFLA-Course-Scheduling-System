"""Add registrations without releasing an awarded seat. Keep all inputs local."""
import argparse
import json
from pathlib import Path

from ..campus.runner import read
from .package import verify, write


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("demo", "extend", "verify"):
        p = commands.add_parser(name)
        p.add_argument("--folder", required=True, help="private run directory, fresh unless verifying")
        if name != "demo":
            p.add_argument("--input", required=name == "extend", help="original campus-1 JSON")
            p.add_argument("--prior", required=name == "extend", help="original issued plan JSON")
        if name != "verify":
            p.add_argument("--seconds", type=float, default=20)
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            report = verify(args.folder, original=args.input, issued=args.prior)
        else:
            if args.command == "demo":
                from .example import example
                doc, prior = example()
            else:
                doc, prior = read(args.input), read(args.prior)
            report = write(args.folder, doc, prior, seconds=args.seconds)
        fields = ("evidence_type", "before", "after", "first_service", "new_complete",
                  "newly_unserved", "hard_violations", "pass_95")
        receipt = read(Path(args.folder) / "receipt.json")
        print(json.dumps({**{k: report[k] for k in fields}, "status": receipt["status"],
                          "in_budget": receipt["in_budget"], "replayed": True},
                         ensure_ascii=False, allow_nan=False, indent=2))
    except FileExistsError:
        parser.error("Choose a fresh local folder. Existing files will not be overwritten.")
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError) as exc:
        parser.error(f"Local verification failed ({type(exc).__name__}). Check input, receipt and assignments.")


if __name__ == "__main__":
    main()
