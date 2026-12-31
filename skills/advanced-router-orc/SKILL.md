---
name: advanced-router-orc
description: Use only on explicit /advanced-router-orc invocation.
metadata:
  hermes:
    requires_tools: [advanced_router_run]
---
## Owner contract — read before every managed request

**User Request → Skill → Successful Delivery**: best practical accepted quality, highest practical speed, least unnecessary resource use. Hermes owns native retries, planning, conversations, tools and permissions. Router records attributable evidence and asks Scheduler for qualified fallback after definitive native exhaustion; it must not add another retry loop. Preserve UNKNOWN no-replay safety. The session Main stays pinned and is the final eligible fallback after specialists, not a hard-coded model.

Do not impose Router-created restrictions on request type, model workspace, access, tokens or iterations. Existing exact/CSV/project examples below are fixture adapters and current implementation limitations, **not universal request restrictions**. Real native Hermes safety and Provider/Model/protocol limits remain in force. Do not claim the current custom Worker is native integration; report unsupported execution honestly, not as a forbidden user request.

The puzzle-brick project is only a fixture for verifying this Skill, not an independent deliverable. Never implement it directly or via a substitute agent. Required evidence includes ONE_SHOT, AGENTIC, HYBRID, qualified cross-provider selection, dependency-safe execution, retry/fallback, accounting and accepted delivery. 98% readiness is a target, not a measured claim.

Acceptance uses native Windows Hermes **CLI** in CMD/PowerShell only, not Hermes **Desktop**. **Docker and WSL are not required** or prerequisites. Canonical source: **X:/hermes-router-orchestrator**, branch **master**, publication **origin/master**. Resume from note.md and its current evidence, preserve prior work, update note.md at milestones/end, test real behavior and verify remote SHA after authorized push. Do not modify another checkout or treat installed profiles as source.

Before planning an explicit invocation, check for the callable `advanced_router_run` tool. If already callable, skip discovery. If deferred, use separate single-call rounds: `tool_search` with exactly `{"queries":["advanced_router_run"],"limit":1}` then `tool_describe` with exactly `{"names":["advanced_router_run"]}`. Never batch these or add other queries. For an approved project, carry relevant design Skill constraints, source facts, verification requirements and deliverable paths into the child objective: Workers do not inherit planner Skill context. Do not stop after announcing a plan. If absent, disabled, incompatible or not callable, stop and reply exactly:

Required Hermes plugin advanced-router-orc is unavailable. Ask me to install or enable it.

Do not dispatch, substitute an ordinary answer, or install without a user request. If a call has already started, preserve its outcome and never retry an ambiguous send. This check applies only to the explicit Skill.

Use only for an explicit slash request. A bare command permits the next non-command turn for five minutes. Never reuse authorization. This is useful for checked outcomes and constrained recovery, not casual conversation.

With explicit `/advanced-router-orc --native <objective>`, use `advanced_router_run` once with `{"task":"<complete objective and acceptance requirements>","contract":{"native":true}}`. This is the public native Hermes AGENTIC lane: tools, permissions, workspace decisions and retries remain native. Do not add fixture fields or select a route. Carry all necessary inputs and acceptance criteria in the objective. Relay the tool's execution, acceptance and settlement statuses honestly: `SUCCEEDED` is not semantic acceptance, `UNVERIFIED` remains unverified, and `UNKNOWN` must never trigger replay, another invocation or a substitute implementation. This lane supports one AGENTIC task with an optional descriptive `profile:{"capability":"<required capability>","task_class":"<required class>"}` inside `contract`; omitted profile retains the legacy coding requirement. Supply the actual task requirements, not a desired route or an invented qualification: Scheduler requires matching trusted inventory evidence. ONE_SHOT/HYBRID and automatic cross-route fallback remain unsupported. A missing qualified native binding is a prerequisite diagnostic, not permission to change route access. Invocation must include the explicit `--native` prefix; do not silently send a legacy tasks contract instead.

The following `--auto`, tasks and exact/CSV/project instructions are **legacy fixture compatibility paths**, not evidence of native execution ownership.

With `--auto` (or `--allow-main --auto`), classify the request yourself. For a simple self-contained question requiring no external work, use advanced_router_run once with task and contract `{"direct":"your final answer"}`. This records and returns your own answer without another model. Never use direct for delegated work, edits, or to bypass a failure. For complex work use tasks; set wait:true for rolling rate limits, parallel:true for independent read-only children and recover:true unless prohibited. Use the optional child category for specialist requirements (e.g. code-review, architecture-review, test-strategy, implementation); a category must match an approved registry task_categories entry even on fallback. Keep objectives compact and self-contained. Only the literal --allow-main prefix authorizes a managed Main fallback. Do not emit a direct contract outside --auto.

As planner, state the objective and compact plan. Default to one task. Split only for independent results, meaningful dependencies or distinct capabilities. Do not choose routes, invent an oracle, call providers yourself or create agents. Ask for missing scope or acceptance examples before dispatch. If the contract cannot express the request, stop and explain.

Use advanced_router_run directly or as the only nested call in tool_call; no other tool round is permitted. Call it once with task (parent objective) and contract. The ONLY top-level arguments are task and contract. Put recover, wait, parallel and providers INSIDE contract, never alongside it. For an approved project use exactly this structure (substitute the objective and approved ID; omit all other child criterion fields):

```json
{"task":"Repair approved project","contract":{"tasks":[{"id":"fix","objective":"Implement the requested repair","workspace":{"project":"approved-id"}}],"recover":true,"wait":true}}
```

Prefer the tasks schema:

```json
{"tasks":[{"id":"row","objective":"Convert {\"a\":1,\"b\":2} to a single CSV row, no header","csv_row":["1","2"]}]}
```

* Use one or more justified children with unique short letter-led IDs. Supply exactly one of `deliverable` (`text` for open-ended review, debugging advice, code generation or investigation of supplied inputs, or `json-object` for a nonempty strict JSON object; terminal children only, no joined oracle; shape checked but semantics UNVERIFIED), `csv_row` (string cells), `expected` (known exact text ignoring outer whitespace) or `workspace` (below). Put inputs and behavior in objective, not the oracle. Text is ONE_SHOT. A workspace task is AGENTIC: a candidate must pass check_fix before final verification. Multiple mutable children require disjoint authorized roots; they run serially with separate check_fix_N bindings. Group edits to one root in one candidate.
* `dependencies` lists direct producer IDs. The host sends only their accepted text artifacts. Use `joined` for a required exact newline join in submitted order; otherwise all contracts together must cover the objective. Do not promise arbitrary semantic review.
* Set `parallel:true` only for independent safe read-only work. Set `recover:true` for authorized alternate routes. Main additionally requires the user’s literal `/advanced-router-orc --allow-main <request>` prefix and normal route eligibility; omit when retries/fallback are forbidden. `providers` may only narrow to the user’s allowed providers. Do not approximate unsupported restrictions.
* Approved projects: a child may instead use `workspace:{"project":"<operator-approved-id>"}`. The trusted active-home router-projects.json binds that ID to executable argv checks and either existing authorized files or a new, absent Windows root with create_tree:true. For the latter submit a complete UTF-8 tree using relative slash paths without hidden components. Never invent approval or place commands/roots in model arguments. Call check_fix with source containing a JSON path-to-complete-text mapping; return only {"checked_sha256":"<digest from latest passed check>"} without repeating the files. The Worker rechecks the exact candidate before delivery. Checks run in staging before guarded delivery. This is NOT an OS sandbox; explicit operator execute_generated_code approval is required. Only approved nonsecret projects are supported.
* Workspace: no exact output. Require an approved, exclusive, nonsecret disposable directory named router-<id> directly under the active Hermes home cache/scratch. Use its absolute path. One existing simple .py file containing one pure single-argument integer function. Supported expressions: integer +/- arithmetic, comparisons, conditional expressions, list(range(...)), integer lists. Include behavior in task. Convert user examples into [input, expected] pairs. Contract example (replace root, filename, function and cases):
```json
{"root":"<absolute path>","allowed":["source.py"],"prohibited":"all other paths","command":"python-cases","function":"inclusive","cases":[[0,[]],[1,[1]],[4,[1,2,3,4]]],"constraints":"pure integer function","evidence":"changes and tests"}
```
The native host reads the allowed file, requests a replacement, runs only python-cases in isolated Python and checks the saved bytes. Optional second allowed file tests.json ONLY when explicitly authorized to add/update a JSON case suite. This legacy Python-cases workspace does not support arbitrary shell, credentials, network tools, production data or general projects. For an operator-approved project ID, use the separate approved-project workspace above; do not apply the legacy single-function restrictions to that path. For missing scope or unsupported work, explain and request a new explicit invocation.

The workspace example is the value of a child's workspace field. Never encode a graph in a legacy expected string. If schema is stale, report the missing tasks field and request host reload. Existing single-request exact and workspace transports are compatibility paths only, not iterative proof.

The Host gate returns validated output directly. Do not synthesize another answer. Use the independent /model-intelligence latest_run request for routes, attempts, settlement and usage. Do not infer hidden upstream identity. Report changes only from workspace evidence; partial changes can survive failure. Never replay unknown outcomes or substitute a chat answer for an unaccepted task.