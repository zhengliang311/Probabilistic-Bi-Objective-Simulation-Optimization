# Pre-Pilot Plan-Fidelity & Integrity Dossier — Round 6 `FH-HetKG` v5 (`s_hetmoo_v5/`)

- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` (`codex/shetmoo-stage3-20261124` / `main`)
- **Verified Build Fingerprint (`V5_SOURCE_SHA256`)**: `06ab7f632f494a7fee4709445b6c4915e2b8a55e8315359ff4ec4733f82eae2b` (66/66 archive members verified; **0 modified files** across all 8 protected directories `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`).
- **Independent `read-only` Codex Forensic Audit**: `workflow/03_diagnosis/batch_006_fh_hetkg_v5_route_a_and_b/02_codex_audit.md` (`Verdict: PASS`, `P0 Count: 0`, `25/25` pytest passed in `63.70 s`, 0 warnings).

## Plan-vs-Implementation Fidelity (`ROADMAP.md` v5 Route A Flagship + Route B Challenger)
- **EXACT**:
  - `P0-01` CLOSED: Single predictable active law per fitted state (zero component-wise Jensen mixing inside acquisition); zero-information repeat gain = exact `0.0`; continuous vanishing-information decay; online covariance updates match credited location+scale+tilt+FITC resolution within `5.56e-17`.
  - `P0-02` CLOSED: Exact online tilt attenuation $D = 1 + r^2 h$ and exact $\partial_\kappa (g/\sqrt{D})$ (`3.23e-11` error); smooth bounded variance link $T(h) = l + \mathrm{softplus}(h - l) - \mathrm{softplus}(h - u)$ with $T'(h)$ propagated through REML, Fisher info, and resolution; bounded proper CDF prequential score increments strictly in `[-1, 1]`.
  - `P1-01..04`: Route A committed multiple-opening integer portfolio DP over dense $b = 1..h$ ($h \le 8$, lossless streaming screen, exact LP dual bound within `1.78e-15`, ZERO padded HV rewards); Route B $h=3$ adaptive stopping tree challenger (`9.04e-14` agreement across 4,096 stopping masks); Option 1 sparse linear trend + orthogonalized rank-24 Matérn-5/2 variance field (`HD-Spectral-30 B=500 s=100` `logvar3_rmse = 0.3193`, beating `SHetKG`'s `0.3335`!); joint variational affine signed tilt (`2.67e-15` KL exactness, 104/104 fits converged with 0 fallbacks) + 1-switch `FH-HetKG-Cut` diagnostic; 2-coordinate sparse oblique two-frame search (`n_candidates=640`); production T4 shrinking-neighborhood safeguard & growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$; `Risk01` retired online, `Ord` archived.
- **MODIFIED_OR_COMPROMISED**: `3` tracked non-blocking P1s noted in `02_codex_audit.md` (`P1-01` rare unattainable variance moment on 61/260,482 `Cut` rows, 0 selected; `P1-02` online tilt covariance contracts on rejected mean steps between rebuilds; `P1-03` L-BFGS-B maxiter cap on ED staffing-cost ARD/pilot), tracked for follow-up after the 5-seed v5 dev pilot measures full empirical behavior.
- **DROPPED_OR_DEFERRED**: `1` (full 705-run dev-seed `100..104` Slurm-lease evaluation launching next; blind split `300..319` remains 100% sealed with 0 runs).

## Pre-Pilot Core Mechanism Activation & Speed (`seed=100`, single-threaded)
- `HD-Spectral-30 B=500`: **`logvar3_rmse = 0.3193`**, `HV = 0.9463`, `wall = 85.34 s`, `basis = spectral`
- `ED-Staff-24 B=800`: **`HV = 0.6310`**, `CVR = 0.074`, `U_beta = 0.2714`, `wall = 73.38 s`
- `Microgrid-BESS-24 B=800`: **`HV = 0.0155`**, **`CVR = 0.000`**, `U_beta = 0.0104`, `wall = 63.94 s`
- `Het-RZDT2 B=800`: **`HV = 0.9875`**, **`CVR = 0.000`**, `U_beta = 0.5346`, `wall = 35.69 s`
- Mean `B=800` wall time: **`57.67 s`** (`12.4×` faster than parent `SHetKG` `714 s`, far under the `148 s` budget).
