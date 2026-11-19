# Shared-prefix objective and chance-risk extrapolation diagnosis

Six Tan RZDT1/2/5 arms, two initialization seeds each, use only the saved 128 physical vector responses for fitting. Original B/G0 call-129 pools and the equal-budget objective-progress variants were reconstructed without new simulator calls. Pool sizes, candidate-union sizes, and analytic true-safe reference-rectangle counts agree with the prior saved four-pool analysis. Analytic truth is used **only after** fitting and candidate generation, for this posthoc developmental diagnosis.

Here “predicted safe” means the fitted posterior predictive probability of a **next constraint violation event** satisfies `p_hat <= 0.05`. It does **not** mean `Pr[p(x) <= 0.05 | data] >= 0.95`, and neither condition by itself establishes physical chance feasibility. G0/G1 additionally yield a plug-in conditional 95th percentile of the physical constraint response. The objective reference is `(1.1, 1.1)` for RZDT1/2 and `(1.1, 4.4)` for RZDT5.

For the original B-generated candidate pool in each state, the counts below are true chance-feasible candidates with both true objective means inside the fixed reference rectangle; missed means have at least one fitted objective mean outside it. Risk coverage uses the next-event probability rule above. Candidate points are selected and dependent, so these are within-state diagnostics, not independent replicates or prospective error rates.

| Problem / seed | True relevant | Objective-mean missed | B risk coverage | G0 risk coverage |
|---|---:|---:|---:|---:|
| RZDT1 / 13 | 29 | 9 | 29 | 29 |
| RZDT1 / 14 | 33 | 0 | 27 | 33 |
| RZDT2 / 13 | 24 | 5 | 21 | 24 |
| RZDT2 / 14 | 0 | 0 | 0 | 0 |
| RZDT5 / 13 | 125 | 2 | 77 | 125 |
| RZDT5 / 14 | 136 | 0 | 89 | 133 |

The RZDT2 / 14 original B pool contains no truly safe point inside the reference rectangle. Its objective-progress variant finds one, but the fitted second-objective mean still puts it outside the rectangle. The original G0 pool contains two such points; the common objective posterior mean misses both (mean second-objective bias `+0.880` on those two), while B's next-event risk rule accepts neither and G0's accepts both. Thus neither a candidate-pool swap nor a risk-model swap alone resolves the original zero-support state. Posterior objective paths can nevertheless place some points inside the rectangle; a zero count for posterior **means** is not a claim of zero path support.

Across the other states, B's risk rule also loses substantial relevant-point coverage in RZDT1 / 14 and both RZDT5 states. G0 is not uniformly better: in RZDT1 / 13 original B pool, both models cover all 29 relevant points, but B has 7 and G0 has 19 true-unsafe `p_hat <= 0.05` points, with 3 versus 4 severe cases (`p_true > 0.10`). The objective model also makes region-dependent errors: it misses 9 of 29 relevant B-pool points in RZDT1 / 13, while in RZDT5 / 14 its second-objective mean is biased down by `0.306` over the 136 relevant B-pool points. These patterns argue for joint candidate/objective/risk work, evaluated on fresh response streams at equal physical budgets.

The heteroscedastic raw-constraint Gaussian fit G1 returned optimizer success in all six states but had projected gradient norms `3.0e-5`–`1.35e-4`, above the requested `1e-5` tolerance. In the RZDT2 / 14 original G0 pool, its conditional 95th-percentile MAE on the two relevant points decreases from G0 `0.089` to G1 `0.074`; meanwhile severe false acceptance across that pool rises from 9 to 17. These are provisional fit and selected-pool diagnostics, insufficient to replace G0 or establish general heteroscedastic calibration.

Next controlled step: test an objective-frontier representation or calibration correction and continuous-G risk alternatives on held-out analytic candidate regions first, keeping the candidate proposal budget fixed. Then compare combined policies prospectively on new independent physical streams, reporting true feasible coverage, severe false acceptance, objective and conditional-quantile errors, and final independently verified recommendation quality separately.
