"""Optional review of BU's public room directory. No overwrites. Keep results local."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time
from urllib.robotparser import RobotFileParser

from . import boston_spaces as b


def project(name, response):
    from bs4 import BeautifulSoup

    def clean(node):
        return " ".join(node.get_text(" ", strip=True).split()) if node else ""
    now = datetime.now(timezone.utc).isoformat()
    data = dict(requested=name, source=b.url(name), checked=now, status=response.status_code,
                method="directory", index_age=None)
    if response.status_code == 404:
        return data
    if response.status_code != 200:
        raise ValueError("Review access")
    page = BeautifulSoup(response.content, "html.parser")
    text = clean(page.body)
    code = re.search(r"\bBuilding Code ([A-Z]+)\b", text)
    room = re.search(r"\bRoom Number ([A-Z0-9]+)\b", text)
    capacity = re.search(r"\bCapacity (\d+)\b", text)
    if (code and room and code[1]+" "+room[1] == name and capacity
            and clean(page.title).startswith(name.replace(" ","-")+" ")):
        data.update(verified_id=True, capacity=int(capacity[1]))
        data["equipment"] = {t:True for t in b.LABELS if re.search(r"\bYes "+re.escape(t)+r"\b", text)}
        # Keep the original limited, direct-page tag list. An observed indexed
        # directory record may additionally carry an explicit OUR label.
        tags = [t for t in b.TAGS if not t.startswith("OUR ")]
        data["tag"] = next((t for t in tags if "Classroom Tag" in text and "Yes "+t in text),None)
    else:
        data["verified_id"] = False
    b._check(data)
    return data


def capture(folder):
    import requests
    folder.mkdir(exist_ok=True, parents=True)
    robots = requests.get(b.HOST+"/robots.txt", timeout=25, allow_redirects=False)
    if robots.status_code != 200:
        raise ValueError("Check public access rules")
    policy = RobotFileParser()
    policy.parse(robots.text.splitlines())
    users = ("*", "GPTBot")
    pause = max([15]+[policy.crawl_delay(k) or 0 for k in users])
    for name, _ in Counter(r["room"] for r in b.boston.meetings()).most_common():
        dest = folder/(name.replace(" ","-")+".json")
        if dest.exists():
            continue
        link = b.url(name)
        if not all(policy.can_fetch(k, link) for k in users):
            raise ValueError("Check public access rules")
        time.sleep(pause)
        try:
            response = requests.get(link, timeout=25, allow_redirects=False)
        except requests.RequestException as error:
            print(name, type(error).__name__)
            continue
        data = project(name,response)
        with dest.open("x",encoding="utf8") as stream:
            stream.write(json.dumps(data)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--pack",type=Path)
    opts = parser.parse_args()
    if opts.pack:
        data = b.build(opts.folder)
        with opts.pack.open("x",encoding="utf8") as out:
            json.dump(data,out,indent=2)
            out.write("\n")
    else:
        capture(opts.folder)
