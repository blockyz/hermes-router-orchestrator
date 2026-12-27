# Historical command index

Each .meta records cwd, argv (authoritative), elapsed seconds and exit. Windows rendering below; output link includes failures and empty logs. No environment, credentials or stdin replay implied.

### [additional](additional.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short router/tests staging --junitxml=X:\unified-1227\additional.xml
```

### [apply-fixed](apply-fixed.log) — exit 0

```text
cd /d X:\unified-1227\reproduction
git apply X:\unified-1227\candidate.patch
```

### [apply](apply.log) — exit 128

```text
cd /d X:\unified-1227\reproduction
git apply X:\unified-1227\candidate.patch
```

### [baseline-lint](baseline-lint.log) — exit 1

```text
cd /d X:\hermes-router-orchestrator
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check --no-cache router/intelligence.py --output-format concise
```

### [baseline-types](baseline-types.log) — exit 1

```text
cd /d X:\hermes-router-orchestrator
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m mypy --cache-dir X:\unified-1227\baseline-cache router/intelligence.py
```

### [before-worker](before-worker.log) — exit 1

```text
cd /d X:\hermes-router-orchestrator
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m mypy --cache-dir X:\unified-1227\baseline-cache skills/model-intelligence/worker.py
```

### [candidate_authorization_lifecycle](candidate_authorization_lifecycle.log) — exit 0

```text
cd /d X:\unified-1227\candidate\router\formal
E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config candidate_authorization_lifecycle.cfg candidate_authorization_lifecycle.tla
```

### [compile](compile.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m compileall -q router orchestrator desktop_router skills
```

### [compiled](compiled.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m compileall -q router orchestrator desktop_router skills
```

### [contract_preserving_fallback](contract_preserving_fallback.log) — exit 0

```text
cd /d X:\unified-1227\candidate\router\formal
E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config contract_preserving_fallback.cfg contract_preserving_fallback.tla
```

### [DispatchFence](DispatchFence.log) — exit 0

```text
cd /d X:\unified-1227\candidate\router\formal
E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config DispatchFence.cfg DispatchFence.tla
```

### [final-compile](final-compile.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m compileall -q router orchestrator desktop_router skills
```

### [final-lint](final-lint.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check router/capacity.py router/scheduler.py router/intelligence.py desktop_router/worker.py orchestrator/cliproxy_adapter.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py scripts/host_delivery_probe.py skills/model-intelligence/worker.py --output-format concise
```

### [final-types](final-types.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m mypy router orchestrator desktop_router/worker.py skills/model-intelligence/worker.py
```

### [format-final](format-final.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff format --check desktop_router/worker.py router/capacity.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py
```

### [format](format.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff format desktop_router/worker.py router/capacity.py X:\unified-1227\candidate\desktop_router\test_unified.py
```

### [format2](format2.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff format desktop_router/worker.py router/capacity.py desktop_router/test_receipts.py desktop_router/test_managed.py
```

### [format3](format3.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff format desktop_router/worker.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py
```

### [formatcheck](formatcheck.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff format --check desktop_router/worker.py router/capacity.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py
```

### [green](green.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short X:\unified-1227\candidate\desktop_router\test_unified.py tests/test_host_identity.py desktop_router/test_managed.py::test_feedback_and_summary desktop_router/test_capacity.py
```

### [green2](green2.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short desktop_router/test_receipts.py desktop_router/test_managed.py::test_installed_handler tests/test_scheduler_capacity_mission.py
```

### [host-check](host-check.log) — exit 103

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\venv\Scripts\python.exe" -c "import hermes_sdk,hermes_cli.plugins;print(hermes_sdk.API_VERSION)"
```

### [host-import](host-import.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -c "import hermes_sdk,hermes_cli.plugins;print(hermes_sdk.API_VERSION)"
```

### [host1](host1.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -B scripts/host_delivery_probe.py
```

### [host1install](host1install.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -B desktop_router/install.py
```

### [host2](host2.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -B scripts/host_delivery_probe.py
```

### [host2install](host2install.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -B desktop_router/install.py
```

### [installed-preflight](installed-preflight.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" X:\unified-1227\installed_preflight.py E:\hermes\plugins\advanced-router-orc E:\hermes\skills\model-routing-policy\registry.json
```

### [inventory-red](inventory-red.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -IB X:\unified-1227\candidate\skills\model-intelligence\worker.py
```

### [lint-fixed](lint-fixed.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check router/capacity.py router/scheduler.py router/intelligence.py desktop_router/worker.py orchestrator/cliproxy_adapter.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py scripts/host_delivery_probe.py skills/model-intelligence/worker.py
```

### [lint](lint.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check router/capacity.py router/scheduler.py router/intelligence.py desktop_router/worker.py orchestrator/cliproxy_adapter.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py scripts/host_delivery_probe.py --output-format concise
```

### [lint0](lint0.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check router/capacity.py router/scheduler.py router/intelligence.py desktop_router/worker.py orchestrator/cliproxy_adapter.py desktop_router/test_receipts.py X:\unified-1227\candidate\desktop_router\test_unified.py desktop_router/test_managed.py scripts/host_delivery_probe.py --statistics
```

### [lint1](lint1.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check router/capacity.py router/scheduler.py router/intelligence.py desktop_router/worker.py orchestrator/cliproxy_adapter.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py scripts/host_delivery_probe.py --output-format concise
```

### [lint2](lint2.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check router/capacity.py router/scheduler.py router/intelligence.py desktop_router/worker.py orchestrator/cliproxy_adapter.py desktop_router/test_receipts.py desktop_router/test_unified.py desktop_router/test_managed.py scripts/host_delivery_probe.py --output-format concise
```

### [MI-A-available](MI-A-available.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -IB X:\unified-1227\host2\skills\model-intelligence\worker.py
```

### [MI-A-coding](MI-A-coding.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -IB X:\unified-1227\candidate\skills\model-intelligence\worker.py
```

### [MI-A-fallback](MI-A-fallback.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -IB X:\unified-1227\host2\skills\model-intelligence\worker.py
```

### [MI-A-unknown](MI-A-unknown.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -IB X:\unified-1227\host2\skills\model-intelligence\worker.py
```

### [MI-B](MI-B.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe X:\unified-1227\mi_b.py
```

### [mi-final](mi-final.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short tests/test_model_intelligence_workflow.py tests/test_model_intelligence_e2e.py tests/test_intelligence_history_compat.py desktop_router/test_receipts.py --junitxml=X:\unified-1227\mi-final.xml
```

### [mi-install](mi-install.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -B desktop_router/install.py
```

### [mi-stage](mi-stage.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -B desktop_router/install.py --sync
```

### [middleware](middleware.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" X:\unified-1227\middleware_probe.py
```

### [python-check](python-check.log) — exit 1

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" -m pytest --version
```

### [race](race.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe X:\unified-1227\race.py
```

### [red-receipts](red-receipts.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short X:\unified-1227\candidate\desktop_router\test_receipts.py
```

### [red](red.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short X:\unified-1227\candidate\desktop_router\test_unified.py
```

### [red2](red2.log) — exit 2

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short X:\unified-1227\candidate\desktop_router\test_receipts.py
```

### [registration-red](registration-red.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -IB X:\unified-1227\candidate\skills\model-intelligence\worker.py
```

### [regression](regression.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m pytest -q --tb=short tests orchestrator/tests desktop_router test_mission.py --junitxml=X:\unified-1227\regression.xml
```

### [resource_reservation_safety](resource_reservation_safety.log) — exit 0

```text
cd /d X:\unified-1227\candidate\router\formal
E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config resource_reservation_safety.cfg resource_reservation_safety.tla
```

### [restart](restart.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe tests/test_process_restart.py
```

### [routing_eligibility](routing_eligibility.log) — exit 0

```text
cd /d X:\unified-1227\candidate\router\formal
E:/tools/temurin-21/bin/java.exe -jar E:/tools/tlaplus/tla2tools.jar -config routing_eligibility.cfg routing_eligibility.tla
```

### [scenarios](scenarios.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe X:\unified-1227\scenarios.py E:\hermes\skills\model-routing-policy\registry.json
```

### [sdk](sdk.log) — exit 0

```text
cd /d X:\unified-1227\candidate
"C:\Program Files\WindowsApps\NousResearch.HermesBundled_2026.8587.2368.0_x64__e60prshbsznhj\app\resources\agent-payload\tools\python-3.14.9+20261021-win32-x64\python.exe" X:\unified-1227\execution_probe.py
```

### [test-style](test-style.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m ruff check --select I,C408 --fix --unsafe-fixes desktop_router/test_receipts.py desktop_router/test_unified.py
```

### [types-fixed](types-fixed.log) — exit 0

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m mypy router orchestrator desktop_router/worker.py skills/model-intelligence/worker.py
```

### [types](types.log) — exit 1

```text
cd /d X:\unified-1227\candidate
E:/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe -m mypy router orchestrator desktop_router/worker.py
```

