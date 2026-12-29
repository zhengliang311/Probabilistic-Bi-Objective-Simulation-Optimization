# Round 16 · A11 acceleration

The seed-100 Microgrid run at B=300 fell from **151.378 to 51.643 s** (2.93×). It missed the 15–20 s target. Prediction and acquisition still cost 42.70 s together (82.7%). Tail fitting fell from 10.436 to 0.743 s. The median dense 600-site all-deletions solve fell from 95.40 to 13.52 ms.

## Local timings

Exclusive seconds on Windows with Python 3.13.12, NumPy 2.4.3, SciPy 1.17.1 and one BLAS thread. The original Microgrid profile included five snapshots (0.005 s). The new runs use `stageA0_verify.py --stage profile --quick --seed 100 --problem NAME`.

| Seconds | Original MG 300 | MG 300 | ED 300 | RZ 300 | ED 405/800 | MG 442/800 |
|---|---:|---:|---:|---:|---:|---:|
| `kernel_opt` | 2.811 | 2.109 | 7.450 | 0.995 | 14.728 | 8.261 |
| `var_fit` | 0.380 | 0.255 | 2.435 | 0.675 | 4.270 | 0.876 |
| `tail_fit` | 10.436 | 0.743 | 0.750 | 0.447 | 1.931 | 2.271 |
| `recondition` | 1.334 | 1.345 | 1.706 | 0.677 | 4.526 | 4.288 |
| `candidate_gen` | 3.066 | 2.882 | 2.632 | 1.558 | 4.431 | 5.940 |
| `candidate_pred` | 67.243 | 24.759 | 22.306 | 11.911 | 44.731 | 59.010 |
| `dp_all_del` | 1.648 | 0.855 | 0.942 | 0.559 | 2.385 | 3.184 |
| `acquisition` | 63.789 | 17.937 | 17.797 | 21.773 | 41.227 | 34.635 |
| `polish` | 0.231 | 0.239 | 0.256 | 0.154 | 0.437 | 0.455 |
| `simulation` | 0.060 | 0.056 | 0.275 | 0.029 | 0.479 | 0.092 |
| `terminal` | 0.00044 | 0.00117 | 0.00080 | 0.00021 | 0 | 0 |
| `other` | 0.381 | 0.462 | 0.468 | 0.421 | 0.868 | 0.985 |
| **Elapsed** | **151.378** | **51.643** | **57.018** | **39.199** | **120.013** | **119.999** |

Each tier reports its share of all site–horizon rows. The first two screen raw proposals. The third includes paid and polish rows.

| Paid calls | Rows | Prefix | Admission | Switch | Pruned | Exact |
|---|---:|---:|---:|---:|---:|---:|
| Microgrid | 1,505,134 | 33.25% | 29.16% | 28.29% | 90.69% | 140,090 |
| ED | 1,333,441 | 7.08% | 70.81% | 18.79% | 96.68% | 44,214 |
| Het-RZDT2 | 1,157,866 | 72.69% | 10.35% | 11.57% | 94.61% | 62,434 |
| ED 405/800 | 1,997,920 | 6.34% | 70.64% | 19.89% | 96.87% | 62,557 |
| MG 442/800 | 2,496,676 | 29.09% | 35.20% | 28.43% | 92.72% | 181,651 |

All three B=300 runs exited 0 with zero cache rebuilds and zero failed tail fits. Two Microgrid Newton solves encountered indefinite curvature and converged after whitening. Maximum absolute gradient was 9.82e−10.

**B=800 remains incomplete.** A 120 s local timer stopped both attempts before terminal work (nonzero exits). Counts cover 354 ED and 390 Microgrid decisions. The first longer Microgrid run exposed an overflowing Newton trial. The line search now halves such a step. The table uses the bounded Microgrid rerun. Earlier B=300 and ED measurements preceded this change and had no overflow under `-W error`. Neither partial time enters a pooled estimate. No Slurm jobs were launched. The supplied parent profiles give 123.06 s for ED kernel plus variance fitting and 27.64 s for Microgrid (222.62 s total).

## Equivalence

`pytest -W error s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` exited 0 with **44 passes in 107.85 s** and zero warnings, including all 2,187 archives, 75,087 paths, 13,122 deletions and three B=80 parent replays. Zero false prunes on 52 random 1,600-opening menus and real pools from all three problems. Comparisons checked the winner, horizon, score and three origins. Tests included both empty and nonempty reports, with paid eligibility suppressed for an additional empty-report comparison where needed.

The parent still generates 1,600 proposals before removing duplicates and observed designs, polishes three distinct origins and uses the original 15/25 refit calendar and basis competition. Screening preserves the decision on a fixed state. The tighter stationary solve and floating-point changes can alter later adaptive states. The Microgrid run made 242 sequential openings and 22 repeats, compared with 237 and 27 originally. Both used 36 initial calls, 12 audits and 18 full fits.

The switch can remove dominators left of X. On the four-point regression the requested right-only bound gives 0.010030581 for a gain of 0.010410457. The corrected bound allows any previous strip density to extend over a discarded strip, then charges the remaining slack only to the right. The proof, the conditional bound at unit admission and the two-witness deletion rule are beside their implementations.

Cold, small (≤64 sites) and heteroscedastic-to-homoscedastic kernel searches retain the parent projection because floating-point changes affected L-BFGS line searches. Final fits use `dpotri` and variance trials use `dtrtri`. Cold and warm box and spectral tests matched the selected columns and met the 1e−8 parameter and evidence tolerance. Newton costs agreed with tightly converged L-BFGS-B within 1e−10. Owen’s T is skipped only for zero variance or coincident floating-point moment bounds. A small positive variance and a finite negative tail can still contribute.

All 20 protected trees had zero tracked diffs and unchanged file sizes and modification times during pytest. Five pre-existing untracked source bundles remain. Edits stayed within the six permitted Python files and this report.
