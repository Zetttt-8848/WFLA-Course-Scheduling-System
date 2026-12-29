"""Second-stage study of a single advising path. No observed requests or net seats."""

from __future__ import annotations

from math import isfinite
from pathlib import Path

from ...campus.protocol import digest
from ...campus.runner import read
from .. import neuro_run as v1

HERE = Path(__file__).resolve().parent
FOLLOW = read(HERE.parent / "neuro_followup.json")
PROTOCOL = "ea9dd48e477e88f9ffc5f9e9c1a5b456e844a02e41931d45d45fa665be356594"
PARENT = "430464de1092012c2f1852605084b78b81927fa509f6c93c58481857f2fb7ea3"
KEYS = ("long_gaps", "missed_lunch", "continuous", "outside_9_17", "building_changes",
        "days", "peak", "adjacent")
PROTECT = {"all": tuple(range(len(KEYS))), "gaps": (0, 6, 7)}
POLICIES = tuple(FOLLOW["policies"])


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def finite(v):
    return type(v) in (int, float) and isfinite(v) and v >= 0


def original():
    require(digest(FOLLOW) == PROTOCOL and set(POLICIES) == set(PROTECT), "Protocol changed")
    require(read(v1.ARCHIVE)["sha256"] == PARENT, "Parent archive changed")
    return v1.load()


def quotas(n, groups):
    """Smallest uniform quota that can reach the target in the CS-only relaxation."""
    require(type(n) is int and n > 0 and type(groups) is int and groups > 0, "Invalid demand or group count")
    need = (95 * n + 99) // 100
    q = (need + groups - 1) // groups
    return need, q - 1, q


def as_tuple(metrics):
    require(set(metrics) == set(KEYS), "Workload axes changed")
    return tuple(metrics[k] for k in KEYS)


def progress_rows():
    from .release import outcomes, load
    yield from outcomes(load())
