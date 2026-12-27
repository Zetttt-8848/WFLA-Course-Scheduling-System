"""Build the two new static graphics, GitHub narrative and self-contained room explorer."""
from __future__ import annotations

import argparse
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re

from .story import article, race, river
from .verify import need, validate


HERE = Path(__file__).parent
PUBLIC = HERE.parents[2] / "showcase"
MARK = HERE.parents[1] / "web" / "static" / "mark.svg"
REPO = "https://github.com/Zetttt-8848/WFLA-Course-Scheduling-System"
REF = "codex/top40-undergrad-scheduling"
BLOB = REPO + "/blob/" + REF
DOWNLOAD = REPO + "/raw/refs/heads/" + REF + "/showcase/illinois.html"
EMBED = re.compile(r'<script type="application/json" id="records">([^<]+)</script>')


def encoded(value):
    return b64encode(value).decode("ascii")


def csp_hash(text):
    return "'sha256-" + encoded(sha256(text.encode("utf8")).digest()) + "'"


def literal(data):
    text = json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    return text.replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")


def html(data):
    raw = literal(data)
    svg = MARK.read_text("utf8").strip()
    css = (HERE / "rooms.css").read_text("utf8").strip()
    code = "\n\n".join((HERE / f).read_text("utf8").strip() for f in ["model.js","view.js"])
    template = (HERE / "page.html").read_text("utf8").strip()
    policy = ("default-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'; "
              "img-src data:; style-src 'unsafe-inline'; script-src " +
              csp_hash(raw) + " " + csp_hash("\n" + code + "\n"))
    items = dict(SECURITY=policy, MARK="data:image/svg+xml;base64,"+encoded(svg.encode("utf8")),
                 STYLES=css, SCRIPT=code, RECORDS=raw, GITHUB=BLOB)
    pattern = r"@@([A-Z_]+)@@"
    need(set(re.findall(pattern,template)) == set(items),"Unexpected HTML template fields")
    need("</script" not in code.lower() and "</style" not in css.lower(), "Unsafe inline source")
    result = re.sub(pattern,lambda m:items[m.group(1)],template)+"\n"
    need("<script>\n" + code + "\n</script>" in result, "CSP mismatch")
    return result


def files(data):
    return {"illinois.html":html(data), "illinois-flow.svg":river(data),
            "illinois-time.svg":race(data),"illinois.md":article(data,DOWNLOAD)}


def cached(file):
    text = file.read_text("utf8")
    records = EMBED.findall(text)
    need(len(records) == 1, "Unexpected document structure")
    data = json.loads(records[0])
    validate(data)
    return data


def check(folder, outputs):
    for key,value in outputs.items():
        need(value == (folder/key).read_text("utf8"), "Stale document " + key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=PUBLIC)
    parser.add_argument("--check", action="store_true", help="Compare with a fresh raw-data reconstruction")
    parser.add_argument("--presentation-only",action="store_true",
                        help="Reuse embedded evidence during visual editing")
    args = parser.parse_args()
    if args.presentation_only:
        data = cached(args.out / "illinois.html")
    else:
        from .dataset import build
        data = build()
    outputs = files(data)
    if not args.check:
        args.out.mkdir(exist_ok=True,parents=True)
        for name,value in outputs.items():
            (args.out / name).write_text(value,encoding="utf8",newline="\n")
    check(args.out,outputs)
    for name,value in outputs.items():
        raw = value.encode("utf8")
        print(name,len(raw),sha256(raw).hexdigest())
    print("Embedded records",sha256(literal(data).encode()).hexdigest())


if __name__ == "__main__":
    main()
