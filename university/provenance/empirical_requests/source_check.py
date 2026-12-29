"""Optional checks of public article, registry metadata and public source-code inventory."""

from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import Request, urlopen

from .berkeley import load, require


def _get(url):
    request = Request(url, headers={"User-Agent": "WFLA-public-research-metadata/1.0"})
    with urlopen(request, timeout=35) as stream:
        return stream.read(4_000_000)


def _y(v):
    return round(v * 1_000_000)


def verify_article(raw, data):
    require(sha256(raw).hexdigest() == data["sources"]["pdf_sha256"], "The publication changed")
    import pymupdf

    chart, design = data["figure"], data["design"]
    doc = pymupdf.open(stream=raw, filetype="pdf")
    pages = {i: " ".join(doc[i-1].get_text().split()) for i in (5, 6, 8, 9, 11, 12)}
    require(f"N = {design['participants']} undergraduate students" in pages[5], "Sample text changed")
    for attr, marker in [
        ("university_pairs", "university-wide requirements (N = {})"),
        ("college_pairs", "college-specific requirements (N = {})"),
        ("courses_with_predictions", "N = {} unique courses"),
    ]:
        require(marker.format(design[attr]) in pages[6], "Design changed")
    require(f"N = {design['table1_ratings']} rated course pairs" in pages[9]
            and f"N = {design['table3_ratings']} rated course pairs" in pages[11],
            "Different table counts")
    for row in data["table1"].values():
        require(f"{row[0]} {row[1]}–{row[2]}" in pages[9], "Different workload comparison")
    for chi, p in data["table2"].values():
        require(f"{chi} 1 {p}" in pages[11], "Different contrast")
    table3 = pages[11].split("Table 3. Estimated", 1)[1]
    for k, label in (
        ("intercept", "Intercept"), ("credit", "Credit Hours Smaller"),
        ("visible", "Condition [intervention]"), ("predicted", "CLA Smaller"),
        ("credit_visible", "Credit Hours Smaller × Condition [intervention]"),
        ("predicted_visible", "CLA Smaller × Condition [intervention]"),
    ):
        require(label + " " + data["table3"][k] in table3, f"Different coefficient for {k}")
    require(f"{design['procedure_control']} course pairs per student were part of the control"
            f" and {design['procedure_intervention']} part of the intervention" in pages[8]
            and "same course pairs" in pages[8], "Different procedure")
    require(f"first-year students (N = {design['year_one']})" in pages[12]
            and f"second year (N = {design['later']})" in pages[12], "Different standing split")
    require("CLA Larger, CH Larger CLA Smaller, CH Larger CLA Smaller, CH Smaller" in pages[12],
            "Unexpected figure order")
    page = doc[chart["pdf_page"] - 1]
    grey, points, lines = [], [], []
    for path in page.get_drawings():
        box = path["rect"]
        color = path["color"]
        if color and min(color) > .90 and box.width > 300 and box.height < 0.01:
            grey.append(_y(box.y0))
        if color and max(color) < .01:
            if path["type"] == "fs" and 5 < box.width < 7:
                points.append((box.x0, _y(box.y0), _y(box.y1)))
            elif box.width < .01 and box.height > 20:
                lines.append((box.x0, _y(box.y0), _y(box.y1)))
    require(sorted(grey, reverse=True) == chart["grid_y"], "Grid mismatch")
    require(len(points) == len(lines) == len(chart["marks"]), "Wrong number of bars")
    for point, bar, mark in zip(sorted(points), sorted(lines), chart["marks"]):
        require(0 < bar[0] - point[0] < 4 and point[1:] == (mark["dot_top"], mark["dot_bottom"])
                and bar[1:] == (mark["bar_top"], mark["bar_bottom"]), "Wrong mark position")


def check_inventory(text, sources):
    """Compare a supplied git ls-tree -r listing line by line with the pinned blobs."""
    seen = {}
    for line in text.splitlines():
        key, tab, path = line.partition("\t")
        fields = key.split()
        require(tab and path not in seen and len(fields) == 3 and fields[1] == "blob",
                "Unexpected or duplicate file")
        seen[path] = fields[2]
    require(seen == sources["blobs"], "Unexpected analysis inventory")


def verify_metadata(data, inventory=None):
    sources, design = data["sources"], data["design"]
    registry = json.loads(_get(sources["registry"]))["data"]["attributes"]
    require(registry["public"] is True and registry["date_registered"][:10] == sources["registered"],
            "Registration changed")
    answers = registry["registration_responses"]
    require(f"{design['protocol_control']} course selection pairs" in answers["q6.question"]
            and f"{design['protocol_intervention']} course selection where both" in answers["q6.question"]
            and f"{design['target']} students" in answers["q11"]
            and f"from {design['recruitment_goal']} students" in answers["q13"],
            "Protocol differs")
    if inventory is not None:
        check_inventory(inventory.read_text("utf-8-sig"), sources)
        return
    root = "https://api.github.com/repos/CAHLR/course-selection-JLA/git/trees/"
    tree = json.loads(_get(root + sources["commit"] + "?recursive=1"))
    files = {r["path"]: r["sha"] for r in tree["tree"] if r["type"] == "blob"}
    require(not tree["truncated"] and files == sources["blobs"], "Unexpected analysis inventory")
    # No code execution, raw survey files, token, signed-in access or external bundles.


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--article", type=Path, help="Optional local copy of the publisher PDF")
    parser.add_argument("--fetch", action="store_true", help="Also check public registry and GitHub tree")
    parser.add_argument("--inventory", type=Path, help="Use git ls-tree -r output in place of a GitHub API query")
    args = parser.parse_args()
    if args.inventory and not args.fetch:
        parser.error("--inventory requires --fetch to check the registry as well")
    if not (args.article or args.fetch):
        parser.error("Supply --article or --fetch")
    x = load()
    verify_article(args.article.read_bytes() if args.article else _get(x["sources"]["pdf"]), x)
    if args.fetch:
        verify_metadata(x, args.inventory)
    print("Public figure and article verified" + (" with registry and code inventory" if args.fetch else ""))
