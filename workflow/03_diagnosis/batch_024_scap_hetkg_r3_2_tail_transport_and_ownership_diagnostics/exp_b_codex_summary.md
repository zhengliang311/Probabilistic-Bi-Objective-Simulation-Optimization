**Experiment B completed. Gate A remains on HOLD.** All 355 development runs finished locally using seeds 100–104, with zero server leases.

### Main results

`O1_exact` was the best ownership variant by three-cell mean Full utility (`0.5287546206957925`).

| Arm | Gate A | Full − NoCross | Minimum LOSO |
|---|---:|---:|---:|
| Base | 1/6 | +0.02489664251876213 | +0.013064045175281853 |
| R3.1 Adaptive | 2/6 | +0.012983912988417765 | +0.004523132726634702 |
| Combined + Original Event | 2/6 | +0.01097899465160775 | +0.005291625346854102 |
| **Combined + Adaptive Event** | **4/6** | **+0.01888646018905641** | **+0.01089436901390009** |

The best combined arm achieved:

- **PASS** — RZDT2 HVr `0.9726838164708985`, dual 5/5. Spectral, Null and ED also passed.
- **FAIL** — Nonlin archive HVr `0.9764226317973721`.
- **FAIL** — Microgrid CVR `0.3`, despite 4/5 positive reports.
- **Constraint splits** — 5 across 3/10 HD histories.

Ownership eliminated duplication-induced action flips in the matched audit, from 4/15 to 0/15. The minimum convex gap across 126,536 plans was `−3.469446951953614e-18`.

### Verification and limitations

Base reproduced 39/45 archived histories within `1e-8`. The untouched runner reproduced all six discrepant local histories on raw HV, utility, CVR and allocation counts. Historical discrepancies remain unresolved.

RZDT2 targets 350 and 450 exceeded the budget and were replaced with explicitly labeled targets 100 and 200. Three other targets required the next discretionary decision.

**`git diff --stat s_hetmoo_2026/` was completely empty.** The protected tree also matched `042b1ef`. Confirmation seeds remained untouched.

### Deliverables

[Technical report](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_b_ownership_ablation/exp_b_report.md>) · [Full results JSON](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_b_ownership_ablation/exp_b_results.json>) · [Reproduction harness](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_b_ownership_ablation/run_exp_b.py>)

