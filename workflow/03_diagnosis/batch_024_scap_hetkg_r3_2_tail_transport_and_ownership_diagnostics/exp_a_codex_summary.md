**Experiment A completed. Retain R3 Immediate.** Neither alternative merits promotion.

### Predictive results

Across 2,969 eligible paid bits from 20 frozen trajectories:

| Candidate | LOSO loss ↓ | Prequential loss ↓ |
|---|---:|---:|
| R3 Original | **0.256098** | **0.256041** |
| Call Odds | 0.281168 | 0.281318 |
| Site Harmonic | 0.285183 | 0.285271 |
| Site Geometric | 0.286150 | 0.286221 |
| Site First | 0.288097 | 0.288190 |

The maximum site-deletion effect was **Δq = 0.062959**. Removing the strongest contributor did not recover either empty adaptive report.

### Closed-loop results

| Method | Microgrid HV>0 | Mean U_cov | CVR | ED mean U_cov |
|---|---:|---:|---:|---:|
| R3 | 3/5 | 0.004771 | 0.400000 | 0.174603 |
| Call Odds | 2/5 | −0.010372 | 0.600000 | −0.027476 |
| Site Harmonic | **5/5** | **0.010508** | 0.326667 | −0.049515 |

Harmonic weighting restored Microgrid coverage but exceeded the 0.25 CVR target. Both alternatives exhibited individual Gaussian-null utility losses.

**NoCrossSiteVar passed** all controlled invariance tests, with zero cross-site variance updates across 2,286 discretionary pairs.

### Reproduction and integrity

- Microgrid R3 matched **5/5**, maximum error `1.39e-17`.
- ED R3 matched **4/5**. Seed 104 differed by `0.018990` in utility and `0.044151` in HV. Independent runtime checks did not resolve the discrepancy.
- Additional discrepancies affected adaptive Microgrid 104, null 102 and two NoCross controls. All are documented.
- `git diff --stat s_hetmoo_2026/` returned **completely empty**. No confirmation seeds or server leases were used.

### Deliverables

[Technical report](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_a_tail_transport/exp_a_report.md>) · [Complete results JSON](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_a_tail_transport/exp_a_results.json>) · [Replay script](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_a_tail_transport/run_exp_a.py>)

The required 10/10 reproduction criterion remains unmet.

