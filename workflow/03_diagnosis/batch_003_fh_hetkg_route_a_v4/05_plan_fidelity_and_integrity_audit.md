# Pre-Pilot Plan-Fidelity & Integrity Dossier — Round 3 `FH-HetKG` v4 (`4b15295`)

- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` (`codex/shetmoo-stage3-20261124` / `main`)
- **Audited Code Commit**: `4b15295` (0 protected files modified; 65/65 HPC files SHA-256 verified, `v4_source_sha256 = 4952013fe14a3a3b7f147f8199fd8ff15dbfd28eced9800fcdfa59dff64a76ff`)
- **Independent `read-only` Codex Confirmation Audit**: `02_codex_audit_verify.md` (`Verdict: PASS`, `P0 Count: 0`, `51/51` pytest passed).

## Plan-vs-Implementation Fidelity (`ROADMAP.md` v4 Route A + Route B1 Challenger)
- **EXACT**: Sparse spike-and-slab rank-$r$ inducing-feature GP (`r <= 96` mean + FITC residual, `r_v <= 32` variance/tail + uncentered Nyström residual, common-scale uncertainty retained when $I_k = 0$, paired prequential log-score $D_t$); Route A2 normalized threshold-tilt likelihood + exact coherent Fisher info + component-weighted allocation; Route B1 ordinal 1-switch challenger (`FH-HetKG-Ord`); exact Two-Cover Expected-$U_\beta$ DP (`select_two_cover_frontier`, lossless shortlist, companion upper bound, optional `Risk01` cap); exact Whole-Block Certification-Capacity Knapsack DP (`whole_block_plan`, full dyadic grid through $H$); interleaved box+smooth Sobol init, single predictive basis lock, two-frame projected coordinate-line lattice search + polish, temporary search reference, $O(\sqrt{B})$ audit draws.
- **MODIFIED_OR_COMPROMISED**: `1` minor residual P1 (`P1-03` ordinal online location update uses continuous Gaussian Fisher at `surrogate_v4.py:919-924`, tracked for follow-up if `Ord` wins; primary Route A `tilt` is 100% consistent).
- **DROPPED_OR_DEFERRED**: `1` (full 705-run dev-seed `100..104` Slurm-lease evaluation launching next; blind split `300..319` remains 100% untouched).

## Pre-Pilot Core Mechanism Activation (`51/51` pytest + `B=800` seed-100 runs)
- `ED-Staff-24 B=800`: `44.94 s`, `D_var3 = +25.22`, `D_tail = +1.53`
- `Microgrid-BESS-24 B=800`: `51.70 s`, `D_var3 = +34.85`, `D_tail = +16.60`
- `Het-RZDT2 B=800`: `47.14 s`, `D_var3 = +195.27`, `D_tail = +3.48`
- Mean `B=800` wall time: **`47.92 s`** (`14.9×` faster than parent `SHetKG`).
