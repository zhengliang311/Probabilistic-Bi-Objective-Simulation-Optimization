# Matched regression information: implementation review

Date: 2026-09-09. This report concerns the new `research_v3/regression_information.py` and its targeted tests. It does not report a new simulation experiment or a replay of the stored response panel.

## Implemented comparison and public interface

`RegressionPublicProblem(features, scales, objectives, offsets, intercept_bounds, variance_bounds, capacity)` accepts exact rational public inputs. Rank is either one or six, and the first feature must be one. Rank-six offsets must all equal zero. Thus that arm receives the six public basis functions, relative standard deviations and deterministic objective pairs, without a supplied mean surface or true coefficient vector. The rank-one arm accepts its deliberately public known-shape offset. Both arms retain the same intercept interval and variance interval. The prescribed study uses intercept bounds `[-7/10,-1/5]`, variance bounds `[1/2,8/5]` and capacity three; the generic constructor also permits other valid explicit intervals.

`prepare_design(public, sampling_keys)` computes the exact weighted Gram matrix, its inverse, and all-design geometry. `PreparedDesign.as_dict()` stores this once per model and budget. `load_prepared_design(public, record)` and `PreparedDesign.from_dict(public, record)` recover it. `RegressionStatistics.observe(key, original_float)` accumulates one original binary64 response for each distinct complete design. `recommend(public, statistics, prepared, calibration)` returns the full-domain integer upper-risk vector and an exact optimal hypervolume recommendation.

The implementation checks matching ordered prefixes and public-object identity. These checks do not establish that an order was selected independently of responses; fixed response-independent selection remains a statistical assumption that the caller must enforce.

## Statistics and simultaneous mean support

Each returned float is first converted using `Fraction.from_float`. Known offsets are subtracted after that conversion. For centered responses \(Y_i\), the exact quantities being enclosed are

\[
A=\sum_i\phi_i\phi_i^\top/s_i^2,\quad
B=\sum_i\phi_iY_i/s_i^2,\quad
\widehat b=A^{-1}B,\quad
W=\sum_iY_i^2/s_i^2-B^\top A^{-1}B.
\]

The matrix and its inverse use exact rational arithmetic. Gauss–Jordan elimination rejects deficient rank; symmetry, the exact inverse identity and positive LDL pivots are checked. Each all-design leverage is exact, using common integer denominators to reduce repeated rational multiplication. Response statistics use outward 80-digit intervals. An interval residual lower endpoint below zero is intersected with the known exact identity \(W\ge0\); an upper endpoint below zero raises an error.

The calibration module supplies the common fixed-look mean coverage `39/40` and variance error `1/40`. With residual degrees \(\nu=N-p\), radius squared is \(R^2=kW/\nu\), where \(k=6F_{6,\nu}^{-1}(.975)\) for rank six and \(k=t_\nu^{-1}(.9875)^2\) for rank one, using the reliably verified conservative critical values. The variance upper bound is \(\min(v_H,W/c)\). The two events share \(W\); the stated joint coverage uses the union bound, at least `.95`, not a product of `.975` terms. It applies to one prespecified look under the correctly specified ideal Gaussian fixed-design model, not all budgets or repeated runs simultaneously.

For \(C=A^{-1}\), a public direction \(\phi\), and \(h=\phi^\top C\phi\), \(w=(C\phi)_0\), \(c=C_{00}\), the unconstrained maximizing intercept is

\[
\widehat b_0+w\sqrt{R^2/h}.
\]

When it lies inside the public slab, the support is \(\phi^\top\widehat b+\sqrt{R^2h}\). On an active slab face \(b_0=a\), it is

\[
\phi^\top\widehat b+(w/c)(a-\widehat b_0)
+\sqrt{(h-w^2/c)\{R^2-(a-\widehat b_0)^2/c\}}.
\]

These branches are selected only when the enclosing statistics prove their conditions and the face radius is nonnegative. In an unresolved case, the implementation takes the smaller of the unrestricted support upper bound and

\[
b_{0,H}+\phi_{-0}^{\top}\widehat b_{-0}
+\sqrt{R^2\phi_{-0}^{\top}C_{-0,-0}\phi_{-0}}.
\]

Both are global upper bounds on the support of the slab intersection. The latter retains the public intercept prior even when an active face cannot be resolved. Its expression's lower endpoint is **not** asserted to be a lower bound on the true constrained support. The JSON explicitly distinguishes exact resolved branches from this conservative fallback. Rank one reduces to the smaller of the unconstrained intercept upper bound and the public upper bound.

Strictly disjoint intercept projections or a variance upper endpoint below the public lower bound imply abstention. Boundary touching is retained. The boolean empty flag means emptiness has been proved; its false value is not an independent proof of nonemptiness when arithmetic is unresolved.

## Acceptance, compact output, and cache boundary

For every public design, the calculated upper expression is the **full** mean risk

\[
\text{offset}_x+\operatorname{support}(\phi_x)
+z_+s_x\sqrt{v_U},\qquad z_+=1281551565545/10^{12}.
\]

The upper endpoint is quantized upward to the declared `1e-12` grid. All 3,125 integer values are retained; no approximate candidate pool is used. Acceptance requires the integer to be nonpositive, then the exact two-objective capacity-three optimizer is applied. At threshold zero, this ceiling rule is equivalent to the unquantized reported upper endpoint being nonpositive; grid values themselves are slightly raised. A numerically unresolved exact-zero boundary is therefore safely left unaccepted. On a proved empty intersection the vector is empty with a separate explicit status, and the recommendation is empty.

The prepared record contains public and prepared identities, ordered keys, sample size, rank, degrees, exact Gram and inverse matrices, and all-domain `(leverage, intercept_covariance, slope_leverage, conditional_leverage)` rows. Loading checks identities, dimensions, column meanings, exact inverse/positive definiteness and Schur-complement identities. It deliberately does **not** recompute the correspondence between ordered public keys and the cached Gram matrix, or recompute every public direction's leverage. The caller must authenticate the saved input file and perform a one-time complete public preparation audit. A self-digest alone does not prove this correspondence. The runner must also authenticate stored calibration records; this module checks their stated CDF directions without repeating the CDF calculations on every path.

## Actual validation and bounded cost check

`research_v3/tests/test_regression_information.py`: **39 passed in 1.22 seconds**. No sampler is imported or called. Tests include independent exact normal-equation/residual reconstruction from binary64 values for both ranks; all-domain leverage reconstruction; cache and input rejection; upper, lower, interior, tangent, zero-radius and unresolved slab cases; 170-digit independent support and full-risk comparisons; exact all-subset hypervolume; prior/variance emptiness; near-zero acceptance; and a 3,125-point public-only geometry check. A seven-digit ambient Decimal context gives identical output, including the intercept projection. Testing corrected a new-module endpoint construction to use exact `copy_negate()` rather than ambient-context Decimal unary negation.

The bounded timing check used a deterministic synthetic five-factor, five-level public grid and arithmetic response fixtures, without reading original response files. It is an implementation-cost check, not a performance experiment. All 3,125 design risks were processed at each look:

| N | Exact preparation (s) | Prepared load (s) | Full recommendation (s) | Recommendation JSON bytes |
|---:|---:|---:|---:|---:|
| 60 | 0.0593 | 0.0460 | 0.6891 | 47,595 |
| 240 | 0.0749 | 0.0465 | 0.6608 | 50,179 |
| 960 | 0.1251 | 0.0739 | 0.6657 | 59,219 |

Prepared JSON sizes were about 0.67, 0.73 and 0.83 MB, saved once per budget rather than once per path. These single timing observations are not a hardware-independent runtime guarantee. Calibration time was excluded because it is prepared separately. No new scientific response trajectory or independent observation was generated.

The matched one- and six-coefficient ellipsoids support an information-removal comparison under known relative scales and a correct linear mean basis. This does not solve unknown sparsity, misspecified mean functions, unknown heteroscedastic shape, stochastic objectives, adaptive-design inference, or general high-dimensional multiobjective simulation optimization. Those limitations remain distinct from correctness of this fixed-design implementation.

Production SHA256 after the endpoint/cache-schema fixes: `ae9643ebc968a83be39e52ca6678dc2745d413dc6db29b90392a9be7439509cf`. Test-file hashes should be read from the final saved file because the final exact-zero boundary regression check was added after the first 38-test run.
