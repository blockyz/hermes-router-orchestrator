# Failure and repair log

| Reproduction | Cause and isolated change | Evidence after repair |
|---|---|---|
| Two valid cohorts plus an unknown returned abcde | Scheduler returned early on missing data. Sort within method/capability/cohort inventory slots only; cbaed, b untouched. No new weights. | red.log → green.log; test_mixed_cohort |
| Abort UPDATE OF report after response | Worker lost the returned object. Preserve it with INCOMPLETE and leave durable run fence; same origin cannot resend. | test_s39_final_receipt |
| Unknown usage and accepted result lacked separate states | Derive dimensions, attempt grouping and continuation, retry and tool counts. | test_s42_unknown_usage; test_feedback_and_summary |
| Three token-limit spellings admitted | Reject affected shared pool without token escrow. | test_s43_token_ceiling, three cases |
| Registry replaced immediately before POST | Final fence previously trusted stale projection. Re-read liveness, binding and overlay in transaction. | red-receipts.log → green2.log; S38 control |
| No separate HTTP receipt on restart | Add pre-I/O invocation row and independent response update; trigger abort preserves response and incomplete accounting. | test_s41_history; test_s39_receipt_after_response |
| Explicit request-clock policy treated as completion | Use conservative second-rounded dispatch for documented request basis, completion for conflicting/unknown clocks. | test_rate_request_not_completion |
| Proxy without upstream evidence passed binding | Candidate LocalProxy requires affirmative single-attempt assertion and nonempty evidence. Offline Host fixtures explicitly describe their mock. No production assertion added. | test_s45_no_unreviewed_proxy |
| First inventory and registration failed without DB | File inventory independent of missing ledger, explicit registration creates its directory. Low-level missing-db inspection still refuses creation. | inventory-red.log; registration-red.log → MI-B.log; mi-final.xml |
| Existing MI type/lint findings | Typed merge, unambiguous SQL variable and string-only duplicate detection. Two targeted TRY004 exceptions retain ValueError API. | baseline-types, before-worker, baseline-lint → types-fixed, lint-fixed |

Tooling: packaged venv launcher targeted a build machine. Used actual packaged interpreter with installed SDK/site-packages for Host and separate existing Python for pytest. Initial test-file indentation failure (red2) corrected before meaningful red-receipts run. Initial unified diff missed end-of-file markers; corrected and reapplied to an independent baseline subset (apply-fixed). No live operation retried. No reproduction of original double count or stale reconciliation against this checkout; existing fixes retained.
