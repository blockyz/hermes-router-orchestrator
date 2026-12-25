# M3: native call proven, final environment verification partial

On Windows Desktop 1.1.1, use only fresh, absent m3proof paths. The tested checkout is X:/hermes-native-m3. Snapshot default config hash and plugin inventory; do not edit default config. Install plugin.js in desktop-plugins/m3proof. Under profiles/m3proof create config.yaml with this JSON subset of YAML:

```json
{"plugins": {"enabled": ["m3proof"]}, "model": {"default": "fixture", "provider": "custom", "base_url": "http://127.0.0.1:1/v1"}, "fallback_providers": []}
```
Place backend.py as plugins/m3proof/__init__.py in that disposable profile with plugin.yaml:

```yaml
name: m3proof
version: 1.0.0
description: One local fixture request
provides_hooks: [pre_tool_call]
```
Use the active Desktop command palette, filter m3, invoke M3 Run once. Reopen the palette for the matching result. Sessionless dispatch returned not_found; the recorded success uses a hidden GUI session on the test profile, no prompt. Preserve only trace.jsonl from that profile. Check all three registrations disposed and absent, remove the new UI directory and verify the command disappears. After confirming only the disposable session exists, remove that profile via `hermes profile delete m3proof --yes`. Compare default hashes and check processes. Never retry a dispatched call. Tests: `python -B -m unittest staging.m3.test_native -v` (includes a separate payload test, not native proof).

The approval and grant are test fixtures, not a human approval dialog. The worker audit covers the adapter process, not all traffic from a shared Desktop. Original hashes matched at cleanup; a subsequent unrelated plugin toggle was observed and not reversed. No provider or plugin functional probes against external services.
