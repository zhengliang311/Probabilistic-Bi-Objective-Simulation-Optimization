# Development experiment results

All comparisons are exploratory. Instance averages are the independent analysis units; additional seeds within an instance are dependent replicates.

Raw trajectory calls: 8640. Result rows: 576. Nonconverged terminal fits: 0.

| Family | N | Method | Probability MAE | Any false recommendation | Nonabstention | HV regret |
|---|---:|---|---:|---:|---:|---:|
| homoscedastic | 60 | Event probability | 0.0614 | 0.5417 | 0.6667 | 0.3854 |
| homoscedastic | 60 | Sparse location-scale | 0.0906 | 1.0000 | 1.0000 | 0.4996 |
| homoscedastic | 60 | Common variance | 0.0767 | 1.0000 | 1.0000 | 0.4911 |
| homoscedastic | 60 | Low complexity | 0.0463 | 0.5417 | 0.7083 | 0.3665 |
| homoscedastic | 120 | Event probability | 0.0529 | 0.1250 | 0.1667 | 0.4645 |
| homoscedastic | 120 | Sparse location-scale | 0.0580 | 1.0000 | 1.0000 | 0.4617 |
| homoscedastic | 120 | Common variance | 0.0526 | 1.0000 | 1.0000 | 0.4349 |
| homoscedastic | 120 | Low complexity | 0.0343 | 0.6667 | 0.7917 | 0.3147 |
| skew_tail | 60 | Event probability | 0.0741 | 0.7917 | 0.8750 | 0.4540 |
| skew_tail | 60 | Sparse location-scale | 0.1045 | 1.0000 | 1.0000 | 0.5736 |
| skew_tail | 60 | Common variance | 0.0984 | 1.0000 | 1.0000 | 0.5174 |
| skew_tail | 60 | Low complexity | 0.0764 | 0.9583 | 0.9583 | 0.3906 |
| skew_tail | 120 | Event probability | 0.0622 | 0.4583 | 0.6250 | 0.4501 |
| skew_tail | 120 | Sparse location-scale | 0.0787 | 1.0000 | 1.0000 | 0.5520 |
| skew_tail | 120 | Common variance | 0.0800 | 0.9167 | 0.9167 | 0.5428 |
| skew_tail | 120 | Low complexity | 0.0673 | 1.0000 | 1.0000 | 0.4237 |
| sparse_aligned | 60 | Event probability | 0.0627 | 0.9583 | 1.0000 | 0.2458 |
| sparse_aligned | 60 | Sparse location-scale | 0.0587 | 0.9583 | 1.0000 | 0.3266 |
| sparse_aligned | 60 | Common variance | 0.0859 | 1.0000 | 1.0000 | 0.2924 |
| sparse_aligned | 60 | Low complexity | 0.0585 | 0.9583 | 1.0000 | 0.3209 |
| sparse_aligned | 120 | Event probability | 0.0616 | 0.9167 | 0.9583 | 0.2505 |
| sparse_aligned | 120 | Sparse location-scale | 0.0396 | 1.0000 | 1.0000 | 0.2807 |
| sparse_aligned | 120 | Common variance | 0.0789 | 0.9583 | 0.9583 | 0.4125 |
| sparse_aligned | 120 | Low complexity | 0.0560 | 1.0000 | 1.0000 | 0.3219 |

The plug-in empirical procedures do not provide a statistical probability bound. A low prediction error does not establish reliable terminal recommendations. Full paired instance differences and descriptive intervals are in analysis.json.
