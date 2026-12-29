"""Scoped public curriculum review for the nine outstanding admissions IDs."""


def progress_rows():
    """Report the five rechecked campuses without changing the previous release."""
    from .records import progress_rows as reviewed
    yield from reviewed()
