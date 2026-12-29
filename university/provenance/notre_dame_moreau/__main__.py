"""Verify a frozen public snapshot or check a date against eligible section clocks."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .report import compare, publication, write
from .review import load
from .routing import screen_route


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,help="Recreate the checked public tables in a new folder")
    cli.add_argument("--admission",choices=("first_year_degree","degree_seeking_transfer",
                                            "formal_cooperative_transfer",
                                            "holy_cross_gateway_first_year","unresolved"))
    cli.add_argument("--tag",choices=("01","02","03","04","05"))
    cli.add_argument("--busy",action="append",nargs=3,metavar=("DATE","FROM","TO"))
    cli.add_argument("--buffer",type=int,default=0,help="Symmetric travel sensitivity in minutes")
    opts=cli.parse_args()
    if (opts.tag or opts.busy or opts.buffer) and not opts.admission:
        cli.error("A clock check needs --admission")
    published=publication()
    compare(published)
    if opts.out:
        write(published,opts.out)
    if opts.admission:
        status=screen_route(load(),opts.admission,tag=opts.tag,commitments=opts.busy or [],
                            gap_minutes=opts.buffer)
    else:
        status=json.loads(published["checks.json"])["validation"]
    print(json.dumps(status,ensure_ascii=True,sort_keys=True))


if __name__=="__main__":
    main()
