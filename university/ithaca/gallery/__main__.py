"""Create a single-file browser explorer and the illustrated article rendered directly by GitHub."""
from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

from .data import build, ensure, verify
from .story import article, movement, limits_chart

HERE = Path(__file__).parent
ROOT = HERE.parents[2]
PUBLIC = ROOT/"showcase"
PROJECT = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System"
BRANCH = "codex/top40-undergrad-scheduling"
RELEASE = PROJECT+"/raw/refs/heads/"+BRANCH+"/showcase/ithaca.html"
URL = PROJECT+"/blob/"+BRANCH
EMBED = re.compile(r'<script type="application/json" id="data">([^<]+)</script>')


def b64(raw):
    return b64encode(raw).decode("ascii")


def hashed(text):
    return "'sha256-"+b64(sha256(text.encode()).digest())+"'"


def render(data):
    verify(data)
    serialized = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    safe = serialized.replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
    mark = (ROOT/"university"/"web"/"static"/"mark.svg").read_text("utf8").strip()
    template = (HERE/"page.html").read_text("utf8").strip()
    css = (HERE/"paper.css").read_text("utf8").strip()
    code = (HERE/"view.js").read_text("utf8").strip()
    ensure("</script" not in code.lower() and "</style" not in css.lower(),"Unexpected inline element")
    policy = ("default-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'; "
              "img-src data:; style-src 'unsafe-inline'; script-src "+hashed(safe)+" "+hashed("\n"+code+"\n"))
    values = dict(CSP=policy,MARK="data:image/svg+xml;base64,"+b64(mark.encode()),URL=URL,
                  DATA=safe,JS=code,CSS=css)
    expr=r"@@([A-Z_]+)@@"
    ensure(set(re.findall(expr,template)) == values.keys(),"Template keys differ")
    return re.sub(expr,lambda x:values[x.group(1)],template)+"\n"


def files(data):
    return {"ithaca.html":render(data),"ithaca.md":article(data,RELEASE),
            "ithaca-flow.svg":movement(data),"ithaca-slots.svg":limits_chart(data)}


def read_public(out=PUBLIC):
    body = (out/"ithaca.html").read_text("utf8")
    blob,= EMBED.findall(body)
    study=json.loads(blob)
    verify(study)
    return study


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true",help="Check all four files against the two studies")
    cli.add_argument("--out",type=Path,default=PUBLIC)
    cli.add_argument("--layout",action="store_true",help="Use existing embedded aggregates during styling")
    args=cli.parse_args()
    study = read_public(args.out) if args.layout else build()
    prepared=files(study)
    if not args.check:
        args.out.mkdir(parents=True,exist_ok=True)
        for p,value in prepared.items():
            (args.out/p).write_text(value,encoding="utf8",newline="\n")
    for p,value in prepared.items():
        a=(args.out/p).read_text("utf8")
        ensure(a==value, "Page needs rebuilding "+p)
        print(p,len(a.encode()),sha256(a.encode()).hexdigest())
    ensure(study==read_public(args.out),"Embedded comparison is stale")
    print("Record set",verify(study))


if __name__=="__main__":
    main()
