> Historical release crosswalk retained below; not current gates.

# CLI release gates — 2026-12-30

This is a capability crosswalk, not a count of passed catalog scenarios. The owner requires CLI/CMD only; no Desktop test is authorized. Source is the canonical checkout on master, implementation baseline39132db plus reviewed completion changes. Owner-authorized policy publication03a7ad3 is verified on origin/master; implementation d461934c3d31da99ac0ec25e2f7492a664ecb9ae is also pushed and remote-verified after final gates.

|Required behavior|Concrete evidence|Boundary / remaining gap|
|---|---|---|
|Simple optional Main answer|Host direct-answer regressions and installed offline Host smoke|Controlled; prior CLI17 direct result historical|
|Single Agentic project edit with tools|Live Run c0beab564ee0c7800eb0b1bbf1b600c6a12efdad48e0093eeb789691f5806001, checked edit and independent verifier|Live prior tree; project staging is not an OS sandbox|
|Several independent outcomes|Live Run0e7679379929fb8a7e703ebf225604a82a66bb81bca4ded7a82944797d0e769c, two accepted children102tokens and validated exact delivery|Pool concurrency1; not overlap proof|
|Contract-bound accepted aggregation|Independent P2 reproduced/repaired; join-contract-final.xml full929+3; final-tree live Run0e7679…769c|Checked invocation retained separately, fingerprint/order/normalization/expected output verified|
|Dependency and mixed execution modes|desktop_router/test_managed.py workspace chain, test_project.py lifecycle; hybrid-controlled.xml61passed|Live hybrid Run32cfccce…625ff timed out after possible send; dependent blocked, UNKNOWN exposure retained; no replay|
|Specialist failure → eligible alternative → session Main|desktop_router/test_routing.py::test_server_recovery statuses500/503; grants/settlement/receipts and Main-last assertions|Controlled transport, not observed live provider outage chain; do not manufacture a provider failure|
|UNKNOWN containment, no replay|test_receipt_loss, host delivery fault matrix, installed offline smoke|Controlled failures plus actual live hybrid UNKNOWN containment; prior NULL reports preserved; ledger16CONSUMED+1UNKNOWN_OUTCOME|
|Capacity/queue/RPM/shared quota|width_queue, capacity-release race regression, local rolling-policy and scheduler concurrency tests|No measured sustainable upstream >=5RPM or remaining account headroom; documentary rate is not account balance|
|On-demand durable model reporting|Four fresh CLI worker processes inspect/latest/evidence/inventory against real accepted Run; report exact match and registry unchanged|Post-process reporting proven; no scores updated|
|Operator preference/version/rollback/revocation|tests/test_intelligence_flow.py; tests/test_model_intelligence_e2e.py; workflow tests; operator-controls.xml39passed|Controlled operator console and routed runtime, no production activation|
|Independent review|sa-0-dfcb1852 found one P2, repaired and regression verified; no hook finding|Latest sol xi boundary review found no concrete remaining defect,76focused tests passed; separate usability review found terminal diagnostic misclassification, repaired with RED/GREEN|
|Initial provider assessment|27 supplied providers, static documentary JSON and report|No new provider tests, no auto-rescoring; incomplete capability remains explicit|
|Reproducible installation|desktop_router/install.py, cli_acceptance.py, installed offline Host smoke exit0|Fresh disposable-home install and bundled installed-Host offline smoke passed; normal profile not activated. Both installers now include the exact trusted operator console and adjacent runtime; isolated installed approval/activation/rollback and refusal controls pass|
|Formal models|Five finite historical TLC checks recorded in checkpoint|Bounded state exploration, not proof of Python/SQLite/upstream|
|Full regression|master-final.xml967tests +3subtests247.98s; Ruff, configured Mypy64 plus MI worker, compileall passed|Final reviewed diagnostic repair included; subsequent changes are docs only|

## Publication policy

Implementation/publication follows the owner's 2026-12-30 acceptance of provider-unavailable limitations in PRODUCT_CONTRACT.md. Principal132-scenario catalog, S01–S45 historical scenarios and capability gates remain separate inventories; no inferred mapping, renumbering or manufactured live PASS. Live hybrid success, actual provider fallback/overlap and upstream capacity qualification are explicitly deferred when access is unavailable; they do not halt offline implementation or publication. Existing UNKNOWN exposure remains preserved and unreplayable. Finish repository defects, deterministic checks, packaging and operator workflows before publishing to origin/master. Production activation is separate and not authorized. Preserve retired routes, protected OAuth/XAI, credentials, historical effects and the current session Main. No automatic empirical promotion.