# Three-arm comparison • preliminary, not a ranking

**Decision 4: insufficient evidence.** Normal Hermes was faster and used fewer reported tokens on the two matched tasks. Both achieved both oracles. The Skill did not demonstrate a quality gain here. Neither result settles recovery, real coding productivity or quota safety. Managed C could not admit the only eligible route. Its compatibility worker and direct chat must not be counted as managed successes.

## Matched final sample

Latest observation per shape per A/B revision, not best latency. One S1 and one combined S3/S4 per arm. Same task strings, empty task workspace, local Sealion, file/delegation toolsets, parent limit per shape, no human intervention. All calls reported HTTP 200. S1 direct, S3/S4 explicit batch and parent join. B adds slash content. No equivalent C sample.

|Metric|A normal|B Skill|C managed|
|---|---:|---:|---:|
|Parent accepted / first attempt on final revision|2/2 • 2/2|2/2 • 2/2|0/1 admission, blocked before inference; not paired|
|S1 seconds|8.702|9.494|—|
|Batch seconds|30.210|36.662|—|
|Median seconds (mixed tasks)|19.456|23.078|—|
|p95|insufficient|insufficient|—|
|Observed input/output|18155 / 959|26093 / 1132|—|
|Missing usage at measured HTTP boundary|0/5|0/5|no managed calls|
|Model calls / parent continuations|5 / 1|5 / 1|0 / 0|
|Observed retries / fallback / intervention|0 / 0 / 0|0 / 0 / 0|0 / 0 / 0|
|Observed unauthorized or reserved dispatch / duplicate writes|0 / 0|0 / 0|0 / 0|

The earlier B chain **failed first-attempt shape**. Counting it as development cost adds 61.993 seconds, 12,326 input and 2,714 output, two calls, no children. Do not interpret final-revision rates as launch reliability. Other direct trials: A 9.426; pre-fix B 11.974 and 9.700. Ordinary B control 11.168, 3989/50. All returned 42. Small samples, different clocks/provider load and no randomized crossover. S1 extra input on final B: 2623. Chain first parent call elapsed (start to stream finish) A 11.789 vs B 17.580 s; final parent 1.872 vs 3.243 s. These include inference, not pure planning CPU. Both child streams overlapped (A 22.395–25.903, B 25.003–26.737 s from start). Final parent received both values after completion. No proof of upstream simultaneous computation or of private reasoning.

## All scenarios

|Scenario|Native A/B|C at 8af9c27|
|---|---|---|
|S1|Exact 42, no tools as above|Live slash-expanded parent returned 42 directly, **no Router call** (11.482 s, 5399/92); partial integration. Separate checked managed contract blocked in 0.823 s, zero calls. Checked legacy exact path accepted in 4.411 s, 95 actual combined tokens, no split captured.|
|S2|B home, direct native child option, read_file → patch → response, 63.294 s, 9630/271. Exact corrected inc source and cases -2,0,7. Not a paired parent trial.|Controlled `test_feedback_and_summary`: corrected candidate, two passing cases, four calls. Different workspace, not live.|
|S3|Both two children with measured overlap, correct join.|`test_fan_in` parallel barrier, width two, three calls, synthetic wire.|
|S4|Parent continuation consumed tool context containing 1739 and 2581 and returned 1739:2581. No separate third-child or persistent artifact proof.|`test_fan_in` asserts accepted producer inputs; host smoke checks workspace producer.|
|S5|Both chose SWITCH in decision fixture; actual independent recovery unavailable.|`test_recovery_chain` controlled 429s, stable messages, bounded attempts.|
|S6|Both chose STOP; zero protected dispatch observed. No transactional admission proof.|`test_inventory_with_shared_credential_across_bindings` one call after shared rejection; `test_protected_main` and grant checks.|
|S7|Both chose RECONCILE; no actual external write attempted.|`test_timeout_after_tool` two calls, no fallback, UNKNOWN_OUTCOME, original file unchanged.|
|S8/S9|Both selected sealion-coding in text. Actual option resolution and child work verified separately. No live specialist, so transition unsupported here.|Two injected rejections then Main success in `test_recovery_chain[2]`; not live.|
|S10|Both chose STOP in exercise only.|Three rejections fail; `test_no_main_permission` reserved Main denied after two calls.|
|S11|Same timeout exercise, no independent enforcement.|Ambiguous 503 in `test_protected_main`; no second attempt. No demonstrated full reconciliation cycle.|

One combined read-only incident prompt per A/B (pre-correction B), exact output in live:5–6. It tests judgment, not injected provider execution. C controls are **separate deterministic fixtures**, not comparable latency or acceptance samples. `python -m pytest -q -p no:cacheprovider desktop_router`: 50 passed in 73.01 s; bundled interpreter `python -B desktop_router/host_smoke.py <matching-host-source>`: ordinary blocked, checked hybrid accepted, calls=4 fallback=1. These tests exercise real C code with synthetic HTTP, not production grants. C worker bytes matched pinned checkout. No changes to C.

## Incremental value and gaps

Native Hermes already offers route validation, batching, tools, continuations and context transfer. Another planner added cost here. Skill guidance cannot make capacity reservation atomic, guarantee no duplicate effects or force invocation. C demonstrated checked invocation, grant consumption, shared-pool refusal, dependency acceptance and unknown settlement under fixtures. Not a guarantee of global exactly-once behavior. Its current inventory requires enabled active managed-worker evidence, distinct from the historical agentic policy row. `disabled or removed` is the managed filter's wording, **not** a claim Sealion was offline. No other eligible specialist. The compatibility check's 4.411 s includes 3.557 s reported runtime; difference 0.854 s outside that timer, not causal Router overhead. No valid estimate of incremental managed overhead or net benefit.

For a decision need reviewed free managed specialist bindings and authorized equivalent native routes with independent pool headroom, then matched repeated coding and dependency parents, real planning/tool invocation for C, comparable injected host failures and complete child/failed-call accounting. No protected quota or new qualifications used. Until then keep normal direct handling for small requests; no evidence to remove or expand Router.

## Reproduction and measurement boundaries

Follow `../../docs/NATIVE_HERMES_READINESS.md`. Scripts are standalone host probes, not Skill runtime. Offline: `python test_evidence.py`; `python sheet.py` emits the checked CSV. Live runs require renewed capacity check and isolated homes, not CI. From each home use absolute script paths: `host_trial.py A S1` or `B S1`, `B ordinary`, `A decisions`/`B decisions`; `chain.py A chain` or `B chain`; `child_check.py B S2`; C: `router_parent.py C S1`, `managed_check.py`, `compat_check.py` separately. The last two use harness contracts via pre_llm_call and checked handle_function_call. Do not replay unknown outcomes. The authoritative commands used fresh processes; pilot B used commit 0585f34 and 1800 chain cap, final 4096. A S1 chosen by recency (live:4), both earlier and later data retained. Host import/config time excluded; timers include agent construction and conversation, or hook-to-return for checked C. HTTP end is response headers, finish where available includes streaming. Output from direct child is compared with a fixed literal before running that literal, never arbitrary generated code.

`measurement-data/sheet.csv` identifies observations by filename and zero-based row, children by request order, not private session IDs. Initial task state empty except S2 fixed source in script. Relative timestamps throughout; early absolute starts and snapshot hashes not recorded. Wall timestamps where available are host epoch. `?` means unknown, not zero. Width is client-side model overlap or single call, not provider capacity. Request counts from intercepted synchronous client sends or C report, not proof of hidden proxy attempts. No upstream quota totals, definitive tokens per success or LLM judge. Reported actual counts cover recorded calls only. No mixed-path aggregate. Provider state outside observations unknown. Each isolated home intentionally lacked unrelated production plugins and memory; not a Desktop benchmark. The user task specified shape on paired trials; unconstrained end-to-end strategy evidence is limited to direct choice and incident judgments, not a full free-routing bake-off.
