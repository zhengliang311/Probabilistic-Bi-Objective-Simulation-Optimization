# Conditional Gaussian chance-feasibility on the opened Tan panel

The [fixed calculation](tan_gaussian_posterior_safety_protocol_20260928.md) completed all 12 strict D128/D192 prefixes with zero new physical responses. Saved B/G0/G1 forecasts and G0/G1 conditional q95 values were reproduced before evaluator labels were read. At the fixed posterior feasibility threshold 0.95, the 932 first-coordinate state-design entries give the following accepted / false accepted / severe false accepted / true-feasible covered counts; 308 entries are truly feasible.

| Problem | ALD | B probit | G0 | G1 |
|---|---:|---:|---:|---:|
| RZDT1 (404; 128 feasible) | 54 / 26 / 22 / 28 | 0 / 0 / 0 / 0 | 65 / 0 / 0 / 65 | 95 / 15 / 6 / 80 |
| RZDT2 (404; 128 feasible) | 87 / 39 / 27 / 48 | 0 / 0 / 0 / 0 | 80 / 3 / 0 / 77 | 103 / 10 / 2 / 93 |
| RZDT5 (124; 52 feasible) | 48 / 0 / 0 / 48 | 0 / 0 / 0 / 0 | 48 / 0 / 0 / 48 | 49 / 0 / 0 / 49 |
| Overall | 189 / 65 / 49 / 124 | 0 / 0 / 0 / 0 | 193 / 3 / 0 / 190 | 247 / 25 / 8 / 222 |

On the separate 12 next actions (9 truly feasible), ALD, B, G0, and G1 respectively yield 5 / 0 / 0 / 5; 3 / 0 / 0 / 3; 10 / 1 / 0 / 9; and 10 / 1 / 0 / 9. The G0 rule reduces false acceptance on the first-axis panel relative to its earlier physical plug-in rule (30 to 3; severe 9 to 0), while true-feasible coverage falls from 254 to 190. G1 similarly changes false acceptance 71 to 25, severe 30 to 8, and coverage 262 to 222. These are different risk-coverage tradeoffs, not a dominance claim.

The Gaussian probabilities condition on empirical-Bayes kernel parameters and, for G1, an estimated design-dependent noise scale. The B probability uses a Laplace latent approximation. Thus the 0.95 threshold is a model-conditional posterior decision rule rather than a calibrated frequentist safety guarantee. The 932 entries reuse physical designs and response histories across states. This opened-panel result supports testing G0's stricter rule prospectively on independent responses, but does not justify a KG or manuscript performance claim.
