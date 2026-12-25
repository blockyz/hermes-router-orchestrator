"""Staging-only process evidence, loaded in host and shell-hook interpreter."""

import json
import os
import sqlite3
import sys
from pathlib import Path


def setup():
    root = Path(os.environ["STAGE_ROOT"])

    def audit(event, args):
        if event in ("socket.connect", "socket.sendto", "socket.getaddrinfo"):
            addr = args[:2] if event == "socket.getaddrinfo" else args[1]
            if (
                addr[0] != "127.0.0.1"
                or str(addr[1]) != os.environ.get("LOOP_PORT")
                or str(addr[1]) == "8317"
            ):
                raise PermissionError(str(addr))
            with (root / "logs/network.jsonl").open("a") as out:
                print(json.dumps([event, addr]), file=out)

    sys.addaudithook(audit)
    original = sqlite3.connect

    def connect(*args, **kwargs):
        conn = original(*args, **kwargs)
        path = conn.execute("PRAGMA database_list").fetchone()[2]
        if path and Path(path).name == "router.db":
            assert Path(path).samefile(os.environ["HERMES_ROUTER_DB"])
            if (
                conn.execute(
                    "select count(*) from sqlite_master where name in ('grants','quota_reservations')"
                ).fetchone()[0]
                == 2
            ):
                record = [
                    os.getpid(),
                    path,
                    conn.execute("select calls_used from grants").fetchall(),
                    conn.execute(
                        "select status,dispatched_at,idempotency_key from quota_reservations"
                    ).fetchall(),
                ]
                with (root / "logs/db.jsonl").open("a") as out:
                    print(json.dumps(record), file=out)
        return conn

    sqlite3.connect = connect
    os.environ["STAGE_PID"] = str(os.getpid())


if os.getenv("STAGE_ROOT"):
    setup()
