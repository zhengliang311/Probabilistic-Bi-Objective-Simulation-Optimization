# Round 16 · One-Page Stage-A0 Post-Mortem & Strategic Decision Brief

**Decision Requested**: Confirm unanimous Stage-A0 freeze of `RPR-HetKG` (`s_hetmoo_v8`, `P0 = 0`) and select the next research mandate (**Option 1 Recommended**). **Zero Stage-A1 runs (`0/130`) and zero blind confirmation runs (`seeds 300..319`) have been executed.**

**Pinned Evidence**: Commit [`921a373`](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/921a37303ddf5a63961ac968d9984d27ef09ace0) (`codex/shetmoo-stage3-20261124` / `main`) · [Codex `P0=0` Sign-Off](02_codex_audit_signoff.md) · [Stage-A0 Dossier](05_plan_fidelity_and_integrity_audit.md) · [6.3 Astra Pro Verdict](attachments/RPR_HetKG_R16_Verdict.md) · [Neon Triage](04_triage_decision.md)

---

## 1. What Stage A0 Proved (Why We Halted Honestly Before Stage A1)

1. **Implementation & Local Math Are Clean (`PASS, P0 = 0`)**: Independent `read-only` Codex signed off `P0 = 0` (`111/111 pytest -W error`), `0/20` protected dirs modified, `A0.1` parent cache replay exact (`<= 3.30e-12`), `A0.2` DP/analytic exact (`0.0` DP error at `m=600`), and Theorem 1 prequential `T` beat `G` on `3/3` problems (`MG -42.15`, `RZ -4.38`, `ED -2.17` nats; `0/2,301` nonconverged tail fits).
2. **Pre-Registered Stage-A0 Gates Failed Decisively**:
   - **`A0.3b` Coupled-Reference Veto (`79/79` Slurm shards, `512 -> 1024` × `16` scrambles)**: `Microgrid-BESS-24` hit **`10.198%`** relative loss (**95% Fieller LCB `10.142% > 10.0%`**, `stable = True` -> **formal `veto`**). Moreover, `frac = 0.0` (0% loss) supplies `80%–95%` of the pooled denominator; on the **later 4 states alone**, coupled regret is **`28.57%` (`ED`), `50.44%` (`MG`), and `68.48%` (`RZ`)**!
   - **`A0.4` Pure-Python `< 100 s` Runtime**: Unmodified parent idle Slurm was `426.42 s`; Pass-5 idle Slurm reached `105.46 s` (`4.04×` speedup, `< 150 s` legacy G4), but final `P0 = 0` `< 100 s` remains **unpassed**.
3. **The Scientific Breakthrough Discovered Inside the Failure (All 4 Propositions Machine-Verified!)**:
   - **Proposition 1 (Exact Pathwise Identity — `U_excl` Redundancy Arbitrage)**: Every prior version of our paper (`OR-v10`, `SHetKG`, `v3–v8`) used $U_{\mathrm{excl}} = \frac{H_+ - cH}{\beta} + \lambda B_{\ge 2}$ ($\lambda = 3$), which **reimburses the failure penalty on multiply-covered failed regions**! Adding an almost-identical clone earns a pure $+3(1-p)I$ redundancy bonus even under identical failure outcomes, AND the exact same discontinuity generates the **`-0.0375`** negative weak-signal information limit!
   - **Offline Causal Proof on `MG frac = 0.25` (`16` fresh scrambles × `256` Sobol = `4,096` draws, `0` sim calls)**: Neutralizing the redundancy bonus (`m -> (m-c)/beta`) removes **`117.19%`** of the `site 226 - chosen 1755` gap (**95% Fieller LCB `116.89%` >> `50%`**) and **flips the ranking back to `chosen 1755 > site 226`**! Forbidding `{226, 211}` alone removes `0.0003972` (`53.34%` of `site 226`'s gain, `105.4%` of the gap).
   - **Proposition 2 (Single-Site Impossibility)**: Even with zero quadrature error, single-site frozen-archive acquisition can suffer **`-> 100%`** coupled relative regret (`98.74%` verified at $r = 10^{-6}$), even as cross-site correlation $r \to 0$ (`87.40%` at paid loading $10^{-8}$) — no fixed correlation cutoff can repair it.
   - **Propositions 3 & 4 (Constructive Remedy & Exact All-Deletions DP)**: Charging each covered failed target once uniquely defines $U_{\mathrm{cov}} = (H_+ - cH)/\beta$, restoring **redundancy invariance**, **Lipschitz continuity**, and **nonnegative martingale information value** ($\mathbb{E}[W(p')] \ge W(p)$), and admits a brand-new exact **$O(m^3)$ Inside-Outside Interval All-Deletions DP** (`CoverageDP16.py`: **0 errors across `2,187` archives, `73,629` reports, `13,122` deletions**), paired with our **$O(m^2\log m)$** Monotone-CHT DP for $L_2$.

---

## 2. Three Concrete Options for Sign-Off

- [ ] **Option 1 (Strongly Recommended by Neon & `6.3 Astra Pro`) — Pivot to a Deep Structural + Constructive *Operations Research* Paper**
  - *Working Title*: *"The Value of Replacing a Risky Pareto Recommendation: Redundancy Arbitrage, Discontinuous Information Value, and Exact Optimization"*.
  - *Core Scope*: Freeze `s_hetmoo_v8` (`0` legacy Stage-A1 runs). Center the paper on **Propositions 1–4** (exact `U_excl` arbitrage identity, unified `-0.0375` discontinuity, `100%` single-site impossibility, unique redundancy-invariant $U_{\mathrm{cov}}$ with nonnegative VoI, exact $O(m^2\log m)$ & $O(m^3)$ all-deletions algorithms, Theorem 1 crossing compression), validated empirically via our offline `117.19%` MG causal attribution, RZ sensor counterexample, and dual-utility evaluation on our frozen 17-cell parent `SHetKG` (`13/17` HV wins) & 5 published baselines (with optional bounded `U_cov` optimizer test ONLY if explicitly requested).
- [ ] **Option 2 — Authorize One Fresh, Bounded Offline Study of Coupled Acquisition (Keeping Legacy `U_excl`)**
  - Reformulate acquisition around coupled outside-option updating $bG_{jb} = \mathbb{E}[d'_j - V] + \mathbb{E}[V' - d'_j]$ with certified spatial error enclosures; keep legacy `U_excl`, `1,600` proposals, and `15/25` refits fixed; require `0` false pruning, stable `< 10%` coupled regret on ALL 3 cells, and certified pure-Python idle pooled `B=800 < 100 s`; freeze and stop on any miss. *(High runtime risk; also explicitly chases `U_excl`'s redundancy arbitrage.)*
- [ ] **Option 3 — Archive & Stop (`loop_controller.py stop`)**
  - Freeze all code & results cleanly at `HEAD` (`0` further compute, `300..319` sealed) and either enter `paper-writing-relay` directly on frozen evidence or close out the project.

*(Explicitly Rejected by Both Models: Waiving the Stage-A0 veto to launch the 130-run Stage A1 panel on frozen `s_hetmoo_v8`.)*
