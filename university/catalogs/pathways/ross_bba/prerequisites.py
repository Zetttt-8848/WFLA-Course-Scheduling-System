"""Three-state reading of catalog prerequisite groups. A match does not grant access."""
from __future__ import annotations

from ...verify import require

# Each tuple of terms is a conjunction. Distinct tuples are alternatives.
# bba100_literal is the text on BA 200 and TO 301. Equivalence with BA 100 is unconfirmed.
# sophomore_core is deliberately separate from sophomore_fall.
RULES = {
    "bba_freshman": (("bba_first",),),
    "ba100_or_transfer": (("ba100",), ("bba_transfer",)),
    "fy_and_bba100_or_transfer": (("fy","bba100_literal"), ("fy","bba_transfer")),
    "fy_and_sophomore_fall": (("fy","sophomore_fall"),),
    "fy_and_sophomore_core": (("fy","sophomore_core"),),
    "fy_and_both_sophomore": (("fy","sophomore_fall","sophomore_winter"),),
    "fy_and_both_sophomore_and_junior_fall": (("fy","sophomore_fall","sophomore_winter","junior_fall"),),
    "floating": (
        ("bba_second","fy","ba100"), ("bba_second","ba200"), ("bba_third","ba200"),
        ("bba_fourth","ba200"), ("fy","bba_transfer"),
    ),
    "lower_three_no_ba100": (("first","no_ba100_credit"), ("second","no_ba100_credit"), ("third","no_ba100_credit")),
    "bba_senior": (("bba_fourth",),),
    "bba_junior_or_senior": (("bba_third",), ("bba_fourth",)),
}
TOKENS = frozenset(word for rule in RULES.values() for clause in rule for word in clause)


def catalog_predicate(group, known):
    """Return True, False or None for this single printed criterion."""
    require(group in RULES and type(known) is dict and set(known) <= TOKENS, "Unknown catalog rule or condition")
    require(all(v is None or type(v) is bool for v in known.values()), "Each condition needs a boolean or None")
    for levels in (("first","second","third"), ("bba_first","bba_second","bba_third","bba_fourth"),
                   ("ba100","no_ba100_credit")):
        require(sum(known.get(k) is True for k in levels) <= 1, "Contradictory criterion values")
    patterns = RULES[group]
    if any(all(known.get(k) is True for k in path) for path in patterns):
        return True
    if all(any(known.get(k) is False for k in path) for path in patterns):
        return False
    return None
