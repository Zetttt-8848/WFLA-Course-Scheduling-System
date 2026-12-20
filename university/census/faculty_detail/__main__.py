"""Check local tables or re-extract only the specified official public aggregates."""
import argparse
import json
from . import inspect, schools


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("check", "replay"))
    p.add_argument("school_id", nargs="?", choices=schools())
    args = p.parse_args()
    for key in ([args.school_id] if args.school_id else schools()):
        print(json.dumps(inspect(key, replay=args.mode == "replay"), ensure_ascii=True))


if __name__ == "__main__":
    main()
