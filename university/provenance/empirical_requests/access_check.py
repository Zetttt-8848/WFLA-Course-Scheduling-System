"""Check public institutional PDFs against fixed hashes and aggregate statistics."""

from __future__ import annotations

import argparse
from hashlib import sha256
from urllib.request import Request, urlopen

from .access import load, require
from .access_digit import check


def obtain(url, fingerprint):
    with urlopen(Request(url, headers={"User-Agent": "WFLA-public-research-metadata/1.0"}),
                 timeout=45) as r:
        raw = r.read(12_000_000)
    require(sha256(raw).hexdigest() == fingerprint, "Public PDF has changed. Review before use.")
    return raw


def verify(key, raw, x):
    require(sha256(raw).hexdigest() == x["sources"][key][1], "PDF digest mismatch")
    import pymupdf

    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        def page(i):
            return " ".join(doc[i - 1].get_text().split())

        if key == "survey":
            text = page(151)
            # The chart stores the four transfer labels, then the four freshman
            # labels for each category in turn, despite the interleaved bars.
            ticks = text.split("592 17.3 ")[1].split(" 0 10 20 30")[0].split()
            require(len(ticks) == 32 and "N=262, 3466" in text, "Chart layout changed")
            for j, label in ((3, "transfer"), (7, "freshman_admit")):
                expected = x["ucla"]["ge_item"][label][1]
                require(ticks[j::8] == [f"{v // 10}.{v % 10}" for v in expected],
                        "Wrong chart extraction")
            for table, (n, rows) in x["ucla"]["tables"].items():
                body = page(159 if table.startswith("6") else 160).split(f"Table {table}. ")[1]
                require(f"={n}" in body, "Different denominator")
                for count, pct in rows.values():
                    label = f" {count} {pct // 10}.{pct % 10}"
                    require(label in body, "Table changed")
                    body = body.split(label, 1)[1]
            return

        i = 7 if key == "training" else 13
        expected_width = 900 if key == "training" else 901
        images = [v for v in doc[i - 1].get_images() if v[2:4] == (expected_width, 375)]
        require(len(images) == 1, "Dashboard raster changed")
        results = check(pymupdf.Pixmap(doc, images[0][0]))
        primary = {"training": ("8", .669, .775, .844), "homework": ("8", .729, .777, .848)}
        others = {"training": ["8", "8", "overlap", "8"], "homework": ["overlap"]*3 + ["gap"]}
        print(key, "digit sensitivity", results)
        require(results[0] == primary[key] and [r[0] for r in results[1:]] == others[key],
                "Recheck the printed first digit")
        p = page(7 if key == "training" else 12)
        require("39% full" in p and "20 students on the waitlist" in p, "Math 32 text changed")
        if key == "training":
            require("unduplicated count" in page(15) and "given snapshot week" in page(15),
                    "Rejection grain changed")
            require("increased twice" in page(8), "Math 1B description changed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", required=True)
    parser.parse_args()
    data = load()
    for key, pair in data["sources"].items():
        verify(key, obtain(*pair), data)
        print(key, "verified." if key == "survey" else "verified. Dashboard cells require visual review.")
