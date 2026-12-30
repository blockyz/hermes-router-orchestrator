# Explicit Skill release verification

Intake: clean master and remote 08e8ba5df8a3dad3ea9024eebcc4b02f6ff76422. Frozen and retained ledger hashes match note.md. Disposable contained tests only. No historical replay.

## Acceptance method

Fresh disposable homes under `data/verification/`, public `hermes.exe` via `cmd.exe /d /s /c`, installed sessions-only gateway. No UI. The CLI's `-s` loads the installed Skill; `--ignore-rules` skips preload. `metadata.hermes.requires_tools` controls discovery, not enforcement. Explicit invocation directs Main to check the exposed tool (or discover deferred tools), stop and name the plugin when absent. No fallback plugin, global interception or install validation. The old cold no-inference assertions remain independently runnable with `--cold-host-probe`; the [earlier failures](MISSION_CLI_CONTINUATION.md) are real, but test a different contract.

Synthetic HTTP replies exercise protocol, not model judgment. The negative fixture reads the diagnostic from the actual prompt when the managed tool is absent. No assertion of deterministic compliance by arbitrary live models. MI uses a fixed local Python tool request and returns the actual Worker observations, not an invented report. The disposable extended fixture alone authorizes unattended Python. Python transport containment is not an OS sandbox. Full per-command argv, exits and timings in each local `commands.json`; `parity.json` compares installed bytes. Do not publish raw disposable homes.

## Default run

`python3 -B scripts/offline_cli_acceptance.py --output X:/hermes-router-orchestrator/data/verification/skill-base01` exit 0. 11/11 (ordinary, six managed, four plugin metadata), 46/46 equal at installation. Command durations 240.708 s excluding gateway waits/overhead; commands SHA256 `e0b9705c3dff52108339ddcd6529dbdd6fd6199fb7f3334ec5f3d2fae13bf83d`. MI instructions subsequently clarified; see extended install for final parity. Direct Main delivered 17 with no Worker and correctly recorded UNVERIFIED, not independently graded. Denial returned unavailable. Other managed parents accepted; fallback counted z then authorized session Main after 503.

Ledger projections: case, Run, parent acceptance, width, reservations (None means field absent; direct is not a delegated parent):

```text
auto-direct 24b6b6bee51671750aa59622e63c1e8fe1abb473e33282ce7fc47db6146aab05 None None []
denied 3a0a3c93d0039443b6c98e3f19dac2d28a7643b551c4039b64c3f0739dfeefdb False None []
dependency-join d9e867a7172e6954fc251910aa6f2f90c163656ad7370d995d5d1e334ff49400 True 1 [('z', 'CONSUMED'), ('z', 'CONSUMED')]
fallback 98ed43d0519b409bd3c35c5944ac69b4d57bd62fe068abe0aa1111e3b263618c True 1 [('z', 'CONSUMED'), ('sol xi', 'CONSUMED')]
managed ab5ae752055750c4d34c6728e00691f1172362bc27ce77fa195d7ea670abf132 True 1 [('z', 'CONSUMED')]
parallel 5b4ebe2aa57f20a04f315a222930214a5fae39ac65fa167a87fb9d56386dfb92 True 2 [('z', 'CONSUMED'), ('z', 'CONSUMED')]
```

## Extended run history

`skill-ext01` exit 1: default single-query Python approval denial plus a missing messages array on a metadata event. No false credit; handle null messages and authorize the fixed test operation only inside the isolated home. Focused Skill regression first failed on absent dependency metadata, then passed. Eight combined harness tests passed in 2.23 s before the approval adjustment.

`python3 -B scripts/offline_cli_acceptance.py --extended --output X:/hermes-router-orchestrator/data/verification/skill-ext02` exit 0. 18/18 scenarios: seven managed, three explicit dependency diagnostics, one public MI, four plugin metadata and three supplemental standalone MI reads. 70/70 detailed checks plus metadata; 46/46 installed files equal. Commands SHA256 `fb5a49ce138f92236e1f197d0a14fde36973ece1317fb1c7f65f8e3d5c44d2e2`; subprocess durations 228.207 s excluding gateway waits/overhead.

Actual CMD invocations (executable resolved by PATH; full executable and gateway argv in commands.json):

```text
hermes.exe chat --provider custom --base-url http://127.0.0.1:55682/v1 -m "sol xi" -t advanced_router -s advanced-router-orc --max-turns 4 --run-budget 200 -Q -q "/advanced-router-orc --allow-main Return 17 only"
hermes.exe chat --provider custom --base-url http://127.0.0.1:55682/v1 -m "sol xi" -s advanced-router-orc --max-turns 2 --run-budget 200 -Q -q "/advanced-router-orc Return 17 only"
hermes.exe chat --provider custom --base-url http://127.0.0.1:55682/v1 -m "sol xi" -s model-intelligence -t code_execution -Q -q "/model-intelligence evidence_review z"
```

Missing, disabled and incompatible each returned the named prerequisite diagnostic, no managed tool or Specialist, unchanged ledger. MI read nine observations for z/koskon, including the last UNKNOWN Run below, via a contained Hermes kernel and installed MI worker. Registry and ledger unchanged. No real provider call. AGENTIC and HYBRID verified file and Tool feedback, unique reservations and committed dispatch before each receipt. Queue retained width two but serialized calls; 1 RPM admitted ONE_SHOT and rejected AGENTIC. Counted 503 preceded next Specialist. Lost response produced one physical Worker send and no fallback.

```text
agentic 9a5aafd9adc409e72a3ef54808ef5f02cf0de7bc387ab396c7b89e9c8417a4e7 True 1 [('z', 'CONSUMED'), ('z', 'CONSUMED')]
hybrid 95b5c0f9e5680c919aa7437a8d68f5a2508b2e4f94efb9d15b40ecab7dfd4bd2 True 1 [('z', 'CONSUMED'), ('z', 'CONSUMED'), ('a', 'CONSUMED')]
low-rpm-agentic 7a26ca8b2ed8996c61576731388f37c34023ffa20b7e72dd11dc7ed48649be24 False 1 []
low-rpm-oneshot 6acb1f680b9ec6dd2b07c569791793ebdd161a1d822983e17b16ad066035433c True 1 [('z', 'CONSUMED')]
queue 56bf72df6f83276483db65b64557760fa22705ff53ac9a57f8fc772d2251eee7 True 2 [('z', 'CONSUMED'), ('z', 'CONSUMED')]
specialist-fallback 7bdff2415fa7f3da4c1c649e8a0bf6775655581e46f9b2e66838e28f978de937 True 1 [('z', 'CONSUMED'), ('a', 'CONSUMED')]
unknown 031a1cbe9e8accd103c9840e9f34902849bdd1173eefd9b4169ba01b5357d636 False 1 [('z', 'UNKNOWN_OUTCOME')]
```

## Integration gates

- `python3 -B -m ruff check desktop_router router orchestrator scripts tests` exit 0.
- `python3 -B -m mypy orchestrator router wp2a_entry_point.py wp2a_fixture.py desktop_router/project.py skills/model-intelligence/worker.py` exit 0, 72 sources, configured untyped body exclusions.
- `python3 -B -m compileall -q desktop_router router orchestrator scripts skills/model-intelligence` exit 0.
- `python3 -B -m pytest -q --ignore=data --tb=short --basetemp=E:/hermes/cache/scratch/router-skill-release-1230 --junitxml=data/verification/skill-release-1230.xml` exit 0: 1093 passed + 3 subtests in 1208.41 s. XML verified 1093 unique identities, zero failures/errors/skips, SHA256 `18377de5ca18c4b7207b0bfa6ab69c8a83c23b3f6e4ce7df3427de7ef8bc614a`.
- `python3 -B scripts/check_canonical_docs.py` and `git diff --check` for current links and whitespace. Raw evidence remains local. [Current scope and verdict](PROJECT_STATUS.md).
