"""A December 2026 follow-up on one provisional teaching-label transfer."""


def progress_rows():
    from .report import progress_rows as rows
    yield from rows()
