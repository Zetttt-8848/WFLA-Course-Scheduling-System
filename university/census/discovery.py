"""Audit the manually screened source register. It contains no inferred counts."""
from collections import Counter
from datetime import date
import json
import re
from urllib.parse import urlsplit

from .source import read


def check_sources(rows, crosswalk):
    expected = {r["school_id"] for r in crosswalk}
    found = set()
    kinds = {"table", "summary", "dashboard", "index", "archive", "access", "cds", "ipeds_form"}
    result = Counter()
    for item in rows:
        domain = item["school_id"]
        if domain not in expected or domain in found:
            raise ValueError(f"重复或未知学校 {domain}")
        found.add(domain)
        date.fromisoformat(item["checked_utc"])
        aliases = {domain}
        aliases.add(next(r["host"].removeprefix("www.") for r in crosswalk
                         if r["school_id"] == domain))
        for area in ("enrollment", "staff"):
            row = item[area]
            parsed = urlsplit(row["url"])
            if (parsed.scheme != "https" or parsed.username or parsed.password or not parsed.hostname
                    or not any(parsed.hostname == d or parsed.hostname.endswith("." + d)
                               for d in aliases)):
                raise ValueError(f"不属于该校域名 {domain} {parsed.hostname}")
            if row["kind"] not in kinds:
                raise ValueError(f"未知来源类型 {domain}")
            for key in ("period", "filter", "limitation", "next_check", "access"):
                if not row[key].strip():
                    raise ValueError(f"{domain} 缺说明 {key}")
            mode = row["evidence"]
            if mode == "exa_official_excerpt":
                if row["sha256"] is not None or row["access"] == "200":
                    raise ValueError("不能把检索摘录当作本地已验证的原始文件")
            elif mode in ("official_page", "official_pdf"):
                if row["access"] != "200" or not re.fullmatch("[0-9a-f]{64}", row["sha256"] or ""):
                    raise ValueError("缺少直连核对记录")
            else:
                raise ValueError(f"未知证据状态 {domain} {mode}")
            result[mode] += 1
    if found != expected:
        raise ValueError(f"缺少目标校 {sorted(expected - found)}")
    return dict(schools=len(found), entries=sum(result.values()), **result)


if __name__ == "__main__":
    print(json.dumps(check_sources(read("discovery.json"), read("crosswalk.json"))))
