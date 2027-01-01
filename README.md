# Hermes Router & Orchestrator

Optional task routing for Hermes: the session Main understands the request, the Scheduler selects qualified routes, and SQLite retains attributable execution evidence. Quality comes before speed and resource savings; unknown outcomes never authorize blind replay.

**Product Complete: NO.** The connected native path currently supports one AGENTIC task. Native ONE_SHOT/HYBRID, dependency workflows, authoritative settlement/exhaustion receipts and complete native fallback acceptance remain open. Historical legacy-path results are not proof of native completion. See [current status](docs/PROJECT_STATUS.md) and [remaining work](docs/PRODUCT_COMPLETION_BACKLOG.md).

```mermaid
flowchart LR
    U[Explicit Skill request] --> H[Hermes session Main: intent and planning]
    H -->|Simple| D[Main executes directly]
    H -->|Complex justified Tasks| S[Scheduler: task-qualified routes and modes]
    S --> C[Resource Coordination: admission]
    C --> N[Hermes native lifecycle: tools and retries]
    N --> L[(SQLite evidence)]
    N --> A[Acceptance and caller delivery]
```

Router fallback requires independently settled definitive native failure/exhaustion and a fresh Scheduler decision. The trusted recovery component exists, but its authoritative public receipt producer is not connected. A native success is not automatically semantic acceptance.

## Quickstart

### 1. Run offline repository checks

From this checkout in Windows PowerShell, with Python and pip available:

```powershell
python -m pip install pytest
python scripts/check_canonical_docs.py
python -m pytest -q tests/test_repository_onboarding.py tests/test_owner_contract.py tests/test_scoring_math.py
```

These checks require no Hermes account or provider credentials. The [offline CI](.github/workflows/offline-checks.yml) runs this limited smoke subset, not the full product acceptance suite.

### 2. Exercise the installed public CLI with a synthetic fixture

Prerequisites: native Windows, a compatible bundled Hermes installation discoverable by the harness, and its Python dependencies. Inspect [the harness](scripts/native_cli_acceptance.py) before running:

```powershell
python scripts/native_cli_acceptance.py --review --controls
```

It provisions a fresh home under `data/verification`, invokes real `hermes.exe` through CMD, confines Python transports to fixture endpoints and records commands, outputs, installation parity and SQLite snapshots. It does not use the normal profile or real provider inference. This is Python-level containment, **not an OS sandbox**. See [verification and limits](docs/NATIVE_INTEGRATION_CHECKPOINT.md).

Expected evidence is a new `native-cli-*` directory with `result.json`. The fixture checks caller delivery, committed launch intent and UNKNOWN holds; acceptance remains UNVERIFIED. Do not mistake its fixed output for a live model demo.

### 3. Use an already prepared native route

Only after the compatible external plugin and Skill are installed/enabled in the intended Hermes home, with reviewed route capability, binding and capacity:

```powershell
hermes.exe chat -s advanced-router-orc -t advanced_router -Q -q "/advanced-router-orc --native Explain the supplied code and identify its edge cases."
```

This command can consume provider quota. It is a command example, not an accepted live run. Missing plugin or eligible route must be reported, not silently replaced by an ordinary answer. Installation does not configure credentials, qualify routes or grant capacity. Follow the [operator guide](docs/CLI_OPERATOR_GUIDE.md); do not copy private keys into prompts or commands.

## Boundaries

- The current session model remains Main; the planner cannot grant itself routes, capacity or permissions.
- Hermes owns native tools, workspace permissions and retries. Router must not impose fixture-specific request types, token ceilings or tool loops as universal behavior.
- AGENTIC eligibility needs at least 5 effective RPM **and** applicable capability evidence. Roughly 1 RPM may suit qualified ONE_SHOT work; it does not qualify an Agentic loop.
- UNKNOWN sends/effects remain fenced. Stored usage is ACTUAL, ESTIMATED or UNKNOWN, never invented zero. Observations do not automatically update scores or activate routes.
- Acceptance is native Windows CLI in CMD/PowerShell. Desktop, Docker and WSL are not prerequisites. Broader portability is not claimed.
- `examples/puzzle-brick` is a Skill-only acceptance fixture, not an independently completed product demo.

## Where to look

| Path | Purpose |
|---|---|
| `desktop_router/` | Explicit Skill plugin integration and native bridge; historical module name, not a Desktop requirement |
| `router/` | Scheduler, capacity, registry and advisory scoring |
| `orchestrator/` | Managed execution and retained legacy paths |
| `tests/` | Deterministic regression checks |
| `scripts/` | Install, operator and verification entrypoints |
| `docs/` | Product contract, current evidence and historical reports |
| `note.md` | Compact Persian resume checkpoint; older chronology is retained in Git |

Local `.backup`, generated `data/verification` and staging material are not quickstart prerequisites. Do not delete them blindly: retained evidence and recovery state may still matter. Root `wp2a_*` files are legacy implementation/verification surfaces, not disposable clutter.

Start with [Product Definition](docs/PRODUCT_DEFINITION.md), [Product Contract](docs/PRODUCT_CONTRACT.md) and [documentation index](docs/README.md). The [scoring audit](docs/SCORING_IMPLEMENTATION_AUDIT.md) separates implemented mathematics from empirical qualification.

## License

No repository-wide license has been selected by the owner. Public visibility is not a license grant. A license decision remains outstanding; no third-party or Hermes license is implicitly applied to this repository.
