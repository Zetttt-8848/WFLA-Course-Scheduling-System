"""Registrar's catalogue level labels. Never infer registration permission or actual standing."""
import re

SOURCE = "https://arr.usc.edu/registration-services/"
AS_OF = "2026-12-20"
LEVELS = {
    "0": "preparatory",
    "1": "undergraduate_first",
    "2": "undergraduate_second",
    "3": "undergraduate_upper",
    "4": "undergraduate_upper_possible_graduate_credit",
    "5": "graduate_first",
    "6": "graduate_second",
    "7": "graduate_third",
}


def band(course):
    """Coefficients for sequence, lab and restriction letters are not implied by this lookup."""
    match = re.fullmatch(r"[A-Z0-9_-]+ (\d)\d\d[A-Za-z_-]*", course)
    return LEVELS.get(match[1], "unclassified") if match else "unclassified"


def undergraduate_band(course):
    return band(course).startswith("undergraduate_")


def program_band(codes):
    """Classify the listed course codes only. This never classifies a student or seat."""
    labels = {band(code) for code in codes}
    if not labels:
        return "no_listed_codes"
    if all(item.startswith("graduate_") for item in labels):
        return "graduate_band_only"
    if all(item.startswith("undergraduate_") for item in labels):
        return "undergraduate_band_only"
    if any(item.startswith("undergraduate_") for item in labels):
        return "includes_undergraduate_band"
    return "other_or_unclassified"
