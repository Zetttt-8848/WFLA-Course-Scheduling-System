"""Validate the frozen evidence or reconstruct the published tables in a private cache."""
from __future__ import annotations

import argparse
from .collect import HISTORY, ROOT, ancillary, check, composition, history, pdf_tables, read, SETTINGS
from .tables import render
from .review import verification
from ...campus.runner import save
from pathlib import Path


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--cache",type=Path,help="Local directory for the 21 original tables and optional PDFs")
    cli.add_argument("--online",action="store_true",help="Download missing files to that cache")
    cli.add_argument("--extra",action="store_true",help="Also check the annual census series")
    cli.add_argument("--iso",action="store_true",help="Also check the separate ISO composition matrix")
    cli.add_argument("--pdf",action="store_true",help="Check historical fact sheets and the author manuscript")
    cli.add_argument("--out",type=Path,help="Create a new directory with the tables and narrative")
    cli.add_argument("--capture",action="store_true",help="Write a separate snapshot for review before comparison")
    args=cli.parse_args()
    if any([args.online,args.extra,args.iso,args.pdf,args.capture]) and not args.cache:
        cli.error("Select a source folder using --cache")
    if args.capture and not args.out:
        cli.error("Capture requires a new output directory")
    rows = history(args.cache,online=args.online) if args.cache else read(HISTORY)
    result=verification(rows)
    if args.extra:
        ancillary(args.cache,online=args.online)
    if args.iso:
        composition(args.cache,online=args.online)
    if args.pdf:
        pdf_tables(args.cache,online=args.online)
    text=render(rows)
    if not args.capture:
        check(read(HISTORY)==rows,"Registrar evidence changed")
        check((ROOT/"README.md").read_text("utf8")==text,"Different analytical table")
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        save(args.out/"observed.json",rows)
        (args.out/"README.md").write_text(text,encoding="utf8",newline="\n")
    print(SETTINGS["school_id"],len(rows),"historical terms",len(result["faculty"]),
          "staff observations",result["extra"])


if __name__ == "__main__":
    main()
