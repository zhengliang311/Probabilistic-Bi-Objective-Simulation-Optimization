**PASS — P0-A resolved.**

Implemented cancellation-free incumbent scoring in `analytic_switch_v8.py` and added regressions in `test_rpr_hetkg_v8.py`.

| Verification | Result |
|---|---|
| Paid repeat score | `5.607831709825105e-19` |
| Relative error against quadrature | `3.17e-13` |
| Both pruning settings | Paid repeat wins |
| All three live switch arms | Paid repeat wins |
| Nonempty fronts, maximum relative error | `7.35e-13` |
| Pytest | **111/111 passed**, zero warnings, exit 0 |
| Protected directories | **0/20 modified**, scoped Git diff empty |

Only the two whitelisted files were edited. The v8 directory remains untracked.

