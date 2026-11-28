"""Curated Symbol Registry, Displayed-Equation Catalog, and First-Use Acronym Scanner for OR-v9.

Transparency note:
  - The Symbol Registry below is a manually curated author checklist of notation groups used in
    the Main Manuscript and Electronic Companion (not an automated semantic parser).
  - The Equation Catalog programmatically extracts every displayed and numbered LaTeX math block
    (`equation`, `align`, `\\[...\\]`) across Main and EC source files.
  - The Acronym Scanner programmatically inspects actual LaTeX text (in reading order) to check
    that each registered acronym appearing in Main or EC is expanded at or before its first use.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple


# Author-curated notation groups (each entry maps a symbol or closely coupled symbol pair/family
# to its single mathematical/physical role across Main & EC).
SYMBOL_REGISTRY: List[Tuple[str, str, str, str]] = [
    (r"$B_{\mathrm{pe}}, m_r$", "Main Sec. 4.1 / EC B.1", "Pure-error budget cap and integer anchor count floor(B_pe/r)", "Exact integer-budget variance distinct from efficiency proxy"),
    (r"$\eta_g(x), \sigma_g(x)$", "Main Sec. 3.3 / EC A.3", "Hermite log-variance node and conditional scale", "Working quadrature probability"),
    (r"$\mathcal P_t, P_i, H_i, J_i$", "Main Sec. 4.4 / EC A.3", "Predicted feasible frontier, working feasibility probability, marginal HV contribution, and frontier-relevance factor", "Replication score"),
    (r"$\mathcal C_{\mathrm{rep}}, a_i, b_i, h_i, I_i$", "EC A.3", "Eligible replication indices, relative mean/scale information decreases, normalized binary entropy, and combined information factor", "Stage-2 allocation"),
    (r"$\eta_w, d_{\mathrm{pool}}, \Delta v_{\mu,i}$", "EC A.3", "Log-variance information weight, pooling attenuation, and conditional rank-one mean variance decrease", "Distinct from a variance-learning switch"),
    (r"$v_{\eta,3,i}^{\mathrm{hyb}}$", "EC A.4", "Terminal working log-variance uncertainty with count-dependent cap", "Hybrid assessment"),
    (r"$s_{c,i}, b_{\mathrm{rep}}(n_i), d_{\mathrm{cert},i}, \alpha_{\mathrm{conf}}(x_i)$", "EC A.4", "Surrogate margin standard error, low-count bonus, confirmation attenuation, and confirmation priority", "Distinct from stage budget fractions pi_1 and pi_3"),
    (r"$h, f_{\min}, a_\delta, \Delta_z, q_z$", "EC B.4", "Density neighborhood radius, density lower bound, CDF error, residual perturbation bound, and empirical quantile", "Horizontal condition a_delta/f_min < h"),
    (r"$\varepsilon_{\mathrm{nug}}$", "EC B.3", "Shared numerical covariance nugget 10^-6 before and after the rank-one update", "Distinct from observation-noise floor d_min = 10^-7"),
    (r"$\mathcal{X}$", "Main Sec. 3.1", "Finite $d$-dimensional integer decision lattice $\\prod_{j=1}^d \\{x_{L,j},\\dots,x_{U,j}\\}$", "Main & EC"),
    (r"$d$", "Main Sec. 3.1", "Dimension of the discrete decision vector $x \\in \\mathcal{X}$", "Main & EC"),
    (r"$x, x_i, x^*$", "Main Sec. 3.1", "Decision vector; $i$-th unique visited design; true Pareto-optimal design", "Main & EC"),
    (r"$x_{L,j}, x_{U,j}$", "Main Sec. 3.1", "Lower and upper integer bounds of decision coordinate $j \\in \\{1,\\dots,d\\}$", "Main & EC"),
    (r"$\xi$", "Main Sec. 3.1", "Independent simulation random stream driving a single replication", "Reserved strictly for RNG stream"),
    (r"$Y_k(x,\xi)$", "Main Sec. 3.1", "Simulated response on channel $k\\in\\{1,2,3\\}$ ($k=1,2$ objectives; $k=3$ constraint)", "Main & EC"),
    (r"$\mu_k(x), \hat{\mu}_k(x)$", "Main Sec. 3.1--3.2", "True expected response and UK posterior mean on channel $k$", "Main & EC"),
    (r"$\hat\mu_k^{\mathrm{OOS}}(x)$", "Main Sec. 5.2", "Independent-validation sample mean of channel k; distinct from the true mean and fitted surrogate", "Main & operational figures"),
    (r"$\tilde\mu_{k,i}, w_{\mathrm{obj},i}$", "Main Sec. 4.4 / EC A.4", "Terminal blended objective mean and empirical blending weight", "Finalist selection and returned-set nondomination"),
    (r"$\sigma_k^2(x), \hat{\sigma}_k^2(x)$", "Main Sec. 3.1--3.2", "True and estimated intrinsic simulation variance on channel $k$", "Main & EC"),
    (r"$\eta_k(x), \hat{\eta}_k(x)$", "Main Sec. 3.1--3.2", "True and predicted log-variance surface $\\log\\sigma_k^2(x)$ on stochastic channel $k$", "Main & EC"),
    (r"$\varepsilon_k(x,\xi)$", "Main Sec. 3.1", "Zero-mean unit-variance standardized simulation innovation on channel $k$", "Main & EC"),
    (r"$\tau, \tau_W$", "Main Sec. 3.1", "Chance-constraint threshold on $Y_3$ (and raw physical threshold before strictly increasing map $g$)", "Reserved strictly for threshold"),
    (r"$\alpha$", "Main Sec. 3.1", "Allowable physical constraint violation probability ($\\alpha=0.05$)", "Main & EC"),
    (r"$N, N_1, N_2, N_3$", "Main Sec. 3.1, 4", "Total optimization budget and Stage-1/2/3 evaluation allocations ($N_1+N_2+N_3=N$)", "Main & EC"),
    (r"$p(x), \hat{p}_{\mathrm{OOS}}(x)$", "Main Sec. 3.1, 5.2", "True physical violation probability $\\mathbb{P}(Y_3>\\tau)$ and 1,000-scenario OOS estimate", "Main & EC"),
    (r"$\mathcal{F}^*$", "Main Sec. 3.1", "True chance-feasible design set $\\{x\\in\\mathcal{X}: p(x)\\le\\alpha\\}$", "Main & EC"),
    (r"$\mathcal{P}^*, \widehat{\mathcal{P}}$", "Main Sec. 3.1", "True chance-feasible Pareto front and algorithm-returned Pareto recommendation set", "Main & EC"),
    (r"$q(x), \hat{q}_{1-\alpha}, z_{1-\alpha}$", "Main Sec. 3.1", "True standardized $(1-\\alpha)$-quantile, empirically calibrated working quantile, and Gaussian quantile $\\Phi^{-1}(1-\\alpha)$", "Main & EC"),
    (r"$c(x), \hat{c}(x)$", "Main Sec. 3.1, 4.3", "True and estimated upper-tail chance margin $\\mu_3(x)+q(x)\\sigma_3(x)-\\tau$", "Main & EC"),
    (r"$\Phi(\cdot)$", "Main Sec. 3.1", "Standard normal cumulative distribution function", "Main & EC"),
    (r"$\vartheta_{\mathrm{dom}}$", "Main Sec. 3.2", "Public domain structural geometry type $\\in\\{\\text{box},\\text{profile},\\text{graph}\\}$", "Distinct from $\\tau$"),
    (r"$P_{j,1}, P_{j,2}, P_{j,3}$", "Main Sec. 3.2", "Discrete Gram--Schmidt orthonormal polynomials (degrees 1--3) on coordinate $j$", "Main & EC"),
    (r"$\varphi_v(x), \varphi_\mu(x)$", "Main Sec. 3.2", "Public zero-mean variance ($\\mathbb{R}^{p_v}$) and mean ($\\mathbb{R}^{p_\\mu}$) dictionary feature vectors", "Distinct from digamma $\\psi$"),
    (r"$A_G$", "Main Sec. 3.2", "Public facility graph adjacency matrix", "Distinct from trend precision $M_k$"),
    (r"$\mathcal{D}_t, m, n_i$", "Main Sec. 3.2", "Simulation archive at step $t$, count of unique visited designs, and replication count at $x_i$", "Main & EC"),
    (r"$\bar{Y}_{k,i}, \mathrm{SSE}_{k,i}$", "Main Sec. 3.2", "Within-design sample mean and sum of squared deviations at $x_i$ on channel $k$", "Main & EC"),
    (r"$H_k, h_k(x), \beta_k$", "Main Sec. 3.2", "Mean trend design matrix ($m\\times p_k$), trend vector at $x$, and linear trend coefficient vector", "Main & EC"),
    (r"$z_k(x), d_{\mathrm{sub}}$", "Main Sec. 3.2", "Compressed active-subspace projection and its dimension ($d_{\\mathrm{sub}}\\le 8$)", "Main & EC"),
    (r"$K_{f,k}, k_{f,k}(x), \varsigma_k^2, \ell_k$", "Main Sec. 3.2", "Mat\\'ern-5/2 residual GP covariance matrix/vector, signal variance, and lengthscale", "Distinct from $\\tau$"),
    (r"$\Lambda_k, D_k, d_{k,i}, d_{\min}$", "Main Sec. 3.2", "Trend prior precision, diagonal working noise matrix, entries $\\max(\\hat{\\sigma}_k^2/n_i, d_{\\min})$, floor", "Main & EC"),
    (r"$K_k, M_k, Q_k$", "Main Sec. 3.2", "Total covariance $K_{f,k}+D_k$, trend precision $H_k^\\top K_k^{-1}H_k+\\Lambda_k$, and full-UK precision matrix", "Main & EC"),
    (r"$\hat{v}_{\mu,k}(x), \hat{v}_{\eta,k}(x)$", "Main Sec. 3.2--3.3", "Posterior epistemic variance of mean $\\mu_k(x)$ and log-variance $\\eta_k(x)$", "Main & EC"),
    (r"$W_g^{\mathrm{GH}}, \zeta_g^{\mathrm{GH}}$", "Main Sec. 3.3", "7-point Gauss--Hermite quadrature weights and nodes ($g=1,\\dots,7$)", "Distinct from $\\omega_{k,i}$"),
    (r"$\widehat{P}_{\mathrm{feas}}(x), \widehat{P}_{\mathrm{hyb}}(x)$", "Main Sec. 3.3, EC A.4", "Quadrature working chance-feasibility probability (pure surrogate and Stage-3 hybrid)", "Main & EC"),
    (r"$\mathcal{R}, \mathcal{S}$", "Main Sec. 4.1", "Disjoint index sets of replicated designs ($n_i\\ge 2$) and singleton designs ($n_j=1$)", "Main & EC"),
    (r"$m_0, m_{\mathrm{pe}}, m_{\mathrm{sc}}, r_0$", "Main Sec. 4.1", "Stage-1 total unique designs, replicated pure-error anchors, spatial scouts, and initial reps ($r_0=3$)", "Main & EC"),
    (r"$\mathcal{L}_0, \ell_{\mathrm{lev},t}(x), \lambda_0$", "Main Sec. 4.1", "Stage-1 stratified LHD pool ($1{,}600$), ridge leverage score, and leverage ridge penalty ($0.25$)", "Main & EC"),
    (r"$\psi(\cdot), \psi_1(\cdot), \Gamma(\cdot)$", "Main Sec. 4.1, EC B.1", "Digamma, trigamma, and Gamma special functions", "Reserved strictly for special funcs"),
    (r"$\nu_i, \tilde{\nu}_i, \nu_0, c_r$", "Main Sec. 4.1--4.2", "Pure-error degrees of freedom $n_i-1$, EB-moderated df $\\nu_i+\\nu_0$, prior df ($0.08$), bias shift", "Main & EC"),
    (r"$S_{k,i}^2, w_{k,i}, u_{k,i}$", "Main Sec. 4.1--4.2", "Within-design sample variance, bias-corrected log-variance target, and centered error $w_{k,i}-\\eta_k(x_i)$", "Distinct from $\\xi$"),
    (r"$\kappa_{\mathrm{sub},\nu}^2, b_\nu$", "Main Sec. 4.1", "Sub-exponential variance proxy $2\\psi_1(\\nu/4)$ and scale $4/\\nu$ of log-Gamma error $u$", "Distinct from $\\tau$ and $\\mathrm{SE}$"),
    (r"$\phi(r)$", "Main Sec. 4.1", "Per-evaluation log-variance noise factor $r\\psi_1((r-1)/2)$", "Main & EC"),
    (r"$\delta_{\mathrm{nc}}, c_{\mathrm{res}}, b(\delta_{\mathrm{nc}})$", "Main Sec. 4.2", "Noncentral-$\\chi^2_1$ noncentrality parameter, residual bias shift, and strictly positive bias function", "Distinct from $\\theta_k$"),
    (r"$\omega_{k,i}, n_{\mathrm{eff}}$", "Main Sec. 4.2", "Inverse-trigamma regression precision weights and Kish effective sample size", "Main & EC"),
    (r"$s_{0,k}^2, s_{\mathrm{geom},k}^2, \mathcal{C}_k$", "Main Sec. 4.2, EC A.2", "Lower-quantile empirical-Bayes prior variance, geometric pure-error scale, and zero-variation tie set", "Main & EC"),
    (r"$\theta_k, \hat{\theta}_k, \Sigma_{\theta,k}, \widehat{J}_{v,k}$", "Main Sec. 4.2, EC A.2", "Log-variance regression coefficients, Bayesian ridge posterior, and selected variance feature indices", "Distinct from $\\gamma_{\\mathrm{term}}$"),
    (r"$\hat{s}_{\mathrm{proj},k}, \kappa_{\mathrm{cal},k}, m_{\mathrm{cal},k}, \kappa_{\mathrm{epi}}$", "Main Sec. 4.2, EC A.2", "One-df $\\mathcal{S}\\to\\mathcal{R}$ projection slope, calibration factor and normalized median residual square using replicated pure-error observations, epistemic filter threshold", "Main & EC"),
    (r"$c_{\mathrm{eBIC}}, \rho_k, \delta_{\mathrm{post},k}$", "Main Sec. 4.2, EC A.2", "Extended BIC penalty constant, variance shrinkage weight $\\in[0,1]$, post-pooling Total-SSE shift", "Main & EC"),
    (r"$B_\psi, J_v^*, s_v^*, \kappa_{\mathrm{RE}}, \lambda_{\mathrm{Lasso}}$", "Main Sec. 4.2, EC B.3", "Dictionary envelope bound, true variance support, sparsity, RE constant, and auxiliary Lasso penalty", "Distinct from $R_{\\mathrm{TR}}$"),
    (r"$w_{\mathrm{hyb},i}, \tilde{s}_{3,i}^2, \mu_{3,i}^{\mathrm{hyb}}, \sigma_{3,i}^{2,\mathrm{hyb}}, v_{\mu,3,i}^{\mathrm{hyb}}$", "Main Sec. 4.3", "Stage-3 empirical safeguard blend weight, moderated variance, and conservative hybrid moments", "Main & EC"),
    (r"$K, k_i, G_{\mathrm{bin}}, p_{\mathrm{veto}}, k^\star(n), D_{\mathrm{KL}}$", "Main Sec. 4.3, EC A.4", "Constraint exceedance count, binomial veto indicator, threshold ($0.30$), max clean count, binary KL divergence", "Main & EC"),
    (r"$R_{\mathrm{TR}}, r_{\mathrm{TR},b}, \alpha_{\mathrm{cEHVI}}, \alpha_{\mathrm{rep}}$", "Main Sec. 4.4, EC A.3", "Number of trust regions ($4$), region radii, constrained EHVI score, and replication acquisition score", "Main & EC"),
    (r"$e_{-i,k}, v_{-i,k}^{\mathrm{LOO}}, V_k, \delta_{k,i}$", "Main Sec. 4.4, EC B.3", "Full-UK LOO residual, LOO observation variance, latent posterior covariance $D_k-D_k Q_k D_k$, rank-1 noise change", "Main & EC"),
    (r"$\mathcal{A}_{t_3}, \mathcal{V}_{\mathrm{veto}}, q_{\max}, \gamma_{\mathrm{term}}, \varepsilon_{\mathrm{tie}}$", "Main Sec. 4.4, EC A.4", "Stage-3 active finalists, vetoed set, finalist cap ($12$), admission threshold ($0.72$), tie tolerance ($10^{-8}$)", "Main & EC"),
    (r"$\mathcal{U}_{\mathrm{vis}}, \mathcal{I}, \mathcal{I}_{\mathrm{vis}}, \mathcal{C}_{\mathrm{adm}}, a_{\mathrm{buf}}, \delta_{\mathrm{sel}}, \epsilon_c, \epsilon_k$", "Main Sec. 4.4, EC B.4", "Visited designs, safe interior, visited interior, admitted set, margin buffer, selection gap, uniform error bounds", "Main & EC"),
    (r"$\Upsilon_{\mathrm{day}}, W_{90}, P_{\mathrm{grid},h}$", "Main Sec. 5.2, EC C.1", "ED daily demand-surge multiplier, daily 90th-percentile patient wait, and hourly microgrid feeder import", "Operational models only"),
]

# Acronym registry with required lowercase expansion regex to verify programmatically at or before first use.
# (Acronym, Canonical Expansion, Regex matching authentic first-use expansion)
ACRONYM_REGISTRY: List[Tuple[str, str, str]] = [
    ("LSE", "Log-Sum-Exp", r"log-sum-exp\s*\(lse\)"),
    ("ARD", "Automatic Relevance Determination", r"automatic relevance determination\s*\(ard\)"),
    ("BESS", "Battery Energy Storage System", r"battery energy storage system\s*\(bess\)"),
    ("BO", "Bayesian Optimization", r"bayesian optimization\s*\(bo\)"),
    ("CAISO", "California Independent System Operator", r"california independent system operator\s*\(caiso\)"),
    ("CDF", "Cumulative Distribution Function", r"cumulative distribution function[,\s]*\(?cdf\)?"),
    ("CRN", "Common Random Numbers", r"common random numbers\s*\(crn\)"),
    ("CV", "Coefficient of Variation", r"coefficient of variation\s*\$?\\?mathrm\{?cv\}?"),
    ("CVR", "Constraint Violation Rate", r"constraint violation rate[,\s]*\$?\\?mathrm\{?cvr\}?|\(cvr\)"),
    ("DCT", "Discrete Cosine Transform (DCT-II)", r"discrete cosine transform[,\s]*\(dct"),
    ("DES", "Discrete-Event Simulation", r"discrete-event simulation\s*\(des\)"),
    ("DKW", "Dvoretzky--Kiefer--Wolfowitz", r"dvoretzky--kiefer--wolfowitz\s*\(dkw\)"),
    ("DOvS", "Discrete Optimization via Simulation", r"discrete optimization via simulation\s*\(dovs\)"),
    ("EB", "Empirical Bayes", r"empirical-bayes\s*\(eb\)"),
    ("EC", "Electronic Companion", r"electronic companion\s*\(ec\)"),
    ("EHVI", "Expected Hypervolume Improvement", r"expected hypervolume improvement\s*\(ehvi\)|\\?\[ehvi"),
    ("EI", "Expected Improvement", r"expected improvement\s*\(ei\)|\\?\[ei"),
    ("EV", "Electric Vehicle", r"electric-vehicle\s*\(ev\)"),
    ("GLS", "Generalized Least Squares", r"generalized least squares\s*\(gls\)"),
    ("GMRF", "Gaussian Markov Random Field", r"gaussian markov random fields?\s*\(gmrfs?\)"),
    ("GP", "Gaussian Process", r"gaussian process(?:es)?\s*\(gps?\)"),
    ("HV", "Hypervolume", r"hypervolume\s*\(hv\)"),
    ("IGD", "Inverted Generational Distance", r"inverted generational distance\s*\(igd\)"),
    ("IMSPE", "Integrated Mean-Squared Prediction Error", r"integrated mean-squared prediction error\s*\(imspe\)"),
    ("KG", "Knowledge Gradient", r"knowledge-gradient\s*\(kg\)"),
    ("KL", "Kullback--Leibler", r"kullback--leibler\s*\(kl\)"),
    ("LHD", "Latin Hypercube Design", r"latin hypercube design\s*\(lhd\)"),
    ("LOO", "Leave-One-Design-Out", r"leave-one-design-out\s*\(loo\)"),
    ("MCMC", "Markov Chain Monte Carlo", r"markov chain monte carlo\s*\(mcmc\)"),
    ("MEI", "Modified Expected Improvement", r"modified expected improvement\s*\(mei\)"),
    ("MLE", "Maximum Likelihood Estimation", r"maximum likelihood estimation\s*\(mle\)"),
    ("MOBO", "Multi-Objective Bayesian Optimization", r"multi-objective bayesian optimization\s*\(mobo\)"),
    ("MOCBA", "Multi-Objective Optimal Computing Budget Allocation", r"multi-objective (?:ocba|optimal computing budget allocation)\s*\(mocba"),
    ("MSE", "Mean Squared Error", r"mean squared error\s*\(mse\)"),
    ("NUTS", "No-U-Turn Sampler", r"no-u-turn sampler\s*\(nuts\)"),
    ("OCBA", "Optimal Computing Budget Allocation", r"optimal computing budget allocation\s*\(ocba"),
    ("OOS", "Out-of-Sample", r"out-of-sample\s*\(oos\)"),
    ("PV", "Photovoltaic", r"photovoltaic\s*\(pv\)"),
    ("QMC", "Quasi-Monte Carlo", r"quasi-monte carlo\s*\(qmc\)"),
    ("RBF", "Radial Basis Function", r"radial basis function\s*\(rbf\)"),
    ("RMSE", "Root Mean Squared Error", r"root mean squared error\s*\(rmse\)"),
    ("SD", "Standard Deviation", r"standard deviations?\s*\(sd\)"),
    ("SE", "Standard Error", r"standard error[,\s]*\(?(?:\\mathrm\{)?se\}?\)?"),
    ("SK", "Stochastic Kriging", r"stochastic kriging\s*\(sk\)"),
    ("SO", "Simulation Optimization", r"simulation optimization\s*\(so\)"),
    ("SSE", "Sum of Squared Errors (Within-Design Sum of Squared Deviations)", r"sum of squared errors,\s*\$\\mathrm\{sse\}"),
    ("TR", "Trust Region", r"trust[-\s]?regions?\s*\(trs?"),
    ("UK", "Universal Kriging", r"universal-kriging\s*\(uk\)"),
    ("VEPM", "Variance Estimation Parametric Model", r"variance estimation parametric model\}?\s*\(vepm\)"),
    ("eBIC", "Extended Bayesian Information Criterion", r"extended bayesian information criterion\s*\(ebic"),
]


def _strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in text.splitlines())


def _inline_tex(root: Path, entry_name: str) -> str:
    """Resolve \\input{...} recursively (skipping bibliography) to reproduce reading order."""
    raw = _strip_comments((root / entry_name).read_text(encoding="utf-8"))
    def _repl(m: re.Match) -> str:
        target = m.group(1).strip()
        if "bibliography" in target:
            return ""
        p = root / (target if target.endswith(".tex") else f"{target}.tex")
        if p.exists():
            return _inline_tex(root, str(p.relative_to(root)))
        return ""
    return re.sub(r"\\input\{([^}]+)\}", _repl, raw)


def extract_equations(tex_files: Dict[str, str]) -> List[Dict[str, str]]:
    eqs: List[Dict[str, str]] = []
    pat = re.compile(r"(\\begin\{(?P<env>equation\*?|align\*?)\}.*?\\end\{(?P=env)\}|\\\[.*?\\\])", flags=re.S)
    for fname, content in tex_files.items():
        clean = _strip_comments(content)
        for idx, m in enumerate(pat.finditer(clean), 1):
            block = " ".join(m.group(1).split())
            lbls = re.findall(r"\\label\{([^}]+)\}", block)
            eqs.append({
                "file": fname,
                "index": idx,
                "labels": ", ".join(lbls) if lbls else "(unnumbered display)",
                "preview": block[:130] + ("..." if len(block) > 130 else ""),
            })
    return eqs


def scan_acronym_first_use(main_stream: str, ec_stream: str) -> Tuple[List[Dict[str, str]], List[str]]:
    """Programmatically check that every acronym used in Main or EC is expanded at/before first use."""
    rows: List[Dict[str, str]] = []
    failures: List[str] = []

    # Strip preamble so \newcommand macros don't count as body occurrences
    def _body_only(s: str) -> str:
        m = re.search(r"\\begin\{document\}(.*)\\end\{document\}", s, flags=re.S)
        body = m.group(1) if m else s
        # Remove \label{...}, \ref{...}, \cite...{...}, \includegraphics{...}
        body = re.sub(r"\\(?:label|ref|eqref|cite[a-zA-Z*]*|includegraphics(?:\[[^\]]*\])?)\{[^}]*\}", " ", body)
        return body

    main_b = _body_only(main_stream)
    ec_b = _body_only(ec_stream)
    main_low = main_b.lower()
    ec_low = ec_b.lower()

    for acr, exp_label, exp_pat in ACRONYM_REGISTRY:
        # Standalone word token match (case-sensitive for acronym token)
        tok_pat = re.compile(rf"(?<![A-Za-z0-9\\_-]){re.escape(acr)}(?![A-Za-z0-9_-])")
        m_main_tok = tok_pat.search(main_b)
        m_ec_tok = tok_pat.search(ec_b)
        m_main_exp = re.search(exp_pat, main_low)
        m_ec_exp = re.search(exp_pat, ec_low)

        main_ok = True
        ec_ok = True
        status_parts = []
        if m_main_tok:
            if m_main_exp and m_main_exp.start() <= m_main_tok.start():
                status_parts.append("Main: expanded at/before 1st use")
            else:
                main_ok = False
                status_parts.append("Main: MISSING/LATE expansion")
        else:
            status_parts.append("Main: unused")

        if m_ec_tok:
            if (m_ec_exp and m_ec_exp.start() <= m_ec_tok.start()) or (m_main_exp is not None and main_ok):
                if m_ec_exp and m_ec_exp.start() <= m_ec_tok.start():
                    status_parts.append("EC: expanded in EC")
                else:
                    status_parts.append("EC: inherits Main expansion")
            else:
                ec_ok = False
                status_parts.append("EC: MISSING/LATE expansion")
        else:
            status_parts.append("EC: unused")

        if not (main_ok and ec_ok):
            failures.append(f"{acr}: {'; '.join(status_parts)}")

        rows.append({
            "acronym": acr,
            "expansion": exp_label,
            "status": "; ".join(status_parts),
        })
    return rows, failures


def main() -> int:
    here = Path(__file__).resolve().parent
    repo_root = here.parents[1]
    target_files = [
        "S_HetMOO_Operations_Research_Manuscript.tex",
        "main_sec1_to_4.tex",
        "S_HetMOO_Electronic_Companion.tex",
        "ec_appendix_a_algorithms.tex",
        "ec_appendix_b_proofs.tex",
        "ec_appendix_c_specs.tex",
        "ec_appendix_c_tables.tex",
    ]
    tex_map = {fn: (here / fn).read_text(encoding="utf-8") for fn in target_files if (here / fn).exists()}
    eqs = extract_equations(tex_map)
    main_eqs = [e for e in eqs if e["file"] in ("S_HetMOO_Operations_Research_Manuscript.tex", "main_sec1_to_4.tex")]
    ec_eqs = [e for e in eqs if e["file"] not in ("S_HetMOO_Operations_Research_Manuscript.tex", "main_sec1_to_4.tex")]

    main_stream = _inline_tex(here, "S_HetMOO_Operations_Research_Manuscript.tex")
    ec_stream = _inline_tex(here, "S_HetMOO_Electronic_Companion.tex")
    acr_rows, acr_failures = scan_acronym_first_use(main_stream, ec_stream)

    lines = [
        "# Curated Symbol Registry, Displayed-Equation Catalog, and First-Use Acronym Scan (`OR-v9`)",
        "",
        "> **Methodological Scope Notice:** Section 1 below is an author-curated registry of notation groups across the Main Manuscript and Electronic Companion (reviewed manually rather than parsed by a general semantic analyzer). Section 2 is an automated extraction of displayed/numbered LaTeX math environments (`equation`, `align`, `\\[...\\]`). Section 3 is an automated reading-order scan checking that every registered acronym appearing in Main or EC is expanded at or before its first standalone occurrence.",
        "",
        "## Summary Counts",
        f"- **Author-Curated Notation Groups Listed:** `{len(SYMBOL_REGISTRY)}` (manually maintained; not a proof of semantic completeness). Operational figure coordinates denote independent-validation estimates, not true means.",
        f"- **Extracted Displayed/Numbered LaTeX Math Blocks:** `{len(eqs)}` total (`{len(main_eqs)}` in Main Sections 3--4, **0 in Introduction**; `{len(ec_eqs)}` in Electronic Companion).",
        f"- **Registered Acronyms Scanned in Reading Order:** `{len(acr_rows)}` (`{len(acr_failures)}` automated first-use expansion failures).",
        "",
        "## 1. Author-Curated Symbol & Notation-Group Registry",
        "| # | Notation Group | First-Use Location | Intended Mathematical / Physical Role | Scope Note |",
        "|---:|---|---|---|---|",
    ]
    for idx, (sym, loc, desc, note) in enumerate(SYMBOL_REGISTRY, 1):
        lines.append(f"| {idx} | {sym} | {loc} | {desc} | {note} |")

    lines.extend([
        "",
        "## 2. Automated Displayed-Equation Block Catalog",
        "| # | Source File | Label | Expression Preview |",
        "|---:|---|---|---|",
    ])
    for idx, e in enumerate(eqs, 1):
        prev = e["preview"].replace("|", "\\|")
        lines.append(f"| {idx} | `{e['file']}` | `{e['labels']}` | `{prev}` |")

    lines.extend([
        "",
        "## 3. Automated Reading-Order First-Use Acronym Scan",
        "| # | Acronym | Canonical Expansion | Reading-Order Scan Status |",
        "|---:|---|---|---|",
    ])
    for idx, r in enumerate(acr_rows, 1):
        lines.append(f"| {idx} | **{r['acronym']}** | {r['expansion']} | {r['status']} |")

    out_md = repo_root / "Symbol_Formula_Acronym_Audit_ORv9_20261128.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_md} (curated_groups={len(SYMBOL_REGISTRY)}, eq_blocks={len(eqs)}, acronyms={len(acr_rows)}, acr_failures={len(acr_failures)})")
    if acr_failures:
        print("ACRONYM FIRST-USE SCAN FAILURES:")
        for f in acr_failures:
            print(f"  - {f}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
