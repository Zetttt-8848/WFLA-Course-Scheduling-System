"""python -m benchmarks.udine --fetch --out output/udine"""

import argparse
import json
import sys
from pathlib import Path

from .experiment import load_inputs, run
from .sources import CACHE, fetch


def main():
    parser = argparse.ArgumentParser(
        description="Verify pinned ITC files and replay the fixed Udine experiment."
    )
    parser.add_argument("--cache", type=Path, default=CACHE, help="Local external-data directory")
    parser.add_argument(
        "--fetch", action="store_true", help="Acquire missing files from pinned sources"
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--check", action="store_true", help="Only check input feasibility and published scores"
    )
    mode.add_argument(
        "--replay",
        type=Path,
        metavar="RESULTS_JSON",
        help="Check an archived run against the external data, without solving",
    )
    mode.add_argument(
        "--out", type=Path, help="Run all 144 cases and write to a new output directory"
    )
    args = parser.parse_args()
    try:
        if args.out and args.out.exists():
            parser.error("Output directory already exists")
        if args.fetch:
            fetch(args.cache)
        if args.check:
            print(json.dumps(load_inputs(args.cache)[0], indent=2))
            return
        if args.replay:
            from .replay import replay

            study = json.loads(args.replay.read_text(encoding="utf-8"))
            print(json.dumps(replay(args.cache, study), indent=2))
            return

        def progress(case):
            print(
                case["case"],
                case["direct"]["status"],
                case["full"]["status"],
                file=sys.stderr,
                flush=True,
            )

        study = run(args.cache, progress)
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / "results.json").write_text(
            json.dumps(study, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        from .summarize import export

        export(study, args.out)
    except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
