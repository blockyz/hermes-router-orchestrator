[Contract](PRODUCT_CONTRACT.md) · [Status and scope](PROJECT_STATUS.md)

Dated observations below are historical, not current route authority or acceptance.

# When is the managed path worth using?

Advanced Router & Orchestrator is an optional policy-driven execution layer for Hermes. Use it when **which work may run, what counts as done, and when to stop** matter more than a fluent answer. The goal is to use available models effectively, not to use more of them.

Suppose an edit must pass your examples before someone writes a summary. The first candidate fails. A tool reports the failing case without changing the file. The worker corrects it; the host tests the final code and checks saved bytes. Only then does the next worker receive the accepted response. If its provider rejects the request for insufficient quota, an authorized alternative can take the same task. If the connection disappears with an uncertain result, you get a hold, not another attempted edit. See [the reproducible examples](../desktop_router/test_managed.py). They use controlled responses, not a quality comparison.

## Compared with a professional Hermes Skill

| Category | What the developer gets |
|---|---|
| Native capability | Hermes already understands instructions, calls tools, supports delegation and can run work concurrently. A good Skill can specify sensible decomposition, model preferences, tests and a reporting format. Existing host approval controls still matter. |
| Managed integration | One explicit turn submits a graph. The local adapter carries accepted inputs and tool observations; the configured Main can serve as a separate worker, not a recursive planning turn. Operators review the existing registry rather than choosing a model in every prompt. |
| Enforceable product guarantee within this path | Rejected prerequisites cannot feed dependent tasks. A model cannot grant itself capacity or change a check. An unverified tool route cannot execute a workspace contract. Reservations share pool identity. A failed join prevents success even if each child passed. Ambiguous dispatch is not automatically replayed. Unknown token totals stay unknown. |

These controls apply to checked calls, not every possible host action. A professional Skill plus equivalent custom code could implement them too. The reason to adopt this repository is to reuse inspectable controls, receipts and negative tests, not to acquire a unique ability to spawn agents. `test_recovery_chain` checks one call on first success and three distinct attempts after two rejections. `test_fan_in` uses a barrier, not an optimistic time estimate. Neither proves lower production latency.

## Costs and limits

Free-provider users benefit most when several routes have different restrictions and a failed attempt would otherwise burn scarce shared capacity. Internal slots are not provider RPM. You still own proxy mappings, capability evidence, freshness, trust in the planner and approval of every workspace. The profile ledger, worker startup and repeated context have costs. A wrong or incomplete oracle can accept the wrong result. A correct open-ended answer cannot be judged automatically here. Keep open-ended work in the managed Hermes lifecycle; label unverified results honestly. Do not install for general shell automation.

First try the [offline host smoke](../desktop_router/README.md), then inspect the receipt and change one required expected value in a disposable fixture. Managed graphs and bounded correction are implemented and tested; prior live evidence covers a single bounded response only. Real mixed-provider reliability, interactive planning quality, quota savings and comparative advantage are unmeasured. Automatic qualification and arbitrary repository access are unsupported.

## Accepted Outcome Efficiency

Token reduction and execution waste reduction differ. More tokens can be worthwhile if they prevent a false success. Compare parent acceptance and first-attempt success, time, model calls, recovery, blocked tasks, duplicate effects, incorrect claims, policy violations, overhead and missing data together. **Tokens per accepted parent = total observed tokens across all runs / accepted parents**, including spend on failed runs. Undefined with no successes; incomplete coverage is not an actual total. See the [validation protocol](PRODUCT_VALIDATION_PROTOCOL.md). Never feed this measure to Scheduler or model scoring.
