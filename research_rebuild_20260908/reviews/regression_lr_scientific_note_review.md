# Independent review of the Gaussian joint-likelihood scientific note

Date: 2026-09-09. Outcome: **passed after the clarifications below**. Reviewed document: `manuscript/gaussian_joint_likelihood_scientific_note.md`. This is candidate scientific appendix material. It has not been inserted into the existing main text or electronic companion, and this review does not produce or revise a PDF.

The original note SHA256 was `30f4abd6f812bce025344af39abf238c5e0d77057813041d81a74a98a11cdfbd`. The final document hash is preserved in `regression_lr_scientific_note_check.json`. Only this note and the present review records were edited. No numerical production source, parameter, calculation limit or running output was changed.

## Mathematical findings

1. The weighted Gaussian projection argument is correct for a prescribed, response-independent full-rank design with six mean coefficients and N>6. It gives independent U~chi-square(6) and Q~chi-square(N−6), with the exact pivot `U+Q−N−N log(Q/N)`. Using the unrestricted maximum `(bhat,W/N)` before the public parameter intersection is essential and is correctly stated. The almost-sure W>0 assertion and parameter-free fixed-look calibration are justified.

2. The finite CDF expression has the correct change-of-variable constant `exp(−N/2)(N/2)^m/Gamma(m)` and power x^−4. The coefficients a0, a1, a2 and all six antiderivatives differentiate to the stated integrand. The mass-minus-correction expression is exact; independently enclosing the terms and subtracting enclosures is conservative even though it may be wide. Root errors cannot be canceled by assumption. The accepted critical value must have a CDF **lower** endpoint at least 1−delta. The note now explicitly distinguishes the general N>6 formula from the three implemented calibration sizes and fixed error probability.

3. The fixed-variance radius, its first and second derivatives, the distance-to-slab criterion, and both support formulas are correct. In particular, the support is nondecreasing and concave in the squared radius: convex combinations of feasible coefficient vectors prove the value-function inequality. Composition with the concave radius is legitimate only on its nonempty variance interval. The positive normal-quantile term makes the risk support strictly concave on a nondegenerate interval; empty sets and singletons remain separate cases.

4. The common affine bound has the correct padding sign and magnitude. A finite supergradient for each represented exact concave function, all enclosed at the same commonly feasible point, yields the global affine bound. Maximization of the minimum of finitely many rational affine functions over a compact interval is attained at an endpoint or line crossing. A numerical interval endpoint is not assumed concave. Feasibility for one midpoint statistic does not justify a lower bound for the whole represented family; this requirement was made explicit.

5. Terminal safety follows on the joint parameter-coverage event for every accepted design simultaneously. Data-dependent portfolio selection and hypervolume maximization need no extra finite-design union bound. This proves only safety at the prescribed sample size, not positive recommendation probability, a quality target, optional-stopping validity or applicability to unknown scale shapes. The use of z_plus above the physical Gaussian quantile is conservative. Classical likelihood and convex support arguments are not presented as a new general simulation-optimization theorem.

## Changes made to the note

- Added the conditional interpretation for a randomized design that is independent of responses, the definition of the standard-normal quantile, `0<delta<1`, and measurability of the terminal decision.
- Displayed the exact density change-of-variable identity to make the finite-CDF constant auditable, added F_N(0)=0, and stated that the numerical calibration considered here covers N=60,240,960 and delta=0.05.
- Clarified that a common feasible-vector construction must work for every statistic represented by the numerical intervals, rather than just one representative.
- Distinguished enclosure of statistics of stored rounded observations from enclosure of an unobserved ideal sample and from a proof of an exact Gaussian random source.
- Clarified the selection scope: the fixed procedure retains its fresh-repetition theorem under the assumptions, but reuse of the development sample is not given conditional or selection-adjusted coverage.

No new performance numbers, tables, simulations, distribution recalibration or novelty claims were added. The note uses scientific terminology and contains no version, approval, qualification-stage or execution-record narrative. Administrative source hashes and review history remain only in this review record.

## Suggested plan wording

Keep the existing statement that the main text and electronic companion remain unchanged, and append: “A new standalone scientific note is retained only as candidate appendix material; it has not been incorporated into either submission document.” This is a document-status clarification, not a claim that submission materials are complete.

