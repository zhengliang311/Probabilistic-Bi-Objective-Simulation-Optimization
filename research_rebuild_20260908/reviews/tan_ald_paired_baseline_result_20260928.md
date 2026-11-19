# Fixed ALD against B/G0/G1 on the same opened Tan states

The [prespecified comparison](tan_ald_paired_baseline_protocol_20260928.md) refitted B, G0, and G1 to each strict D128/D192 saved-response prefix, then matched their predictions to the previously frozen ALD targets. All 12 states completed; 0 new physical evaluations. Prediction output was written before analytic labels were opened. Each of the 932 first-coordinate entries is a state-design prediction; physical designs recur across states.

| First-coordinate slice | Event-p MAE ALD / B / G0 / G1 | q95 MAE ALD / G0 / G1 | Physical plug-in accepted / false / severe / true-feasible covered, ALD | G0 | G1 |
|---|---|---|---|---|---|
| RZDT1, 404; 128 feasible | .242 / .245 / .141 / .158 | .076 / .036 / .052 | 80 / 35 / 29 / 45 | 107 / 12 / 5 / 95 | 133 / 35 / 18 / 98 |
| RZDT2, 404; 128 feasible | .270 / .233 / .109 / .102 | .096 / .025 / .038 | 124 / 60 / 48 / 64 | 124 / 17 / 4 / 107 | 146 / 34 / 11 / 112 |
| RZDT5, 124; 52 feasible | .060 / .172 / .023 / .024 | .035 / .024 / .029 | 53 / 2 / 0 / 51 | 53 / 1 / 0 / 52 | 54 / 2 / 1 / 52 |
| Overall, 932; 308 feasible | .230 / .230 / .111 / .116 | .079 / .030 / .043 | 257 / 97 / 77 / 160 | 284 / 30 / 9 / 254 | 333 / 71 / 30 / 262 |

Expected Brier on the 932 entries: ALD .2283, B .2132, G0 .1664, G1 .1651. B physically accepts only 33 entries, all feasible, so its zero false acceptance has 33/308 coverage. ALD's separate posterior-feasibility rule `Pr(q95 <= 0 | data) >= .95` accepts 189, including 65 false and 49 severe, covering 124/308 feasible entries. On the 12 next actions, ALD/G0/G1 event-p MAE is .127/.031/.019; this small sample is descriptive only.

Because B/G0/G1 physical plug-in risks differ from their predictive event forecasts, a [supplementary equal-threshold comparison](../outputs/tan_ald_paired_baselines_20260928/forecast_threshold_scores.json) applies each method's predictive event probability `<= .05`: overall ALD 257/97/77/160, B 9/0/0/9, G0 253/19/3/234, G1 301/55/22/246 (accepted/false/severe/covered). This does not change the primary classification rule.

The fixed ALD working model is materially worse on this opened panel, including its direct conditional q95 and event probabilities. Do not use it to replace G0/G1 in KG. These states share schedules and repeated designs; this diagnostic establishes failure on this opened cohort, not a general population ranking. The next model change should address conditional tail misspecification or representation and be specified before another independent-response comparison.
