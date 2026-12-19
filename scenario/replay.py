"""Enumerate contiguous single-server routes. Times are seconds relative to the bell."""
import argparse
from decimal import Decimal
from itertools import permutations, accumulate
import json
import sys
from pathlib import Path


def example():
    return json.loads(Path(__file__).with_name("example.json").read_text(encoding="utf-8"))


def _time(n, name, minimum=-86400):
    if type(n) is not int or not minimum <= n <= 86400 or n % 30:
        raise ValueError(f"{name} 须以整 30 秒计，范围 {minimum} 到 86400 秒")
    return n


def _names(seq, size=None):
    return (isinstance(seq, list) and (size is None or len(seq) == size)
            and all(isinstance(s, str) and s.isprintable() and s.strip() and len(s) <= 32 for s in seq))


def replay(data):
    if not isinstance(data, dict) or not isinstance(data.get("stops"), dict):
        raise ValueError("请提供交接点 stops")
    if set(data) - {"start", "delays", "baseline", "transfer", "stops", "weight_start", "precedence"}:
        raise ValueError("路线输入含未识别的字段，不能忽略额外约束")
    stops = data["stops"]
    baseline = data.get("baseline")
    if not 1 <= len(stops) <= 7 or not _names(baseline, len(stops)) or set(baseline) != set(stops):
        raise ValueError("原顺序 baseline 应恰好包含所有交接点，每站一次，限 1 到 7 站")
    start = _time(data.get("start"), "开始时刻")
    weight_start = _time(data.get("weight_start"), "权重起点")
    delays = data.get("delays")
    if not isinstance(delays, list) or not 1 <= len(delays) <= 12:
        raise ValueError("需指定 1 到 12 种偏移情形")
    for delay in delays:
        _time(delay, "整线偏移")
    if len(set(delays)) != len(delays):
        raise ValueError("请移除重复的偏移情形")
    precedence = data.get("precedence", [])
    if not isinstance(precedence, list) or len(precedence) > 42 or any(
            not _names(pair, 2) or not set(pair) <= set(stops) or pair[0] == pair[1] for pair in precedence):
        raise ValueError("precedence 中每项须为两个不同站点，先交接点写在前")
    weights = {}
    for name, item in stops.items():
        if not isinstance(item, dict):
            raise ValueError(f"请填写 {name} 的参数")
        if set(item) - {"earliest", "latest", "service", "weights"}:
            raise ValueError(f"{name} 含未识别的字段")
        a = _time(item.get("earliest"), f"{name} 最早开始")
        b = _time(item.get("latest"), f"{name} 最晚完成")
        _time(item.get("service"), f"{name} 交接用时", 30)
        values = item.get("weights")
        if a > b or not isinstance(values, list) or not 1 <= len(values) <= 2880:
            raise ValueError(f"{name} 的时间窗或权重表无效")
        if any(type(w) not in (int, float) or not 0 <= w <= 3 for w in values):
            raise ValueError(f"{name} 含缺测或无效权重，D + S 应在 0 至 3 之间")
        weights[name] = list(accumulate((Decimal(str(w)) for w in values), initial=Decimal(0)))
    transfer = data.get("transfer")
    travel = {}
    for i in stops:
        for j in stops:
            if i == j:
                continue
            value = transfer
            if isinstance(transfer, dict):
                row = transfer.get(i)
                value = row.get(j) if isinstance(row, dict) else None
            travel[i, j] = _time(value, f"{i} 到 {j} 的转场用时", 0)

    valid, rejected = [], []
    for order in permutations(baseline):
        if any(order.index(i) > order.index(j) for i, j in precedence):
            rejected.append({"order": list(order), "reason": "违反指定先后顺序"})
            continue
        t = start
        schedule = []
        for k, i in enumerate(order):
            if k:
                t += travel[order[k - 1], i]
            end = t + stops[i]["service"]
            if t + min(delays) < stops[i]["earliest"]:
                reason = f"{min(delays):+d} 秒情形下，{i} 开始过早"
                break
            if end + max(delays) > stops[i]["latest"]:
                reason = f"{max(delays):+d} 秒情形下，{i} 超过完成时限"
                break
            schedule.append((i, t, end))
            t = end
        else:
            scores = []
            for shift in delays:
                total = Decimal(0)
                for i, a, b in schedule:
                    lo, hi = (a + shift - weight_start) // 30, (b + shift - weight_start) // 30
                    if lo < 0 or hi >= len(weights[i]):
                        raise ValueError(f"{i} 缺少覆盖 {a+shift} 到 {b+shift} 秒的权重，请补齐后再比较")
                    total += weights[i][hi] - weights[i][lo]
                scores.append(float(total))
            valid.append(dict(order=list(order), scores=scores, worst=max(scores),
                              schedule=schedule, baseline=list(order) == baseline))
            continue
        rejected.append({"order": list(order), "reason": reason})
    valid.sort(key=lambda row: (row["worst"], not row["baseline"]))
    best = valid[0]["worst"] if valid else None
    return {"status": "OPTIMAL" if valid else "INFEASIBLE", "delays": delays, "valid": valid,
            "rejected": rejected, "best": best, "ties": [r["order"] for r in valid if r["worst"] == best]}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, nargs="?", default=Path(__file__).with_name("example.json"))
    parser.add_argument("--json", action="store_true", help="输出全部方案、时间和不可行原因")
    args = parser.parse_args()
    try:
        result = replay(json.loads(args.input.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("偏移（秒）", *result["delays"], "最坏")
        for row in result["valid"]:
            print(" → ".join(row["order"]), *row["scores"], row["worst"], "原顺序" if row["baseline"] else "")
        print("不可行", len(result["rejected"]), "种")
        print("最优顺序", result["ties"] or "无可行方案")
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
