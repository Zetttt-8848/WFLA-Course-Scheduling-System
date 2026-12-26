"""Re-project lawfully held, line-numbered LSA pages. No acquisition of school accounts or student data."""
from collections import defaultdict
import re

from . import parse, index
from ..illinois.proof import load, save, seals
from ...model import digest
from ...verify import require


def join(parts):
    lines = {}
    windows = []
    for part in sorted(parts, key=lambda v: v["profile"]):
        observed = 0
        for n, raw in part["scope"]:
            s = parse.line_text(raw)
            if s is None or n < 125:
                continue
            require(type(n) is int and (n not in lines or s == lines[n]), "different text in overlapping views")
            lines[n] = s
            observed += 1
        require(observed, "empty LSA extract")
        windows.append(part["profile"])
    return sorted(lines.items()), windows


def chosen(groups):
    menu = index.entries()
    majors = {k for k, row in menu.items() if row["role"] == "M"}
    subs = set(menu) - majors
    seen = set()
    for u, parts in sorted(groups.items()):
        k = index.key(parts[0]["title"])
        if k not in majors:
            continue
        require(k not in seen, "duplicate LSA title")
        seen.add(k)
        require(u.startswith(index.ROOT + "/") and all(
            t["url"] == u and t["title"] == parts[0]["title"] and t["total"] == parts[0]["total"]
            for t in parts), "mixed LSA versions")
        lines, windows = join(parts)
        drafts = parse.project(lines, k, subs)
        require(drafts and drafts[0]["key"] == k, "page scope")
        yield {"url": u, "key": k, "title": parts[0]["title"], "windows": windows, "total": parts[0]["total"],
               "versions": drafts}


def rebuild(root):
    groups = defaultdict(list)
    for f in sorted(root.glob("*/*.txt")):
        raw = f.read_text(encoding="utf8").splitlines()
        title, sep, url = raw[0].partition(" | U-M LSA U-M College of LSA (")
        u = url.removesuffix(")")
        total = re.search(r"Total lines: (\d+)", raw[1])
        require(sep and total and u.startswith(index.ROOT + "/") and f.stem == digest(u.encode()), "LSA input")
        rows = []
        for line in raw[2:]:
            m = re.match(r"^L(\d+): *(.*)$", line)
            if m:
                rows.append([int(m[1]), m[2]])
        groups[u].append({"profile": int(f.parent.name), "url": u, "title": title, "scope": rows,
                          "total": int(total[1])})
    yield from chosen(groups)
