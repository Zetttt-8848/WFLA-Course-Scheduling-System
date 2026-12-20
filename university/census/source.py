"""Pinned NCES files; no extraction to disk, login or dependency on local datasets."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import time
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

from .schema import KEYS


HERE = Path(__file__).resolve().parent
BASE = "https://nces.ed.gov/ipeds/complete-data-files/"
BLOCK = 128 * 1024
MAX_DOWNLOAD = 32 * 1024 * 1024


def read(name, root=HERE):
    return json.loads((root / name).read_text(encoding="utf-8-sig"))


def digest(stream):
    result = hashlib.sha256()
    for data in iter(lambda: stream.read(BLOCK), b""):
        result.update(data)
    return result.hexdigest()


def pins():
    ref = read("sources.json")
    files = ref["files"]
    if set(files) != {t + ext for t in KEYS for ext in ("", "_Dict")}:
        raise ValueError("来源文件未完整锁定")
    if any(f["url"] != BASE + key + ".zip" for key, f in files.items()):
        raise ValueError("请核对 NCES 官方网址")
    return files


def verify_zip(path, pin):
    """Accept repackaging only if the original member's bytes are unchanged."""
    if not path.is_file() or path.stat().st_size > MAX_DOWNLOAD:
        raise ValueError(f"文件缺失或过大 {path.name}")
    with path.open("rb") as raw:
        exact = digest(raw) == pin["sha256"]
    try:
        with ZipFile(path) as z:
            candidates = [i for i in z.infolist() if i.filename == pin["member"]]
            if len(candidates) == 1 and candidates[0].file_size == pin["member_bytes"]:
                with z.open(candidates[0]) as stream:
                    if digest(stream) == pin["member_sha256"]:
                        return exact
    except BadZipFile as error:
        raise ValueError(f"无效压缩包 {path.name}") from error
    raise ValueError(f"内容变更 {path.name}，请使用原始快照或另立版本")


def fetch_one(path, pin):
    if path.exists():
        return verify_zip(path, pin)
    request = Request(pin["url"], headers={"User-Agent": "Public-IPEDS-census/1.0"})
    for attempt in range(3):
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                tmp = Path(stream.name)
                with urlopen(request, timeout=40) as response:
                    for block in iter(lambda: response.read(BLOCK), b""):
                        if stream.tell() + len(block) > MAX_DOWNLOAD:
                            raise ValueError("下载超过限制")
                        stream.write(block)
            exact = verify_zip(tmp, pin)
            os.replace(tmp, path)
            return exact
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)


def check_cache(cache, fetch=False):
    """Disallow partial processing, including missing dictionary archives."""
    if fetch:
        cache.mkdir(exist_ok=True, parents=True)
    changed = []
    for name, pin in pins().items():
        if not (fetch_one if fetch else verify_zip)(cache / (name + ".zip"), pin):
            changed.append(name)
    return changed


def records(cache, table, unitids):
    """Read selected units only. Never copy HD contact information out of the stream."""
    key = KEYS[table]
    ids = {str(unit) for unit in unitids}
    member = pins()[table]["member"]
    with ZipFile(cache / (table + ".zip")) as z, z.open(member) as raw:
        with io.TextIOWrapper(raw, encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream)
            header = [c.strip().upper() for c in next(rows)]
            if header[0] != "UNITID" or len(set(header)) != len(header):
                raise ValueError(f"{table} 表头异常")
            result = {}
            for row in rows:
                if not row or row[0].strip() not in ids:
                    continue
                if len(row) != len(header):
                    raise ValueError(f"{table} 列数异常")
                data = dict(zip(header, map(str.strip, row)))
                ident = int(data["UNITID"]), int(data[key]) if key else None
                if ident in result:
                    raise ValueError(f"{table} 行键重复 {ident}")
                if table == "HD2024":
                    data = {k: data[k] for k in (
                        "UNITID", "INSTNM", "CITY", "WEBADDR", "STABBR", "RPTMTH", "UGOFFER", "ICLEVEL"
                    )}
                result[ident] = data
    return result
