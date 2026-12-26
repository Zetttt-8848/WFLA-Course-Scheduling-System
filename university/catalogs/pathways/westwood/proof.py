"""Rebuild and verify the public degree snapshot from the registered set of site-map URLs."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import sleep
from urllib.error import HTTPError, URLError

from ...model import digest, packed, read_json, read_rows, write_json, write_rows
from ...verify import require
from . import source, tree


def seal(path):
    return digest(path.read_bytes().replace(b"\r\n", b"\n"))


def files(folder):
    return [folder / "index.json", *sorted(folder.glob("degrees-*.jsonl"))]


def programs(folder):
    menu = read_json(folder / "index.json")
    rows = (r for f in files(folder)[1:] for r in read_rows(f))
    for ref, row in zip(menu["selected"], rows, strict=True):
        require(row["slug"] == ref["slug"] and row["url"] == source.MAJORS + ref["slug"], "index mismatch")
        yield row


def save(folder, menu, records):
    folder.mkdir(parents=True, exist_ok=False)
    write_json(folder / "index.json", menu)
    count, buffer, number = 0, [], 0
    for row, item in zip(records, menu["selected"], strict=True):
        require(item["slug"] == row["slug"], "wrong page")
        size = len(packed(row).encode("utf8")) + 1
        require(size <= 410000, "unusually large degree structure")
        if count + size > 410000:
            number += 1
            write_rows(folder / f"degrees-{number:02}.jsonl", buffer)
            count, buffer = 0, []
        buffer.append(row)
        count += size
    if buffer:
        write_rows(folder / f"degrees-{number+1:02}.jsonl", buffer)


def retry(function, url):
    for attempt in range(2):
        try:
            return function(url)
        except HTTPError as e:
            if e.code not in (500, 502, 503, 504) or attempt:
                raise
        except (URLError, TimeoutError):
            if attempt:
                raise
        sleep(3)


def public_replay(folder):
    root = retry(source.get, source.MAP)
    selected = source.menu(root, retry(source.get, source.map_part(root, 10)), source.date())

    def read_programs():
        for item in selected["selected"]:
            sleep(1.25)
            yield tree.project(retry(source.page, source.MAJORS + item["slug"]))

    save(folder, selected, read_programs())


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
        local = args.from_local
        index = source.menu((local / "links.xml").read_bytes(), (local / "menu-10.xml").read_bytes())
        save(args.out, index, (tree.project(read_json(local / f"{item['slug']}.json")) for item in index["selected"]))
    print(packed({p.name: seal(p) for p in files(args.out)}))
