"""Short-lived operator allocations, not provider balances. Caller owns transactions."""

import time


def allocations(rows):
    """Intersect limits before any request-specific filtering; deny conflicting bindings."""
    limits = {}
    invalid = set()
    providers = {}
    for row in rows:
        if row.get("removed") or row.get("usage_mode") == "disabled":
            continue
        pool = row.get("shared_quota_group")
        provider = row.get("provider")
        if providers.setdefault(provider, pool) != pool:
            invalid.update((pool, providers[provider]))
        if not pool:
            continue
        cap = row.get("capacity")
        # No trustworthy input tokenizer or cross-request token escrow here.
        # A known token ceiling or cooldown cannot safely be ignored.
        if (
            row.get("cooldown", False) is not False
            or row.get("quota_exhausted", False) is not False
            or any(
                key in source
                for source in (row, cap or {})
                if isinstance(source, dict)
                for key in ("remaining_tokens", "token_budget", "tpm", "cooldown_until")
            )
        ):
            invalid.add(pool)
            continue
        if (
            not isinstance(cap, dict)
            or not isinstance(cap.get("source"), str)
            or not cap["source"].strip()
        ):
            invalid.add(pool)
            continue
        stamp = cap.get("observed_at")
        local_policy = cap.get("allocation_type") == "rolling-local"
        if type(stamp) is not int or not (0 <= time.time() - stamp and
                (local_policy or time.time() - stamp < 300)):
            invalid.add(pool)
            continue
        values = (
            cap.get("remaining"),
            cap.get("rpm"),
            row.get("rpm", cap.get("rpm")),
            cap.get("concurrency", 1),
            row.get("max_concurrency", cap.get("concurrency", 1)),
        )
        if any(type(n) is not int or n <= 0 for n in values):
            invalid.add(pool)
            continue
        # Unknown provider semantics retain the local completion-based floor.
        # Fixed windows are conservatively bounded by a rolling window.
        window = cap.get("window_seconds", 60)
        if (
            type(window) is not int
            or not 0 < window <= 31536000
            or cap.get("count_basis", "unknown")
            not in ("unknown", "request", "completion")
            or cap.get("window_type", "unknown") not in ("unknown", "rolling", "fixed")
        ):
            invalid.add(pool)
            continue
        limit = {
            "local_policy": local_policy,
            "window_seconds": max(60, window),
            "observed_at": stamp,
            "remaining": values[0],
            "rpm": min(values[1:3]),
            "width": min(*values[3:], 10),
        }
        if pool == "uno-free":
            limit.update(rpm=1, width=1)
        prior = limits.get(pool, limit)
        limits[pool] = {
            key: (max if key == "window_seconds" else min)(n, prior[key])
            for key, n in limit.items()
        }
    return {key: value for key, value in limits.items() if key not in invalid}


def finish(conn, reservation, status, sent):
    if not sent:
        conn.execute("DELETE FROM pool_calls WHERE reservation=?", (reservation,))
    else:
        conn.execute(
            "UPDATE pool_calls SET finished=?, rejected=? WHERE reservation=?",
            (time.time(), status in (401, 402, 403, 429), reservation),
        )


def available(conn, pool, limit, active, *, window_wait=False):
    now = time.time()
    if (
        not limit
        or (not limit.get("local_policy") and not 0 <= now - limit["observed_at"] < 300)
        or active >= limit["width"]
    ):
        return False
    if conn.execute(
        "SELECT 1 FROM quota_reservations WHERE quota_identity=? AND status='UNKNOWN_OUTCOME'",
        (pool,),
    ).fetchone():
        return False
    # A call counts through completion plus 60s, even after lifecycle release.
    # A hard rejection requires a newer reviewed allocation, never a timer retry.
    recent, spent, blocked, in_flight = conn.execute(
        "SELECT count(*) FILTER (WHERE finished IS NULL OR finished >= ?), "
        "count(*) FILTER (WHERE finished IS NULL OR finished >= ?), "
        "count(*) FILTER (WHERE (rejected AND finished >= ?) OR (finished IS NULL AND status != 'RESERVED')), "
        "count(*) FILTER (WHERE finished IS NULL) "
        "FROM pool_calls JOIN quota_reservations ON reservation=id WHERE pool=?",
        (
            now - limit.get("window_seconds", 60),
            now - limit.get("window_seconds", 60) if limit.get("local_policy") else limit["observed_at"],
            limit["observed_at"],
            pool,
        ),
    ).fetchone()
    return (
        not blocked
        # ``active`` contains unclaimed reservation exposure except the caller
        # currently being considered.  A pool call replaces its reservation,
        # so count it once for width admission.
        and in_flight + active < limit["width"]
        and (recent + active >= limit["rpm"] if window_wait else recent + active < limit["rpm"])
        and spent + active < limit["remaining"]
    )
