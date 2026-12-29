"""Sensitivity of a small digit in the historical math rejection snapshot.

This reads numerical columns only. It never stores or exports raster content.
Two PDFs show the same underlying dashboard at slightly different resolutions.
"""
from fractions import Fraction

from .access import require

# Indicator (6 or 8), initial column on training and homework PDFs, top row.
# Controls are hand-located final digits. Repeated values are intentional.
# 1A uses limit, current enrollment and current mean class size. 32 uses EOT.
# 1B uses current and prior limits, prior fill and queue. 16A uses prior
# enrollment, prior EOT and prior mean. 53 uses limit and prior queue. 54 uses
# prior EOT, prior fill and prior queue. 24 uses both enrollments and prior fill.
CONTROLS = (
    (8, 379, 379, 228), (8, 478, 478, 228), (8, 842, 843, 228),
    (8, 577, 578, 238),
    (8, 379, 379, 265), (6, 428, 428, 265), (6, 645, 645, 265), (6, 722, 723, 265),
    (8, 528, 529, 275), (8, 577, 578, 275), (8, 874, 875, 275),
    (6, 379, 379, 293), (8, 722, 723, 293),
    (6, 577, 578, 328), (8, 645, 645, 328), (8, 722, 723, 328),
    (6, 478, 479, 346), (6, 528, 529, 346), (6, 645, 645, 346),
)
TARGET = (None, 762, 763, 228)


def compare(pixmap, width=4, shift=0):
    """Relative darkness of two scan lines under a specified registration."""
    require((pixmap.width, pixmap.height, pixmap.n) in ((900, 375, 3), (901, 375, 3)), "Dashboard format")
    require(width in (3, 4, 5) and shift in (-1, 0, 1), "Unreviewed comparison")

    def score(item):
        _, first, second, y = item
        x = (first if pixmap.width == 900 else second) + shift

        def ink(j):
            total = 0
            for col in range(x, x+width):
                r, g, b = pixmap.pixel(col, j)
                total += 255 - (3*r + 6*g + b)//10
            return total

        return Fraction(ink(y+1), ink(y+3))

    lo = max(score(t) for t in CONTROLS if t[0] == 6)
    hi = min(score(t) for t in CONTROLS if t[0] == 8)
    target = score(TARGET)
    if lo >= hi:
        answer = "overlap"
    elif target >= hi:
        answer = "8"
    elif target <= lo:
        answer = "6"
    else:
        answer = "gap"
    return answer, lo, hi, target


def check(pixmap):
    readings = []
    for width, shift in ((4, 0), (3, 0), (5, 0), (4, -1), (4, 1)):
        answer, *ratios = compare(pixmap, width, shift)
        readings.append((answer, *[round(float(v), 3) for v in ratios]))
    return readings
