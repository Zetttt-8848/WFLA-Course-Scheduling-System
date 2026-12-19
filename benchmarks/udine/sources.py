"""Acquire only pinned public plain-text files. Never fetch during normal app use."""

import json
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from time import sleep
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
CACHE = BASE.parents[1] / "tmp" / "research-public"
PINS = json.loads((BASE / "checksums.json").read_text(encoding="utf-8"))
URLS = {
    "ctt": "https://raw.githubusercontent.com/tomas-muller/cpsolver-itc2007/a253a5a45a5b148d5a8981c3fd0af5ecf9ae4b06/data/ctt/{}.ctt",
    "ectt": "https://raw.githubusercontent.com/iolab-uniud/cb-ctt/9cb3eb63040241fd1954ba49abcaba64461702f6/instances/comp/{}.ectt",
    "sol": "https://page.math.tu-berlin.de/~lach/downloads/sol_{}_itc2007.sol",
}


def pinned(data, instance, ext):
    if sha256(data).hexdigest() != PINS[instance][ext]:
        raise ValueError(
            f"{instance}.{ext} digest mismatch. Check the original source before proceeding."
        )
    return data.decode("ascii")


def load(cache, instance):
    return {ext: pinned((cache / f"{instance}.{ext}").read_bytes(), instance, ext) for ext in URLS}


def _download(cache, instance, ext):
    path = cache / f"{instance}.{ext}"
    if path.exists():
        pinned(path.read_bytes(), instance, ext)
        return
    url = URLS[ext].format(instance)
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                data = response.read(128 * 1024)
            break
        except OSError as exc:
            if attempt == 2:
                raise OSError(f"Download failed. Save {url} as {path} and retry.") from exc
            sleep(attempt + 1)
    pinned(data, instance, ext)
    with path.open("xb") as f:
        f.write(data)


def fetch(cache):
    cache.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        tasks = [pool.submit(_download, cache, k, ext) for k in PINS for ext in URLS]
        for task in tasks:
            task.result()
