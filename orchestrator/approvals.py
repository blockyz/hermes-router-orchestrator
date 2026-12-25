"""Trusted host only. Bind once per principal/session, never from tool arguments."""
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path
from time import time


def _identity(*parts: str) -> None:
    if any(not isinstance(x, str) or not x.strip() for x in parts):
        raise ValueError("Missing approval identity")


class ApprovalInbox:
    def __init__(self, db: Path, principal: str, session: str, *,
                 clock: Callable[[], float] = time):
        _identity(principal, session)
        self._scope = (principal, session)
        self._db = db.resolve()
        self._clock = clock
        with closing(sqlite3.connect(self._db)) as conn, conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS host_approvals (
                principal TEXT NOT NULL, session TEXT NOT NULL, request TEXT NOT NULL,
                run TEXT NOT NULL UNIQUE, expiry INTEGER NOT NULL,
                spent INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(principal, session, request))""")

    def issue(self, request: str, run: str, expiry: int) -> None:
        """Record a trusted approval for an immutable host-owned run, expiry in Unix seconds."""
        _identity(request, run)
        if type(expiry) is not int or not 0 < expiry < 2**63:
            raise ValueError("Invalid expiry")
        with closing(sqlite3.connect(self._db)) as conn, conn:
            try:
                conn.execute("""INSERT INTO host_approvals(principal,session,request,run,expiry)
                                VALUES(?,?,?,?,?)""", (*self._scope, request, run, expiry))
            except sqlite3.IntegrityError as exc:
                raise ValueError("Duplicate approval or run") from exc

    def redeem(self, request: str) -> str | None:
        """Consume before returning. Even construction failure must not resurrect approval."""
        _identity(request)
        with closing(sqlite3.connect(self._db)) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("""UPDATE host_approvals SET spent=1
                WHERE principal=? AND session=? AND request=? AND spent=0 AND expiry>?
                RETURNING run""", (*self._scope, request, self._clock())).fetchone()
            return row[0] if row else None
