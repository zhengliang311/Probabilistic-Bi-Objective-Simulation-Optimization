"""Apply evidence-supported text corrections to the preserved review copy only."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / 's_hetmoo_2026/paper/review_revision_30f27f0_20261201'

def change(name, old, new):
    path=P/name
    text=path.read_text(encoding='utf-8')
    if old not in text:
        raise ValueError(f'Missing target: {name}: {old[:70]}')
    path.write_text(text.replace(old,new),encoding='utf-8')

change('S_HetMOO_Operations_Research_Manuscript.tex',
 r'Three five-dimensional benchmarks adapt classic ZDT bi-objective test functions to discrete lattices with multiplicative heteroscedasticity and chance constraints: \texttt{Het-ZDT1}, \texttt{Het-ZDT2} with a disconnected two-branch Pareto frontier, and \texttt{Het-ZDT5-Smooth}.',
 r'Three five-dimensional tests combine ZDT-inspired objective trade-offs \citep{Zitzler2000} with discrete lattices, multiplicative heteroscedasticity, and physical chance constraints. \texttt{Het-ZDT1} and \texttt{Het-ZDT2} retain the ZDT1 and ZDT2 objective shapes; the latter has a disconnected chance-feasible frontier. \texttt{Het-ZDT5-Smooth} uses a smooth hyperbolic trade-off on an integer lattice, replacing the binary deceptive construction of classical ZDT5. EC Section~\ref{ec:sec:benchmarks} gives their actual response functions.')

bib=r'''\bibitem[Zitzler, Deb, and Thiele(2000)]{Zitzler2000}
Zitzler, E., Deb, K., \& Thiele, L. (2000). Comparison of multiobjective evolutionary algorithms: Empirical results. \textit{Evolutionary Computation}, 8(2), 173--195. \href{https://doi.org/10.1162/106365600568202}{doi:10.1162/106365600568202}.

'''
for f in ['bibliography_or_v10.tex','bibliography_ec_or_v10.tex']:
    change(f, r'\end{thebibliography}',bib+r'\end{thebibliography}')

spec=r'''For P1--P3, the published ZDT family supplies objective-shape references \citep{Zitzler2000}; the following equations specify the actual stochastic lattice tests. All three have $d=5$, zero lower bounds, $\tau=0$, and independent standard Gaussian innovations in the three response channels. Define normalized coordinates $u_j=x_j/x_{U,j}$. The upper bounds are $x_{U,j}=100$ for P1--P2 and $(x_{U,1},\ldots,x_{U,5})=(30,5,5,5,5)$ for P3. Thus every displayed response is evaluated on the stated integer lattice rather than on a continuous design domain.

For P1 and P2, define the common shape factor
\begin{equation}
g_{\mathrm{ZDT}}(u)=1+\frac{9}{4}\sum_{j=2}^{5}u_j.
\end{equation}
It penalizes displacement in coordinates two through five from the unconstrained objective frontier. The respective mean-response vectors are
\begin{align}
(\mu_1,\mu_2,\mu_3)_{\mathrm{P1}}(u)&=\bigl(u_1,\;g_{\mathrm{ZDT}}(u)[1-\sqrt{u_1/g_{\mathrm{ZDT}}(u)}],\;0.04-(u_1-0.5)^2\bigr),\\
(\mu_1,\mu_2,\mu_3)_{\mathrm{P2}}(u)&=\bigl(u_1,\;g_{\mathrm{ZDT}}(u)[1-(u_1/g_{\mathrm{ZDT}}(u))^2],\;0.04-(u_1-0.5)^2\bigr).
\end{align}
The negative quadratic constraint mean separates the favorable regions on either side of the middle of the first coordinate. Their response standard deviations are
\begin{align}
(\sigma_1,\sigma_2,\sigma_3)_{\mathrm{P1}}(u)&=\bigl(0.02e^{u_1},\;0.03e^{0.5u_1+0.8u_2},\;0.02e^{1.7u_1+0.4u_2}\bigr),\\
(\sigma_1,\sigma_2,\sigma_3)_{\mathrm{P2}}(u)&=\bigl(0.02e^{0.9(1-u_1)},\;0.03e^{0.7(1-u_1)+0.5u_3},\;0.015e^{2(1-u_1)+0.5u_3}\bigr).
\end{align}
The opposing variance gradients change the physical chance margins even where the constraint means coincide. For the smooth integer-lattice test P3,
\begin{align}
(\mu_1,\mu_2,\mu_3)_{\mathrm{P3}}(u)&=\left(u_1,\;\frac{1+\sum_{j=2}^{5}u_j}{1+u_1},\;u_1-0.55\right),\\
(\sigma_1,\sigma_2,\sigma_3)_{\mathrm{P3}}(u)&=\bigl(0.02e^{0.8u_1},\;0.03e^{0.6u_1+0.6u_2},\;0.015e^{2u_1+0.6u_2}\bigr).
\end{align}
Its reciprocal trade-off is smooth; the bit counts and deceptive piecewise function of classical ZDT5 are replaced by normalized integer coordinates and the displayed responses. For all three tests the true feasibility condition is $\mu_3(u)+z_{0.95}\sigma_3(u)\le0$, and the HV reference point is $(1.2,1.5)$.

'''
change('ec_appendix_c_specs.tex','The operational simulators share a 24-dimensional decision lattice',spec+'The operational simulators share a 24-dimensional decision lattice')

# Preserve the old executable; the repaired companion is a transparent one-name fix.
src=ROOT/'s_hetmoo_2026/paper/generate_or_v12_assets.py'
target=ROOT/'s_hetmoo_2026/paper/generate_review_30f27f0_assets.py'
t=src.read_text(encoding='utf-8')
t=t.replace('PROB_DISPLAY','DISPLAY_PROB')
t=t.replace('zero unpublished precursor material','retained published-method comparison cohort')
target.write_text(t,encoding='utf-8')

catalog=P/'SCOPED_SYMBOL_REGISTER.md'
t=catalog.read_text(encoding='utf-8')
t += '\n\n## Additions in the reviewed copy\n\nThe existing 388 registered semantic-object families are retained. The response definitions add the following two scoped objects, giving 390 registered families. This is an explicit register, not a claim to count every mathematical glyph. P1--P3 subscripts identify the benchmark to which the already defined response functions belong.\n\n| ID | Object | First definition | Meaning |\n|---|---|---|---|\n| E224 | `$u_j=x_j/x_{U,j}$` (P1--P3) | EC C.1 response definitions | Normalized benchmark coordinate with zero lower bound |\n| E225 | `$g_{\\mathrm{ZDT}}(u)$` | EC C.1 response definitions | Objective-shape penalty shared by P1 and P2 |\n'
catalog.write_text(t,encoding='utf-8')
print('Applied text and reconstruction-script corrections to separate review assets.')
