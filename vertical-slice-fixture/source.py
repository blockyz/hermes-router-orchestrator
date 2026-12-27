"""Fixture: inclusive(n) returns [1, 2, ..., n]. Bug: returns [1, 2, ..., n-1]."""


def inclusive(n):
    """Return list of integers from 1 to n inclusive."""
    # BUG: range(1, n + 1) excludes n
    return list(range(1, n + 1))
