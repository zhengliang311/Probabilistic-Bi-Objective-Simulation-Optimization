**Verdict**: `FAIL` (`P0 Count: 3`)

## P0 — Blocking findings

1. **P0-01 — Catastrophic online tilt-parameter update, reproduced on Microgrid.**  
   `surrogate_v4.py:686–696`

   The covariance downdate is mathematically valid for positive-definite covariance. The parameter update is unstable because the expected Fisher curvature approaches zero when an unexpectedly violated constraint was predicted to be overwhelmingly safe.

   At `Microgrid-BESS-24`, B=800, seed 100, post-initialization draw 101:

   - Predicted \(g=-8.17885\), followed by an exceedance.
   - The slope collapsed from **1.70354 to 0.03703**.
   - The update displaced the parameter vector by **15.29 posterior standard deviations**.
   - The Gaussian quadratic penalty was 116.89 nats, exceeding the maximum possible likelihood improvement of 36.48 nats.

   The update therefore reduced its own local penalized objective by at least **80.41 nats**. Covariance remained positive definite.

   **Fix:** Use observed probit curvature for surprising observations and damp the parameter step against the local penalized likelihood. Incorporate predictive location uncertainty when constructing the new observation site.

2. **P0-02 — Rejected tail models still control allocation.**  
   `surrogate_v4.py:711–726,745–751`  
   `block_allocation.py:119–126`

   Component feasibility probabilities are averaged correctly. However, `predict_chance` returns the full alternative model’s Fisher information and gradient regardless of its weight. Only the discrepancy covariance is attenuated.

   A numerical control with \(w=2.06\times10^{-9}\) produced identical feasibility probabilities of 0.488372 but materially different resolution estimates.

   | Resolution | Current implementation | Gaussian null |
   |---|---:|---:|
   | \(\rho_1\) | 0.460883 | 0.271003 |
   | \(\rho_8\) | 0.825668 | 0.616766 |

   This affects both Route A2 and Route B1 and compromises the interpretation of the Gauss comparison.

   **Fix:** Compute component-specific covariance, Fisher information, gradients and option values. Combine them coherently and verify exact recovery at both mixture endpoints.

3. **P0-03 — Incompatible experimental records can pass the merge.**  
   `runner_v4.py:107–118,142–144`  
   `analyze_v4_dev_on_hpc.py:25–54,57–122,244–254`

   The analyzer correctly requires all **45 v4 receipts** and all **56 historical receipts containing the 510 comparator records**. Removing one required receipt from either collection caused rejection.

   However, an in-memory merge accepted all 705 v4 records with every Ord record declaring `tail_mode="tilt"` and every Myopic and FixedStage record declaring `horizon_mode="finite_horizon"`.

   Resume processing also accepts existing records by item key and can issue a fresh completion receipt for an earlier implementation.

   **Fix:** Validate emitted configuration against the assigned variant and bind resumed records and receipts to the declared immutable build identity. Preserve the frozen historical source mapping.

   This is a demonstrated acceptance defect. No actual contamination was established.

## P1 — Major mathematical and implementation findings

1. **P1-01 — Missing variance-field residual materially reverses Microgrid selection.**  
   `surrogate_v4.py:195–196,224–241,328–333,541–544,715–736,762–779`

   `_eta` and `_field` retain only inducing-feature uncertainty. The mean GP already includes the FITC residual.

   I reproduced the reported Microgrid result and rescored the identical history, changing only slab predictive variance at the 744 previously unseen designs.

   | Seed 100, B=800 | Prequential \(D_{\mathrm{var3}}\) |
   |---|---:|
   | Original | **−42.7457** |
   | With unseen-site residual | **+118.6773** |

   Draw 101 alone changed from −16.8359 to −0.0971 nats.

   This establishes severe predictive sensitivity to omitted spatial uncertainty. Tier-W explicitly permits a finite-rank approximation, so the omission is not an algebraic error within that approximation. Its practical consequences are substantial.

   **Fix:** Restore the conditional residual using the **uncentered** whitened feature \(b=V+\text{center}\),

   \[
   d_\eta(x)=\tau^2\max(0,1-b^\top b).
   \]

   Apply the corresponding field-amplitude residual to tilt and ordinal discrepancies. Preserve shared residuals across repeated observations. The rescoring result does not establish the performance of a revised adaptive policy.

2. **P1-02 — Prequential tail scoring omits posterior uncertainty.**  
   `surrogate_v4.py:632–659,702–738`

   The implementation evaluates the tilt correction after marginalizing Gaussian location uncertainty and substitutes `self.theta` directly. This differs from integrating the conditional observation likelihood over both location and discrepancy uncertainty.

   On the same Microgrid history:

   | Predictive treatment | \(D_{\mathrm{tail}}\) |
   |---|---:|
   | Current implementation | +0.1409 |
   | Integrating tail covariance | +7.5920 |
   | Integrating location and tail covariance | +13.8299 |

   The omission materially disadvantaged the tilt on this history. Its direction is not universally fixed.

   **Fix:** Integrate the conditional tilt ratio over \(\mu\mid y\), log variance and discrepancy parameters before taking the predictive logarithm. Apply equivalent predictive integration to ordinal bin probabilities.

3. **P1-03 — Incomplete single-likelihood conditioning.**  
   `surrogate_v4.py:506–539,560–625,666–684`

   The current equivalent of the questioned `_location` code is lines 610–613. Both variance arms receive replacement location sites using their respective Gaussian pilots. `sites[0]` and `sites[1]` represent variance hypotheses.

   Three inconsistencies remain:

   - A2 retains Gaussian REML scale estimates despite the tilt contributing \(-z\,\mathrm{correction}/2\) to the log-scale score.
   - B1 estimates location and scale at zero warp, then fits the warp without revisiting those estimates.
   - B1 online location updates use the full warp regardless of `before_w`.

   **Fix:** Perform coupled or alternating likelihood updates at rebuilds and apply consistent hypothesis weighting online. Retaining previous local quadratic sites until rebuild is acceptable under Tier-W’s approximation.

4. **P1-04 — Dominance-with-safety pruning is not lossless.**  
   `block_allocation.py:22–29,98–111`

   Consider independent feasibility probabilities of 0.8 at

   \[
   (0.10,0.10),\quad(0.11,0.20),\quad(0.20,0.11).
   \]

   The implementation removes the latter two points and reports `lower = upper = 0.162`. Exhaustive evaluation gives **0.6432** for those two points together.

   The same failure occurs under Risk01 with all probabilities equal to 0.99, producing 0.777600 versus 0.778176.

   The pair-state recursion and conservative/relaxed rounding directions are correct. The certificate applies only to the surviving shortlist.

   **Fix:** Retain eligible alternatives until the explicit shortlist cap. Let the DP enforce antichain compatibility.

5. **P1-05 — The production block grid truncates the roadmap horizon.**  
   `block_allocation.py:114–116,192–207,227–241`  
   `test_fh_hetkg_v4.py:105`

   The implementation follows the build brief’s 32-draw cap, conflicting with `ROADMAP.md:57` and Tier-W line 228. A verified \(H=64\) example changed from opening to replication when the missing 64-draw option was restored.

   The suspected `_areas`, `M-current` and opportunity-cost arithmetic are correct. Explicit leave-one-out EHVI agreed within \(2.78\times10^{-17}\), and zero-displacement area recovered `delta`.

   The instrumented seed-100 replays explain the reported allocation divergence.

   | B=800 | ED-Staff-24 | Het-RZDT2 |
   |---|---:|---:|
   | Initialization draws | 36 | 30 |
   | Audit draws | 23 | 23 |
   | Discretionary openings | 741 | 585 |
   | Sequential replications | **0** | **162** |
   | Smallest winning opening net value | \(7.17\times10^{-4}\) | \(1.82\times10^{-12}\) |

   ED had positive existing certification value throughout. Its opening value nevertheless exceeded opportunity cost on every discretionary decision. Het-RZDT2 had 162 decisions with negative maximum opening net value.

   **Fix:** Restore the roadmap grid through \(H\), and retain planned blocks, opportunity costs and delivered actions for mechanism diagnosis.

6. **P1-06 — Optimization convergence is silently ignored.**  
   `surrogate_v4.py:148–192,205–213,310–317,595–606`

   The analytic FITC gradient passed central finite differences for \(m=24,96,97,143,256\), including genuinely reduced inducing sets. Maximum absolute discrepancy was \(1.93\times10^{-7}\).

   The operational issue is convergence. On Microgrid, 44 of 69 subsequent ARD fits reached the iteration limit, with maximum projected gradient **5.6063**.

   **Fix:** Record projected gradients and optimizer termination reasons. Continue materially unconverged fits selectively. Preserve numerical failures in the experiment ledger.

7. **P1-07 — Variance evidence integrates amplitudes while prediction selects one amplitude.**  
   `surrogate_v4.py:229–241,283–289,328–333`

   Half-normal quadrature correctly uses the three positive Hermite nodes. Evidence aggregates their weighted likelihoods, while prediction retains only the highest-weight node. Consequently, predictive uncertainty omits between-amplitude variation.

   **Fix:** Average predictive distributions using normalized quadrature weights, including their between-component uncertainty.

8. **P1-08 — Theorem 4’s consistency safeguard is absent.**  
   `optimizer_v4.py:197,289–311`  
   `block_allocation.py:22–40`

   Square-numbered audit draws are implemented correctly. The shrinking empirical-neighborhood projection and asymptotically exhaustive terminal search required by Tier-W lines 405–407 are absent.

   **Fix:** Implement the consistency mechanism before claiming almost-sure recovery, or restrict the theorem to a separately specified policy satisfying its assumptions.

## P2 — Reporting and specification findings

1. **P2-01 — FixedStage has a distinct prequential history.**  
   `optimizer_v4.py:197–203,253–262,272–282`

   Standard arms correctly retain cumulative \(D\) through basis lock and include the first 12 post-initialization observations. Microgrid’s first 12 contributed only −0.0932 nats.

   FixedStage B500 and B800 recreate the winning bank before initialization ends, discarding 36 and 45 basis-comparison scores respectively. This preserves the post-initialization score convention but skips the scheduled lock rebuild.

   **Fix:** Explicitly separate basis-comparison history from post-initialization variance selection and perform the intended lock rebuild.

2. **P2-02 — Abstention and island diagnostics are ambiguous.**  
   `block_allocation.py:101–102`  
   `optimizer_v4.py:289–303,345–354`  
   `runner_v4.py:61–67`  
   `analyze_v4_dev_on_hpc.py:133–135`

   `empty_risk_cap` conflates absence of eligible designs with exclusion caused solely by Risk01. Island admission records DP-selected points instead of every eligible point.

   **Fix:** Record eligibility, cap-induced exclusion and terminal retention separately.

3. **P2-03 — Protected-file and experimental isolation checks passed, with inactive precursor files bundled.**  
   `build_v4_dev_pilot.py:28–48,58–84,87–101`  
   `SOURCE_MANIFEST_SHA256.json:32–36`

   All six protected paths returned zero tracked differences against HEAD and `aeff15a`, including staged changes. The historical untracked archive matched all 56 frozen entries. All 65 v4 archive entries matched local sources.

   The manifest contains exactly **705 unique runs**, 141 per seed `100..104`. All 45 tasks restrict placement to `slurm_node001..006`. The separate canary uses `slurm_node001`. No blind seed or unpublished Tan comparator enters the panel.

   The inherited bundle contains inactive Tan reproduction scripts and solver code. Remove those unused files from future bundles if complete source-level exclusion is desired.

4. **P2-04 — Verification coverage should include the reproduced failures.**  
   `test_fh_hetkg_v4.py:29–134,166–356`

   All 18 deterministic controls passed independently. Tilt normalization, Gaussian nesting, Fisher positive semidefiniteness, ordinal gradients, two-cover recurrences, risk-rounding directions and knapsack exclusion calculations were verified. Simulator, proposal and audit RNG streams are separated. Discretionary horizon accounting and terminal reference restoration are correct.

   **Fix:** Add regression controls for P0-01 through P0-03, residual-sensitive predictive scoring and the antichain counterexample.

   This audit was read-only. Local seed-100 diagnostic replays were performed in memory. No HPC jobs were submitted, live completion receipts were not established, and confirmation seeds remain untouched.

**G5 remains unsatisfied. Blind confirmation `300..319` must remain closed.**

