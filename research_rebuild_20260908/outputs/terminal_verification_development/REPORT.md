# Optional independent terminal validation: development results

This experiment permits repeated independent trajectories outside an optimization run. It does not satisfy a prohibition on same-design replication throughout the entire procedure. The original development results and original erroneous recommendations remain unchanged.

The frozen study contains 576 original method/budget runs. Each original design receives exactly 120 additional raw trajectories; the original capacity is 3. The study executed 184440 external simulator calls in 11.70 seconds. Costs count every actual call even when paired methods replay the same random scenario.

At least 115 successes among 120 are needed to retain a design. The acceptance decision uses the exact binomial upper-tail comparison at p=0.9 and a=0.05/3=1/60; the reported one-sided Clopper–Pearson endpoint is descriptive floating-point output. Only original recommendations can survive, and there is no replacement or refitting.

| Family | Budget | Method | Original false recommendation rate | After validation | After-validation abstention | Original feasible HV | After-validation feasible HV | External calls |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| homoscedastic | 60 | event | 0.542 | 0.000 | 0.958 | 0.1142 | 0.0082 | 5040 |
| homoscedastic | 60 | gaussian | 1.000 | 0.000 | 1.000 | 0.0000 | 0.0000 | 8640 |
| homoscedastic | 60 | pooled | 1.000 | 0.000 | 1.000 | 0.0085 | 0.0000 | 8640 |
| homoscedastic | 60 | small | 0.542 | 0.000 | 0.958 | 0.1331 | 0.0098 | 6120 |
| homoscedastic | 120 | event | 0.125 | 0.000 | 1.000 | 0.0350 | 0.0000 | 1200 |
| homoscedastic | 120 | gaussian | 1.000 | 0.000 | 1.000 | 0.0379 | 0.0000 | 8640 |
| homoscedastic | 120 | pooled | 1.000 | 0.000 | 1.000 | 0.0646 | 0.0000 | 8520 |
| homoscedastic | 120 | small | 0.667 | 0.000 | 0.917 | 0.1848 | 0.0237 | 6840 |
| skew_tail | 60 | event | 0.792 | 0.000 | 0.750 | 0.1195 | 0.0994 | 7200 |
| skew_tail | 60 | gaussian | 1.000 | 0.000 | 1.000 | 0.0000 | 0.0000 | 8640 |
| skew_tail | 60 | pooled | 1.000 | 0.000 | 0.875 | 0.0562 | 0.0562 | 8520 |
| skew_tail | 60 | small | 0.958 | 0.000 | 0.792 | 0.1830 | 0.0786 | 8280 |
| skew_tail | 120 | event | 0.458 | 0.000 | 0.667 | 0.1234 | 0.1183 | 4920 |
| skew_tail | 120 | gaussian | 1.000 | 0.000 | 1.000 | 0.0216 | 0.0000 | 8640 |
| skew_tail | 120 | pooled | 0.917 | 0.000 | 0.917 | 0.0308 | 0.0308 | 7680 |
| skew_tail | 120 | small | 1.000 | 0.000 | 0.708 | 0.1499 | 0.1058 | 8640 |
| sparse_aligned | 60 | event | 0.958 | 0.000 | 0.792 | 0.5474 | 0.1116 | 8640 |
| sparse_aligned | 60 | gaussian | 0.958 | 0.000 | 0.917 | 0.4666 | 0.0432 | 8640 |
| sparse_aligned | 60 | pooled | 1.000 | 0.000 | 0.875 | 0.5009 | 0.0596 | 8640 |
| sparse_aligned | 60 | small | 0.958 | 0.000 | 0.333 | 0.4723 | 0.2983 | 8640 |
| sparse_aligned | 120 | event | 0.917 | 0.000 | 0.708 | 0.5428 | 0.1536 | 8280 |
| sparse_aligned | 120 | gaussian | 1.000 | 0.000 | 0.833 | 0.5125 | 0.0821 | 8640 |
| sparse_aligned | 120 | pooled | 0.958 | 0.000 | 0.875 | 0.3808 | 0.0574 | 8160 |
| sparse_aligned | 120 | small | 1.000 | 0.000 | 0.375 | 0.4714 | 0.2781 | 8640 |

## Conditional coverage argument

Let H contain the complete optimization history and freeze R(H), with |R(H)| <= q=3, before validation. For x in R(H), let B_x,1,...,B_x,n be independent conditional on H, each Bernoulli with the original simulator event probability p_x. The external random streams are independent of H. For S_x=sum B_x,j, define L_x=0 when S_x=0 and otherwise the Beta(S_x,n-S_x+1) quantile at a=delta/q. By inversion of the exact binomial upper-tail test, Pr_p(L_x > p_x | H) <= a for every p_x. This is a finite-sample statement and requires no Gaussian response assumption.

A retained point with p_x < 0.9 necessarily has L_x >= 0.9 > p_x. Therefore, conditional on H, the probability of retaining any truly infeasible point is at most the sum over x in R(H) of Pr(L_x > p_x | H), which is bounded by |R(H)|*delta/q <= delta=0.05. Taking expectation over H preserves the bound. Independence between different selected designs is unnecessary for this union bound. If a failed call is conservatively coded as event zero, the observed success count cannot exceed the potential complete success count, so monotonic acceptance cannot increase the false-retention probability, provided the potential independent responses exist.

The exact implementation compares sum_{k=s}^n binom(n,k)*(9/10)^k*(1/10)^(n-k) <= 1/60 using integer arithmetic. This is equivalent to L_x >= 0.9 and avoids a floating-point decision at a confidence endpoint.

## Limits and tradeoffs

The 5% bound applies simultaneously to at most three recommendations within one original run. It is not a study-wide 5% statement for all 576 runs, methods, budgets or families. Shared external random streams create deliberate dependence across methods and budgets. Descriptive results must be analyzed with paired instance-level or appropriately clustered procedures; a zero observed error count is not evidence that the true risk is zero.

Validation was added after the original development results were opened. It is a new development regime, not independent confirmation, an alteration of the old verdict, or evidence that online probability estimates are calibrated. The selected sets and original error statistics are preserved. Analytic truth is read only after the validation-selected set is written to disk.

The original Gaussian and skewed Gaussian-mixture simulators supply raw trajectories. Skewed responses are not replaced by a moment-matched Gaussian. Thus Bernoulli validation covers the modeled event distribution in either family, while saying nothing about real traffic reliability or a misspecified engineering simulator.

The procedure can incur up to 360 extra trajectories after a learning budget of 60 or 120. Close-to-boundary feasible designs have limited retention probability, so feasible hypervolume and nonabstention can decrease substantially. It guarantees neither full recovery of the chance-feasible Pareto frontier nor near-optimal portfolio quality. A setting that forbids all external same-design validation must keep the original unverified conclusions.

## Cost by original method

| Method | Original runs | Nominal learning-budget sum | Additional raw calls | Failed external calls |
|---|---:|---:|---:|---:|
| event | 144 | 12960 | 35280 | 0 |
| gaussian | 144 | 12960 | 51840 | 0 |
| pooled | 144 | 12960 | 50160 | 0 |
| small | 144 | 12960 | 47160 | 0 |

The nominal learning-budget sums are method-attributed budgets, not additional physical calls: the fixed-data study shared 8,640 original trajectories. All external calls above were actually executed, with no caching discount.
