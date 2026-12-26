"""Collect only selected undergraduate pages, or project a local research cache."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import sleep

from ...model import packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from ..westwood import source
from ..westwood.proof import retry, seal
from . import course, targets

PARTS = (8, 9, 10)


def files(folder):
    return [folder / "selection.json", *sorted(folder.glob("courses-*.jsonl"))]


def read(folder):
    index = read_json(folder / "selection.json")
    pages = (p for f in files(folder)[1:] for p in read_rows(f))
    for ref, row in zip(index["selected"], pages, strict=True):
        require(ref["slug"] == targets.slug(ref["code"]) and ref["code"] == row["code"] and
                row["url"] == source.PREFIX + ref["slug"], "wrong course label or URL")
        yield row


def save(folder, index, records):
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "selection.json", index)
    rows, size, part = [], 0, 1
    for item, ref in zip(records, index["selected"], strict=True):
        require(item["code"] == ref["code"], "course code mismatch")
        width = len(packed(item).encode("utf-8")) + 1
        require(width <= 390000, "large course page")
        if size + width > 390000:
            write_rows(folder / f"courses-{part:02d}.jsonl", rows)
            rows, size, part = [], 0, part + 1
        rows.append(item)
        size += width
    if rows:
        write_rows(folder / f"courses-{part:02d}.jsonl", rows)


def local_replay(folder, local):
    root = (local / "links.xml").read_bytes()
    maps = [(n, (local / f"menu-{n}.xml").read_bytes()) for n in PARTS]
    index = targets.selection(root, maps, source.REVIEW)
    save(folder, index, (course.project(read_json(local / "courses" / f"{r['slug']}.json"))
                         for r in index["selected"]))


def public_replay(folder):
    root = retry(source.get, source.MAP)
    maps = []
    for n in PARTS:
        sleep(1.5)
        maps.append((n, retry(source.get, source.map_part(root, n))))
    index = targets.selection(root, maps, source.date())

    def pages():
        for r in index["selected"]:
            sleep(1.5)
            yield retry(course.fetch, source.PREFIX + r["slug"])

    save(folder, index, pages())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    choice = cli.add_mutually_exclusive_group(required=True)
    choice.add_argument("--fetch", action="store_true")
    choice.add_argument("--from-local", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    require(not args.out.exists(), "use a new output folder")
    if args.fetch:
        public_replay(args.out)
    else:
        local_replay(args.out, args.from_local)
    print(packed({p.name: seal(p) for p in files(args.out)}))
