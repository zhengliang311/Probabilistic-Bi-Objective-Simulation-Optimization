# Independent-response result for the fixed Gaussian posterior safety rule

The [prespecified protocol](tan_gaussian_posterior_safety_fresh_protocol_20260929.md) completed all 18 arm-regimes on `response_stream=20260929`: **3,474 complete `(Y1,Y2,G)` evaluations, zero failed calls**. At D128 and D192, B/G0/G1 forecasts were saved before calls 129 and 193. There are 36 next-action forecasts and 2,796 first-coordinate slice entries. The 18 response streams are independent, but the same six fixed design paths are reused across regimes; the slices contain only 101 distinct physical designs overall. The saved [scores](../outputs/tan_gaussian_safety_fresh_20260929/scores.json) retain each regime × problem and arm-cluster result.

At the frozen model-conditional posterior feasibility rule `Pr_safe >= 0.95`, counts below are accepted / false accepted / severe false accepted (`true p > 0.10`) / true-feasible covered. The true-feasible totals are 27 next-action state entries and 924 slice entries.

| Model | Next actions (36) | Slice entries (2,796) |
|---|---:|---:|
| B | 7 / 0 / 0 / 7 | 48 / 0 / 0 / 48 |
| G0 | 27 / 2 / 0 / 25 | 617 / 19 / 1 / 598 |
| G1 | 26 / 0 / 0 / 26 | 739 / 69 / 21 / 670 |

The two G0 next-action false acceptances are the same fixed RZDT1 design under independently generated right-skew and Weibull responses; analytic true violation probabilities are 0.0545 and 0.0581. G1 abstains on both. The B rule avoids false acceptances here by covering only 7/27 feasible next entries and 48/924 feasible slice entries. G0's simpler physical plug-in rule would accept 30 next entries with three false acceptances and 933 slice entries with 164 false and 73 severe false acceptances. Posterior safety uncertainty materially changes the decision.

The slice results show distribution dependence. For Gaussian / right-skew / standardized-Weibull constraints, G0 has respectively 3 / 8 / 8 false acceptances and 1 / 0 / 0 severe false acceptances, while G1 has 2 / 38 / 29 false and 0 / 12 / 9 severe. G1 covers more truly feasible slice entries in all three regimes (204 vs 173 Gaussian; 235 vs 205 skew; 231 vs 220 Weibull), while G0 accepts fewer false entries under the non-Gaussian tails. False acceptances occur in 5/18 G0 and 8/18 G1 arm-regimes; severe ones occur in 1/18 and 4/18. G0's conditional-q95 MAE is 0.0389 / 0.0385 / 0.0421 across those regimes, versus G1's 0.0371 / 0.0495 / 0.0467. At the arm level, G0 q95 MAE is lower in only 9 of 18 arm-regimes, so there is no uniform advantage.

Across all slice entries, G0/G1 event-probability MAE is 0.1239/0.1316, expected Brier is 0.1724/0.1721, and conditional-q95 MAE is 0.0398/0.0444. For the 36 next actions, G0/G1 event-probability MAE is 0.0252/0.0274 and observed next-event Brier is 0.0510/0.0528. These are fixed-schedule predictive comparisons. They do not establish calibrated safety, superiority in adaptive search, or a terminal Pareto-front result. G0 remains a useful working comparator, but its false acceptances preclude treating the posterior threshold as a physical guarantee. The next test should evaluate any selected risk model within the actual new-design/repeat allocation and report final feasible-front quality under a fixed number of full-vector simulator calls.
