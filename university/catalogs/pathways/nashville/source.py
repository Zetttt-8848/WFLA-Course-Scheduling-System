"""Optional retrieval of public Vanderbilt handbooks. Local raw extracts only."""
from __future__ import annotations

import argparse
from pathlib import Path
from time import sleep
from urllib.request import Request, urlopen
from urllib.robotparser import RobotFileParser
from urllib.parse import urlsplit

from ...model import BASE
from ...verify import require
from .. import fetch

PDFS = {
    "catalog25": "https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/299/2026/09/05100540/Undergraduate-Catalog-2025-26.pdf",
    "book": "https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/279/2026/07/29094720/Blair_Student_Handbook_2026-27.pdf",
    "schedule": "https://cdn.vanderbilt.edu/vu-sub/wp-content/uploads/sites/279/2023/06/07083837/MPED-and-MREP-Rotation.pdf"
}
PDFS["premed"] = "https://cdn.vanderbilt.edu/vu-wpfsx/wp-content/uploads/sites/36/2024/06/10022144/Threading-a-path-through-premedical-expectations-2021-11-08.pdf"
AI = "https://computing.vanderbilt.edu/b-a-in-ai-design-and-practice/"
INDEX = {"book": "https://blair.vanderbilt.edu/student-resources/", "catalog25": "https://registrar.vanderbilt.edu/catalogs/pdf-catalogs-2025-2026/"}


def acquire(raw):
    require(not raw.resolve().is_relative_to(BASE), "use an external local cache")
    raw.mkdir(parents=True, exist_ok=True)
    robot = RobotFileParser()
    host = "cdn.vanderbilt.edu"
    robot.parse(fetch.read("https://"+host+"/robots.txt", host).decode().splitlines())
    for key in ("book", "schedule", "catalog25", "premed"):
        url = PDFS[key]
        path = raw/(key+".pdf")
        if path.exists():
            continue
        require(robot.can_fetch(fetch.AGENT, url), "PDF not available for automated retrieval")
        sleep(max(2, robot.crawl_delay(fetch.AGENT) or 0))
        request = Request(url, headers={"User-Agent": fetch.AGENT+"/1.0 (undergraduate catalog research)"})
        with urlopen(request, timeout=60) as fp:
            require(fp.status == 200 and urlsplit(fp.url).netloc == host, "document unavailable")
            data = fp.read(40000001)
        require(data.startswith(b"%PDF") and len(data) <= 40000000, "unexpected or oversize PDF")
        path.write_bytes(data)
        print(key, len(data), flush=True)
    fetch.fetch([AI], raw)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path, required=True)
    acquire(cli.parse_args().raw)
