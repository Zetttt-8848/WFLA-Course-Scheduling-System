"""Validation, half-open intervals and lexicographic CP-SAT solving."""

import re
from dataclasses import dataclass, field
from datetime import date
from time import monotonic

from ortools.sat.python import cp_model as cp


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional="", where="输入"):
    require(isinstance(obj, dict), f"{where} 应为对象")
    for key in required.split():
        require(key in obj, f"{where} 缺少 {key}")
    allowed = set((required + " " + optional).split())
    for key in obj:
        label(key, f"{where} 字段名")
        require(key in allowed, f"{where} 出现未定义字段 {key}")
    return obj


def label(value, where):
    require(
        isinstance(value, str)
        and 0 < len(value) <= 80
        and value == value.strip()
        and value.isprintable(),
        f"{where} 应为 1 至 80 字的非空文本，不含首尾空格或控制符",
    )
    return value


def flag(value, where):
    require(type(value) is bool, f"{where} 应为布尔值")
    return value


def num(value, where, low=0, high=10000):
    require(
        type(value) is int and low <= value <= high,
        f"{where} 应为 {low} 至 {high} 之间的整数",
    )
    return value


def sequence(value, where, low=0, high=1000):
    require(
        isinstance(value, list) and low <= len(value) <= high,
        f"{where} 应为含 {low} 至 {high} 项的列表",
    )
    return value


def ref(value, allowed, where):
    label(value, where)
    require(value in allowed, f"{where} 的编码 {value} 不存在或不可选")
    return value


def ids(value, where, allowed=None, low=0):
    result = sequence(value, where, low)
    for item in result:
        if allowed is not None:
            ref(item, allowed, where)
        else:
            label(item, where)
    require(len(set(result)) == len(result), f"{where} 编码重复")
    return result


def table(data, name, required, optional="", low=1, high=300):
    rows = {}
    for i, row in enumerate(sequence(data[name], name, low, high), 1):
        fields(row, "id " + required, optional, f"{name} 第 {i} 项")
        key = label(row["id"], f"{name}.id")
        require(key not in rows, f"{name} 编码 {key} 重复")
        rows[key] = row
    return rows


def clock(value):
    require(
        isinstance(value, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value, re.ASCII),
        "时刻须为 HH:MM",
    )
    return int(value[:2]) * 60 + int(value[-2:])


def day_number(value):
    try:
        require(
            isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value, re.ASCII),
            "日期须为 YYYY-MM-DD",
        )
        return date.fromisoformat(value).toordinal()
    except ValueError as err:
        raise ValueError("日期须为有效的 YYYY-MM-DD") from err


@dataclass(frozen=True, order=True)
class Window:
    day: str
    start: int
    end: int
    minute: int = field(init=False, compare=False)

    def __post_init__(self):
        object.__setattr__(self, "minute", day_number(self.day) * 1440 + self.start)
        require(self.start < self.end <= 1440, "结束应晚于开始且不跨日")

    @classmethod
    def read(cls, value):
        day, start, end = sequence(value, "时段 [日期, 起始, 结束]", 3, 3)
        return cls(day, clock(start), clock(end))

    @property
    def duration(self):
        return self.end - self.start

    def fits(self, windows):
        return any(
            w.day == self.day and w.start <= self.start and self.end <= w.end for w in windows
        )

    def conflicts(self, other, rest=0):
        return (
            self.minute < other.minute + other.duration + rest
            and other.minute < self.minute + self.duration + rest
        )

    def __str__(self):
        def hhmm(t):
            return f"{t//60:02}:{t%60:02}"

        return f"{self.day} {hhmm(self.start)}–{hhmm(self.end)}"


def windows(value, where):
    return [Window.read(w) for w in sequence(value, where, high=100)]


def disjoint(model, tasks, rest=0):
    # Starts are known constants. At most one event in each maximal clique
    # of intersecting intervals is equivalent to disallowing every overlap.
    boundaries = []
    for idx, (w, _) in enumerate(tasks):
        boundaries.extend(((w.minute, 1, idx), (w.minute + w.duration + rest, 0, idx)))
    active = {}
    new_start = False
    for _, is_start, idx in sorted(boundaries):  # ends precede starts at equality
        if is_start:
            active[idx] = tasks[idx][1]
            new_start = True
        else:
            if new_start and len(active) > 1:
                model.add_at_most_one(list(active.values()))
            new_start = False
            del active[idx]


def report():
    return dict(status="UNKNOWN", metrics={}, rows=[], comparison=[], warnings=[], details={})


def optimize(model, objectives, out, seconds=8):
    """Maximize each expression, freezing only *proven* optima.

    Preserve a feasible solution from the previous pass if the next times out.
    """
    deadline = monotonic() + seconds
    previous = None
    stages = out["details"]["stages"] = []
    for name, expr in objectives:
        model.maximize(expr)
        solver = cp.CpSolver()
        solver.parameters.max_time_in_seconds = max(0.001, deadline - monotonic())
        solver.parameters.num_search_workers = 1
        result = solver.solve(model)
        status = solver.status_name(result)
        stage = {"name": name, "status": status}
        stages.append(stage)
        if result == cp.INFEASIBLE:
            out["status"] = status
            out["details"][
                "conflicting_assumptions"
            ] = solver.sufficient_assumptions_for_infeasibility()
            out["warnings"].append("已证明当前硬约束不可同时满足。请核对输入与可用资源。")
            return None
        if result == cp.MODEL_INVALID:
            raise ValueError("CP-SAT 模型无效，请检查数据规模和范围")
        if result == cp.UNKNOWN:
            out["status"] = "FEASIBLE" if previous else status
            out["warnings"].append(f"目标“{name}”求解超时，未证明最优。未得到方案不代表不可行。")
            return previous
        out["status"] = status
        value = solver.value(expr)
        stage["value"] = value
        if result == cp.FEASIBLE:
            out["warnings"].append(f"目标“{name}”仅找到可行解，尚未证明最优，后续目标未执行。")
            return solver
        previous = solver
        model.add(expr == value)
    return previous


def rate(n, total):
    if not total:
        return "无分母"
    return f"{n/total:.2%}" if n * 1000 % total else f"{n/total:.1%}"


def audit(ok):
    if not ok:
        raise RuntimeError("分配结果未通过硬约束复核")
