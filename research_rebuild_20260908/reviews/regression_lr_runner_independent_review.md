# Joint regression likelihood comparison: independent execution review

Date: 2026-09-09. Outcome: **passed within the stated scope; no unresolved blocking defect**. The production sources were read only. This review does not execute the historical panel, parse historical response values, fit a regression, or generate observations.

The reviewed runner is `research_v3/run_regression_lr.py`, SHA256 `2d31ce8c6a371732a993c454899c84822c9e0ae3a4d6e9974962ced11c5766af`. The independently added tests are `research_v3/tests/test_regression_lr_runner.py`, SHA256 `8eef0bf8ce554c1db37eaf57356caa5e6a9d9784630e31ec157cabce2afe3171`. All **45 tests passed in 1.47 seconds**. They use artificial metadata and sufficient-statistic intervals only. The test fixtures are explicitly marked and retained separately from research outputs.

## Binding and information separation

The predecessor interface requires all 576 rank-six world/seed/budget identities, saved recommendation hashes, matching recommendation events, the prior independent audit, and its result/event hashes. It checks original inputs, retained input copies, current source files and saved source copies. The supplied coefficient and residual-sum-of-squares intervals remain intervals: the runner does not replace them by midpoints or refit from responses. Artificial tampering tests reject missing identities, duplicate events, inconsistent degrees of freedom, changed recommendations, copied inputs, source snapshots and audit-bound results.

The source chain includes byte hashes of the original response event file. This is file access for provenance; the correct substantive claim is **zero historical raw response values parsed**, rather than zero raw-file I/O. The old event values, true world parameters, prior decisions and risk grids never enter the numerical worker. `numerical_record` forwards exactly five fields: budget, coefficient intervals, SSE interval, natural SSE interval, and the nonnegative-intersection flag. Public designs and calibration are initialized separately. The worker unit test verifies this interface and prohibits its file-loading helper.

Before execution starts, prepared source and input hashes and the declared worker count must match. An existing output cannot be prepared over, and an existing `started.json` prevents resumption, replacement or an automatic rerun. The current prepared record was inspected by hash only: SHA256 `1b99135be605a9938506066d642bf677eccb0dc75c982285c7cec350fd19ade9`.

## Ordering, persistence and accounting

For each historical path, the three fixed-budget computations receive the corresponding saved statistics. The parent process retrieves results in budget order, saves each recommendation with its source binding, and only after all three are saved loads the path's true geometry and evaluates them. Baseline result records are read for final comparison after all new recommendations have been completed. Their inference times remain historical metadata.

Artificial execution tests cover both the serial path and the three-worker orchestration through a deterministic fake executor. The latter exercises submit/result/save ordering and exception delivery; it is **not** a test of operating-system process launching or a timing benchmark. On a deliberate failure in the second path, the first path's three recommendations and evaluation persist, submitted/used counts distinguish the six submitted records from three successfully used ones, and the failure record prevents another attempt in the same directory. No later path or final summary is produced. The context manager may finish already submitted work for the current path; it does not retry a failed computation or submit another path.

The runner distinguishes sum of per-recommendation worker elapsed times from wall time and CPU time. It separately reports reused historical observations, new recommendations, and zero new simulation/independent-confirmation samples. In parallel operation the elapsed-time sum can exceed wall time and should not be presented as a wall-clock speed comparison with the retained baseline.

## Evaluation and comparison semantics

Evaluation requires fully resolved true feasibility, matching feasible/possibly-feasible sets and a strictly positive exact optimum. It rejects invalid, duplicate, excessive or unaccepted recommendation keys. Whole-run numerical abstention and a proved empty parameter intersection require empty accepted/recommended sets and no numerical grid; an ordinary empty accepted set retains its full grid and has a different meaning. A nonempty numerical grid must cover all 3125 designs.

Safety is a property of the entire recommended portfolio: one truly infeasible design makes the recommendation unsafe. The feasible-only hypervolume remains a separate diagnostic and cannot rescue the safe-quality success indicator. All four prescribed relative-quality levels are retained. The tests verify exact hypervolume, the empty/unsafe cases, and the distinction between numerical and statistical emptiness.

Summary construction requires all 1152 comparison identities, giving 18 method/world/budget cells, 36 paired method comparisons and 48 paired budget comparisons. Artificial success patterns verify the signs of method and budget differences and basic binomial endpoint direction. Ordinary binomial intervals are explicitly unadjusted references on reused development data. They are not independent confirmation, selection-adjusted coverage, simultaneous evidence over the displayed table, or a proof of uniform method dominance.

The fixed-look Gaussian likelihood guarantee belongs to the fully specified procedure under fresh repetitions satisfying its model and fixed-design assumptions. Choosing this comparator after examining the earlier development study does not turn the reused sample into new confirmatory evidence. The full result audit and scientific interpretation remain separate tasks after the output is complete.

