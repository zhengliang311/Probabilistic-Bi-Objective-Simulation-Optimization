"""Inducing-feature REML and threshold-consistent observation laws.

All likelihoods are conditional on empirical-Bayes kernels. Within an epoch
the Gaussian updates are exact at fixed features and scales. Non-Gaussian
updates use local quadratic sites, rebuilt from sufficient statistics.
"""
from dataclasses import dataclass

import numpy as np
from scipy.fft import dct
from scipy.linalg import cho_solve, solve_triangular
from scipy.optimize import minimize
from scipy.spatial.distance import cdist, pdist
from scipy.special import erfcx, log_ndtr, ndtr, ndtri, expit, roots_hermitenorm

GH, GW = roots_hermitenorm(5)
GW /= GW.sum()
LOG2PI = np.log(2*np.pi)


LOW, HIGH = np.log([1e-6, 1e4])
EPS = 1e-3
TILT_PREC = 1 / np.square([.75, .60])


def softplus(x):
    return np.log1p(np.exp(-np.abs(x))) + np.maximum(x, 0.)


def link(h):
    # Subtract the two linear pieces first in the positive tail.
    t = np.minimum(h, HIGH)
    return np.where(h > HIGH, HIGH + softplus(LOW-h) - softplus(HIGH-h),
                    LOW + softplus(t-LOW) - softplus(t-HIGH))


def link_deriv(h):
    return expit(h-LOW)-expit(h-HIGH)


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


def reml(B, residual, eta, n, y, sse, *, score_only=False):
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
    return ell, g, a, diag, T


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


def fit_kernel(X, n, y, sse, params, eta0, restart):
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
        try:
            L = np.linalg.cholesky(G)
        except np.linalg.LinAlgError:
            # Nearly collinear trial knots at large amplitude can lose
            # the absolute jitter in floating point.
            G.flat[::len(G)+1] += 1e-11*G.diagonal().max()
            L = np.linalg.cholesky(G)
        F = whiten(L, K)
        res = np.maximum(sf+sl*diag-dot_rows(F,F), 0.)
        B = np.column_stack((np.ones(m), F))
        ell, score, a, pd, T = reml(B, res+1e-10, link(p[2]), n, y, sse)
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
        return -ell+shift@shift/8, -np.r_[g0,g1,score.sum()*link_deriv(p[2]),grad.sum() if len(p)==4 else grad]

    limits = [(-12., 8.)]*2 + [(LOW-4.,HIGH+4.)]
    p = np.r_[params[:2], eta0, params[2:]]
    if restart:
        iso = minimize(loss, np.r_[p[:3], center], jac=True, method="L-BFGS-B",
                       bounds=limits+[(-7.,3.)], options=dict(maxiter=50,ftol=1e-7))
        p = np.r_[iso.x[:3], np.repeat(iso.x[3], d)]
    bounds = limits+[(-7.,3.)]*d
    lower, upper = np.asarray(bounds).T

    def ard(start, budget):
        fit = minimize(loss, start, jac=True, method="L-BFGS-B", bounds=bounds,
                       options=dict(maxiter=budget,ftol=1e-7,gtol=1e-3))
        # L-BFGS-B projected gradient.
        pg = np.max(np.abs(fit.x-np.clip(fit.x-fit.jac, lower, upper)))
        return fit, float(pg)

    fit, pg = ard(p, 70 if restart else 55)
    iterations = fit.nit
    info = dict(iso_status=int(iso.status) if restart else 0, iterations=int(iterations), projected_gradient=pg,
                status=int(fit.status), reason=str(fit.message))
    return fit.x[np.r_[0:2,3:d+3]], fit.x[2], info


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



def pd_inverse(a):
    L = np.linalg.cholesky((a+a.T)*.5)
    if not np.isfinite(L).all():
        raise FloatingPointError("nonfinite precision")
    return solve(L, np.eye(len(L)))


class Sites:
    """FITC location conditional on scale and tilt.

    The site's natural mean is affine in the other coefficients. Maintaining
    its derivative allows mixed Fisher terms without a dense site covariance.
    """
    def __init__(self, B, d, precision, rhs, dim=0):
        self.B, self.d = B, d
        self.p, self.h = np.zeros((2, len(B)))
        self.p[:len(precision)], self.h[:len(rhs)] = precision, rhs
        w = 1/(1+d*self.p)
        self.L, self.coef = factor(B, w*self.p, w*self.h)
        self.cross = np.zeros((len(B), dim))
        self.slope = np.zeros((B.shape[1], dim))

    def update(self, i, p, h, cross=None):
        b, d = self.B[i], self.d[i]
        w = 1/(1+d*self.p[i])
        direction = solve(self.L,b)
        gain = direction*w/(1+p*w*(d+w*(b@direction)))
        self.coef += gain * (h-p*w*(b@self.coef+d*self.h[i]))
        if cross is not None:
            self.slope += np.outer(gain, cross-p*w*(b@self.slope+d*self.cross[i]))
            self.cross[i] += cross
        self.p[i] += p
        self.h[i] += h
        self.L = chol_add(self.L, np.sqrt(p*w/(1+d*self.p[i]))*b)

    def project(self, B, d, ids=None):
        w, shift = 1., 0.
        if ids is not None:
            w = 1/(1+d*self.p[ids])
            shift = d*self.h[ids]
        return w*(B@self.coef+shift), whiten(self.L,B)*np.asarray(w)[...,None], w*d

    def regression(self, B, d, ids):
        M = B@self.slope
        if ids is not None:
            M = (M + d[:,None]*self.cross[ids])/(1+d*self.p[ids])[:,None]
        return M


class ResidualMap:
    def __init__(self, Z, init, ell):
        self.ell = ell
        ids = pivots(Z, self.kernel, np.ones(len(Z)), 24)
        self.knots = Z[ids]
        self.L = np.linalg.cholesky(self.kernel(self.knots, self.knots)+1e-11*np.eye(len(ids)))
        self.C = np.linalg.lstsq(linear(init), self.raw(init), rcond=None)[0]

    def kernel(self, x, y):
        return matern(cdist(x,y)*(np.sqrt(5)/self.ell))

    def raw(self, x):
        return whiten(self.L, self.kernel(x,self.knots))

    def __call__(self, x):
        return self.raw(x)-linear(x)@self.C


def linear(z):
    return np.column_stack((np.ones(len(z)), z))


def prior(x, a0, d, penalty):
    """Negative log prior, derivative and Hessian diagonal, at fixed amplitude."""
    b = x[1:d+1]
    root = np.hypot(b, EPS)
    u = x[d+1:]
    loss = .125*(x[0]-a0)**2 + penalty*(root-EPS).sum() + .5*(u@u)
    grad = np.r_[.25*(x[0]-a0), penalty*b/root, u]
    curvature = np.r_[.25, penalty*EPS**2/root**3, np.ones(len(u))]
    return loss, grad, curvature


@dataclass
class Scale:
    A: np.ndarray
    coef: np.ndarray
    cov: np.ndarray
    tau: float
    field: ResidualMap | None
    active: np.ndarray
    gradient: float
    failed: bool


def variance_fit(Z, init, B, residual, n, y, sse, level, a0, penalty, previous=None,
                 length=None, slab=True):
    """Woodbury REML, including all singletons. Profile a local log-length grid."""
    m, d = Z.shape
    def evaluate(eta):
        return reml(B,residual,eta,n,y,sse,score_only=True)[:2]

    def finish(A, x, tau, field, opt, active):
        h = A@x
        eta = link(h)
        _,_,_,_,T = reml(B,residual,eta,n,y,sse)
        D = np.exp(eta)/n
        w = 1/(D+residual)
        P = -(T@B.T)*w
        P.flat[::m+1] += w
        F = A*link_deriv(h)[:,None]
        U = F*D[:,None]
        info = .5*((F.T*(n-1))@F + U.T@((P*P)@U))
        info.flat[::len(x)+1] += prior(x,a0,len(active),penalty)[2]
        return Scale(A,x,pd_inverse(info),tau,field,active,float(abs(opt.jac).max()),not opt.success)

    def constant(x):
        ll,g = evaluate(link(x[0]))
        return .125*(x[0]-a0)**2-ll, np.array([.25*(x[0]-a0)-g.sum()*link_deriv(x[0])])

    opt = minimize(constant,[level],jac=True,method="L-BFGS-B")
    null = finish(np.ones((m,1)),opt.x,0.,None,opt,np.empty(0,int))
    if not slab:
        return [null]
    X = linear(Z)
    scale = np.sqrt(max(1.,.5*n.sum()))
    beta = np.r_[opt.x, np.zeros(d)]
    if previous is not None:
        beta[1+previous.scale.active] = previous.x[1:1+len(previous.scale.active)]

    # All coordinates compete in a smooth sparse fit. Use the universal
    # threshold in standard-error units to identify the active trend for
    # refitting. This avoids treating every smoothed zero as a free slope.
    def trend_loss(v):
        x = v/scale
        h = X@x
        ll,s = evaluate(link(h))
        cost,grad,_ = prior(x,a0,d,penalty)
        return cost-ll, (grad-X.T@(s*link_deriv(h)))/scale

    pilot = minimize(trend_loss,beta*scale,jac=True,method="L-BFGS-B",
                     options=dict(maxiter=90,ftol=1e-7))
    beta = pilot.x/scale
    h = X@beta
    _,_,_,diag,_ = reml(B,residual,link(h),n,y,sse)
    w = .5*(n-1+(diag*np.exp(link(h))/n)**2)*link_deriv(h)**2
    rms = np.sqrt(w@((Z-(w@Z)/max(w.sum(),1e-20))**2))
    selected = np.flatnonzero(abs(beta[1:])*rms > np.sqrt(2*np.log(max(d,2))))
    X = linear(Z[:,selected])
    beta = beta[np.r_[0,selected+1]]
    d = len(selected)
    # Set a unit prior budget for E[||tau u||^2] across residual ranks.
    tau_sd = 1/np.sqrt(min(m,24))
    def solve_at(field, start, iterations):
        R = field(Z)
        def objective(v):
            x, tau = v[:-1].copy(), v[-1]
            x[:d+1] /= scale
            a, u = x[:d+1], x[d+1:]
            trend = R@u
            h = X@a+tau*trend
            ll,s = evaluate(link(h))
            g = s*link_deriv(h)
            cost,grad,_ = prior(x,a0,d,penalty)
            grad[:d+1] = (grad[:d+1]-X.T@g)/scale
            grad[d+1:] -= tau*(R.T@g)
            return cost+.5*(tau/tau_sd)**2-ll, np.r_[grad,tau/tau_sd**2-trend@g]
        bounds = [(None,None)]*(len(start)-1)+[(0.,None)]
        opt = minimize(objective,start,jac=True,method="L-BFGS-B",bounds=bounds,
                       options=dict(maxiter=iterations,ftol=1e-8,maxcor=12))
        return opt,R

    # Warm start both the length and linear coefficients. Pivot sets can
    # change between rebuilds, so restart residual coefficients in each map.
    grid = np.unique(np.clip(length*np.exp([0.,-.4,.4]),.2,4.))
    radius = np.median(pdist(init))
    trials = []
    for ell in grid:
        field = ResidualMap(Z,init,ell*radius)
        start = np.r_[beta*scale,np.zeros(len(field.knots)),tau_sd]
        sol,R = solve_at(field,start,8)
        trials.append((sol.fun,field,sol.x))
    _,field,start = min(trials,key=lambda t:t[0])
    sol,R = solve_at(field,start,90)
    x,tau = sol.x[:-1].copy(),sol.x[-1]
    x[:d+1] /= scale
    slab_fit = finish(np.column_stack((X,tau*R)),x,tau,field,sol,selected)
    slab_fit.failed |= not pilot.success
    return [null,slab_fit]


def attenuated_tilt(z, h, za, theta):
    """Event probit argument and both partials after integrating location."""
    a,k = theta
    r = np.exp(.5*k)
    delta = r*(z-za)
    g = za+a+delta
    D = 1+r*r*h
    inv = 1/np.sqrt(D)
    return g*inv, inv, .5*inv*(delta-g*(D-1)/D)


def cut_fit(z, n, events, za):
    A = np.column_stack((np.ones(len(n)),z-za))
    prec = np.array([TILT_PREC[0],4*TILT_PREC[1]])
    def fun(v):
        g = za+A@v
        delta = v-[0.,1.]
        s = events*mills(g)-(n-events)*mills(-g)
        return (.5*(prec*delta)@delta-events@log_ndtr(g)-(n-events)@log_ndtr(-g),
                prec*delta-A.T@s)
    fit = minimize(fun,[0.,1.],jac=True,method="L-BFGS-B",bounds=[(None,None),(.2,None)])
    a,r = fit.x
    g = za+A@fit.x
    C = pd_inverse(np.diag(prec)+(A.T*(n*mills(g)*mills(-g)))@A)
    convert = np.array([1.,2/r])
    return np.array([a,2*np.log(r)]),C*np.outer(convert,convert),fit

def joint_fit(B, residual, scale, n, y, sse, events, tau, za, a0, penalty, dim):
    """Natural-gradient location steps and conditional Fisher steps on one J.

    Q is over inducing coefficients (flat intercept) and independent prior
    FITC residuals. KL is relative to that measure, up to a fixed constant.
    Its trace term uses tr(P_prior Q) = rank - sum_i p_i Var_Q(mu_i).
    """
    A = scale.A
    m,k = A.shape
    x = np.r_[scale.coef,0.,0.]
    d = len(scale.active)
    counts = n[:,None]
    hits = events[:,None]
    def location(p, rhs):
        site = Sites(B,residual,p,rhs,k+2)
        mu,W,rem = site.project(B[:m],residual[:m],slice(m))
        v = dot_rows(W,W)+rem
        err = rem*(rhs-p*(B[:m]@site.coef))
        norm = site.coef[1:]@site.coef[1:] + np.sum(err**2/residual[:m])
        logdet = 2*np.log(site.L.diagonal()).sum()+np.log1p(residual[:m]*p).sum()
        kl = .5*(logdet+norm-p@v)
        return site,mu,v,kl

    def objective(Q,x,derivatives=False):
        site,mu,v,kl = Q
        h = A@x[:k]
        eta = link(h)[:,None]
        sd = np.exp(.5*eta)
        loc = mu[:,None]+np.sqrt(v[:,None])*GH
        z = (loc-tau)/sd
        r = np.exp(.5*x[-1])
        g = za+x[-2]+r*(z-za)
        ll = tilt_likelihood(counts,y[:,None],sse[:,None],hits,loc,eta,tau,g)
        cost,pg,ph = prior(x[:k],a0,d,penalty)
        val = kl+cost+.5*(TILT_PREC*x[-2:])@x[-2:]-(ll@GW).sum()
        if not derivatives:
            return val
        sign = hits*mills(g)-(counts-hits)*mills(-g)
        corr = r*sign-(hits*mills(z)-(counts-hits)*mills(-z))
        sloc = (counts*(y[:,None]-loc)/sd+corr)/sd
        # Differentiate the actual five-node rule with respect to site SD.
        target_p = np.maximum(1e-10,-(sloc@(GW*GH))/np.sqrt(v))
        target_h = sloc@GW+target_p*mu
        se = .5*((sse[:,None]+counts*(y[:,None]-loc)**2)/sd**2-counts-z*corr)
        dk = .5*r*(z-za)
        dh = link_deriv(h)
        grad = np.r_[pg-A.T@(dh*(se@GW)), TILT_PREC*x[-2:]-
                     np.array([(sign@GW).sum(),((sign*dk)@GW).sum()])]
        jac = np.stack((np.broadcast_to(r/sd,z.shape),-.5*r*z,np.ones_like(z),dk),axis=-1)
        J = tilt_fisher(z.ravel(),g.ravel(),np.broadcast_to(sd,z.shape).ravel(),
                        jac.reshape(-1,4)).reshape(m,len(GH),4,4)
        J = np.einsum("ijkl,j,i->ikl",J,GW,n)
        F = A*dh[:,None]
        info = np.diag(np.r_[ph,TILT_PREC])
        info[:k,:k] += (F.T*J[:,1,1])@F
        info[:k,k:] = F.T@J[:,1,2:]
        info[k:,:k] = info[:k,k:].T
        info[k:,k:] += J[:,2:,2:].sum(0)
        return val,grad,pd_inverse(info),target_p,target_h,J

    p = n*np.exp(-link(A@x[:k]))
    rhs = p*y
    Q = location(p,rhs)
    history = [float(objective(Q,x))]
    for iteration in range(24):
        value,grad,C,tp,th,J = objective(Q,x,True)
        if (max(abs(grad)*np.sqrt(C.diagonal())) < .01 and max(abs(tp-p)/(1+p)) < .01
                and max(abs(th-rhs-(tp-p)*Q[1])*np.sqrt(Q[2])) < .01):
            break
        dx = -C@grad
        step = 1/max(1.,abs(A@dx[:k]).max(),np.linalg.norm(dx[k:]))
        for _ in range(12):
            trial = x+step*dx
            val = objective(Q,trial)
            if np.isfinite(val) and val < value:
                x,value = trial,val
                history.append(float(val))
                break
            step *= .5
        value,grad,C,tp,th,J = objective(Q,x,True)
        step = 1.
        for _ in range(10):
            pp,hh = p+step*(tp-p),rhs+step*(th-rhs)
            candidate = location(pp,hh)
            val = objective(candidate,x)
            if np.isfinite(val) and val < value:
                Q,p,rhs = candidate,pp,hh
                history.append(float(val))
                break
            step *= .5
    value,grad,C,tp,th,J = objective(Q,x,True)
    stationarity = max(float(max(abs(grad)*np.sqrt(C.diagonal()))),
                       float(max(abs(tp-p)/(1+p))),
                       float(max(abs(th-rhs-(tp-p)*Q[1])*np.sqrt(Q[2]))))
    if not np.isfinite(value+stationarity):
        raise FloatingPointError("invalid tilt fit")
    return Q[0], x, C, history, stationarity


def score_grid(tau=None):
    u = (np.arange(15)+.5)/15
    t = np.log(u/(1-u))
    if tau is None:
        return t,np.full(15,1/15)
    return np.r_[t,tau],np.r_[np.full(15,.5/15),.5]


def cdf_score(F, y, grid):
    t,w = grid
    return float(np.clip(w@np.square(F-(y<=t)),0.,1.))


class State:
    """One fitted law; the other variance law is used only for scoring."""
    def __init__(self, scale, B, d, n, y, sse, events, model):
        self.scale = scale
        self.k = len(scale.coef)
        self.x = scale.coef.copy()
        self.C = scale.cov
        self.tail = model.tail
        self.joint = self.tail and model.tail_mode=="joint_tilt"
        self.history = []
        self.failed = scale.failed
        self.gradient = scale.gradient
        self.fallback = False
        if self.joint:
            try:
                fitted = joint_fit(B,d,scale,n,y,sse,events,model.threshold,model.za,
                                   model.a0,model.penalty,model.init.shape[1])
                self.site,self.x,self.C,self.history,self.gradient = fitted
                self.failed |= self.gradient > .02
                return
            except (np.linalg.LinAlgError, FloatingPointError):
                self.tail = self.joint = False
                self.failed = self.fallback = True
        sd = np.exp(.5*link(scale.A@self.x))
        p = n/sd**2
        self.site = Sites(B,d,p,p*y)
        if self.tail:
            mu = self.site.project(B[:len(n)],d[:len(n)],slice(len(n)))[0]
            theta,T,fit = cut_fit((mu-model.threshold)/sd,n,events,model.za)
            self.x = np.r_[self.x,theta]
            self.C = np.zeros((self.k+2,self.k+2))
            self.C[:self.k,:self.k] = scale.cov
            self.C[-2:,-2:] = T
            self.failed |= not fit.success

    @property
    def theta(self):
        return self.x[-2:] if self.tail else np.zeros(2)

    def local(self,design):
        B,d,F,ids = design
        A = F if self.scale.field else F[:,:1]
        mu,W,rem = self.site.project(B,d,ids)
        vc = dot_rows(W,W)+rem
        h = A@self.x[:self.k]
        size = 4 if self.tail else 2
        V = np.zeros((len(B),size,size))
        V[:,0,0] = vc
        V[:,1,1] = dot_rows(A@self.C[:self.k,:self.k],A)
        if self.tail:
            V[:,2:,2:] = self.C[-2:,-2:]
            V[:,1,2:] = V[:,2:,1] = A@self.C[:self.k, -2:]
        M = None
        if self.joint:
            M = self.site.regression(B,d,ids)
            mu += M@self.x
            R = M@self.C
            V[:,0,0] += dot_rows(R,M)
            V[:,0,1] = V[:,1,0] = dot_rows(R[:,:self.k],A)
            V[:,0,2:] = V[:,2:,0] = R[:,self.k:]
        return mu,h,V,A,M,vc,W,rem


def observation_info(state, mu, h, V, tau, za):
    """Fisher experiment in standardized (location, unlinked scale, a, kappa).

    Conditional side densities give magnitude information. The integrated
    sign channel uses the attenuated tilt derivatives at the pre-draw state.
    """
    eta,dh = link(h),link_deriv(h)
    sd = np.exp(.5*eta)
    z = (mu-tau)/sd
    J = np.zeros_like(V)
    if not state.tail:
        J[:,0,0],J[:,1,1] = 1/sd**2,.5*dh**2
        return J,np.column_stack((1/sd,-.5*z*dh))
    a,k = state.theta
    r = np.exp(.5*k)
    g = za+a+r*(z-za)
    grad = np.column_stack((r/sd,-.5*r*z*dh,np.ones(len(z)),.5*r*(z-za)))
    if state.joint:
        J = tilt_fisher(z,g,sd,np.zeros_like(grad))
        J[:,1,:] *= dh[:,None]
        J[:,:,1] *= dh[:,None]
        u,da,dk = attenuated_tilt(z,V[:,0,0]/sd**2,za,state.theta)
        H = np.column_stack((r/sd*da,.5*dh*da*(-r*z+g*(1-da**2)),da,dk))
        J += (mills(u)*mills(-u))[:,None,None]*H[:,:,None]*H[:,None,:]
    else:
        J[:,0,0],J[:,1,1] = 1/sd**2,.5*dh**2
        u,da,dk = attenuated_tilt(z,V[:,0,0]/sd**2,za,state.theta)
        H = np.column_stack((da,dk))
        J[:,2:,2:] = (mills(u)*mills(-u))[:,None,None]*H[:,:,None]*H[:,None,:]
    return J,grad

def assimilate(state, local, i, y, tau, za):
    mu,h,V,A,M,vc,_,_ = local
    J = observation_info(state,mu,h,V,tau,za)[0][0]
    mu,h,vc = mu[0],h[0],vc[0]
    sd = np.exp(.5*link(h))
    z = (mu-tau)/sd
    e = (y-mu)/sd
    score = np.zeros(len(J))
    corr = 0.
    if state.tail:
        sign = 1 if y>tau else -1
        a,k = state.theta
        r = np.exp(.5*k)
        if state.joint:
            g = za+a+r*(z-za)
            corr = sign*(r*mills(sign*g)-mills(sign*z))
        ratio = V[0,0,0]/sd**2
        t,da,dk = attenuated_tilt(z,ratio,za,state.theta)
        score[2:] = sign*mills(sign*t)*np.array([da,dk])
    score[0] = (e+corr)/sd
    score[1] = .5*(e*e-1-z*corr)*link_deriv(h)
    # Eliminate the conditional location innovation. The remaining likelihood
    # is rank <=4 in the other coefficients, even with correlated directions.
    D = np.zeros((len(J),len(state.x)))
    D[1,:state.k] = A[0]
    if state.tail:
        D[2:,-2:] = np.eye(2)
    if state.joint:
        D[0] = M[0]
    p = J[0,0]
    proj = J[:,0]*(vc/(1+p*vc))
    info = J-np.outer(proj,J[0])
    R = D@state.C
    delta = np.linalg.solve(np.eye(len(J))+info@(R@D.T),info@R)
    C = state.C-R.T@delta
    state.C = .5*(C+C.T)
    move = state.C@D.T@(score-proj*score[0])
    # Bound the standardized scale step after a surprise. Location is
    # conditioned on the accepted coefficients, including its mixed term.
    move /= max(1.,abs(D[1]@move),np.sqrt(max(0.,move@D.T@(score-proj*score[0])))/2)
    if state.tail:
        for _ in range(14):
            trial = state.theta+move[-2:]
            after = attenuated_tilt(z,ratio,za,trial)[0]
            if log_ndtr(sign*after) >= log_ndtr(sign*t) and (state.joint or trial[1]>=2*np.log(.2)):
                break
            move[-2:] *= .5
        else:
            move[-2:] = 0.
    cross = -J[0,1:]@D[1:]
    state.site.update(i,p,p*mu+score[0]-cross@state.x,cross if state.joint else None)
    state.x += move


def predictive_cdf(state, local, grid, tau, za):
    """Integrate the normalized law over the pre-outcome Gaussian factor."""
    mu,h,V = local[:3]
    mu,h,V = mu[0],h[0],V[0]
    sd = np.exp(.5*link(h+np.sqrt(V[1,1])*GH))
    # Condition on h. Use common positive quadrature weights for the
    # tilted law and its Gaussian diagnostic, preserving CDF monotonicity.
    shift = V[0,1]/np.sqrt(max(V[1,1],1e-30))
    loc0 = mu+shift*GH
    residual = max(0.,V[0,0]-shift**2)
    ref = ndtr((grid[0]-loc0[:,None])/np.sqrt(residual+sd[:,None]**2))
    gaussian = GW@ref
    if not state.tail:
        return gaussian,gaussian
    loc = loc0[:,None]+np.sqrt(residual)*GH
    z = (loc-tau)/sd[:,None]
    a,k = state.theta
    g = za+a+np.exp(.5*k)*(z-za)
    sign = np.where(grid[0]<=tau,-1.,1.)
    norm = sign*z[...,None]
    tail = log_ndtr(sign*(loc[...,None]-grid[0])/sd[:,None,None])
    p = np.exp(log_ndtr(sign*g[...,None])+np.minimum(0.,tail-log_ndtr(norm)))
    cdf = np.where(sign<0,p,1-p)
    normal = ndtr((grid[0]-loc[...,None])/sd[:,None,None])
    return GW@(GW@normal),GW@(GW@cdf)


class ResponseGP:
    tail = False
    tail_mode = None
    threshold = za = 0.

    def __init__(self,basis="box",use_heteroscedastic=True):
        self.basis,self.hetero = basis,use_heteroscedastic
        self.params = None
        self.steps = self.active = 0
        self.D = self.D_tail = 0.
        self.link_sat_count = self.fit_nonconverged_count = 0
        self.ard_history = []
        self.length = 1.

    @property
    def tau_eta(self):
        return self.states[self.active].scale.tau

    @property
    def theta(self):
        return self.states[self.active].theta

    def fit(self,U,n,y,sse,draws=None,restart=False,locked=False):
        X = transform_basis(U,self.basis)
        self.index = {x.tobytes():i for i,x in enumerate(np.asarray(U,float))}
        self.m,d = X.shape
        n,y,sse = (np.asarray(v,float) for v in (n,y,sse))
        first = self.params is None
        if first:
            self.center = X.mean(0)
            self.spread = np.maximum(X.std(0),1e-6)
            self.init = (X-self.center)/self.spread
            self.offset = y.mean()
            self.unit = np.sqrt(max(y.var(),sse.sum()/n.sum(),1e-8))
            self.params = np.r_[0.,0.,np.full(d,.5*np.log(6/d))]
            df = n.sum()-self.m
            self.a0 = np.log(max(sse.sum()/df/self.unit**2 if df and sse.sum() else .25,1e-6))
            self.level = self.a0
            if hasattr(self,"tau"):
                self.threshold = (self.tau-self.offset)/self.unit
            self.grid = score_grid(self.threshold if hasattr(self,"tau") else None)
        X = X-self.center
        Z = X/self.spread
        y,sse = (y-self.offset)/self.unit,sse/self.unit**2
        self.params,self.level,info = fit_kernel(X,n,y,sse,self.params,self.level,first or restart)
        self.phi = np.exp(self.params[2:])
        ids,self.L,B,res = mean_features(X,self.params)
        self.Z = X[ids]
        res += 1e-10
        self.penalty = np.sqrt(np.log(max(2,self.m))*np.log(max(d,2)))
        old = None if first or not self.hetero else self.states[1]
        scales = variance_fit(Z,self.init,B,res,n,y,sse,self.level,self.a0,self.penalty,
                              old,self.length,self.hetero)
        if self.hetero:
            self.field = scales[1].field
            self.length = self.field.ell/np.median(pdist(self.init))
        self.B = np.pad(B,((0,53),(0,0)))
        self.d = np.pad(res,(0,53))
        self.F = np.pad(scales[-1].A,((0,53),(0,0)))
        events = None
        if self.tail:
            events = np.array([np.sum(np.asarray(row)>self.tau) for row in draws])
        self.states = [State(sc,self.B,self.d,n,y,sse,events,self) for sc in scales]
        self.active = int(self.hetero and (locked or self.steps>=12) and self.D>0)
        failures = sum(int(s.failed) for s in self.states)
        self.fit_nonconverged_count += failures+int(info["status"]!=0)+int(info["iso_status"]!=0)
        info.update(active=self.active,failed=failures,gradient=[s.gradient for s in self.states],
                    fallback=any(s.fallback for s in self.states),length=float(self.length))
        self.ard_history.append(info)

    def _design(self,U):
        if U is None:
            return self.B[:self.m],self.d[:self.m],self.F[:self.m],slice(self.m)
        U = np.atleast_2d(np.asarray(U,float))
        ids = np.fromiter((self.index.get(x.tobytes(),-1) for x in U),int,len(U))
        known = ids>=0
        if known.all():
            return self.B[ids],self.d[ids],self.F[ids],ids
        X = transform_basis(U,self.basis)-self.center
        sf,sl = np.exp(self.params[:2])
        W = whiten(self.L,kernel(X,self.Z,self.params))
        r = sf+sl*dot_rows(X,X)/X.shape[1]-dot_rows(W,W)
        B,d = linear(W),np.maximum(0.,r)+1e-10
        if self.hetero:
            Z = X/self.spread
            F = np.column_stack((linear(Z[:,self.states[1].scale.active]),self.states[1].scale.tau*self.field(Z)))
        else:
            F = np.ones((len(X),1))
        if known.any():
            j = ids[known]
            B[known],d[known],F[known] = self.B[j],self.d[j],self.F[j]
            return B,d,F,ids
        return B,d,F,None

    def _local(self,U):
        state = self.states[self.active]
        local = state.local(self._design(U))
        h = local[1]
        self.link_sat_count += int(np.sum((abs(h-LOW)<.25)|(abs(h-HIGH)<.25)))
        return local

    def predict(self,U=None):
        mu,h,V = self._local(U)[:3]
        return self.offset+self.unit*mu,self.unit**2*V[:,0,0],self.unit**2*np.exp(link(h))

    def predict_log_var(self,U=None):
        _,h,V = self._local(U)[:3]
        return link(h)+2*np.log(self.unit),link_deriv(h)**2*V[:,1,1]

    def _before(self,x,i):
        if i==self.m:
            self.B[i],self.d[i],self.F[i] = (a[0] for a in self._design(x)[:3])
            self.index[np.asarray(x,float).tobytes()] = i
        ix = slice(i,i+1)
        design = self.B[ix],self.d[ix],self.F[ix],ix
        return [s.local(design) for s in self.states]

    def prequential_score_step(self,x,y,i=None):
        if i is None:
            i = self.index.get(np.asarray(x,float).tobytes(),self.m)
        self.before = self._before(x,i)
        obs = (y-self.offset)/self.unit
        losses = []
        for state,local in zip(self.states,self.before):
            pair = predictive_cdf(state,local,self.grid,self.threshold,self.za)
            losses.append([cdf_score(f,obs,self.grid) for f in pair])
        self.last_loss = losses[self.active][1]
        self.last_increment = losses[0][1]-losses[-1][1]
        self.last_tail_increment = losses[self.active][0]-self.last_loss
        self.D += self.last_increment
        self.D_tail += self.last_tail_increment
        self.steps += 1
        return -self.last_loss

    def update(self,x,y,i):
        for state,local in zip(self.states,self.before):
            assimilate(state,local,i,(y-self.offset)/self.unit,self.threshold,self.za)
        self.m += int(i==self.m)

def chance_probability(mu,h,V,theta,tau,za):
    """Integrate h and log-slope, conditionally integrating location and offset."""
    vh = np.maximum(V[:,1,1],1e-30)
    sh = np.sqrt(vh)
    sigma = np.exp(.5*link(h[:,None]+sh[:,None]*GH))
    m = mu-tau
    m_h = V[:,0,1]/sh
    vm = V[:,0,0]-m_h**2
    base = m[:,None]+m_h[:,None]*GH-za*sigma
    if V.shape[-1]==2:
        return ndtr(-base/np.sqrt(np.maximum(vm[:,None],1e-30)))@GW
    a,k = theta
    a_h = V[:,2,1]/sh
    k_h = V[:,3,1]/sh
    sk = np.sqrt(np.maximum(V[:,3,3]-k_h*k_h,1e-30))
    a_k = (V[:,2,3]-a_h*k_h)/sk
    m_k = (V[:,0,3]-m_h*k_h)/sk
    va = V[:,2,2]-a_h**2-a_k**2
    ma = V[:,0,2]-m_h*a_h-m_k*a_k
    vm = vm-m_k**2
    amp = sigma*np.exp(-.5*(k+k_h[:,None]*GH))
    off = a+a_h[:,None]*GH
    prob = np.zeros(len(h))
    for node,w in zip(GH,GW):
        c = amp*np.exp(-.5*node*sk[:,None])
        mean = base+node*m_k[:,None]+c*(off+node*a_k[:,None])
        var = vm[:,None]+c*(2*ma[:,None]+c*va[:,None])
        prob += w*(ndtr(-mean/np.sqrt(np.maximum(var,1e-30)))@GW)
    return prob


def cut_resolution(mu,h,V,theta,tau,za,J,pi,q):
    """One common outcome per quadrature node for magnitude and event updates.

    Match the one-draw movement, then repeat the matched scalar experiment
    at fixed precision for the remaining durations.
    """
    from scipy.special import owens_t
    sd = np.exp(.5*link(h))
    var = V[:,0,0]
    z = (mu-tau)/sd
    ratio = var/sd**2
    t,da,dk = attenuated_tilt(z,ratio,za,theta)
    post = np.linalg.solve(np.eye(4)+V@J,V)
    # Each sign carries five outcomes of the corresponding truncated normal.
    side = np.array([-1.,1.])
    spread = np.sqrt(sd**2+var)
    signed = side*t[:,None]
    w = (ndtr(signed)[:,:,None]*GW).reshape(len(q),-1)
    cdf = ndtr(side*((mu-tau)/spread)[:,None])
    quantiles = ndtri(np.maximum(1e-300,cdf[:,:,None]*ndtr(GH)))
    innovation = -side[:,None]*spread[:,None,None]*quantiles
    mp = mu[:,None,None]+innovation*(post[:,0,0]/sd**2)[:,None,None]

    # The cut covariance separates magnitude and sign. Their coefficient
    # moves share one outcome and the same norm damping as assimilate().
    scale_score = .5*((innovation/sd[:,None,None])**2-1)*link_deriv(h)[:,None,None]
    shift = scale_score*post[:,1,1,None,None]
    tilt_score = (side*mills(signed))[:,:,None]*np.column_stack((da,dk))[:,None,:]
    tilt_move = tilt_score@post[:,2:,2:]
    norm2 = shift*scale_score+(tilt_move*tilt_score).sum(2,keepdims=True)
    size = np.maximum(np.maximum(1.,np.abs(shift)),.5*np.sqrt(np.maximum(0.,norm2)))
    hp = h[:,None,None]+shift/size
    step = 1./size
    for _ in range(14):
        a = theta[0]+tilt_move[:,:,0,None]*step
        k = theta[1]+tilt_move[:,:,1,None]*step
        after = attenuated_tilt(z[:,None,None],ratio[:,None,None],za,(a,k))[0]
        bad = (log_ndtr(side[:,None]*after)<log_ndtr(signed)[:,:,None]) | (k<2*np.log(.2))
        if not bad.any():
            break
        step[bad] *= .5
    else:
        a[bad],k[bad] = theta
    updated = (a.reshape(-1,1),k.reshape(-1,1))
    post = np.repeat(post,w.shape[1],axis=0)
    p = chance_probability(mp.ravel(),hp.ravel(),post,updated,tau,za)
    p = np.clip(p.reshape(w.shape),1e-15,1-1e-15)
    center = (w*p).sum(1)
    move = (w*(p-center[:,None])**2).sum(1)
    # Phi2(q,q;c) = Phi(q)-2 T(q,sqrt((1-c)/(1+c))).
    low,high = np.zeros(len(q)),np.ones(len(q))
    for _ in range(22):
        mid = .5*(low+high)
        v = pi*(1-pi)-2*owens_t(q,np.sqrt((1-mid)/(1+mid)))
        low,high = np.where(v<move,mid,low),np.where(v<move,high,mid)
    c = low[:,None]
    b = np.arange(1,9)
    return np.sqrt(b*c/(1+(b-1)*c)),center-pi


class ConstraintModel(ResponseGP):
    def __init__(self,basis="box",use_heteroscedastic=True,tau=0.,alpha=.05,
                 tail_mode="joint_tilt",use_tail_gp=True):
        super().__init__(basis,use_heteroscedastic)
        self.tau,self.za = tau,ndtri(alpha)
        if tail_mode not in ("joint_tilt","cut_tilt"):
            raise ValueError(tail_mode)
        self.tail_mode,self.tail = tail_mode,use_tail_gp
        self.cut_drift_max = 0.

    def predict_chance(self,U=None):
        state = self.states[self.active]
        mu,h,V = self._local(U)[:3]
        pi = np.clip(chance_probability(mu,h,V,state.theta,self.threshold,self.za),1e-15,1-1e-15)
        q = ndtri(pi)
        J,grad = observation_info(state,mu,h,V,self.threshold,self.za)
        phys = link(h)+2*np.log(self.unit)
        aux = np.empty((len(pi),0))
        if state.tail:
            a,k = state.theta
            z = (mu-self.threshold)*np.exp(-.5*link(h))
            g = self.za+a+np.exp(.5*k)*(z-self.za)
            shift = ndtr(g)*mills(z)-ndtr(-g)*mills(-z)
            phys += np.log(np.maximum(1-z*shift-shift**2,1e-14))
            if not state.joint:
                aux,drift = cut_resolution(mu,h,V,state.theta,self.threshold,self.za,J,pi,q)
                self.cut_drift_max = max(self.cut_drift_max,float(abs(drift).max()))
        # FITC site residuals are learned. The finite-rank variance model
        # has no additional process outside its coefficient representation.
        return pi,q,V,J,grad,np.zeros(len(pi)),aux,phys

    def event_probability(self,U=None):
        mu,h,V = self._local(U)[:3]
        sd = np.exp(.5*link(h))
        t,_,_ = attenuated_tilt((mu-self.threshold)/sd,V[:,0,0]/sd**2,self.za,self.theta)
        return ndtr(t)

    def correlation(self,ids):
        state = self.states[self.active]
        design = self.B[ids],self.d[ids],self.F[ids],ids
        mu,h,V,A,M,_,W,rem = state.local(design)
        _,grad = observation_info(state,mu,h,V,self.threshold,self.za)
        R = np.zeros((len(ids),len(state.x)))
        R[:,:state.k] = grad[:,1,None]*A
        if state.tail:
            R[:,state.k:] = grad[:,2:]
        if M is not None:
            R += grad[:,0,None]*M
        C = (W@W.T+np.equal.outer(ids,ids)*rem)*np.outer(grad[:,0],grad[:,0])+R@state.C@R.T
        return np.clip(C/np.sqrt(np.outer(C.diagonal(),C.diagonal())),-1.,1.)
