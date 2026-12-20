"""Synthetic roster-scale stress tests. No claim about actual student populations."""
from .model import SCENARIOS, SPEC, build, manifest, schools
from .audit import audit, limits

__all__ = ["SCENARIOS", "SPEC", "audit", "build", "limits", "manifest", "schools"]
