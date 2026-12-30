"""Request-scoped, explicitly authorized synchronous tools and conversation state."""
import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .contracts import TaskContract

_TYPES = {"integer": (int,), "number": (int, float), "string": (str,), "boolean": (bool,)}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate argument")
    return obj


@dataclass(frozen=True)
class Tool:
    description: str
    parameters: dict[str, str]
    handler: Callable[..., Any]

    def schema(self, name: str) -> dict:
        if not name or not callable(self.handler) or not self.description or any(
                not k or v not in _TYPES for k, v in self.parameters.items()):
            raise ValueError("Invalid host definition")
        return {"type": "function", "function": {"name": name, "description": self.description,
                "parameters": {"type": "object", "additionalProperties": False,
                               "properties": {k: {"type": v} for k, v in self.parameters.items()},
                               "required": list(self.parameters)}}}

    def parse(self, raw: str) -> dict:
        args = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(args, dict) or args.keys() != self.parameters.keys():
            raise ValueError("Missing or unexpected argument")
        for k, v in args.items():
            if type(v) not in _TYPES[self.parameters[k]] or isinstance(v, float) and not math.isfinite(v):
                raise ValueError("Invalid argument type")
        return args


class Conversation:
    def __init__(self, task: TaskContract, registry: dict[str, Tool], inputs: list[dict]):
        self.tools = {name: registry[name] for name in task.tools}
        self.schemas = [tool.schema(name) for name, tool in self.tools.items()]
        self.limit: Any = (task.constraints or {}).get("max_iterations", None if task.tools else 1)
        if type(self.limit) is not int or self.limit <= 0:
            raise ValueError("Explicit positive max_iterations required for tools")
        self.history: list[dict] = []
        if inputs:
            self.history.append({"role": "user", "content": json.dumps({"inputs": inputs})})
        self.remaining: int | None = None
        self.seen: set[str] = set()
        self.truncated = False

    def prepare(self, result):
        """Validate the entire batch without mutating conversation state."""
        seen = self.seen.copy()
        calls = result.tool_calls
        if not isinstance(calls, list) or not calls or result.finish_reason != "tool_calls":
            raise ValueError("Invalid tool response")
        batch = []
        for call in calls:
            ident, fn = call["id"], call["function"]
            if (call["type"] != "function" or not isinstance(ident, str) or not ident.strip()
                    or ident in seen or not isinstance(fn["arguments"], str)):
                raise ValueError("Invalid tool call")
            seen.add(ident)
            name = fn["name"]
            if not isinstance(name, str) or not name.strip():
                raise ValueError("Invalid tool name")
            tool = self.tools[name]
            batch.append((ident, name, tool, tool.parse(fn["arguments"])))
        return batch

    def executable(self, result) -> bool:
        try:
            return bool(self.prepare(result))
        except (TypeError, ValueError, KeyError, RecursionError):
            return False

    def execute(self, result, boundary, stopped, events):
        batch = self.prepare(result)
        self.seen.update(item[0] for item in batch)
        self.history.append({"role": "assistant", "content": result.content, "tool_calls": result.tool_calls})
        for ident, name, tool, args in batch:
            event = {"id": ident, "name": name, "status": "blocked"}
            events.append(event)
            if stopped():
                raise ValueError("Cancelled")
            boundary.authorize_tool()
            event["status"] = "failed"
            content = json.dumps(tool.handler(**args), allow_nan=False)
            event["status"] = "completed"
            self.history.append({"role": "tool", "tool_call_id": ident, "content": content})
