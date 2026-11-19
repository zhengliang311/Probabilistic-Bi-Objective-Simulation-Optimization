# Finite-sample simultaneous feasibility inference in Gaussian simulation regression

## Model and recommendation problem

Let \(\mathcal X\) be a finite set of simulation designs. At a fixed, response-independent sequence \(x_1,\ldots,x_N\), observe independent responses

\[
G_i=\phi(x_i)^\top b+\sqrt v\,s(x_i)Z_i,\qquad Z_i\sim N(0,1).
\]

The feature vector has six components, its first component is one, and the positive relative standard deviation \(s(x)\) is known. If the sequence is randomized independently of the responses, all statements below are conditional on its realized full-rank design. The public parameter family is

\[
\Theta=\{(b,v):\ell\le b_0\le u,\ b_{1:5}\in\mathbb R^5,
\quad 0<v_L\le v\le v_H<\infty\}.
\]

Write \(\Phi\) for the design matrix, \(D=\operatorname{diag}\{s(x_i)^{-2}\}\), \(M=\Phi^\top D\Phi\), and \(C=M^{-1}\). Assume \(N>6\) and \(M\) is positive definite. The weighted least-squares estimator and residual sum of squares are

\[
\widehat b=C\Phi^\top DG,\qquad
W=(G-\Phi\widehat b)^\top D(G-\Phi\widehat b),\qquad \nu=N-6.
\]

For a prescribed physical violation probability \(0<\alpha<1/2\), let \(z_{1-\alpha}\) be the corresponding standard-normal quantile. Design \(x\) is feasible when \(\Pr\{G(x)\le0\}\ge1-\alpha\), equivalently

\[
q_{b,v}(x)=\phi(x)^\top b+z_{1-\alpha}s(x)\sqrt v\le0.
\]

This physical probability requirement is distinct from the statistical error probability \(0<\delta<1\). A measurable recommendation contains at most \(k\) designs, for a fixed positive integer \(k\), and may depend on all observed responses. The objectives can be deterministic; simultaneous feasibility inference does not require a particular rule for optimizing the terminal objective criterion.

## A finite-sample joint likelihood-ratio region

The denominator of the likelihood ratio is the unrestricted Gaussian maximum at \((\widehat b,W/N)\), before intersecting with \(\Theta\). For \(W>0\), define

\[
T(b,v)=N\log(Nv/W)
 +\frac{W+(b-\widehat b)^\top M(b-\widehat b)}{v}-N.
\]

**Proposition 1.** Under any \((b^*,v^*)\in\Theta\),

\[
T(b^*,v^*)\ \overset d=\ U+Q-N-N\log(Q/N),
\quad U\sim\chi^2_6,\quad Q\sim\chi^2_\nu,
\quad U\perp Q.
\]

Consequently, if \(c\) satisfies \(\Pr\{U+Q-N-N\log(Q/N)\le c\}\ge1-\delta\), then

\[
\mathcal C=\{(b,v)\in\Theta:T(b,v)\le c\}
\quad\text{satisfies}\quad
\Pr_{b^*,v^*}\{(b^*,v^*)\in\mathcal C\}\ge1-\delta.
\]

*Proof.* Whitening the observations gives a homoscedastic Gaussian linear model. Orthogonal projection onto the six-dimensional column space of \(D^{1/2}\Phi\) gives
\((\widehat b-b^*)^\top M(\widehat b-b^*)/v^*\sim\chi^2_6\). The complementary projection gives \(W/v^*\sim\chi^2_\nu\), independently. Substitution yields the stated distribution. The true parameter belongs to the public family, so intersecting with that family preserves coverage. Moreover, \(W>0\) almost surely since \(\nu>0\). \(\square\)

The distribution is finite-sample and parameter-free for each prescribed \(N\). An asymptotic \(\chi^2_7\) approximation is not needed for this coverage statement. Changing the denominator to a constrained maximum would change the statistic and requires a separate distributional argument.

## Calibration by one-dimensional integration

Set \(g_N(q)=q-N-N\log(q/N)\). It is nonnegative, decreases on \((0,N)\), and increases on \((N,\infty)\). For \(c>0\), let \(q_-<N<q_+\) be the two roots of \(g_N(q)=c\). The cumulative distribution function is

\[
F_N(c)=\int_{q_-}^{q_+}
 F_{\chi^2_6}\{c-g_N(q)\}f_{\chi^2_\nu}(q)\,dq.
\]

For six coefficients this integral has a finite primitive. Put \(m=\nu/2\), \(x=q/N\), \(x_\pm=q_\pm/N\), and

\[
h(x)=c+N+N\log x-Nx,
\qquad K_N=\frac{e^{-N/2}(N/2)^m}{\Gamma(m)}.
\]

Since \(F_{\chi^2_6}(h)=1-e^{-h/2}(1+h/2+h^2/8)\) for \(h\ge0\),

\[
F_N(c)=F_{\chi^2_\nu}(Nx_+)-F_{\chi^2_\nu}(Nx_-)
-e^{-c/2}K_N\{P(x_+)-P(x_-)\},
\]

where \(P'(x)=x^{-4}(1+h(x)/2+h(x)^2/8)\). An explicit expression is

\[
P=a_0J_0+a_1J_1-a_1K_0+a_2J_2-2a_2K_1+a_2L_0,
\]

with \(A=c+N\), \(a_0=1+A/2+A^2/8\), \(a_1=N(A+2)/4\), \(a_2=N^2/8\), and

\[
\begin{aligned}
J_0&=-\frac1{3x^3},&
J_1&=-\frac{\log x/3+1/9}{x^3},&
J_2&=-\frac{(\log x)^2/3+2\log x/9+2/27}{x^3},\\
K_0&=-\frac1{2x^2},&
K_1&=-\frac{\log x/2+1/4}{x^2},&
L_0&=-\frac1x.
\end{aligned}
\]

These identities follow by expanding the polynomial in \(h\) and differentiating the six displayed primitives. In particular,

\[
e^{-h(x)/2}\,Nf_{\chi^2_\nu}(Nx)
=e^{-c/2}K_Nx^{-4},
\]

because \(m-1-N/2=-4\). This also verifies the change-of-variable constant. At \(c=0\), \(F_N(c)=0\). For \(c>0\), monotone root brackets enclose both positive endpoints. Evaluate the mass term and the correction term over these root intervals using outward arithmetic, then subtract their enclosures; cancellation of endpoint errors is not assumed. A critical value is acceptable only when the lower endpoint of its CDF enclosure is at least \(1-\delta\). The displayed distributional formula holds for every integer \(N>6\); the numerical calibration considered here is restricted to \(N\in\{60,240,960\}\) and \(\delta=0.05\).

## Intercept-constrained support and variance optimization

For a fixed \(v\), the coefficient slice of \(\mathcal C\) is

\[
\{b:\ell\le b_0\le u,\quad
(b-\widehat b)^\top M(b-\widehat b)\le R(v)\},
\quad
R(v)=v\{c+N-N\log(Nv/W)\}-W.
\]

Let \(d\) be the distance from \(\widehat b_0\) to \([\ell,u]\). The slice is nonempty exactly when \(R(v)\ge d^2/C_{00}\). Also,

\[
R'(v)=c-N\log(Nv/W),\qquad R''(v)=-N/v<0.
\]

Thus the admissible variance set is an interval, a singleton, or empty. Its endpoints need not coincide with \(v_L,v_H\).

For a direction \(\phi=\phi(x)\), let \(H_x(R)\) be the maximum of \(\phi^\top b\) over the coefficient slice with squared radius \(R\). Define \(h=\phi^\top C\phi>0\), \(w=(C\phi)_0\), and \(h_c=h-w^2/C_{00}\ge0\). If the unconstrained maximizing intercept \(\widehat b_0+w\sqrt{R/h}\) belongs to \([\ell,u]\), then

\[
H_x(R)=\phi^\top\widehat b+\sqrt{hR}.
\]

Otherwise the maximizing intercept equals the violated endpoint \(a\in\{\ell,u\}\), and, on a nonempty slice,

\[
H_x(R)=\phi^\top\widehat b
+\frac{w}{C_{00}}(a-\widehat b_0)
+\sqrt{h_c\left\{R-\frac{(a-\widehat b_0)^2}{C_{00}}\right\}}.
\]

The first formula is the ellipsoid support function. The second follows by projecting onto the affine hyperplane \(b_0=a\) and optimizing in its remaining directions. The minimum squared distance to that hyperplane is \((a-\widehat b_0)^2/C_{00}\), which also gives the nonemptiness criterion by minimizing over \(a\in[\ell,u]\).

**Proposition 2.** On its nonempty domain, \(H_x(R)\) is nondecreasing and concave. Therefore

\[
f_x(v)=H_x\{R(v)\}+z_+s(x)\sqrt v,
\qquad z_+\ge z_{1-\alpha}>0,
\]

is strictly concave on every nondegenerate admissible variance interval.

*Proof.* Monotonicity follows from nested coefficient slices. For feasible pairs \((b_1,R_1)\) and \((b_2,R_2)\), convexity of the quadratic form implies that \((\lambda b_1+(1-\lambda)b_2,\lambda R_1+(1-\lambda)R_2)\) is feasible. The intercept interval is convex and the optimized objective is linear, proving concavity of the value function. Composition of a nondecreasing concave function with the concave radius \(R(v)\) is concave. Adding the strictly concave positive square-root term gives the final assertion. \(\square\)

## Reliable global bounds with uncertain numerical statistics

Suppose numerical intervals enclose the exact \(\widehat b\) and \(W\). A point \(v_0\in[v_L,v_H]\) is called commonly feasible if its coefficient slice is nonempty for every statistic represented by those intervals. At such a point, suppose intervals \([F_L,F_U]\) and \([D_L,D_U]\) enclose the value and a supergradient, respectively, of every represented real concave function \(f_x\). Set

\[
\bar D=(D_L+D_U)/2,\qquad
E=\frac{D_U-D_L}{2}\max\{v_0-v_L,v_H-v_0\}.
\]

For every represented function and each of its admissible \(v\), concavity gives

\[
f_x(v)\le F_U+\bar D(v-v_0)+E.
\]

Indeed, the difference between its actual supergradient and \(\bar D\), multiplied by \(v-v_0\), is at most \(E\). This argument uses the concavity of each real function; it does not assume that the upper endpoint of an interval-valued formula is itself concave.

Given finitely many such affine upper bounds, their pointwise minimum is a piecewise-linear concave upper bound. Its maximum over \([v_L,v_H]\) occurs at an endpoint or a pairwise intersection of lines within the interval and is computable with exact rational arithmetic when the line coefficients are rational. Enlarging the maximization domain to include empty slices is conservative. A coarse valid bound can also be retained using the maximum radius and \(v_H\), and intersected with the affine bound by taking the smaller upper endpoint.

A construction that supplies a feasible coefficient vector for every represented statistic at a commonly feasible variance, together with a lower bound on all its objective values, supplies a common lower bound on the represented optima. Feasibility for just one representative statistic is insufficient. If common feasibility is not established, this construction asserts no finite lower bound. A floating-point optimizer may propose evaluation locations but cannot establish an upper bound. Degenerate radii or unresolved support branches require a separately valid supergradient or retention of a coarse upper bound. Quantizing a valid upper bound upward preserves its direction. Failing to attain a requested upper-minus-lower tolerance does not invalidate an already established nonpositive upper bound.

The numerical argument presupposes an enclosure of the sufficient statistics of the observations appearing in the Gaussian model. Enclosing statistics computed from stored rounded observations establishes that arithmetic statement; it does not by itself enclose an unobserved ideal observation or prove that a finite-precision random generator is an exact Gaussian source.

## Simultaneous safety of terminal recommendations

**Proposition 3.** Suppose an algorithm returns the empty set if its confidence region is proved empty or if it cannot establish valid required numerical bounds. Otherwise, let \(U(x)\) be a valid upper bound on \(\sup_{(b,v)\in\mathcal C}q_{b,v}(x)\) for every accepted design, and recommend any subset \(S\subseteq\{x:U(x)\le0\}\). Then, at the prescribed sample size,

\[
\Pr_{b^*,v^*}\{\exists x\in S:q_{b^*,v^*}(x)>0\}\le\delta.
\]

*Proof.* On the joint coverage event in Proposition 1, the true parameter lies in \(\mathcal C\). For every accepted design, \(q_{b^*,v^*}(x)\le U(x)\le0\), simultaneously. Thus an infeasible recommendation implies failure of that coverage event. Taking probabilities proves the claim. Empty recommendations do not produce a false feasibility assertion. \(\square\)

This statement allows data-dependent terminal hypervolume optimization and requires no additional union bound over the finite design set. It does not bound the probability of obtaining a nonempty or near-optimal recommendation: conservative exclusion of feasible designs can still cause substantial hypervolume loss. The statement concerns one prespecified sample size in the correctly specified Gaussian model. It is not a guarantee for response-adaptive sampling, optional stopping, unknown relative variance functions or misspecified response distributions. If the procedure is chosen after inspecting development observations, the theorem still describes fresh repetitions of the subsequently fixed procedure under its assumptions; it does not provide selection-adjusted or conditional coverage for that reused development sample. The likelihood and support arguments are standard finite-dimensional statistical and convex-analytic tools; their use alone does not establish a new simulation optimization method.
