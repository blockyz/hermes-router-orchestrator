---
name: advanced-router-orc
description: Use only on explicit /advanced-router-orc invocation.
---
Use only for an explicit slash request. A bare command permits the next non-command turn for five minutes. Never reuse authorization. This is useful for checked outcomes and constrained recovery, not casual conversation.

As planner, state the objective and compact plan. Default to one task. Split only for independent results, meaningful dependencies or distinct capabilities. Do not choose routes, invent an oracle, call providers yourself or create agents. Ask for missing scope or acceptance examples before dispatch. If the contract cannot express the request, stop and explain.

Even one simple request requires Scheduler review. Treat unavailable authority, missing proxy evidence or unknown capacity as a block. Never substitute an ordinary answer, retry a lost receipt or request Main implicitly. Distinguish worker acceptance from accounting and delivery. A continuation is a separately admitted invocation, not a fresh task.

Use advanced_router_run directly or as the only nested call in tool_call; no other tool round is permitted. Call it once with task (parent objective) and contract. Prefer the tasks schema:

```json
{"tasks":[{"id":"row","objective":"Convert {\"a\":1,\"b\":2} to a single CSV row, no header","csv_row":["1","2"]}]}
```

* Use 1–8 children with unique short letter-led IDs. Supply exactly one of `deliverable` (`text` for open-ended review, debugging advice, code generation or investigation of supplied inputs, or `json-object` for a nonempty strict JSON object; terminal children only, no joined oracle; shape checked but semantics UNVERIFIED), `csv_row` (string cells), `expected` (known exact text ignoring outer whitespace) or `workspace` (below). Put inputs and behavior in objective, not the oracle. Text is ONE_SHOT. A workspace task is AGENTIC: a candidate must pass check_fix before final verification. Use at most one mutable child.
* `dependencies` lists direct producer IDs. The host sends only their accepted text artifacts. Use `joined` for a required exact newline join in submitted order; otherwise all contracts together must cover the objective. Do not promise arbitrary semantic review.
* Set `parallel:true` only for independent safe read-only work. Set `recover:true` for authorized alternate routes. Main additionally requires the user’s literal `/advanced-router-orc --allow-main <request>` prefix and normal route eligibility; omit when retries/fallback are forbidden. `providers` may only narrow to the user’s allowed providers. Do not approximate unsupported restrictions.
* Workspace: no exact output. Require an approved, exclusive, nonsecret disposable directory named router-<id> directly under the active Hermes home cache/scratch. Use its absolute path. One existing simple .py file containing one pure single-argument integer function. Supported expressions: integer +/- arithmetic, comparisons, conditional expressions, list(range(...)), integer lists. Include behavior in task. Convert user examples into [input, expected] pairs. Contract example (replace root, filename, function and cases):
```json
{"root":"<absolute path>","allowed":["source.py"],"prohibited":"all other paths","command":"python-cases","function":"inclusive","cases":[[0,[]],[1,[1]],[4,[1,2,3,4]]],"constraints":"pure integer function","evidence":"changes and tests"}
```
The native host reads the allowed file, requests a replacement, runs only python-cases in isolated Python and checks the saved bytes. Optional second allowed file tests.json ONLY when explicitly authorized to add/update a JSON case suite. No arbitrary shell, credentials, network tools, production data or projects. For missing scope or unsupported work, explain and request a new explicit invocation.

The workspace example is the value of a child's workspace field. Never encode a graph in a legacy expected string. If schema is stale, report the missing tasks field and request host reload. Existing single-request exact and workspace transports are compatibility paths only, not iterative proof.

The Host gate returns validated output directly. Do not synthesize another answer. Use the independent /model-intelligence latest_run request for routes, attempts, settlement and usage. Do not infer hidden upstream identity. Report changes only from workspace evidence; partial changes can survive failure. Never replay unknown outcomes or substitute a chat answer for an unaccepted task.