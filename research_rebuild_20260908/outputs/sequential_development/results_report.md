# Development experiment results

All comparisons are exploratory. Instance averages are the independent analysis units; additional seeds within an instance are dependent replicates.

Raw trajectory calls: 19440. Result rows: 216. Nonconverged terminal fits: 0.

| Family | N | Method | Probability MAE | Any false recommendation | Nonabstention | HV regret |
|---|---:|---|---:|---:|---:|---:|
| homoscedastic | 60 | Chance-boundary information | 0.1160 | 1.0000 | 1.0000 | 0.4844 |
| homoscedastic | 60 | Geometric design | 0.0992 | 1.0000 | 1.0000 | 0.4996 |
| homoscedastic | 60 | Uniform | 0.0955 | 1.0000 | 1.0000 | 0.4996 |
| homoscedastic | 120 | Chance-boundary information | 0.0555 | 1.0000 | 1.0000 | 0.4996 |
| homoscedastic | 120 | Geometric design | 0.0549 | 1.0000 | 1.0000 | 0.4827 |
| homoscedastic | 120 | Uniform | 0.0609 | 1.0000 | 1.0000 | 0.4827 |
| skew_tail | 60 | Chance-boundary information | 0.1155 | 1.0000 | 1.0000 | 0.5355 |
| skew_tail | 60 | Geometric design | 0.1090 | 1.0000 | 1.0000 | 0.5736 |
| skew_tail | 60 | Uniform | 0.1096 | 1.0000 | 1.0000 | 0.5736 |
| skew_tail | 120 | Chance-boundary information | 0.0890 | 1.0000 | 1.0000 | 0.5736 |
| skew_tail | 120 | Geometric design | 0.0785 | 1.0000 | 1.0000 | 0.5434 |
| skew_tail | 120 | Uniform | 0.0846 | 1.0000 | 1.0000 | 0.5736 |
| sparse_aligned | 60 | Chance-boundary information | 0.0711 | 1.0000 | 1.0000 | 0.2625 |
| sparse_aligned | 60 | Geometric design | 0.0590 | 1.0000 | 1.0000 | 0.3076 |
| sparse_aligned | 60 | Uniform | 0.0636 | 0.9167 | 1.0000 | 0.3633 |
| sparse_aligned | 120 | Chance-boundary information | 0.0360 | 0.9167 | 1.0000 | 0.2745 |
| sparse_aligned | 120 | Geometric design | 0.0395 | 1.0000 | 1.0000 | 0.2459 |
| sparse_aligned | 120 | Uniform | 0.0411 | 1.0000 | 1.0000 | 0.3320 |

The plug-in empirical procedures do not provide a statistical probability bound. A low prediction error does not establish reliable terminal recommendations. Full paired instance differences and descriptive intervals are in analysis.json.
