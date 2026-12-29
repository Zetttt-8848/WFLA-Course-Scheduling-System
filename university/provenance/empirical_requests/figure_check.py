"""Check aggregate intervals independently with decimal arithmetic and the opposite tail."""

from __future__ import annotations

from decimal import Decimal as D, localcontext
from fractions import Fraction as F

from ..relocations.review import require


def _below(n, k, prob):
    """Return P(X < k) by forward summation from zero without log-gamma."""
    p = D(prob.numerator) / D(prob.denominator)
    value = (1 - p) ** n
    ratio = p / (1 - p)
    total = value
    for j in range(1, k):
        value *= ratio * (n + 1 - j) / j
        total += value
    require(abs(total - D(".975")) > D("1e-25"), "Increase precision")
    return total


def _brackets(n, k, p, delta):
    return _below(n, k, p + delta) < D(".975") < _below(n, k, p - delta)


def recompute(data):
    # Normal equations solved using exact rational arithmetic and micro-points.
    chart = data["figure"]
    grid = chart["grid_y"]
    pct = [F(z, 100) for z in chart["grid_percent"]]
    size = len(grid)
    xx = sum(t*t for t in pct)
    xy = sum(a*b for a, b in zip(grid, pct))
    slope = (size * xy - sum(pct)*sum(grid)) / (size * xx - sum(pct)**2)
    intercept = (sum(grid) - slope * sum(pct)) / size
    require(slope < 0, "Invalid y axis")
    delta = F(-10000, 1) / slope  # 0.010 PDF point
    sample = data["design"]
    cap = (sample["procedure_control"] + sample["procedure_intervention"]) * sample["participants"]
    require(2*delta*cap < 1, "Multiple numerators may fit the dot")
    answers = []
    with localcontext() as ctx:
        ctx.prec = 42
        for m in chart["marks"]:
            q = (F(m["dot_bottom"] + m["dot_top"], 2) - intercept) / slope
            p_min, p_max = ((m[name] - intercept) / slope for name in ("bar_bottom", "bar_top"))
            choices = []
            for n in range(1, cap+1):
                k = round(q*n)
                if abs(F(k, n) - q) > delta:
                    continue
                if _brackets(n, k, p_min, delta) and _brackets(n, n-k, 1-p_max, delta):
                    choices.append((k, n))
            answers.append(tuple(choices))
    return tuple(answers)


if __name__ == "__main__":
    from . import berkeley
    x = berkeley.load()
    found = recompute(x)
    require(found == berkeley.candidates(x), "Independent inventory changed")
    print(found)
