"""Read-only replacement for the external sync script's eligibility step."""

from .liveness import live, snapshot, sync_options


def eligible_routes(registry):
    state = snapshot()
    options = sync_options(state.get("options", {}), state)
    result = []
    names = set()
    for row in registry["models"]:
        name = row["route_name"]
        if name in names:
            raise ValueError("Ambiguous option")
        names.add(name)
        model = row["model_id"]
        provider = row.get("provider")
        if (
            not row.get("removed")
            and row.get("usage_mode") in ("agentic", "hybrid")
            and options.get(name) == model
            and live(state, provider, model)
        ):
            result.append({"name": name, "provider": provider, "model": model})
    return result
