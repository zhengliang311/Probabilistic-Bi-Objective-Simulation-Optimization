# Fixed ALD versus established risk models: saved-state paired comparison

This is an opened development diagnostic using the 12 already fixed D128/D192 standardized-Weibull Tan states in `outputs/tan_bayesian_ald_saved_panel_20260928/predictions.json`. It adds no physical evaluations and does not change any model or tune any hyperparameter using evaluator truth. The 12 next actions and 932 first-coordinate state-design entries are the entire prespecified target set. Repeated physical designs at different states remain separate predictions, since their available information differs.

## Prediction stage

For each state, read only the first D saved G responses and their decisions, plus the previously fixed D+1 design. Fit B, G0 and G1 on this exact prefix and predict at the ALD file's next-action design and entire first-coordinate slice. Check the design identities against the saved ALD file. Never read D+1 response or `scores.json` during prediction; write all baseline predictions to a separate file before opening evaluator labels.

- B: existing feature-only binomial-probit risk model. Select its feature amplitude on the initial 128 responses once for each arm, then use the same fixed amplitude at D128 or D192. Event forecast is its existing posterior predictive probability. Its physical plug-in risk is `Phi(latent_mean)`.
- G0: existing homoscedastic Gaussian continuous-G location/scale fit (`residual=False`, `heteroscedastic=False`). G1 uses the same fit with `heteroscedastic=True`. Each raw G response enters once; the derived binary event is not separately supplied. Event forecast is the existing predictive `probability`; physical plug-in risk is its `plug_in_probability`; physical conditional q95 is `mean + Phi^{-1}(.95) * sqrt(noise_variance)`.
- ALD: use the frozen saved predictions and no refitting. Its forecast and physical plug-in comparison use the saved posterior mean event probability. Its q95 comparison uses the saved mean conditional q95. Its posterior feasibility probability is retained as a distinct decision summary, not confused with physical plug-in risk.

The G0/G1 implementations fit raw G without an external rescaling; the ALD fit used its existing initial-128 normalization, and all four models predict on the original physical scale. Group B event counts by physical design. Check training counts equal D and that all prediction vectors are finite and probabilities in [0,1].

## Scoring stage

After all predictions are fixed, match the 12 states and ordered designs to `scores.json` and use its analytic `true_event_probability`, `true_quantile_95`, and `true_feasible` labels. Score next actions (12) and first-coordinate slices (932) separately by problem and overall. Report event probability MAE and expected Brier for B/G0/G1 predictive probability and ALD posterior mean probability. Report q95 MAE for G0/G1/ALD; B has no physical-G q95. For decisions, accept when the specified physical plug-in risk is at most .05; report accepted, false acceptance, severe false acceptance (true risk > .10), and true-feasible coverage out of the true-feasible count. ALD posterior feasibility >= .95 is an additional, separate summary. Retain the D128 and D192 state identities in outputs so aggregation does not imply 932 independent designs.

These opened-state scores compare conditional prediction under a fixed design schedule. They do not establish independent generalization or end-to-end search improvement.

After the primary score was fixed, an additional descriptive comparison was requested: threshold each method's saved event forecast at .05, using exactly the same numerical decision rule for all four methods. It is stored separately and does not replace the physical plug-in comparison above. For B/G0/G1 this forecast integrates fitted latent uncertainty and therefore differs from the conditional physical-risk plug-in; ALD's posterior mean event forecast is used in both.
