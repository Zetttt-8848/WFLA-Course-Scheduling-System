"""Small reproducible aggregates. Never collect or persist individual rosters."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from time import sleep
from urllib.error import HTTPError
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text("utf8"))


def write(name, obj):
    with (HERE / name).open("x", encoding="utf8", newline="\n") as stream:
        json.dump(obj, stream, allow_nan=False, ensure_ascii=False, indent=2)
        stream.write("\n")


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, allow_nan=False,
                             ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(str(message))


def get(url, *, maximum=4_000_000):
    for i in range(3):
        try:
            with urlopen(Request(url, headers={"User-Agent": "University aggregate research/1.0"}),
                         timeout=45) as response:
                raw = response.read(maximum + 1)
            check(0 < len(raw) <= maximum, "Invalid response size")
            return raw
        except OSError as e:
            if i == 2 or (isinstance(e, HTTPError) and e.code < 500):
                raise
            sleep(2 + i)


def source_record(url, raw, values):
    return {"url": url, "accessed_utc": datetime.now(timezone.utc).date().isoformat(),
            "bytes": len(raw), "observed_sha256": sha256(raw).hexdigest(),
            "selected_sha256": digest(values)}


def numeric(row):
    cells = [v for v in row if v is not None]
    return sum(cells) if cells else None
