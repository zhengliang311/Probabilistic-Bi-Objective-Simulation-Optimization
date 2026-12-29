# Stage-2A-R2 Full 200-Run Slurm-Lease Pilot Dossier & Forensic Root-Cause Autopsy (`SCAP-HetKG`)

- **Date**: 2026-12-29
- **Round**: 21 (`batch_021_scap_hetkg_stage2a_r2_slurm_pilot`)
- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Audited R2 Build Commit**: `c7c2621` (`SCAP_R2_Now.patch` applied verbatim; `1,098 / 1,100` physical core LOC; `0` diff in `runner.py`, `__init__.py`, `lean/`, and all 24 protected directories; `116/116` `pytest -W error`; `16/16` Lean 4.37.1 theorems; independent fresh `read-only` Codex `gpt-6.3-astra @ ultra` audit `02_codex_audit.md`: **`P0_COUNT = 0`, `AUDIT_VERDICT = PASS`**)
- **Source SHA-256 (Local & Remote HPC)**: `36db81197412d0e56523f8d84195d1e405158bcb2c89909e933b22e8a2f70247`
- **Pilot Execution & Certification**:
  - 1-item remote Slurm-lease canary `t50535` (`Microgrid-BESS-24|B300|SCAP-A|s100`, `slurm_node005`): `rc=0`, `12.6s`, `complete=True`, `U_cov = +0.0145, HV = 0.0217, CVR = 0.000`.
  - Full 200-run Stage-2A-R2 pilot (`t50536..t50575`, 40 five-run LPT shards on pure Slurm lease `slurm_node001/002/004/005/006`, dev seeds `100..104` strictly isolated; confirmation seeds `300..319` 100% sealed): **40/40 shards done, 0 failed, 0 cancelled in 17m33s**.
  - Merge certificate (`stage2a_r2_results/MERGE_CERTIFICATE_STAGE2A_R2.json`): **`complete=True`, `200/200` valid items, `40/40` valid receipts, `0` errors**.

---

## 1. Executive Summary & `SCAP_R2_Gate.py` Outcome

`SCAP_R2_Now.patch` produced a **large, statistically consistent improvement over R1**, with **`SCAP-A` clearly outperforming `SCAP-C`** across all overall criteria, **BUT BOTH ROUTES FAILED `SCAP_R2_Gate.py`** (`SCAP-A`: **7/17** positive-service wins vs `12/17` hurdle; `SCAP-C`: **5/17** wins, `min LOSO = -0.000661`).

| Metric (Dev Seeds 100–104, 20 Cells) | R1 `SCAP-A` | **R2 `SCAP-A`** | Delta (R2-A vs R1-A) | R1 `SCAP-C` | **R2 `SCAP-C`** |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Mean $U_{\mathrm{cov}}$ (20 cells)** | `+0.37564` | **`+0.39393`** | **`+0.01829`** (`min LOSO = +0.01437`) | `+0.37663` | `+0.38432` |
| **Ops Mean $U_{\mathrm{cov}}$ (6 cells)** | `+0.10640` | **`+0.11993`** | **`+0.01353`** | `+0.06544` | `+0.10832` |
| **Mean CVR (20 cells)** | `0.2244` | **`0.1452`** | **`-0.0792` (-35.3%)** | `0.2194` | `0.1650` |
| **Mean Within-Cell Rank (A vs C)** | — | **`1.25`** | — | — | `1.75` |
| **Positive-Service Wins vs All 6 Baselines** | `5/17` | **`7/17`** | **`+2`** | `3/17` | `5/17` |
| **`Homo-Null-20` Total Splits (15 runs)** | `80` | **`0`** | **`-80` (PASS `<= 2`)** | `87` | **`0`** |
| **Non-Null Total Splits (85 runs)** | — | **`48`** (`0.56/run`) | — | — | **`33`** (`0.39/run`) |
| **`Het-RZDT2` Dual-Island Seeds (of 15)** | — | **`15/15` (5/5 each)** | PASS | — | **`15/15` (5/5 each)** |
| **Max `mix_loss` Identity Error** | — | **`6.82e-13`** | PASS (`<= 1e-9`) | — | **`5.40e-13`** |
| **Mean / Max Wall Time (s)** | `47.3 / 176.5` | **`32.1 / 235.1`** | **-32.1% faster** (PASS `<=90/300`) | `55.4 / 212.1` | **`33.8 / 205.4`** |

### Exact `SCAP_R2_Gate.py` Output
- **`SCAP-A`**: `positive wins 7 of 17, min LOSO 0.014368 — SUMMARY FAIL`
  - **Passed cells (7/20)**: `ED-Staff-24 B=300 (+0.2124 vs SAASBO +0.1646, SHetKG +0.1077)`, `ED-Staff-24 B=500 (+0.2436, CVR=0.00 vs SAASBO +0.2287)`, `ED-Staff-24 B=800 (+0.2547, HV=0.610, CVR=0.04 — within 0.0010 of SHetKG +0.2557 at CVR=0.15)`, `HD-Nonlin-20 B=800 (+0.5849, HVr=0.960, CVR=0.05)`, `Het-RZDT2 B=500 (+0.5301, CVR=0.00)`, `Het-RZDT2 B=800 (+0.5332, HVr=0.987)`, `Homo-Null-20 B=300 (+0.5064 vs hetGP +0.5015)`. *(Plus `Het-RZDT2 B=300` beat all 6 baselines `+0.5209 vs +0.4837`, missing only CVR `0.0308 > 0.0300` by 0.0008, and `Microgrid B=300` beat all 6 baselines `+0.0049 vs -0.0004` with 4/5 positive HV, missing only `downside` on s102 `-0.0206 < -0.01`!)*
  - **Failed cells (13/20)**:
    - `HD-Nonlin-20 B=300/500`: `HVr 0.929/0.947` vs `SHetKG 0.977/0.986`, `U_cov +0.568/+0.552` vs `+0.609/+0.614`, `CVR 0.06/0.14`
    - `HD-Skewed-20 B=300/500/800`: `HVr 0.893/0.933/0.932` vs `SHetKG 0.947/0.960`, `CVR 0.19/0.14/0.13`
    - `HD-Spectral-30 B=300/500`: `HVr 0.867/0.875` vs `SHetKG 0.945/0.958`, `CVR 0.25/0.31` (**`infeasible singletons = 2.8 / 5.6 per run`**!)
    - `Homo-Null-20 B=500/800`: **budget monotonicity inversion** (`+0.5064 -> +0.4927 -> +0.4609`, `CVR 0.03 -> 0.06 -> 0.09`, `b = 0.0047 -> 0.0109 -> 0.0213`)
    - `Microgrid-BESS-24 B=300/500/800`: **budget monotonicity inversion** (`+0.0049 -> +0.0033 -> +0.0007`, `CVR 0.33 -> 0.47 -> 0.47`, vs `SHetKG -0.0059 -> +0.0054 -> +0.0114`)
- **`SCAP-C`**: `positive wins 5 of 17, min LOSO -0.000661 — SUMMARY FAIL` (outperforms `SCAP-A` only on `HD-Spectral-30 B=300/500` with half the CVR `0.12/0.13` vs `0.25/0.31`, `HD-Nonlin-20 B=500`, `Homo-Null-20 B=800`, and `Microgrid B=300`).

---

## 2. Full 20-Cell Table (R1-A -> R2-A vs R2-C vs Best Frozen Baseline & `SHetKG`)

| Cell | R1 `SCAP-A` | **R2 `SCAP-A`** (`splits/5`, `rep_calls`, `sing`) | **R2 `SCAP-C`** (`splits/5`, `sing`) | Best Frozen Base | `SHetKG` |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `ED-Staff-24 B=300` | `+0.1364` (CVR `.23`) | **`+0.2124`** (HV `.494`, CVR `.10`, `1`, `73`) | `+0.1936` (HV `.504`, CVR `.10`, `2`) | `+0.1646` (`SAASBO`) | `+0.1077` (`.528`, `.38`) |
| `ED-Staff-24 B=500` | `+0.2366` (CVR `.00`) | **`+0.2436`** (HV `.566`, CVR `.00`, `5`, `160`) | `+0.2176` (HV `.506`, CVR `.00`, `4`) | `+0.2287` (`SAASBO`) | `+0.2011` (`.576`, `.17`) |
| `ED-Staff-24 B=800` | `+0.2518` (CVR `.03`) | **`+0.2547`** (HV `.610`, CVR `.04`, `7`, `341`) | `+0.2396` (HV `.557`, CVR `.00`, `7`) | `+0.2557` (`SHetKG`) | `+0.2557` (`.615`, `.15`) |
| `HD-Nonlin-20 B=300` | `+0.5419` (CVR `.15`) | `+0.5684` (HVr `.929`, CVR `.06`, **`0`**, `37`, `1.0`) | `+0.5405` (HVr `.920`, CVR `.06`, `2`, `1.0`) | `+0.6086` (`SHetKG`) | `+0.6086` (`.977`, `.01`) |
| `HD-Nonlin-20 B=500` | `+0.5493` (CVR `.14`) | `+0.5524` (HVr `.947`, CVR `.14`, `3`, `73`, `2.4`) | `+0.5785` (HVr `.946`, CVR `.09`, `2`, `0.8`) | `+0.6139` (`SHetKG`) | `+0.6139` (`.986`, `.01`) |
| `HD-Nonlin-20 B=800` | `+0.5372` (CVR `.20`) | `+0.5849` (HVr `.960`, CVR `.05`, `4`, `144`, `1.2`) | `+0.5403` (HVr `.935`, CVR `.18`, `3`, `1.6`) | — | — |
| `HD-Skewed-20 B=300` | `+0.4966` (CVR `.16`) | `+0.5010` (HVr `.893`, CVR `.19`, `1`, `49`, `0.8`) | `+0.4864` (HVr `.918`, CVR `.20`, `1`, `2.2`) | `+0.5311` (`SHetKG`) | `+0.5311` (`.947`, `.05`) |
| `HD-Skewed-20 B=500` | `+0.5241` (CVR `.20`) | `+0.5195` (HVr `.933`, CVR `.14`, `2`, `95`, `1.2`) | `+0.4587` (HVr `.918`, CVR `.27`, `3`, `3.8`) | `+0.5496` (`BoTorch`) | `+0.5382` (`.960`, `.06`) |
| `HD-Skewed-20 B=800` | `+0.4700` (CVR `.23`) | `+0.5024` (HVr `.932`, CVR `.13`, `3`, `173`, `1.4`) | `+0.4874` (HVr `.924`, CVR `.25`, `3`, `5.2`) | — | — |
| `HD-Spectral-30 B=300` | `+0.3407` (CVR `.41`) | `+0.4437` (HVr `.867`, CVR `.25`, `1`, `47`, **`2.8`**) | `+0.4544` (HVr `.880`, CVR `.12`, **`0`**, `1.6`) | `+0.5120` (`SHetKG`) | `+0.5120` (`.945`, `.01`) |
| `HD-Spectral-30 B=500` | `+0.4013` (CVR `.11`) | `+0.4425` (HVr `.875`, CVR `.31`, `1`, `68`, **`5.6`**) | `+0.4625` (HVr `.888`, CVR `.13`, **`0`**, `2.4`) | `+0.5168` (`SHetKG`) | `+0.5168` (`.958`, `.01`) |
| `Het-RZDT2 B=300` | `+0.5266` (CVR `.00`) | **`+0.5209`** (HVr `.964`, CVR `.03`, `6`, `86`, `0.0`) | **`+0.5206`** (HVr `.964`, CVR `.03`, `2`, `0.0`) | `+0.4837` (`SAASBO`) | `+0.4481` (`.831`, `.01`) |
| `Het-RZDT2 B=500` | `+0.5314` (CVR `.00`) | **`+0.5301`** (HVr `.979`, CVR `.00`, `6`, `142`, `0.0`) | **`+0.5292`** (HVr `.980`, CVR `.02`, `2`, `0.0`) | `+0.4926` (`SHetKG`) | `+0.4926` (`.912`, `.01`) |
| `Het-RZDT2 B=800` | `+0.5364` (CVR `.01`) | **`+0.5332`** (HVr `.987`, CVR `.03`, `6`, `201`, `0.0`) | **`+0.5322`** (HVr `.986`, CVR `.03`, `2`, `0.0`) | `+0.4931` (`SHetKG`) | `+0.4931` (`.912`, `.01`) |
| `Homo-Null-20 B=300` | `+0.4577` (CVR `.08`) | **`+0.5064`** (HVr `.942`, CVR `.03`, `0`, `46`, `0.4`) | `+0.4753` (HVr `.928`, CVR `.09`, `0`, `0.2`) | `+0.5015` (`hetGP`) | `+0.4832` (`.943`, `.07`) |
| `Homo-Null-20 B=500` | `+0.4574` (CVR `.19`) | `+0.4927` (HVr `.951`, CVR `.06`, `0`, `87`, `0.6`) | `+0.4644` (HVr `.938`, CVR `.12`, `0`, `0.6`) | `+0.5199` (`BoTorch`) | `+0.5093` (`.950`, `.03`) |
| `Homo-Null-20 B=800` | `+0.5038` (CVR `.08`) | `+0.4609` (HVr `.949`, CVR `.09`, `0`, `154`, `0.4`) | `+0.5061` (HVr `.945`, CVR `.04`, `0`, `0.4`) | — | — |
| `Microgrid-BESS-24 B=300` | `+0.0000` (0/5 pos) | **`+0.0049`** (HV `.014`, CVR `.33`, `0`, `68`, 4/5 pos) | **`+0.0073`** (HV `.011`, CVR `.35`, `0`, 4/5 pos) | `-0.0004` (`SAASBO`) | `-0.0059` (`.006`, `.44`) |
| `Microgrid-BESS-24 B=500` | `+0.0074` (3/5 pos) | `+0.0033` (HV `.014`, CVR `.47`, `1`, `126`, 4/5 pos) | `-0.0010` (HV `.009`, CVR `.68`, `0`, 3/5 pos) | `+0.0054` (`SHetKG`) | `+0.0054` (`.013`, `.15`) |
| `Microgrid-BESS-24 B=800` | `+0.0062` (2/5 pos) | `+0.0007` (HV `.011`, CVR `.47`, `1`, `250`, 3/5 pos) | `-0.0073` (HV `.010`, CVR `.55`, `0`, 3/5 pos) | `+0.0114` (`SHetKG`) | `+0.0114` (`.017`, `.04`) |

---

## 3. Five Quantitatively Verified Forensic Root Causes (Zero Speculation)

We instrumented exact Stage-2A-R2 trajectories (`autopsy_r2_failures.py` + `probe_r2_mechanisms.py` + HPC R1-vs-R2 JSONL comparison) on the failing cells. Every claim below is backed by exact terminal trace numbers:

### Root Cause 1 — Scale-Fragile Split E-Value Kills Heteroscedastic Partitions (`gain = -156, -372` on `lr_mle = +38.8`)
In `variance_event.py:175`, `_screen` compares **fixed absolute** pre-panel child variances `v = child[side]` against the **panel-rescaled** pooled null `null = t[idx].sum()/k[idx].sum()`:
- When a fresh 16-df panel lands in a noisier or quieter sub-region of the remaining $d-1$ active coordinates, `null` rescales by $c$ while `child` stays frozen, driving `gain` catastrophically negative even when the variance ratio is massive and in the exact predicted direction:
  - `HD-Spectral-30 B=300 A s101 (o=2, k_tot=29)`: `child = [0.001085, 0.005345]` (5× ratio), fresh panel `panel_u = [0.003584, 0.561757]` (**157× ratio, exact same sign, `lr_mle = +38.78`**), yet **`gain = -372.31` (REJECTED!)**.
  - `HD-Nonlin-20 B=300 A s100 (o=2, k_tot=28)`: `child = [0.00548, 0.001894]` (2.9× ratio), fresh panel `panel_u = [0.070365, 0.027422]` (2.6× ratio, same sign, `lr_mle = +1.50`), yet **`gain = -156.23` (REJECTED!)**.
  - `HD-Spectral-30 B=300 A s101 (o=2, k_tot=47)`: `child = [0.002125, 0.281425]` (132× ratio), fresh panel `panel_u = [0.000099, 0.000245]` (2.5× ratio, same sign), yet **`gain = -67.74` (REJECTED!)**.
- Furthermore, because only fresh `r >= 2` blocks add contrast degrees `k`, `B=300` has only `~28–34` total contrast degrees — so failing the very first test at `k_tot = 28` locks `SCAP-A` into a **single homoscedastic leaf** for the entire run (`0/5` splits on `HD-Nonlin-20 B=300`, `1/5` on `HD-Spectral-30 B=300/500`, `0/5` on `Microgrid B=300`), leaving `var_ratio` spanning **`0.15×–70.56×`** (`HD-Spectral-30 B=500 A s100`) and causing single noisy `n=1` draws at loud infeasible sites (`true_sv = 0.889` vs predicted `sv = 0.069` -> **165× precision overstatement**) to collapse GP `sd_g = 0.059` with **`17σ` mean error (`mu_g = -1.204` vs `true_g = -0.193`, `p = 1.000`)**!
- **Mathematical candidate checked locally**: A **proper discrete scale-mixture E-value** $E_{\mathrm{mix}} = \frac{1}{|C|}\sum_{c \in C} E(c \cdot \text{child})$ (e.g., $C = \{4^{-3},\dots,4^{3}\}$) satisfies $\mathbb{E}_{H_0}[E_{\mathrm{mix}} \mid \mathcal{F}_{\text{start}}] \le 1$ by exact linearity + Fatou even under scale-dependent adversarial stopping (`50,000` MC trials with nasty scale-dependent adversary: `E[E_mix] = 0.124 <= 1.0`, `P(pass) = 0.00000`), keeps `Null` scores negative (`-3.59, -5.01`), and rescues `Spectral A101 o=2 (k=29)` from **`-372.3` to `+11.83 > 9.57`**. *(Note: We also tested the improper Haar/Beta ratio E-value and verified it FAILS martingale validity under scale-dependent adaptive stopping, `E[E] = 1.364 > 1`, so we explicitly rule out improper Haar integration.)*

### Root Cause 2 — Negative Probit Shift `b < 0` Poisoning Turns Variance Over-Estimation into Massive False Positives (`FP = 47–83`)
Because `splits = 0` inflates `sv` on quiet visited sites (`var_ratio` `med = 7.28, p90 = 28.61` on `HD-Skewed-20 B=500`; `med = 3.09, p90 = 70.56` on `HD-Spectral-30 B=500`), `Event` observes fewer exceedances than inflated `sv` predicts and drives the 1D probit shift **deeply NEGATIVE**:
- `HD-Spectral-30 B=500 SCAP-C s100` (pure Gaussian noise!): **`beta = -1.0870`, `weights(G,T) = [0.0, 1.0]`**, lowering $z_*$ from `1.645` to **`0.558`** globally, turning `pG = 0.489 -> p = 0.953` (`id=125`) and `pG = 0.509 -> p = 0.948` (`id=218`), creating **`83` false positives (`FP(p>=.75) = 83`)**!
- `HD-Spectral-30 B=500 SCAP-A s100` (pure Gaussian noise!): **`beta = -0.6381`, `weights = [0.0008, 0.9992]`**, `FP = 47`, `infeasible singletons = 5.6/run` (`CVR = 0.31`, worse than R1 `0.11`)!
- `HD-Skewed-20 B=500 SCAP-A s100` (heavy right-skewed shifted-exponential noise, true $z_{0.95} = +2.00 > +1.645$!): **`beta = -0.5984` (OPPOSITE SIGN OF TRUE TAIL SKEW!)**, `weights = [0.0, 1.0]`, `FP = 20`!

### Root Cause 3 — Constraint-Blind Proposals & Unconstrained Trend Screening Create an Irreducible **Oracle Archive HVr Ceiling Gap (`-0.04` to `-0.08` below `SHetKG`)**
Computing the **Oracle Archive Feasible HVr** (the best possible HVr achievable if an oracle knew exact feasibility of every visited site in `SCAP`'s terminal archive) isolates **discovery failure** from **admission failure**:

| Terminal Run | Reported HV/HVr | **Oracle Archive Feasible HV/HVr** | Gap (Admission) | **`SHetKG` Reported Mean HV/HVr** | **Gap (Discovery Ceiling!)** |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `HD-Nonlin-20 B=500 A s103` | `0.9299` | **`0.9449`** | `+0.0149` | **`0.986`** | **`-0.041`** |
| `HD-Skewed-20 B=500 A s100` | `0.9493` | **`0.9545`** | `+0.0053` | **`0.960`** | **`-0.006`** |
| `HD-Spectral-30 B=500 A s100` | `0.8534` | **`0.8818`** | `+0.0284` | **`0.958`** | **`-0.076`** |
| `HD-Spectral-30 B=500 C s100` | `0.8837` | **`0.8910`** | `+0.0073` | **`0.958`** | **`-0.067`** |
| `Microgrid-BESS-24 B=800 A s102` | `0.0000` | **`0.0129`** (`22/591` feas) | `+0.0129` | **`0.017`** | **`-0.004`** |
| `Homo-Null-20 B=800 A s104` | `0.9425` | **`0.9644`** | `+0.0219` | `0.950` (`B=500`) | `+0.014` |

Even with an **oracle feasibility classifier**, `SCAP` never even visited the `0.986` (`HD-Nonlin-20`) or `0.958` (`HD-Spectral-30`) Pareto region! Direct code inspection of `mean_proposals.py` & `acquisition_report.py` reveals three exact causes:
1. `proposals()` (`mean_proposals.py:254, 265-267`) runs the coordinate sweep AND selects `front` centers purely on **unconstrained** `(f1, f2)`, completely ignoring feasibility `p` — sweeping straight into deeply infeasible corners on `HD-Nonlin-20`, `HD-Spectral-30`, and `Microgrid-BESS-24`!
2. `Policy.choose()` (`acquisition_report.py:211-215`) builds the `new` slate using `by_cost = lcb.argsort()` on **unconstrained quadratic-trend** LCB (`model.screen(U)` drops GP residuals AND ignores `mu[:, 2] + z*sigma <= tau_e`), while `boundary` selects strictly by `|margin + 0.674|` ignoring objectives `(f1, f2)`!
3. When `sol.indices` (`front`) has `20–30` sites, `old = interleave(front, edge)[:16]` (`acquisition_report.py:217`) drops over half of the reported front from the slate — leaving `n=1` reported front singletons invisible to repeat planning (`med_n = 1.0` on the oracle front across all 5 synthetic autopsies!).

### Root Cause 4 — High-$N$ Mean Posterior Under-Dispersion & Selection Bias (`Homo-Null-20 B=800` Monotonicity Inversion)
Even on pure homoscedastic Gaussian `Homo-Null-20 B=800 SCAP-A s104` (`splits = 0`, `var_ratio(med=1.00, p10=0.94, p90=1.03)`, `beta = -0.004`, `weights = [0.990, 0.010]`):
- `U_cov` **fell** from `+0.5064 (B=300)` -> `+0.4927 (B=500)` -> `+0.4609 (B=800)` (`b` rose `0.0047 -> 0.0109 -> 0.0213`).
- Autopsy on `s104` (`n_unique = 477`) shows exact GP mean under-dispersion (`GP_g_z`: `med = 0.79, p90 = 1.89` vs nominal `0.67, 1.64`):
  - `id=141` (`n=8, E=0`): `mu_g = -0.141`, **`sd_g = 0.013`** (`2.2×` smaller than sample-mean SE `0.080/sqrt(8) = 0.0283`!), while `true_g = -0.111` (`margin_true = +1.39 < 1.645`, truly infeasible!), yielding `pG = 0.867`!
  - `id=237` (`n=3, E=0`): `mu_g = -0.149`, **`sd_g = 0.015`** (`3.1×` smaller than `0.080/sqrt(3) = 0.0462`!), while `true_g = -0.109` (`margin_true = +1.36`), yielding `pG = 0.868`!
- Because `MeanModel` selects an oversmoothed/low-rank kernel with unprofiled `scale` (`Y.std(0)`) and `tau2 = scale^2 / p`, posterior `sd_g` shrinks far below local misspecification bias as `n_unique -> 500`, and selecting the top Pareto front across 477 candidates harvests the most negatively biased `mu_g` points (`3×` failed-only penalty in `U_cov`).

### Root Cause 5 — `Microgrid-BESS-24` Monotonicity Inversion (`+0.0049 -> +0.0033 -> +0.0007`)
On `Microgrid-BESS-24 B=800 s102` (`U = -0.0285, CVR = 1.00, 0 splits, n_unique = 591, 22 feasible visited`):
- Despite `250` optional repeat calls across the run, `splits = 0` leaves `sv = 0.274` globally flat across designs with `~18×` true heteroscedasticity and heavy storm-day right tails (`z95 ~ 2.05–2.27`).
- `Event` learned only `beta = +0.134` (`weights = [0.76, 0.24]`), admitting `id=350 (n=2, E=0, mu=2.888, sv=0.274, p=0.995, oos_v=0.191)` and `id=295 (n=6, E=0, mu=2.975, sv=0.274, p=0.975, oos_v=0.191)` while missing the 4 truly feasible front points (`ORACLE_ARCH_HV = 0.0129`).

---

## 4. Questions for `6.3 Astra Pro` (Max) — Seeking ≥2 Concrete, Lean (`<= 1,100` LOC) R3 Breakthrough Paths

We are holding Stage-2B and confirmation (`seeds 300..319` remain 100% sealed) and keeping **SCAP-A** as our primary focus (with **SCAP-C** as structural challenger if justified). Please critically analyze the 200-run Stage-2A-R2 results and the 5 root causes above, and give us:

1. **Verdict on the 5 Root Causes**: Do you confirm all 5 attributions from the evidence, or is any single mechanism even more primary (e.g., why did `SHetKG` hit `HVr = 0.977/0.986` on `HD-Nonlin-20` and `0.945/0.958` on `HD-Spectral-30` with `CVR = 0.01` while `SCAP`'s *oracle archive* reached only `0.945` and `0.882`)?
2. **≥2 Concrete, Principled, Lean (`<= 1,100` core physical LOC) R3 Architectural Solutions** covering:
   - **(a) Heteroscedastic Variance Learning & Valid Split Power**: Should R3 replace the fixed-scale split E-value with our Tonelli-valid discrete scale-mixture E-value $E_{\mathrm{mix}}$ (and should panel degrees or nomination change for `B=300`), OR is there an even cleaner/stronger valid sequential test + `MeanModel` / `Variance` coupling? Should we still keep `SCAP-C` or focus on a unified superior route?
   - **(b) Preventing Negative-`beta` Tail Poisoning & Fixing `Microgrid-BESS-24` Admission**: Should the 1D probit shift enforce $b \ge 0$ (one-sided conservative tail inflation only — never discounting Gaussian quantile below $z_{1-\alpha}$!) or separate scale-misspecification from tail skewness, and how should admission handle heavy-tailed bimodal risk (`oos_v = 0.19` with `E=0` at `n=2..6`) without cheating or problem-specific branching?
   - **(c) Breaking the HD Discovery Ceiling (`ORACLE_ARCH_HV`) & Fixing `Homo-Null-20 B=800` Mean Overconfidence**: How should we fix (i) constraint-aware `proposals()` & `Policy.choose()` screening (using feasible front + feasibility-weighted LCB + full GP screening on shortlisted candidates), AND (ii) `MeanModel` kernel/scale/variance calibration so `sd_g` does not under-disperse by `2×–3×` at `n_unique = 477` (`Homo-Null-20 B=800`) AND discovers `HVr >= 0.96–0.98` on `HD-Nonlin-20` & `HD-Spectral-30`?
3. **Exact Theoretical Proof Obligations (Theorems 1–4 + Lean)** for the recommended R3 path so it remains publication-grade for *Operations Research*.
4. **Clear Decision Contract & Verification Protocol** for Stage-2A-R3 (`seeds 100..104`) before advancing to Stage-2B (`NoCrossSiteVar` + 5 matched ablations).
