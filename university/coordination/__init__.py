"""Opt-in campus-1 solver using pooled academic paths and overlapping demographic counts."""

from .engine import solve
from .runner import execute, repair

__all__ = ["solve", "execute", "repair"]
