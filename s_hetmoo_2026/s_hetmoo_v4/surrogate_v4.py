"""Inducing-feature REML and threshold-consistent observation laws.

All likelihoods are conditional on empirical-Bayes kernels. Within an epoch
the Gaussian updates are exact at fixed features and scales. Non-Gaussian
updates use local quadratic sites, rebuilt from sufficient statistics.
"""
import numpy as np
from scipy.fft import dct
from scipy.linalg import cho_solve, solve_triangular
from scipy.optimize import minimize
from scipy.spatial.distance import cdist
from scipy.special import erfcx, log_ndtr, logsumexp, ndtr, ndtri, expit, roots_hermitenorm

GH, GW = roots_hermitenorm(5)
GW /= GW.sum()
LOG2PI = np.log(2*np.pi)


def transform_basis(U, basis):
    if basis == "box":
        return np.asarray(U)
    if basis == "spectral":
        return dct(np.asarray(U)-.5, type=2, norm="ortho", axis=-1)
    raise ValueError(basis)


def dot_rows(x, y):
    return np.einsum("ij,ij->i", x, y)


def matern(t):
    return (1 + t + t*t/3)*np.exp(-t)


def variance_kernel(X, Z, weights, ell=.4):
    scale = np.sqrt(5)/ell
    t = scale*np.sqrt(weights)
    K = matern(cdist(X*t, Z*t))
    for w, x, z in zip(weights, X.T, Z.T):
        if w:
            K += w*matern(scale*np.abs(x[:, None]-z))
    return .5*K


def pivots(X, kernel, diagonal, rank):
    """Complete diagonal pivoting, evaluating only the selected columns."""
    residual = diagonal.copy()
    B = np.empty((len(X), min(rank, len(X))))
    idx = []
    for j in range(B.shape[1]):
        i = int(residual.argmax())
        if residual[i] <= 0:
            break
        idx.append(i)
        col = kernel(X, X[i:i+1])[:, 0] - B[:, :j] @ B[i, :j]
        B[:, j] = col/np.sqrt(residual[i])
        residual -= B[:, j]**2
        residual[i] = 0
    return np.asarray(idx)


def whiten(L, X):
    return solve_triangular(L, X.T, lower=True, check_finite=False).T


def solve(L, x):
    return cho_solve((L, True), x, check_finite=False)


def chol_add(L, x):
    """L chol(I + u u') using suffix sums of columns, u = inv(L) x."""
    u = solve_triangular(L, x, lower=True, check_finite=False)
    s = np.sqrt(1 + np.cumsum(u*u))
    prev = np.r_[1., s[:-1]]
    T = np.cumsum((L*u)[:, ::-1], axis=1)[:, ::-1]
    return L*(prev/s) + T*(u/(prev*s))


def factor(B, precision, rhs):
    A = (B.T*precision) @ B
    A.flat[len(A)+1::len(A)+1] += 1
    L = np.linalg.cholesky(A)
    return L, solve(L, B.T @ rhs)


def reml(B, residual, eta, n, y, sse, curvature=False, *, project=None, score_only=False):
    """B includes the flat intercept. Return log REML, score and projection."""
    D = np.exp(eta)/n
    w = 1/(D+residual)
    L, coef = factor(B, w, w*y)
    R = y - B @ coef
    a = w*R
    # Penalized least squares avoids cancellation near interpolation.
    ell = -.5*(2*np.log(L.diagonal()).sum() + coef[1:] @ coef[1:] +
               np.sum(np.log(n/w) + (n-1)*eta + sse*np.exp(-eta) + R*a))
    if score_only:
        F = whiten(L,B)
        diag = w*(1-w*dot_rows(F,F))
        T = None
    else:
        T = solve(L, B.T*w).T
        diag = w*(1-dot_rows(B, T))
    g = .5*(sse*np.exp(-eta) - (n-1) + D*(a*a-diag))
    if not curvature:
        return ell, g, a, diag, T
    if project is not None:
        # Project information immediately. The Hessian uses the observed
        # second derivative, while covariance uses expected information.
        Q = T @ B.T
        Q *= -w
        Q.flat[::len(w)+1] += w
        DA = D[:,None]*project
        Y = a[:,None]*DA
        H = Y.T@(Q@Y)
        Q *= Q
        W = .5*(DA.T@(Q@DA))
        H -= W
        H += (project.T*(.5*sse*np.exp(-eta)-.5*D*(a*a-diag)))@project
        wd = .5*(D**2*diag**2+n-1)
        W += .5*(project.T*(n-1))@project
        return ell,g,W,H,wd
    P = np.diag(w)-(T @ B.T)*w
    W = .5*(np.diag(n-1) + (P*D)*(P.T*D[:, None]))
    observed = np.diag(g+.5*(n-1)) + (P*D)*D[:, None]*(np.outer(a,a)-.5*P)
    # d^2 D / d eta^2 = D
    observed.flat[::len(n)+1] -= D*(a*a-diag)
    return ell, g, W, observed


def kernel(X, Z, params):
    sf, sl, *phi = np.exp(params)
    return sf*matern(np.sqrt(5)*cdist(X*phi, Z*phi)) + sl*(X @ Z.T)/X.shape[1]


def mean_features(X, params, ids=None):
    sf, sl = np.exp(params[:2])
    diag = sf+sl*dot_rows(X, X)/X.shape[1]
    if ids is None:
        ids = pivots(X, lambda x,z: kernel(x,z,params), diag, 96)
    K = kernel(X, X[ids], params)
    G = K[ids].copy()
    G.flat[::len(G)+1] += 1e-12*diag.max()
    L = np.linalg.cholesky(G)
    F = whiten(L, K)
    return ids, L, np.column_stack((np.ones(len(X)), F)), np.maximum(0., diag-dot_rows(F,F))


def fit_kernel(X, n, y, sse, params, eta0, deterministic, restart):
    """Differentiate the FITC covariance at fixed pivots, in standardized units."""
    m, d = X.shape
    center = .5*np.log(6/d)
    ids = mean_features(X, params)[0]
    Z = X[ids]
    lin = (X @ Z.T)/d
    diag = dot_rows(X,X)/d

    def loss(p):
        sf, sl, level = np.exp(p[:3])
        phi = np.broadcast_to(np.exp(p[3:]), (d,))
        t = np.sqrt(5)*cdist(X*phi, Z*phi)
        f = sf*matern(t)
        K = f+sl*lin
        G = K[ids].copy()
        G.flat[::len(G)+1] += 1e-11
        L = np.linalg.cholesky(G)
        F = whiten(L, K)
        res = np.maximum(sf+sl*diag-dot_rows(F,F), 0.)
        B = np.column_stack((np.ones(m), F))
        ell, score, a, pd, T = reml(B, res+1e-10, p[2], n, y, sse)
        # R = offdiag(aa' - P) K_xz K_zz^-1; P F = T[:,1:].
        h = a*a-pd
        R = np.outer(a, a@F) - T[:, 1:] - h[:, None]*F
        R = solve_triangular(L.T, R.T, lower=False, check_finite=False).T
        M = R.copy()
        M[ids] -= .5*solve(L, K.T @ R)
        g0 = np.sum(M*f)+.5*sf*h.sum()
        g1 = sl*(np.sum(M*lin)+.5*(h @ diag))
        A = -5*sf/3*M*(1+t)*np.exp(-t)
        distance = A.sum(1) @ (X*X) + A.sum(0) @ (Z*Z) - 2*np.sum(X*(A@Z),axis=0)
        shift = np.log(phi)-center
        grad = distance*phi**2 - shift/4
        return -ell+shift@shift/8, -np.r_[g0,g1,score.sum(),grad.sum() if len(p)==4 else grad]

    limits = [(-12., 8.)]*2 + ([(eta0,eta0)] if deterministic else [(-20.,5.)])
    p = np.r_[params[:2], eta0, params[2:]]
    if restart:
        iso = minimize(loss, np.r_[p[:3], center], jac=True, method="L-BFGS-B",
                       bounds=limits+[(-7.,3.)], options=dict(maxiter=25))
        p = np.r_[iso.x[:3], np.repeat(iso.x[3], d)]
    bounds = limits+[(-7.,3.)]*d
    lower, upper = np.asarray(bounds).T

    def ard(start, budget):
        fit = minimize(loss, start, jac=True, method="L-BFGS-B", bounds=bounds,
                       options=dict(maxiter=budget))
        # L-BFGS-B projected gradient, including the fixed deterministic scale.
        pg = np.max(np.abs(fit.x-np.clip(fit.x-fit.jac, lower, upper)))
        return fit, float(pg)

    fit, pg = ard(p, 45 if restart else 20)
    iterations = fit.nit
    if not restart and iterations == 20 and pg > .1:
        fit, pg = ard(fit.x, 15)
        iterations += fit.nit
    info = dict(iterations=int(iterations), projected_gradient=pg,
                status=int(fit.status), reason=str(fit.message))
    return fit.x[np.r_[0:2,3:d+3]], fit.x[2], info


def features(X, knots, L, weights, center):
    return whiten(L, variance_kernel(X, knots, weights))-center


def combine_slab(nodes):
    """Match both moments of eta for every design in a single feature projection."""
    # Work in coordinates [intercept, field coefficients]. RMS amplitude
    # preserves E[tau^2] for the independent orthogonal part of the field.
    tau = np.sqrt(sum(w*t*t for w, (_, _, _, t) in nodes))
    mean = sum(w*np.r_[a,b] for w, (a,b,_,_) in nodes)
    cov = np.zeros((len(mean),len(mean)))
    for w, (a,b,C,t) in nodes:
        scale = np.full(len(mean), t)
        scale[0] = 2.
        diff = np.r_[a,b]-mean
        cov += w*(C*np.outer(scale,scale)+np.outer(diff,diff))
    scale = np.full(len(mean), tau)
    scale[0] = 2.
    return mean[0], mean[1:], cov/np.outer(scale,scale), tau


def variance_fit(X, init, B, residual, n, y, sse, eta0, a0, enabled):
    """Profile common level and integrate half-normal amplitude by Gauss quadrature."""
    def fit(A, start):
        def loss(v):
            ll, score, *_ = reml(B,residual,a0+A@v,n,y,sse,score_only=True)
            return .5*(v@v)-ll, v-A.T@score
        out = minimize(loss, start, method="L-BFGS-B", jac=True,
                       bounds=[(-10,10)]*len(start), options=dict(maxiter=25))
        level = a0+A@out.x
        ll, g, W, obs, wd = reml(B,residual,level,n,y,sse,True,project=A)
        cov = np.linalg.inv(np.eye(len(start))+W)
        H = np.eye(len(start))+obs
        eig = np.linalg.eigvalsh(H)
        evidence = -out.fun-.5*np.log(eig).sum() if eig[0]>0 else -np.inf
        return out.x, cov, evidence, g, wd

    ones = np.full((len(n),1), 2.)  # N(a0, 2^2)
    v0, cov0, null, g, w = fit(ones, np.array([(eta0-a0)/2]))
    a = a0+2*v0[0]
    x = X-X.mean(0)
    energy = np.zeros(X.shape[1])
    for F in (x,x*x):
        F = F-(w @ F)/w.sum()
        energy += (g @ F)**2/np.maximum(w @ (F*F),1e-20)
    weights = energy/energy.sum() if energy.sum() else np.full_like(energy,1/len(energy))
    ids = pivots(X, lambda x,z: variance_kernel(x,z,weights), np.ones(len(n)),32)
    Z = X[ids]
    L = np.linalg.cholesky(variance_kernel(Z,Z,weights)+1e-12*np.eye(len(Z)))
    center = features(init,Z,L,weights,0.).mean(0)
    V = features(X,Z,L,weights,center)
    evidence, components = [], []
    if enabled:
        nodes, mass = roots_hermitenorm(6)
        start = np.r_[v0, np.zeros(len(Z))]
        for tau, prior in zip(nodes[3:], mass[3:]):
            v, cov, score, _, _ = fit(np.column_stack((ones,tau*V)), start)
            evidence.append(score+np.log(2*prior/np.sqrt(2*np.pi)))
            components.append((a0+2*v[0],tau*v[1:],cov,tau))
            start = v
    log_mass = logsumexp(evidence)
    slab_nodes = list(zip(np.exp(evidence-log_mass),components)) if np.isfinite(log_mass) else []
    log_bf = log_mass-null if slab_nodes else -np.inf
    return (a, 4*cov0[0,0]), slab_nodes, log_bf, (Z,L,weights,center), V


class Sites:
    """Gaussian natural parameters for one shared residual per design."""
    def __init__(self, B, d, precision, rhs):
        self.B, self.d = B, d
        self.p, self.h = np.zeros((2,len(B)))
        self.p[:len(precision)], self.h[:len(rhs)] = precision, rhs
        scale = 1/(1+d*self.p)
        self.L, self.coef = factor(B, scale*self.p, scale*self.h)
        self.rhs = B.T @ (scale*self.h)

    def update(self, i, p, h):
        b, d = self.B[i], self.d[i]
        old = 1/(1+d*self.p[i])
        self.p[i] += p
        self.h[i] += h
        new = 1/(1+d*self.p[i])
        self.L = chol_add(self.L, np.sqrt(p*new*old)*b)
        self.rhs += b*old*(h-new*d*p*self.h[i])
        self.coef = solve(self.L, self.rhs)

    def project(self, B, d, ids=None):
        scale, shift = 1., 0.
        if ids is not None:
            scale = 1/(1+d*self.p[ids])
            shift = d*self.h[ids]
        return scale*(B@self.coef+shift), whiten(self.L,B)*np.asarray(scale)[...,None], scale*d


def forecast(y, mu, var, eta, v_eta):
    s2 = var+np.exp(eta+GH*np.sqrt(v_eta))
    return logsumexp(-.5*(LOG2PI+np.log(s2)+(y-mu)**2/s2), b=GW)


class ResponseGP:
    def __init__(self, basis="box", use_heteroscedastic=True):
        self.basis, self.hetero = basis, use_heteroscedastic
        self.D = self.steps = 0
        self.params = None
        self.ard_history = []

    @property
    def active(self):
        return int(self.enabled and (self.D if self.steps >= 12 else self.evidence)>0)

    @property
    def tau_eta(self):
        return self.slab[3] if self.active else 0.

    def fit(self, U, n, y, sse, draws=None, restart=False):
        X = transform_basis(U,self.basis)
        self.index = {x.tobytes():i for i,x in enumerate(np.asarray(U,float))}
        self.m, d = X.shape
        first = self.params is None
        df = n.sum()-len(n)
        deterministic = df>=4 and sse.sum()==0
        if first:
            self.center = X.mean(0)
            self.init = X-self.center
            self.offset = y.mean()
            self.unit = np.sqrt(max(y.var(),sse.sum()/n.sum(),1e-8))
            self.params = np.r_[0.,0.,np.full(d,.5*np.log(6/d))]
            self.a0 = np.log(max(sse.sum()/df/self.unit**2 if df and sse.sum() else .25,1e-8))
            self.level = self.a0
        X = X-self.center
        y, sse = (y-self.offset)/self.unit, sse/self.unit**2
        if deterministic:
            self.level = np.log(1e-8/self.unit**2)
        self.params, self.level, info = fit_kernel(
            X,n,y,sse,self.params,self.level,deterministic,first or restart)
        self.ard_history.append(info)
        self.fit_status = info["status"]
        self.phi = np.exp(self.params[2:])
        ids, self.L, B, residual = mean_features(X,self.params)
        self.Z = X[ids]
        self.null, self.slab_nodes, self.evidence, self.map, V = variance_fit(
            X,self.init,B,residual+1e-10,n,y,sse,self.level,self.a0,self.hetero and not deterministic)
        self.enabled = bool(self.slab_nodes)
        self.slab = combine_slab(self.slab_nodes) if self.enabled else None
        if deterministic:
            self.null = self.level, self.null[1]
        # There are at most 45 new designs before the next rebuild.
        self.B, self.V = (np.pad(a,((0,45),(0,0))) for a in (B,V))
        self.d = np.pad(residual+1e-10,(0,45))
        self.sites = []
        for k in range(1+int(self.enabled)):
            p = n*np.exp(-self._eta(V,k)[0])
            self.sites.append(Sites(self.B,self.d,p,p*y))

    def _field_residual(self,V):
        # _design stores centered features, including for newly opened sites.
        # Only the original, uncentered whitened basis projects the kernel.
        b = V+self.map[-1]
        return np.maximum(0.,1.-dot_rows(b,b))

    def _eta(self,V,k):
        if not k:
            return tuple(np.full(len(V),x) for x in self.null)
        a,b,cov,tau = self.slab
        F = np.column_stack((np.full(len(V),2.),tau*V))
        return a+V@b, dot_rows(F@cov,F)+tau**2*self._field_residual(V)

    def _eta_cov(self,V,k,ids):
        """Joint log-scale covariance with one shared residual per design."""
        if not k:
            return np.full((len(V),len(V)), self.null[1])
        _,_,cov,tau = self.slab
        F = np.column_stack((np.full(len(V),2.),tau*V))
        shared = np.equal.outer(ids,ids)
        return F@cov@F.T+shared*(tau**2*self._field_residual(V))

    def _design(self,U):
        if U is None:
            return self.B[:self.m], self.d[:self.m], self.V[:self.m], slice(self.m)
        U = np.atleast_2d(np.asarray(U,float))
        ids = np.fromiter((self.index.get(x.tobytes(),-1) for x in U),int,len(U))
        known = ids>=0
        if known.all():
            return self.B[ids],self.d[ids],self.V[ids],ids
        X = transform_basis(U,self.basis)-self.center
        sf, sl = np.exp(self.params[:2])
        F = whiten(self.L,kernel(X,self.Z,self.params))
        r = sf+sl*dot_rows(X,X)/X.shape[1]-dot_rows(F,F)
        B,d,V = np.column_stack((np.ones(len(X)),F)),np.maximum(0.,r)+1e-10,features(X,*self.map)
        if not known.any():
            return B,d,V,None
        j = ids[known]
        B[known],d[known],V[known] = self.B[j],self.d[j],self.V[j]
        # The unused last site has zero precision and natural parameter.
        return B,d,V,ids

    def _predict(self,design,k):
        B,d,V,ids = design
        mu, W, r = self.sites[k].project(B,d,ids)
        eta, v = self._eta(V,k)
        return self.offset+self.unit*mu, self.unit**2*(dot_rows(W,W)+r), eta+2*np.log(self.unit), v

    def predict(self,U=None):
        mu,var,eta,_ = self._predict(self._design(U),self.active)
        return mu,var,np.exp(eta)

    def predict_log_var(self,U=None):
        V = self.V[:self.m] if U is None else features(transform_basis(U,self.basis)-self.center,*self.map)
        eta,v = self._eta(V,self.active)
        return eta+2*np.log(self.unit), v

    def _before(self,x,i):
        if i==self.m:
            self.B[i], self.d[i], self.V[i] = (a[0] for a in self._design(x)[:3])
            self.index[np.asarray(x,float).tobytes()] = i
        ix = slice(i,i+1)
        design = self.B[ix],self.d[ix],self.V[ix],ix
        return [self._predict(design,k) for k in range(len(self.sites))]

    def prequential_score_step(self,x,y,i=None):
        if i is None:
            i = self.index.get(np.asarray(x,float).tobytes(),self.m)
        pred = self._before(x,i)
        scores = [forecast(y,*a) for a in pred]
        score = scores[self.active]
        self.D += scores[-1]-scores[0]
        self.steps += 1
        return score

    def update(self,x,y,i):
        if i==self.m:
            self.m += 1
        for k,site in enumerate(self.sites):
            p = np.exp(-self._eta(self.V[i:i+1],k)[0][0])
            site.update(i,p,p*(y-self.offset)/self.unit)



def mills(t):
    return np.sqrt(2/np.pi)/erfcx(-np.minimum(t,0)/np.sqrt(2)) * np.where(
        t>0, .5*np.exp(-.5*np.maximum(t,0)**2)/ndtr(np.maximum(t,0)), 1.)


def tilt_likelihood(n, mean, sse, events, mu, eta, tau, g):
    z = (mu-tau)*np.exp(-.5*eta)
    return (-.5*(n*(LOG2PI+eta)+(sse+n*(mean-mu)**2)*np.exp(-eta))
            + events*(log_ndtr(g)-log_ndtr(z))+(n-events)*(log_ndtr(-g)-log_ndtr(-z)))


def tilt_fisher(z, g, sd, grad):
    """Physical location and log base variance are the first two coordinates."""
    J = (mills(g)*mills(-g))[:,None,None]*grad[:,:,None]*grad[:,None,:]
    for s in (-1,1):
        p = ndtr(s*g)
        m1 = s*mills(s*z)
        m2 = 1-z*m1
        m3 = (z*z+2)*m1
        m4 = 3-z*(z*z+3)*m1
        J[:,0,0] += p*(m2-m1*m1)/sd**2
        J[:,0,1] += p*(m3-m1*m2)/(2*sd)
        J[:,1,1] += p*(m4-m2*m2)/4
    J[:,1,0] = J[:,0,1]
    return J


def _bin_terms(H, widths=None, ratios=False):
    """Log masses and the two endpoint densities divided by each bin mass."""
    a,b = H[:,:-1],H[:,1:]
    # Reflect toward the lower tail. The right endpoint now has larger density.
    flip = a+b > 0
    l,r = np.where(flip,-b,a),np.where(flip,-a,b)
    width = r-l if widths is None else widths
    high = log_ndtr(r)
    gap = log_ndtr(l)-high
    log_density_ratio = .5*(l+r)*width
    far = r < -8.
    if far.any():
        # Phi(l)/Phi(r) = phi(l)/phi(r) * mills(r)/mills(l). This avoids
        # subtracting two very large, nearly equal negative logarithms.
        gap[far] = log_density_ratio[far]+np.log(mills(r[far])/mills(l[far]))
    narrow = gap > -1e-7
    if narrow.any():
        # Integrate d log Phi / dx over a short interval. Use the pre-subtraction
        # widths when centering the cuts at a distant mu loses their spacing.
        gap[narrow] = -width[narrow]*mills(.5*(l[narrow]+r[narrow]))
    fraction = -np.expm1(gap)
    lp = np.column_stack((log_ndtr(H[:,0]), high+np.log(fraction), log_ndtr(-H[:,-1])))
    if not ratios:
        return lp
    near = mills(r)/fraction
    away = near*np.exp(log_density_ratio)
    lower = np.column_stack((np.where(flip,near,away), mills(-H[:,-1])))
    upper = np.column_stack((mills(H[:,0]), np.where(flip,away,near)))
    return lp,lower,upper


def bin_logprob(H):
    return _bin_terms(H)


class Ordinal:
    def __init__(self,y,tau):
        # The simulator's inverter clamp can differ by one ulp across days.
        q = np.quantile(y,[.25,.5,.75])
        tol = 8*np.spacing(max(1.,abs(tau),np.max(np.abs(q))))
        q = q[np.r_[np.diff(q)>tol,True] & (np.abs(q-tau)>tol)]
        if len(q)<2:
            spread = max(np.std(y),.01)
            q = np.unique(np.r_[q,tau-spread,tau+spread])
        self.cuts = np.sort(np.r_[q,tau])
        self.lo,self.hi,self.index = np.searchsorted(self.cuts,[q[0],q[-1],tau])
        self.free = np.delete(np.eye(len(self.cuts)-1),self.lo,axis=0)
        self.dim = len(self.free)
        grid = np.indices((len(GH),)*self.dim).reshape(self.dim,-1).T
        self.nodes = GH[grid]
        self.mass = GW[grid].prod(1)

    def _warp(self,h):
        """Warp cutpoints in physical units and differentiate free log increments."""
        a,b = self.lo,self.hi
        logits = h@self.free
        logits[:,a:b] -= logits[:,a:b].max(axis=1,keepdims=True)
        lengths = np.diff(self.cuts)*np.exp(logits)
        between = lengths[:,a:b]
        between *= ((self.cuts[b]-self.cuts[a])/between.sum(1))[:,None]
        deriv = lengths[:,:,None]*self.free.T
        deriv[:,a:b] -= (between/between.sum(1,keepdims=True))[:,:,None]*deriv[:,a:b].sum(1,keepdims=True)
        q = np.cumsum(np.column_stack((np.zeros(len(h)),lengths)),axis=1)
        dq = np.cumsum(np.pad(deriv,((0,0),(1,0),(0,0))),axis=1)
        return self.cuts[a]+q-q[:,a:a+1], dq-dq[:,a:a+1], lengths

    def transform(self,h):
        return self._warp(h)[:2]

    def law(self,mu,sd,h):
        Q, dQ, lengths = self._warp(h)
        H = (Q-mu[:,None])/sd[:,None]
        DH = np.concatenate((-np.ones_like(H)[:,:,None]/sd[:,None,None],
                             -.5*H[:,:,None],dQ/sd[:,None,None]),axis=2)
        lp,lower,upper = _bin_terms(H,lengths/sd[:,None],True)
        score = np.zeros((*lp.shape, DH.shape[-1]))
        score[:,:-1] += upper[:,:,None]*DH
        score[:,1:] -= lower[:,:,None]*DH
        J = (score.transpose(0,2,1)*np.exp(lp)[:,None,:]) @ score
        return lp, score, J, -H[:,self.index], -DH[:,self.index]

    def moments(self,mu,sd,lp):
        # E[X | bin] and E[X^2-1 | bin] for the standard normal completion.
        H = (self.cuts-mu[:,None])/sd[:,None]
        _,a,b = _bin_terms(H,np.diff(self.cuts)/sd[:,None],True)
        p = np.exp(lp)
        m = (p[:,1:]*a-p[:,:-1]*b)
        shift = m.sum(1)
        return shift, np.maximum(1+(H*m).sum(1)-shift**2,1e-14)


def component_probability(p0,p1,w):
    pi = (1-w)*p0+w*p1
    return pi, ndtri(np.clip(pi,1e-12,1-1e-12))



class ConstraintModel(ResponseGP):
    """Shared latent GP with a conditional threshold tilt or ordered-bin law."""
    def __init__(self,basis="box",use_heteroscedastic=True,tau=0.,alpha=.05,
                 tail_mode="tilt",use_tail_gp=True):
        super().__init__(basis,use_heteroscedastic)
        self.tau, self.za = tau,ndtri(alpha)
        if tail_mode not in ("tilt","ordinal"):
            raise ValueError(tail_mode)
        self.ordinal, self.tail = tail_mode=="ordinal",use_tail_gp
        self.D_tail = 0.

    @property
    def weight(self):
        return expit(self.D_tail+(self.log_bf if self.steps<12 else 0.)) if self.tail else 0.

    def _bin_fit(self,counts,k,warp=None,w=0.):
        """Fit the categorical location and scale at each amplitude node."""
        F,V = self.B[:self.m],self.V[:self.m]
        root = np.sqrt(self.d[:self.m])
        r = F.shape[1]
        zero = np.zeros((self.m,self.bins.dim))
        n = counts.sum(1)
        def loss(x,final=False):
            b,e,a = np.split(x,[r,r+self.m])
            u = F@b+root*e
            eta = self.a0+T@a
            sd = self.unit*np.exp(.5*eta)
            loc = self.offset+self.unit*u
            lp,S,J,_,_ = self.bins.law(loc,sd,zero)
            if w:
                alt = self.bins.law(loc,sd,warp)
                lp,S,J = ((1-w)*base+w*other for base,other in zip((lp,S,J),alt))
            score = np.einsum('ij,ijk->ik',counts,S)
            g = score[:,0]*self.unit
            if final:
                p = n*J[:,0,0]*self.unit**2
                cov = np.linalg.inv(np.eye(len(a))+(T.T*(n*J[:,1,1]))@T)
                return np.array([p,g+p*u]), (self.a0+2*a[0],tau*a[1:],cov,tau)
            grad = x-np.r_[F.T@g,root*g,T.T@score[:,1]]
            grad[0] -= x[0]
            return .5*(x[1:]@x[1:])-np.sum(counts*lp),grad
        site = self.sites[k]
        p,h = site.p[:self.m],site.h[:self.m]
        e = root*(h-p*(F@site.coef))/(1+root**2*p)
        nodes = self.slab_nodes if k else [(1.,(self.null[0],np.empty(0),None,0.))]
        params = np.zeros((2,self.m))
        fitted = []
        for mass,(level,coef,_,tau) in nodes:
            T = np.full((self.m,1),2.)
            if k:
                T = np.column_stack((T,tau*V))
            start = np.r_[site.coef,e,(level-self.a0)/2,coef/tau if k else coef]
            opt = minimize(loss,start,method="L-BFGS-B",jac=True,options=dict(maxiter=6 if w else 45))
            natural, node = loss(opt.x,True)
            params += mass*natural
            fitted.append((mass,node))
        self.sites[k] = Sites(self.B,self.d,*params)
        if k:
            self.slab_nodes = fitted
            self.slab = combine_slab(fitted)
        else:
            self.null = node[0],4*node[2][0,0]

    def _field(self,V):
        if self.ordinal:
            return .35*np.einsum("ij,ab->iajb",V,np.eye(self.bins.dim)).reshape(len(V),self.bins.dim,-1)
        return np.column_stack((np.full(len(V),.35),.35*V))

    def _delta_var(self,V):
        return .35**2*self._field_residual(V)

    def _warp_cov(self,V,A):
        C = (A@self.cov)@A.transpose(0,2,1)
        return C+self._delta_var(V)[:,None,None]*np.eye(self.bins.dim)

    def _conditional_offset(self,V,A):
        """Condition on a standard-normal log-slope draw, retaining its correlation."""
        scale = np.sqrt(self.cov[-1,-1])
        cross = A@self.cov[:-1,-1]/scale
        va = np.maximum(0.,dot_rows(A@self.cov[:-1,:-1],A)-cross**2)
        return scale,cross,va+self._delta_var(V)

    def fit(self,U,n,y,sse,draws,restart=False):
        raw = np.concatenate(draws)
        ids = np.repeat(np.arange(len(n)),n.astype(int))
        if self.ordinal:
            if self.params is None:
                self.bins = Ordinal(raw,self.tau)
                cuts = self.bins.cuts
                # Pilot units and kernel ranges depend only on frozen cuts and counts.
                self.centers = np.r_[cuts[0]-.5*np.diff(cuts)[0],.5*(cuts[:-1]+cuts[1:]),
                                     cuts[-1]+.5*np.diff(cuts)[-1]]
            counts = np.zeros((len(n),len(self.centers)))
            np.add.at(counts,(ids,np.searchsorted(self.bins.cuts,raw)),1)
            y = counts@self.centers/n
            sse = (counts*(self.centers-y[:,None])**2).sum(1)
        super().fit(U,n,y,sse,restart=restart)
        if self.ordinal:
            for k in range(len(self.sites)):
                self._bin_fit(counts,k)
            if not self.tail:
                size = self.bins.dim*self.V.shape[1]
                self.theta,self.cov = np.zeros(size),np.zeros((size,size))
        if not self.tail:
            return
        mu,_,noise = self.predict()
        sd = np.sqrt(noise)
        A = self._field(self.V[:self.m])
        if self.ordinal:
            def terms(v):
                h = A@v
                lp,S,J,_,_ = self.bins.law(mu,sd,h)
                G = np.einsum("ij,ijk->ik",counts,S[:,:,2:])
                return np.sum(counts*lp), np.einsum("ij,ijk->k",G,A), n[:,None,None]*J[:,2:,2:], A
        else:
            E = np.bincount(ids,raw>self.tau,minlength=len(n))
            z = (mu-self.tau)/sd
            def terms(v):
                slope = np.exp(.5*v[-1])
                g = z+A@v[:-1]+(slope-1)*(z-self.za)
                P,M = mills(g),mills(-g)
                score = E*P-(n-E)*M
                W = E*P*(P+g)+(n-E)*M*(M-g)
                T = np.column_stack((A,.5*slope*(z-self.za)))
                ll = E@log_ndtr(g)+(n-E)@log_ndtr(-g)
                return ll,T.T@score,W,T

        def loss(v):
            ll,g,_,_ = terms(v)
            return .5*(v@v)-ll, v-g
        zero = np.zeros(A.shape[-1]+int(not self.ordinal))
        opt = minimize(loss,zero,jac=True,method="L-BFGS-B",options=dict(maxiter=45))
        self.theta = opt.x
        _,grad,W,T = terms(self.theta)
        if self.ordinal:
            H = T.reshape(-1,len(zero)).T@(W@T).reshape(-1,len(zero))
        else:
            H = (T.T*W)@T
            H[-1,-1] -= .5*grad[-1]  # observed log-slope curvature
        H.flat[::len(H)+1] += 1
        self.cov = np.linalg.inv(H)
        if self.steps == 0:
            self.log_bf = loss(zero)[0]-opt.fun-.5*np.linalg.slogdet(H)[1]
        w = self.weight
        if self.ordinal and w > .1:
            for k in range(len(self.sites)):
                self._bin_fit(counts,k,A@self.theta,w)
        elif not self.ordinal:
            # Replace the Gaussian pilot by a Fisher site for the continuous
            # likelihood. The observed event changes both score and precision.
            for k in range(len(self.sites)):
                V = self.V[:self.m]
                loc,var,eta,_ = self._predict(self._design(None),k)
                if w > .1:
                    self._polish_scale(k,V,loc,var,n,y,sse,E,w)
                    eta = self._eta(V,k)[0]+2*np.log(self.unit)
                p,h = self._location(loc,eta,V,n,y,E,w)
                self.sites[k] = Sites(self.B,self.d,p,h)

    def _polish_scale(self,k,V,mu,var,n,y,sse,E,w):
        """One Fisher step at fixed location posterior, then refit location sites."""
        rss = sse+n*((y-mu)**2+var)
        a = self._field(V)@self.theta[:-1]
        r = np.exp(.5*self.theta[-1])
        def terms(eta):
            z = (mu-self.tau)*np.exp(-.5*eta)
            g = self.za+a+r*(z-self.za)
            ll = -.5*(n@eta+rss@np.exp(-eta))
            ll += w*(E@(log_ndtr(g)-log_ndtr(z))+(n-E)@(log_ndtr(-g)-log_ndtr(-z)))
            return ll,z,g

        def step(level,coef,cov,tau):
            T = np.full((len(n),1),2.)
            if k:
                T = np.column_stack((T,tau*V))
            u = np.r_[(level-self.a0)/2,coef/tau if k else coef]
            eta = self.a0+T@u+2*np.log(self.unit)
            ll,z,g = terms(eta)
            correction = r*(E*mills(g)-(n-E)*mills(-g))-(E*mills(z)-(n-E)*mills(-z))
            score = .5*(rss*np.exp(-eta)-n-w*z*correction)
            grad = np.column_stack((np.full(len(n),r),-.5*r*z))
            info = (1-w)*.5+w*tilt_fisher(z,g,np.ones(len(n)),grad)[:,1,1]
            C = np.linalg.inv(np.eye(len(u))+(T.T*(n*info))@T)
            du = C@(T.T@score-u)
            du /= max(1.,np.max(np.abs(T@du)))
            for _ in range(10):
                v = u+du
                if terms(eta+T@du)[0]-.5*(v@v) >= ll-.5*(u@u):
                    return self.a0+2*v[0],tau*v[1:],C,tau
                du *= .5
            return level,coef,cov,tau

        if k:
            self.slab_nodes = [(p,step(*node)) for p,node in self.slab_nodes]
            self.slab = combine_slab(self.slab_nodes)
        else:
            level,_,cov,_ = step(self.null[0],np.empty(0),np.array([[self.null[1]/4]]),0.)
            self.null = level,4*cov[0,0]

    def _location(self,mu,eta,V,n,y,E,w):
        sd = np.exp(.5*eta)
        z = (mu-self.tau)/sd
        a,r,_ = self._tilt(V,z)
        g = self.za+a+r*(z-self.za)
        correction = r*(E*mills(g)-(n-E)*mills(-g)) - (E*mills(z)-(n-E)*mills(-z))
        G = np.column_stack((r/sd,-.5*r*z))
        info = tilt_fisher(z,g,sd,G)[:,0,0]
        p = n*self.unit**2*((1-w)/sd**2+w*info)
        score = self.unit*(n*(y-mu)/sd**2+w*correction/sd)
        return p,score+p*(mu-self.offset)/self.unit

    def _tilt(self,V,z):
        A = self._field(V)
        slope = np.exp(.5*self.theta[-1])
        return A@self.theta[:-1],slope,np.column_stack((A,.5*slope*(z-self.za)))

    def _predictive_pair(self,V,y):
        """Integrate both observation laws before comparing their predictive scores."""
        mu,v,eta,ve = np.array(self.prior)[:,:,0].T[:,:,None]
        noise = np.exp(eta+np.sqrt(ve)*GH)
        sd = np.sqrt(noise+v)
        if self.ordinal:
            j = np.searchsorted(self.bins.cuts,y)
            def log_mass(cuts,widths):
                # Gaussian location convolution is exact conditional on each warp.
                shape = (len(mu),len(GH),len(cuts))
                H = (cuts-mu[:,:,None,None])/sd[:,:,None,None]
                widths = widths/sd[:,:,None,None]
                lp = _bin_terms(H.reshape(-1,H.shape[-1]),widths.reshape(-1,widths.shape[-1]))
                return lp[:,j].reshape(shape)
            lp0 = log_mass(self.bins.cuts[None],np.diff(self.bins.cuts)[None])[:,:,0]
            lp1 = lp0
            if self.tail:
                A = self._field(V)
                L = np.linalg.cholesky(self._warp_cov(V,A)[0])
                h = A@self.theta+self.bins.nodes@L.T
                cuts,_,widths = self.bins._warp(h)
                lp1 = logsumexp(log_mass(cuts,widths),axis=-1,b=self.bins.mass)
        else:
            lp0 = -.5*LOG2PI-np.log(sd)-.5*((y-mu)/sd)**2
            lp1 = lp0
            if self.tail:
                # Reweight the Gaussian density by E[Phi(s*g)/Phi(s*z) | y,eta].
                # Conditional on log slope, the normal offset integrates analytically.
                s = 1 if y>self.tau else -1
                gain = v/(noise+v)
                z = ((mu-self.tau+gain*(y-mu))/np.sqrt(noise))[:,:,None]+np.sqrt(gain)[:,:,None]*GH
                A = self._field(V)
                scale,cross,va = self._conditional_offset(V,A)
                r = np.exp(.5*(self.theta[-1]+scale*GH))
                g = self.za+A@self.theta[:-1]+cross*GH+r*(z[...,None]-self.za)
                ratio = log_ndtr(s*g/np.sqrt(1+va))-log_ndtr(s*z)[...,None]
                lp1 = lp0+logsumexp(ratio,axis=(-2,-1),b=GW[:,None]*GW)
        return logsumexp(np.stack((lp0,lp1),axis=1),axis=-1,b=GW)

    def prequential_score_step(self,x,y,i=None):
        if i is None:
            i = self.index.get(np.asarray(x,float).tobytes(),self.m)
        self.prior = self._before(x,i)
        w,k = self.weight,self.active
        pair = self._predictive_pair(self.V[i:i+1],y)
        marginal = logsumexp(pair,axis=1,b=[1-w,w])
        self.D += marginal[-1]-marginal[0]
        self.D_tail += pair[k,1]-pair[k,0]
        self.steps += 1
        self.before_k,self.before_w = k,w
        return marginal[k]

    def _update_tilt(self,V,y):
        mu,var,eta,_ = self.prior[self.before_k]
        sd = np.exp(.5*eta[0])
        z = (mu[0]-self.tau)/sd
        att = sd/np.sqrt(sd**2+var[0])
        s = 1 if y>self.tau else -1
        A = self._field(V)[0]
        def signed(v):
            return s*att*(self.za+A@v[:-1]+np.exp(.5*v[-1])*(z-self.za))
        u = signed(self.theta)
        T = att*np.r_[A,.5*np.exp(.5*self.theta[-1])*(z-self.za)]
        m = mills(u)
        # Observed probit information tends to one for a surprising event.
        W = max(m*(m+u) if u > -1e5 else 1.-1./u**2, np.finfo(float).tiny)
        b = self.cov@T
        variance = T@b
        den = 1+W*variance
        scale = s*m/den
        # For step = scale * cov @ T the squared prior norm is scale² T' cov T.
        scale /= max(1.,abs(scale)*np.sqrt(variance)/2)
        baseline = log_ndtr(u)
        for _ in range(16):
            trial = self.theta+scale*b
            if log_ndtr(signed(trial))-.5*scale**2*variance >= baseline:
                self.theta = trial
                break
            scale *= .5
        self.cov -= np.outer(b,b)*(W/den)

    def update(self,x,y,i):
        V = self.V[i:i+1]
        if self.ordinal:
            A = self._field(V)
            j = np.searchsorted(self.bins.cuts,y)
            h = A@self.theta
            w = self.before_w
            for k,(mu,_,eta,_) in enumerate(self.prior):
                sd = np.exp(.5*eta)
                _,S0,J0,_,_ = self.bins.law(mu,sd,np.zeros_like(h))
                lp,S,J,_,_ = self.bins.law(mu,sd,h)
                p = self.unit**2*((1-w)*J0[0,0,0]+w*J[0,0,0])
                score = self.unit*((1-w)*S0[0,j,0]+w*S[0,j,0])
                self.sites[k].update(i,p,score+p*(mu[0]-self.offset)/self.unit)
                if self.tail and k==self.before_k:
                    G = S[0,j,2:]@A[0]
                    R = A[0]@self.cov
                    self.cov -= R.T@np.linalg.solve(np.eye(len(R))+J[0,2:,2:]@R@A[0].T,J[0,2:,2:]@R)
                    step = self.cov@G
                    dh = A[0]@step
                    norm2 = step@G-dh@J[0,2:,2:]@dh
                    scale = 1/max(1.,np.sqrt(max(norm2,0.))/2)
                    for _ in range(16):
                        val = self.bins.law(mu,sd,h+scale*dh)[0][0,j]
                        if val-.5*scale**2*norm2 >= lp[0,j]:
                            self.theta += scale*step
                            break
                        scale *= .5
            self.m += int(i==self.m)
        else:
            if self.tail:
                for k,(mu,_,eta,_) in enumerate(self.prior):
                    p,h = self._location(mu,eta,V,1.,y,float(y>self.tau),self.before_w)
                    self.sites[k].update(i,p[0],h[0])
                self.m += int(i==self.m)
                self._update_tilt(V,y)
            else:
                super().update(x,y,i)



    def predict_chance(self,U=None):
        design = self._design(U)
        V = design[2]
        mu,var,eta,ve = self._predict(design,self.active)
        sd = np.exp(.5*eta)
        z = (mu-self.tau)/sd
        sigma = np.exp(.5*(eta[:,None]+np.sqrt(ve[:,None])*GH))
        p0 = ndtr((self.tau-mu[:,None]+self.za*sigma)/np.sqrt(var[:,None]))@GW
        q0 = ndtri(np.clip(p0,1e-12,1-1e-12))
        grad0 = np.column_stack((1/sd,-.5*z))
        J0 = np.zeros((len(z),2,2))
        J0[:,0,0],J0[:,1,1] = 1/sd**2,.5
        V0 = np.zeros_like(J0)
        V0[:,0,0],V0[:,1,1] = var,ve
        null = p0,q0,V0,J0,grad0
        if not self.tail:
            return p0,q0,*null,*null,np.zeros_like(p0),eta
        w = self.weight
        if self.ordinal:
            A = self._field(V)
            h = A@self.theta
            lp,_,J,g,grad = self.bins.law(mu,sd,h)
            C = self._warp_cov(V,A)
            threshold = mu-sd*g
            slope = -grad[:,2:]*sd[:,None]
            dv = np.einsum('ij,ijk,ik->i',slope,C,slope)
            p1 = ndtr(((threshold-mu)[:,None]+self.za*sigma)/np.sqrt((var+dv)[:,None]))@GW
            shift,ratio = self.bins.moments(mu,sd,lp)
        else:
            a,r,T = self._tilt(V,z)
            g = self.za+a+r*(z-self.za)
            grad = np.column_stack((r/sd,-.5*r*z,np.ones(len(z))))
            C = (dot_rows(T@self.cov,T)+self._delta_var(V))[:,None,None]
            J = tilt_fisher(z,g,sd,grad)
            # Condition the intercept+field on kappa. Integrate over kappa
            # and eta separately, integrating mu and the offset analytically.
            A = T[:,:-1]
            scale,cross,va = self._conditional_offset(V,A)
            p1 = np.zeros(len(z))
            for node,mass in zip(GH,GW):
                inv = np.exp(-.5*node*scale)/r
                cut = self.za-inv*(a+node*cross)
                den = np.sqrt(var[:,None]+va[:,None]*(inv*sigma)**2)
                p1 += mass*(ndtr((self.tau-mu[:,None]+cut[:,None]*sigma)/den)@GW)
            shift = ndtr(g)*mills(z)-ndtr(-g)*mills(-z)
            ratio = np.maximum(1-z*shift-shift**2,1e-14)
        pi,q = component_probability(p0,p1,w)
        local = np.zeros_like(J)
        local[:,0,0],local[:,1,1] = var,ve
        local[:,2:,2:] = C
        q1 = ndtri(np.clip(p1,1e-12,1-1e-12))
        phys = eta+np.log((1-w)+w*ratio+w*(1-w)*shift**2)
        return pi,q,*null,p1,q1,local,J,grad,np.full_like(pi,w),phys

    def correlation(self,ids):
        """Delta-method posterior correlation of latent g at shortlisted sites."""
        k = self.active
        B,d,V = self.B[ids],self.d[ids],self.V[ids]
        u,W,res = self.sites[k].project(B,d,ids)
        mu = self.offset+self.unit*u
        sd = self.unit*np.exp(.5*self._eta(V,k)[0])
        z = (mu-self.tau)/sd
        shared = np.equal.outer(ids,ids)
        C = (W@W.T+shared*res)*self.unit**2/np.outer(sd,sd)
        Ce = self._eta_cov(V,k,ids)
        base = C+.25*Ce*np.outer(z,z)
        if self.tail:
            residual = shared*self._delta_var(V)
            if self.ordinal:
                A = self._field(V)
                _,_,_,g,grad = self.bins.law(mu,sd,A@self.theta)
                T = np.einsum("ij,ijk->ik",grad[:,2:],A)
                residual *= grad[:,2:]@grad[:,2:].T
                tilted = C+.25*Ce*np.outer(g,g)
            else:
                a,r,T = self._tilt(V,z)
                g = self.za+a+r*(z-self.za)
                tilted = r*r*base
            w = self.weight
            base = (1-w)*base+w*(tilted+T@self.cov@T.T+residual)+w*(1-w)*np.outer(g-z,g-z)
        return np.clip(base/np.sqrt(np.outer(base.diagonal(),base.diagonal())),-1.,1.)

