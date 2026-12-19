"""Portable minimum-disruption repair. Only solve() needs OR-Tools."""
from .check import validate, verify


def solve(problem, *, direct=False, seconds=5):
    from .engine import optimize
    return optimize(problem, direct=direct, seconds=seconds)


__all__ = ['solve', 'validate', 'verify']
