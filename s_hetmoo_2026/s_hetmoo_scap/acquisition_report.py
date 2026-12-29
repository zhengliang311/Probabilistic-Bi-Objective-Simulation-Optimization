"""Frozen-geometry allocation and integrated continuation on a small planning slate."""
import numpy as np
from scipy.special import ndtr, ndtri
from s_hetmoo_cov.coverage_dp import solve_coverage_all_deletions as solve
from .mean_proposals import initial_design, structural, proposals


class Schedule:
    def __init__(self, prob, budget, zero, rng):
        self.prob, self.budget, self.r, self.rng = prob, budget, 1 if zero else 2, rng
        sizes = [1]*30 if zero else [3]*6 + [1]*12
        self.init = iter(zip(initial_design(prob, rng, len(sizes)), sizes))
        self.due = list(range(6, int(np.sqrt(budget - self.r)) + 1))
        self.reserve = max(2, round(.10 * self.horizon(30)))

    def next(self, t, archive):
        if t < 30:
            return (*next(self.init), "init")
        if self.due and t >= self.due[0]**2:
            j, p = self.due.pop(0), self.prob
            while True:
                x = structural(p, self.rng) if j % 2 else self.rng.integers(p.x_lower, p.x_upper + 1)
                if self.r == 2 or tuple(x) not in archive.index:
                    return x, self.r, "mandatory"

    def horizon(self, t):
        return self.budget - t - len(self.due)*self.r

def coalesce(f, n):
    out = f.copy()
    tol = 1e-4 * max(1, min(n))**(-.25)
    for col in out.T:
        ids = col.argsort()
        groups = np.cumsum(np.diff(col[ids], prepend=-np.inf) > tol) - 1
        col[ids] = (np.bincount(groups, col[ids])/np.bincount(groups))[groups]
    return out

def report(a, model, var, event):
    ids = np.arange(len(a.n))
    mu, sd = model.predict(a.u, ids)
    p, *_ = event.predict(a.u, ids, mu[:, 2], sd[:, 2], var, a)
    f = coalesce(mu[:, :2] / a.prob.hv_ref, a.n)
    return f, p, solve(f, p, beta_risk=.25)

def root(K):
    values, U = np.linalg.eigh((K+K.T)/2)
    return (U*np.sqrt(np.maximum(0., values))) @ U.T

def discovery(f, feasible, paid):
    """Exact target cells per joint draw. Encode covering sets by one bit per site."""
    m = len(f)
    x, y = np.minimum(f, 1.).T
    i, j = x.argsort(), y.argsort()
    area = np.outer(np.diff(x[i], append=1.), np.diff(y[j], append=1.))
    cells = np.zeros((len(feasible), m, m), np.int64)
    bits = 1 << np.arange(m, dtype=np.int64)
    cells[:, i.argsort(), j.argsort()] = feasible * bits
    for axis in (1, 2):
        np.bitwise_or.accumulate(cells, axis=axis, out=cells)
    keep = (cells != 0) & ((cells & bits[paid].sum()) == 0)
    sets, group = np.unique(cells[keep], return_inverse=True)
    weights = np.bincount(group, np.broadcast_to(area, cells.shape)[keep]) / len(feasible)
    return ((sets[:, None] & bits) != 0).astype(float), weights

def condition(K, info):
    return np.linalg.solve(np.eye(len(K)) + K*info, K)


class Plan:
    """Site-space Gaussian statistics. Actions i and m+i are singletons and pairs."""
    def __init__(self, f, paid, g, noise, M, L, tangent, rng, local_only=False):
        self.m, self.f, self.paid, self.g = len(f), f, paid, g
        self.noise, self.M, self.t = noise, M, tangent
        self.K = M + L*np.outer(tangent, tangent)
        sd = np.sqrt(self.K.diagonal().clip(0))
        z = g / np.where(sd > 0, sd, 1.)
        area = (1-f).clip(0).prod(axis=1)
        self.w = np.divide(area*np.exp(-.5*z*z), sd, out=np.zeros_like(sd), where=sd>0)
        labels = rng.standard_normal((24, self.m)) @ root(self.K) <= -g
        self.cover, self.mass = discovery(f, labels, paid)
        self.L = np.diag(L.diagonal()) if local_only else L
        self.K_plan = M + self.L*np.outer(tangent, tangent) if local_only else self.K

    def state(self, actions):
        n, b = np.bincount(actions, minlength=2*self.m).reshape(2, -1)
        M = condition(self.M, (n+2*b)/self.noise)
        L = condition(self.L, b/2)
        return M, L, (n+b > 0) | self.paid

    def value(self, actions):
        M, L, opened = self.state(actions)
        v = M.diagonal() + self.t**2 * L.diagonal()
        return self.w @ np.sqrt(v.clip(0)) + self.mass[self.cover @ opened == 0].sum()

    def gradient(self, actions):
        M, L, opened = self.state(actions)
        sd = np.sqrt((M.diagonal()+self.t**2*L.diagonal()).clip(0))
        w = .5*self.w/np.where(sd > 0, sd, 1.)
        mean = w @ (M*M) / self.noise
        disc = (self.mass * (self.cover @ opened == 0)) @ self.cover
        return -np.r_[mean+disc, 2*mean + .5*(w*self.t**2) @ (L*L)+disc]

    def greedy(self, H, retained=(), openings_only=False, repeats_only=False):
        M, L, m = self.M.copy(), self.L.copy(), self.m
        if repeats_only and not self.paid.any():
            openings_only, repeats_only = True, False
        if openings_only:
            H = min(H, int((~self.paid).sum()))
        left, plan, opened = H, [], self.paid.copy()
        mass, t2 = self.mass.copy(), self.t**2
        disc = mass @ self.cover
        while left:
            v = M.diagonal()+t2*L.diagonal()
            sq = M*M
            single = v[:, None] - sq/(M.diagonal()+self.noise)
            pair = v[:, None] - sq/(M.diagonal()+self.noise/2) - t2[:, None]*L*L/(2+L.diagonal())
            base = self.w @ np.sqrt(v.clip(0))
            gains = base - self.w @ np.sqrt(single.clip(0)) + disc
            pairs = (base - self.w @ np.sqrt(pair.clip(0)) + disc)/2
            if openings_only:
                gains[opened], pairs[:] = -np.inf, -np.inf
            elif repeats_only:
                gains[~opened], pairs[~opened] = -np.inf, -np.inf
            if not plan:
                initial = np.concatenate((gains, pairs))
            i, j = int(gains.argmax()), int(pairs.argmax())
            if left >= 2 and pairs[j] > gains[i]:
                i = j
                L -= np.outer(L[i], L[i])/(2+L[i, i])
                plan.append(m+i)
            else:
                plan.append(i)
            r = 1 + (plan[-1] >= m)
            M -= np.outer(M[i], M[i])/(M[i, i]+self.noise[i]/r)
            left -= r
            if not opened[i]:
                opened[i] = True
                mass *= 1-self.cover[:, i]
                disc = mass @ self.cover
        if retained:
            slots = H - sum(1 + int(a >= m) for a in retained)
            candidate = list(retained)
            for a in plan:
                if slots >= 1 + (a >= m):
                    candidate.append(a)
                    slots -= 1 + (a >= m)
            if slots:
                candidate.append(int(initial[:m].argmax()))
            if self.value(candidate) < self.value(plan):
                plan = candidate
        g = self.gradient(plan)
        eligible = self.paid if repeats_only else slice(None)
        lower = (np.sort(g[:m][~self.paid])[:H].sum() if openings_only else
                 H * min(0., g[:m][eligible].min(), g[m:][eligible].min()/2))
        gap = g[plan].sum() - lower
        fresh = [a for a in plan if not self.paid[a % m]]
        first = max(fresh or plan, key=initial.__getitem__)
        plan.insert(0, plan.pop(plan.index(first)))
        return plan, float(gap)

    def kg(self, actions, normals, incumbent):
        M, L, opened = self.state(actions)
        post = M + L*np.outer(self.t, self.t)
        future = self.g + normals @ root(self.K_plan-post)
        sd = np.sqrt(post.diagonal().clip(0))
        p = np.where(sd>0, ndtr(-future/np.where(sd>0, sd, 1.)), future<=0)
        return np.array([solve(self.f[opened], row[opened]).value for row in p]) - incumbent

    def compare(self, plan, rng, incumbent):
        """Keep whole suffix blocks. Rank opposite prefixes conditional on that suffix."""
        m, first, suffix = self.m, plan[0], list(plan[1:])
        if first >= m:
            original = [first]
            M, L, opened = self.state(suffix)
            remaining = self.mass * (self.cover @ opened == 0)
            disc = remaining @ self.cover
            D = disc + disc[:, None] - self.cover.T @ (remaining[:, None]*self.cover)
            # All conditional two-singleton variances, first x target x second.
            A = M - M[:, :, None]*M[:, None, :]/(M.diagonal()+self.noise)[:, None, None]
            d = A.diagonal(axis1=1, axis2=2)
            v = d[:, :, None] - A*A/(d+self.noise)[:, None, :] + (self.t**2*L.diagonal())[None, :, None]
            cost = self.w @ np.sqrt(v.clip(0)) - D
            np.fill_diagonal(cost, np.inf)
            cost[self.paid] = np.inf
            if not np.isfinite(cost).any():
                return plan, [], False
            opposite = list(np.unravel_index(cost.argmin(), cost.shape))
        else:
            k = next((i for i, a in enumerate(suffix) if a < m), None)
            if k is None:
                return plan, [], False
            original = [first, suffix.pop(k)]
            opposite = [min(range(m, 2*m), key=lambda a: self.value(suffix+[a]))]
        normals = rng.standard_normal((32, m))
        draws = [self.kg(pre+suffix, normals, incumbent) for pre in (original, opposite)]
        gains = [float(g.mean()) for g in draws]
        diffs = draws[1] - draws[0]
        se = diffs.std(ddof=1) / np.sqrt(len(diffs))
        flip = bool(diffs.mean() > 1.645*se + 1e-12)
        return (opposite + suffix if flip else list(plan)), gains, flip

def objective_kg(mu, C, noise):
    """Integrate the upper envelope of correlated improvements over a standard normal."""
    b = C / np.sqrt((C.diagonal()+noise).clip(1e-15))
    slope = b[:, None, :] - b[None, :, :]
    delta = mu[None, :, None] - mu[:, None, None]
    cross = delta / np.where(slope == 0, 1., slope)
    lo = np.where(slope < 0, cross, -np.inf).max(axis=1)
    hi = np.where(slope > 0, cross, np.inf).min(axis=1)
    ties = (delta < 0) | ((delta == 0) & np.tril(np.ones_like(delta[..., 0], bool), -1)[..., None])
    active = (lo < hi) & ~((slope == 0) & ties).any(axis=1)
    shift = (np.exp(-lo**2/2)-np.exp(-hi**2/2))/np.sqrt(2*np.pi)
    value = mu[:, None]*(ndtr(hi)-ndtr(lo)) + b*shift
    return mu.min()-np.where(active, value, 0.).sum(axis=0)


class Policy:
    def __init__(self, rng, kg_compare_interval=4, zero_rep=False, fixed_stage=False, obj_only_kg=False):
        self.rng, self.interval, self.step = rng, kg_compare_interval, 0
        self.zero, self.fixed, self.obj = zero_rep, fixed_stage, obj_only_kg
        self.retained = []

    def choose(self, a, model, var, snapshot, H, final_stage):
        f, p, sol = snapshot
        prob, rng = a.prob, self.rng
        loss = sol.value-sol.deletion_values
        front = sol.indices[np.argsort(-loss[sol.indices])]
        pool = proposals(a, model, var.axes, p, rng)
        U = prob.normalize(pool)
        mu, sd = model.screen(U)
        z = ndtri(1-prob.alpha)
        direction = rng.dirichlet([1, 1])/prob.hv_ref
        lcb = (mu[:, :2]-sd[:, :2]) @ direction
        sigma = np.sqrt(var.predict(U)[:, 2])
        boundary = abs(mu[:, 2]+z*sigma-prob.tau_e) / sd[:, 2].clip(1e-10)
        by_cost = lcb.argsort()
        new = list(dict.fromkeys([*rng.choice(min(768, len(pool)), min(4, len(pool)), replace=False),
                                  *boundary.argsort()[:6], *by_cost]))[:16]
        old = list(dict.fromkeys([*front, *np.argsort(abs(p-.5))]))[:16]
        X = np.vstack([pool[new], a.x_int[old]])
        ids = np.r_[np.full(len(new), -1), old]
        U, paid, m = prob.normalize(X), ids >= 0, len(X)
        mu, _ = model.predict(U, ids)
        noise = var.predict(U, ids)
        shared_noise = noise if var.shared is var else var.shared.predict(U, ids)
        if self.obj:
            values = [objective_kg(mu[:, o], model.cov(U, o), shared_noise[:, o]) /
                      max(abs(prob.hv_ref[o]), 1e-12) for o in (0, 1)]
            return X[np.max(values, axis=0).argmax()], 1, {}
        geom = mu[:, :2] / prob.hv_ref
        geom[paid] = f[old]
        tangent = .5*z*np.sqrt(noise[:, 2])
        opt = Plan(geom, paid, mu[:, 2]+2*tangent-prob.tau_e, shared_noise[:, 2].clip(1e-12),
                   model.cov(U, 2), var.log_cov(U, ids), tangent, rng, local_only=var.local_only)
        if self.zero or self.fixed:
            repeats = self.fixed and final_stage
            plan, gap = opt.greedy(H, repeats_only=True) if repeats else opt.greedy(H, openings_only=True)
            return X[plan[0] % m], int(1+plan[0]//m), dict(conv_gap=gap, slate_size=m)
        lookup = {tuple(x): i for i, x in enumerate(X)}
        prior = [lookup[x]+r*m for x, r in self.retained if x in lookup]
        plan, gap = opt.greedy(H, prior)
        diag = dict(conv_gap=gap, slate_size=m)
        if self.step % self.interval == 0 and H >= 2:
            current = solve(geom[paid], p[old]).value
            plan, gains, flip = opt.compare(plan, rng, current)
            diag.update(kg=gains, kg_flip=bool(flip))
        self.step += 1
        self.retained = [(tuple(X[i % m]), i//m) for i in plan[1:]]
        return X[plan[0] % m], int(1+plan[0]//m), diag
