"""Site compression, reference-orthogonal Gaussian means and lattice moves."""
import numpy as np
from scipy.fft import dct
from scipy.special import log_ndtr
from scipy.linalg import cholesky, solve_triangular
from scipy.linalg.lapack import dpotri
from scipy.spatial.distance import cdist
from scipy.stats import qmc


class Archive:
    def __init__(self, prob):
        self.prob, self.index, self.blocks = prob, {}, []
        self.x_int = np.empty((0, prob.dim), int)
        self.u = np.empty((0, prob.dim))
        self.n = self.E = np.empty(0, int)
        self.ybar = self.S = np.empty((0, 3))
        self.declared_det = np.asarray(getattr(prob, "deterministic_channels", (False,)*3), bool)
        self.deterministic = self.declared_det.copy()
        self._max_T = np.zeros(3)

    def add(self, x_int, Y, step_committed, is_mandatory=False, is_discretionary_pair=False):
        i = self.index.setdefault(tuple(x_int), len(self.n))
        if i == len(self.n):
            self.x_int = np.vstack((self.x_int, x_int))
            self.u = np.vstack((self.u, self.prob.normalize(x_int)))
            self.n, self.E = np.append(self.n, 0), np.append(self.E, 0)
            self.ybar, self.S = np.vstack((self.ybar, np.zeros(3))), np.vstack((self.S, np.zeros(3)))
        Y = np.atleast_2d(Y)
        r, delta = len(Y), Y - Y[0]
        T = ((delta - delta.mean(0))**2).sum(0)
        diff = Y[0] + delta.mean(0) - self.ybar[i]
        self.S[i] += T + self.n[i] * r / (self.n[i] + r) * diff**2
        self.n[i] += r
        self.ybar[i] += (r / self.n[i]) * diff
        self.E[i] += (Y[:, 2] > self.prob.tau_e).sum()
        if r > 1:
            self.blocks.append((i, r-1, T, step_committed, is_mandatory, is_discretionary_pair))
            self._max_T = np.maximum(self._max_T, T)
        inferred = (len(self.blocks) >= 4) & (self._max_T <= 1e-18) & (self.S.max(0) <= 1e-18)
        self.deterministic = self.declared_det | inferred
        return i


def _factor(K, y, n, S, v):
    """Centered means. For noiseless channels fit the distinct means alone."""
    noisy = np.any(v)
    L = cholesky(K + np.diag(v/n if noisy else np.full(len(v), 1e-10)), lower=True)
    z = solve_triangular(L, y, lower=True)
    loss = 2*np.log(L.diagonal()).sum() + z @ z + len(y)*np.log(2*np.pi)
    if noisy and S is not None:
        loss += ((n-1)*np.log(2*np.pi*v) + S/v + np.log(n)).sum()
    return loss/2, L


def compressed_nll(K, y, n, S, v):
    return _factor(K, y, n, S, v)[0]


def _matern(U, W, length):
    if np.ndim(length):
        U, W, length = U / length, W / length, 1.
    t = cdist(U, W) * (np.sqrt(5) / length)
    return (1 + t + t*t/3) * np.exp(-t)


class MeanModel:
    def __init__(self, prob, disable_compression=False):
        self.rebuilds = 0
        d = prob.dim
        self.modes = dct(np.eye(d), norm="ortho")[:, :min(9, d)] if prob.domain_type == "profile" else np.empty((d, 0))
        self.raw = disable_compression
        ref = qmc.Sobol(d, seed=0).random_base2(7 if d >= 32 else 6)
        self.ref = prob.normalize(prob.denormalize_to_int(ref))
        B = self._columns(self.ref)
        c = B[:, 1:].mean(0)
        _, s, vt = np.linalg.svd((B[:, 1:]-c) / np.sqrt(len(ref)), full_matrices=False)
        keep = s > 1e-10
        T = vt[keep].T / s[keep]
        self.transform = np.eye(len(c)+1, T.shape[1]+1)
        self.transform[0, 1:], self.transform[1:, 1:] = -c @ T, T
        self.QB = self.basis(self.ref) / len(ref)
        self.menu = [self._params(s*np.sqrt(d), a) for s, a in ((.2, 1.), (.4, .5), (.8, .25), (1.6, .125))]

    def _params(self, length, amplitude):
        gram = self.QB.T @ _matern(self.ref, self.ref, length) @ self.QB
        L = cholesky(gram + 1e-10*np.eye(len(gram)), lower=True)
        return length, amplitude, solve_triangular(L, self.QB.T, lower=True).T

    def _active(self, B, Y):
        # Ridge trend in the whitened basis. Use RMS partial derivatives on the unit box.
        coef = np.linalg.solve(B.T @ B + np.eye(B.shape[1]), B.T @ (Y-self.center))
        linear, quad = (self.transform[1:] @ coef).reshape(2, -1, 3)
        curvature = quad**2/3
        if self.modes.size:
            linear, curvature = self.modes @ linear, self.modes**2 @ curvature
        weights = np.sqrt(linear**2 + curvature)
        return [self._params(.4*np.linalg.norm(w)/w, .5) for w in weights.T.clip(1e-12)]

    def _columns(self, U):
        one = np.ones((len(U), 1))
        if self.raw:
            return one
        z = U - .5
        if self.modes.size:
            z = z @ self.modes
        return np.hstack((one, z, z*z))  # Q-centering and whitening in basis()

    def basis(self, U):
        return self._columns(U) @ self.transform

    def _residual(self, U, W, params):
        length, amplitude, proj = params
        A = _matern(U, self.ref, length) @ proj
        B = A if U is W else _matern(W, self.ref, length) @ proj
        return amplitude**2 * (_matern(U, W, length) - A @ B.T)

    def kernel(self, U, W, o, residual=False):
        R = self._residual(U, W, self.choice[o]) * self.scale[o]**2
        return R if residual else R + self.tau2[o] * (self.basis(U) @ self.basis(W).T)

    def fit(self, archive, v, refresh=True, det=None):
        U, Y = archive.u, archive.ybar
        self.det = np.asarray(archive.deterministic if det is None else det, bool)
        v = np.where(self.det, 0., np.maximum(v, 1e-12))
        d = v/archive.n[:, None]
        B = self.basis(U)
        refresh = refresh or not hasattr(self, "P") or len(U) <= 6
        if refresh:
            self.center = Y.mean(0)
            self.scale = np.maximum(Y.std(0), np.sqrt(v.mean(0) + 1e-10))
            self.tau2 = self.scale**2 / B.shape[1]
            self.choice = [None]*3
            trend = B @ B.T / B.shape[1]
            menu = [trend + self._residual(U, U, params) for params in self.menu]
            self.active = [] if self.raw else self._active(B, Y)
        precision = []
        for o in range(3):
            if not refresh:
                P, old = self.P[o], self.d[:, o]
                change = d[:len(old), o] - old
                ids = np.flatnonzero(change)
                if not len(ids) and len(U) == len(old)+1:
                    k = self.kernel(U[:-1], U[-1:], o).ravel()
                    b = P @ k
                    diag = self.kernel(U[-1:], U[-1:], o)[0, 0] + (d[-1, o] or 1e-10)
                    t = diag - k @ b
                    if t > (1e-4 if d[-1, o] > 0 else 1e-3) * max(1., diag):
                        a = np.append(b, -1.)
                        updated = np.pad(P, (0, 1)) + np.outer(a, a)/t
                        diagonal = updated.diagonal()
                        if diagonal.min() > 0 and diagonal.max() <= 1e6 / max(1e-12, self.scale[o]**2):
                            precision.append(updated)
                            continue
                if len(ids) <= 1 and len(U) == len(old) and np.all((old == 0) == (d[:, o] == 0)):
                    if not len(ids):
                        precision.append(P)
                        continue
                    i = ids[0]
                    denom = 1 + change[i]*P[i, i]
                    if denom > 1e-4 and abs(change[i])*P[i, i] < 1e4:
                        updated = P - np.outer(P[i], P[i]) * (change[i]/denom)
                        updated[i] = updated[:, i] = P[i]/denom  # Avoid subtracting nearly equal rows.
                        if np.all(updated.diagonal() > 0):
                            precision.append(updated)
                            continue
            kernels = [k*self.scale[o]**2 for k in menu] if refresh else [self.kernel(U, U, o)]
            if refresh and self.active:
                kernels.append((trend + self._residual(U, U, self.active[o]))*self.scale[o]**2)
            fits = [_factor(k, Y[:, o]-self.center[o], archive.n, None, v[:, o]) for k in kernels]
            self.rebuilds += len(fits)
            j = np.argmin([f[0] for f in fits])
            if refresh:
                self.choice[o] = self.menu[j] if j < len(self.menu) else self.active[o]
            P, info = dpotri(fits[j][1], lower=1)
            if info:
                raise np.linalg.LinAlgError("Singular site covariance")
            precision.append(np.tril(P) + np.tril(P, -1).T)
        self.P, self.v, self.d, self.U, self.archive = np.stack(precision), v, d, U, archive
        self.a = np.einsum("oij,jo->io", self.P, Y-self.center)
        self.coef = (B.T @ self.a) * self.tau2
        self.V = self.tau2[:, None, None] * (np.eye(B.shape[1]) - self.tau2[:, None, None]*(B.T @ self.P @ B))
        return self

    def lodo(self):
        total = 1 / self.P.diagonal(axis1=1, axis2=2).T
        return self.a*total, total, total-self.d

    def cov(self, U, o):
        K = self.kernel(U, self.U, o)
        return self.kernel(U, U, o) - K @ self.P[o] @ K.T

    def screen(self, U):
        """Trend posterior for cheap proposal screening."""
        if self.raw:
            return self.predict(U)
        B = self.basis(U)
        var = np.einsum("oij,ij->io", B @ self.V, B)
        return self.center + B @ self.coef, np.sqrt(np.maximum(var, 0))

    def predict(self, U, ids=None):
        A = self.archive
        ids = np.full(len(U), -1) if ids is None else np.asarray(ids)
        old = ids >= 0
        i = ids[old]
        mean, var = np.empty((2, len(U), 3))
        n = A.n[i, None]
        gp = np.clip(A.ybar[i] - self.d[i]*self.a[i], -1e6, 1e6)  # §10A working bound
        mean[old] = (n*A.ybar[i] + 16*gp)/(n+16)
        mean[np.ix_(old, self.det)] = A.ybar[np.ix_(i, self.det)]
        var[old] = self.d[i]*(1-self.d[i]*self.P[:, i, i].T)
        w = 16/(n[:, 0]+16)
        if not self.det[2]:
            var[old, 2] = (w*var[old, 2] + (1-w)*self.d[i, 2]
                           + w*(1-w)*(gp[:, 2]-A.ybar[i, 2])**2)
        X = U[~old]
        if len(X):
            B = self.basis(X)
            for o, (length, amp, proj) in enumerate(self.choice):
                R = _matern(X, self.ref, length) @ proj
                diag = self.tau2[o]*(B*B).sum(1) + (amp*self.scale[o])**2*(1-(R*R).sum(1))
                K = self.kernel(X, self.U, o)
                mean[~old, o] = self.center[o] + K @ self.a[:, o]
                var[~old, o] = diag - ((K @ self.P[o])*K).sum(1)
        return mean, np.sqrt(np.maximum(var, 0))


def _distinct(X):
    rows = np.ascontiguousarray(X).view((np.void, X.dtype.itemsize*X.shape[1]))
    return np.sort(np.unique(rows, return_index=True)[1])


def initial_design(prob, rng, n):
    pool = qmc.LatinHypercube(prob.dim, seed=rng).random(2*n)
    X = prob.denormalize_to_int(pool)
    U = prob.normalize(X)
    order = [0]
    dist = np.full(len(X), np.inf)
    for _ in range(1, n):
        dist = np.minimum(dist, ((U - U[order[-1]])**2).sum(1))
        order.append(dist.argmax())
    return X[order]


def structural(prob, rng):
    d = prob.dim
    if prob.domain_type == "profile":
        modes = dct(np.eye(d), norm="ortho")[:, :9]
        return prob.denormalize_to_int(.5 + modes @ rng.normal(size=modes.shape[1]))
    u = np.full(d, float(rng.integers(2)))
    u[rng.integers(d)] = rng.random()
    return prob.denormalize_to_int(u)


def proposals(archive, model, axes, p, rng, var=None, z=0., front=()):
    prob, d = archive.prob, archive.prob.dim
    directions = np.vstack((np.eye(d), model.modes.T*np.sqrt(d/2)))
    # Rank single-coordinate alternatives by feasible improvement over the reference.
    k = len(directions)
    m = max(4, 192//k)
    base = rng.random((m, 1, 1, d))
    trials = np.clip(base + directions[:, None, :]*np.arange(-1, 2)[:, None], 0, 1)
    T = prob.normalize(prob.denormalize_to_int(trials.reshape(-1, d)))
    f, sd = model.screen(T)
    w = rng.dirichlet([1, 1], m) / prob.hv_ref
    slack = np.einsum("mkro,mo->mkr", (prob.hv_ref-f[:, :2]+sd[:, :2]).reshape(m, k, 3, 2), w)
    sigma = np.sqrt(var.predict(T)[:, 2]) if var is not None else 0.
    safe = log_ndtr((prob.tau_e-f[:, 2]-z*sigma)/sd[:, 2].clip(1e-10))
    score = np.log(slack.clip(1e-12)) + safe.reshape(m, k, 3)
    best = trials[np.arange(m)[:, None], np.arange(k), score.argmax(2)]
    sweep = base[:, 0] + np.cumsum(best-base[:, 0], axis=1)
    faces = np.repeat(np.arange(2.), 128*d).reshape(256, d)
    faces[np.arange(256), np.arange(256) % d] = rng.random(256)
    box = (rng.permuted(np.broadcast_to(np.arange(768)[:, None], (768, d)), axis=0) + rng.random((768, d)))/768
    global_u = np.vstack((np.zeros(d), np.ones(d), faces, sweep.reshape(-1, d), rng.integers(2, size=(64, d)), box))
    front = front if len(front) else np.argsort(-p)[:16]
    boundary = np.argsort(abs(p-.75))[:16]
    centers = np.column_stack((rng.choice(front, 1024), rng.choice(boundary, 1024))).ravel()
    local = archive.u[centers]
    effects = (model.transform[1:] @ model.coef).reshape(2, -1, 3)
    active = np.argsort(np.linalg.norm(effects, axis=(0, 2)))[-4:]
    if model.modes.size:
        active += d
    moves = np.r_[np.arange(d), active, *axes].astype(int)
    local += directions[rng.choice(moves, len(local))]*rng.uniform(-1, 1, (len(local), 1))
    local[1::2] += directions[rng.choice(moves, 1024)]*rng.uniform(-1, 1, (1024, 1))
    local[::4] += rng.normal(0, .1, size=local[::4].shape)
    X = np.vstack((archive.x_int, prob.denormalize_to_int(np.vstack((global_u, local)))))
    idx = _distinct(X)[len(p):]
    split = np.searchsorted(idx, len(p)+len(global_u))
    return X[np.r_[idx[:min(split, 768)], idx[split:split+768]].astype(int)]
