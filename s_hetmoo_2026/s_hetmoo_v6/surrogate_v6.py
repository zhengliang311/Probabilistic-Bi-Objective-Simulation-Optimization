"""Inducing-feature REML and threshold-consistent observation laws.

All likelihoods are conditional on empirical-Bayes kernels. Within an epoch
the Gaussian updates are exact at fixed features and scales. Non-Gaussian
updates use local quadratic sites, rebuilt from sufficient statistics.
"""
from dataclasses import dataclass

import numpy as np
from scipy.fft import dct
from scipy.linalg import cho_solve, solve_triangular
from scipy.optimize import minimize, brentq
from scipy.stats import qmc
from scipy.special import logit, logsumexp, ndtri_exp, owens_t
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


def sobol_measure(d):
    return qmc.Sobol(d, scramble=True, seed=20260601).random_base2(
        int(np.ceil(np.log2(4*(d+1)))))


def projection_lattice(problem):
    """A response-free target measure shared by projection and anchor design."""
    sites = problem.denormalize_to_int(sobol_measure(problem.dim))
    return np.unique(problem.normalize(sites), axis=0)


def mean_features(X, params, ids=None, *, derivatives=False):
    """One feature map and diagonal remainder for both REML and prediction."""
    sf, sl, *phi = np.exp(params)
    diag = sf+sl*dot_rows(X, X)/X.shape[1]
    if ids is None:
        ids = pivots(X, lambda x,z: kernel(x,z,params), diag, 96)
    Z = X[ids]
    t = np.sqrt(5)*cdist(X*phi, Z*phi)
    f = sf*matern(t)
    K = f+sl*(X@Z.T)/X.shape[1]
    G = K[ids].copy()
    G.flat[::len(G)+1] += 1e-11
    try:
        L = np.linalg.cholesky(G)
    except np.linalg.LinAlgError:
        G.flat[::len(G)+1] += 1e-11*G.diagonal().max()
        L = np.linalg.cholesky(G)
    F = whiten(L,K)
    result = ids,L,linear(F),np.maximum(0.,diag-dot_rows(F,F))+1e-10
    if derivatives:
        return *result,t,f,K
    return result


def projected_kkt(x, grad, bounds=None):
    if bounds is None:
        return float(np.max(np.abs(grad)))
    lower = [l if l is not None else -np.inf for l,u in bounds]
    upper = [u if u is not None else np.inf for l,u in bounds]
    return float(np.max(np.abs(x-np.clip(x-grad,lower,upper))))


def stationary_fit(fun, start, budget, bounds=None, ftol=1e-7, **options):
    """Apply the projected test even if L-BFGS reports a small function change."""
    # Express restart decreases relative to f(x_restart). An arbitrary
    # additive likelihood constant must not swamp the tighter ftol.
    offset = 0.
    def objective(x):
        value,gradient = fun(x)
        return value-offset,gradient

    iterations = 0
    for attempt in range(2):
        fit = minimize(objective,start,jac=True,method="L-BFGS-B",bounds=bounds,
                       options=dict(maxiter=budget,ftol=ftol,**options))
        fit.fun += offset
        iterations += fit.nit
        pg = projected_kkt(fit.x,fit.jac,bounds)
        if not pg > 1e-3:
            break
        start,ftol,offset = fit.x,1e-9,fit.fun
    fit.phase = dict(restarts=attempt,iterations=int(iterations),status=int(fit.status),
                     reason=str(fit.message),objective=float(fit.fun),projected_gradient=pg,
                     qualified=bool(pg<=1e-3 and np.isfinite(fit.fun)))
    return fit


def fit_kernel(X, n, y, sse, params, eta0, restart):
    """Differentiate the FITC covariance at fixed pivots, in standardized units."""
    m, d = X.shape
    center = .5*np.log(6/d)
    limits = [(-5.5, 4.0), (-8.5, 3.0), (LOW-4., HIGH+4.)]
    params = np.array(params, dtype=float, copy=True)
    params[0] = np.clip(params[0], *limits[0])
    params[1] = np.clip(params[1], *limits[1])
    ids = mean_features(X, params)[0]
    Z = X[ids]
    lin = (X @ Z.T)/d
    diag = dot_rows(X,X)/d

    def loss(p):
        sf, sl, level = np.exp(p[:3])
        phi = np.broadcast_to(np.exp(p[3:]), (d,))
        pars = np.concatenate((p[:2],p[3:]))
        _,L,B,res,t,f,K = mean_features(X,pars,ids,derivatives=True)
        F = B[:,1:]
        ell,score,a,pd,T = reml(B,res,link(p[2]),n,y,sse)
        # R = offdiag(aa' - P) K_xz K_zz^-1; P F = T[:,1:].
        h = a*a-pd
        R = np.outer(a, a@F) - T[:, 1:] - h[:, None]*F
        R = solve_triangular(L.T, R.T, lower=False, check_finite=False).T
        M = R.copy()
        M[ids] -= .5*solve(L, K.T @ R)
        g0 = np.sum(M*f)+.5*sf*h.sum()
        g1 = sl*(np.sum(M*lin)+.5*(h @ diag))
        # Weak log-normal priors penalize collapse of the standardized amplitudes.
        prior_amp = .5*((p[0]/3.0)**2 + ((p[1]+2.5)/3.5)**2)
        g0 -= p[0]/9.0
        g1 -= (p[1]+2.5)/12.25
        A = -5*sf/3*M*(1+t)*np.exp(-t)
        distance = A.sum(1) @ (X*X) + A.sum(0) @ (Z*Z) - 2*np.sum(X*(A@Z),axis=0)
        shift = np.log(phi)-center
        grad = distance*phi**2 - shift/4
        gradient = np.r_[g0,g1,score.sum()*link_deriv(p[2]),grad.sum() if len(p)==4 else grad]
        return -ell+shift@shift/8+prior_amp, -gradient

    p = np.r_[params[:2], eta0, params[2:]]
    phases = {}
    if restart:
        iso = stationary_fit(loss,np.r_[p[:3],center],50,limits+[(-7.,3.)])
        phases["iso"] = iso.phase
        p = np.r_[iso.x[:3],np.repeat(iso.x[3],d)]
    ard = stationary_fit(loss,p,70 if restart else 55,limits+[(-7.,3.)]*d,gtol=1e-3)
    phases["ard"] = ard.phase
    if ard.phase["qualified"]:
        p,source = ard.x,"ard"
    elif restart and iso.phase["qualified"]:
        source = "iso"
    else:
        # The caller either supplied its last qualified geometry or will
        # qualify a nested fixed-kernel model on the first epoch.
        p,source = np.r_[params[:2],eta0,params[2:]],"fixed"
    info = dict(phases=phases,source=source,**ard.phase)
    return np.concatenate((p[:2],p[3:])),p[2],ids,info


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

    def trial(self, i, p, h, cross):
        """Scratch rank-one updates. L is the Cholesky factor of site precision."""
        b, d = self.B[i], self.d[i]
        w = 1/(1+d*self.p[i])
        direction = solve(self.L,b)
        gain = direction*w/(1+p*w*(d+w*(b@direction)))
        coef = self.coef + gain*(h-p*w*(b@self.coef+d*self.h[i]))
        slope,row = self.slope,self.cross[i]
        if cross is not None:
            slope = slope + np.outer(gain,cross-p*w*(b@slope+d*row))
            row = row+cross
        precision = self.p[i]+p
        L = chol_add(self.L, np.sqrt(p*w/(1+d*precision))*b)
        return coef,slope,row,precision,self.h[i]+h,L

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
    def __init__(self, Z, proj_Z, ell):
        self.ell = ell
        ids = pivots(Z, self.kernel, np.ones(len(Z)), 24)
        self.knots = Z[ids]
        self.L = np.linalg.cholesky(self.kernel(self.knots, self.knots)+1e-11*np.eye(len(ids)))
        self.C = np.linalg.lstsq(linear(proj_Z),self.raw(proj_Z),rcond=None)[0]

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
                 length=None, slab=True, *, proj_Z, phases, previous_null=None):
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
        return Scale(A,x,pd_inverse(info),tau,field,active,opt.phase["projected_gradient"],
                     not opt.phase["qualified"])

    def constant(x):
        ll,g = evaluate(link(x[0]))
        return .125*(x[0]-a0)**2-ll, np.array([.25*(x[0]-a0)-g.sum()*link_deriv(x[0])])

    opt = stationary_fit(constant,[level],50,ftol=1e-9)
    phases["null"] = opt.phase
    if not opt.phase["qualified"]:
        if previous_null is None:
            raise FloatingPointError(f"Unqualified initial constant variance fit: {opt.phase}")
        # Reuse only the last fitted noise level, never a stale posterior.
        opt.x = previous_null.scale.coef.copy()
        phases["null"]["fallback"] = "previous_level"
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

    def nested():
        # Restore the last fitted *Gaussian* geometry (never online or tilted
        # coefficients). Recompute its covariance and sites on all current data.
        if previous is None or previous.scale.field is None:
            return [null,null]
        old = previous.scale
        F = np.column_stack((linear(Z[:,old.active]),old.tau*old.field(Z)))
        return [null,finish(F,old.coef,old.tau,old.field,opt,old.active)]

    pilot = stationary_fit(trend_loss,beta*scale,90)
    phases["pilot"] = pilot.phase
    if not pilot.phase["qualified"]:
        return nested()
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
        if iterations == 8:
            opt = minimize(objective,start,jac=True,method="L-BFGS-B",bounds=bounds,
                           options=dict(maxiter=8,ftol=1e-8,maxcor=12))
        else:
            opt = stationary_fit(objective,start,iterations,bounds,ftol=1e-8,maxcor=12)
        return opt,R

    # Warm start both the length and linear coefficients. Pivot sets can
    # change between rebuilds, so restart residual coefficients in each map.
    grid = np.unique(np.clip(length*np.exp([0.,-.4,.4]),.2,4.))
    radius = np.median(pdist(init))
    trials = []
    for ell in grid:
        field = ResidualMap(Z,proj_Z,ell*radius)
        start = np.r_[beta*scale,np.zeros(len(field.knots)),tau_sd]
        sol,R = solve_at(field,start,8)
        trials.append((sol.fun,field,sol.x))
    _,field,start = min(trials,key=lambda t:t[0])
    sol,R = solve_at(field,start,90)
    phases["slab"] = sol.phase
    if not sol.phase["qualified"]:
        return nested()
    x,tau = sol.x[:-1].copy(),sol.x[-1]
    x[:d+1] /= scale
    slab_fit = finish(np.column_stack((X,tau*R)),x,tau,field,sol,selected)
    return [null,slab_fit]


def attenuated_tilt(z, v, za, theta):
    """Event probit argument and both partials after integrating location."""
    a,k = theta
    r = np.exp(.5*k)
    delta = r*(z-za)
    g = za+a+delta
    D = 1+r*r*v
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

def joint_fit(B, residual, scale, n, y, sse, events, tau, za, a0, penalty):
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
        if derivatives == "location":
            return val,target_p,target_h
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
    # In local standard-error units, include both the coefficient KKT
    # residual and the two natural-site stationarity equations.
    lower = 2*np.log(.1)
    for iteration in range(49):
        value,grad,C,tp,th,J = objective(Q,x,True)
        scale_x = np.sqrt(C.diagonal())
        pg = projected_kkt(x/scale_x,grad*scale_x,
                           [(None,None)]*(len(x)-1)+[(lower/scale_x[-1],None)])
        stationarity = max(pg,float(max(abs(tp-p)/(1+p))),
                       float(max(abs(th-rhs-(tp-p)*Q[1])*np.sqrt(Q[2]))))
        if not np.isfinite(value+stationarity):
            raise FloatingPointError("invalid tilt fit")
        if stationarity<=.01 or iteration==48:
            break
        # One more budget from the current iterate if still unresolved.
        ftol = 1e-7 if iteration<24 else 1e-9
        dx = -C@grad
        step = 1/max(1.,abs(A@dx[:k]).max(),np.linalg.norm(dx[k:]))
        for _ in range(12):
            trial = x+step*dx
            trial[-1] = max(trial[-1],lower)
            val = objective(Q,trial)
            if np.isfinite(val) and val < value and val <= value + ftol*(grad@(trial-x)):
                x,value = trial,val
                history.append(float(val))
                _,tp,th = objective(Q,x,"location")
                break
            step *= .5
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
    phase = dict(restarts=int(iteration>24),iterations=iteration,
                 reason="stationary" if stationarity<=.01 else "iteration limit",
                 objective=float(value),projected_gradient=float(stationarity),
                 qualified=stationarity<=.01)
    return Q[0],x,C,history,phase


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
    """A single Gaussian, joint, or diagnostic Cut posterior."""
    def __init__(self, scale, B, d, n, y, sse, events, model, tilted=False):
        self.scale = scale
        self.k = len(scale.coef)
        self.x = scale.coef.copy()
        self.C = scale.cov.copy()
        self.tail = tilted
        self.joint = tilted and model.tail_mode!="cut_tilt"
        self.history = []
        self.phase = None
        self.needs_rebuild = self.fallback = False
        self.inference_exception_count = 0
        if self.joint:
            try:
                fitted = joint_fit(B,d,scale,n,y,sse,events,model.threshold,model.za,
                                   model.a0,model.penalty)
                site,x,C,self.history,self.phase = fitted
                if self.phase["qualified"]:
                    self.site,self.x,self.C = site,x,C
                    return
            except (np.linalg.LinAlgError, FloatingPointError) as exc:
                self.phase = dict(qualified=False,reason=str(exc))
            self.tail = self.joint = False
            self.fallback = True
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
            self.phase = dict(qualified=bool(fit.success),reason=str(fit.message),
                              objective=float(fit.fun),iterations=int(fit.nit))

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


def site_power(V, J, vc):
    """Screen the small innovation solve before using a response.

    For PSD information H and covariance S after eliminating location,
    ||I+HS|| and ||(I+HS)^-1|| are both bounded by 1+tr(J)tr(V).
    Use the exact condition number only outside this sufficient bound.
    """
    power = np.ones(len(J))
    bound = 1+J.trace(axis1=1,axis2=2)*V.trace(axis1=1,axis2=2)
    for i in np.flatnonzero(~(bound<1e6)):
        S = V[i].copy()
        S[0,0] -= vc[i]
        power[i] = 0.
        for gamma in (1.,.5,.25,.125):
            H = gamma*J[i]
            proj = H[:,0]*(vc[i]/(1+H[0,0]*vc[i]))
            innovation = np.eye(len(H))+(H-np.outer(proj,H[0]))@S
            if np.isfinite(innovation).all() and np.linalg.cond(innovation)<1e12:
                power[i] = gamma
                break
    return power


def observation_info(state, mu, h, V, tau, za, vc=None, *, with_power=False):
    """Predictable Fisher experiment in (location, unlinked scale, a, kappa)."""
    dh = link_deriv(h)
    sd = np.exp(.5*link(h))
    z = (mu-tau)/sd
    J = np.zeros_like(V)
    power = np.ones(len(z))
    if not state.joint:
        J[:,0,0],J[:,1,1] = 1/sd**2,.5*dh**2
        if not state.tail:
            # In every Gaussian state, integrate the independent location
            # uncertainty in the noise fit: Y|h ~ N(mu, Vmu+sd²).
            # The location factor itself still receives precision 1/sd².
            J[:,1,1] *= (sd**2/(V[:,0,0]+sd**2))**2
    if not state.tail:
        grad = np.column_stack((1/sd,-.5*z*dh))
    else:
        a,k = state.theta
        r = np.exp(.5*k)
        g = za+a+r*(z-za)
        grad = np.column_stack((r/sd,-.5*r*z*dh,np.ones(len(z)),.5*r*(z-za)))
        if state.joint:
            # Chain rule on the within-side information alone. The sign
            # derivative in grad already includes the smooth-link derivative.
            J = tilt_fisher(z,g,sd,np.zeros_like(grad))
            J[:,1,:] *= dh[:,None]
            J[:,:,1] *= dh[:,None]
            J += (mills(g)*mills(-g))[:,None,None]*grad[:,:,None]*grad[:,None,:]
            power = site_power(V,J,np.zeros(len(z)) if vc is None else vc)
            J *= power[:,None,None]
        else:
            u,da,dk = attenuated_tilt(z,V[:,0,0]/sd**2,za,state.theta)
            H = np.column_stack((da,dk))
            J[:,2:,2:] = (mills(u)*mills(-u))[:,None,None]*H[:,:,None]*H[:,None,:]
    if with_power:
        return J,grad,power
    return J,grad


def conditional_score(y, mu, h, theta, tau, za):
    sd = np.exp(.5*link(h))
    z,e = (mu-tau)/sd,(y-mu)/sd
    s = 1 if y>tau else -1
    a,k = theta
    r = np.exp(.5*k)
    g = za+a+r*(z-za)
    sign = s*mills(s*g)
    corr = r*sign-s*mills(s*z)
    return np.array([(e+corr)/sd,.5*(e*e-1-z*corr)*link_deriv(h),
                     sign,.5*sign*r*(z-za)])


def assimilate(state, local, i, y, tau, za):
    """Commit the complete conditional quadratic site, or none of it."""
    mu,h,V,A,M,vc,_,_ = local
    try:
        J,_,power = observation_info(state,mu,h,V,tau,za,vc,with_power=True)
        J,gamma = J[0],power[0]
        if not gamma:
            raise FloatingPointError("ill-conditioned innovation")
        mu,h,vc = mu[0],h[0],vc[0]
        if state.joint:
            score = gamma*conditional_score(y,mu,h,state.theta,tau,za)
        else:
            sd = np.exp(.5*link(h))
            e = (y-mu)/sd
            score = np.empty(len(J))
            score[:2] = e/sd,.5*(e*e-1)*link_deriv(h)
            if not state.tail:
                fraction = sd**2/(V[0,0,0]+sd**2)
                score[1] = .5*(e*e*fraction-1)*fraction*link_deriv(h)
            if state.tail:
                s = 1 if y>tau else -1
                t,da,dk = attenuated_tilt((mu-tau)/sd,V[0,0,0]/sd**2,za,state.theta)
                score[2:] = s*mills(s*t)*np.array([da,dk])

        # Integrate the location innovation. The remaining likelihood
        # has rank at most four in the other coefficients.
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
        C = .5*(C+C.T)
        move = C@D.T@(score-proj*score[0])
        x = state.x+move
        if (not np.isfinite(x).all() or not np.isfinite(C).all()
                or np.max(abs(move))>20. or (state.tail and x[-1]<2*np.log(.1))):
            raise FloatingPointError("invalid quadratic update")
        np.linalg.cholesky(C)
        cross = -J[0,1:]@D[1:]
        site = state.site
        trial = site.trial(i,p,p*mu+score[0]-cross@state.x,cross if state.joint else None)
        # L already is lower triangular, so strictly positive pivots
        # certify positive definiteness of its represented precision.
        if not all(np.isfinite(t).all() for t in trial) or np.any(trial[-1].diagonal()<=0.):
            raise FloatingPointError("invalid location factor")
    except (np.linalg.LinAlgError, FloatingPointError):
        state.inference_exception_count += 1
        state.needs_rebuild = True
        return 0.
    site.coef,site.slope,site.cross[i],site.p[i],site.h[i],site.L = trial
    state.x,state.C = x,C
    return gamma


def _conditional(mu, h, V, theta, tau, za):
    """Condition on h and then kappa. Integrate the Gaussian (mu,a) pair."""
    sh = np.sqrt(np.maximum(V[:,1,1],0.))
    mh = V[:,0,1]/np.where(sh>0,sh,1.)
    vm = V[:,0,0]-mh*mh
    sd = np.exp(.5*link(h[:,None]+sh[:,None]*GH))
    loc = mu[:,None]+mh[:,None]*GH
    if V.shape[1]==2:
        yield GW,sd,loc,vm,(loc-tau)/sd,vm[:,None]/sd**2,None
        return
    a,k = theta
    ah = V[:,2,1]/np.where(sh>0,sh,1.)
    kh = V[:,3,1]/np.where(sh>0,sh,1.)
    sk = np.sqrt(np.maximum(V[:,3,3]-kh*kh,0.))
    ak = (V[:,2,3]-ah*kh)/np.where(sk>0,sk,1.)
    mk = (V[:,0,3]-mh*kh)/np.where(sk>0,sk,1.)
    vm = np.maximum(0.,vm-mk**2)
    va = V[:,2,2]-ah**2-ak**2
    ma = V[:,0,2]-mh*ah-mk*ak
    off = a+ah[:,None]*GH
    slope = np.exp(.5*(k+kh[:,None]*GH))
    for node,w in zip(GH,GW):
        r = slope*np.exp(.5*node*sk[:,None])
        m = loc+node*mk[:,None]
        mg = za+off+node*ak[:,None]+r*((m-tau)/sd-za)
        vg = va[:,None]+(r/sd)*(2*ma[:,None]+r/sd*vm[:,None])
        cov = ma[:,None]+r/sd*vm[:,None]
        yield w*GW,sd,m,vm,mg,np.maximum(0.,vg),cov


def chance_log_and_event_probability(mu,h,V,theta,tau,za):
    """Integrate both admission tails before converting either to probability."""
    nodes, log_weights = [], []
    event = np.zeros(len(h))
    for weights,_,_,_,mg,vg,_ in _conditional(mu,h,V,theta,tau,za):
        positive = vg>0.
        z = (za-mg)/np.sqrt(np.where(positive,vg,1.))
        nodes.append(np.where(positive,z,np.where(mg<=za,np.inf,-np.inf)))
        log_weights.append(np.log(weights))
        event += ndtr(mg/np.sqrt(1+vg))@weights
    z, log_w = np.concatenate(nodes,axis=1), np.concatenate(log_weights)
    log_pi = logsumexp(log_w+log_ndtr(z),axis=1)
    log_1m_pi = logsumexp(log_w+log_ndtr(-z),axis=1)
    # Remove quadrature roundoff at unit mass, including deterministic rows.
    norm = np.logaddexp(log_pi,log_1m_pi)
    return log_pi-norm,log_1m_pi-norm,event


def chance_and_event_probability(mu,h,V,theta,tau,za):
    log_pi,_,event = chance_log_and_event_probability(mu,h,V,theta,tau,za)
    return np.exp(log_pi),event


def predictive_cdf(state, local, grid, tau, za):
    """Pre-draw CDF. Positive nodes integrate each truncated side.

    The side masses are computed analytically conditional on h and kappa.
    Integrate a given location analytically and normalize the remaining
    location weights within each side to preserve the exact threshold CDF.
    """
    mu,h,V = local[:3]
    t = grid[0]
    if not state.tail:
        sh = np.sqrt(max(0.,V[0,1,1]))
        shift = V[0,0,1]/sh if sh>0 else 0.
        var = max(0.,V[0,0,0]-shift**2)
        scale = np.sqrt(var+np.exp(link(h[0]+sh*GH)))
        return GW@ndtr((t-mu[0]-shift*GH[:,None])/scale[:,None])
    weights,sd,m,vm,mg,vg,cov = (np.concatenate(items,axis=-1).ravel()
        for items in zip(*_conditional(mu,h,V,state.theta,tau,za)))
    sm = np.repeat(np.sqrt(vm),len(GH))
    delta = cov/np.where(sm>0,sm,1.)
    loc = m[:,None]+sm[:,None]*GH
    z = (loc-tau)/sd[:,None]
    event = ndtr(mg/np.sqrt(1+vg))
    g = (mg[:,None]+delta[:,None]*GH)/np.sqrt(1+np.maximum(0.,vg-delta**2))[:,None]
    out = np.empty(len(t))
    for s,mask in ((-1,t<=tau),(1,t>tau)):
        if not mask.any():
            continue
        p = ndtr(s*g)*GW
        mass = event if s==1 else 1-event
        norm = p.sum(1)
        p = np.divide(p,norm[:,None],out=np.broadcast_to(GW,p.shape).copy(),where=norm[:,None]>0.)
        tails = log_ndtr(s*(loc[...,None]-t[mask])/sd[:,None,None])
        ratio = np.exp(np.minimum(0.,tails-log_ndtr(s*z)[...,None]))
        side = ((weights*mass)[:,None]*p).ravel()@ratio.reshape(p.size,-1)
        out[mask] = side if s<0 else 1-side
    return np.clip(out,0.,1.)


def predict_cdf_at_value(state, local, y_std, tau, za):
    return float(predictive_cdf(state,local,(np.array([y_std]),),tau,za)[0])


class ResponseGP:
    use_tail_gp = False
    tail_mode = None
    threshold = za = 0.

    def __init__(self,basis="box",use_heteroscedastic=True,proj_U=None):
        self.basis,self.hetero = basis,use_heteroscedastic
        self.proj_U = proj_U
        self.params = self.last_qualified_params = None
        self.steps = self.active_var = 0
        self.D = self.D_tail = 0.
        self.active_tail = False
        self.tail_switch_count = self.fit_nonconverged_count = 0
        self.link_sat_low_count = self.link_sat_high_count = self.link_prox_count = 0
        self.inference_exception_count = 0
        self.ard_history = []
        self.length = 1.

    @property
    def tau_eta(self):
        return self.active_state.scale.tau

    @property
    def theta(self):
        return self.active_state.theta

    def _trend_info(self):
        """The b,b covariance block is the inverse nuisance Schur complement."""
        state = self.active_state
        active = state.scale.active
        self.ntrend = len(active)
        self.trend_info_I_b,self.trend_info_R_b = [],0.
        if self.ntrend:
            Z = self.proj_Z
            b = Z[:,active]
            A = np.column_stack((linear(b),self.tau_eta*state.scale.field(Z)))
            G = b*link_deriv(A@state.x[:state.k])[:,None]
            cov = state.C[1:self.ntrend+1,1:self.ntrend+1]
            self.trend_info_I_b = pd_inverse(cov).tolist()
            self.trend_info_R_b = float(np.trace((G.T@G/len(G))@cov))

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
            self.basis_grid = score_grid()
            if self.proj_U is None:
                self.proj_U = sobol_measure(d)
            proj = (transform_basis(self.proj_U,self.basis)-self.center)/self.spread
            if np.linalg.matrix_rank(linear(proj))<d+1:
                proj = np.vstack((proj,self.init))
            self.proj_Z = proj
        X = X-self.center
        Z = X/self.spread
        y,sse = (y-self.offset)/self.unit,sse/self.unit**2
        start = self.params if first else self.last_qualified_params
        params,level,ids,info = fit_kernel(X,n,y,sse,start,self.level,first or restart)
        self.params,self.level,self.pivot_ids = params,level,ids
        self.phi = np.exp(params[2:])
        _,self.L,B,res = mean_features(X,params,ids)
        self.Z = X[ids]
        self.penalty = np.sqrt(np.log(max(2,self.m))*np.log(max(d,2)))
        old = None if first or not self.hetero else self.gauss_states[1]
        phases = info["phases"]
        scales = variance_fit(Z,self.init,B,res,n,y,sse,level,self.a0,self.penalty,
                              old,self.length,self.hetero,proj_Z=self.proj_Z,phases=phases,
                              previous_null=None if first else self.gauss_states[0])
        # At a cold fixed-kernel fallback, the nested constant-noise model
        # must itself pass the projected test before becoming a warm start.
        self.last_qualified_params = params.copy()
        self.field = scales[-1].field
        if self.field is not None:
            self.length = self.field.ell/np.median(pdist(self.init))
        # Reviews occur at most 45 calls apart plus the current job.
        self.B = np.pad(B,((0,53),(0,0)))
        self.d = np.pad(res,(0,53))
        self.F = np.pad(scales[-1].A,((0,53),(0,0)))
        self.gauss_states = [State(sc,self.B,self.d,n,y,sse,None,self) for sc in scales]
        self.active_var = int(self.hetero and (locked or self.steps>=12) and self.D>0)
        self.all_states = list(self.gauss_states)
        self.tilt_state = None
        old_tail,self.active_tail = self.active_tail,False
        if self.use_tail_gp:
            events = np.array([np.sum(np.asarray(row)>self.tau) for row in draws])
            self.tilt_state = State(scales[self.active_var],self.B,self.d,n,y,sse,
                                    events,self,tilted=True)
            self.all_states.append(self.tilt_state)
            phases["joint" if self.tail_mode!="cut_tilt" else "cut"] = self.tilt_state.phase
            self.active_tail = bool(not self.tilt_state.fallback and
                                    (self.tail_mode!="switch_tilt" or
                                     (self.steps>0 and self.D_tail>0.)))
        self.tail_switch_count += int(self.active_tail!=old_tail)
        self.active_state = self.tilt_state if self.active_tail else self.gauss_states[self.active_var]
        self._trend_info()
        failures = sum(not phase["qualified"] for phase in phases.values())
        self.fit_nonconverged_count += failures
        info.update(active=self.active_var,active_tail=self.active_tail,failed=failures,
                    degraded=failures>0,fallback=any(s.fallback for s in self.all_states),
                    length=float(self.length))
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
        if self.field is not None:
            Z = X/self.spread
            F = np.column_stack((linear(Z[:,self.gauss_states[1].scale.active]),self.gauss_states[1].scale.tau*self.field(Z)))
        else:
            F = np.ones((len(X),1))
        if known.any():
            j = ids[known]
            B[known],d[known],F[known] = self.B[j],self.d[j],self.F[j]
            return B,d,F,ids
        return B,d,F,None

    def _local(self,U):
        local = self.active_state.local(self._design(U))
        h = local[1]
        self.link_sat_low_count += int(np.sum(h<=LOW))
        self.link_sat_high_count += int(np.sum(h>=HIGH))
        self.link_prox_count += int(np.sum(((LOW<h)&(h<LOW+.25))|((HIGH-.25<h)&(h<HIGH))))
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
        return [s.local(design) for s in self.all_states]

    def prequential_score_step(self,x,y,i=None):
        if i is None:
            i = self.index.get(np.asarray(x,float).tobytes(),self.m)
        self.before = self._before(x,i)
        obs = (y-self.offset)/self.unit
        forecasts = [predictive_cdf(state,local,self.grid,self.threshold,self.za)
                     for state,local in zip(self.all_states,self.before)]
        loss = [cdf_score(f,obs,self.grid) for f in forecasts]
        self.last_loss = loss[-1] if self.active_tail else loss[self.active_var]
        self.last_increment = loss[0]-loss[len(self.gauss_states)-1]
        self.last_tail_increment = loss[self.active_var]-loss[-1] if self.use_tail_gp else 0.
        self.D += self.last_increment
        self.D_tail += self.last_tail_increment
        self.steps += 1
        self.basis_loss = cdf_score(forecasts[self.active_var][:len(self.basis_grid[0])],
                                    obs,self.basis_grid)
        return -self.basis_loss

    def probe_cdf(self,y,u=None):
        if u is None:
            local = self.before[-1 if self.active_tail else self.active_var]
        else:
            local = self.active_state.local(self._design(u))
        return predict_cdf_at_value(self.active_state,local,(y-self.offset)/self.unit,
                                    self.threshold,self.za)

    def update(self,x,y,i):
        for state,local in zip(self.all_states,self.before):
            power = assimilate(state,local,i,(y-self.offset)/self.unit,self.threshold,self.za)
            self.inference_exception_count += int(power==0.)
        self.m += int(i==self.m)


def kl_project_cut_probs(w,p,pi):
    """Diagnostic Bernoulli KL projection of the common-outcome nodes."""
    if pi==0. or pi==1.:
        return np.full_like(p,pi)
    # Only the KL root search needs finite logits at rounded endpoints.
    logits = logit(np.clip(p,np.nextafter(0.,1.),np.nextafter(1.,0.)))
    target = logit(pi)
    lo,hi = target-logits.max()-1,target-logits.min()+1
    shift = brentq(lambda z:w@expit(logits+z)-pi,lo,hi,xtol=1e-14)
    return expit(logits+shift)


def cut_moments(w,p,pi,beta=.25):
    center = (w*p).sum(1)
    move = (w*(p-center[:,None])**2).sum(1)
    max_var = pi*(1-pi)
    bad = (move>max_var)|(abs(center-pi)>1e-3)
    # The allocator multiplies by physical area and subtracts L0 once.
    direct = (w*np.maximum(0.,p-(1-beta))).sum(1)/beta
    for i in np.flatnonzero(bad):
        corrected = kl_project_cut_probs(w[i],p[i],pi[i])
        move[i] = w[i]@((corrected-pi[i])**2)
    return move,center-pi,bad,direct


def cut_resolution(mu,h,V,theta,tau,za,J,pi,q,beta=.25):
    """Use direct common outcomes at duration one on infeasible rows.

    Longer durations on those rows use a KL-projected scalar approximation.
    """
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
    scale_score = .5*((innovation/sd[:,None,None])**2-1)*link_deriv(h)[:,None,None]
    shift = scale_score*post[:,1,1,None,None]
    tilt_score = (side*mills(signed))[:,:,None]*np.column_stack((da,dk))[:,None,:]
    tilt_move = tilt_score@post[:,2:,2:]
    hp = h[:,None,None]+shift
    a = np.broadcast_to(theta[0]+tilt_move[:,:,0,None],hp.shape)
    k = np.broadcast_to(theta[1]+tilt_move[:,:,1,None],hp.shape)
    updated = (a.reshape(-1,1),k.reshape(-1,1))
    post = np.repeat(post,w.shape[1],axis=0)
    p = chance_and_event_probability(mp.ravel(),hp.ravel(),post,updated,tau,za)[0]
    move,drift,bad,direct = cut_moments(w,p.reshape(w.shape),pi,beta)
    # Phi2(q,q;c) = Phi(q)-2 T(q,sqrt((1-c)/(1+c))).
    low,high = np.zeros(len(q)),np.ones(len(q))
    for _ in range(40):
        mid = .5*(low+high)
        v = pi*(1-pi)-2*owens_t(q,np.sqrt((1-mid)/(1+mid)))
        low,high = np.where(v<move,mid,low),np.where(v<move,high,mid)
    c = np.where((move>0.) & np.isfinite(q),low,0.)[:,None]
    b = np.arange(1,9)
    rho = np.sqrt(b*c/(1+(b-1)*c))
    return np.column_stack((rho,np.where(bad,direct,np.nan))),drift,int(bad.sum())


class ConstraintModel(ResponseGP):
    def __init__(self,basis="box",use_heteroscedastic=True,tau=0.,alpha=.05,
                 tail_mode="switch_tilt",use_tail_gp=True,proj_U=None,beta_risk=.25):
        super().__init__(basis,use_heteroscedastic,proj_U)
        self.tau,self.za = tau,ndtri(alpha)
        if tail_mode not in ("switch_tilt","always_tilt","cut_tilt"):
            raise ValueError(tail_mode)
        self.tail_mode,self.use_tail_gp = tail_mode,use_tail_gp
        self.beta = beta_risk
        self.cut_drift_max = 0.
        self.cut_infeasible_count = 0

    def predict_chance(self,U=None):
        state = self.active_state
        local = self._local(U)
        mu,h,V = local[:3]
        log_pi,log_1m_pi,_ = chance_log_and_event_probability(
            mu,h,V,state.theta,self.threshold,self.za)
        pi = np.exp(log_pi)
        lower = ndtri_exp(np.minimum(log_pi,log_1m_pi))
        q = np.where(log_pi<=log_1m_pi,lower,-lower)
        J,grad = observation_info(state,mu,h,V,self.threshold,self.za,local[5])
        phys = link(h)+2*np.log(self.unit)
        aux = np.empty((len(pi),0))
        if state.tail:
            a,k = state.theta
            z = (mu-self.threshold)*np.exp(-.5*link(h))
            g = self.za+a+np.exp(.5*k)*(z-self.za)
            shift = ndtr(g)*mills(z)-ndtr(-g)*mills(-z)
            phys += np.log(np.maximum(1-z*shift-shift**2,1e-14))
            if not state.joint:
                aux,drift,bad = cut_resolution(mu,h,V,state.theta,self.threshold,self.za,J,pi,q,self.beta)
                self.cut_infeasible_count += bad
                self.cut_drift_max = max(self.cut_drift_max,float(abs(drift).max(initial=0.)))
        return pi,q,V,J,grad,np.zeros(len(pi)),aux,phys

    def event_probability(self,U=None):
        mu,h,V = self._local(U)[:3]
        return chance_and_event_probability(mu,h,V,self.theta,self.threshold,self.za)[1]

    def correlation(self,ids):
        state = self.active_state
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
        scale = np.sqrt(np.maximum(C.diagonal(),0.))
        denom = np.outer(scale,scale)
        corr = np.divide(C,denom,out=np.zeros_like(C),where=denom>0.)
        return np.clip(corr,-1.,1.)
