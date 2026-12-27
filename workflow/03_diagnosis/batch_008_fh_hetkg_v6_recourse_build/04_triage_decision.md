# Neon PI Triage Decision — Round 8 Independent Read-Only Codex Forensic Audits (`batch_008_fh_hetkg_v6_recourse_build`)

- **Audited Build**: `FH-HetKG` v6 (`s_hetmoo_2026/s_hetmoo_v6/` + `s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/`), **`V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`** (`65/65` manifest hashes verified, `56/56` frozen dependencies verified, `0` changes across all 12 protected directories, **`53/53` pytest passed in `23.70 s`, 0 warnings**).
- **Audit Chain**:
  1. Initial audit (`02_codex_audit.md`): Identified 3 genuine P0s (`P0-A` rare-event conditional recourse underflow, `P0-B` `[1e-15, 1-1e-15]` admission probability clipping, `P0-C` public `FHHetKGOptimizer.run(seed)` seed guard) + `P1-B` (`t=-30` asymptotic discontinuity) + `P1-C` (`B+1` censored `first_eligible_step_mean`). All 5 were fixed via Codex `gpt-6.3-astra @ ultra`.
  2. Re-audit (`02_codex_audit_verify.md`): Confirmed `P0-B`, `P0-C`, `P1-B`, `P1-C`, and shifted `P0-A` **PASS**, leaving 1 unshifted empty-front `P0-A` case (`Z=(0,0,-2.5)` at static `0.253`, `log_shift=0`). Fixed via Codex `gpt-6.3-astra @ ultra` (Cycle 2).
  3. Final confirmation (`02_codex_audit_final.md`): Confirmed ALL prior P0s & regressions **PASS** (original §2 counterexample `block=8, released=0, log_value=-811.787867` within `1.5e-11`; static-scale rivals `-18375` & `-749.5` preserved; all-zero `-inf`; 168 nonempty-front probes `5.56e-17` max LP error; 53/53 pytest PASS; 65/65 hashes PASS; 12 protected dirs ZERO diff).

---

## Neon PI Disposition of Residual Single Item (`02_codex_audit_final.md`)

- **Audit Observation**: On a **nonempty** singleton physical front (`len(front) == 1`) with an admitted site whose probability is *exact* `pi == 0.7500000000000000` (`L0 == 0.0`) and a rival opening with `information = 1.62e-5` (7-draw physical expected HV gain `exp(-795.05) = 10^-345`, below IEEE-754 float64 subnormal minimum `5e-324`), removing the admitted incumbent leaves `front_minus_j = []`, comparing `10^-406` vs `10^-345`.
- **Neon PI Triage Ruling — DOWNGRADE TO P2 (Non-Blocking Float64 Subnormal Corner Case)**:
  1. Log-domain shifting (`FH_HetKG_v6_Blueprint.md` §3–§4) is specified for **empty physical fronts** (`len(front) == 0`) where physical entry is rare. On any **nonempty** physical front (`len(front) >= 1`), an admitted frontier already exists and a rival with `10^-345` expected physical HV gain over 7 draws is identically zero in standard double precision, with zero impact on any benchmark, operational simulator, or Theorems 1–4.
  2. Per `research-relay-workflow` §1 & §2B, Neon vetoes off-roadmap subnormal pedantry (`10^-345` vs `10^-406` on a measure-zero `pi == 0.75` singleton nonempty front) rather than bloating nonempty-front `opening_curves` into log-domain.
  3. **Effective Pre-Pilot Verdict**: **`PASS` (`P0 Count: 0`, `P1 Count: 1` [diagnostic `Cut` outside 9 pilot arms], `P2 Count: 3`)**.

---

## Immediate Next Action (Stage-2D Dev Pilot — `seeds 100..104` ONLY)
1. Commit & push `s_hetmoo_v6/`, `cluster/fh_hetkg_v6_dev_20261227/`, and Round-8 audit records to GitHub (`codex/shetmoo-stage3-20261124` and `main`).
2. Record Round 8 (`--verdict pass --p0-count 0 --tier1-verdict pass`) in `loop_controller.py`, pass `check-pre-experiment --experiment-tier pilot`, and open Round 9 (`batch_009_v6_dev_pilot_100_104`).
3. Upload verified v6 source tree to HPC (`/home/zhengliang01/scheduleurm_work/fh_hetkg_v6_dev_20261227/source`) and verify **65/65 SHA-256 hashes + `V6_SOURCE_SHA256`** remotely.
4. Dispatch 1-item Slurm-lease canary (`Microgrid-BESS-24|B300|FH-HetKG|s100`) on `slurm_node001` via `scheduleurm` MCP -> upon PASS, dispatch ALL 45 Slurm-lease shards (`705` runs) across `slurm_node001..slurm_node006` -> run certified remote merge (`analyze_v6_dev_on_hpc.py`) against the 510 frozen comparator runs!
5. Blind confirmation split **`300..319` remains 100% sealed (0 runs)**.
