"""A fixed synthetic timetable, shared by the browser and the paired replay."""
from pathlib import Path
import json

from .audit import audit
from .intake import school_demo
from .schema import normalize


def fixture():
    data = normalize(school_demo(22))
    result = json.loads(Path(__file__).with_name("repair264.json").read_text(encoding="utf-8"))
    if audit(data, result):
        raise ValueError("演示版本和校验规则不匹配，请核对合成输入")
    return data, result
