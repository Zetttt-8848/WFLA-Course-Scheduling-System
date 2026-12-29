"""Optional public PDF verification. Does not access enrollment or application systems."""

from __future__ import annotations

import argparse
from hashlib import sha256
from urllib.request import Request, urlopen

from .penn import load, require

NAMES = {
    "EG": "Egypt", "MW": "Malawi", "UG": "Uganda", "MX": "Mexico", "CR": "Costa Rica",
    "CN": "China", "IN": "India", "JP": "Japan", "MN": "Mongolia", "BG": "Bulgaria",
    "IT": "Italy", "NL": "Netherlands", "GB": "United Kingdom", "AR": "Argentina", "BR": "Brazil",
}


def verify(x, year, raw):
    import pymupdf

    row = x["years"][year]
    require(sha256(raw).hexdigest() == row["sha"], "Check the version and source")
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        page = " ".join(doc[7].get_text().split())
    require(f"{row['courses']} courses" in page and f"{row['participants']} " in page,
            "Course or student total changed")
    if "standing_pct" in row:
        for group, pct in zip(("First-Year", "Second-Year", "Junior", "Senior"), row["standing_pct"]):
            require(f"{group} {pct}%" in page, "Printed year distribution changed")
        if year == "2022-23":
            require("12 INTERNATIONAL TRAVEL DESTINATIONS" in page and "PGS Japan" in page,
                    "Destination note changed")
        else:
            require("13 International Travel Destinations" in page and "increase of 85" in page,
                    "Annual comparison changed")
        return
    old = x["years"]["2023-24"]["applications"]
    pct = row["pct_growth_reported"]
    require(f"applications grew {pct['applications']}%, from {old:,} to {row['applications']:,}" in page
            and f"increase of {pct['participants']}%" in page, "Demand text changed")
    for group, count in zip(("First-Years", "Sophomores", "Juniors", "Seniors"), row["standing"]):
        require(f"{count} {group}" in page, "Standing totals changed")
    for region, (count, places) in row["regional_subtotals"].items():
        require(f"{count} {region}" in page, "Region total changed")
        for code, n in places.items():
            require(f"{n} {NAMES[code]}" in page, "Destination total changed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fetch", action="store_true", required=True)
    p.parse_args()
    data = load()
    for y, d in data["years"].items():
        request = Request(d["source"], headers={"User-Agent": "WFLA-public-report-check/1.0"})
        with urlopen(request, timeout=65) as stream:
            verify(data, y, stream.read(40_000_000))
        print(y, "public report verified. Check HTML sources manually.")
