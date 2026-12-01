# Cover Letter Draft — Submission to *Operations Research* (Area: Simulation)

Dear Area Editor and Editorial Board of *Operations Research*,

We are pleased to submit our manuscript entitled **"Structured Heteroscedastic Multi-Objective Simulation Optimization with Chance Constraints over High-Dimensional Discrete Spaces"** (together with its Electronic Companion) for consideration in the **Simulation** area of *Operations Research*.

## Scope and Contributions

Operational systems—such as emergency-department staffing and microgrid battery-storage dispatch—frequently require balancing competing expected objectives under physical individual-replication chance constraints while operating across large discrete decision lattices and tight simulation budgets. Our paper develops **S-HetMOO**, a sequential simulation-optimization procedure that couples:

1. **Pure-error-anchored structured heteroscedastic log-variance learning** with disjoint single-replication-to-anchor directional validation, anchor leverage capping, dimension-moderated shrinkage toward pooled variance, and weighted within-design sum-of-squares calibration;
2. **Response-specific anisotropic universal kriging** with decoupled per-channel active subspaces, coordinated exploration–replication allocation, empirical right-tail quantile calibration, and demand-driven terminal confirmation combining empirical–surrogate risk bounds with fixed-sample binomial exceedance screening; and
3. **Comprehensive analytical and empirical evidence**, including conditional universal-kriging identities, fixed-sample concentration/error bounds (accompanied by machine-checked scalar algebraic cores in Lean 4 and symbolic/numerical checks in SymPy), and a 7,000-run empirical study across ten synthetic benchmarks (up to 50 discrete dimensions) and two 24-dimensional operational simulators (20 paired macroreplications per configuration, plus intermediate recommendation trajectories, full deployment and diagnostic validation cost accounting, and a pilot-seed exclusion sensitivity analysis).

## Disclosure of Unpublished Direct Precursor (`Anonymous, 2023`)

To uphold complete scholarly transparency under double-blind review, we explicitly cite an unpublished working manuscript (`Anonymous, 2023`) in the main text, literature positioning table, and Electronic Companion as the direct precursor for the linear-belief parametric output-surface and variance estimation parametric model (VEPM) lineage, and we retain an adapted implementation—labeled `POSLS-KG (VEPM)`—as an active comparator throughout our experiments.

The present manuscript is an independent, substantially distinct work that differs from that unpublished precursor in problem formulation, statistical methodology, theory, and empirical validation:
- **Problem & Risk Semantics**: We formulate and evaluate a **physical individual-replication chance constraint** over high-dimensional discrete lattices (up to $d=50$) with unknown, potentially non-Gaussian heteroscedasticity, rather than fixed-partition mean-variance approximations on low-dimensional traffic problems.
- **Methodology**: S-HetMOO replaces partition-based linear-belief regression with pure-error-anchored sparse log-variance learning, disjoint $\mathcal{S}\to\mathcal{R}$ validation, response-specific anisotropic universal kriging, frontier-oriented explore–replicate budget competition, residual tail calibration, and demand-driven terminal confirmation.
- **Evidence**: None of the ten high-dimensional discrete benchmarks, two 24-dimensional operational simulators (hospital ED staffing and CAISO-calibrated microgrid BESS dispatch), or six literature-based comparator suites overlap with the unpublished precursor.

## Originality and Reproducibility

This manuscript has not been published previously and is not under consideration elsewhere. All authors have approved the submission. Code, benchmark definitions, processed experiment summaries, and verification scripts (including Lean 4, SymPy, and LaTeX build scripts) will be made publicly available upon acceptance to ensure full reproducibility.

Thank you for your time and consideration.

Sincerely,

*The Authors*  
(Details withheld in accordance with *Operations Research* double-blind review policy.)
