# Line edits for the manuscript and Electronic Companion

177 source-specific edits  ·  Source SHA-256 begins with `729d439f4d73`  ·  Lines refer to the supplied 1,559-line file.

Each entry reproduces the source text literally, including LaTeX. The proposed prose is meant for reading and adaptation. It uses ordinary percent signs and resolved references. Escape these where needed when inserting text into LaTeX. Entries that identify a deletion or move are editorial instructions. Some alternatives shorten a whole paragraph, so apply them together with the opening and closing transitions.

These edits address precision, readability and evidentiary scope. They do not infer who or what wrote the manuscript. The editorial decision counts recurring issues once, even when they affect many passages.

## Reading order

| Section | Edit numbers |
|---|---|
| Title and abstract | 1–6 |
| 1 · Introduction | 7–27 |
| 2 · Literature and Table 1 | 28–40 |
| 3 · Model, utility and illustration | 41–54 |
| 4 · Failure accounting and posterior updates | 55–74 |
| 5 · Characterization and optimization | 75–87 |
| 6.1 · Experimental design | 88–94 |
| 6.2 · Study 1 | 95–110 |
| 6.3 · Study 2 | 111–123 |
| 6.4 · Study 3 | 124–134 |
| 6.5 · Scope | 135–138 |
| 7 · Conclusion and reproducibility | 139–143 |
| References | 144–144 |
| EC opening | 145–145 |
| EC A.1 · Pathwise identity and jump | 146–148 |
| EC A.2 · Coupled learning | 149–151 |
| EC A.3 · Coverage | 152–155 |
| EC A.4 · Algorithms and predictive bound | 156–159 |
| EC B · Formal and numerical checks | 160–164 |
| EC C · Algorithm C.1 | 165–171 |
| EC D · Extended tables | 172–177 |

## Title and abstract


### 001 · L40–41

**Source**

```tex
\title{\textbf{The Value of Replacing a Risky Pareto Recommendation:\\
Redundancy Arbitrage, Discontinuous Information Value, and Exact Optimization}}
```

Replacement is one application of the more general report problem. A shorter title puts the decision first.

**Proposed edit**

Risk-Penalized Pareto Reports in Simulation Optimization

### 002 · L49

**Source**

`This single reimbursement term simultaneously generates comonotonic twin-pair redundancy arbitrage and discontinuous, negative weak-signal information value at the eligibility boundary.`

Only the optimized value can jump. A fixed report has a continuous lower expectation. State the mandatory decision rule.

**Proposed edit**

This discount rewards nearly identical designs that fail together. With compulsory eligibility updating, it can also make the optimized score fall in expectation after an arbitrarily weak signal.

### 003 · L49

**Source**

`We further prove that under coupled posterior beliefs, single-site acquisition rules that freeze competing observed designs can suffer relative ranking regret approaching $100\%$, even as cross-design correlation vanishes along archives near the feasibility boundary.`

The construction is specific to the thresholded two-witness criterion and a sequence of priors.

**Proposed edit**

Under the exclusive two-witness score, updating only the sampled site can forfeit nearly all the best one-step gain as latent correlations and distances to the eligibility threshold jointly vanish.

### 004 · L49

**Source**

`To resolve the objective pathology, we characterize single-charge coverage utility as the unique rule within nonincreasing multiplicity-dependent failure charges whose sharp worst-case value is continuous in marginal feasibility probabilities, restoring Lipschitz continuity and nonnegative martingale value of information.`

A fixed report has continuous value under every charge in the stated class. Geometry must remain fixed for the information result.

**Proposed edit**

Among nonincreasing failure charges with the singleton price fixed, only a constant charge makes the optimal eligible-report value continuous in feasibility probabilities for every finite archive. With fixed geometry, a martingale update cannot lower its expectation.

### 005 · L49

**Source**

`Exploiting an exact three-dimensional lifting constrained to two-dimensional strict antichains, we develop exact all-deletions dynamic programs running in $O(m^3)$ time for sharp all-cover coverage and $O(m^2\log m)$ time for a conservative two-witness score over $m$ eligible designs.`

“Sharp all-cover coverage” repeats the same noun. State which objective each algorithm optimizes.

**Proposed edit**

For $m$ eligible designs, we compute the optimum and all single-design deletion values in $O(m^3)$ time for single-charge coverage and $O(m^2\log m)$ for a two-witness lower bound on the exclusive score.

### 006 · L49

**Source**

`Offline validation across $2{,}899$ archived benchmark reports shows that $40.1\%$ of planned production reports contain multiply covered failures, and neutralizing redundancy arbitrage on a $5{,}337$-action battery-microgrid counterfactual reverses the legacy ranking and restores the previously chosen action to rank~1.`

A denominator changes mid-sentence and “restores” treats the earlier action as a ground truth.

**Proposed edit**

Under the archived labels, shared failures occurred in 289 of 720 primary operational reports (40.1%) and 875 of 2,899 saved reports overall (30.2%). In one deliberately selected microgrid state, changing the score moved the former leading action to estimated rank 97 among 5,337 actions.

## 1 · Introduction


### 007 · L64

**Source**

`Operational planners routinely rely on stochastic discrete-event simulators to evaluate system designs that balance two competing expected performance measures subject to a probabilistic service-level or reliability constraint.`

Lead with the loss a planner actually faces. The current opening delays the decision until the end of the paragraph.

**Proposed edit**

A hospital offers a set of staffing plans. Two plans meet the same cost and mean-wait targets on paper, yet both violate the service standard. How should the hospital value that unmet promise?

### 008 · L64

**Source**

`In hospital emergency department staffing, managers weigh staffing expenditure against mean patient waiting time while requiring that overcrowding probabilities remain below a regulatory threshold. In battery energy storage system microgrid dispatch, operators trade off operating cost against carbon emissions while limiting the probability of loss-of-load events.`

The two motivating events do not match the implemented simulators. A regulatory basis is not supplied.

**Proposed edit**

The staffing model limits the probability that the daily 90th percentile of waiting time exceeds 45 minutes. The dispatch model limits the probability that peak feeder import exceeds 3.65 MW. Both exceedance probabilities must be at most 5%.

### 009 · L66

**Source**

`Under this rule, a singleton design is worthwhile if and only if its feasibility probability exceeds a risk-tolerance cutoff, and sequential sampling appears to have a clean replacement interpretation: simulate the design whose posterior update most increases the optimal value of replacing risky portfolio members.`

Distinguish strict gain, equality, and the decision to admit a design in (3.9)–(3.10).

**Proposed edit**

A singleton of positive area improves on abstention when $p_i>c$ and ties it at $p_i=c$. We admit equality and reassess eligibility after each observation.

### 010 · L68

**Source**

`This paper uncovers two structural pathologies hidden beneath that intuition and provides exact, constructive remedies for both portfolio valuation and combinatorial optimization.`

Replace a promise of comprehensive remedies with the decision criterion.

**Proposed edit**

We ask what a report promises at each performance target and how that promise affects the value of another observation.

### 011 · L68

**Source**

`First, exclusive-area failure penalties contain an algebraic flaw whenever two or more recommended designs overlap in objective space.`

Geometric overlap alone is insufficient. Whether the rule is undesirable depends on what constitutes failure.

**Proposed edit**

If a target requires at least one feasible design, an exclusive penalty understates the loss whenever all of its multiple covering designs fail.

### 012 · L68

**Source**

`Crucially, the exact same reimbursement term also destroys continuity of the optimal portfolio value at the eligibility cutoff, producing a positive upward jump upon entering a portfolio alongside an existing partner and a strictly negative limiting VoI for arbitrarily weak symmetric signals at the boundary.`

Avoid the second emphatic statement of a conditional result.

**Proposed edit**

A design that becomes eligible can remove the penalty on a large common region even when its own expected exclusive contribution is zero.

### 013 · L70

**Source**

`Second, even if one computes single-site posterior updates with exact analytic integration, deterministic objectives, and zero pruning error, sequential lookahead policies that freeze the beliefs of competing observed designs suffer a fundamental coupled-learning impossibility.`

Specify the score and direction of quantification. This is an existence result for a maximizer of the local index.

**Proposed edit**

Under the two-witness score $L_2$, we construct instances in which updating only the sampled design loses nearly all the best expected gain, even with exact local integration.

### 014 · L72

**Source**

`Recognizing the root cause of the objective pathology yields a sharp constructive characterization. Rather than merely proposing single-charge coverage as an ad hoc alternative, we examine the broad class of local area-additive risk utilities that charge a nonincreasing penalty as the number of failed designs covering a target increases. Within this class, continuity of the sharp marginal worst-case portfolio value in marginal feasibility probabilities holds across all finite geometries if and only if every failed coverage multiplicity carries the exact same charge. Single-charge coverage utility is therefore uniquely pinned down by continuity.`

Four successive claims repeat the conclusion. Keep the charge class and quantifiers.

**Proposed edit**

Fix the price of a single failure and allow the price per failed target to fall with the number of designs covering it. For every such discount, some finite archive exhibits a jump in optimal value when one design becomes eligible.

### 015 · L72

**Source**

`Under this unique utility, the sharp marginal worst-case expectation over any portfolio is an exact affine transformation of the Lov\'{a}sz extension of a submodular coverage function evaluated under a common-threshold coupling, and admits an exact three-dimensional hypervolume lifting in which each eligible design's signed reliability weight supplies the third coordinate.`

Separate classical fixed-set facts from the report constraint.

**Proposed edit**

For a fixed report, a common threshold attains the lower expected feasible area. Subtracting $cH(S)$ and dividing by $\beta$ gives the single-charge score. Eligible designs have nonnegative weights, so this score is the volume of a union of boxes.

### 016 · L74

**Source**

`To make both portfolio selection and sequential replacement analysis computationally tractable, we derive exact all-deletions dynamic programming (DP) algorithms that compute the optimal portfolio value and every single-site deletion optimum in a single pass.`

The algorithm has an inside pass and an outside pass. State the output directly.

**Proposed edit**

For each design, we compute the best report value attainable after its removal. The algorithm shares subproblems across all deletions.

### 017 · L76

**Source**

`We validate these structural predictions strictly offline on frozen simulation archives without launching new closed-loop optimization runs or touching held-out confirmation seeds.`

The held-out seed handling belongs in the design description.

**Proposed edit**

We examine three consequences in archived simulations. We recompute a one-step decision, rescore saved reports, and compare selectors on the same observed designs.

### 018 · L76

**Source**

`Across an $8{,}020$-run benchmark inventory spanning two twenty-four-dimensional operational case studies—an emergency department staffing simulator and a battery-microgrid dispatch simulator—and ten synthetic benchmarks, $2{,}899$ archived runs retain saved recommendation portfolios (covering both operational simulators and five synthetic benchmarks).`

The inventory includes an absent record. Avoid referring to 8,020 completed runs.

**Proposed edit**

The planned inventory contains 8,020 records. We can rescore 2,899 saved reports from two operational and five synthetic problems.

### 019 · L76

**Source**

`On a frozen microgrid state where legacy valuation favored a redundant candidate over an explored alternative across $5{,}337$ candidate actions, prohibiting just a single overlapping pair under the unchanged legacy utility reverses the ranking, and replacing legacy valuation with sharp all-cover coverage drops the redundant candidate from rank~1 to rank~97 while restoring the originally selected action to rank~1 across the full menu.`

Keep the earlier menu ranking separate from fresh two-action evidence.

**Proposed edit**

At one selected microgrid checkpoint, prohibiting a pair reversed the comparison between two actions. The action ranked first in the earlier exclusive-score calculation ranked 97th under the new coverage score.

### 020 · L76

**Source**

`Across fifteen frozen paid archives, exact sharp coverage selection outperforms legacy mean-Pareto filtering and exposes when legacy two-witness optimization itself degrades true coverage.`

Two comparisons tie, and the target is the objective being optimized.

**Proposed edit**

Across 15 checkpoints, optimizing $W$ improved that score over the pruned mean frontier at 13 checkpoints and tied it at two.

### 021 · L81

**Source**

`This paper makes four connected contributions to the theory and methodology of multiobjective simulation optimization (MOSO) under probabilistic constraints.`

The introduction already tells this story in lines 68–76. Retain either that narrative or the four-item list and remove the duplicate roadmap at line 90.

**Proposed edit**

Our central question is which failure charges preserve continuity when the set of admissible reports changes with the data.

### 022 · L84

**Source**

`\item \emph{Exact pathwise diagnosis of exclusive-area risk utilities.} We establish a model-free pathwise decomposition showing that exclusive-area failure penalties equal single-charge coverage utility plus an exact positive reimbursement on multiply covered failures.`

The subject is the utility. The penalty alone cannot equal utility plus a reimbursement.

**Proposed edit**

The exclusive utility exceeds the single-charge utility by the failure price times the area covered by several designs that all fail.

### 023 · L85

**Source**

`\item \emph{Coupled-learning impossibility for single-site acquisition.} We prove that freezing other observed designs when valuing a portfolio replacement can incur relative coupled-posterior ranking regret approaching one hundred percent, even under exact integration, deterministic objectives, and zero pruning error, and prove a stronger vanishing-correlation impossibility showing that no fixed positive correlation cutoff uniformly protects against this loss.`

Two identical verbs and a broad claim of impossibility obscure the counterexample.

**Proposed edit**

We give two examples in which the action maximizing a one-site approximation loses nearly all the coupled gain under $L_2$. One example has vanishing latent correlation.

### 024 · L86

**Source**

`\item \emph{Continuity characterization and exact all-deletions optimization.} We prove that within nonincreasing multiplicity-dependent failure charges, single-charge coverage is the unique utility whose sharp worst-case optimum is continuous in marginal feasibility probabilities, restoring Lipschitz continuity and nonnegative martingale VoI.`

Keep the continuity and information conditions together.

**Proposed edit**

For fixed rectangles, the optimal eligible-report value under a constant failure charge is convex and Lipschitz in the marginal probabilities. No strict discount in the stated class preserves continuity across all finite archives.

### 025 · L86

**Source**

`We further prove an exact three-dimensional lifting identity and develop two exact all-deletions dynamic programs—an inside-outside interval algorithm running in cubic time in the number of eligible designs for sharp all-cover coverage and a monotone-CHT algorithm running in log-quadratic time for the conservative two-witness score—together with exact constant-time pair-forbidding queries and machine-checked formal verification of the core finite identities in Lean~4.`

The formal checks cover parts of the results. Separate the two optimization claims from the proof support.

**Proposed edit**

The coverage algorithm optimizes an anchored volume subject to the planar trade-off constraint. The second algorithm optimizes the two-witness lower bound. Appendix B specifies the finite identities checked in Lean.

### 026 · L87

**Source**

`\item \emph{Offline empirical validation on frozen simulation archives.} Through three strictly offline studies—a full-resolution $5{,}337$-action microgrid causal intervention, a dual-utility audit of $2{,}899$ saved reports spanning two operational simulators and five synthetic benchmarks (from an $8{,}020$-run inventory covering ten synthetic benchmarks), and an identical-archive terminal selector and scaling study across fifteen snapshots—we quantify how often shared failures distort benchmark evaluations, verify full-menu rank restoration under sharp coverage, and isolate the empirical boundaries between exclusive-area pruning, dominated-design retention, and coupled replication-horizon effects.`

The sample, interventions and algorithm timings belong in the design table.

**Proposed edit**

We quantify the change in a sampling decision at one microgrid checkpoint, the frequency of shared failures in saved reports, and the score lost through pruning at fixed checkpoints.

### 027 · L90

**Source**

`The remainder of the paper is organized as follows. Section~\ref{sec:lit} reviews related streams in simulation optimization, VoI acquisition, and hypervolume subset selection, positioning our work in Table~\ref{tab:lit_taxonomy}. Section~\ref{sec:formulation} formulates the discrete chance-constrained bi-objective decision problem and compares exclusive-area and marginal worst-case portfolio scoring. Section~\ref{sec:pathology} proves the pathwise redundancy-reimbursement identity, the threshold discontinuity, and the coupled-learning impossibility theorems. Section~\ref{sec:remedy} establishes the continuity uniqueness characterization, the three-dimensional lifting and martingale VoI properties, and the exact all-deletions dynamic programs. Section~\ref{sec:experiments} reports the three offline empirical studies and examines operational scope and limitations. Section~\ref{sec:conclusion} concludes. Complete proofs, formal verification scope, detailed algorithmic pseudocode, and extended tables are provided in the Electronic Companion (EC).`

The introduction already gives an ordered list of contributions.

**Proposed edit**

Delete the section-by-section roadmap. Retain one sentence directing readers to the proofs and tables in the Electronic Companion.

## 2 · Literature and Table 1


### 028 · L102

**Source**

`This section situates our analysis at the intersection of four research streams: multiobjective and chance-constrained discrete optimization via simulation (DOvS), VoI and lookahead Bayesian optimization (BO), hypervolume subset selection and submodular coverage optimization, and heteroscedastic surrogate modeling and diagnostic evaluation. For each stream, we synthesize the central modeling assumptions and identify the specific structural gap addressed in Sections~\ref{sec:pathology} and~\ref{sec:remedy}. Table~\ref{tab:lit_taxonomy} summarizes how the closest neighboring studies compare across risk semantics, coupled-belief acquisition, and exact all-deletions portfolio optimization.`

The roadmap at the end of §1 is followed immediately by a second roadmap.

**Proposed edit**

An acquisition rule depends on which report the analyst can issue after sampling. We compare how earlier work specifies the report, values its outcomes, and updates that value after an observation.

### 029 · L109

**Source**

`Yet existing MOSO formulations almost universally treat terminal recommendation as either progressive feasibility penalization or a pure feasibility-filtering step—returning estimated nondominated designs that pass a marginal confidence test—without modeling how overlapping infeasible designs interact inside a portfolio-level risk utility. Consequently, the structural pathology of exclusive-area penalties under overlapping failures and the need to optimize portfolios over the full eligible archive (including geometrically dominated but more reliable backups) have remained unexamined.`

A field-wide negative claim would require a systematic review. Identify a specific difference in the decision.

**Proposed edit**

Identifying a feasible design leaves a separate question for a portfolio. How much should the loss on a shared target depend on the number of failed recommendations?

### 030 · L114

**Source**

`Most closely related to sequential lookahead, \citet{Daulton2023} introduce the Hypervolume Knowledge Gradient (HVKG), a one-step VoI acquisition function for decoupled and noisy MOBO.`

Name what the closest predecessor actually optimizes.

**Proposed edit**

Daulton et al. (2023) select a finite set by the hypervolume of its posterior means and use the expected improvement in this optimized value to choose a measurement.

### 031 · L116

**Source**

`In particular, standard VoI theory relies on Blackwell-style convexity of the terminal value to guarantee nonnegative expected information gain.`

Blackwell comparisons rely on the ability to reproduce the uninformed decision under a fixed decision problem. Continuity of the decision rule is unnecessary.

**Proposed edit**

When the decision maker can ignore the signal and retain the original action, observing it cannot reduce the optimal expected payoff. Here the signal can make a previously admissible report unavailable.

### 032 · L121

**Source**

`In two dimensions, when candidates form a nondominated chain, exact DP solves cardinality-constrained HSSP in polynomial time \citep{Bringmann2014,Kuhn2016}.`

Credit the earlier envelope acceleration explicitly.

**Proposed edit**

Bringmann et al. (2014) use an upper envelope of lines to select a planar subset of prescribed size. Kuhn et al. (2016) also formulate the problem as a shortest path with a prescribed number of links.

### 033 · L123

**Source**

`Second, rather than imposing a cardinality cap on a three-dimensional point set (which is NP-hard in general) or dropping cardinality altogether (which would trivially admit every eligible design), operational reporting requires the recommended portfolio to form a strict trade-off antichain in the original two performance objectives, selected from an arbitrary archive containing geometrically dominated but more reliable backups.`

Separate an assumption here from a general requirement of practice.

**Proposed edit**

We impose a different restriction. A report may contain any number of eligible designs, but no two may dominate one another in the original objective plane.

### 034 · L123

**Source**

`Third, sequential VoI and causal attribution require not only the optimal portfolio value or the hypervolume contribution of a point within a fixed set \citep{Guerreiro2021}, but the simultaneous \emph{reoptimized} deletion optima across every eligible design—each allowing arbitrary replacement designs to enter when a design is removed.`

Full reoptimization under each posterior draw does not intrinsically need all deletion values. Identify the actual application.

**Proposed edit**

We compute the best attainable value after each individual removal, allowing substitutes to enter. These values also give the cost of prohibiting a specified pair.

### 035 · L128

**Source**

`Stochastic kriging \citep{Ankenman2010} separates intrinsic simulation noise from extrinsic metamodel uncertainty with analytical mean squared error (MSE) characterization, enabling replication-aware design across heteroscedastic response surfaces \citep{ChenZhou2017,Jalali2017,Binois2018,Binois2019,Jin2026}.`

Several citations follow one broad assertion about noise and replication. State the distinctions actually needed.

**Proposed edit**

Stochastic kriging separates simulation noise from uncertainty about the response surface (Ankenman et al. 2010). Their relative magnitudes influence whether to sample a new design or replicate an existing one (Binois et al. 2019).

### 036 · L128

**Source**

`Our empirical study directly extends this diagnostic perspective to chance-constrained multiobjective benchmarking: by rescoring identical saved portfolios from adapted published methods under both exclusive-area and single-charge coverage utilities—without altering the archived trajectories—we expose how often multiply covered failures inflate apparent performance and flip comparative mean rankings.`

Explain the outcome that changed and what the tests say.

**Proposed edit**

We hold reports fixed and change the price of shared failures. Four of 30 operational mean differences changed sign. The same ten comparisons rejected under both scores.

### 037 · L132 · Table 1

**Source**

`\caption{Positioning of this paper relative to closest neighboring streams in simulation optimization, lookahead Bayesian optimization, and hypervolume subset selection.}`

Table 1 grades unrelated contributions on the authors’ own results. Replace the “No” columns at line 138 and add the omitted correlated KG and coverage foundations.

**Proposed edit**

Decision, uncertainty model, report constraint, and optimization output in related work.

### 038 · L138 · Table 1 header

**Source**

`Reference & Primary Problem Setting & Multi-Obj.\ Risk Portfolio & Coupled VoI Impossibility & Reoptimized All-Deletions DP & Formal / Exact Guarantees \\`

Use columns meaningful to each comparator.

**Proposed edit**

Reference | Terminal decision | Treatment of uncertainty | Admissible sets | Computational output

### 039 · L148 · Table 1, planar HSSP

**Source**

`\citet{Bringmann2014,Kuhn2016} & Two-dim.\ HSSP (cardinality cap) & Unweighted & No & Fixed-set & Exact 2D DP \\`

A cardinality-constrained optimizer selects a subset. The entry “Fixed-set” is misleading.

**Proposed edit**

Bringmann et al. (2014), Kuhn et al. (2016) | Planar hypervolume | Deterministic points | Prescribed size $k$ | An optimal subset

### 040 · L151 · Table 1, final row

**Source**

`\textbf{This paper} & \textbf{Risky Pareto portfolio \& VoI} & \textbf{Exact excl.\ vs.\ coverage} & \textbf{Yes (vanishing corr.)} & \textbf{Cubic / log-quadratic} & \textbf{Proofs + Lean~4} \\`

Name the mathematical output in place of a list of affirmative self-assessments.

**Proposed edit**

This paper | Risk-penalized report | Marginal feasibility probabilities | Eligible planar antichain | Optimum and every reoptimized single-design deletion value

## 3 · Model, utility and illustration


### 041 · L166

**Source**

`This section introduces the chance-constrained bi-objective discrete simulation optimization model, defines the normalized objective-space representation of an observed design archive, and contrasts realized exclusive-area risk utility against marginal worst-case portfolio valuation. Throughout, we separate the underlying physical simulation model from the posterior beliefs available to a decision maker after a finite budget of simulation calls, following the modeling discipline of \citet{Ankenman2010}.`

Replace the organizational preamble with the distinction used in every result.

**Proposed edit**

The physical constraint fixes whether a design is feasible. The posterior probability measures our uncertainty about that fact. The reporting rule determines whether we may recommend it.

### 042 · L171

**Source**

`Consider a finite $d$-dimensional discrete decision space $\Xcal \subset \Z^d$, where each design $x \in \Xcal$ represents an operational configuration such as a staffing schedule across shift periods or a battery dispatch policy over an operating horizon.`

The symbol $x$ will also be an objective coordinate.

**Proposed edit**

Let $u\in\mathcal X\subset\mathbb Z^d$ denote a staffing or dispatch decision. Reserve $(x_i,y_i)$ for the two normalized objective coordinates of design $i$.

### 043 · L178

**Source**

`After $n_{\mathrm{eval}} \le N$ simulation calls, let $\Acal = \{1, \dots, n\}$ index the $n$ distinct designs evaluated so far (the paid archive), with realized binary feasibility indicators $F_i \in \{0, 1\}$, where $F_i = 1$ if design $i$ satisfies \eqref{eq:chance_constraint} and $F_i = 0$ otherwise. Because neither the expected objectives nor the true feasibility indicators are observed without noise, a Bayesian surrogate supplies predictive objective coordinates and marginal feasibility probabilities $p_i = \Prob(F_i = 1 \mid \mathcal{H}_{n_{\mathrm{eval}}}) \in [0, 1]$ conditional on the observation history $\mathcal{H}_{n_{\mathrm{eval}}}$.`

True feasibility is a latent property of a design. An observed exceedance is a different random variable.

**Proposed edit**

Index the $n$ distinct evaluated designs by $i$. Let $\theta_i=\Pr_\xi(G_i>\tau)$ and $F_i=\mathbf1\{\theta_i\le\alpha\}$. The posterior probability $p_i=\Pr(\theta_i\le\alpha\mid\mathcal H)$ measures uncertainty about feasibility.

### 044 · L178

**Source**

`To evaluate multiobjective trade-offs relative to a common reference corner, we normalize each design's two objectives by a fixed physical reference point so that the normalized reference corner is $r^{\mathrm{ref}} = (1, 1)$ and design $i$ has normalized coordinates $f_i = (x_i, y_i) \in \R^2$.`

Separate objective estimates in the optimization problem from the validation coordinates.

**Proposed edit**

For selection, $f_i$ is the vector of posterior mean objectives divided componentwise by a fixed reference vector. Study 2 instead uses saved evaluation means or analytical objectives with the same normalization.

### 045 · L183

**Source**

`which is understood to be empty (zero area) whenever $x_i \ge 1$ or $y_i \ge 1$, and lies inside $[0, 1]^2$ whenever $x_i, y_i \in [0, 1)$ while still allowing negative coordinates when an objective beats the nominal origin.`

“In-box” later permits negative coordinates. Define the admissible range once.

**Proposed edit**

A rectangle has zero area if either coordinate is at least one. We allow negative coordinates and use “inside the reference limits” for $x_i<1$ and $y_i<1$.

### 046 · L198

**Source**

`Operational reporting conventions in bi-objective optimization require the recommended portfolio to present distinct, nonredundant trade-offs in the two primary performance measures; formally, a nonempty portfolio $S = \{i_1, \dots, i_s\}$ is a strict $(x, y)$-antichain if its members can be ordered so that`

Motivate a modeling choice without suggesting an industry mandate. Distinguish within-report comparability from a filter on the full archive.

**Proposed edit**

We require the reported designs to offer distinct cost–performance trade-offs. Reliability affects eligibility and valuation. An eligible backup may replace a design that dominates it, although the two cannot appear together. A nonempty report is admissible in objective space if its members can be ordered as follows.

### 047 · L203

**Source**

`We write $a \prec b$ whenever $x_a < x_b$ and $y_a > y_b$, so that strict $(x, y)$-antichains correspond precisely to strictly ordered chains under $\prec$, together with the empty abstention report $S = \emptyset$.`

The chain condition alone does not enforce the reference limits.

**Proposed edit**

On sites inside the reference limits, write $a\prec b$ if $x_a<x_b$ and $y_a>y_b$. An admissible report is a chain under this order, possibly empty, subject to the eligibility condition below.

### 048 · L214

**Source**

`A widely intuitive risk-penalized portfolio utility subtracts $\lambda$ times the exclusive hypervolume contribution of every infeasible design in $S$ from realized feasible hypervolume:`

Avoid an unsupported appeal to intuition.

**Proposed edit**

Consider charging each infeasible design for the area that only it covers.

### 049 · L229

**Source**

`We call design $i$ eligible if $p_i \ge c$ and $x_i < 1, y_i < 1$, and we denote by $\Scal(\Acal)$ the family of all strict $(x, y)$-antichains of eligible designs in $\Acal$ (including $\emptyset$).`

The positive singleton calculation motivates a compulsory rule. It does not derive portfolio admissibility.

**Proposed edit**

We impose a separate reporting requirement. At every decision, a design may appear only if $p_i\ge c$ and both coordinates are below one. We allow abstention and apply this requirement again after each observation.

### 050 · L234

**Source**

`In practice, surrogates often provide reliable marginal probabilities $p_i$ while joint tail dependence across designs is misspecified or costly to integrate.`

No evidence establishes marginal calibration in the selected tail.

**Proposed edit**

We take the marginal probabilities as inputs and allow any joint feasibility law consistent with them.

### 051 · L239 · (3.12)

**Source**

`A conservative strip approximation of \eqref{eq:worst_case_def} for a strict antichain $S = \{i_1 \prec \dots \prec i_s\}$ prices each vertical strip $[x_{i_l}, x_{i_{l+1}}]$ (with $x_{i_{s+1}} = 1$ and $y_{i_0} = 1$) using only design $i_l$ on its exclusive lower segment $[y_{i_l}, y_{i_{l-1}}]$ and the larger marginal $\max(p_{i_l}, p_{i_{l-1}})$ of the last two witnesses on the overlapping upper segment $[y_{i_{l-1}}, 1]$:`

Motivate the asymmetric use of $q$ and $p$ before the strip formula.

**Proposed edit**

In each strip the newest design alone covers the lower segment, which earns its signed density $q$. The upper segment incurs no exclusive penalty. To bound its success probability from below, retain only the two most recent covering designs. Write $i_0$ and $i_{s+1}$ for boundary indices with $y_{i_0}=x_{i_{s+1}}=1$ and $p_{i_0}=0$.

### 052 · L244 · (3.12)

**Source**

`For three or more covering designs ($s \ge 3$), the maximum over the last two witnesses can be strictly smaller than the maximum over all covering designs, making $L_2(S)$ a conservative lower bound on $V_{\mathrm{excl}}(S; p)$.`

The lower bound applies to the exclusive objective, and it is pointwise in the cover set.

**Proposed edit**

Where three or more designs cover a target, the last two can omit the most reliable one. Thus $L_2(S)\le V_{\rm excl}(S;p)$, with equality whenever the last two attain the largest probability at almost every multiply covered target.

### 053 · L253

**Source**

`As Figure~\ref{fig:geometry_partition} previews, however, when two incomparable designs overlap in objective space under $\Uexcl$, a far less benign effect emerges: overlapping failures escape penalty entirely.`

The dominated pair in Example 1 cannot demonstrate the joint-report pathology.

**Proposed edit**

Example 1 concerns replacements. To study simultaneous recommendations, we turn to two incomparable designs whose rectangles overlap.

### 054 · L258 · Figure 1

**Source**

`\caption{Geometric structure of risk-penalized bi-objective portfolio coverage. (a) Pathwise partition of $\bigcup_{i \in S} R_i$ into feasible coverage $H_+$, singly covered failure $B_1$, and multiply covered failure $B_{\ge 2}$: exclusive-area utility $\Uexcl$ reimburses $+\lambda B_{\ge 2}$, whereas single-charge coverage $\Ucov$ penalizes all failed coverage at rate $-\lambda$. (b) Exact three-dimensional lifting $W(S) = \HV_3(\{(x_i, y_i, 1 - q_i)\}, (1, 1, 1))$ on Example~\ref{ex:dominated_backup}: the unrestricted union of both anchored boxes has volume $0.6468$, whereas enforcing a strict two-dimensional $(x, y)$-antichain restricts the report to either $\{2\}$ ($0.6400$) or $\{1\}$ ($0.0324$).}`

The caption names several undefined quantities and omits abstention from the feasible family.

**Proposed edit**

(a) Exclusive penalties leave jointly failed targets uncharged. (b) In Example 1 the two boxes have union volume 0.6468. Among nonempty reports the strict trade-off rule permits only the two singletons, with values 0.0324 and 0.6400.

## 4 · Failure accounting and posterior updates


### 055 · L272

**Source**

`This section establishes the paper's two negative structural results. First, we prove an exact model-free pathwise identity decomposing $\Uexcl(S)$ into single-charge coverage plus an explicit redundancy reimbursement on multiply covered failures, and show that this single term causes both twin-pair arbitrage and discontinuous negative weak-signal VoI. Second, we prove that even when single-site updates are integrated analytically with deterministic objectives and zero pruning error, freezing competing observed designs under a coupled posterior allows relative ranking regret to approach one hundred percent—even as cross-design correlation shrinks to zero. All proofs are presented in full in EC Appendix~\ref{ec:sec:proofs}.`

Repeat neither the abstract nor the contribution list at the start of every section.

**Proposed edit**

We first hold a report fixed and identify the failed targets that go uncharged. We then let a signal change which designs can enter the report.

### 056 · L277

**Source**

`For any portfolio $S \subseteq \Acal$ and any realization of the binary feasibility vector $F = (F_i)_{i \in S}$, every target point $t \in \bigcup_{i \in S} R_i$ belongs to exactly one of three disjoint measurable regions: the feasible region covered by at least one feasible design (area $H_+(S)$), the singly covered failed region covered by exactly one design in $S$ which happens to fail, or the multiply covered failed region covered by two or more designs in $S$ all of which fail.`

Introduce notation before the two long set-builder displays.

**Proposed edit**

For a covered target $t$, let $C_S(t)=\{i\in S:t\in R_i\}$ and $s_S(t)=\max_{i\in C_S(t)}F_i$. Failure means $s_S(t)=0$. Its multiplicity is $|C_S(t)|$.

### 057 · L278–285 · (4.1)–(4.2)

**Source**

```tex
\begin{equation}
\label{eq:b1_def}
B_1(S) = \Bigl|\Bigl\{t \in \bigcup_{j \in S} R_j : |\{i \in S : t \in R_i\}| = 1 \text{ and } F_i = 0 \text{ for that } i\Bigr\}\Bigr|,
\end{equation}
\begin{equation}
\label{eq:bge2_def}
B_{\ge 2}(S) = \Bigl|\Bigl\{t \in \bigcup_{j \in S} R_j : |\{i \in S : t \in R_i\}| \ge 2 \text{ and } F_i = 0 \text{ for all } i \in S \text{ with } t \in R_i\Bigr\}\Bigr|.
\end{equation}
```

The two displays repeat the cover set and leave the singleton index implicit. Integrate over the covered union only.

**Proposed edit**

With $U_S=\bigcup_{i\in S}R_i$, write $B_1=\int_{U_S}(1-s_S(t))\mathbf1\{|C_S(t)|=1\}\,dt$ and $B_{\ge2}=\int_{U_S}(1-s_S(t))\mathbf1\{|C_S(t)|\ge2\}\,dt$.

### 058 · L291

**Source**

`Our first result proves that $\Uexcl(S)$ differs from $\Ucov(S)$ by an exact positive reimbursement proportional to $B_{\ge 2}(S)$.`

The difference can be zero if the shared failed area or the price is zero.

**Proposed edit**

The difference is the nonnegative quantity $\lambda B_{\ge 2}(S)$.

### 059 · L304

**Source**

`Whenever a target region is covered by at least two infeasible designs, neither design owns that region exclusively, so deleting either design leaves the union unchanged and neither design is billed for the failure.`

Deleting one point need not leave the whole union unchanged. A feasible third coverer prevents a failure.

**Proposed edit**

At a target covered by at least two designs, deleting either one leaves the target covered. If all coverers fail, the exclusive rule assigns no penalty there.

### 060 · L306

**Source**

`Under this coupling, a singleton cell with $C(t) = \{i\}$ earns $q_i = (p_i - c)/\beta$, whereas any multi-cover cell with $|C(t)| \ge 2$ pays zero failure penalty and earns $\max_{i \in C(t)} p_i$.`

The second density belongs specifically to the exclusive criterion.

**Proposed edit**

Under exclusive charging, a singly covered target earns $q_i$. A target with at least two covering designs incurs no failure charge and earns $\max_{i\in C_S(t)}p_i$ in the worst case.

### 061 · L317 · Corollary 1(i)

**Source**

`This premium persists without attenuation as geometric separation $\|f_1 - f_2\| \to 0$ along any incomparable direction, and at $p = c$ each singleton has value $0$ while the pair earns $c I$.`

A positive limiting premium also requires positive limiting area and $p<1$.

**Proposed edit**

For fixed $p\in[c,1)$, as the two designs approach the same interior point through incomparable pairs, the premium tends to $\lambda(1-p)$ times the area of the limiting rectangle. At $p=c$ the pair earns $cI$ and either singleton earns zero.

### 062 · L332 · (4.7)

**Source**

`On two real nearby microgrid designs inspected in Section~\ref{sec:exp_mg} (rounded coordinates $(0.9436, 0.8502)$ and $(0.9432, 0.8504)$, areas $0.008449$ and $0.008497$, overlap $I = 0.00843744$ covering over $99\%$ of each rectangle), setting an illustrative common probability $p = 0.78$ at $\beta = 0.25$ yields a best singleton value of $0.001020$ and a single-charge pair value of $0.001021$, yet legacy $L_2$ awards the pair $0.006590$—more than six times the singleton value purely from the redundancy premium $3(0.22)(0.00843744) = 0.005569$.`

Tie the illustration to the named sites. Give the artificial probability its own label.

**Proposed edit**

Using the rounded coordinates of microgrid sites 211 and 226, we assign both sites the illustrative probability 0.78. The best singleton earns 0.001020. The pair earns 0.001021 under single charging and 0.006590 under exclusive charging.

### 063 · L332 · (4.7)

**Source**

`Note carefully that \eqref{eq:weak_signal_limit} arises from combining the discontinuous eligibility-coupled overlap bonus with compulsory posterior updating at the boundary; it does not violate Blackwell's theorem for freely discardable experiments with a continuous, unconstrained decision rule.`

Directly explain why the posterior can lower the optimized score. The stated Blackwell comparison adds an unnecessary regularity condition.

**Proposed edit**

The reporting rule excludes design 1 after a downward crossing. Standard information comparisons allow the decision maker to retain the uninformed action regardless of the signal.

### 064 · L337 · Figure 2

**Source**

`\caption{Analytical signatures of the two structural pathologies. (a) Optimal portfolio value versus $p_1$ on $f_1 = (0.1, 0.5)$, $f_2 = (0.5, 0.1)$, $p_2 = 0.90$, $\beta = 0.25$: Legacy $L_2$ jumps upward by $J = 0.075$ at $p_1 = 0.75$ (yielding weak-signal limit $-0.0375$), whereas Sharp $W$ is continuous and piecewise linear. (b) Proposition~\ref{prop:coupled_impossibility} and Corollary~\ref{cor:vanishing_corr}: relative coupled-posterior ranking regret of exact single-site acquisition approaches $100\%$ as $r \downarrow 0$ under both perfect cross-site correlation ($98.74\%$ at $r = 10^{-6}$) and vanishing cross-site correlation $r_{ij} = r$ with paid loading $r^2$ ($87.40\%$ at $r = 10^{-4}$, paid loading $10^{-8}$).}`

Use the caption to identify the variable that moves in each panel. Keep the quadrature percentages in the text.

**Proposed edit**

(a) At $p_1=0.75$, the optimum under $L_2$ jumps by 0.075, while the optimum under $W$ is continuous. (b) Relative regret under $L_2$ as the loading $r$ and the distance to the eligibility boundary shrink, with $r_{AB}=1$ or $r_{AB}=r$.

### 065 · L344

**Source**

`We now prove that under a coupled posterior working law, freezing competing paid designs suffers an irreducible ranking-regret impossibility even when objectives are deterministic, single-site integration is exact, and zero pruning approximation is used.`

“Irreducible” is stronger than an existence claim.

**Proposed edit**

We compare the action maximizing the one-site index with the action maximizing the coupled index. In this example both use the same three actions and the same terminal optimizer.

### 066 · L346

**Source**

`Consider a one-call coupled working model driven by three standard normal innovations $Z = (Z_1, Z_2, Z_3)$: two objective innovations and one shared latent feasibility-crossing innovation $Z_3$.`

Only one innovation enters the proof. Introduce the other two when needed.

**Proposed edit**

With fixed objective coordinates, one standard normal innovation $Z_3$ drives the feasibility update. Study 1 also updates two objective coordinates.

### 067 · L351

**Source**

`Note that $r_{ij}$ is a correlation of latent Gaussian crossing margins rather than a Bernoulli correlation of realized indicators $F_i, F_j$; positive loadings $a_i > 0$ induce comonotonic posterior probability shifts as functions of $Z_3$.`

Do not confuse the working transition and worst-case dependence at the terminal decision.

**Proposed edit**

Here $r_{ij}$ is a latent Gaussian correlation. The transition determines the updated marginals. We then evaluate the report against all joint feasibility laws with those marginals.

### 068 · L360 · After (4.10)

**Source**

`A single-site frozen-archive lookahead index evaluates action $(j, b)$ by setting $a_i = 0$ for all $i \in \Acal \setminus \{j\}$ while reoptimizing the portfolio exactly with respect to design $j$'s own update; the coupled reference reoptimizes the portfolio under \eqref{eq:coupled_rank_update} for all designs jointly.`

Define a gain before invoking it. State what is reoptimized and how an opening differs from a repeat.

**Proposed edit**

For score $R$ and state $s$, let $V_R(s)$ be the best eligible-report value. Define $g_R(j,b)=\{\mathbb E[V_R(s_{jb}^\prime)]-V_R(s)\}/b$. An opening adds $j$ to the evaluated set. A repeat updates its existing entry. The local index holds the remaining sites fixed. Both indices reoptimize the report after the observation.

### 069 · L364 · Proposition 2

**Source**

`Fix $\beta = 0.25$ ($c = 0.75$) and deterministic normalized objectives $f_A = (0.4, 0.6)$ (paid archive $\Acal = \{A\}$), $f_B = (0.6, 0.4)$ (unobserved opening), and $f_D = (0.2, 0.7)$ (unobserved opening), so that $|R_A| = |R_B| = |R_D| = \eta = 0.24$ and $|R_A \cap R_B| = I = 0.16$.`

Make the action menu exhaustive so that (4.14) is regret relative to the best admissible action.

**Proposed edit**

At $\beta=1/4$, the only actions are to repeat $A=(0.4,0.6)$, open $B=(0.6,0.4)$, or open $D=(0.2,0.7)$, each at unit cost. Only $A$ has been evaluated, and it is ineligible. Each rectangle has area 0.24. The overlap between $A$ and $B$ has area 0.16.

### 070 · L375 · Proposition 2(i)

**Source**

`\item The baseline portfolio is empty ($L_2^* = 0$), repeating $A$ or opening $B$ under single-site freezing earns $G_B^{\mathrm{local}}(r) = \eta K(p_B, r, c)/\beta = O(r)$, and opening $D$ earns $G_D(r) = \eta \sqrt{r} + O(r)$, so every exact single-site policy chooses $D$.`

State both local gains explicitly and confine the result to maximizers of this index.

**Proposed edit**

Initially the optimal report is empty. The local gains are $G_A^{\rm local}=G_B^{\rm local}=\eta K(p_B,r,c)/\beta=O(r)$ and $G_D=\eta\sqrt r+O(r)$. Every maximizer of this index selects $D$ for small $r>0$.

### 071 · L392

**Source**

`Proposition~\ref{prop:coupled_impossibility} has zero quadrature error, zero pruning error, and deterministic objectives, proving that neither more accurate local integration nor broader local insertion menus can rescue single-site acquisition under $L_2$.`

State the limitation in terms of what the example holds constant.

**Proposed edit**

All three actions are available and their local gains are evaluated exactly. The ranking error arises because opening $B$ can make $A$ eligible as well.

### 072 · L408

**Source**

`Corollary~\ref{cor:vanishing_corr} is a nonuniform counterexample along archives approaching the eligibility surface: it does not imply that tiny correlations cause large losses at fixed margins bounded away from $c$, but it proves that any rigorous correlation screen must account jointly for loading magnitude and distance to the eligibility threshold.`

A counterexample rules out a uniform cutoff. It does not characterize every possible safe screen.

**Proposed edit**

Here both priors approach the cutoff as the correlation falls. A rule that discards all correlations below a fixed positive constant has no uniform relative-loss guarantee for this class.

### 073 · L410 · Transition to §5

**Source**

`Nevertheless, two distinct coupled-learning effects remain even under $\Ucov$: if two competing designs $i$ and $j$ have prior objective gap $\delta$ and respective loadings $\ell_i$ and $\ell_j$ on a shared standard normal objective innovation $Z$, common-mode motion cancels part of their relative switching variation ($\delta + (\ell_j - \ell_i) Z$ instead of $\delta + \ell_j Z$); and pure spatial sensing can make an unpromising candidate valuable solely because it informs nearby paid designs.`

Common movements can increase or decrease the switching variation depending on signs and magnitudes.

**Proposed edit**

With objective loadings $\ell_i,\ell_j$, the standard deviation of the gap is $|\ell_j-\ell_i|$ under a common innovation and $|\ell_j|$ if $i$ is frozen. Sampling can also matter solely through its effect on other sites.

### 074 · L410 · Transition to §5

**Source**

`Section~\ref{sec:remedy} first resolves the objective pathology completely and then provides exact all-deletions solvers capable of quantifying both effects.`

The deletion oracle values a report given a state. It cannot supply the posterior transition or integrate over it.

**Proposed edit**

Section 5 gives the terminal optimization used at each posterior realization. To compare sampling actions we must also specify how sampling changes the archive and integrate over those changes.

## 5 · Characterization and optimization


### 075 · L422

**Source**

`Having traced redundancy arbitrage and discontinuous VoI to the reimbursement term $\lambda B_{\ge 2}(S)$, we now turn to the constructive theory. First, we prove that single-charge coverage utility $\Ucov$ is not merely one convenient fix, but the unique risk utility within a natural nonincreasing family whose sharp worst-case optimum is continuous in marginal feasibility probabilities—restoring Lipschitz continuity and nonnegative expected martingale VoI on fixed archives.`

Make explicit the change from fixed-report values to the value after admissibility is recomputed.

**Proposed edit**

Every fixed-report lower expectation in the following class is continuous. We ask which charges preserve continuity when the archive is screened again after each probability update.

### 076 · L448 · Theorem 1(i)

**Source**

`Specifically, if $k \ge 2$ is the smallest multiplicity with $\gamma_k < \lambda$, then on any strict antichain of $k$ designs with positive joint overlap $I > 0$, setting $k - 1$ designs to $p_* \in (c, 1)$ and raising the $k$-th probability across $c$ creates an upward discontinuity of $(\lambda - \gamma_k)(1 - p_*) I > 0$ and a corresponding negative weak-signal limit.`

Specify that the construction takes exactly these sites. Other archive members could mask a jump.

**Proposed edit**

Take an archive consisting of exactly $k$ mutually incomparable designs with common area $I>0$. Set the first $k-1$ probabilities to $p_*\in(c,1)$. When $p_k$ reaches $c$, the optimum increases by $(\lambda-\gamma_k)(1-p_*)I$.

### 077 · L449 · Theorem 1(ii)

**Source**

`\item \emph{Redundancy invariance and exact three-dimensional lifting.} Under $\Ucov$, adding a comonotonic duplicate of any existing design leaves both realized utility $\Ucov(S)$ and sharp value $W(S; p)$ unchanged.`

Duplicates cannot coexist in an admissible strict report. This identity concerns the score on a general set.

**Proposed edit**

As a property of the utility on arbitrary collections, adding a copy with the same rectangle and identical feasibility outcome leaves $U_{\rm cov}$ and $W$ unchanged.

### 078 · L454 · Theorem 1(iii)

**Source**

`\item \emph{Convexity, Lipschitz continuity, and nonnegative martingale VoI.} Hold the archive $\Acal$ and in-box objective rectangles $(R_i)_{i \in \Acal}$ fixed, and let $\mathcal{F}$ be any downward-closed family of geometric reports containing $\emptyset$ (in particular, all strict $(x, y)$-antichains in $\Acal$).`

Use a separate notation for the general family so that (5.3) retains its meaning.

**Proposed edit**

Fix the rectangles and a downward-closed family $\mathcal F$ containing the empty report. Let $W^*_{\mathcal F}(p)$ denote the maximum over eligible members of this family.

### 079 · L467

**Source**

`Part~(i) eliminates any perception that single-charge coverage is an arbitrary patch: every strict multiplicity discount—even at triple or higher overlap—breaks continuity at the eligibility boundary and recreates negative weak-signal VoI.`

Remove defensive appeal to the reader’s perceptions and make the existential quantifier explicit.

**Proposed edit**

For every first discount, including one that starts only at triple coverage, part (i) constructs an archive on which the optimized score jumps.

### 080 · L467

**Source**

`Thus, the two-dimensional strict-antichain constraint reflects a real operational reporting restriction—presenting trade-offs in the two performance measures while treating reliability as a qualification and valuation weight—and cannot be derived from ordinary three-dimensional Pareto dominance.`

A modeling restriction should have a stated decision maker.

**Proposed edit**

The catalog is organized by the two performance measures. Reliability changes the value of a design but does not give it a separate place on the displayed frontier.

### 081 · L472

**Source**

`Both sequential report-replacement VoI and exact causal attribution require not only the unrestricted optimal portfolio $S^*$ of value $V$, but also the exact reoptimized value $d_u$ attained when each design $u \in \Acal$ is deleted from the archive.`

The full-menu batch calculation needs values only. Deletion values answer an additional sensitivity question.

**Proposed edit**

Given an optimal value $V$, let $d_u$ be the best value attainable when design $u$ is unavailable. These quantities measure the cost of losing individual designs and permit rapid comparisons under pair exclusions.

### 082 · L472

**Source**

`We now derive two exact all-deletions dynamic programs that compute $V$ and all $m$ deletion values $(d_1, \dots, d_m)$ in a single pass: an $O(m^3)$-time inside-outside interval algorithm for sharp all-cover coverage $W$, and an $O(m^2 \log m)$-time monotone-CHT algorithm for the conservative two-witness score $L_2$.`

Include the archive scan if all original indices are returned.

**Proposed edit**

After an $O(n)$ scan, the two algorithms require $O(m^3)$ and $O(m^2\log(m+1))$ time on the eligible sites, respectively. Both use $O(m^2)$ working storage plus the output array.

### 083 · L484 · (5.8)

**Source**

`The geometric intuition behind \eqref{eq:inside_dp} is crisp: in any strict antichain $S$ inside the open box $(a, b)$, selecting a maximum-weight pivot $k \in S$ partitions every target point covered by $S$ inside $(x_a, x_b) \times (y_b, y_a)$ into three disjoint regions—the pivot's own rectangle $[x_k, x_b] \times [y_k, y_a]$ where $q_k = \max_{i \in S} q_i$ achieves the exact maximum covering density everywhere, a left subproblem restricted to sites $i \prec k$ on $x < x_k$, and a lower subproblem restricted to sites $k \prec i$ on $y < y_k$. Because no site in the left subproblem can cover $y < y_k$ and no site in the lower subproblem can cover $x < x_k$, the two subproblems are completely independent. Conversely, for any arbitrary pivot $k$ (not necessarily highest-weight), charging $q_k$ on $[x_k, x_b] \times [y_k, y_a]$ cannot exceed the true maximum density, so maximizing over all pivots $k$ recovers the exact sharp optimum $W^*(p) = D(0, m+1)$.`

The proof needs the two directions of the pivot bound more than an adjective about intuition.

**Proposed edit**

Assign the pivot rectangle to $k$. Any such assignment can only understate its true coverage density, and a highest-density pivot attains equality. Outside this rectangle, sites to the left and sites below solve disjoint subproblems.

### 084 · L495 · (5.11)

**Source**

`Every valid pivot tree over $\{1, \dots, m\} \setminus \{u\}$ omits sorted site $u$ if and only if some empty leaf interval $(a, b)$ of that tree straddles $u$ in sorted index order ($a < u < b$).`

The tree is already defined to omit the site in the premise. State the leaf invariant for arbitrary valid trees.

**Proposed edit**

A valid pivot tree omits $u$ exactly when one of its empty leaves $(a,b)$ satisfies $a<u<b$. Such a leaf is unique because the leaves fill the gaps between consecutive selected indices and the two sentinels.

### 085 · L513 · Theorem 2(iii)

**Source**

`More generally, for any prespecified substitute group $G \subseteq \Acal$, forbidding design $i$ simultaneously with any member of $G$ has exact optimal value $V_{\neg(i \land G)} = \max\bigl(d_i, V(\Acal \setminus G)\bigr)$.`

Distinguish an optimized restricted value from a score evaluated on the remaining archive.

**Proposed edit**

Write $d_G=\max\{V(S):S\in\mathcal R,\ S\cap G=\varnothing\}$. If selecting $i$ precludes every member of $G$, the restricted optimum is $\max(d_i,d_G)$.

### 086 · L517

**Source**

`This exact pair-forbidding identity drives our causal attribution analysis in Section~\ref{sec:exp_mg}.`

Specify the actual operation and the limit of attribution.

**Proposed edit**

In Study 1 we use this identity to measure the loss from making a particular pair unavailable at each simulated posterior state.

### 087 · L520 · Algorithm 1

**Source**

`\caption{Exact Inside-Outside All-Deletions Dynamic Program for Sharp Coverage $W$}`

Use the algorithm caption to identify its output and distinguish it from the auxiliary $L_2$ routine.

**Proposed edit**

Optimal coverage report and all single-design deletion values for $W$.

## 6.1 · Experimental design


### 088 · L562

**Source**

`This section tests the structural mechanisms of Sections~\ref{sec:pathology} and~\ref{sec:remedy} strictly offline on frozen simulation archives generated prior to this study, without executing new closed-loop optimization runs or accessing held-out confirmation seeds. We organize the empirical investigation around three questions: whether changing the payment or pair-availability rule reverses a real sequential acquisition decision on a full candidate menu (Section~\ref{sec:exp_mg}), how frequently multiply covered failures occur and distort benchmark rankings across saved portfolios from published-method adaptations (Section~\ref{sec:exp_dual}), and how exact portfolio selectors compare on identical paid archives alongside exact solver scaling (Section~\ref{sec:exp_selectors}). We begin by summarizing the experimental design, evidence sources, and data coverage in Section~\ref{sec:exp_design}, and close by examining operational scope and limitations in Section~\ref{sec:exp_scope}.`

The opening repeats the introduction and implies every intervention produced a full-menu ranking.

**Proposed edit**

We compare two actions under four changes to valuation or admissibility, then rank all actions under two revised scores. The remaining studies examine saved reports and fixed-archive selection.

### 089 · L567

**Source**

`Motivated by time-varying hospital provider staffing models \citep{GreenSoares2006,GreenKolesarWhitt2007}, the first operational simulator, ED-Staff-24, simulates twenty-four-hour emergency department staffing under time-varying arrivals, trading off staffing cost against mean patient waiting time subject to an overcrowding probability constraint. The second operational simulator, Microgrid-BESS-24, models twenty-four-hour battery energy storage dispatch under stochastic renewable generation and load, trading off operating cost against emissions subject to a loss-of-load probability constraint.`

Replace proxy descriptions with the actual chance events in the simulator and their reference vectors.

**Proposed edit**

ED-Staff-24 minimizes staffing cost and mean waiting time subject to a 5% limit on the probability that the daily 90th percentile of waiting time exceeds 45 minutes. Microgrid-BESS-24 minimizes operating cost and emissions subject to a 5% limit on the probability that peak daily feeder import exceeds 3.65 MW. The reference vectors are $(1.55,1.50)$ and $(1.30,1.15)$, respectively.

### 090 · L569

**Source**

`Across the three saved-report repositories, $2{,}899$ of $8{,}020$ planned records contain saved recommended design sets ($2{,}899 + 5{,}120 + 1 = 8{,}020$): $1{,}440$ operational production runs across $20$ paired seeds (comprising $720$ runs for the six planned methods—Stochastic Heteroscedastic Knowledge Gradient (SHetKG) and local discrete chance-constrained adaptations of BoTorch-qLogNEHVI, constrained multiobjective SAASBO (SAASBO-cMOO), constrained MORBO (MORBO-c), heteroscedastic Gaussian-process constrained ParEGO (hetGP-cParEGO), and stochastic-kriging multiobjective optimal computing budget allocation (SK-MOO-MOCBA)—plus $720$ internal ablation runs across $33$ distinct repository method/variant labels overall), $1{,}129$ five-seed development runs spanning both operational simulators and five synthetic benchmarks (with one emergency-department ablation run absent at budget $N = 800$), and $330$ five-seed mechanism runs spanning three of those synthetic benchmarks. The remaining $5{,}120$ synthetic production records (spanning all ten synthetic benchmarks) omitted recommendation coordinate vectors and are therefore excluded from report-level rescoring; synthetic dual-utility checks derive from the $1{,}129$ development and $330$ mechanism reports.`

Separate the inventory from the analytic sample and remove internal repository language. Move method names to the design table.

**Proposed edit**

Of 8,020 planned records, 2,899 contained reports we could rescore. These comprised 1,440 operational production reports, 1,129 development reports, and 330 mechanism reports. The 5,120 synthetic production records lacked design coordinates, and one development run was missing. The mechanism sample contained 110 reports each from ED-Staff-24, Microgrid-BESS-24, and Het-RZDT2. The 33 method and variant labels refer to the pooled sample.

### 091 · L573 · Table 2

**Source**

`\caption{Design, estimands, sampling units, and archived evidence sources for the three offline empirical studies.}`

Identify the distinct units of comparison in the caption.

**Proposed edit**

Three offline comparisons. Study 1 varies the reporting rule at one decision, Study 2 rescores saved reports, and Study 3 applies alternative selectors to the same evaluated designs.

### 092 · L581 · Table 2, study 1

**Source**

`$16$ independent scrambled Sobol draws ($512$ nested in $1{,}024$); $8/8$ split for full-menu contrasts`

Table 2 confuses scrambled sequences with individual draws.

**Proposed edit**

16 independent Sobol scrambles with 1,024 points each. The first 512 points form the nested estimate. For the menu comparison, 8 scrambles select an action and 8 evaluate the prespecified contrast.

### 093 · L588 · (6.1)

**Source**

`As a supporting predictive input to the frozen surrogate states used in Studies~1 and~3, feasibility crossing probabilities were generated by a prequential two-expert aggregation combining a standard Gaussian crossing model ($G$) and a one-dimensional tilted tail-compression model ($T$) with equal prior weights.`

The prequential log likelihood scores prediction of an individual exceedance. Feasibility is an event about the exceedance probability.

**Proposed edit**

After initialization, two models predict $E_t=\mathbf1\{G_t>\tau\}$ before each call. Their cumulative predictive likelihoods determine the weights used to combine the two estimates of $\Pr(\theta_i\le\alpha\mid\mathcal H)$.

### 094 · L593

**Source**

`We treat \eqref{eq:prequential_bound} strictly as a controlled predictive input; three observed streams establish neither uniform probability calibration among selected designs nor end-to-end terminal superiority.`

A log-loss comparison and a mixture regret bound are distinct from evidence of probability calibration. Move the calculation to EC D.1.

**Proposed edit**

The tilted predictor had lower cumulative log loss on each trajectory (EC Table D.1). Calibration near the reporting cutoff remains unmeasured.

## 6.2 · Study 1


### 095 · L598

**Source**

`To test whether redundancy arbitrage actually reverses an operational acquisition decision rather than remaining a theoretical corner case, we examine the frozen Microgrid-BESS-24 surrogate state at $25\%$ of the post-initialization budget ($n_{\mathrm{eval}} = 227$ calls: $36$ initial evaluations plus $191$ adaptive calls at $N = 800$, $n = 212$ paid sites, $m = 25$ eligible sites, $5{,}337$ candidate site-batch actions).`

Describe how actions arise and distinguish the priced horizon from delivery. The 191 calls include scheduled random evaluations.

**Proposed edit**

At call 227, the microgrid archive contained 212 distinct evaluated sites, of which 25 were eligible. The menu combined these sites and 1,567 proposed new sites with horizons of one, two, and four calls. The policy priced each horizon but executed one call before replanning.

### 096 · L598

**Source**

`We selected this state purposefully because in a prior five-checkpoint coupled-posterior microgrid diagnostic ledger (distinct from the fresh attribution and coverage sweeps below), this single state accounted for $89.87\%$ of the five-state legacy reference loss ($10.20\%$ pooled five-state legacy regret; $50.79\%$ single-state legacy loss, with site $226, b = 1$ at legacy rank~$1$).`

Replace “ledger” and unexplained state selection with a direct selection statement. Retain the definition of the prior loss in Methods.

**Proposed edit**

We selected this checkpoint because it accounted for 89.87% of the aggregate loss in an earlier comparison of five microgrid checkpoints. We used fresh scrambles for the comparisons below.

### 097 · L598

**Source**

`Holding the paid archive, candidate menu, and coupled Gaussian innovation law \eqref{eq:coupled_rank_update} completely fixed, we vary only the rule for admitting or pricing portfolios, evaluating $16$ fresh independent scrambled Sobol replicates at $512$ and nested $1{,}024$ draws per scramble ($16{,}384$ quasi-Monte Carlo (QMC) draws per action).`

Equation (4.8) covers only feasibility. The experiment also changes the two objective coordinates. Give the covariance formula in Methods.

**Proposed edit**

For each action we use three common standard normal innovations, two for the objectives and one for (4.8). We apply each scoring rule to the same simulated states. Each of 16 independent Sobol scrambles supplies 1,024 points, with the first 512 used for a nested comparison.

### 098 · L600

**Source**

`Table~\ref{tab:mg_intervention} and Figure~\ref{fig:mg_intervention}(a) report four progressively sharper causal interventions on this named contrast.`

These answer different questions and have no inherent order of causal strength.

**Proposed edit**

Table 3 separates a change in which designs can be recommended together from changes in the price and the optimization of overlap.

### 099 · L604 · Table 3

**Source**

`\caption{Microgrid-BESS-24 ($n_{\mathrm{eval}} = 227$ calls, $16$ fresh independent Sobol scrambles $\times$ $1{,}024$ draws) causal attribution of the acquisition contrast $\Delta = g(226, 1) - g(1755, 2)$ in normalized area per call ($\times 10^{-6}$). Positive removed fractions above $100\%$ denote ranking reversal.}`

The table compares a pair of actions. The percentages are normalized changes, not shares in an additive causal decomposition.

**Proposed edit**

Estimated gain per call and contrast $\Delta=g(226,1)-g(1755,2)$ in units of $10^{-6}$ at the selected microgrid checkpoint. The last column reports $100(1-\Delta/\Delta_{\rm old})$ and its nominal one-sided 95% Fieller lower bound across 16 independent scrambles.

### 100 · L627 · Table 3, row 2

**Source**

`The sharpest causal evidence appears in the second row of Table~\ref{tab:mg_intervention}, where the legacy $L_2$ utility itself is left completely untouched.`

An exclusion removes every source of joint value, including legitimate coverage.

**Proposed edit**

Row 2 measures the value of allowing sites 226 and 211 to appear together while keeping the exclusive score fixed.

### 101 · L627 · Table 3, row 2

**Source**

`Because site $226$ is an unobserved opening absent from both the pre-state archive and the archive resulting from opening site $1755$, the pair-prohibited contrast is identically $\Delta_{\mathrm{forbid}} = \Delta_{\mathrm{old}} - P_{226, 211}$. Removing just this single overlapping pair slashes site $226$'s legacy gain by $53.61\%$ (Fieller 95\% lower confidence bound (LCB) $53.53\%$), removes $105.77\%$ of the legacy gap (LCB $105.51\%$), and reverses the ranking to $\Delta_{\mathrm{forbid}} = -21.84 \times 10^{-6}$ with a nominal one-sided 95\% upper confidence bound (UCB) of $-20.90 \times 10^{-6} < 0$.`

Distinguish a per-draw loss of portfolio value from an acquisition contrast. This identity uses the one-call denominator of the affected action.

**Proposed edit**

Only $(226,1)$ can produce a report containing both sites. Its gain per call therefore falls by $\mathbb{E}[P_{226,211}(Z)]$, estimated by the common-draw average. The estimated contrast changes from $+378.28$ to $-21.84$ in units of $10^{-6}$.

### 102 · L627 · Table 3, row 2

**Source**

`Extending the prohibition to forbid site $226$ jointly with either neighbor in $\{210, 211\}$ yields an identical decrement on these vectors (maximum discrepancy $1.08 \times 10^{-19}$), though this equality is specific to these draws rather than a universal archive identity.`

“On these vectors” is a data-processing description. Equality at the scramble level need not hold point by point.

**Proposed edit**

Forbidding joint selection of 226 with either 210 or 211 gave the same estimated decrement to numerical precision in these scrambles.

### 103 · L629 · Table 3, rows 3–5

**Source**

`Neutralizing the overlap reimbursement directly reinforces the reversal. Repricing the locked legacy optimal reports with neutral two-witness densities shifts the contrast to $-59.84 \times 10^{-6}$ ($115.82\%$ of $\Delta_{\mathrm{old}}$ removed, Fieller LCB $115.32\%$).`

Introduce the absent formula and both locked evaluations. “Locked” does not mean that a pre-signal report is carried into every future state.

**Proposed edit**

Define $L_2^0$ by replacing $\max(p_i,p_j)$ in the overlap term of (3.12) with $\max(q_i,q_j)$. In each state, including the initial state, we evaluate the report selected by $L_2$ using $L_2^0$. This changes the contrast to $-59.84\times10^{-6}$.

### 104 · L629 · Table 3, rows 3–5

**Source**

`The close agreement between neutral $L_2$ and sharp $W$ confirms that eliminating the overlap reimbursement drives almost the entire reversal, while multi-cover ($k \ge 3$) refinements play a minor secondary role at this state.`

The residual measures a net difference between two gains. It cannot establish the frequency or gross importance of triple coverage.

**Proposed edit**

Along this sequence of comparisons, repricing changes the contrast by $-438.12\times10^{-6}$. Reoptimization changes it by another $-4.75\times10^{-6}$, and accounting for every covering design changes it by $-0.062\times10^{-6}$.

### 105 · L634 · Figure 3

**Source**

`\caption{Offline causal intervention on the Microgrid-BESS-24 state ($n_{\mathrm{eval}} = 227$ calls, $16$ scrambles $\times$ $1{,}024$ draws). (a) Named action contrast $\Delta = g(226, 1) - g(1755, 2)$ ($\times 10^{-6}$) across legacy valuation, unchanged-utility pair prohibition, locked neutral repricing, reoptimized neutral $L_2$, and sharp $W$ (error bars denote nominal $95\%$ intervals across scrambles). (b) Full-menu rank restoration across all $5{,}337$ actions under sharp $W$: the previously chosen action $5266$ (site $1755, b = 2$) attains rank~$1$, single-site choice $5265$ (site $1755, b = 1$) ranks $14$, and the prior legacy winner $678$ (site $226, b = 1$) drops to rank~$97$.}`

The figure treats the previously chosen action as a reference truth. Use site and batch consistently and remove software identifiers.

**Proposed edit**

(a) Estimated gain difference between $(226,1)$ and $(1755,2)$ under each reporting rule, with nominal 95% intervals over scrambles. (b) Among 5,337 actions ranked by estimated coupled $W$ gain, $(1755,2)$ ranks first, $(1755,1)$ fourteenth, and $(226,1)$ ninety-seventh.

### 106 · L638

**Source**

`To verify that neutralizing redundancy arbitrage does not merely shift the optimum to another spurious action elsewhere in the menu, we remaximized both sharp $W$ and neutral $L_2$ across all $5{,}337$ candidate actions at full resolution ($16$ scrambles split $8/8$ for selection and held-out inference $\times$ $1{,}024$ draws, totaling $87.4$ million exact coupled DP solves per objective).`

“Spurious” assumes a correct winner. Clarify what was evaluated across the whole menu.

**Proposed edit**

For $L_2^0$ and $W$ we estimated the coupled gain of each of 5,337 actions using 16 scrambles of 1,024 points each. Eight scrambles chose the comparison actions and eight evaluated their differences.

### 107 · L638

**Source**

`As Figure~\ref{fig:mg_intervention}(b) shows, under both sharp $W$ and neutral $L_2$ the top twenty actions share the exact same ranking: the prior legacy winner (action $678$, site $226, b = 1$) plunges from rank~$1$ to rank~$97$ of $5{,}337$ (with $b = 2$ at site $226$ ranking $61$), while action $5266$ (site $1755, b = 2$)—the previously chosen action—regains rank~$1$ of $5{,}337$ in both the full $16$-scramble average and the independent $8$-scramble selection split.`

The earlier legacy winner and the archived policy choice came from distinct calculations.

**Proposed edit**

The two revised scores gave the same estimated top 20. The earlier coupled $L_2$ leader, $(226,1)$, ranked 97th under both. The archived choice, $(1755,2)$, ranked first in the selection half and over all 16 scrambles.

### 108 · L638

**Source**

`Because action $5266$ is simultaneously the selection-half challenger and the previously chosen action, all eight held-out loss differences against that action are identically zero ($0.00\%$ held-out relative loss, stable between $512$ and $1{,}024$ draws). Two statistical qualifications apply: the runner-up (action $5284$, site $1761, b = 2$) trails by $7.97 \times 10^{-7}$ ($0.187\%$ of the estimated best gain under sharp $W$; $7.89 \times 10^{-7}$, or $0.185\%$, under neutral $L_2$), and a zero held-out contrast provides no simultaneous certificate that the exact integrated expectation is greatest at action $5266$.`

Identical actions imply identical losses by construction. The informative comparison is against the runner-up.

**Proposed edit**

The selection half and the full sample both ranked $(1755,2)$ first. This was also the archived action, so comparing the two on the evaluation half yields zero by construction. The estimated gap to $(1761,2)$ under $W$ was 0.187% of the leading gain, leaving the ordering of the integrated gains unresolved.

### 109 · L640

**Source**

`Finally, evaluating the independent single-site frozen-archive experiment across all $5{,}337$ actions isolates the genuine non-arbitrage coupled-learning effect under clean coverage valuation.`

“Clean” and “genuine” substitute a value judgment for the decision actually changed.

**Proposed edit**

The two calculations use the same draws. Holding all other objective coordinates and feasibility probabilities fixed changes the preferred horizon from two calls to one at site 1755. The archived policy executes one call in either case.

### 110 · L640

**Source**

`Freezing competing paid sites selects action $5265$—the exact same design site $1755$ but with batch size $b = 1$ (rank~$14$ under coupled $W$)—which incurs a held-out coupled relative loss of $2.45\%$ under sharp $W$ (Fieller 95\% LCB $2.38\%$, stable across $512 \to 1{,}024$; $2.44\%$ / LCB $2.37\%$ under neutral $L_2$).`

Report both estimates. The implementation checks a different signed contrast when evaluating stability.

**Proposed edit**

On the evaluation half, the estimated loss from using the one-call horizon at site 1755 was 2.36% at 512 points and 2.45% at 1,024 points under $W$. The corresponding one-sided 95% lower bounds were 2.15% and 2.38%.

## 6.3 · Study 2


### 111 · L645

**Source**

`Across all $2{,}899$ saved reports in the production, development, and mechanism repositories, we evaluate $\Uexcl(S)$, $\Ucov(S)$, and $\lambda B_{\ge 2}(S)$ using normalized objective coordinates and the saved out-of-sample (OOS) exceedance estimates ($\alpha = 0.05$) for operational cases or analytic ground truth for synthetic cases.`

Define what is observed, including the evaluation geometry and the threshold. Describe the distinct microgrid scenario sets.

**Proposed edit**

For operational reports we use stored out-of-sample objective means and set $\widehat F_i=\mathbf1\{\widehat\theta_i\le0.05\}$. The microgrid evaluator samples a separate set of 183 historical days. For synthetic reports we use analytic objectives and feasibility.

### 112 · L645

**Source**

`No solver was rerun, operational outcomes were never resimulated, and every single one of the $1{,}459$ records storing a historical $\Uexcl$ value in the development and mechanism datasets matched our pathwise decomposition within $6.67 \times 10^{-15}$ (maximum discrepancy $0.0$ on cluster verification).`

The tolerance and cluster aside read like a build report. Separate a numerical check from the scientific evidence.

**Proposed edit**

For the 1,459 development and mechanism records with a stored exclusive score, recomputation agreed to within $6.67\times10^{-15}$.

### 113 · L647

**Source**

`Multiply covered failures are widespread rather than rare edge cases.`

State the observed frequency directly.

**Proposed edit**

Delete this sentence and lead with 289 of 720 reports.

### 114 · L647

**Source**

`Across all $2{,}899$ archived reports including ablations and synthetic development benchmarks, $875$ reports ($30.2\%$) exhibit positive shared failed area.`

Apply the same numerical threshold to both denominators.

**Proposed edit**

Across all cohorts, 875 of 2,899 reports (30.2%) had $B_{\ge2}>10^{-12}$.

### 115 · L651 · Table 4

**Source**

`\caption{Dual-utility evaluation of identical saved production portfolios ($n = 20$ paired seeds, $\beta = 0.25$) across all six planned methods on ED-Staff-24 ($N \in \{300, 500, 800\}$) and Microgrid-BESS-24 ($N = 800$). Complete $72$-cell operational production and $30$-contrast tables appear in EC Appendix~\ref{ec:sec:tables}.}`

Table 4 omits the meaning of parentheses, the weighting unit, and the limited coverage of Panel B. Define CVR and its denominator in a table note.

**Proposed edit**

Mean utilities over 20 paired seeds for six methods. Panel A includes all three staffing budgets. Panel B shows the microgrid at 800 calls. The shared-failure column reports the mean penalty difference with its maximum in parentheses. EC Table D.5 gives all budgets and variants. CVR averages the fraction of reported designs classified as infeasible, assigning a value of one to an empty report.

### 116 · L696

**Source**

`On ED-Staff-24, the adapted BoTorch-qLogNEHVI policy (constraint violation rate (CVR) $54.2\%$--$66.2\%$) achieves positive legacy mean utility $\Uexcl$ at all three budgets ($+0.0075$, $+0.1348$, and $+0.1398$ at $N = 300, 500, 800$), yet $50\%$--$60\%$ of its reports contain multiply covered failures carrying mean redundancy reimbursement $+0.1385$ to $+0.1991$ (single-run maximum $+0.8658$).`

The reported penalty is an unconditional mean across reports. The grammar suggests it is conditional on positive area.

**Proposed edit**

For adapted qLogNEHVI on ED-Staff-24, 50% to 60% of reports contained shared failures. The mean penalty difference across all 20 reports per budget ranged from 0.1385 to 0.1991.

### 117 · L696

**Source**

`At $N = 300$, SAASBO-cMOO drops from $\Uexcl = +0.1409$ to $\Ucov = +0.0010$ ($99.3\%$ of its legacy mean score attributable to $\lambda B_{\ge 2}$, maximum $+0.8894$), and hetGP-cParEGO at $N = 800$ drops from $+0.1850$ to $+0.0858$ ($53.6\%$ bonus across $65\%$ of runs).`

Avoid describing ratios of sample means as percentages of runs.

**Proposed edit**

At 300 calls the SAASBO-cMOO mean fell from 0.1409 to 0.0010. At 800 calls the hetGP-cParEGO mean fell from 0.1850 to 0.0858. Thirteen of its 20 reports contained shared failures.

### 118 · L696

**Source**

`Crucially, the distortion affects every method symmetrically rather than favoring any single solver: on Microgrid-BESS-24 at $N = 500$ and $N = 800$, SHetKG itself crosses from positive legacy utility ($+0.00048$ and $+0.00129$) to negative coverage utility ($-0.00201$ and $-0.00335$) due to shared failures in $20\%$ of runs. Because operational feasibility labels are based on rounded saved OOS estimates rather than noiseless truth, these counts are descriptive of fixed archived reports and carry no inference of algorithmic intent to exploit the scoring rule.`

The formula applies uniformly, but its numerical effects vary sharply by method. Keep the qualification about estimated labels.

**Proposed edit**

The size of the reduction varies across methods. On Microgrid-BESS-24, SHetKG also changes sign at 500 and 800 calls, with shared failures in 20% of reports at both budgets. These classifications use rounded out-of-sample estimates.

### 119 · L701 · Figure 4

**Source**

`\caption{Empirical prevalence and magnitude of redundancy reimbursement $\lambda B_{\ge 2}$ across $720$ archived production reports ($n = 20$ paired seeds per cell, six planned methods, $\beta = 0.25$). (a) Paired mean shift from legacy $\Uexcl$ (open markers) to single-charge $\Ucov$ (filled markers) on ED-Staff-24 across $N \in \{300, 500, 800\}$, illustrating zero crossings for BoTorch-qLogNEHVI at all three budgets. (b) Pooled proportion of reports with $B_{\ge 2} > 10^{-12}$ on ED-Staff-24 ($39.2\%$) and Microgrid-BESS-24 ($41.1\%$; overall mean $40.1\%$, dashed line).}`

Keep the operational sample explicit and name the two scores rather than assigning the first one historical precedence.

**Proposed edit**

(a) Mean exclusive (open) and single-charge (filled) scores for the same staffing portfolios. (b) Reports with $B_{\ge 2}>10^{-12}$ among the six primary methods, by simulator. The dashed line marks the pooled proportion, 289/720.

### 120 · L705 · (6.2)

**Source**

`For a fixed sample of reports with normalized mean feasible hypervolume $h = \overline{H}_+$, mean singly covered failed area $e = \overline{B}_1$, and mean multiply covered failed area $b = \overline{B}_{\ge 2}$, the sample means $\overline{U}_{\mathrm{excl}}$ and $\overline{U}_{\mathrm{cov}}$ have opposite signs if and only if`

The displayed left endpoint is undefined when the only covered targets have multiple failures.

**Proposed edit**

Hold the reports and evaluation labels fixed. Let $h,e,b$ be the sample means of $H_+,B_1,B_{\ge2}$. If $h=0$, neither mean score is positive. For $h>0$, the two means have opposite signs precisely when

### 121 · L710

**Source**

`While the zero crossings are price-sensitive, the underlying gap $\overline{U}_{\mathrm{excl}} - \overline{U}_{\mathrm{cov}} = \lambda \overline{B}_{\ge 2}$ scales strictly linearly with $\lambda = (1 - \beta)/\beta$ for all $\beta \in (0, 1)$.`

State the fixed-report estimand to avoid implying that the original selectors were refit at each tolerance.

**Proposed edit**

For these same reports and labels the difference in means is $\lambda b$. Changing the threshold used to select reports could also change $b$.

### 122 · L712

**Source**

`Pairing by seed and applying exact two-sided Wilcoxon signed-rank tests (under conditional sign symmetry, excluding exact zero differences and using average tied ranks) with five-comparison Holm adjustment within each dataset, problem, budget, and utility across all $115$ planned SHetKG-versus-comparator contrasts ($30$ production plus $85$ development; EC Table~\ref{ec:tab:contrasts}), $14$ contrasts reverse the sign of their sample mean difference ($4$ production contrasts, all on Microgrid-BESS-24, plus $10$ development contrasts).`

The table contains 30 operational contrasts. The sample mean determines its own sign without a signed-rank test.

**Proposed edit**

The sample mean contrast changed sign in four of 30 operational comparisons (EC Table D.3) and ten of 85 development comparisons. Separately, within each problem, budget, and score, we adjusted the five paired signed-rank tests by Holm’s procedure.

### 123 · L712

**Source**

`All $14$ mean-direction reversals are statistically nonsignificant under both utilities, and the exact same $10$ production contrasts reject at $5\%$ under $\Uexcl$ and $\Ucov$.`

A signed-rank test on each score is not a test of changes in signed mean differences.

**Proposed edit**

None of the 14 comparisons rejected the signed-rank null under either score. The two scores gave the same ten rejections in the operational sample. These are separate within-score tests.

## 6.4 · Study 3


### 124 · L717

**Source**

`Study~3 isolates the impact of the terminal portfolio selector itself by applying three rules to the exact same frozen paid archives across all $15$ snapshots ($N = 800$, five budget fractions $f \in \{0, 0.25, 0.50, 0.75, 0.95\}$ on Microgrid-BESS-24, ED-Staff-24, and Het-RZDT2), evaluating every resulting portfolio under sharp coverage $W$ and reporting portfolio size $|S|$ beside value.`

Five correlated interim observations in each of three trajectories are not fifteen terminal replications.

**Proposed edit**

We apply each reporting rule to five checkpoints along each of three seed-100 trajectories. The resulting $W$ values measure how much of the available model-based score each selector retains.

### 125 · L717

**Source**

`The reference Mean-Pareto selector filters for eligible ($p_i \ge 0.75$) mean-nondominated designs and iteratively prunes points whose exclusive hypervolume contribution falls below $10^{-4}$ while at least two points remain.`

The order of pruning can change the resulting report. The code can leave a singleton.

**Proposed edit**

Mean-Pareto screens for eligibility, keeps the nondominated sites, and removes the site with the smallest exclusive area if that area is below $10^{-4}$. It recomputes contributions after each removal and stops at a singleton or when no contribution falls below the cutoff.

### 126 · L721 · Table 5

**Source**

`\caption{Fixed-archive terminal portfolio comparison on identical frozen paid archives ($N = 800$, $\beta = 0.25$). Each selector is scored by sharp coverage $W$, alongside portfolio size $|S|$, strictly safer dominated site count ($\text{dom}_s$, sites with $p_i > \max_{d \prec_{\mathrm{dom}} i} p_d$), and exact solver wall time (ms).}`

Only one runtime column is shown. The comparison set for a safer dominated site must be nonempty.

**Proposed edit**

Nine checkpoints from three trajectories. All reports are evaluated under $W$. The count $\mathrm{dom}_s$ includes selected sites dominated by at least one eligible site and more reliable than every eligible dominator. Times refer to the $W$ solver.

### 127 · L753

**Source**

`Three structural patterns emerge cleanly. First, on Microgrid-BESS-24 at fraction $0.25$ ($m = 25$), Legacy $L_2$ selects four designs (including three dominated designs) to chase overlap reimbursement, yet its portfolio attains true sharp coverage $W = 0.001484$—strictly \emph{worse} than the Mean-Pareto baseline ($2$ designs, $W = 0.001509$). Exact Sharp $W$ selects three nondominated designs and achieves $W = 0.001531$ ($2.6\,\text{ms}$). Thus, optimizing the flawed two-witness legacy score can actively degrade true single-charge coverage even on a small paid archive.`

An optimizer has no intent. The score is conditional on estimated marginals.

**Proposed edit**

At the quarter-budget microgrid checkpoint, $L_2$ selected four designs and attained $W=0.001484$. Mean-Pareto selected two and attained $0.001509$. The three-design optimum was $0.001531$.

### 128 · L755

**Source**

`Second, on later Microgrid-BESS-24 archives, exact $W$ attains $3.74\times$ higher coverage than Mean-Pareto at fraction $0.75$ ($0.003727$ with $|S| = 8$ versus $0.000996$ with $|S| = 1$) and $2.16\times$ higher coverage at fraction $0.95$ ($0.004875$ with $|S| = 11$ versus $0.002252$ with $|S| = 2$). Careful bounding prevents misattributing this gain to dominated-design retention.`

Ratios of values should use “times as large.” Do not transfer the pruning attribution to the last snapshot.

**Proposed edit**

The optimum was 3.74 times the pruned baseline at fraction 0.75 (eight designs versus one) and 2.16 times the baseline at fraction 0.95 (eleven versus two). We can bound the value of allowing dominated designs at the first of these checkpoints.

### 129 · L755

**Source**

`At fraction $0.75$, Legacy $L_2$ selects seven designs containing zero eligible dominators, providing a feasible witness that certifies`

“Containing zero eligible dominators” reverses the quantifier needed for (6.3). Any strict report contains no internal dominator.

**Proposed edit**

At fraction 0.75, none of the seven sites selected by $L_2$ is dominated by any eligible site in the archive. The report is therefore feasible for $W_{\rm ND}$, giving the following bound.

### 130 · L758 · (6.3)

**Source**

`0 \le W^* - W_{\mathrm{ND}} \le W^* - W(S_{L_2}) = 7.01 \times 10^{-9}.`

The value is rounded upward. An exact equality to the displayed decimal is false.

**Proposed edit**

$0\le W^*-W_{\rm ND}\le W^*-W(S_{L_2})<7.01\times10^{-9}$.

### 131 · L760

**Source**

`Because \eqref{eq:nd_bound} ($7.0058 \times 10^{-9}$) represents only $0.000257\%$ of the $0.002731$ total improvement over Mean-Pareto, virtually the entire $3.74\times$ coverage gain at fraction $0.75$ comes from recovering eligible nondominated coverage omitted by Mean-Pareto rather than from adding safer dominated backups.`

Use the upper bound as an upper bound, not the exact contribution of dominated sites.

**Proposed edit**

Allowing dominated sites can account for at most 0.000257% of the increase over the pruned baseline at this checkpoint.

### 132 · L765 · Figure 5

**Source**

`\caption{Fixed-archive terminal selection and exact all-deletions solver scaling. (a) Sharp coverage $W$ across budget fractions $f \in \{0.25, 0.50, 0.75, 0.95\}$ on identical Microgrid-BESS-24 paid archives (at $f = 0.00$, all three selectors tie at $W = 0.033048$, $|S| = 2$), with portfolio sizes annotated; at $f = 0.75$, the nondominated upper bound $W^* - W_{\mathrm{ND}} \le 7.01 \times 10^{-9}$ shows that the $3.74\times$ gain reflects recovery of exclusive-area-pruned coverage. (b) Single-threaded workstation wall times (ms, single timing per geometry) for cubic $L_2$, $O(m^2 \log m)$ monotone-CHT $L_2$, and $O(m^3)$ vectorized inside-outside $W$ on dense chains and random clouds, matching Theorem~\ref{thm:all_deletions}.}`

One timing per configuration cannot confirm an asymptotic bound. Make the omitted initial observation and the denominator of the ratio legible.

**Proposed edit**

(a) Portfolio size and $W$ at four microgrid checkpoints. At initialization all selectors chose two designs and attained 0.033048. At fraction 0.75 the optimal value was 3.74 times the pruned baseline value. (b) Single-thread execution times, one observation per solver and geometry.

### 133 · L769

**Source**

`Third, Figure~\ref{fig:selector_scaling}(b) (detailed in EC Table~\ref{ec:tab:scaling}) confirms practical tractability alongside Theorem~\ref{thm:all_deletions}'s analytical complexity bounds.`

One time per configuration describes an implementation. It does not verify a complexity class.

**Proposed edit**

Figure 5(b) and EC Table D.4 report one single-thread measurement for each solver and configuration tested.

### 134 · L769

**Source**

`Using single-threaded single-repetition workstation timings on fully eligible archives ($m \in \{25, 50, 100, 200, 400, 600\}$), the $O(m^2 \log m)$ monotone-CHT all-deletions solver reduces dense-chain runtime at $m = 600$ from $458.51\,\text{ms}$ (cubic $L_2$) to $16.12\,\text{ms}$—a $28.4\times$ speedup with zero deletion discrepancy.`

The fast routine also prunes transitions and uses direct evaluation for small sets.

**Proposed edit**

At $m=600$ on the dense chain, the complete accelerated implementation took 16.12 ms and the cubic reference took 458.51 ms. The returned deletion values agreed.

## 6.5 · Scope


### 135 · L774

**Source**

`Charging every failed target once via $\Ucov$ is then both operationally faithful and mathematically unique under continuity (Theorem~\ref{thm:coverage_uniqueness}). Conversely, an exclusive-area penalty $\Uexcl$ can be defended only in specialized settings where organizational loss is incurred strictly when a failure is uniquely attributable to one design; even then, practitioners must recognize its threshold discontinuity and twin-pair incentive during sequential search.`

The model does not establish a normative claim about every organization.

**Proposed edit**

For a decision maker who values each promised target once, $U_{\rm cov}$ charges a loss when none of its alternatives works. A decision maker concerned with unique attribution may prefer $U_{\rm excl}$ and accept the associated discontinuity.

### 136 · L776

**Source**

`Four explicit boundaries govern the interpretation of our results. First, all empirical studies are strictly offline conditional analyses on frozen archives; they establish how scoring rules change conditional acquisition rankings, saved-report evaluations, and fixed-archive terminal selections, without measuring closed-loop terminal performance of deploying a new sequential policy over fresh simulator trajectories. Second, Theorem~\ref{thm:coverage_uniqueness}(iii)'s nonnegative martingale VoI holds for fixed archive geometry and a downward-closed report family; random updates to objective coordinates or misspecified non-martingale posteriors require separate analysis.`

Replace a four-part defensive checklist with the empirical and mathematical limits that affect decisions.

**Proposed edit**

These comparisons condition on the archived search paths. They leave open how a new sampling policy would perform over a full budget. The information inequality fixes objective coordinates, whereas the numerical lookahead updates them.

### 137 · L776

**Source**

`Third, our machine-checked Lean~4 proofs formally certify the finite-cell pathwise identity, jump arithmetic, finite positive-part Lipschitz and weighted Jensen inequalities at $\beta = 0.25$, and pair-exclusion and pivot inequalities (EC Appendix~\ref{ec:sec:lean}), while the continuous Gaussian limit, coupled acquisition counterexamples, and complete inside-outside induction are proved analytically, with the finite coverage DP verified exhaustively across $2{,}187$ archives.`

The detailed mapping to formal declarations is already in EC B.

**Proposed edit**

Move the formal-verification discussion to EC B. Keep the theorem assumptions here.

### 138 · L776

**Source**

`Fourth, while the floating-point decomposition is consistent across the $2{,}024$ archived reports below the $B_{\ge 2} \le 10^{-12}$ shared-failure threshold at $\beta = 0.25$, our verification routine attributes numerical reconciliation residuals to the reported bonus; at extreme prices (such as $\beta = 10^{-5}$, which produces a $-1.27 \times 10^{-11}$ bonus residual on a three-site zero-shared-failure fixture), general arbitrary-price implementations should report the directly integrated bonus alongside a separate numerical reconciliation residual.`

The extreme-price numerical fixture interrupts the substantive limitations. Transfer it to EC B, separating direct geometric area and reconciliation error.

**Proposed edit**

We count shared failures using their directly measured area. At extreme penalty prices, floating-point error can affect the reported score difference. The companion describes this numerical limitation.

## 7 · Conclusion and reproducibility


### 139 · L788

**Source**

`Evaluating and sequentially improving a risky Pareto recommendation in chance-constrained bi-objective simulation optimization exposes structural interactions between risk accounting, coupled posterior learning, and combinatorial portfolio optimization. We have shown that exclusive-area failure penalties contain an exact pathwise reimbursement on multiply covered failed regions ($\lambda B_{\ge 2}$), unifying comonotonic twin-pair redundancy arbitrage with discontinuous, negative weak-signal VoI at the eligibility cutoff. Independently of integration or pruning accuracy, freezing competing observed designs under a coupled posterior allows relative ranking regret to approach one hundred percent, even as cross-design correlation shrinks toward zero near the eligibility boundary.`

The first sentence has no operational conclusion. Avoid restating the full contents of §4.

**Proposed edit**

A failed target can go uncharged when two infeasible designs cover it. Under mandatory eligibility, even a weak signal can remove this advantage. In the two-witness example, ignoring updates to other designs can then reverse the preferred measurement.

### 140 · L790

**Source**

`On the constructive side, we proved that within nonincreasing multiplicity-dependent failure charges, single-charge coverage utility $\Ucov$ is uniquely characterized by continuity of its sharp marginal worst-case value, restoring redundancy invariance, global Lipschitz continuity, and nonnegative expected martingale VoI on fixed archives.`

Continuity distinguishes the optimized, screened value only. State the geometry condition.

**Proposed edit**

With the price of a single failure fixed, constant charges are the only nonincreasing charges that preserve continuity of the optimal eligible-report value for every finite geometry. For fixed coordinates the resulting optimum is convex in the marginal probabilities.

### 141 · L790

**Source**

`Offline validation across $2{,}899$ archived benchmark reports and a $5{,}337$-action microgrid counterfactual confirmed that multiply covered failures occur in $40.1\%$ of planned production reports, that removing a single overlapping pair under unchanged legacy pricing suffices to reverse the legacy acquisition ranking, and that sharp coverage restores the originally selected microgrid action to rank~1 across the full menu while solving real operational archives in milliseconds.`

The conclusion repeats the abstract and conflates the two-action comparison with a menu-wide search.

**Proposed edit**

Prohibiting joint selection of sites 226 and 211 reversed the two-action comparison. Under single-charge coverage, the archived action had the largest estimated gain among 5,337 actions. At the three-quarter microgrid checkpoint, retaining eligible nondominated designs accounted for nearly all the gain over the pruned report.

### 142 · L792

**Source**

`Second, extending the inside-outside all-deletions decomposition and continuity characterization beyond two objectives—where cardinality-constrained three-dimensional anchored-box subset selection is NP-hard \citep{Bringmann2018}—remains an open algorithmic problem for high-dimensional multiobjective simulation optimization.`

The positive-part argument is dimension-free. Adding fixed coordinates to the two-dimensional construction preserves a positive common volume. Identify only the algorithmic extension as unresolved here.

**Proposed edit**

The continuity argument extends to more objectives by embedding the same antichain in a higher-dimensional box. An algorithmic question remains. Can one compute all deletion values efficiently without the planar order used in Section 5?

### 143 · L795 · Reproducibility statement

**Source**

`All proofs, standalone Lean~4.37.1 formal verification scripts, exact dynamic programming implementations, offline audit scripts, compact verification ledgers, and relative-path figure and table generation scripts are archived in an anonymous reproducibility package accompanying the Electronic Companion.`

Strip directory-management language and promise only reproducible outputs that the package actually supports. Include this inventory before using the proposed text.

**Proposed edit**

The supplement includes the proof files, numerical routines, and data summaries used in the analysis. Its data inventory identifies which results can be reconstructed from the summaries and which require individual records.

## References


### 144 · L832

**Source**

`Bringmann, K., Cabello, S., \& Emmerich, M.~T.~M. (2018). Maximum volume subset selection for anchored boxes. Preprint, \href{https://arxiv.org/abs/1803.00849}{arXiv:1803.00849}.`

Use the published proceedings record if citing this version. A 2018 preprint is also identifiable. Update the author-year key consistently.

**Proposed edit**

Bringmann K, Cabello S, Emmerich MTM (2017) Maximum Volume Subset Selection for Anchored Boxes. 33rd International Symposium on Computational Geometry, LIPIcs 77, 22:1–22:15. [doi.org/10.4230/LIPIcs.SoCG.2017.22](https://doi.org/10.4230/LIPIcs.SoCG.2017.22)

## EC opening


### 145 · L1019

**Source**

`\noindent This Electronic Companion provides complete proofs of all analytical results (Section~\ref{sec:proofs}), exact formal verification boundaries and exhaustive numerical checks (Section~\ref{sec:lean}), complete algorithmic specifications (Section~\ref{sec:algorithms}), and extended empirical tables (Section~\ref{sec:tables}). All symbols inherit their definitions from the main text.`

The section names below already provide a contents list.

**Proposed edit**

We use the notation of the main text. Appendix A gives the proofs, B describes the finite checks, C gives the two-witness algorithm, and D reports the numerical results.

## EC A.1 · Pathwise identity and jump


### 146 · L1066

**Source**

`Since $p < 1$ and $\lambda > 0$, the premium $\lambda(1 - p) I$ depends only on $I$ and persists as $\|f_1 - f_2\| \to 0$ along any direction with $x_1 < x_2$ and $y_1 > y_2$ (which keeps $I \to |R_1| > 0$).`

Strict incomparability alone does not imply a positive limiting area.

**Proposed edit**

Fix $c\le p<1$ and suppose $f_1,f_2\to f$ with $f$ strictly below the reference corner in each coordinate. Then $I\to |R(f)|>0$.

### 147 · L1072

**Source**

`For $p_1 \in [c, p_2]$, $L_2^*(p_1, p_2) = q_2 |R_2| + J + q_1 E_1$ is continuous and bounded above by $1$.`

Section 3 permits negative coordinates. The unit bound here and the constant 2 at line 1081 require an explicit unit-box restriction or a geometry-specific bound.

**Proposed edit**

For $c\le p_1\le p_2$, $L_2^*=q_2|R_2|+J+q_1E_1$. Throughout $[0,1]$ the optimum lies in $[0,H(\{1,2\})]$, so this area also bounds the absolute change.

### 148 · L1081

**Source**

`On $\{Z \ge z^*(\rho)\}$, $L_2^*(P_1'(\rho), p_2) \to L_2^*(c, p_2)$ pointwise and the integrand is bounded in magnitude by $2$.`

State convergence of the indicator-weighted term on the fixed probability space.

**Proposed edit**

The second term converges to zero for almost every $Z$ by right continuity at $c$. Its absolute value is bounded by $H(\{1,2\})$.

## EC A.2 · Coupled learning


### 149 · L1103

**Source**

`By Jensen's inequality and the bounded Lipschitz constant of $\Phi$,`

State the mean-preserving property before invoking Jensen.

**Proposed edit**

For an independent standard normal $U$, $\mathbb E[P^\prime]=\Pr(\sqrt{1-a^2}U-aZ\le\Phi^{-1}(p))=p$. Jensen’s inequality therefore gives the following lower bound.

### 150 · L1117 · (A.3)

**Source**

`By \eqref{ec:eq:cutoff_gen}, the admission cutoffs for $B$ and $A$ are`

The last expression of (A.3) specializes to distance $r$. Use the first expression with the new distance.

**Proposed edit**

For a latent distance $\delta$ from the cutoff and loading $a>0$, the threshold is $\delta/a-z_ca/(1+\sqrt{1-a^2})$. Substitute $\delta=r^2$ and $a\in\{r,r^2\}$.

### 151 · L1126

**Source**

`\item For $Z_3 \ge z_A^*(r)$, both $A$ and $B$ are eligible, and the pair earns $(\eta - I)(P_A' + P_B' - 2c)/\beta + I \max(P_A', P_B')$, which converges pointwise to $c I$ as $r \downarrow 0^+$.`

Justify optimality of the pair, including after the two probabilities diverge.

**Proposed edit**

Above the higher threshold, both exclusive densities are nonnegative and $\max(P_A^\prime,P_B^\prime)\ge\max(q_A^\prime,q_B^\prime)$. The pair therefore weakly dominates either singleton and its score tends to $cI$ for each fixed $Z_3>1$.

## EC A.3 · Coverage


### 152 · L1139

**Source**

`We prove parts~(ii), (iii), and~(i) in logical sequence so that the continuity sufficiency of part~(iii) feeds directly into part~(i).`

The proof order is clear from the headings.

**Proposed edit**

We first derive the lower expectation for a fixed report and then optimize over eligible reports.

### 153 · L1146

**Source**

`For every $t \in U_S$ and $z \in [0, 1)$, we have $z \in (1 - h(t), 1)$ if and only if there exists $i \in S$ with $t \in R_i$ and $z > 1 - q_i$, while the top plane $z = 1$ has three-dimensional Lebesgue measure zero. Integrating indicator vertical sections over $z \in [0, 1]$ therefore gives`

Using the closed section handles both boundary planes and zero heights directly.

**Proposed edit**

For each covered target $t$, the vertical section of the union is $[1-h(t),1]$, of length $h(t)$, including the degenerate case $h(t)=0$. Integration gives the claimed identity.

### 154 · L1167

**Source**

`At $p_k = c$, site $k$ becomes eligible with $q_k = 0$: on $R_k \setminus \bigcup_{j=1}^{k-1} R_j$ it earns $0$; on every region covered by $1 \le \nu \le k - 2$ members of $S_{k-1}$ plus site $k$, total multiplicity is at most $k - 1$, where $\gamma_{\nu+1} = \lambda$, and $\max(p_*, c) = p_*$, so the density remains $q_*$; finally, on the $k$-fold intersection $\bigcap_{j=1}^k R_j$ (area $I$), multiplicity reaches $k$ with $\max = p_*$, raising the local density from $p_* - \lambda(1 - p_*)$ to $p_* - \gamma_k(1 - p_*)$.`

The key proof is buried in one long sentence. Separate the three regions.

**Proposed edit**

At $p_k=c$, the new exclusive area earns zero. On overlaps with at most $k-2$ earlier designs the charge and highest probability are unchanged. Only the common intersection receives a discount, worth $(\lambda-\gamma_k)(1-p_*)$ per unit area.

### 155 · L1171

**Source**

`while every proper subset has multiplicity at most $k - 1$ and earns at most $V_-$.`

Make the upper bound on the remaining subsets explicit.

**Proposed edit**

Every proper subset is still priced at the constant charge. Dropping site $k$ from such a subset leaves its value unchanged at $p_k=c$, and the remaining sites can earn at most $V_-$.

## EC A.4 · Algorithms and predictive bound


### 156 · L1183

**Source**

`Note that $W_{0, m+1}(S) = W(S; p)$ because every in-box rectangle lies inside $(-\infty, 1) \times (-\infty, 1)$ and $q_i \ge 0$ for eligible sites.`

Closed rectangles can intersect the top and right boundaries of the open root box.

**Proposed edit**

The root integral equals $W(S,p)$ because the excluded portions of the rectangles lie on the null sets $x=1$ or $y=1$.

### 157 · L1190 · (5.9)–(5.11)

**Source**

`By downward induction on $b - a$, $E(a, b)$ computed by \eqref{eq:outside_left}--\eqref{eq:outside_right} equals the maximum sum of $w_{a' k' b'}$ over all valid pivot trees that contain $(a, b)$ as an empty leaf (when $E(a, b) = -\infty$, no such tree exists).`

The reverse induction needs the transition in both directions.

**Proposed edit**

Every nonroot empty leaf has a parent split and a sibling subtree. Collapsing that split leaves a parent context counted by the outside table. Conversely, expanding the parent with the chosen pivot and an optimal sibling gives a valid context for the child. Maximizing over parents proves the recurrence.

### 158 · L1197

**Source**

`For each fixed $j$, the forward pass evaluates the upper convex hull of at most $m$ linear functions $w \mapsto F[i, j] + s_{ij} w$ at the sorted widths $w_{j\ell}$, taking $O(m \log m)$ time; symmetrically, the backward pass evaluates the upper convex hull of at most $m$ linear functions $s \mapsto B[j, \ell] + w_{j\ell} s$ at the sorted densities $s_{ij}$, also in $O(m \log m)$ time ($O(m^2 \log m)$ total across $j = 1, \dots, m$).`

“Monotone” concerns sorted insertions and queries. Ties require a rule.

**Proposed edit**

At each middle vertex, sort lines by slope and retain a largest-intercept representative of each tied slope. Sort the queries and sweep the upper envelope. Sorting takes $O(m\log m)$ and the sweep takes $O(m)$ in each direction.

### 159 · L1207 · Proof of (6.1)

**Source**

`For a sequence of binary crossing events $E_1, \dots, E_M$ with predictable normalized expert probabilities $\hat{p}_{G,t}, \hat{p}_{T,t}$ and equal prior weights $w_{G,0} = w_{T,0} = 1/2$, Bayes' rule updates posterior expert weights proportionally to cumulative likelihood: $w_{e,t} \propto \frac{1}{2} \prod_{s=1}^{t} \hat{p}_{e,s}(E_s)$ for $e \in \{G, T\}$.`

Exclude undefined weight updates after a prefix has zero likelihood under both experts.

**Proposed edit**

Assume that the predictive distributions are normalized and that the mixture assigns positive likelihood to every observed prefix. With equal initial weights, the weight of each expert after $t$ observations is proportional to its cumulative likelihood.

## EC B · Formal and numerical checks


### 160 · L1225

**Source**

`To provide an independent machine-checked audit layer alongside the analytical proofs in Section~\ref{sec:proofs}, we developed a standalone $634$-line Lean~4.37.1 proof module using only the Lean core library (\texttt{import Init}, zero external libraries, zero \texttt{sorry}, zero \texttt{admit}, and zero custom axioms). Compiling the module with Lean~4.37.1 exits with code~$0$ and zero warnings, and kernel axiom inspection confirms that all four formal theorems depend exclusively on Lean's standard logical axioms (\texttt{propext} and \texttt{Quot.sound}).`

Version information is useful. Line counts, exit codes, and repeated zero counts distract from what was proved.

**Proposed edit**

We formalized four finite statements in Lean 4.37.1 using its core library. The proofs use only the standard axioms of propositional extensionality and quotient soundness.

### 161 · L1230

**Source**

`To prevent overstating what machine verification establishes, we state the exact boundary of the four kernel-checked declarations:`

Remove the explanation of why the authors wrote a scope statement.

**Proposed edit**

The four formal statements cover the following finite identities and inequalities.

### 162 · L1238

**Source**

`The continuous Gaussian weak-signal limit in Corollary~\ref{cor:discontinuity}, the coupled acquisition counterexamples in Proposition~\ref{prop:coupled_impossibility} and Corollary~\ref{cor:vanishing_corr}, the first-discount uniqueness characterization and extension to an optimized report family under arbitrary joint dependence in Theorem~\ref{thm:coverage_uniqueness}, the complete bottom-up and top-down induction and complexity bounds in Theorem~\ref{thm:all_deletions}, and executable Python/C implementations are established analytically in Section~\ref{sec:proofs} and verified by the deterministic test suite below.`

The text attributes analytical proof to executable code and general verification to finite tests. Map Theorems 1 and 2 to the old declaration names at lines 1234–1235.

**Proposed edit**

Appendix A proves the Gaussian limits, the first-discount result, the optimization over reports, and the dynamic programs. The checks below compare numerical implementations with reference calculations on specified inputs.

### 163 · L1243

**Source**

`Complementing the formal proofs, a warning-strict deterministic verification suite ($36$ automated unit tests passing identically under both pure Python and compiled C99 with floating-point contraction disabled, including single-precision risk-parameter normalization) together with a standalone exact-rational companion check script executes the following exhaustive checks:`

The list mixes complete enumeration, examples and randomized tests. Reserve “exhaustive” for the specified finite spaces.

**Proposed edit**

We report the finite cases enumerated, the reference calculations used for comparison, and the number of randomized trials.

### 164 · L1247

**Source**

`\item \emph{First-discount continuity lemma:} standalone exact rational arithmetic fixtures verifying the exact jump $(\lambda - \gamma_k)(1 - p_*) I$ and weak-signal half-jump $-J_k / 2$ for every first-discount multiplicity $k \in \{2, 3, 4, 5, 6, 7, 8\}$.`

A finite rational check can evaluate the formula for half the jump. It cannot prove a Gaussian limit.

**Proposed edit**

For $k=2,\ldots,8$, rational examples reproduce $J_k=(\lambda-\gamma_k)(1-p_*)I$ and the arithmetic value $-J_k/2$. The limit follows from Appendix A.3.

## EC C · Algorithm C.1


### 165 · L1263

**Source**

`Algorithm~\ref{alg:inside_outside} in the main text specifies the $O(m^3)$-time, $O(m^2)$-space inside-outside all-deletions dynamic program for sharp all-cover coverage $W$. Here we present the companion $O(m^2 \log m)$-time, $O(m^2)$-space forward-backward monotone convex hull trick (CHT) algorithm for the conservative two-witness score $L_2$ (Theorem~\ref{thm:all_deletions}(ii)), together with the constant-time pair-forbidding and group-forbidding evaluation procedures (Theorem~\ref{thm:all_deletions}(iii)).`

The group query needs its own restricted optimum. Line 1294 already states the condition.

**Proposed edit**

Algorithm C.1 computes the two-witness optimum and all single-design deletion values. A pair query takes one comparison. A group query also requires the optimum after removing the group, which can be precomputed for a fixed group.

### 166 · L1266 · Algorithm C.1

**Source**

`\caption{Exact $O(m^2 \log m)$ Forward-Backward Monotone-CHT All-Deletions DP for $L_2$}`

The caption should identify the computed quantities.

**Proposed edit**

Two-witness optimum and single-design deletion values by forward and backward envelope sweeps.

### 167 · L1271

**Source**

`\State Filter eligible in-box sites $\{i \in \Acal : p_i \ge 1 - \beta,\; x_i < 1,\; y_i < 1\}$; sort by $(x_k \uparrow, y_k \downarrow, p_k \downarrow)$ into indices $1, \dots, m$, with sentinels $0 = (-\infty, 1, p_0 = 0)$ and $m+1 = (1, -\infty, p_{m+1} = 0)$.`

Identify the original index map and tie handling for later deletion output.

**Proposed edit**

Filter using $p_i\ge1-\beta$, $x_i<1$, $y_i<1$. Sort by increasing $x$, decreasing $y$, decreasing $p$, then original index. Retain the inverse permutation and the two boundary sentinels.

### 168 · L1276

**Source**

`\State Build upper convex hull $\mathcal{H}_j^{\mathrm{fwd}}$ of lines $w \mapsto F[i, j] + s_{ij} w$ sorted by slope $s_{ij}$.`

Coincident slopes can otherwise yield undefined breakpoint arithmetic in either direction.

**Proposed edit**

For each distinct slope, keep a line with largest intercept, breaking ties by smallest predecessor index. Construct the upper envelope in increasing slope order. Apply the analogous rule in the backward pass.

### 169 · L1287

**Source**

`\State Set $L_2^* \leftarrow \max_{0 \le j \le m} F[j, m+1]$ and reconstruct $S^*$ from $\mathrm{prev}[\cdot, m+1]$.`

Specify which edge begins the backtrace and when to stop.

**Proposed edit**

Choose $j^*\in\arg\max_{0\le j\le m}F[j,m+1]$. Starting from $(j^*,m+1)$, follow predecessor edges until the left endpoint is zero, then reverse the recorded sites. If $j^*=0$, return the empty report as the selected set.

### 170 · L1288

**Source**

`\State Form jump table $M[a, b] \leftarrow F[a, b] + B[a, b]$ for all $0 \le a < b \le m+1$ with $a \prec b$ (setting $M[0, m+1] \leftarrow 0$ for the empty report and $-\infty$ otherwise).`

“Otherwise” can refer to every entry except the empty edge. Preserve the finite valid edges.

**Proposed edit**

Initialize all $M[a,b]$ to $-\infty$. For each valid edge $a\prec b$, set $M[a,b]=F[a,b]+B[a,b]$. In particular, $M[0,m+1]=0$.

### 171 · L1294

**Source**

`For implementation on vectorized numerical hardware, Algorithm~\ref{alg:inside_outside}'s inner loops over fixed gap $g = b - a$ operate on contiguous strided views of $D[a, k]$ and $D[k, b]$ without scatter-gather copies, while the pivot weights factor into precomputed height $(y_a - y_k)$ and weighted-width $q_k(x_b - x_k)$ arrays. Likewise, our reference implementation accelerates Algorithm~\ref{alg:cht_l2} using safe envelope pruning, direct small-branch transitions, binary hull searches, and optimal-path deletion sweeps (since deleting any site outside $S^*$ leaves $L_2^*$ unchanged) without altering the exact $O(m^2 \log m)$ recurrence or outputs.`

Replace implementation narration with reproducible distinctions between the proved algorithm and the timed code.

**Proposed edit**

The coverage implementation processes intervals of equal length together. The accelerated $L_2$ implementation also eliminates edges, evaluates small transitions directly, and searches the envelope by binary search. The timing comparison includes all these changes.

## EC D · Extended tables


### 172 · L1307

**Source**

`This section provides the complete numerical tables backing Section~\ref{sec:experiments}: supporting prequential crossing-compression diagnostics (Table~\ref{tab:prequential}), all $15$ identical-archive terminal selector snapshots (Table~\ref{tab:selectors_full}), all $30$ planned operational production paired Wilcoxon signed-rank contrasts with five-comparison Holm adjustment (Table~\ref{tab:contrasts}), the full twelve-configuration exact solver scaling table (Table~\ref{tab:scaling}), and all $72$ operational production dual-utility cells including internal ablations (Table~\ref{tab:prod_full}).`

The five captions repeat this paragraph.

**Proposed edit**

Tables D.1–D.5 report the forecast losses, selected reports, paired comparisons, solver timings, and scores by method and budget.

### 173 · L1311 · Table D.1

**Source**

`\caption{Supporting prequential two-expert crossing calibration across the three $800$-call trajectories underlying the fifteen frozen snapshots. Cumulative negative log-likelihoods ($L_G$, $L_T$, $L_{\mathrm{mix}}$) are in nats and satisfy the exact regret bound $L_{\mathrm{mix}} \le \min(L_G, L_T) + \log 2$; negative $L_T - L_G$ favors the tilted tail-compression expert $T$ over the Gaussian expert $G$.}`

Log loss measures predictive performance, and the mixture inequality holds even when both experts are poorly calibrated.

**Proposed edit**

Cumulative log loss in nats for predicting individual exceedances after initialization. Negative $L_T-L_G$ indicates lower loss for the tilted predictor. The last two columns count fits and failures to converge after any retries.

### 174 · L1334 · Table D.2

**Source**

`\caption{Complete $15$-snapshot identical-archive terminal selector comparison ($N = 800$, Seed~$100$, $\beta = 0.25$). Columns report eligible archive size $m$, portfolio size $|S|$, sharp coverage $W$, geometrically dominated eligible count ($\text{dom}_e$), strictly safer dominated count ($\text{dom}_s$), and solver wall time (ms).}`

Clarify that the counts are among selected sites and the five measurements per problem share a trajectory.

**Proposed edit**

Five checkpoints per trajectory at seed 100. Each selector reports the number selected, $W$, the number selected with an eligible dominator, the subset safer than all their dominators, and execution time in milliseconds.

### 175 · L1374 · Table D.3

**Source**

`\caption{All $30$ planned operational production paired contrasts (SHetKG minus comparator, $n = 20$ paired seeds, $\beta = 0.25$). Adjusted $p$-values use exact two-sided Wilcoxon signed-rank sign distributions with five-comparison Holm correction within each problem, budget, and utility.}`

The signs refer to sample means. The signed-rank tests have a different inferential target.

**Proposed edit**

Mean paired score differences (SHetKG minus comparator) over 20 operational seeds. Parentheses give Holm-adjusted two-sided signed-rank $p$-values. The last column indicates opposite signs of the two sample mean differences.

### 176 · L1429 · Table D.4

**Source**

`\caption{Exact all-deletions solver wall-clock timings (ms, single-threaded workstation, single timing per geometry) across fully eligible dense antichains (chain) and random unit-box clouds (cloud). Maximum $L_2$ all-deletions discrepancy between cubic and $O(m^2 \log m)$ solvers is identically $0.0$ across all twelve rows.}`

Distinguish omitted coverage timings from the zero discrepancies between the two other solvers.

**Proposed edit**

One single-thread timing per solver and geometry, in milliseconds. Both $L_2$ implementations returned the same deletion values in all 12 cases. $W$ was timed through $m=400$.

### 177 · L1461 · Table D.5

**Source**

`\caption{Complete $72$-cell operational production dual-utility audit ($n = 20$ paired seeds, $\beta = 0.25$) across all six planned methods and internal ablations on ED-Staff-24 (Panel~A) and Microgrid-BESS-24 (Panel~B).}`

Distinguish the common evaluation price from the risk tolerances in the method names. Define the ablation labels in a note.

**Proposed edit**

Operational score means over 20 paired seeds by method and budget. All reports, including those generated under alternative risk tolerances, are evaluated at $\beta=0.25$. Parentheses give the maximum shared-failure penalty difference.
