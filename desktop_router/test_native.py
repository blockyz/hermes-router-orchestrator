import time
import unittest
from unittest.mock import Mock


class Native(unittest.TestCase):
    def test_explicit_only(self):
        from desktop_router import register

        ctx = Mock()
        register(ctx)
        hooks = {c.args[0]: c.args[1] for c in ctx.register_hook.call_args_list}
        turn = hooks["pre_llm_call"]
        check = hooks["pre_tool_call"]
        args = {"task": "code", "contract": {"expected": "a"}}
        ids = {"session_id": "s", "turn_id": "1", "tool_call_id": "call"}
        self.assertIsNone(turn(user_message="code", **ids))
        self.assertIsNone(check("read_file", {}, **ids))
        self.assertEqual(check("advanced_router_run", args, **ids)["action"], "block")
        turn(user_message="/advanced-router-orc --auto code", **ids)
        self.assertIsNone(check("advanced_router_run", args, **ids))
        self.assertEqual(check("advanced_router_run", args, **ids)["action"], "block")

    def test_checked_runtime(self):
        import json
        import os
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        from desktop_router.worker import execute
        from orchestrator.cliproxy_adapter import HttpResponse
        from router import registry

        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ):
            base = Path(tmp)
            catalog = base / "registry.json"
            row = {
                "model_id": "sealion coding",
                "provider": "sealion",
                "usage_mode": "agentic",
                "verification_status": "verified",
                "capacity": {
                    "observed_at": int(time.time()),
                    "remaining": 10,
                    "rpm": 10,
                    "concurrency": 2,
                    "source": "fixture",
                },
                "enabled": True,
                "evidence_source": "fixture",
                "agentic": True,
                "shared_quota_group": "sealion",
            }
            catalog.write_text(json.dumps({"models": [row]}))
            cfg = base / "config.yaml"
            cfg.write_text("{}")
            wire = Mock()
            wire.post.return_value = HttpResponse(
                200,
                {},
                json.dumps(
                    {
                        "choices": [
                            {"message": {"content": "ok"}, "finish_reason": "stop"}
                        ]
                    }
                ).encode(),
            )
            args = {"task": "test", "contract": {"expected": "ok"}}
            with patch.object(registry, "ROUTER_DB", str(base / "test.db")):
                out = execute(args, base, catalog, cfg, {"sealion coding"}, wire)
                self.assertEqual(out["status"], "SUCCEEDED", out)
                self.assertEqual(out["output"]["token_usage"]["accounting"], "UNKNOWN")
                self.assertEqual(out["output"]["acceptance_outcome"], "passed")
                self.assertEqual(
                    json.loads(wire.post.call_args.args[2])["messages"],
                    [{"role": "user", "content": "test"}],
                )
                row["usage_mode"] = "disabled"
                catalog.write_text(json.dumps({"models": [row]}))
                with self.assertRaises(ValueError):
                    execute(args, base, catalog, cfg, {"sealion coding"}, wire)
                wire.post.assert_called_once()
