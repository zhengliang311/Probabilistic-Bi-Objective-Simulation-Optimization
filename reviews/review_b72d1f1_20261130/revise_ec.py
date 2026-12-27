from pathlib import Path
import re
b=Path(__file__).resolve().parent
p=b.parents[1]/'s_hetmoo_2026/paper/review_revision_b72d1f1_20261130'
f=p/'ec_appendix_c_specs.tex';t=f.read_text(encoding='utf8')
t=t.replace(r'\label{ec:sec:specs_and_tables}',r'''\label{ec:sec:specs_and_tables}

This appendix specifies the benchmark responses and comparator adaptations, defines the evaluation metrics, and reports the complete problem--budget results. Operational validation uses independent scenarios; its additional cost is distinguished from the optimization budget and from intermediate-recommendation diagnostics.''')
t=t.replace(r'$\{0..4\}$',r'$\{1,\ldots,5\}$').replace(r'$\{0,1,5,6\}$',r'$\{1,2,6,7\}$').replace(r'$\{0,2,6,7\}$',r'$\{1,3,7,8\}$')
t=t.replace('under non-rewinding shift changes','with service continuing across staffing changes').replace('(Lemma~1)',r'(Lemma~\ref{lem:chance_reform})').replace('Implementation specifications of all external comparators','Implementation specifications of the five published-method adaptations, the direct precursor comparator,').replace('and internal methodological ablations','and internal methodological ablations')
t=t.replace(r'\texttt{POSLS-KG (VEPM)} & \citet{Negoescu2011,Zheng2022}',r'\texttt{POSLS-KG (VEPM)} & \citet{Negoescu2011,Anonymous2023Working}')
start=t.index('The \\texttt{POSLS-KG (VEPM)} comparator pairs')
t=t[:start]+r'''The \texttt{POSLS-KG (VEPM)} comparator derives directly from the archived unpublished precursor \citep{Anonymous2023Working}. Its linear-belief knowledge-gradient foundation is related to \citet{Negoescu2011}; its feature-space variance estimation parametric model (VEPM) and local deviations $\zeta_x$ follow the precursor, implemented here with sparse feature-partition storage. The previously published unconstrained robust formulation of \citet{Zheng2022} is related work, not the source of this chance-constrained VEPM implementation. Thus the six comparison implementations comprise five adaptations of published methods and one direct precursor. The \texttt{SK-EHVI-Rep} comparator replaces the precursor method's modified expected improvement with constrained two-dimensional EHVI and uses an MOCBA-inspired replication rule \citep{RojasGonzalezJalali2020}. The \texttt{hetGP-cParEGO} implementation combines joint penalized variance estimation \citep{Binois2018}, ParEGO scalarization, and pointwise boundary-weighted replication; the latter differs from the integrated prediction-error lookahead of \citet{Binois2019}.
'''
f.write_text(t,encoding='utf8')
f=p/'tables/lit_position.tex';t=f.read_text(encoding='utf8')
t=t.replace(r'\citet{Negoescu2011,Zheng2019,Zheng2022}',r'\citet{Negoescu2011,Anonymous2023Working}')
t=t.replace('Discrete chance-constrained comparator adaptations','Discrete chance-constrained comparator adaptations, including an unpublished direct precursor,')
t=t.replace('Pure-error-anchored sparse log-var., decoupled ARD UK, coordinated explore--replicate--confirm','Pure-error variance sharing, response-specific mean models, exploration and replication')
f.write_text(t,encoding='utf8')

f=p/'ec_appendix_c_tables.tex'
t=r'''\subsection{Evaluation Metrics and Complete Results}
\label{ec:sec:all_tables}

Each configuration has 20 seed-indexed macroreplications. The synthetic budget comparisons use the same seed indices across policies, with each method retaining its own initialization. Exact aliases of an ablation and a default configuration share the same runs and are not additional independent observations. The first five evaluation seeds were used in preliminary method development; results for all 20 seeds are retained, with the pilot-excluded sensitivity analysis reported below.

For a synthetic problem, let $\mathcal{Y}_{\mathrm{ret}}$ be the objective vectors of truly feasible returned designs, and let $\mathcal{Y}_{\mathrm{ref}}$ be the finite reference-frontier set. Let $z_{\mathrm{HV}}$ denote the fixed hypervolume reference point, worse in both objectives than the region of interest. With $\lambda_2$ denoting planar area, hypervolume measures the part of objective space weakly dominated by a feasible return:
\begin{equation}
\HV(\mathcal{Y}_{\mathrm{ret}};z_{\mathrm{HV}})=\lambda_2\!\left(\bigcup_{y\in\mathcal{Y}_{\mathrm{ret}}}[y_1,z_{\mathrm{HV},1}]\times[y_2,z_{\mathrm{HV},2}]\right).
\label{ec:eq:hv_metric}
\end{equation}
Vectors outside the reference rectangle contribute no area. Synthetic HV is reported as a percentage of $\HV(\mathcal{Y}_{\mathrm{ref}};z_{\mathrm{HV}})$; operational HV uses the fixed reference points stated above. HV is sensitive to both proximity and coverage, rather than coverage alone.

The two distance measures use Euclidean distance in the specified objective coordinates:
\begin{equation}
\mathrm{GD}=\frac{1}{|\mathcal{Y}_{\mathrm{ret}}|}\sum_{y\in\mathcal{Y}_{\mathrm{ret}}}\min_{z\in\mathcal{Y}_{\mathrm{ref}}}\|y-z\|_2.
\label{ec:eq:gd_metric}
\end{equation}
\begin{equation}
\mathrm{IGD}=\frac{1}{|\mathcal{Y}_{\mathrm{ref}}|}\sum_{z\in\mathcal{Y}_{\mathrm{ref}}}\min_{y\in\mathcal{Y}_{\mathrm{ret}}}\|z-y\|_2.
\label{ec:eq:igd_metric}
\end{equation}
GD asks whether returned feasible points are close to the reference frontier; IGD asks whether the reference frontier is covered by those points. A small GD can coexist with poor coverage. Both distances are infinite if no feasible point is returned. The saved finite-distance summaries condition on nonempty feasible returns; HV retains a zero for such failures. Distances are interpreted problem by problem because their original objective scales differ. Synthetic GD is available for the three structural policies and IGD for all nine policies. The spectral reference front is approximate, so these metrics assess distance to that common reference rather than certify a globally exact frontier.

CVR reports the macroreplication mean percentage of returned designs that fail the true chance constraint. ``Margin'' is the run's largest positive true chance margin; RMSE measures constraint log-variance error on an independent 1,000-point probe set. In the tables, mean $\pm$ standard deviation (SD) describes across-run dispersion. Figure error bars use standard error (SE), with the number of finite observations for distance metrics.

\input{tables/ec_synthetic.tex}

Pairwise HV tests are two-sided Wilcoxon signed-rank tests with Holm step-down adjustment across comparator policies within each problem--budget block at level 0.05. Positive differences favor \SHetMOO{}. Across all ten problems and six comparison implementations at $N=800$, the counts are 18 significant wins, seven losses, and 35 non-significant comparisons. The internal homoscedastic comparison has eight significant gains on the nine heteroscedastic problems; unreplicated search has three significant gains over \SHetMOO{}. These results are presented together with reliability and returned-set size, rather than treated as a uniform ranking of methods.

\input{tables/ec_pairwise.tex}

Intermediate recommendation snapshots contain only information available at the stated number of optimization evaluations. Synthetic truth and operational OOS metrics are evaluated after optimization and do not feed back into sampling decisions. Some runs do not have every nominal terminal checkpoint. In particular, the microgrid $t=760$ values summarize 17 runs, whereas its $t=720$ and final values summarize 20. Consequently, the 760-point mean is a subset statistic. For GD and IGD, finite-observation counts can also differ when the feasible returned set is empty.

\input{tables/ec_trace.tex}

For the operational cases, each returned plan is evaluated on 1,000 independent OOS scenarios, producing objective sample means $\hat\mu_k^{\mathrm{OOS}}(x)$ and exceedance frequency $\hat p_s(x)$ in macroreplication $s$. Strict feasibility means $\hat p_s(x)\le0.05$. This is an empirical validation rule at a fixed sample size, not a confidence bound on the unknown physical probability. The run-maximum exceedance is
\begin{equation}
p_{\max}^{(s)}=\max_{x\in\widehat{\mathcal{P}}_s}\hat p_s(x).
\end{equation}
``All Feas.'' is the percentage of runs whose entire return satisfies this rule. ``Mean Max'' and ``Worst Max'' summarize $p_{\max}^{(s)}$ across runs. The 6.5\% columns report threshold sensitivity. CVR weights runs equally; the empirical cumulative distribution functions (CDFs) in Figures~\ref{fig:ed24_op} and~\ref{fig:mg24_op} weight returned plans equally. Pooled non-dominated fronts are descriptive displays across runs and are not replacements for run-level HV comparisons.

\input{tables/ec_engineering.tex}

The terminal-threshold study varies $\gamma_{\mathrm{term}}$ while retaining the physical tolerance $\alpha=0.05$. Component ablations remove the specified mechanism; the unreplicated variant removes both adaptive replication and terminal confirmation. These contrasts evaluate the joint procedure and do not isolate a separate causal effect for every simultaneous model change.

\input{tables/ec_threshold.tex}
\input{tables/ec_components.tex}

The allocation table counts all optimization evaluations. Stage~1 uses 51, 85, and 110 calls at budgets 300, 500, and 800. Terminal confirmation can use up to 10\% of the budget; unused evaluations return to exploration. This return explains why an operational run need not be executing confirmation at every nominal terminal checkpoint.

\input{tables/ec_allocation.tex}

The cost table distinguishes optimization from independent validation of the final returned set. Its combined column is $N+1{,}000|\widehat{\mathcal{P}}|$, the cost of running the policy and validating its final recommendations once. Additional OOS calls used for the trajectory figures are research diagnostic costs. They include a separately evaluated final snapshot and are not included in this combined column. The complete diagnostic accounting is reported separately; the original consumed calls are retained even when the final snapshot duplicates a terminal validation.

\input{tables/ec_costs.tex}
'''
f.write_text(t,encoding='utf8')
f=p/'tables/ec_trace.tex';t=f.read_text(encoding='utf8')
t=t.replace('Iterative convergence trajectory','Intermediate recommendation quality').replace('20 paired macroreplications; zero-leakage read-only snapshots','up to 20 runs per checkpoint; finite-distance summaries condition on nonempty feasible returns').replace('stage1','Initial').replace('stage2','Search').replace('stage3','Confirm').replace('final','Final')
f.write_text(t,encoding='utf8')
print('Revised EC metric definitions, provenance, narrative and table captions')
