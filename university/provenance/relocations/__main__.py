"""Check published room relocation aggregates or verify against three public HTML notices."""

import argparse
import json
from pathlib import Path

from .report import markdown
from .review import HERE, build, require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--html", type=Path, nargs=3, metavar=("DAVIS", "CMU_TUE", "CMU_WED"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.html:
        from .extract import verify
        verify({k: path.read_bytes() for k, path in
                zip(("davis_0623", "cmu_0911", "cmu_0912"), args.html, strict=True)})
    report = build()
    text = markdown(report)
    require((HERE / "README.md").read_text("utf8") == text, "Relocation report changed")
    if args.out:
        require(args.out.resolve() != HERE, "Preserve the release")
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "movements.json").write_text(json.dumps(report, indent=2) + "\n",
                                                  encoding="utf8", newline="\n")
        (args.out / "README.md").write_text(text, encoding="utf8", newline="\n")
    print(json.dumps(dict(verified_original_html=bool(args.html), pass_95=None, recovered=None,
                          moves_by_day={r["date"]: r["moves"] for r in report["rows"]})))


if __name__ == "__main__":
    main()
