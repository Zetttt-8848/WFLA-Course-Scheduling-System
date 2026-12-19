"""Small, anonymized campus allocation experiments. No persistence or network."""

import json
from importlib import import_module
from pathlib import Path

KINDS = ("clubs", "exams", "volunteers", "courts")


def _check(kind):
    if kind not in KINDS:
        raise ValueError("请选择 clubs、exams、volunteers 或 courts")


def example(kind):
    _check(kind)
    return json.loads(
        (Path(__file__).parent / "examples" / f"{kind}.json").read_text(encoding="utf-8-sig")
    )


def solve(kind, data):
    _check(kind)
    return import_module(f".{kind}", __name__).run(data)
