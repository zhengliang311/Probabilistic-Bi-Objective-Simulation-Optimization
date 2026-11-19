# Margin sufficient-condition implementation review

2026-09-09. Implementation: `research_v3/margin_sufficient_condition.py`.

This module evaluates a mathematical sufficient condition for the previously specified one-look Gaussian procedure. It does not fit a model, read saved responses, generate observations, or alter a recommendation. No earlier production module, numerical library, snapshot, result, or test file was changed for this implementation. The manuscript's rational-source qualification was already present when checked and did not require another edit.

## Interface and validated scope

`check_margin_condition(means, standard_deviations, objectives, *, source_parameter, domain, sampling_keys, rho, kappa, eta=None, q_star, z_star, capacity=3)` returns a JSON-ready record. `rectangle_probability_bounds(sample_size, q_star, z_star)` provides the probability calculation without a quality claim.

The source is a mapping with `theta` and `variance_multiplier`, or an exact two-coordinate sequence. The domain is a `ParameterBox` or its dictionary representation. Inputs use `Fraction`, exact integers, or numeric strings; floating-point values and booleans are rejected by the inherited rational validation. All designs require a positive relative standard deviation and two minimization objectives in `[0,1]^2`, with reference point `(1,1)`. Capacity is an exact integer from one to three. Sampling keys are distinct valid exact integers, with sample size 12, 24, or 32 and no more samples than designs. The source must be in the full supplied domain.

The remaining checks require `0 < rho <= 1`, `0 < kappa < 1/10`, optional `0 <= eta <= 1`, and `c < q_star <= 256`. For negative `z_star`, the strict condition `z_star > -t sqrt(c/nu)` is decided by the exact rational comparison `z_star^2 < t^2 c/nu`. A nonnegative `z_star` satisfies it immediately. No finite-precision square root decides this admissibility boundary.

The source parameter is exclusively an analytical evaluation input. It must not be supplied to the terminal decision. Ideal independent Gaussian responses and an order chosen independently of responses are caller assumptions: the interface cannot establish them from a list of keys. The one-look error allocation does not provide simultaneous protection across all three possible sample sizes or arbitrary stopping times.

## Quantities and direction of bounds

Let `T=sum 1/s_x^2` over the supplied sampling order, `nu=N-1`, and use the already verified rational critical constants `t,c,z_plus`. The module encloses

`a0 = t sqrt(c/nu)`,

`A = (z_star + t sqrt(q_star/nu))/sqrt(T)`,

`B = z_plus sqrt(q_star/c)`.

The exact input conditions imply `A>0`. Its numerical interval may nevertheless straddle zero when the positive quantity is very small. Intersecting its lower endpoint with zero uses this proved sign and introduces no positive epsilon. The expressions `sqrt(t^2 q_star/nu)` and `sqrt(z_plus^2 q_star/c)` used in the implementation equal the specified positive radicals exactly.

Outward CDF intervals enclose

`Pi = [F_chi(q_star)-F_chi(c)] [Phi(z_star)-Phi(-a0)]`.

CDF differences are intersected with `[0,1]`; this handles overlapping endpoint enclosures without inventing a positive probability lower bound. The additional quantity `(1-F_chi(c))*Phi(a0)` is the supremum over unrestricted finite rectangle endpoints. It is also an upper bound for the implemented restricted range `q_star<=256`; the output states this distinction explicitly.

At each design, the actual-source probability is `Phi((-m_x-theta)/(s_x sqrt(v)))`. Its enclosure classifies membership at `beta=9/10` and `beta+kappa` by lower endpoint at least the threshold, upper endpoint strictly below it, or overlap. The acceptance sufficient condition uses the opposite comparison: `Phi(A/s_x+B) <= beta+kappa` is proved by an upper endpoint at most the threshold, disproved by a lower endpoint strictly above it, and otherwise remains undetermined. Equality is included in the mathematical passing condition.

On the rectangle event `c<=Q<=q_star`, `-a0<=Z<=z_star`, parameter coverage holds. Uncapped upper estimates satisfy `theta_U<=theta+sqrt(v) A` and `v_U<=v q_star/c`; public upper truncation can only reduce these upper estimates. If a design has source probability at least `beta+kappa` and satisfies the acceptance sufficient condition, monotonicity of the normal CDF gives the terminal acceptance inequality for that design throughout the event. This argument uses the ideal Gaussian sufficient statistics and does not assert that rounded observations have the same distribution.

## Complete joint-set optimization and reporting

For each of the base, margin, and joint sets, all proved members form a lower set and all members not proved absent form an upper set. For the joint set these are, respectively, the intersections of the two proved sets and of the two possible sets. The exact two-objective capacity-constrained hypervolume optimizer is run separately on each complete set. In particular, the calculation does not choose one margin-optimal portfolio and then test it; that shortcut could miss another portfolio satisfying both requirements.

The output stores all per-design CDF intervals and statuses, all lower and upper sets, exact hypervolume endpoints, and both optimizing portfolios. The principal exact endpoint fields are `H_base_L`, `H_base_U`, `H_margin_L`, `H_margin_U`, `H_joint_L`, and `H_joint_U`.

`quality_status` is:

- `proven_satisfied` when `H_joint_L>0` and `H_joint_L>=rho H_base_U`;
- `proven_not_satisfied` when `H_base_L>0` and `H_joint_U<rho H_base_L`;
- `relative_reference_undefined` when `H_base_U=0`;
- `undetermined` otherwise.

Only `proven_satisfied` permits `safe_success_lower_exact=Pi_L`. Otherwise the unconditional lower bound is zero. `conditional_safe_success_lower_exact` retains the same probability endpoint together with an explicit statement that it applies only if the positive joint-set quality condition holds. An unproved sufficient condition is not a proof of algorithmic failure.

The `eta` comparison is independent: `Pi_L>=eta`, `Pi_U<eta`, or overlap yields its three numerical statuses. `eta=None` is `not_specified`, and no application-specific success requirement is claimed. Even when `eta` is supplied, an `eta` failure describes this sufficient rectangle condition, not an upper bound on the actual algorithm's safe-success probability.

## Verification performed

The module was parsed and directly exercised on a small deterministic synthetic input without a simulator. The check produced a positive conditional-quality success bound for a passing case, retained zero as the unconditional bound in a case where the condition was proved not satisfied, and exercised the probability helper for all three supported degrees of freedom. These calls passed in approximately one second. They are implementation checks, not performance experiments or new observation data.

The root agent independently owns and runs the targeted regression tests, including near-boundary exact radical comparisons, full joint-set portfolio optimization, invalid inputs, and three-state interval behavior. No test file was created or edited by this implementation task. The theory agent separately read the entire new module and reported no mathematical direction error in the positivity treatment, CDF comparisons, joint-set optimization, or release of the success lower bound. Final independent test counts are recorded by the root agent rather than inferred here.

## Computational and inferential limits

The calculation is finite: each design requires two normal-CDF interval requests, and six exact portfolio optimizations bound the three sets. The existing dynamic program costs at most order `capacity * design_count^2` per optimization. The fixed 80-digit outward numerical arithmetic can leave borderline comparisons undetermined; it is never replaced by a floating-point acceptance decision. Arithmetic failure propagates rather than being reported as a proved condition.

The module does not establish that the sufficient condition is necessary, that an application target has been attained without a specified `eta`, or that the fixed-sample procedure is optimal. It addresses this two-parameter Gaussian family and a finite deterministic objective set; it does not establish a general high-dimensional model result or response-model robustness.
