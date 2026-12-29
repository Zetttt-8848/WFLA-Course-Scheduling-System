"""Frozen Berkeley ECON v3b. Simulated assortments only, never campus verification."""


def progress_rows():
    from .report import progress_rows as generate
    yield from generate()
