# Independent verification

Use a fresh clone of `review/unified-product-completion-2026-12-27` and enter `review/unified-product-completion-2026-12-27/`. No product execution is necessary for the checks below. Python 3.11+, Git, Git Bash and SHA-256 utilities suffice. Original test environment: Windows 11 x64, Python 3.14.9, Ruff 0.17.8, mypy 2.5.0, Eclipse Adoptium 21.0.13.1, TLC2 2026.12.16.022133 rev 7c00e6c. Hermes CLI v1.1.1 stable, SDK API 0.1.0-beta; distribution discrepancy in original report. SDK version printed in sdk.log. Historical CLI version is recorded metadata; no independent raw version transcript in archive. Exact pytest/Hypothesis dependency lock not recorded here.

```bash
sha256sum -c MANIFEST.sha256
python -IB recount.py
python -c "import json; r=json.load(open('registry-projection.json')); print(len(r),sum('capacity' in x for x in r),sum('managed_worker' in x for x in r))"
```

All OK (manifest excludes itself; Git binds it). Recount: `754 + 127 + 27` passing testcase elements; all 27 mi-final cases recur in regression, none overlap additional. See recount.txt for each identity. Union of `(classname,name)` = 881. Regression suite reports 757, console 754 + 3 subtests; no separate subtest name records in XML. Not 884 unique tests. recount.py is the packaging-time implementation of the historical set calculation, not an original standalone script. XML retains all test records, with only private hostname replaced; exact unredacted bytes not published (original-xml-hashes.json). No other logs were substituted for XML. Earlier red/green runs not added. No new test execution. Historical passing runs were not one atomic revision.

## Compare without publishing private history

`candidate/` contains only changed files. In a disposable directory, with package location in `$P` and access to baseline repo `$R`, run:

```bash
P=$PWD
T=$(mktemp -d)
git -C "$R" archive e94471b2c7cd491296667a85ada7b11c6001a564 | tar -x -C "$T"
(cd "$T" && git apply --check "$P/against-e94471b.patch" && git apply "$P/against-e94471b.patch")
(cd "$T" && git apply --reverse --check "$P/candidate.patch")
python -c 'import pathlib as l,json,sys; assert all((l.Path(sys.argv[1])/f).read_bytes().replace(b"\r\n",b"\n")== (l.Path("candidate")/f).read_bytes().replace(b"\r\n",b"\n") for f in json.load(open("changes.json")))' "$T"
```

Expected exit 0. On Windows use native drive paths for native tools. Without `$R`, copy candidate contents into a new empty folder, normalize CRLF to LF, and `git apply -R` either patch there to inspect its input. Verify commit-side files with `git hash-object --no-filters FILE` vs baseline-blobs.json. This is not independent proof of the private commit's ancestry. During packaging, applying the commit-relative diff to the ten actual base blobs produced normalized 12-path Git tree `e4b67d3a7fa870b029be01c102c0f85303b6a231`. Reversing and reapplying candidate.patch on that index reproduced the same tree. Do not apply both forward. Three MI paths differ between inputs.

## Historical commands and expected results

[COMMANDS.md](COMMANDS.md) preserves Windows command lines; every `.meta` has argv, cwd, exit and seconds; same-stem `.log` is the archived output, including failures and silent successes. No inferred success from missing text. Original private workspaces, test modules (including untracked MI tests), exact intermediate revisions, environment variables, Hermes installation, stdin, private registry and SQLite files are not distributed. Commands are records, not a batch script. Do not run installation, repair, formatting or profile-dependent commands on a live checkout. For independent TLC use `formal/` in a scratch copy with the five commands in COMMANDS.md; expect exit 0, state counts in logs, not identical timing/seeds. For complete original source only, regression, additional and mi-final commands yield counts above; types-fixed expects 63, lint-fixed clean, compiled silent, format-final five files. Scope exclusions: no whole-project format certification, no full untyped-body checks, no packaged Desktop build, no named V1–V12 mapping, no new formal specifications, no live Provider, UI restart/compression, general coding, production approval, final scoring or matched arm proof. See FINAL_REGRESSION_REPORT.md for bounds and earlier failures in command index.

## Registry, Host and scenarios

Projection command above prints `66 0 0` (field presence). Snapshot source matched historical SHA-256 `4c52b74758f5fe7f3446c42372cc1042561b1326ec21c45f46f11652dab8a548`. Rows preserve ordinal and non-sensitive mode/status flags; both required fields absent on every row. `scenarios.py` preflight actually called allocations(rows) and checked not any(registry.managed_evidence(x) ...); see controls/summary.json. Candidate capacity.py requires dictionary capacity; baseline router/registry.py managed_evidence requires managed_worker is True. Projection demonstrates necessary conditions only. installed_preflight.py used isolated config, synthetic inventory and a mock that rejects POST. installed-preflight.log gives three exact errors and IDs in task order: no authorized route with current capacity and verified binding, zero calls. No more specific per-route error was logged.

`middleware_probe.py` / middleware.log and `execution_probe.py` / sdk.log: with matching bundled Python, agent source and venv site-packages on PYTHONPATH, use middleware and sdk commands. Request terminal is a marker **after** middleware returns; block prevented it, throw/absence did not. Execution terminal is an actual local callback appending one event; before-throw zero, after-Next throw one with retained result, absent one. Observed once, not proof of a universal duplicate-prevention mechanism. Delegation, profile fallback and toolset behavior described from source are not live tests.

Use EXECUTION_SCENARIO_MATRIX.csv for durations and arms, scenario-identities.json for nested attempts (repeated run totals are not additive). All model labels are simulated. A: MI-A-available.log and host2/delivery-evidence.json. B/C share BC; D/E/F/H and policy control S38: controls/ledger-reports.json is a read-only JSON export of host_runs.report selected by controls/summary.json run IDs. Inspect scripts and scenarios.log with scenarios.meta. BC has an actual fixture diff and source, D simulated rejection, E barrier, F producer `ok` and consumer `verified`: scenarios.py checks input producer and content before returning verified; no independent network transcript. G has only workspace component cases in regression.xml, no separate IDs. H status.md was applied by harness. I is a fresh reader of BC, not another model run; MI-A-coding.log and its meta, stdin inspect_run using BC ID. MI-B.log and mi_b.py: simulated operator, not human approval. No real provider identity, usage, UI confirmation or independent receipt for a nonexistent live run. Original environment and fresh disposable homes needed to repeat host, scenario and MI commands; never substitute a public profile or enable a provider.
