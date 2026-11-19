# Joint Gaussian LR risk support: implementation review

2026-09-09. Scope: new `research_v3/regression_lr_information.py` and its targeted tests. No old module was modified. No stored study coefficient/SSE record or original response was used by this implementation task. Formal same-data comparisons remain the runner's separately authorized work.

## Interface and fixed numerical contract

The main entry point is `recommend_from_snapshot(public, snapshot, design, calibration, optimization_tolerance=1e-8, max_evaluations_per_design=12, quantum=1e-12)`. It accepts an authenticated `RegressionPublicProblem`, `PreparedDesign`, six coefficient intervals and an SSE interval. It receives no true world parameter, previous accepted set, previous risk grid or old recommendation. A thin `recommend(public, stats, design, calibration)` wrapper uses the already audited statistics object.

This implementation supports rank six and the prescribed N=60/240/960, hence residual degrees 54/234/954. The calibration fields are `c_upper`, `cdf_interval_at_upper`, `sample_size`, `regression_rank`, `degrees`, `target`, `delta` and `verified`. Their risk direction must establish at least .95 at the adopted critical value. Source authentication and independent binding of the saved calibration to the critical value remain caller responsibilities; these checks do not regenerate its CDF. The existing verified conservative normal quantile `1281551565545/10^12` is reused.

The point-evaluation limit is per design. It excludes the one initial coarse support bound and the vectorized floating proposal calculation; all real acceptance bounds use outward intervals and exact rational envelope calculations. A resource limit does not itself imply abstention: a valid final upper bound at or below zero still permits acceptance when optimization precision has not been reached.

## Common reliable bounds, without assuming an interval endpoint is concave

For each real coefficient estimate and SSE represented by the supplied intervals, the radius is

\[
R_W(v)=v\{c+N-N\log(Nv/W)\}-W,\qquad
R_W'(v)=c-N\log(Nv/W).
\]

It is strictly concave for v>0. Its unrestricted maximum is `W*(exp(c/N)-1)` at `W*exp(c/N)/N`. The coarse calculation uses this maximum, or the public endpoint when the complete vertex interval is outside the public range. It then applies an upper bound on the intercept-constrained ellipsoid support at this maximum radius and adds the noise term at the public largest variance. This is valid even if it includes unrealizable combinations of radius and variance. It does not treat the pointwise upper endpoint of an interval-valued function as a concave function.

At a candidate v0, common feasibility is proved by `R(v0).lo >= d_max^2/C00`, where d_max is the largest distance of any enclosed intercept estimate to its public slab and C is the exact inverse Gram matrix. The estimate's nearest-intercept projection is a feasible coefficient vector for every enclosed real statistic. Its interval value provides a lower bound even when a maximizing support branch is unresolved. A missing common feasible point is recorded with a null lower bound, never with zero; the optimum risk may be negative.

When a support branch is determined, the previously derived intercept-slab formula gives the value and derivative interval. For h=phi'Cphi and w=(Cphi)0, the unrestricted derivative with respect to radius is `sqrt(h)/(2*sqrt(R))`. On a slab face it is `sqrt(h-w^2/C00)/(2*sqrt(R-displacement^2/C00))`. Zero radius or an unresolved face does not justify division by zero or use of a fallback upper expression's derivative. At an admissible contact or pure-intercept upper plateau, a valid supergradient can be used; a classical two-sided derivative is not claimed everywhere.

Let f be any represented real concave risk function. With outward value `[fL,fU]` and derivative/supergradient `[dL,dU]` at a commonly feasible v0, put d=(dL+dU)/2 and

\[
E=\frac{d_U-d_L}{2}\max(v_0-v_L,v_H-v_0).
\]

For all v in the public domain at which that real slice is feasible,

\[
f(v)\le f_U+d(v-v_0)+E.
\]

Thus every retained affine line is a common global upper bound, including the padding for derivative uncertainty. The maximum of the minimum of finitely many such lines is computed exactly from public endpoints and their rational intersections. Evaluating over the entire public variance interval, including potentially empty slices, only relaxes the upper bound. Common feasible point values supply the global lower bound. The coarse and tangent upper bounds can be intersected by taking their minimum.

Floating vectorized derivative bisection only proposes a v location. If additional work is required, the exact affine-envelope maximizing location may also be rounded solely to propose another evaluation point; the envelope value used as a proof remains exact. Every proposed point is clamped to the exact public variance interval and then checked. This prevents a binary64 rendering of public `8/5` from being used just outside the allowed domain. The first point is restored from its hexadecimal float unless a sparse `proposal_variance_exact_overrides` entry supplies its authoritative rational value. Additional points are stored as rational strings.

## Acceptance, storage and exceptional states

All public designs are evaluated. The full mean risk upper bound is quantized upward, and a finite lower bound downward, with exact integer arithmetic at quantum `1e-12`. Acceptance is based only on the upper integer being nonpositive; the exact capacity-three hypervolume optimizer uses the complete accepted set. `optimization_converged[key]` refers to the unquantized gap being at most `1e-8`. The displayed integer-grid gap can be larger by less than two quantum units. `None` lower/gap entries and all nonconverged designs are retained.

Outputs retain coefficient and SSE intervals, W/nu, full lower/upper grids, gap grids, convergence flags, evaluation counts, tangent counts, candidate points, accepted and recommended keys, exact hypervolume, and stated scopes. `support_branch_counts` counts the final evaluation state once per design; `point_evaluation_branch_counts` counts all bounded point evaluations. They must not be mistaken for the same denominator.

An SSE interval containing zero produces `numerical_abstention=True`, `empty_parameter_intersection=False`, no risk grid and an explicit status. It is not evidence that the LR parameter set is empty. A proved disjoint intercept projection produces the separate parameter-empty status. Other uncertain geometry retains the coarse upper bound and, if necessary, a null lower bound.

The statistical statement remains one prespecified fixed full-rank response-independent design under a correct ideal Gaussian linear model with known relative scales. It is not an optional-stopping, unknown-scale-shape or post-development-selection coverage statement. Directed arithmetic encloses the sufficient statistics of saved machine values; it does not establish an ideal continuous random-number generator. Standard LR, Gaussian pivots and support-function tools are not claimed as novel.

## Actual tests and bounded cost observations

Final targeted run: **30 passed in 5.89 seconds**. The tests independently compare against 140-digit global concave optimization, including both intercept limits, coefficient/SSE interval endpoints, negative optima, pure-intercept lower contact, exact line intersections, all three residual degrees, absent common feasible lower bounds, resource exhaustion with a still-safe negative upper bound, W containing zero, exact nonbinary public boundaries and ambient Decimal precision changes. Tests also check calibration mismatch and unchanged statistics-wrapper semantics. No formal study statistic was loaded.

A public-only synthetic 5-factor, 5-level grid with 3,125 points and artificial sufficient statistics was used for a bounded cost check. N60/240/960 complete recommendations took respectively about 2.585, 2.745 and 2.373 seconds, excluding separate public preparation and calibration. Every design needed one reliable point evaluation in these fixtures; all achieved unquantized gaps below `6.6e-12`. JSON sizes were approximately 224, 230 and 241 KB. The three cases are implementation measurements, not estimates of actual method quality or a guarantee that every formal record converges in one evaluation. A simple 576-record serial extrapolation is about 23–27 minutes before record I/O/evaluation; local parallel timing can differ.

After the initial measurements, exact candidate clamping/trace overrides were added and an affine-envelope location is rounded only for a subsequent proposal to prevent unchecked nested-rational growth. The full targeted suite was rerun; no acceptance rule, tolerance, resource bound or study input was altered based on formal outcomes. Core implementation/source identity should be read from the final frozen file when the runner prepares its separate study.
