# Direct conditional q95 on the saved ALD states

The [fixed protocol](tan_ald_direct_q_paired_protocol_20260928.md) fit the previously specified 11-feature, L1-penalized direct q95 estimator to each strict D128/D192 raw-G prefix. All 12 states produced predictions before their analytic labels were opened; no new simulation response was generated. Four focused tests passed. The 932 first-coordinate entries include repeated physical designs across states.

| Model | q95 MAE | q95 <= 0: accepted / false / severe / true-feasible covered |
|---|---:|---:|
| Direct q95 | 0.05825 | 296 / 77 / 49 / 219 |
| ALD posterior mean q95 | 0.07922 | 292 / 120 / 91 / 172 |
| G0 Gaussian q95 | 0.02989 | 284 / 30 / 9 / 254 |
| G1 heteroscedastic Gaussian q95 | 0.04274 | 333 / 71 / 30 / 262 |

The true-feasible denominator is 308. Direct q95 improves on ALD's q95 MAE for RZDT1/RZDT2/RZDT5 (.06639/.05770/.03349 versus .07572/.09618/.03538), yet G0 remains better in all three. At D192, direct q95 improves ALD's slice MAE (.04423 versus .07188) and severe false acceptance (37 versus 69), but G0 is .01397 with one severe false acceptance. On the 12 next actions, direct/ALD/G0/G1 q95 MAE is .03360/.07412/.03116/.03676; that sample is too small to rank methods reliably.

This isolates a useful negative result: the shared 11-dimensional q-feature capacity alone does not explain ALD's poor conditional-q predictions on this opened cohort. It does **not** isolate the ALD likelihood or sampler: the direct estimator also has a different L1 regularizer, whereas ALD has Gaussian priors and a design-dependent scale under one residual-shape family; the estimators also summarize uncertainty differently. Direct q95 has no event probability or posterior safety probability, so this cannot qualify it for KG or establish calibrated chance-constraint decisions. Existing G0 remains the strongest comparator here. Full [predictions](../outputs/tan_ald_direct_q_paired_20260928/predictions.json) and [paired scores](../outputs/tan_ald_direct_q_paired_20260928/scores.json) retain state-level details.
