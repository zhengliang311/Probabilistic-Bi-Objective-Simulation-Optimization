"""Compressed universal kriging with a Fisher–Laplace GP for log noise variance."""

from dataclasses import dataclass

import numpy as np
from scipy.fft import dct
from scipy.linalg import cholesky, cho_solve, solve_triangular
from scipy.linalg.blas import dtrmm
from scipy.linalg.lapack import dpotri, dsygst, dtrtri
from scipy.optimize import minimize, minimize_scalar
from scipy.spatial.distance import cdist


def transform_basis(U, basis):
    U = np.asarray(U, dtype=float)
    return U if basis == "box" else dct(U - 0.5, type=2, norm="ortho")


def _radius(A, B, phi):
    scale = phi * np.sqrt(5.)
    return cdist(A * scale, B * scale)


def matern52(A, B, phi):
    r = _radius(A, B, phi)
    k = r * r
    k *= 1/3
    k += r
    k += 1
    np.negative(r, out=r)
    k *= np.exp(r, out=r)
    return k


def _factor(K, noise):
    C = K.copy(order="F")
    C.flat[::len(C) + 1] += noise
    return cholesky(C, lower=True, overwrite_a=True, check_finite=False)


def _likelihood(n, sse, eta, logdet, denom, quad):
    # The orthogonal contrast transform contributes log(n_i) per design.
    pe = ((n - 1) @ eta + sse @ np.exp(-eta) + np.log(n).sum())
    return -0.5 * (pe + logdet + np.log(denom) + quad)


def _reml_precision(K, noise, ybar):
    """Return the intercept-projected precision, Py and REML contractions."""
    L = _factor(K, noise)
    logdet = 2 * np.log(L.diagonal()).sum()
    tri, _ = dpotri(L, lower=True, overwrite_c=True)
    P = tri + tri.T
    np.fill_diagonal(P, tri.diagonal())
    h = P.sum(axis=0)
    denom = h.sum()
    y = ybar - (h @ ybar) / denom
    a = P @ y
    P -= np.outer(h / denom, h)
    return P, a, logdet, denom, y @ a


def reml_value_gradient(theta, Z, n, ybar, sse, eta, jitter=0.):
    """Return REML and derivatives in log kernel parameters and site log variances.

    Only the universal Gaussian normalizing constant is omitted. With r = sqrt(5)
    times the ARD distance, dK/d log phi_j is proportional to (Z_ij-Z_lj)^2.
    A graph Laplacian contraction avoids an m by m by d derivative tensor.
    """
    sf, sl, *weights = np.exp(theta)
    phi = np.asarray(weights)
    X = Z - Z.mean(axis=0)
    r = _radius(X, X, phi)
    e = sf * np.exp(-r)
    radial = (1 + r + r*r/3) * e
    linear = (sl / X.shape[1]) * (X @ X.T)
    lam = np.exp(eta) / n
    P, a, logdet, denom, quad = _reml_precision(radial + linear, lam + jitter, ybar)
    ell = _likelihood(n, sse, eta, logdet, denom, quad)
    D = 0.5 * (np.outer(a, a) - P)
    g_eta = D.diagonal() * lam + 0.5 * (sse * np.exp(-eta) - n + 1)
    g_sf = np.einsum("ij,ij", D, radial)
    g_sl = np.einsum("ij,ij", D, linear)
    D *= (1 + r) * e
    lap_x = D.sum(axis=1)[:, None] * X - D @ X
    g_phi = -(10/3) * phi**2 * np.sum(X * lap_x, axis=0)
    return ell, np.r_[g_sf, g_sl, g_phi], g_eta


def variance_likelihood(eta, n, sse, ybar, K_mean, jitter=0.):
    """Exact compressed REML, score and expected information at fixed mean kernel."""
    lam = np.exp(eta) / n
    P, a, logdet, denom, quad = _reml_precision(K_mean, lam + jitter, ybar)
    ll = _likelihood(n, sse, eta, logdet, denom, quad)
    g = 0.5 * (sse * np.exp(-eta) - (n - 1) + lam * (a*a - P.diagonal()))
    information = np.square(P)
    information *= lam
    information *= (0.5 * lam)[:, None]
    information.flat[::len(n)+1] += 0.5 * (n - 1)
    return ll, g, information, P, a


def _gain_bound(eta, change, n, sse, P, a, Q, b, penalty_change):
    """Lower bound the REML gain without subtracting nearly equal log likelihoods.

    For a diagonal change D, the exact decrease in the quadratic is a' D b.
    For each eigenvalue t of sqrt(P) D sqrt(P), 1+t >= exp(min(0, min(change)))
    and t-log(1+t) >= min(1,1+t) t^2 / (2(1+t)). The sum of t^2/(1+t)
    is tr((P-Q) D), where Q is the new projected precision.
    """
    d = np.exp(eta) / n * np.expm1(change)
    correction = 0.5 * np.exp(min(0., change.min())) * (P.diagonal() - Q.diagonal())
    pure = (n - 1) @ change + (sse * np.exp(-eta)) @ np.expm1(-change)
    return 0.5 * (d @ (a*b - P.diagonal() + correction) - pure) - penalty_change


@dataclass
class VarianceGP:
    eta0: float
    tau2: float
    psi: np.ndarray
    eta: np.ndarray
    evidence: float
    alpha: np.ndarray | None = None
    v: np.ndarray | None = None
    L_eta: np.ndarray | None = None
    L_M: np.ndarray | None = None
    K: np.ndarray | None = None
    log_prior: float = 0.


def _curvature_factor(L_eta, information, mu=0):
    """Factor (1 + mu) I + L_eta.T @ information @ L_eta using its lower triangle."""
    M, _ = dsygst(information.T, L_eta, itype=2, lower=True, overwrite_a=True)
    M.flat[::len(M)+1] += 1 + mu
    return cholesky(M, lower=True, overwrite_a=True, check_finite=False)


def laplace_variance(K, eta0, psi, data, start=None, log_prior=0.):
    """Damped Fisher scoring with Newton acceleration and expected REML curvature."""
    tau2 = K[0, 0]
    L = _factor(K, 1e-10 * tau2)
    v = np.zeros(len(K)) if start is None else start
    eta = eta0 + L @ v
    ll, g, information, P, a = variance_likelihood(eta, *data)
    obj = ll - 0.5 * (v @ v)
    stationary = None
    best_residual = 1e-4

    def remember_trial(x, residual):
        # A line search can discard a more stationary point when the objective
        # gain is lost to roundoff. Compare the two KKT norms in tolerance units.
        nonlocal stationary, best_residual
        white = np.max(np.abs(residual))
        if white < best_residual:
            field = np.max(np.abs(L @ residual))
            if field < 10 * best_residual:
                stationary = x.copy()
                best_residual = max(white, field / 10)

    def observed_information():
        n, sse = data[:2]
        lam = np.exp(eta) / n
        t = lam * a
        observed = P * t
        observed *= t[:, None]
        observed -= information
        observed.flat[::len(n)+1] += sse * np.exp(-eta) - g
        return observed

    def line_search(factor, refine=False):
        nonlocal precision_floor
        step = cho_solve((factor, True), grad, check_finite=False)
        slope = grad @ step
        if not slope > 0:
            return None
        rate = 1.
        while rate > np.finfo(float).eps:
            trial = v + rate * step
            level = eta0 + L @ trial
            if np.max(np.abs(level)) < 700:
                value, score, info, Q, b = variance_likelihood(level, *data)
                new_obj = value - 0.5 * (trial @ trial)
                gain = new_obj - obj
                if refine or rate * slope < 1e-6:
                    gain = _gain_bound(eta, level-eta, *data[:2], P, a, Q, b,
                                       0.5 * ((trial-v) @ (trial+v)))
                sufficient = gain > 0.1 * rate * slope
                if refine:
                    residual = L.T @ score - trial
                    remember_trial(trial, residual)
                    if not sufficient and rate * slope < 1e-9:
                        # A root step can improve both scores even when the
                        # posterior change is indistinguishable from zero.
                        # Cholesky logdet and quadratic forms accumulate roundoff across sites.
                        floor_tol = max(1., len(K)) * np.spacing(max(1., abs(obj), abs(value)))
                        if abs(new_obj - obj) <= floor_tol and abs(gain) <= floor_tol:
                            precision_floor = True
                        sufficient = (np.max(np.abs(residual)) < white and
                                      np.max(np.abs(L @ residual)) < field)
                        if not sufficient:
                            break  # Change curvature instead of shrinking a tiny step.
                if sufficient:
                    return trial, level, new_obj, score, info, Q, b
                if not refine and rate * slope < 1e-6:
                    remember_trial(trial, L.T @ score - trial)
            rate *= 0.5
        return None

    for iteration in range(100):
        grad = L.T @ g - v
        if np.max(np.abs(grad)) < 1e-6:
            alpha = solve_triangular(L, v, trans=1, lower=True, check_finite=False)
            if np.max(np.abs(g - alpha)) < 1e-5 and np.max(np.abs(L @ grad)) < 1e-5:
                L_M = _curvature_factor(L, information)
                evidence = obj - np.log(L_M.diagonal()).sum() + log_prior
                return VarianceGP(eta0, tau2, psi, eta, evidence, alpha, v, L, L_M, K, log_prior)
        # Start with exact Fisher scoring, M (v_target - v) = L.T g - v.
        # Accelerate slow fixed-point convergence with exact Newton corrections
        # when the observed penalized curvature is positive definite.
        accepted = None
        if iteration:
            try:
                factor = _curvature_factor(L, observed_information())
            except np.linalg.LinAlgError:
                pass
            else:
                accepted = line_search(factor)
        if accepted is None:
            accepted = line_search(_curvature_factor(L, information))
        if accepted is None:
            break
        v, eta, obj, g, information, P, a = accepted

    def negative_posterior(x):
        value, score, *_ = variance_likelihood(eta0 + L @ x, *data)
        residual = L.T @ score - x
        remember_trial(x, residual)
        return 0.5 * (x @ x) - value, -residual

    remember_trial(v, L.T @ g - v)
    opt = minimize(negative_posterior, v, jac=True, method="L-BFGS-B",
                   options={"gtol": 1e-8, "ftol": 0., "maxls": 50})

    def evaluate(x):
        level = eta0 + L @ x
        value, score, info, Q, b = variance_likelihood(level, *data)
        return level, value, score, info, Q, b, L.T @ score - x

    def refinement_step():
        observed = observed_information()
        for mu in (0., 1e-6, 1e-4, 1e-2, 1e-1):
            for curvature in (observed, information):
                try:
                    # dsygst may overwrite its input. Keep both for retries.
                    factor = _curvature_factor(L, curvature.copy(), mu)
                except np.linalg.LinAlgError:
                    continue
                result = line_search(factor, refine=True)
                if result is not None or best_residual < 1e-5:
                    return result
        return None

    # Preserve the original choice for every already-converged solve.
    v = stationary if best_residual < 1e-5 else opt.x
    eta, ll, g, information, P, a, grad = evaluate(v)
    if not (np.max(np.abs(grad)) < 1e-5 and np.max(np.abs(L @ grad)) < 1e-4):
        remember_trial(v, grad)
        if stationary is not None and not np.array_equal(stationary, v):
            v = stationary
            eta, ll, g, information, P, a, grad = evaluate(v)
        obj = ll - 0.5 * (v @ v)
        for _ in range(80):
            white, field = np.max(np.abs(grad)), np.max(np.abs(L @ grad))
            precision_floor = False
            accepted = refinement_step()
            if best_residual < 1e-5:
                break
            if accepted is None:
                # Neither curvature produced a step at any damping shift.
                precision_floor = precision_floor or white < 5e-5
                break
            v, eta, obj, g, information, P, a = accepted
            grad = L.T @ g - v

        # Restore exact, undamped REML quantities at the best KKT iterate.
        if stationary is not None:
            v = stationary
        eta, ll, g, information, _, _, grad = evaluate(v)
        white, field = np.max(np.abs(grad)), np.max(np.abs(L @ grad))
        rms = np.sqrt(np.mean(grad**2))
        converged = white < 1e-5 and field < 1e-4
        at_floor = len(K) >= 200 and precision_floor and white < 5e-5 and field < 5e-4
        if not (rms < 5e-6 and (converged or at_floor)):
            raise ArithmeticError(f"REML Fisher scoring failed (gradient {white:g})")
    # g - L^{-T} v = L^{-T} grad can magnify a small whitened residual.
    alpha = solve_triangular(L, v, trans=1, lower=True, check_finite=False)
    if np.max(np.abs(g - alpha)) >= 1e-5:
        alpha = g
    L_M = _curvature_factor(L, information)
    evidence = ll - 0.5 * (v @ v) - np.log(L_M.diagonal()).sum() + log_prior
    return VarianceGP(eta0, tau2, psi, eta, evidence, alpha, v, L, L_M, K, log_prior)


def _variance_relevance(Z, g, W):
    """One-pass association with linear and quadratic contrasts, independent of f."""
    w = W / W.sum()
    x = Z - w @ Z
    q = x*x - w @ (x*x)
    energy = np.zeros(Z.shape[1])
    for feat in (x, q):
        den = W @ (feat*feat)
        energy += np.divide((g @ feat)**2, den, out=np.zeros_like(den), where=den > 0)
    # Combined marginal associations determine relative inverse length scales.
    return np.sqrt(6.) * energy / max(np.linalg.norm(energy), np.finfo(float).eps)


def _fit_variance(Z, data, hetero, floor):
    n, sse, ybar, K_mean, jitter = data
    # Profile the homogeneous noise without constructing the full precision.
    rhs = np.column_stack((np.ones(len(n)), ybar - ybar.mean()))

    def neg_reml(level):
        L = _factor(K_mean, np.exp(level) / n + jitter)
        h, y = solve_triangular(L, rhs, lower=True, check_finite=False).T
        denom = h @ h
        y = y - h * ((h @ y) / denom)
        return -_likelihood(n, sse, np.full(len(n), level),
                            2 * np.log(L.diagonal()).sum(), denom, y @ y)

    total = sse.sum() + n @ (ybar - np.average(ybar, weights=n))**2
    lo, hi = np.log(floor), np.log(max(floor, total))
    null = minimize_scalar(neg_reml, bounds=(lo, hi), method="bounded", options={"xatol": 1e-9})
    eta0 = null.x
    eta = np.full(len(Z), eta0)
    ll, g, W, _, _ = variance_likelihood(eta, *data)
    best = VarianceGP(eta0, 0., np.zeros(Z.shape[1]), eta, ll)
    if not hetero or hi == lo:
        return best
    psi = _variance_relevance(Z, g, W.diagonal())
    K = matern52(Z, Z, psi)
    # Discrete empirical Bayes on log amplitude. The null and the entire
    # alternative have equal prior mass. The grid spans half to two log units.
    amplitudes = np.array([0.25, 1., 4.])
    prior = np.exp(-0.5 * (np.log(amplitudes) / 2)**2)
    # A weak log-normal prior around the isotropic inverse range makes
    # evidence pay for data-dependent spatial concentration of the screen.
    spread = np.log(psi[psi > 0] / np.sqrt(6/Z.shape[1]))
    screen = 0.5 * np.sum((spread / 2)**2)
    start = None
    for amp, lp in zip(amplitudes, np.log(prior / prior.sum())):
        model = laplace_variance(amp*K, eta0, psi, data, start, lp - screen)
        # Doubling the Cholesky scale preserves the previous field at half v.
        start = model.v / 2
        if model.evidence > best.evidence:
            best = model
    return best


@dataclass
class JointHetGP:
    """One response, in physical units. The intercept is integrated out."""

    basis: str
    Z: np.ndarray
    n: np.ndarray
    ybar: np.ndarray
    theta: np.ndarray
    center: np.ndarray
    variance: VarianceGP
    jitter: float
    inv_l: np.ndarray
    beta: float
    py: np.ndarray
    pdiag: np.ndarray
    h: np.ndarray
    denom: float
    ell_reml: float
    joint_evidence: float
    K: np.ndarray

    @property
    def phi(self):
        return np.exp(self.theta[2:])

    @property
    def tau_eta(self):
        return np.sqrt(self.variance.tau2)

    @classmethod
    def fit(cls, U, n, ybar, sse, basis="box", use_heteroscedastic=True, previous=None):
        Z = transform_basis(U, basis)
        n, ybar, sse = (np.asarray(a, dtype=float) for a in (n, ybar, sse))
        d = Z.shape[1]
        scale = max(ybar.var(), sse.sum() / n.sum(), 1e-8)
        jitter = scale * 1e-12
        df = (n - 1).sum()
        floor = 1e-8 if df and sse.max() == 0 else scale * 1e-10
        if previous is None:
            theta = np.log(np.r_[scale, scale, np.full(d, np.sqrt(6/d))])
            eta = np.full(len(n), np.log(max(sse.sum()/df if df else scale, floor)))
        else:
            theta = previous.theta
            eta = previous._extend_eta(Z)

        def objective(p):
            level = eta + p[-1]
            ell, grad, ge = reml_value_gradient(p[:-1], Z, n, ybar, sse, level, jitter)
            # Weak log-normal shrinkage keeps warm starts identifiable after
            # short initial designs. The prior median gives unit expected
            # squared ARD distance for two uniform points in the unit box.
            shift = p[2:-1] - np.log(np.sqrt(6/d))
            grad[2:] -= shift / 4
            return -ell + (shift @ shift) / 8, -np.r_[grad, ge.sum()]

        bounds = [(np.log(scale)-20, np.log(scale)+12)]*2 + [(-12., 4.)]*d
        bounds.append((np.log(floor) - eta.min(), np.log(max(floor, scale)*n.sum()) - eta.min()))
        opt = minimize(objective, np.r_[theta, 0.], jac=True, method="L-BFGS-B",
                       bounds=bounds, options={"maxiter": 35 if previous is None else 12})
        theta = opt.x[:-1]
        center = Z.mean(0)
        K, _ = _kernel(Z, Z, theta, center)
        if not sse.any() and (df or np.ptp(ybar) < 1e-10):
            # With exact replicate agreement the pure-error optimum is at
            # zero, even when the unknown deterministic mean has LOO error.
            level = np.log(1e-8)
            var = VarianceGP(level, 0., np.zeros(d), np.full(len(n), level), 0.)
        else:
            var = _fit_variance(Z, (n, sse, ybar, K, jitter), use_heteroscedastic, floor)
        return _condition(basis, Z, n, ybar, sse, theta, center, var, jitter, K=K)

    def _extend_eta(self, Z):
        m = len(self.Z)
        if len(Z) >= m and np.array_equal(self.Z, Z[:m]):
            if m == len(Z):
                return self.variance.eta
            return np.r_[self.variance.eta, self._log_var(Z[m:], False)[0]]
        return self._log_var(Z, False)[0]

    def predict_mean(self, U):
        Z = transform_basis(np.atleast_2d(U), self.basis)
        k, diag = _kernel(Z, self.Z, self.theta, self.center)
        mu = self.beta + k @ self.py
        diag += (1 - k @ self.h)**2 / self.denom
        v = dtrmm(1., self.inv_l, k.T, lower=True, overwrite_b=True)
        return mu, np.maximum(diag - np.einsum("ij,ij->j", v, v), 0.)

    def _log_var(self, Z, uncertainty):
        var = self.variance
        if var.tau2 == 0:
            return np.full(len(Z), var.eta0), np.zeros(len(Z))
        k = var.tau2 * matern52(Z, self.Z, var.psi)
        eta = var.eta0 + k @ var.alpha
        if not uncertainty:
            return eta, None
        a = solve_triangular(var.L_eta, k.T, lower=True, check_finite=False, overwrite_b=True)
        residual = var.tau2 - np.einsum("ij,ij->j", a, a)
        b = solve_triangular(var.L_M, a, lower=True, check_finite=False, overwrite_b=True)
        return eta, np.maximum(residual + np.einsum("ij,ij->j", b, b), 0.)

    def predict_log_var(self, U, uncertainty=True):
        return self._log_var(transform_basis(np.atleast_2d(U), self.basis), uncertainty)

    def train_log_variance_uncertainty(self):
        """Diagonal of L_eta M^(-1) L_eta.T at the training sites."""
        v = self.variance
        if v.tau2 == 0:
            return np.zeros(len(self.n))
        b = solve_triangular(v.L_M, v.L_eta.T, lower=True, check_finite=False)
        return np.einsum("ij,ij->j", b, b)

    def train_posteriors_and_lodo(self, y_flat=None):
        """Return site posteriors or delete one draw at a time at fixed noise.

        Design contrasts contribute (1-1/n)/sigma^2 to each full precision
        diagonal. This avoids subtracting nearly equal predictive variances.
        """
        sig2 = np.exp(self.variance.eta)
        if y_flat is None:
            lam = sig2 / self.n + self.jitter
            return self.ybar - lam*self.py, np.maximum(lam*(1-lam*self.pdiag), 0.), sig2
        i = np.repeat(np.arange(len(self.n)), self.n.astype(int))
        diag = (1 - 1/self.n)/sig2 + self.pdiag/self.n**2
        py = self.py[i]/self.n[i] + (y_flat - self.ybar[i])/sig2[i]
        return y_flat - py/diag[i], np.maximum(1/diag[i] - sig2[i], 0.), sig2[i]


def _kernel(A, B, theta, center):
    sf, sl = np.exp(theta[:2])
    sl /= A.shape[1]
    x = A - center
    k = sf * matern52(A, B, np.exp(theta[2:]))
    k += sl * (x @ (B - center).T)
    return k, sf + sl * np.einsum("ij,ij->i", x, x)


def _extend_kernel(K, row):
    m = len(K)
    out = np.empty((m+1, m+1))
    out[:m, :m] = K
    out[-1] = out[:, -1] = row
    return out


def _condition(basis, Z, n, ybar, sse, theta, center, var, jitter, old=None, K=None):
    m = len(Z)
    noise = np.exp(var.eta) / n + jitter
    if (old is not None and m == len(old.Z)+1 and np.array_equal(old.n, n[:-1])
            and np.array_equal(old.Z, Z[:-1])):
        k, diag = _kernel(Z[-1:], old.Z, theta, center)
        K = _extend_kernel(old.K, np.r_[k[0], diag])
        v = old.inv_l @ k[0]
        inv_l = np.zeros((m, m), order="F")
        inv_l[:-1, :-1] = old.inv_l
        inv_l[-1, -1] = 1 / np.sqrt(diag[0] + noise[-1] - v @ v)
        inv_l[-1, :-1] = -inv_l[-1, -1] * (v @ old.inv_l)
    else:
        if old is not None and np.array_equal(old.Z, Z):
            K = old.K
        if K is None:
            K, _ = _kernel(Z, Z, theta, center)
        inv_l, _ = dtrtri(_factor(K, noise), lower=True, overwrite_c=True)
    h = inv_l.T @ inv_l.sum(axis=1)
    denom = h.sum()
    beta = h @ ybar / denom
    py = inv_l.T @ (inv_l @ (ybar - beta))
    pdiag = np.einsum("ij,ij->j", inv_l, inv_l) - h*h / denom
    logdet = -2 * np.log(inv_l.diagonal()).sum()
    ell = _likelihood(n, sse, var.eta, logdet, denom, (ybar-beta) @ py)
    if var.tau2 == 0:
        var.evidence = ell
    return JointHetGP(basis, Z, n, ybar, theta, center, var, jitter,
                      inv_l, beta, py, pdiag, h, denom, ell, var.evidence, K)


def recondition(model, U, n, ybar, sse):
    """Update the joint mode at fixed kernel hyperparameters."""
    Z = transform_basis(U, model.basis)
    v = model.variance
    args = (model.basis, Z, n, ybar, sse, model.theta, model.center)
    if v.tau2 == 0:
        var = VarianceGP(v.eta0, 0., v.psi, np.full(len(n), v.eta0), 0.)
        return _condition(*args, var, model.jitter, model)
    if np.array_equal(model.Z, Z[:-1]):
        row, diag = _kernel(Z[-1:], model.Z, model.theta, model.center)
        K_mean = _extend_kernel(model.K, np.r_[row[0], diag])
        K = _extend_kernel(v.K, v.tau2 * matern52(Z[-1:], Z, v.psi)[0])
        start = np.append(v.v, 0.)
    elif np.array_equal(model.Z, Z):
        K_mean, K, start = model.K, v.K, v.v
    else:
        K_mean, _ = _kernel(Z, Z, model.theta, model.center)
        K = v.tau2 * matern52(Z, Z, v.psi)
        start = None
    data = (n, sse, ybar, K_mean, model.jitter)
    var = laplace_variance(K, v.eta0, v.psi, data, start, v.log_prior)
    return _condition(*args, var, model.jitter, K=K_mean)
