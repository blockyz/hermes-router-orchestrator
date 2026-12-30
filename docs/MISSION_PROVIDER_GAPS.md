# Provider inventory gap review — 2026-12-30

## Scope and provenance

Read-only review of `provider-documentary-assessment-2026-12-30.json` and [initial supplied assessment](INITIAL_DOCUMENTARY_ASSESSMENT_2026-12-30.md), not a new provider probe. Parsed inventory: **27 rows / 27 unique provider names**. Existing model lists, associations, coverage scores, exclusions and initial evaluations are preserved unchanged. Facts below remain owner-supplied documentary claims, not independently verified account entitlements. No inference, authentication, model-list API, quota refresh or provider enablement was performed.

## Cross-cutting missing dimensions

All 27 rows explicitly retain `account_headroom: UNKNOWN` and `tool_workflow: UNKNOWN`. None establishes route-level iterative tool-result interpretation, continuation, state continuity or Agentic reliability. For every exact route, account tier, account-wide/shared pool membership, current daily/monthly balance, independent concurrency and reset semantics remain UNKNOWN unless separately documented by existing route evidence. Provider marketing maxima do not fill these fields. A preliminary rate screen is not Agentic qualification.

| Scope | Supplied evidence / conflict | Current treatment |
|---|---|---|
| AIHubMix | Summary says 5 RPM per model; earlier retained fact-resolution source identifies top-up/account-sharing concerns | CONFLICTING scope/access; no independent per-model pools assumed |
| AnyAPI | Approximate ~20 RPM/~200 RPD; login required, custom AnyToken unit | Rate/access UNKNOWN for current account; AnyToken not interchangeable with native tokens |
| OrcaRouter | 50 RPM is Hacker-tier/workspace dependent | Current entitlement UNKNOWN, never use as account balance |
| Requesty | Summary 20 RPM and 200 RPD across free models; corroboration incomplete | RPM CONFLICTING/unverified; shared daily scope must remain shared |
| BeatAPI | No numeric summary rate; earlier evidence suggests pre-top-up 1 RPM | UNKNOWN/CONFLICTING; not treated as >=5 effective RPM |
| Xkiro | Plan-dependent daily allowance; numeric minute rate absent | Rate and current quota UNKNOWN |
| APInex, Inferway, Malibu | Numeric applicable rate absent or variable | UNKNOWN; no Agentic floor inferred |
| Koskon, Merkium | Daily quota explicitly undocumented | UNKNOWN, not unlimited |
| MegaSeek | Summary concurrency 3 and reset 00:00 UTC | Documentary claims only; current account available slots/balance UNKNOWN |
| AnyAPI, ElectronHub | Summary reset 00:00 UTC / Sunday 21:00 UTC | Preserve supplied schedule; does not prove balance or account-wide scope |
| OpenTyphoon, Sea-Lion | Supplied TPM 20,000 / 40,000 | Token ceiling is distinct from RPM; no input-token escrow means unsafe unsupported token-limited execution must block, not ignore TPM |
| Sea-Lion | Summary 1,000 RPM versus configured local 10 RPM | Strictest applicable limit wins; supplied maximum cannot widen local policy |
| UnoRouter | Approximately 1 RPM per model/user | Compatible ONE_SHOT only, not iterative Agentic; do not sum aliases to escape sharing |
| Pollinations | Account 20 RPM versus anonymous ~1/45 seconds/IP | Access-path-specific limit; conservative anonymous screen below Agentic floor |
| BazaarLink, Cohere, Vaaya, AetherComputee, ElectronHub, FreeModel.in, NagaAI | Daily/monthly/credit or model-dependent constraints exist | Preserve each unit/window separately; no conversion to unlimited request capacity |
| Agnes AI, NaraRouter, WowRouter | Dynamic/shared/credit-based claims | No sustainable effective-RPM or independent-account-capacity proof |
| PiRouter | Retained only as excluded historical supplied entry | Permanently retired; no reconnect, probe, registration or dispatch |

FreeAI remains retired even though absent from the supplied 27 rows. XAI/Grok and reserved OAuth capacity remain protected; a provider's model list containing Grok does not grant access permission.

## Conservative operational assumptions — not provider facts

1. Unknown shared scope is not independent capacity. Use the reviewed local pool boundary and strictest known limits; conflicting bindings fail closed.
2. A bounded operator snapshot is a local send envelope, not upstream balance. Snapshot expiry remains enforced. A rolling-local policy remains a local policy, not refreshed provider evidence.
3. Unknown input token accounting cannot satisfy an applicable TPM/token budget. Existing `router/capacity.py::allocations` excludes unsupported known token ceilings/cooldowns rather than guessing tokens.
4. Missing mandatory route/mode evidence leaves qualification unresolved. >=5 effective RPM is necessary for managed AGENTIC but never sufficient.
5. No documentation gap justifies replaying UNKNOWN, refreshing an active allocation, using an alternate alias/pool or reintroducing retired routes.

No scores or operational preferences were changed by this review. Future on-demand assessments must retain source, observation date, route/account scope and missingness; ordinary execution does not rescore or promote inventory.
