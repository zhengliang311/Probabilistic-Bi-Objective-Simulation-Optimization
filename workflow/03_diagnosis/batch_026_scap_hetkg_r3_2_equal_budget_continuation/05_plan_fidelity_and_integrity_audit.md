# Round 26 Plan-Fidelity, Integrity & Forensic Audit Dossier — Equal-Budget Common-Continuation (`ContQ_HalfHorizon`)

- **Date**: 2026-12-30
- **Repository & Branch**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` · branch `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Round 26 Scope**: Zero-lease execution of the prespecified falsification protocol from `batch_025/attachments/SCAP_Round25_Review.md` (§6) on dev seeds `100..104` only (**0 Slurm runs**, **0 confirmation seeds `300..319`**).
- **Headline Verdict**: **STRICT STOP-SCREEN ENFORCED (`1/2` PASS, Part 3 WITHHELD)** — `ContQ_HalfHorizon` decisively **PASSED `ED-Staff-24 B=300`** (`U = +0.191022, 5/5 pos, CVR = 0.040`, beating `c64` `+0.172490` by `+0.0185` and `upside64` `+0.142874` by `+0.0481`) and jumped **`Het-RZDT2 B=300`** by **`+0.1052`** (`HVr = 0.958538, U = +0.517206, 5/5 dual, Arch = 0.986785, CVR = 0.0318, s104 = 0.991132`), falling **`0.001462`** short of the unrounded `0.960` hurdle. No rounding, no retuning on dev seeds, and no Part 3 runs were launched.

---

## 1. Plan-Fidelity Alignment Matrix (vs `SCAP_Round25_Review.md` §6 & `workflow/ROADMAP.md` §5)

| Prescribed Requirement | Status | Concrete Evidence |
| :--- | :--- | :--- |
| **Part 1 Fixed-History Shadow Diagnostic BEFORE Any New Trajectories** | **EXACT** | Replayed all 10 unmodified `c64` histories (`ED B=300` & `RZDT2 B=300`, `s100..104`), `max |replay diff| = 0.0` vs `dp4c_64anti_results.json`, `0` duplicate slate rows across `1,582` decisions, `9,294/9,294` completions exact cost `H`, `950/7,745` ties with `max |Δ| = 0.0` (`exp_cont/part1_fixed_history_report.md`). |
| **Predeclare Exactly ONE Candidate Before New Trajectories** | **EXACT** | Timestamped predeclaration `01_part2_predeclaration.md` committed strictly from Part 1 read-only diagnostics prior to launching Part 2: selected `ContQ_HalfHorizon` (`k = max(1, H//4)` pairs + greedy completion `H - 2k`, isolated `self.cont = rng.spawn(1)[0]` stream, `tuple(X[i])` tie-break, empty-paid guard). |
| **Hard Part 2 Stop-Screen (`ED` + `RZDT2`, 10 Runs, Zero Rounding)** | **EXACT** | Ran strictly 10 trajectories (`run_part2_contq.py`). `ED` PASS (`0.191022 >= 0.15`, `5/5`), `RZDT2` FAIL (`0.95853843 < 0.960`, `5/5 dual`). Part 3 (`45` runs) automatically withheld (`part3_executed = false`). |
| **Complexity Cap `<= 1,100` Core Physical LOC & Invariants** | **EXACT** | `1,100 / 1,100` physical lines across the 5 `s_hetmoo_scap` modules (manifest SHA `5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909`); fixed-action `NoCross` invariance PASS (`7/7` checks); RNG isolation, empty-paid guard, `18/18` budget conservation, and `Δ = 0.0` tie identity verified (`part2_contq_results.json`). |
| **Zero Cheating / Zero Protected Edits / Zero Slurm / Sealed Confirmation** | **EXACT** | `git diff --stat s_hetmoo_2026/` empty; `0` problem-specific logic/caps/quotas; all 3 split channels retained; `.75` threshold untouched; `0` Slurm jobs; `seeds 300..319` 100% sealed. |

---

## 2. Part 1 Fixed-History Shadow Results (Why `Cont1_Exact` Failed & Why `ContQ` Was Predeclared)

On the 10 frozen unmodified `c64` trajectories (`ED N=812`, `RZDT2 N=737`, `RZDT2 3-late-zero N=334`):

| Continuation Rule | `ED` Win / `>2SE` % | `ED s102` Empty Win % | `RZDT2` Win / `>2SE` % | `RZDT2` 3-Late Zero Win % | `RZDT2` 3-Late Zero Elig (`a -> b`) | Mean Fresh Cost (`ED / RZ`) | Mean `Δ×10³` (`ED / RZ`) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Cont1_Exact` (`k=1`) | 28.45 / 4.31 | **42.55** | 27.68 / 3.66 | 25.75 | `0.07% -> 0.41%` (`+0.34 pp`) | 0.058 / 0.064 | -0.193 / -0.175 |
| `Cont2_TwoPair` (`k=min(2,H//2)`) | 26.35 / 4.31 | 38.30 | 29.85 / 2.58 | 29.64 | `0.07% -> 1.42%` (`+1.35 pp`) | 0.123 / 0.096 | -0.383 / -0.200 |
| **`ContQ_HalfHorizon` (`k=max(1,H//4)`)** | **5.05 / 0.00** | **12.77** (`0% >2SE`) | **29.72 / 2.44** | **32.63** (`s100: 70.4%`) | **`0.07% -> 7.94%` (`+7.87 pp`)** | **0.860 / 0.919** | **-5.083 / -0.841** |
| `ContH_FullCommit` (`k=H//2`) | 0.74 / 0.00 | 0.00 | 6.78 / 0.95 | 8.68 | `0.07% -> 10.17%` (`+10.10 pp`) | 6.778 / 4.664 | -41.986 / -18.528 |
| `Cont1_ProbWeighted` | 29.43 / 7.76 | 31.91 | 27.68 / 10.18 | — (`0/339` nom.) | — | 0.036 / 0.050 | -0.026 / -0.025 |

**Key Mechanical Findings from Part 1**:
1. **Literal `Cont1_Exact` (`[b] + greedy(H-2)`) lacks discrimination**: Because `Plan.greedy` weights sites by probability-weighted `revelation()`, greedy immediately abandons low-`p` challenger `b` after 1 forced pair (`+0.34 pp` eligibility gain, `+0.000 pp` on `RZDT2 s104` where `24/28` wins occurred without `b` ever reaching `.75`), while firing MORE often on `ED` (`28.45%`, `42.55%` on `s102 empty`) than on `RZDT2` (`27.68%`).
2. **`ContH_FullCommit` (`k = H//2`) is over-committed**: Displaces `4.66–6.78` fresh openings (`Lost = 37–62%`), collapsing `RZDT2` win rate to `6.78%` (`Mean Δ = -18.5e-3`).
3. **`ContQ_HalfHorizon` (`k = max(1, H//4)` pairs = 50/50 split of remaining horizon)** created a `5.89x` win-rate separation (`29.72%` RZDT2 vs `5.05%` ED, `0.00% >2SE` on ED, `23x` stronger direct certification `+7.87 pp` on weak `RZDT2` histories) with only `+1.41s / 300-call run` overhead.

---

## 3. Part 2 Stop-Screen Results vs `c64`, `upside64`, `R2 SCAP-C`, and Frozen Baselines

| Cell (`B=300, s100..104`) | `ContQ_HalfHorizon` (R26 Win) | `c64` (R25 Win / Linux) | `upside64` (R25 Linux) | `R2 SCAP-C` (HPC) | Best Frozen External Baseline (`fh_dev.json`) | `SHetKG` (`fh_dev.json`) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **`ED-Staff-24`** (`U_cov`, `pos/5`, `CVR`) | **`+0.191022` (`5/5`, `.040`) [PASS]** | `+0.172490` (`5/5`, `.000`) | `+0.142874` (`4/5`, `.343`) [FAIL] | `+0.1936` (`5/5`, `.10`) | `+0.1646` (`SAASBO-cMOO`) | `+0.1077` (`.38`) |
| **`Het-RZDT2`** (`HVr`, `U_cov`, `dual`, `CVR`, `Arch`) | **`0.958538` / `+0.5172` (`5/5`, `.032`, `.9868`) [FAIL -0.00146]** | `0.8533 / 0.8521` / `+0.460` (`4/5`, `.034`, `.9828`) | `0.973784` / `+0.5249` (`5/5`, `.046`, `.9805`) | `0.964` / `+0.5206` (`5/5`, `.03`) | `+0.4837` (`SAASBO-cMOO`) | `0.831` / `+0.4481` (`.01`) |

**Per-Seed Breakdown (`ContQ_HalfHorizon`, `part2_contq_results.json`)**:
- **`ED-Staff-24`**: `s100=+0.2564 (0 CVR)`, `s101=+0.1308 (0 CVR)`, **`s102=+0.2302 (7 sites, 0 CVR, 136 unique vs 90 c64 / 81 upside64)`**, `s103=+0.1843 (.20 CVR)`, `s104=+0.1534 (0 CVR)`. Continuation flipped only `37/857` (`4.3%`) decisions, completely protecting `ED` fresh-opening exploration (`123.2` mean unique sites vs `107.2` `c64` and `116.2` `upside64`).
- **`Het-RZDT2`**: `s100=0.9400 (0 CVR)`, `s101=0.9449 (.10 CVR)`, `s102=0.9385 (0 CVR)`, `s103=0.9782 (.059 CVR)`, **`s104=0.9911 (0 CVR)`**. `5/5` dual-island reports, `0.0318` mean CVR (lower than both `c64` `.0340` and `upside64` `.0459`), `0.9868` mean archive HVr.

---

## 4. Root-Cause Forensic Breakdown of the `0.00146` `Het-RZDT2` Gap

Post-run inspection of `ContQ_HalfHorizon` on `Het-RZDT2 s100, s101, s102` (read-only local trace) isolated **two interacting mechanisms**:

1. **Left-Island Origin Certification & Finite-Sample Noise**:
   - Under `ContQ_HalfHorizon`, origin `(0,0,0,0,0)` (true $\mu_G = -0.210$, true $\sigma_G = 0.11084$, true margin $-0.0277 = 0.25\sigma$) ALREADY received substantial replications: `s100: n=34 (K=17, mu_emp=-0.1860, sd_all=0.1246, sd_shr=0.1195, p=0.2952)`, `s101: n=44 (K=20, mu_emp=-0.1985, sd_all=0.1258, sd_shr=0.1224, p=0.4595)`, `s102: n=30 (K=15, mu_emp=-0.2130, sd_all=0.1191, sd_blk=0.1392, sd_shr=0.1137, p=0.3507)`, `s103: n=16 (p=0.9987)`, `s104: n=63 (p=0.9845)`.
   - On `s100` (`H_ori = [244..158, 5, 3]`) and `s102` (`H_ori = [232..187, 87..69, 3]`), `ContQ` flipped early and then stopped selecting origin in the mid-to-late horizon while `p_ori` sat at `0.30–0.46`.
2. **Heavy Repeat Concentration on Already-Eligible Left-Island Incumbents Starving Right-Island Discovery (`unique = 54..60`, `repeat_calls = 197.6` vs `R2 SCAP-C`'s `79.6`!)**:
   - `ContQ_HalfHorizon` only flipped `16 / 9 / 16` times on `s100 / s101 / s102`, yet total repeat calls jumped to **`210 / 202 / 202`** (`mean 197.6` vs `138.0` for `c64`, `183.0` for `upside64`, and **`79.6` for `R2 SCAP-C`**, which scored `0.964`!).
   - On `s100`, `c64`'s base `Plan.compare` poured **`68` calls** into `site 23 = (0,0,4,0,0)` (`p=0.881`, strictly dominated by `site 40`), **`43` calls** into `site 40 = (0,1,0,0,0)` (`p=0.863`, reported), and **`30` calls** into `site 36 = (0,0,0,14,0)` (`p=0.980`, reported) — **`141` calls on 3 left-island incumbents**! Consequently `unique = 54` missed right-island `(78..82, 0,0,0,0)` (right report started at `(83,0,0,0,0)`, losing `~0.025` HVr on the right island alone even though `(0,1,0,0,0)` already permits `0.9808` HVr!).
   - Similarly on `s102`, `site 49 = (0,2,0,0,0)` (`n=51, p=0.871`), `site 34 = (0,9,0,0,0)` (`n=40, p=0.921`), and `site 43 = (0,15,0,0,0)` (`n=33, p=0.968`) consumed **`124` calls** (`unique = 57`), and on `s101` `site 47 (n=38, p=0.975)` + `site 54 (n=32, p=0.910)` + `site 34 (n=30, p=0.614)` consumed **`100` calls** (`unique = 60`, missing `(78..79, 0,0,0,0)`).

---

## 5. Exact Decision Questions for `6.3 Astra Pro` (Anti-Overfitting & Architectural Crossroads)

We deliberately **refused** to retune `k` (`H//4` vs `H//3`, etc.) on the 5 dev seeds `100..104`. Please review the committed Round 26 artifacts and advise on **two concrete, non-overfitting paths**:

1. **Path A — Principled Parameter-Free Architectural Repair (Zero Magic Fraction `H//4`, `<= 1,100` LOC)**:
   - Why does `c64` + `ContQ` spend `198` repeat calls (`124–141` on 3 already-eligible/dominated left-island incumbents!) on `RZDT2 B=300` while `R2 SCAP-C` achieved `0.964` with `80` repeat calls? Is there a **single, clean, parameter-free** mechanism (e.g., unifying the short-KG menu or equal-budget continuation so BOTH fresh-opening opportunity cost AND high-upside paid certification are priced consistently without an arbitrary `H//4` fraction and without over-polishing already-eligible incumbents)?
2. **Path B — Full Matched Gate A Evaluation of `ContQ_HalfHorizon` (Zero Code Edits, Zero Retuning) vs Scope/Hurdle Judgment**:
   - Alternatively, given that `ContQ_HalfHorizon` was strictly predeclared from Part 1, beat `c64` and all 6 frozen baselines on `ED` (`+0.1910 5/5`), jumped `RZDT2` by `+0.1052` to `0.95854` (`5/5 dual`, `+0.5172` vs best baseline `+0.4837`, missing `0.960` by `0.00146`), and fits `1,100/1,100` LOC with `7/7` `NoCross` invariance: does it warrant running the withheld Part 3 (`Microgrid, Nonlin, Spectral, Null, NoCross, NoSplit`) on Linux/Windows WITHOUT touching the policy, or should `ContQ_HalfHorizon` be archived and replaced by a cleaner Path A mechanism before any full Gate A / Slurm lease?
