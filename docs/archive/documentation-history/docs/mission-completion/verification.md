# Local verification ledger

Windows, Python 3.14. Combined JUnit case keys (classname, name) across the successful suite and affected rerun, grouped by module. 771 + 56 − 49 overlapping = 778; 3 subtests not counted separately. Same size as final collection. No production logs, full JUnit paths or environment dumps included.

|Suite|Unique cases|
|---|---:|
|desktop_router.test_managed|29|
|desktop_router.test_native.Native|2|
|desktop_router.test_workspace|19|
|orchestrator.tests.test_acceptance_adversarial|96|
|orchestrator.tests.test_acceptance_properties|3|
|orchestrator.tests.test_aggregation|23|
|orchestrator.tests.test_cliproxy_adapter|17|
|orchestrator.tests.test_durable_idempotency|23|
|orchestrator.tests.test_execution_trace|41|
|orchestrator.tests.test_integration_e2e|12|
|orchestrator.tests.test_integration_findings|19|
|orchestrator.tests.test_legacy_migration|13|
|orchestrator.tests.test_operational_e2e|8|
|orchestrator.tests.test_orchestrator|128|
|orchestrator.tests.test_performance|4|
|orchestrator.tests.test_product|36|
|orchestrator.tests.test_real_scheduler_integration|4|
|orchestrator.tests.test_reporting|33|
|orchestrator.tests.test_result_integrity|14|
|orchestrator.tests.test_runtime|16|
|orchestrator.tests.test_staging_protocol|15|
|orchestrator.tests.test_system_boundary|8|
|orchestrator.tests.test_wp2a_integration|32|
|router.tests.test_e2e|8|
|router.tests.test_grant_concurrency|17|
|router.tests.test_hook_dispatch|6|
|router.tests.test_hook_subprocess|8|
|router.tests.test_integration|17|
|router.tests.test_multiprocess|1|
|router.tests.test_property_based|7|
|router.tests.test_router|31|
|router.tests.test_scheduler|3|
|router.tests.test_scheduler_fault_injection|12|
|staging.m3.test_native.Native|3|
|staging.test_projection|14|
|test_mission|56|

Host smoke stdout (controlled HTTP, bundled Hermes sources):

```
ordinary blocked; checked hybrid accepted; calls=4 fallback=1 [['CONSUMED', '2026-12-26T00:49:53Z'], ['CONSUMED', '2026-12-26T00:49:53Z'], ['RELEASED', None], ['CONSUMED', '2026-12-26T00:49:55Z']]
```
