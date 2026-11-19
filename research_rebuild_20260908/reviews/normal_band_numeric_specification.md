# General normal-band integral: numerical specification and proof

2026-09-09. This new computational component supplies local enclosures and a scalar integration utility. It does not establish a complete recommendation-law decomposition or define a new original-world study. Historical numerical modules and outputs are unchanged.

## Object, hypotheses, and interface

For degrees nu in {11,23,31}, consider a single finite interval 0<l<u<=256 and

`J = integral_l^u g(q) f_nu(q) dq`,

`g(q) = Phi(A_u-B_u sqrt(q)) - Phi(A_l-B_l sqrt(q))`.

The two true coefficient pairs are fixed, and lie within the supplied finite outward `Interval` objects. Either sign of B, including zero and intervals crossing zero, is supported. A missing lower boundary denotes −infinity; a missing upper boundary denotes +infinity. The caller must prove the true boundary ordering throughout the interval, hence 0<=g<=1. The component does not infer global ordering from a few probes or from possibly overlapping coefficient intervals. Breakpoints may use their smooth one-sided extensions because an isolated endpoint has zero chi-square mass; the partition and its no-gap/no-overlap proof remain the caller's responsibility.

The computational range deliberately matches the existing chi-square library, 0<l<u<=256. Endpoints and tolerance use exact Fraction/integer/string inputs; floats are rejected. Finite coefficients must be explicit reliable `Interval` objects, not nominal floating estimates. Probability statements still rely on the previously documented Decimal/libmpdec semantics and analytic CDF remainders.

New source: `research_v3/normal_band_integral.py`.

- `NormalBoundary(A, B)` represents A−B sqrt(q); a tuple of two Intervals is equivalent.
- `normal_band_leaf_enclosure(degrees, left, right, lower, upper)` returns native Fraction/Interval local evidence for a future shared integration scheduler.
- `serialize_normal_band_leaf(cell)` preserves exact rational endpoints and derivative evidence in JSON-compatible form.
- `integrate_normal_band(sample_size, left, right, lower, upper, tolerance=1/10^6, max_leaves=4096)` handles one band only, for sample sizes 12/24/32. It does not allocate tail mass or publish an actual-safe-success field.

## Local normal derivative bounds

For x(q)=A−B sqrt(q), obtain an outward argument range X from the coefficient intervals and [l,u]. Let b bound |B|. The normal density phi is symmetric and decreases with |x|, so P=max_(x in X) phi(x) is bounded by evaluating phi at the closest point of X to zero. To bound R=max_(x in X)|x|phi(x), evaluate the absolute endpoint values and additionally 1 when X contains either −1 or +1. These are all possible maximizers, since the derivative of r exp(−r²/2), r>=0, changes sign only at r=1.

The exact derivatives are x′=−B/(2 sqrt(q)) and x″=B/(4q^(3/2)). Consequently, for p(q)=Phi(x(q)),

`|p′| <= b P / (2 sqrt(l)) = D1`,

`|p″| <= b P / (4 l^(3/2)) + b² R / (4l) = D2`.

All square roots and products are evaluated outward. Infinite boundaries are constant CDF values 0 or 1 and contribute zero derivatives. For two finite boundaries, subtract their CDF enclosures to obtain a range of g and intersect it with [0,1], justified by the caller's ordering proof. If the entire difference is negative, reject the contradicted premise. An overlapping interval yields a zero lower endpoint; it is not a replacement of the integrand by its positive part. Let G0 be the upper endpoint after this intersection, G1=D1_l+D1_u, and G2=D2_l+D2_u. These bound |g|, |g′|, and |g″| for every admissible fixed true coefficient realization.

## Chi-square density and second derivative

Write r=nu/2−1>1. The density f(q) is positive and

`f′/f = r/q − 1/2`,

`f″/f = r(r−1)/q² − r/q + 1/4`.

The existing outward density routine finds fmax from both endpoints and the mode nu−2 when it lies in [l,u]. The maximum absolute first ratio K1 occurs at an endpoint. For K2, the only interior stationary point of the second ratio is q=2(r−1), because its derivative is r(q−2(r−1))/q³. Thus endpoints plus that point, when contained, bound its absolute value. Roots of the ratio cannot provide a positive maximum of its absolute value.

For h(q)=g(q)f(q), the product rule gives

`|h″| <= M2 = fmax [G2 + 2 K1 G1 + K2 G0]`.

The same expression handles one infinite boundary. When both are infinite, g is identically one and the component returns the reliable chi-square mass directly; it need not introduce an unnecessary midpoint error.

## Integral enclosures

Let w=u−l and m=(l+u)/2. A midpoint-rule Taylor remainder gives

`|J − w h(m)| <= M2 w³/24`.

The coefficient uncertainty remains in the outward midpoint evaluation; only spatial truncation is bounded by this remainder. Independently, if g lies in [gL,gU] and the chi-square mass lies in [mL,mU], then J lies in the outward product of these two nonnegative intervals. Intersect the midpoint enclosure, this range-times-mass enclosure, [0,infinity), and the total mass upper bound. An empty intersection raises an error. Wide coefficient intervals can leave irreducible uncertainty even as w shrinks; no convergence claim is made merely because subdivision occurred.

Each local record retains coefficient intervals, argument and CDF ranges, b/P/R/D1/D2 for each boundary, G0/G1/G2/fmax/K1/K2, M2, midpoint integrand, w³M2/24, both independent integral enclosures, mass, and the final intersection. The direct all-real-band branch records the mass and labels unavailable derivative fields explicitly rather than setting a false zero density second derivative.

## Bounded refinement and shared tails

The scalar utility begins with one interval, bisects the interval with the largest exact enclosure width, and breaks ties by the left endpoint and then its stable integer identity. The children cover their parent exactly. Summed lower endpoints and summed upper endpoints enclose the integral; the latter may also be intersected with the reliable mass of the entire finite interval. Stop when this actual enclosure width meets the requested tolerance or the declared interval count is exhausted. Work exhaustion preserves all valid intervals with `converged=false`. Initial, final, and split records permit independent reconstruction.

No omitted q region is included. In particular, the component does not append a chi-square tail to each band. A future complete-distribution scheduler must share one tail bound and one global refinement budget across all categories, avoid duplicated tail allocation, and prove how aggregate category error is controlled. It can reuse the pure local interface for that purpose; summing many separately converged scalar bands does not imply their total error is below one scalar tolerance.

## Required correctness checks and limitations

Independent tests should cover positive/negative/zero B; one and two infinite boundaries; identical exact constant bounds; coefficient intervals overlapping despite true ordering; a contradicted ordering premise; q close to zero but strictly positive; intervals containing the density mode, 2(r−1), x=0 and |x|=1; exact midpoint subdivisions and priority ties; work exhaustion; broad-coefficient irreducible uncertainty; rejection of floats, invalid degrees, nonpositive or reversed endpoints, and q>256. High-precision quadrature and analytic constant-band masses can cross-check enclosures without constituting an original-world performance study.

The module is only a numerical ingredient for the proposed full recommendation law. It does not select output categories, prove their completeness, verify ideal sampling assumptions, or claim a new algorithm guarantee. No original-world integral panel, simulation, or response replay is authorized or performed by this specification.
