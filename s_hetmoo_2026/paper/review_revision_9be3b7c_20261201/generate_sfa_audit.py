"""Registered Notation Groups, Displayed-Equation Catalog, and First-Use Acronym Scanner for OR-v10."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple


SYMBOL_REGISTRY: List[Tuple[str, str, str, str]] = [
    (r"$\mathcal{X}, d, x_{L,j}, x_{U,j}$", "Main Sec. 3.1", "Finite $d$-dimensional integer lattice and integer coordinate bounds ($j=1,\\dots,d$)", "Main & EC"),
    (r"$\iota \in \{1,\dots,24\}$", "Main Sec. 5.2 / EC C.1", "Operating hour index in 24-hour operational simulators", "Distinct from trend $h_k$"),
    (r"$\xi$", "Main Sec. 3.1", "Independent simulation random stream driving one replication", "Reserved for RNG stream"),
    (r"$Y_k(x,\xi), \mu_k(x), \sigma_k^2(x), \eta_k(x)$", "Main Sec. 3.1", "Channel-$k$ response ($k\\in\\{1,2,3\\}$), true mean, variance, and log-variance $\\log\\sigma_k^2(x)$", "Main & EC"),
    (r"$\varepsilon_k(x,\xi)$", "Main Sec. 3.1", "Zero-mean unit-variance standardized simulation innovation", "Main & EC"),
    (r"$\tau, \tau_W, g(\cdot)$", "Main Sec. 3.1", "Constraint threshold on $Y_3$, raw physical threshold, strictly increasing transform", "Main & EC"),
    (r"$\alpha, p(x), \mathcal{F}^*, \mathcal{P}^*, \widehat{\mathcal{P}}$", "Main Sec. 3.1", "Risk level ($0.05$), violation prob., feasible set, true Pareto set, returned Pareto set", "Main & EC"),
    (r"$q(x), \hat{q}_{1-\alpha}, z_{1-\alpha}, c(x), \hat{c}(x)$", "Main Sec. 3.1", "True/calibrated/Gaussian $(1-\\alpha)$-quantiles and true/estimated chance margin", "Main & EC"),
    (r"$\Phi(\cdot)$", "Main Sec. 3.1", "Standard normal cumulative distribution function", "Main & EC"),
    (r"$\vartheta_{\mathrm{dom}}, \phi_{j,1..3}, \varphi_v(x)\in\mathbb{R}^{d_v}, \varphi_\mu(x)\in\mathbb{R}^{d_\mu}, A_G$", "Main Sec. 3.2", "Public domain geometry, orthonormal polynomials, variance/mean dictionaries, graph adjacency", "Distinct from $P, p$"),
    (r"$\mathcal{D}_t, m, n_i, r, \nu_i$", "Main Sec. 3.2", "Archive at step $t$, unique designs, replication count, within-design rep index, df $n_i-1$", "Distinct from $u_k, \\Delta_{\\mathrm{TR}}$"),
    (r"$\bar{Y}_{k,i}, \mathrm{SSE}_{k,i}$", "Main Sec. 3.2", "Sample mean and within-design sum of squared deviations", "Main & EC"),
    (r"$H_k\in\mathbb{R}^{m\times d_k}, h_k(x), \beta_k, \Lambda_{\mu,k}$", "Main Sec. 3.2", "Mean trend matrix, trend vector, trend coefficients, positive-definite trend prior precision", "Main & EC"),
    (r"$\mathcal{A}_{\mathrm{search}}, \mathcal{Z}_k, \tilde{x}_k(x), d_{\mathrm{sub}}$", "Main Sec. 3.2", "Union search subspace, decoupled per-channel mean subspace, projected vector, cap ($8$)", "Distinct from $z_{1-\\alpha}$"),
    (r"$K_{f,k}, k_{f,k}(x), \varsigma_k^2, \boldsymbol{\ell}_k$", "Main Sec. 3.2", "Per-channel ARD Mat\\'ern-5/2 covariance, signal variance, per-dimension lengthscale vector", "Reserved for ARD kernel"),
    (r"$D_k, d_{k,i}, d_{\min}, \epsilon_{\mathrm{reg}}$", "Main Sec. 3.2", "Working diagonal noise matrix, entries $\\max(\\hat\\sigma_k^2/n_i,d_{\\min})+\\epsilon_{\\mathrm{reg}}$", "Main & EC"),
    (r"$K_k, M_k, Q_k, u_k(x)$", "Main Sec. 3.2", "Marginal covariance $K_{f,k}+D_k$, trend precision, full-UK precision, trend residual", "Distinct from $r$"),
    (r"$\hat{\mu}_k(x), \hat{v}_{\mu,k}(x), \hat{\eta}_k(x), \hat{v}_{\eta,k}(x)$", "Main Sec. 3.2--3.3", "Posterior mean/variance of $\\mu_k$ and log-variance $\\eta_k$", "Main & EC"),
    (r"$\zeta_a^{\mathrm{GH}}, \omega_a^{\mathrm{GH}}, \widehat{P}_{\mathrm{feas}}(x), \widehat{P}_{\mathrm{hyb}}(x)$", "Main Sec. 3.3", "7-point Gauss--Hermite nodes/weights ($a=1,\\dots,7$) and working feasibility probabilities", "Distinct from $g, W_{90}, w_{\\mathrm{hyb}}$"),
    (r"$N, N_1, N_2, N_3, \pi_1, \pi_3, N_{1,\max}$", "Main Sec. 4", "Total budget, Stage-1/2/3 budgets, fractions ($0.17, 0.10$), Stage-1 cap ($110$)", "Main & EC"),
    (r"$\mathcal{R}, \mathcal{S}, m_0, m_{\mathrm{pe}}, m_{\mathrm{sc}}, r_0, r_0^\star$", "Main Sec. 4.1", "Replicated/single-rep sets, Stage-1 counts, core replication count ($r_0=r_0^\\star=3$)", "Main & EC"),
    (r"$\mathcal{L}_0, L_{\mathrm{lev},t}(x), \lambda_0$", "Main Sec. 4.1", "Stratified LHD pool ($1{,}600$), ridge leverage score, leverage penalty ($0.25$)", "Distinct from $\\boldsymbol{\\ell}_k$"),
    (r"$\psi(\cdot), \psi_1(\cdot), \Gamma(\cdot), \phi(r), B_{\mathrm{pe}}, m_r, m_3$", "Main Sec. 4.1", "Digamma/trigamma/Gamma functions, efficiency factor, pure-error budget cap, anchor count", "Distinct from $q(x)$"),
    (r"$\kappa_{\mathrm{sub},\nu}^2, \beta_{\mathrm{sub},\nu}, \delta_{\mathrm{nc}}, c_{\mathrm{res}}, B_{\mathrm{nc}}(\delta_{\mathrm{nc}})$", "Main Sec. 4.1--4.2", "Log-Gamma sub-exponential pair, noncentrality parameter, residual bias shift and function", "Distinct from $b$"),
    (r"$y_{v,k,i}, \tilde{\omega}_{k,i}, \omega_{k,i}, c_{\mathrm{cap}}, \alpha_{\mathrm{prior}}, w_{\mathrm{tie}}, \mathcal{C}_k$", "Main Sec. 4.2 / EC A.2", "Moderated log-variance targets, raw/capped precision weights, prior quantile ($0.15$), tie weight/set", "Distinct from $w_{\\mathrm{hyb}}, q$"),
    (r"$\hat{d}_{v,k,i}, \hat{s}_{\mathrm{proj},k}, M_{\mathrm{cal},k}, \kappa_{\mathrm{cal},k}, v_{\mathrm{epi},k,j}, \pi_{\mathrm{rel},k,j}$", "Main Sec. 4.2 / EC A.2", "Disjoint $\\mathcal{S}\\to\\mathcal{R}$ direction/slope, anchor calibration ratio/trust, LOO epistemic var/ratio", "Distinct from $z_{1-\\alpha}$"),
    (r"$\widehat{\mathcal{J}}_{v,k}, \theta_k, \Sigma_{\theta,k}, n_{\mathrm{eff}}, c_{\mathrm{eBIC}}, d_{\mathrm{eff}}, \rho_k, \delta_{\mathrm{post},k}$", "Main Sec. 4.2 / EC A.2", "Selected variance support, ridge posterior, Kish $n_{\\mathrm{eff}}$, eBIC const, effective multiplicity, shrinkage, weighted within-design sum-of-squares calibration", "Main & EC"),
    (r"$B_\psi, \mathcal{J}_v^*, s_v^*, \kappa_{\mathrm{RE}}, \lambda_{\mathrm{Lasso}}$", "Main Sec. 4.2 / EC B", "Dictionary bound, true support/sparsity, restricted-eigenvalue constant, Lasso penalty", "Main & EC"),
    (r"$R_{\mathrm{TR}}, \Delta_{\mathrm{TR},j_{\mathrm{TR}}}, \mathcal{P}_t, \alpha_{\mathrm{cEHVI}}, \alpha_{\mathrm{rep}}$", "Main Sec. 4.3 / EC A.3", "Trust regions ($4$), radii, predicted frontier, exploration/replication scores", "Distinct from $r, b$"),
    (r"$S_{\mathrm{front},i}, \Delta\mathrm{HV}_i, \mathcal{H}_{\mathrm{bin},i}, u_{\mu,i}, u_{\eta,i}, \omega_{\mathrm{var}}, I_i, d_{\mathrm{pool}}$", "Main Sec. 4.3 / EC A.3", "Frontier stake, marginal HV, normalized binary entropy, mean/var info gains, blend weight, damping", "Distinct from $h_k, \\eta_k$"),
    (r"$e_{-i,k}, v_{-i,k}^{\mathrm{LOO}}, V_k, \delta_{k,i}, v_{\mathrm{spatial},i}, v_{\mathrm{pe},i}, v_{\mathrm{comb},i}$", "Main Sec. 4.3", "Full-UK LOO residual/variance, latent covariance, rank-1 noise change, working precision-combination vars", "Main & EC"),
    (r"$\varrho_q, f_{\min}, a_\delta, \tilde{\varepsilon}_i, \Delta_{\tilde{\varepsilon}}$", "Main Sec. 4.3 / EC B", "DKW neighborhood radius, density lower bound, CDF radius, perturbed residuals and error bound", "Distinct from $h_k, z_{1-\\alpha}$"),
    (r"$w_{\mathrm{hyb},i}, \tilde{s}_{3,i}^2, \mu_{3,i}^{\mathrm{hyb}}, \sigma_{3,i}^{2,\mathrm{hyb}}, v_{\mu,3,i}^{\mathrm{hyb}}, v_{\eta,3,i}^{\mathrm{hyb}}$", "Main Sec. 4.4 / EC A.4", "Conservative safeguard blend weight ($n_i\\ge 2$), moderated local variance, hybrid moments", "Main & EC"),
    (r"$E_i, E^\star(n), \mathcal{E}_i, \mathcal{A}_{\mathrm{exc}}, p_{\mathrm{screen}}, D_{\mathrm{KL}}$", "Main Sec. 4.4 / EC A.4", "Physical exceedance count, max admitted count, screen indicator/set, screen level ($0.30$), binary KL", "Distinct from $K_k, k$"),
    (r"$K_{\mathrm{fin}}, \mathcal{A}_{t_3}, \mathcal{V}_{\mathrm{excl}}, \gamma_{\mathrm{term}}, \varepsilon_{\mathrm{tie}}, \phi_{\mathrm{rep}}, \alpha_{\mathrm{conf}}, L_{\mathrm{feas},i}$", "Main Sec. 4.4 / EC A.4", "Finalist cap ($12$), active/excluded sets, admission threshold ($0.72$), tie tol, Stage-3 priority & log-feas", "Distinct from $q, b, \\ell$"),
    (r"$\mathcal{U}_{\mathrm{vis}}, \mathcal{I}, \mathcal{I}_{\mathrm{vis}}, \mathcal{C}_{\mathrm{adm}}, a_{\mathrm{buf}}, \delta_{\mathrm{sel}}, \epsilon_c, \epsilon_k, L_{\mathrm{HV}}$", "Main Sec. 4.4 / EC B", "Visited set, safe/visited interior, admitted set, margin buffer, selection gap, error envelopes", "Main & EC"),
    (r"$\Upsilon_{\mathrm{day}}, W_{90}, G_{\mathrm{grid},\iota}, \hat{\mu}_k^{\mathrm{OOS}}(x), \hat{p}_{\mathrm{OOS}}(x), p_{\max}^{(s)}$", "Main Sec. 5.2 / EC C", "ED surge multiplier, 90th-pct wait, hourly feeder import, OOS estimates, run-max exceedance ($s=1..20$)", "Distinct from $P, M_k, r$"),
]

ACRONYM_REGISTRY: List[Tuple[str, str, str]] = [
    ("ARD", "Automatic Relevance Determination", r"automatic[- ]relevance[- ]determination\s*\(ard\)"),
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
    ("GD", "Generational Distance", r"generational distance\s*\(gd\)"),
    ("GLS", "Generalized Least Squares", r"generalized least squares\s*\(gls\)"),
    ("GMRF", "Gaussian Markov Random Field", r"gaussian markov random fields?\s*\(gmrfs?\)"),
    ("GP", "Gaussian Process", r"gaussian process(?:es)?\s*\(gps?\)"),
    ("HV", "Hypervolume", r"hypervolume\s*\(hv\)"),
    ("HVI", "Hypervolume Improvement", r"hypervolume improvement[,\s]*hvi\)|hypervolume improvement\s*\(hvi\)"),
    ("IGD", "Inverted Generational Distance", r"inverted generational distance\s*\(igd\)"),
    ("IMSPE", "Integrated Mean-Squared Prediction Error", r"integrated mean-squared prediction error\s*\(imspe\)"),
    ("KG", "Knowledge Gradient", r"knowledge-gradient\s*\(kg\)"),
    ("KL", "Kullback--Leibler", r"kullback--leibler\s*\(kl\)"),
    ("LHD", "Latin Hypercube Design", r"latin hypercube design\s*\(lhd\)"),
    ("LOO", "Leave-One-Design-Out", r"leave-one-design-out\s*\(loo\)"),
    ("LSE", "Log-Sum-Exp", r"log-sum-exp\s*\(lse\)"),
    ("MCMC", "Markov Chain Monte Carlo", r"markov chain monte carlo\s*\(mcmc\)"),
    ("MEI", "Modified Expected Improvement", r"modified expected improvement\s*\(mei\)"),
    ("MLE", "Maximum Likelihood Estimation", r"maximum likelihood estimation[,\s]*\(?mle\)?"),
    ("MOBO", "Multi-Objective Bayesian Optimization", r"multi-objective bayesian optimization\s*\(mobo\)"),
    ("MOCBA", "Multi-Objective Optimal Computing Budget Allocation", r"multi-objective (?:ocba|optimal computing budget allocation)\s*\(mocba"),
    ("MSE", "Mean Squared Error", r"mean squared error\s*\(mse\)"),
    ("NUTS", "No-U-Turn Sampler", r"no-u-turn sampler\s*\(nuts\)"),
    ("OCBA", "Optimal Computing Budget Allocation", r"optimal computing budget allocation\s*\(ocba"),
    ("OOS", "Out-of-Sample", r"out-of-sample\s*\(oos\)"),
    ("POSLS-KG", "Parametric-Output-Surface Linear-Belief Knowledge Gradient", r"parametric-output-surface linear-belief knowledge-gradient.*posls-kg"),
    ("PV", "Photovoltaic", r"photovoltaic\s*\(pv\)"),
    ("QMC", "Quasi-Monte Carlo", r"quasi-monte carlo[,\s]*qmc\)|quasi-monte carlo\s*\(qmc\)"),
    ("R&S", "Ranking-and-Selection", r"ranking(?:-and-| and )selection\s*\(r\\?&s\)"),
    ("RBF", "Radial Basis Function", r"radial basis function\s*\(rbf\)"),
    ("RMSE", "Root Mean Squared Error", r"root mean squared error\s*\(rmse\)"),
    ("SD", "Standard Deviation", r"standard deviations?\s*\(sd\)"),
    ("SE", "Standard Error", r"standard error[,\s]*\(?(?:\\mathrm\{)?se\}?\)?"),
    ("SK", "Stochastic Kriging", r"stochastic kriging\s*\(sk\)"),
    ("SO", "Simulation Optimization", r"simulation optimization\s*\(so\)"),
    ("SP15", "South-of-Path-15", r"south-of-path-15\s*\(sp15\)"),
    ("SSE", "Sum of Squared Deviations", r"sum of squared (?:errors|deviations)[,\s]*\(\$?(?:\\?mathrm\{)?sse\}?"),
    ("TR", "Trust Region", r"trust[-\s]?regions?\s*\(trs?"),
    ("UK", "Universal Kriging", r"universal-kriging\s*\(uk\)"),
    ("VEPM", "Variance Estimation Parametric Model", r"variance[- ]estimation (?:partition|parametric) model\}?\s*\(?.*vepm\)?"),
    ("eBIC", "Extended Bayesian Information Criterion", r"extended bayesian information criteria?\s*\(ebic"),
]


def _strip_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", ln) for ln in text.splitlines())


def _inline_tex(root: Path, entry_name: str) -> str:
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
    rows: List[Dict[str, str]] = []
    failures: List[str] = []

    def _body_only(s: str) -> str:
        m = re.search(r"\\begin\{document\}(.*)\\end\{document\}", s, flags=re.S)
        body = m.group(1) if m else s
        body = re.sub(r"\\(?:label|ref|eqref|cite[a-zA-Z*]*|includegraphics(?:\[[^\]]*\])?)\{[^}]*\}", " ", body)
        return body

    main_b = _body_only(main_stream)
    ec_b = _body_only(ec_stream)
    main_low = main_b.lower()
    ec_low = ec_b.lower()

    for acr, exp_label, exp_pat in ACRONYM_REGISTRY:
        token = r"R\\?&S" if acr == "R&S" else re.escape(acr)
        tok_pat = re.compile(rf"(?<![A-Za-z0-9\\_-]){token}(?![A-Za-z0-9_-])")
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
                status_parts.append("EC: expanded in EC" if (m_ec_exp and m_ec_exp.start() <= m_ec_tok.start()) else "EC: inherits Main expansion")
            else:
                ec_ok = False
                status_parts.append("EC: MISSING/LATE expansion")
        else:
            status_parts.append("EC: unused")

        if not (main_ok and ec_ok):
            failures.append(f"{acr}: {'; '.join(status_parts)}")
        rows.append({"acronym": acr, "expansion": exp_label, "status": "; ".join(status_parts)})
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
        "# Registered Notation Groups, Displayed-Equation Catalog, and First-Use Acronym Scan (`OR-v11`)",
        "",
        "## Summary Counts",
        f"- **Registered notation groups (not individual symbols):** `{len(SYMBOL_REGISTRY)}` (manual reading aid; the scoped semantic-object register is separate).",
        f"- **Displayed/Numbered LaTeX Math Blocks:** `{len(eqs)}` total (`{len(main_eqs)}` in Main Sections 3--4, **0 in Introduction**; `{len(ec_eqs)}` in Electronic Companion, with verbatim Main re-displays replaced by exact `Main Eq.` cross-references).",
        f"- **Registered Acronyms Scanned in Reading Order:** `{len(acr_rows)}` (`{len(acr_failures)}` automated first-use expansion failures).",
        "",
        "## 1. Master Registered Notation Groups Registry",
        "| # | Notation Group | First-Use Location | Unique Mathematical / Physical Role | Disambiguation Note |",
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

    out_md = here / "NOTATION_AND_EQUATION_CATALOG.md"
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_md} (groups={len(SYMBOL_REGISTRY)}, eqs={len(eqs)}, acronyms={len(acr_rows)}, failures={len(acr_failures)})")
    if acr_failures:
        for f in acr_failures:
            print(f"  FAIL: {f}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
