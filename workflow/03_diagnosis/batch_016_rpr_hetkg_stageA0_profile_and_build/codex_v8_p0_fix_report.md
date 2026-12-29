# Round 16 · Cycle 1 audit repairs

## Regression results

- **P0-1.** Sparse edges, elimination witnesses and envelope records use original \(y\) order. The cubic oracle and sparse solver agree on the audit example and adjacent floats, including a 64-site archive. The original case gives \(V=0.770224\), \(d_2=0.432\) and witness `[0, 1]`.
- **P0-2.** Reflect \(Z\) to \(-Z\) only when \(a>0\). With \(s=\Phi(-|a|)\), the conditional variance is \(s(1-s)-2T_{\rm Owen}(|a|,1/\sqrt{1+2v})\). A positive integral evaluates the Owen difference near cancellation. Within-node and between-node variances use reflected tails, with denominator \(\bar s(1-\bar s)\). Only forecasts are clipped. Row 6331 gives \(\rho_1=0.41538925\). Both Gaussian endpoints select opening 2 with log scores −1165.3884 and −535.9653. Poincaré bounds cover the tested signals and mixtures through \(|a|=30\) within \(10^{-13}\).
- **P0-3.** Exact correlation endpoints preserve \(\Phi_2(-9,0;1)=\Phi(-9)\). Positive hinge integration gives switch gains \(2.8610\times10^{-26},\,2.3879\times10^{-23}\) and scalar gains \(1.9321\times10^{-24},\,9.3897\times10^{-22}\). Opening 2 wins with and without pruning, including the separate log-only case.
- **P0-4.** Each resolution selects the challenger and positive-state indicator on the first half. The denominator averages signed held-out gains times that indicator over all states. The paired contrast and Fieller interval use the same draws. Five states with 16 alternating scrambles give zero denominator and `unidentified`. A positive control still vetoes.
- **P1-1.** `restricted_menu_width` retains the insertion gap. `restriction_bound` subtracts the selected score from the maximum of \((d_j-V+T\,E[\mathrm{area}])/b\) over paid, raw and polished actions in the single-site model, with admission and variance upper bounds for screened rows. It covers the omitted gain \(0.193000-0.186804=0.006196\).
- **P1-2.** Parent identity requires discrete agreement and maximum absolute opening and repeat errors each at most \(10^{-9}\). Both rank-preserving 0.01 shifts fail numerical equivalence. All three B=80 parent replays pass.
- **P1-4.** At \(p=0.4,\rho=0\), an empty report with zero scores, no finite log price and zero margin EI selects the first unvisited opening, including across batches.

## Local verification

`python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` passed all **96 tests** in 150.94 s with zero warnings, exit 0.

Sequential A11 profiles used Python 3.13.12, one BLAS thread, seed 100 and `stageA0_verify.py --stage profile --quick`. All three exited 0 after 300 paid calls each.

| Case | [Pass 6](codex_v8_pass6_report.md) (s) | Cycle 1 (s) | Change | Tail fits | Scheduled refits |
|---|---:|---:|---:|---:|---:|
| ED | 45.919 | 27.922 | −39.19% | 265 | 18 |
| MG | 33.512 | 20.451 | −38.97% | 265 | 18 |
| RZ | 15.544 | 13.232 | −14.88% | 271 | 19 |
| Mean | 31.658 | 20.535 | −35.14% | | |

All 801 fits converged, one MG fit on retry. Zero cache rebuilds or terminal fallbacks occurred. `n_rebuilds` counts scheduled refits. All 762 decisions used 1,600 proposals and three distinct origins. All live arms remain Python/NumPy/SciPy. The scoped `git diff --stat HEAD` was empty across 20 directories, exit 0. Five pre-existing untracked source bundles remain.

## Scope and limitations

All three times were below the historical baselines. Single runs cannot isolate the cost of the arithmetic changes from host load. P1-3 remains unchanged for v2 parity. GCC was unavailable, so local offline DP used Python. `_batch_dp_c_v8.py` and the snapshot format are unchanged. Local tiled and monolithic summaries matched. No remote shards were changed or merged, and no Stage A1 runs were started.
