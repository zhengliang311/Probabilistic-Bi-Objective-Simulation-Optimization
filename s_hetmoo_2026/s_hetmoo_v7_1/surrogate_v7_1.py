"""Inducing-feature REML and threshold-consistent observation laws.

All likelihoods are conditional on empirical-Bayes kernels. Within an epoch
the Gaussian updates are exact at fixed features and scales. Non-Gaussian
updates use local quadratic sites, rebuilt from sufficient statistics.
"""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.fft import dct
from scipy.linalg import cho_solve, solve_triangular
from scipy.integrate import quad
from scipy.optimize import brentq, minimize, minimize_scalar
from scipy.stats import qmc
from scipy.special import logsumexp, ndtri_exp, roots_legendre
from scipy.spatial.distance import cdist, pdist
from scipy.special import erfcx, log_ndtr, ndtr, ndtri, expit, roots_hermitenorm

def psd_root(C):
    """Symmetric square root and its inverse on the same numerical support."""
    C = np.asarray(C)
    eig, U = np.linalg.eigh(.5*(C+np.swapaxes(C,-1,-2)))
    largest = np.maximum(eig[..., -1:],0.)
    if np.any(eig[..., :1] < -1e-7*np.maximum(1., largest)):
        raise ValueError("Indefinite covariance")
    tol = np.finfo(eig.dtype).eps * max(C.shape[-1],1) * largest
    s = np.sqrt(np.where(eig>tol,eig,0.))
    inv = np.divide(1.,s,out=np.zeros_like(s),where=s>0.)
    Ut = np.swapaxes(U,-1,-2)
    return (U*s[...,None,:])@Ut, (U*inv[...,None,:])@Ut


@lru_cache(None)
def _hermite(order):
    x, w = roots_hermitenorm(order)
    return x, w/w.sum()


GH, GW = _hermite(5)                # variational refit and prequential grid
LOC, LOC_W = _hermite(64)          # Gaussian admission
INNER, INNER_W = _hermite(40)      # location conditional on an observation
LOG_INNER_W = np.log(INNER_W)
OUTER, OUTER_W = roots_legendre(32)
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


def kernel(X, Z, params, c=1.):
    signal, w = np.exp(params[0]), params[1]
    phi = np.exp(params[2:])
    return signal*((1.-w)*matern(np.sqrt(5.)*cdist(X*phi,Z*phi)) +
                   w*(X@Z.T)/(X.shape[1]*c))


def sobol_measure(d):
    return qmc.Sobol(d, scramble=True, seed=20260601).random_base2(
        int(np.ceil(np.log2(4*(d+1)))))


def projection_lattice(problem):
    """A response-free target measure shared by projection and anchor design."""
    sites = problem.denormalize_to_int(sobol_measure(problem.dim))
    return np.unique(problem.normalize(sites), axis=0)


def _assemble(X, W, params, c, deterministic):
    signal, w = np.exp(params[0]), params[1]
    if w == 1.:
        return linear(np.sqrt(signal/(X.shape[1]*c))*X@W), np.full(len(X), 0. if deterministic else 1e-10)
    sf = signal*(1-w)
    F = W*np.sqrt(sf)
    if w > 0.:
        F = np.column_stack((F, X*np.sqrt(signal*w/(X.shape[1]*c))))
    res = sf*np.maximum(0., 1.-dot_rows(W, W))
    if not deterministic:
        res += 1e-10
    return linear(F), res


def new_features(X, Z, params, L, c=1., deterministic=False):
    if params[1] == 1.:
        W = L
    else:
        phi = np.exp(params[2:])
        W = whiten(L, matern(np.sqrt(5.)*cdist(X*phi, Z*phi)))
    return _assemble(X, W, params, c, deterministic)


def mean_features(X, params, ids=None, *, derivatives=False, c=1., deterministic=False):
    """Fixed inducing sites for the Matérn part and exact linear features.

    At the linear boundary rotate the feature space by complete QR. Keeping
    the null columns preserves the prior off the training span. There is no
    inverse of a singular linear Gram matrix, even with repeated coordinates.
    """
    phi = np.exp(params[2:])
    if ids is None:
        ids = pivots(X, lambda x,z: matern(np.sqrt(5.)*cdist(x*phi,z*phi)), np.ones(len(X)), 96)
    if params[1] == 1.:
        L = np.linalg.qr(X.T, mode="reduced" if len(X) >= X.shape[1] else "complete")[0]
        W, t, K = L, None, None
    else:
        t = np.sqrt(5.)*cdist(X*phi, X[ids]*phi)
        K = matern(t)
        G = K[ids]
        G.flat[::len(G)+1] += 1e-10
        L = np.linalg.cholesky(G)
        W = whiten(L,K)
    result = ids, L, *_assemble(X,W,params,c,deterministic)
    return (*result,t,W,K) if derivatives else result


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
                       options=dict(maxiter=max(120,budget) if attempt and budget>=100 else budget,
                                    ftol=ftol,**options))
        fit.fun += offset
        iterations += fit.nit
        pg = projected_kkt(fit.x,fit.jac,bounds)
        if not pg > 1e-3:
            break
        start,ftol,offset = fit.x,min(ftol,1e-9),fit.fun
    fit.phase = dict(restarts=attempt,iterations=int(iterations),status=int(fit.status),
                     reason=str(fit.message),objective=float(fit.fun),projected_gradient=pg,
                     qualified=bool(pg<=1e-3 and np.isfinite(fit.fun)))
    return fit


def _noiseless_reml(B,res,y,ids,extra=None):
    """Stable restricted likelihood with equality observations.

    Eliminate the non-pivots first. At pivot sites the conditional noise is
    tiny, so computing the projected precision as the difference of two
    terms of order 1/jitter would erase the stationarity signal.
    """
    d = res+1e-10
    other = np.ones(len(B),bool)
    other[ids] = False
    if not other.any():
        K = B[:,1:]@B[:,1:].T
        K.flat[::len(B)+1] += d
        L = np.linalg.cholesky(K)
        W = solve(L,np.eye(len(K)))
        v = W.sum(1)
        den = v.sum()
        P = W-np.outer(v,v)/den
        a = P@y
        ell = -.5*(2*np.log(L.diagonal()).sum()+np.log(den)+a@y)
        return ell,a,P.diagonal(),P@(B if extra is None else np.column_stack((B,extra)))

    X, Z = B[other],B[ids]
    w = 1/d[other]
    L,coef = factor(X,w,w*y[other])
    cross = solve(L,Z.T)
    S = Z@cross
    S.flat[::len(ids)+1] += d[ids]
    C = np.linalg.cholesky(S)
    A = solve(C,np.eye(len(ids)))
    a = np.empty(len(B))
    a[ids] = A@(y[ids]-Z@coef)
    coef += cross@a[ids]
    a[other] = w*(y[other]-X@coef)
    T = np.empty_like(B)
    T[ids] = A@cross.T
    T[other] = (solve(L,X.T).T-(X@cross)@T[ids])*w[:,None]
    diag = np.empty(len(B))
    diag[ids] = A.diagonal()
    diag[other] = w*(1.-dot_rows(X,T[other]))
    T[:,0] = 0.  # The REML projection annihilates the flat intercept.
    ell = -.5*(2*np.log(L.diagonal()).sum()+2*np.log(C.diagonal()).sum()
               +np.log(d[other]).sum()+a@y)
    if extra is not None:
        rhs = X.T@(w[:,None]*extra[other])
        R = np.empty_like(extra)
        R[ids] = A@(extra[ids]-cross.T@rhs)
        R[other] = w[:,None]*(extra[other]-X@solve(L,rhs+Z.T@R[ids]))
        T = np.column_stack((T,R))
    return ell,a,diag,T


def _linear_spectrum(X,y):
    """Center out the intercept and distinguish support from convergence."""
    X = X-X.mean(0)
    y = y-y.mean()
    U,s,Vt = np.linalg.svd(X,full_matrices=False)
    eps = np.finfo(float).eps*max(X.shape)
    norm = s.max(initial=0.)
    keep = s>eps*norm
    U,s = U[:,keep],s[keep]
    projection = U.T@y
    coef = Vt[keep].T@(projection/s)
    miss = y-U@projection
    limit = 10*eps*(np.linalg.norm(y)+norm*np.linalg.norm(coef))
    supported = np.linalg.norm(miss)<=limit
    constant = .5*(np.log(len(y))+(len(y)-1-len(s))*np.log(1e-10)+miss@miss/1e-10)
    return U,s*s,projection,miss,constant,bool(supported)


def _profile_amplitude(energy,projection,jitter):
    """Bounded log-signal optimum for the projected scalar spectrum."""
    sq = projection**2
    def value(x):
        den = jitter+np.exp(x)*energy
        return .5*np.sum(np.log(den)+sq/den)+x*x/18
    opt = minimize_scalar(value,bounds=(-5.5,4.),method="bounded",
                          options=dict(xatol=1e-11))
    return min((-5.5,float(opt.x),4.),key=value)


def kernel_loss(X,n,y,sse,ids,*,c=1.,deterministic=False):
    """REML value and physical gradient at fixed pivots, including both faces."""
    m,d = X.shape
    center = .5*np.log(6/d)
    Z = X[ids]
    X2,Z2 = X*X,Z*Z
    linear_X = X/np.sqrt(c*d)
    spectrum = _linear_spectrum(linear_X,y) if deterministic else None

    def loss(p,face_only=False):
        signal,w = np.exp(p[0]),p[1]
        shift = p[3:]-center
        grad = np.zeros_like(p)
        if w==1. and deterministic:
            U,energy,projection,miss,constant,_ = spectrum
            den = signal*energy+1e-10
            sq = projection**2/den
            grad[0] = .5*np.sum((1-sq)*(signal*energy/den))+p[0]/9.
            grad[3:] = shift/4
            if not face_only:
                # Include the inactive Matérn covariance and its residual
                # diagonal in the physical one-sided derivative at w=1.
                _,_,_,_,_,W,_ = mean_features(X,np.r_[p[0],0.,p[3:]],ids,
                                                derivatives=True,c=c,deterministic=True)
                proj = U.T@W
                E = W-W.mean(0)-U@proj
                pd = (1.-1./m-dot_rows(U,U))/1e-10+(U*U)@(1./den)
                a = miss/1e-10+U@(projection/den)
                trace = np.sum(proj**2/den[:,None])+np.sum(E*E)/1e-10
                v = a@W
                mat = .5*signal*(v@v-trace+(a*a-pd)@np.maximum(0.,1.-dot_rows(W,W)))
                grad[1] = grad[0]-p[0]/9.+mat
            val = .5*np.sum(np.log(den)+sq)+p[0]**2/18+shift@shift/8+constant
            return val,grad

        if w==1.:
            B,res = linear(np.sqrt(signal)*linear_X),np.full(m,1e-10)
            if not face_only:
                _,_,_,_,_,W,_ = mean_features(X,np.r_[p[0],0.,p[3:]],ids,derivatives=True,c=c)
        else:
            pars = np.concatenate((p[:2],p[3:]))
            _,L,B,res,t,W,K = mean_features(X,pars,ids,derivatives=True,c=c,
                                            deterministic=deterministic)
        if deterministic:
            extra = linear_X if w==0. and not face_only else None
            ell,a,pd,T = _noiseless_reml(B,res,y,ids,extra)
        else:
            eta = link(p[2])
            ell,score,a,pd,T = reml(B,res,eta,n,y,sse)
            grad[2] = score.sum()*link_deriv(p[2])
            def apply_P(F):
                return (F-B@(T.T@F))/(res+np.exp(eta)/n)[:,None]

        linear_score = mat_score = 0.
        if w>0.:
            F = B[:,-d:]
            v = a@F
            linear_score = .5*(v@v-np.sum(T[:,-d:]*F))/w
        elif not face_only:
            projected = T[:,-d:] if deterministic else apply_P(linear_X)
            v = a@linear_X
            linear_score = .5*signal*(v@v-np.sum(projected*linear_X))
        if w<1. or not face_only:
            sf = signal*(1-w)
            h = a*a-pd
            TW = T[:,1:len(ids)+1]/np.sqrt(sf) if w<1. else apply_P(W)
            v = a@W
            mat_score = .5*signal*(v@v-np.sum(TW*W)+h@np.maximum(0.,1.-dot_rows(W,W)))
        if w<1.:
            # Differentiate the off-diagonal Nyström projection at fixed
            # pivots. The residual restores the exact marginal variance.
            R = sf*(np.outer(a,v)-TW-h[:,None]*W)
            R = solve_triangular(L.T,R.T,lower=False,check_finite=False).T
            M = R.copy()
            M[ids] -= .5*solve(L,K.T@R)
            A = (-5./3)*M*(1+t)*np.exp(-t)
            distance = A.sum(1)@X2 + A.sum(0)@Z2 - 2*np.sum(X*(A@Z),axis=0)
            grad[3:] = distance*np.exp(2*p[3:])
        grad[0] = (1-w)*mat_score+w*linear_score-p[0]/9.
        grad[1] = linear_score-mat_score
        grad[3:] -= shift/4
        return -ell+shift@shift/8+p[0]**2/18,-grad

    loss.spectrum = spectrum
    return loss


def fit_kernel(X,n,y,sse,params,eta0,restart,*,c=1.,deterministic=False):
    """Compete a profiled linear endpoint, full ARD Matérn and bounded mixture."""
    m,d = X.shape
    center = .5*np.log(6/d)
    limits = [(-5.5,4.),(0.,1.),(LOW-4.,HIGH+4.)]+[(-7.,3.)]*d
    p0 = np.clip(np.r_[params[:2],eta0,params[2:]],*np.transpose(limits))
    ids = mean_features(X,params,c=c,deterministic=deterministic)[0]
    loss = kernel_loss(X,n,y,sse,ids,c=c,deterministic=deterministic)
    out_of_support = deterministic and not loss.spectrum[-1]
    phases,solutions = {},{}
    budget = 120 if restart else 100
    base = [0] if deterministic else [0,2]
    ard = list(range(3,d+3))
    active = sorted(base+[1])+ard

    def record(name,p,phase):
        value,g = loss(p)
        pg = projected_kkt(p,g,limits)
        phase = dict(phase,objective=float(value),weight=float(p[1]),log_signal=float(p[0]),
                     weight_gradient=float(g[1]),projected_gradient=pg,
                     qualified=bool(pg<=1e-3 and np.isfinite(value)))
        if name in phases:
            old = phases[name]
            if (not old["qualified"],old["objective"]) <= (not phase["qualified"],phase["objective"]):
                return
        phases[name] = phase
        if phase["qualified"]:
            solutions[name] = p.copy()

    def candidate(name,start,free,*,independent=False):
        face = name!="ard"
        scales = np.ones(len(free))
        if independent:
            # The smaller component changes by dw/min(w,1-w) in log
            # amplitude. Match the other log coordinates to that scale
            # while retaining the physical weight and its two exact faces.
            scales[:] = 1./min(start[1],1.-start[1])
            scales[free.index(1)] = 1.
        bounds = [limits[i] for i in free]
        if independent:
            bounds = np.asarray(bounds)/scales[:,None]
        def objective(q):
            p = start.copy()
            p[free] = q*scales
            value,g = loss(p,face)
            return value,g[free]*scales
        fit = stationary_fit(objective,start[free]/scales,120 if independent else budget,
                             bounds,gtol=5e-4,ftol=1e-10,maxcor=25)
        p = start.copy()
        p[free] = fit.x*scales
        record(name,p,dict(fit.phase,submodel_qualified=fit.phase["qualified"]))
        return p

    p = p0.copy()
    p[1],p[3:] = 1.,center
    if out_of_support:
        phases["linear"] = dict(qualified=False,linear_out_of_support=True,
                                reason="outside affine support",weight=1.)
    elif deterministic:
        p[0] = _profile_amplitude(*loss.spectrum[1:3],1e-10)
        record("linear",p,dict(reason="profiled amplitude",submodel_qualified=True))
    else:
        # Profile signal conditional on the physical noise level. Whitening
        # includes both unequal replication counts and the common jitter.
        def profile(level):
            v = 1./np.sqrt(np.exp(link(level[0]))/n+1e-10)
            w = v*v
            w /= w.sum()
            U,s,_ = np.linalg.svd((X-w@X)*v[:,None]/np.sqrt(c*d),full_matrices=False)
            p[0] = _profile_amplitude(s*s,U.T@(v*(y-w@y)),1.)
            p[2] = level[0]
            value,g = loss(p,True)
            return value,g[2:3]
        fitted = stationary_fit(profile,p[2:3].copy(),budget,[limits[2]],gtol=5e-4,ftol=1e-10)
        profile(fitted.x)
        record("linear",p,dict(fitted.phase,submodel_qualified=fitted.phase["qualified"]))

    p = p0.copy()
    p[1] = 0.
    mat = candidate("matern",p,base+ard)
    start = mat.copy() if phases["matern"]["submodel_qualified"] else p0.copy()
    start[1] = np.clip(p0[1],.05,.95)
    interior = candidate("ard",start,active)
    # An active direction bound can hide another basin. Keep the original
    # interior start independent of a face-constrained solution in that case.
    active_bound = any(mat[i] in limits[i] for i in base+ard)
    if active_bound or not phases["ard"]["qualified"]:
        second = (p0 if active_bound else start).copy()
        second[1] = .5
        trial = candidate("ard",second,active,independent=True)
        if phases["ard"]["weight"]==trial[1]:
            interior = trial
        if not solutions and 0. < p0[1] < 1.:
            # The previous mixture can be well conditioned even if the new
            # Matérn face leads to a steep, poorly scaled search direction.
            # Reuse its ARD coordinates before accepting a fixed fallback.
            warm = p0.copy()
            warm[1] = np.clip(warm[1], .05, .95)
            if not np.array_equal(warm, second):
                interior = candidate("ard", warm, active, independent=True)
                phases["ard"]["previous_mixture_restart"] = True
    if interior[1]==0. and (not phases["matern"]["qualified"] or
                           phases["ard"]["objective"]<phases["matern"]["objective"]):
        candidate("matern",interior,base+ard)
    # w=1 was independently profiled with unidentified scales at their
    # prior minimizer. Incompatible noiseless endpoints never compete.
    if interior[1]==1. and out_of_support:
        solutions.pop("ard",None)
        phases["ard"]["qualified"] = False
    source = min(solutions,key=lambda k:phases[k]["objective"],default="fixed")
    p = solutions.get(source,p0)
    if source=="fixed" and out_of_support and p[1]==1.:
        p = p.copy()
        p[1] = 0.
    info = dict(phases=phases,source=source,pivot_ids=ids.tolist(),
                linear_out_of_support=out_of_support,**phases.get(source,dict(qualified=False)))
    return np.concatenate((p[:2],p[3:])),p[2],ids,info


def mills(t):
    return np.sqrt(2/np.pi)/erfcx(-np.minimum(t,0)/np.sqrt(2)) * np.where(
        t>0, .5*np.exp(-.5*np.maximum(t,0)**2)/ndtr(np.maximum(t,0)), 1.)


def _log_mix(z, g, lam):
    if lam == 1.:
        return log_ndtr(g)
    if lam == 0.:
        return log_ndtr(z)
    return np.logaddexp(np.log1p(-lam)+log_ndtr(z), np.log(lam)+log_ndtr(g))


def tilt_likelihood(n, mean, sse, events, mu, eta, tau, g, lam=1.):
    """Compressed log density at fixed parameters, including the base normal."""
    z = (mu-tau)*np.exp(-.5*eta)
    base = -.5*(n*(LOG2PI+eta)+(sse+n*(mean-mu)**2)*np.exp(-eta))
    if lam == 0.:
        return base
    return (base + events*(_log_mix(z,g,lam)-log_ndtr(z))
            + (n-events)*(_log_mix(-z,-g,lam)-log_ndtr(-z)))


def _side_scores(z, g, r, hits, misses, lam):
    """Derivatives of log R in g and z, with the latter including dg/dz."""
    if lam != 1.:
        hits = hits*np.exp(np.log(lam)+log_ndtr(g)-_log_mix(z,g,lam))
        misses = misses*np.exp(np.log(lam)+log_ndtr(-g)-_log_mix(-z,-g,lam))
    dg = hits*mills(g)-misses*mills(-g)
    dz = r*dg-(hits*mills(z)-misses*mills(-z))
    return dg,dz


def tilt_fisher(z, g, sd, grad, lam=1.):
    """Conditional Fisher for location, log variance, offset, log slope squared."""
    if lam == 1.:
        J = (mills(g)*mills(-g))[:,None,None]*grad[:,:,None]*grad[:,None,:]
    else:
        # Standardized derivative of the Bernoulli probability.
        norm = .5*(_log_mix(z,g,lam)+_log_mix(-z,-g,lam)+LOG2PI)
        H = (lam*np.exp(-.5*g*g-norm))[:,None]*grad
        gaussian = (1-lam)*np.exp(-.5*z*z-norm)
        H[:,0] += gaussian/sd
        H[:,1] -= .5*gaussian*z
        J = H[:,:,None]*H[:,None,:]
    for s in (-1,1):
        p = (1-lam)*ndtr(s*z)+lam*ndtr(s*g)
        m1 = s*mills(s*z)
        m2 = 1-z*m1
        m3 = (z*z+2)*m1
        m4 = 3-z*(z*z+3)*m1
        J[:,0,0] += p*(m2-m1*m1)/sd**2
        J[:,0,1] += p*(m3-m1*m2)/(2*sd)
        J[:,1,1] += p*(m4-m2*m2)/4
    J[:,1,0] = J[:,0,1]
    return J


def block_scale_information_gaussian(h, v, b):
    """The b-1 pure-error contrasts plus the independent sample mean."""
    return .5*link_deriv(h)**2*(b-1+(1+b*v*np.exp(-link(h)))**-2)


def block_scale_score_gaussian(h, m, v, b, ybar, sse):
    """Derivative of the marginal block log likelihood at a fixed cavity."""
    S = np.exp(link(h))
    U = S + b*v
    return .5*link_deriv(h)*(sse/S - (b-1) + (S/U)*(b*(ybar-m)**2/U - 1.))


@dataclass
class GaussianEpisode:
    i: int
    m: float
    v: float
    h: float
    b: int = 0
    ybar: float = 0.
    sse: float = 0.
    score: float = 0.
    information: float = 0.

    def append(self, y):
        b = self.b + 1
        ybar = self.ybar + (y-self.ybar)/b
        sse = self.sse + (y-self.ybar)*(y-ybar)
        return GaussianEpisode(self.i,self.m,self.v,self.h,b,ybar,sse,
            block_scale_score_gaussian(self.h,self.m,self.v,b,ybar,sse),
            block_scale_information_gaussian(self.h,self.v,b))


def _marginal(y, m, v, h, theta, tau, za, lam, *, location_variance=False):
    """Log marginal density and derivative of the same conditional GH sum.

    The normal location posterior moves with both m and h. Differentiating
    its mean and SD accounts for this movement in the reweighting ratio.
    """
    noise = np.exp(link(h))
    sd = np.sqrt(noise)
    total = v+noise
    f, gain = noise/total, v/total
    dh = link_deriv(h)
    err = np.asarray(y)-m
    base = -.5*(LOG2PI+np.log(total)+err*err/total)
    score = np.zeros(err.shape+(4,))
    score[...,0] = err/total
    score[...,1] = .5*dh*f*(err*err/total-1)
    if lam == 0.:
        return base,score

    e = err[...,None]/sd
    u = np.sqrt(gain)*INNER
    z = (m-tau)/sd+gain*e+u
    a,k = theta
    r = np.exp(.5*k)
    g = za+a+r*(z-za)
    s = np.where(np.asarray(y)>tau,1.,-1.)[...,None]
    lz, lg = log_ndtr(s*z), log_ndtr(s*g)
    tilted = LOG_INNER_W+np.log(lam)+(lg-lz)
    full = tilted if lam == 1. else np.logaddexp(LOG_INNER_W+np.log1p(-lam),tilted)
    log_ratio = logsumexp(full,axis=-1)
    weights = s*np.exp(tilted-log_ratio[...,None])
    dg = weights*mills(s*g)
    dz = r*dg-weights*mills(s*z)
    score[...,0] += dz.sum(-1)*f/sd
    score[...,1] += dh*(dz*(-gain*f*e+.5*(gain*u-z))).sum(-1)
    score[...,2] = dg.sum(-1)
    score[...,3] = .5*r*(dg*(z-za)).sum(-1)
    if location_variance:
        # The reweighted conditional location nodes are centered at the
        # Gaussian posterior mean and spaced by sqrt(v*f) times INNER.
        post = np.exp(full-log_ratio[...,None])
        centered = INNER - (post@INNER)[...,None]
        return base+log_ratio,score,f*np.sum(post*centered**2,axis=-1)
    return base+log_ratio,score


def marginal_logpdf(y, m, v, h, theta, tau, za, lam):
    return _marginal(y,m,v,h,theta,tau,za,lam)[0]


def marginal_score(y, m, v, h, theta, tau, za, lam):
    return _marginal(y,m,v,h,theta,tau,za,lam)[1]


def marginal_fisher(m, v, h, theta, tau, za, lam):
    """Integrate p(y) u(y)u(y)' on both sides of the discontinuity.

    Integrate the Gaussian baseline analytically and only quadrature the
    difference. At vanishing tilt this recovers the Gaussian information
    without residual quadrature error.
    """
    total = v+np.exp(link(h))
    sd = np.sqrt(total)
    J = np.diag([1/total,block_scale_information_gaussian(h,v,1),0.,0.])
    if lam == 0.:
        return J
    # When v dominates physical noise, the correction concentrates on a
    # much smaller scale than the predictive SD. Resolve both scales.
    split = (tau-m)/sd
    band = 9*np.sqrt(np.exp(link(h))/total)
    edges = np.unique(np.clip([-11.,split-band,split,split+band,11.],-11.,11.))
    halves = .5*np.diff(edges)
    t = (halves[:,None]*OUTER + (edges[:-1]+halves)[:,None]).ravel()
    weight = (halves[:,None]*OUTER_W).ravel()*sd
    y = m+sd*t
    lp,u,relative_var = _marginal(y,m,v,h,theta,tau,za,lam,location_variance=True)
    ln,q = _marginal(y,m,v,h,theta,tau,za,0.)
    mass = weight*np.exp(lp)
    J += (u.T*mass)@u - (q.T*(weight*np.exp(ln)))@q
    # Louis's identity resolves the small positive Schur remainder directly.
    # For small v*I the score form above avoids cancellation in 1-E[Var]/v.
    if v*J[0,0] > .5:
        remain = (mass@relative_var)/mass.sum()
        J[0,0] = (1.-remain)/v
    return .5*(J+J.T)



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


def joint_fit(B, residual, scale, n, y, sse, events, tau, za, a0, penalty, lam):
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
        ll = tilt_likelihood(counts,y[:,None],sse[:,None],hits,loc,eta,tau,g,lam)
        cost,pg,ph = prior(x[:k],a0,d,penalty)
        val = kl+cost+.5*(TILT_PREC*x[-2:])@x[-2:]-(ll@GW).sum()
        if not derivatives:
            return val
        sign,corr = _side_scores(z,g,r,hits,counts-hits,lam)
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
                        jac.reshape(-1,4),lam).reshape(m,len(GH),4,4)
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
    # The nested-indicator covariance uses sorted grid order.
    i = np.searchsorted(t,tau)
    return np.insert(t,i,tau),np.insert(np.full(15,.5/15),i,.5)


def cdf_score(F, y, grid):
    t,w = grid
    return float(np.clip(w@np.square(F-(y<=t)),0.,1.))


class State:
    """A single Gaussian or fixed-weight tilted posterior."""
    def __init__(self, scale, B, d, n, y, sse, events, model, lam=0.):
        self.scale = scale
        self.k = len(scale.coef)
        self.x = scale.coef.copy()
        self.C = scale.cov.copy()
        self.lam = lam
        self.episode = None
        self.tail = self.joint = lam > 0.
        self.history = []
        self.phase = None
        self.needs_rebuild = self.fallback = False
        self.inference_exception_count = 0
        if self.joint:
            try:
                fitted = joint_fit(B,d,scale,n,y,sse,events,model.threshold,model.za,
                                   model.a0,model.penalty,lam)
                self.site,self.x,self.C,self.history,self.phase = fitted
                # Keep the best decreasing variational iterate under the chosen
                # law and report failure to reach the stationarity tolerance.
                self.fallback = not self.phase["qualified"]
                return
            except (np.linalg.LinAlgError, FloatingPointError) as exc:
                self.phase = dict(qualified=False,reason=str(exc),fallback="initial_iterate")
                self.fallback = True
        sd = np.exp(.5*link(scale.A@self.x))
        p = n/sd**2
        self.site = Sites(B,d,p,p*y,self.k+2 if self.tail else 0)
        if self.tail:
            # Initial variational iterate. Keep the tilt challenger live.
            self.x = np.r_[self.x,0.,0.]
            self.C = np.diag(np.r_[np.zeros(self.k),1/TILT_PREC])
            self.C[:self.k,:self.k] = scale.cov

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


def _event_gradient(state,mu,h,tau,za):
    """Scale-free direction of the mixed event probability gradient."""
    dh = link_deriv(h)
    sd = np.exp(.5*link(h))
    z = (mu-tau)/sd
    if not state.tail:
        return np.column_stack((1/sd,-.5*z*dh))
    a,k = state.theta
    r = np.exp(.5*k)
    g = za+a+r*(z-za)
    grad = np.column_stack((r/sd,-.5*r*z*dh,np.ones(len(z)),.5*r*(z-za)))
    if state.lam != 1.:
        n = np.log1p(-state.lam)-.5*z*z
        t = np.log(state.lam)-.5*g*g
        w = expit(t-n)
        grad *= w[:,None]
        grad[:,0] += (1-w)/sd
        grad[:,1] -= .5*(1-w)*z*dh
    return grad


def assimilate(state, local, i, y, tau, za):
    """Commit the complete quadratic site, or none of it.

    Conditional on the nuisance coefficients, location has variance vc.
    The tilted Fisher matrix and score have *already* integrated it. Undo
    the scalar Schur elimination only to store the conditional location
    factor. Integrating it again in the nuisance update would count it twice.
    """
    mu,h,V,A,M,vc,_,_ = local
    mu,h,v = mu[0],h[0],vc[0]
    try:
        D = np.zeros((V.shape[1],len(state.x)))
        D[1,:state.k] = A[0]
        if state.tail:
            D[0] = M[0]
            D[2:,-2:] = np.eye(2)
            score = marginal_score(y,mu,v,h,state.theta,tau,za,state.lam)
            info = marginal_fisher(mu,v,h,state.theta,tau,za,state.lam)
            remain = 1-v*info[0,0]
            if remain <= 0. or not np.isfinite(remain):
                raise FloatingPointError("invalid location precision")
            p = info[0,0]/remain
            natural = score[0]/remain
            cross = -(info[0,1:]@D[1:])/remain
            R = D@state.C
            delta = np.linalg.solve(np.eye(len(info))+info@(R@D.T),info@R)
            C = state.C-R.T@delta
            C = .5*(C+C.T)
            move = C@D.T@score
            rhs = p*mu+natural-cross@state.x
        else:
            # A fresh episode starts a single quadratic factor. At prefix b
            # replace b-1 in natural parameters about the original h.
            old = state.episode
            if old is None or old.i!=i:
                old = GaussianEpisode(i,mu,v,h)
            block = old.append(y)
            dJ = block.information-old.information
            ds = block.score-old.score-dJ*(h-old.h)
            a = A[0]
            R = state.C@a
            denom = 1.+dJ*(a@R)
            C = state.C-(dJ/denom)*np.outer(R,R)
            move = (ds/denom)*R
            # Conditional on the episode's fixed scale, the raw Gaussian
            # likelihood still adds exactly one location observation.
            p = np.exp(-link(old.h))
            rhs,cross = p*y,None
        x = state.x+move
        if (not np.isfinite(x).all() or not np.isfinite(C).all()
                or np.max(abs(move))>20. or (state.tail and x[-1]<2*np.log(.1)) or p<0):
            raise FloatingPointError("invalid quadratic update")
        np.linalg.cholesky(C)
        site = state.site
        trial = site.trial(i,p,rhs,cross)
        if not all(np.isfinite(t).all() for t in trial) or np.any(trial[-1].diagonal()<=0.):
            raise FloatingPointError("invalid location factor")
    except (np.linalg.LinAlgError, FloatingPointError):
        state.inference_exception_count += 1
        state.needs_rebuild = True
        return 0.
    site.coef,site.slope,site.cross[i],site.p[i],site.h[i],site.L = trial
    state.x,state.C = x,C
    if not state.tail:
        state.episode = block
    return 1.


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


def conditional_boundary(a,kappa,lam,za):
    """Solve p_lam(z)=Phi(za). The two endpoint roots bracket the unique root."""
    a,kappa,lam,za = np.broadcast_arrays(a,kappa,lam,za)
    r = np.exp(.5*kappa)
    right = za-a/r
    if np.all(lam == 1.):
        return right
    if np.all(lam == 0.):
        return za
    lo,hi = np.minimum(za,right),np.maximum(za,right)
    z = (1-lam)*za+lam*right
    target = ndtr(za)
    for _ in range(52):
        g = za+a+r*(z-za)
        diff = (1-lam)*ndtr(z)+lam*ndtr(g)-target
        lo,hi = np.where(diff<0,z,lo),np.where(diff>0,z,hi)
        deriv = ((1-lam)*np.exp(-.5*z*z)+lam*r*np.exp(-.5*g*g))/np.sqrt(2*np.pi)
        step = diff/np.maximum(deriv,1e-300)
        done = (abs(step)<=2e-14)|(hi-lo<=2e-14)
        if done.all():
            break
        trial = z-step
        z = np.where(done,z,np.where((trial>lo)&(trial<hi),trial,.5*(lo+hi)))
    return np.where(lam==0.,za,np.where(lam==1.,right,z))


def _admission_nodes(m,h,vm,vh,cov,tau,crit,x):
    """Integrate h | mu. Each row conditions on one offset/slope atom.

    For positive critical z the accepted half-line reverses. At z=0 the
    condition depends on location alone. A deterministic h is integrated
    analytically over location, avoiding a quadrature of a step function.
    """
    sm = np.sqrt(vm)
    hs = cov/np.where(sm>0.,sm,1.)
    sh = np.sqrt(np.maximum(0.,vh-hs*hs))
    low,high = np.exp(LOW),np.exp(HIGH)
    t = np.exp(np.minimum(700.,h))
    sd = np.sqrt((t+low)/(1+t/high))
    fixed = (vh==0.)|(crit==0.)
    # A nearly known scale produces the reciprocal near-step in mu. If
    # its transition is narrower than a location SD, resolve that row
    # by integrating mu | h analytically on the same positive rule.
    width = .5*abs(crit)*sd*link_deriv(h)*np.sqrt(vh)
    refine = (width<sm)&~fixed&(sh>0.)
    primary = ~(refine|fixed)
    q = np.empty((len(m),len(x)))
    if fixed.any():
        # Evaluate a physical equality with the same link used by the law.
        boundary = tau+crit[fixed]*np.exp(.5*link(h[fixed]))-m[fixed]
        positive = sm[fixed]>0
        z = np.where(positive,boundary/np.where(positive,sm[fixed],1.),
                     np.where(boundary>=0.,np.inf,-np.inf))
        q[fixed] = z[:,None]
    if primary.any():
        i = np.flatnonzero(primary)
        delta = m[i,None]-tau+sm[i,None]*x
        c = crit[i,None]
        B = (delta/c)**2
        u = np.where((B>low)&(B<high),B,1.)
        limit = np.log(u-low)-np.log1p(-u/high)
        diff = np.where(c<0.,1.,-1.)*(limit-h[i,None]-hs[i,None]*x)
        z = diff/np.where(sh[i,None]>0.,sh[i,None],1.)
        if (sh[i]==0.).any():
            z = np.where(sh[i,None]>0,z,np.where(diff>=0,np.inf,-np.inf))
        z[delta<=c*np.where(c<0.,np.sqrt(high),np.sqrt(low))] = np.inf
        z[delta>=c*np.where(c<0.,np.sqrt(low),np.sqrt(high))] = -np.inf
        q[i] = z
        # Also resolve remote tails missed entirely by the location nodes.
        refine[i] = np.isinf(z).all(axis=1)&(sm[i]>0.)&(sh[i]>0.)
    if refine.any():
        i = np.flatnonzero(refine)
        sx = np.sqrt(vh[i])
        slope = cov[i]/sx
        s = np.sqrt(np.maximum(0.,vm[i]-slope*slope))
        t = np.exp(np.minimum(700.,h[i,None]+sx[:,None]*x))
        b = np.sqrt((t+low)/(1+t/high))
        gap = tau+crit[i,None]*b-m[i,None]-slope[:,None]*x
        q[i] = np.where(s[:,None]>0,gap/np.where(s>0,s,1.)[:,None],
                        np.where(gap>=0,np.inf,-np.inf))
    return q


def _admission_tails(q,w):
    log_w = np.log(w)
    lp = logsumexp(log_w+log_ndtr(q),axis=1)
    ln = logsumexp(log_w+log_ndtr(-q),axis=1)
    norm = np.logaddexp(lp,ln)
    return lp-norm,ln-norm


def _quadrature_tails(q,w):
    """Sum both tails independently. Keep remote masses in log space."""
    p = ndtr(q)@w
    n = w.sum()-p
    small = n<.01
    if small.any():
        n[small] = ndtr(-q[small])@w
    remote = np.minimum(p,n)<1e-200
    norm = p+n
    with np.errstate(divide='ignore'):
        lp,ln = np.log(p/norm),np.log(n/norm)
    if remote.any():
        ids = np.flatnonzero(remote)
        ids = ids[np.isfinite(q[ids]).any(axis=1)]
        if len(ids):
            lp[ids],ln[ids] = _admission_tails(q[ids],w)
    return lp,ln


def _scale_crossings(m,h,vh,cov,tau,crit):
    """Partition the standardized scale axis at every admission crossing."""
    sh = np.sqrt(vh)
    b = cov/sh
    low,high = np.exp(LOW),np.exp(HIGH)
    def sigma(t):
        u = np.exp(min(700.,h+sh*t))
        return np.sqrt((low+u)/(1.+u/high))
    def gap(t):
        return tau-m+crit*sigma(t)-b*t

    # sigma'(h) has a single maximum. Split at both stationary points
    # when the location trend opposes the change in the scale boundary.
    lo,hi = -12.,12.
    if b!=0.:
        left,right = sorted(((tau-m+crit*np.sqrt(low))/b,(tau-m+crit*np.sqrt(high))/b))
        lo,hi = min(lo,left-1.),max(hi,right+1.)
    edges = [lo,hi]
    if b*crit>0.:
        def slope(t):
            return .5*crit*sh*sigma(t)*link_deriv(h+sh*t)-b
        peak = (np.log((high-low+np.sqrt((high-low)**2+16*high*low))/4)-h)/sh
        peak = np.clip(peak,lo,hi)
        for x,y in ((lo,peak),(peak,hi)):
            if slope(x)*slope(y)<0.:
                edges.append(brentq(slope,x,y,xtol=1e-14))
    edges.sort()
    roots = [brentq(gap,x,y,xtol=1e-14) for x,y in zip(edges,edges[1:])
             if gap(x)*gap(y)<0.]
    return b,edges,roots,gap


def _correlated_tails(m,h,vm,vh,cov,tau,crit,diagnostics=None):
    b,edges,roots,gap = _scale_crossings(m,h,vh,cov,tau,crit)
    if abs(cov)>=np.sqrt(vm*vh)*(1.-4*np.finfo(float).eps):
        # With no residual location variance, the sign alternates between
        # successive roots. Use the smaller normal tail on each interval.
        tails = [-np.inf,-np.inf]
        side = int(b<0.)
        for x,y in zip([-np.inf,*roots],[*roots,np.inf]):
            a,c = (log_ndtr(-x),log_ndtr(-y)) if x>0. else (log_ndtr(y),log_ndtr(x))
            tails[side] = np.logaddexp(tails[side],a+np.log(-np.expm1(c-a)))
            side = 1-side
        return tails

    s = np.sqrt(vm-b*b)
    sign = -1. if gap(0.)>0. else 1.
    def integrand(t):
        return np.exp(-.5*(t*t+LOG2PI))*ndtr(sign*gap(t)/s)
    points = [x for x in roots+edges if -12.<x<12.]
    p,err = quad(integrand,-12.,12.,points=points,epsabs=1e-12,epsrel=1e-12)
    if diagnostics is not None and err>1e-11:
        diagnostics.admission_unresolved_count += 1
    return (np.log(p),np.log1p(-p)) if sign>0. else (np.log1p(-p),np.log(p))


@lru_cache(None)
def _normal_legendre(order):
    """A normal integral on [-10,10], omitting less than 2e-23 mass."""
    x,w = roots_legendre(order)
    x *= 10.
    w *= np.exp(-.5*x*x)
    return x,w/w.sum()


def _gaussian_tails(mu,h,V,tau,crit,diagnostics=None):
    vm,vh,cov = V[:,0,0],V[:,1,1],V[:,0,1]
    crit = np.broadcast_to(crit,mu.shape)
    q = _admission_nodes(mu,h,vm,vh,cov,tau,crit,LOC)
    lp,ln = _quadrature_tails(q,LOC_W)
    scale = np.sqrt(vm*vh)
    correlated = (abs(cov)>.85*scale)&(scale>0.)&(crit!=0.)
    singular = abs(cov)>=scale*(1.-4*np.finfo(float).eps)
    cutoff = 1.-getattr(diagnostics,"beta",.25)
    near = (abs(np.exp(lp)-cutoff)<.02)&(scale>0.)&(crit!=0.)
    ids = np.flatnonzero(near&~correlated)
    for n in (128,256,512):
        if not len(ids):
            break
        x,w = _normal_legendre(n)
        prev = np.exp(lp[ids])
        q = _admission_nodes(mu[ids],h[ids],vm[ids],vh[ids],cov[ids],tau,crit[ids],x)
        lp[ids],ln[ids] = _quadrature_tails(q,w)
        ids = ids[abs(np.exp(lp[ids])-prev)>1e-11]
    # Integrate in scale, splitting any remaining transition at its roots.
    adaptive = correlated & (singular | (np.minimum(lp,ln)>-40.))
    adaptive[ids] = True
    for i in np.flatnonzero(adaptive):
        lp[i],ln[i] = _correlated_tails(mu[i],h[i],vm[i],vh[i],cov[i],tau,crit[i],diagnostics)
    return lp,ln


@lru_cache(None)
def _hk_rule(nh,nk):
    rule = _hermite if nh<=96 else _normal_legendre
    h,wh = rule(nh)
    k,wk = rule(nk)
    return h[:,None],k,np.outer(wh,wk).ravel()


def _standardize(gap,sd):
    if (sd>0.).all():
        return gap/sd
    return np.divide(gap,sd,out=np.where(gap>=0.,np.inf,-np.inf),where=sd>0.)


def _full_tilt_admission(mu,h,V,theta,tau,za,diagnostics=None):
    """Condition on h,kappa, then integrate the Gaussian (mu,a) pair analytically."""
    sh = np.sqrt(np.maximum(0.,V[:,1,1]))
    bh = V[:,1,:]/np.where(sh>0.,sh,1.)[:,None]
    U = V-bh[:,:,None]*bh[:,None,:]
    sk = np.sqrt(np.maximum(0.,U[:,3,3]))
    bk = U[:,3,:]/np.where(sk>0.,sk,1.)[:,None]
    C = U-bk[:,:,None]*bk[:,None,:]
    vm,ma,va = np.maximum(C[:,0,0],0.),C[:,0,2],np.maximum(C[:,2,2],0.)

    def integrate(i,hk):
        x,y,w = _hk_rule(*hk)
        def shift(j):
            return bh[i,j,None,None]*x+bk[i,j,None,None]*y
        # Scale depends on h alone. Use one column across all kappa nodes.
        t = np.exp(np.minimum(700.,h[i,None,None]+sh[i,None,None]*x))
        sd = np.sqrt((t+np.exp(LOW))/(1+t/np.exp(HIGH)))
        loc = mu[i,None,None]-tau+shift(0)
        a = theta[0]+shift(2)
        kh = theta[1]+bh[i,3,None,None]*x
        ky = sk[i,None,None]*y
        r = np.exp(.5*kh)*np.exp(.5*ky)
        # L = a + r*mu/sigma is conditionally Gaussian, including
        # the posterior cross covariance of location and offset.
        slope = r/sd
        var = va[i,None,None]+slope*(2*ma[i,None,None]+slope*vm[i,None,None])
        q = _standardize(r*za-a-slope*loc,np.sqrt(np.maximum(var,0.)))
        return _quadrature_tails(q.reshape(len(loc),-1),w)

    # Keep the working arrays for hundreds of proposed sites in cache.
    def batch(rows,hk):
        size = max(1,32768//(hk[0]*hk[1]))
        if len(rows)<=size:
            return integrate(rows,hk)
        chunks = [integrate(rows[i:i+size],hk) for i in range(0,len(rows),size)]
        return tuple(map(np.concatenate,zip(*chunks)))

    full = np.arange(len(mu))
    coarse = batch(full,(8,8))[0]
    lp,ln = batch(full,(12,12))
    p = np.exp(lp)
    ids = np.flatnonzero(((p>=.65)&(p<=.85))|(abs(p-np.exp(coarse))>1e-9))
    if not len(ids):
        return lp,ln
    # Separate the two errors before increasing the tensor order. If h
    # has converged already, the remaining variation is along kappa.
    test_h = np.exp(batch(ids,(8,12))[0])
    smooth = abs(test_h-p[ids])<1e-11
    fast = ids[smooth]
    for order in ((8,16),(8,24),(8,36)):
        if not len(fast):
            break
        prev = np.exp(lp[fast])
        lp[fast],ln[fast] = batch(fast,order)
        fast = fast[abs(np.exp(lp[fast])-prev)>=1e-10]
    ids = np.concatenate((ids[~smooth],fast))
    for order in ((20,16),(32,24),(48,32),(64,48),(96,64),(192,128),(256,192),(384,256)):
        if not len(ids):
            break
        prev = np.exp(lp[ids])
        lp[ids],ln[ids] = batch(ids,order)
        ids = ids[abs(np.exp(lp[ids])-prev)>=1e-10]
    for i in ids:
        lp[i],ln[i] = _adaptive_tilt(mu[i],h[i],V[i],theta,tau,za,1.,diagnostics)
    return lp,ln


@lru_cache(None)
def _mixed_rule(nh,na,nk):
    x,wh = _hermite(nh)
    a,wa = _hermite(na)
    k,wk = _hermite(nk)
    wak = np.outer(wa,wk).ravel()
    w = np.outer(wak,wh).ravel()
    # For the largest refinements the total discarded weight is < 2e-13.
    keep = np.flatnonzero(w>1e-16) if nh>=24 else None
    return x,np.repeat(a,nk),np.tile(k,na),wak,w,keep


def _conditional_factor(V,j):
    """Load all coordinates on the support of the three conditioning axes."""
    u = [k for k in range(4) if k!=j]
    root,inv = psd_root(V[:,u][:,:,u])
    L = np.empty((len(V),4,3))
    L[:,u] = root
    L[:,j] = np.einsum("ni,nij->nj",V[:,j,u],inv)
    variance = V[:,j,j]-dot_rows(L[:,j],L[:,j])
    tol = 1e-11*V[:,j,j]
    return L,np.sqrt(np.where(variance>tol,variance,0.))


def _offset_quantile(z,za,lam):
    """Inverse tilted probability, retaining either small tail of q."""
    alpha = ndtr(za)
    p = ndtr(z)
    q = p+(alpha-p)/lam
    qc = (1.-alpha)+(1.-lam)*(p-alpha)/lam
    # Near cancellation, evaluate the numerator of the smaller tail
    # directly as a difference of log CDFs.
    for side,tail in ((1.,q),(-1.,qc)):
        ids = (tail<1e-6)&(tail>-1e-6)
        if ids.any():
            target = log_ndtr(side*za)
            diff = np.log1p(-lam)+log_ndtr(side*z[ids])-target
            tail[ids] = np.exp(target)*(-np.expm1(diff))/lam
    cut = ndtri(np.clip(np.minimum(q,qc),0.,.5))
    return np.where(z==za,za,np.where(q<=qc,cut,-cut))


@lru_cache(None)
def _offset_rule(order,axes,trim):
    # Exact zero coordinates need a single node, even on a high-order rule.
    rules = [_hermite(order if active else 1) for active in axes]
    x = np.asarray(np.meshgrid(*(u for u,_ in rules),indexing="ij")).reshape(3,-1)
    w = np.einsum("i,j,k->ijk",*(w for _,w in rules)).ravel()
    if trim:
        keep = w>1e-17
        x,w = x[:,keep],w[keep]
    return x,w


def _support_factor(mean,V,za,lam):
    """Orient the joint Gaussian support along the local crossing normal."""
    eig,U = np.linalg.eigh(V)
    keep = eig>1e-10*eig[-1]
    F = U[:,keep]*np.sqrt(eig[keep])
    m,h,a,k = mean
    z = conditional_boundary(a,k,lam,za)
    b = np.exp(.5*k)
    g = za+a+b*(z-za)
    tilt = lam*np.exp(-.5*g*g)
    dz = (1.-lam)*np.exp(-.5*z*z)+b*tilt
    grad = np.array([dz*np.exp(-.5*link(h)),-.5*z*dz*link_deriv(h),
                     tilt,.5*tilt*b*(z-za)])
    return F@np.linalg.qr(F.T@grad[:,None],mode="complete")[0]


def _support_intervals(mean,F,tau,za,lam,order,extent=48.):
    """Slice jointly for prior admission and conditional atom placement."""
    axis = F[:,0,None,None]
    grid = np.r_[-extent,-24.,np.linspace(-12.,12.,97),24.,extent]
    alpha = ndtr(za)
    rank = F.shape[1]
    x,w = _offset_rule(order,(rank>=2,rank>=3,False),False)
    base = (mean[:,None]+F[:,1:]@x[:rank-1])[:,:,None]
    def admitted(rows,t):
        loc,scale,offset,slope = base[:,rows]+axis*t
        u = (loc-tau)*np.exp(-.5*link(scale))
        v = za+offset+np.exp(.5*slope)*(u-za)
        return (1.-lam)*ndtr(u)+lam*ndtr(v)<=alpha

    safe = admitted(slice(None),grid)
    i,j = np.nonzero(safe[:,1:]!=safe[:,:-1])
    lo,hi = grid[j,None],grid[j+1,None]
    initial = safe[i,j,None]
    if len(i):
        for _ in range(50):
            mid = .5*(lo+hi)
            same = admitted(i,mid)==initial
            lo,hi = np.where(same,mid,lo),np.where(same,hi,mid)
    roots = (.5*(lo+hi)).ravel()
    # End each outer node's list with +infinity. Use the smaller
    # Gaussian tail for each interval's probability difference.
    row = np.r_[i,np.arange(len(w))]
    idx = np.argsort(row,kind="stable")
    right = np.r_[roots,np.full(len(w),np.inf)][idx]
    left = np.r_[-np.inf,right[:-1]]
    left[left==np.inf] = -np.inf
    ok = np.r_[initial.ravel(),safe[:,-1]][idx]
    a = log_ndtr(np.where(left>0.,-left,right))
    c = log_ndtr(np.where(left>0.,-right,left))
    logs = np.log(w[row[idx]])+a+np.log(-np.expm1(c-a))
    return left,right,ok,logs,base[:,row[idx],0].T,axis[:,0,0]


def _support_admission(mean,V,tau,za,lam,diagnostics):
    """Integrate between crossings rather than quadraturing a step."""
    F = _support_factor(mean,V,za,lam)
    def integrate(order):
        _,_,ok,logs,_,_ = _support_intervals(mean,F,tau,za,lam,order)
        return logsumexp(logs[ok]),logsumexp(logs[~ok])

    result = integrate(16)
    if F.shape[1]==1:
        return result
    for n in (32,64,96):
        prev = np.exp(result[0])
        result = integrate(n)
        p = np.exp(result[0])
        if abs(p-prev)<1e-9 and min(abs(p-.75),abs(prev-.75))>1e-3:
            return result
    if diagnostics is not None and (abs(p-prev)>1e-8 or (p>=.75)!=(prev>=.75)):
        diagnostics.admission_unresolved_count += 1
    return result


@lru_cache(None)
def _legendre(order):
    return roots_legendre(order)


def _mixed_pair(z,sm,a,b,sa,r,za,lam):
    """Integrate the conditional offset CDF along standardized location.

    z + sm*x and a + b*x are the standardized location and conditional
    mean offset. Outside [lo,hi] the event is certain or impossible.
    """
    alpha = ndtr(za)
    lo = max(-10.,(ndtri((alpha-lam)/(1.-lam))-z)/sm) if lam<alpha else -10.
    hi = min(10.,(ndtri(alpha/(1.-lam))-z)/sm) if 1.-lam>alpha else 10.
    if hi<=lo:
        return float(lo>=10.),0.

    def crossing(x):
        u = z+sm*x
        return (1.-lam)*ndtr(u)+lam*ndtr(za+a+b*x+r*(u-za))-alpha

    edges = [lo,hi]
    if crossing(lo)*crossing(hi)<0.:
        root = brentq(crossing,lo,hi)
        # A large positive correlation makes the transition arbitrarily
        # narrow. Split at its centre and eight local conditional SDs away.
        u = z+sm*root
        v = za+a+b*root+r*(u-za)
        d = (1.-lam)*sm*np.exp(-.5*u*u)+lam*(b+r*sm)*np.exp(-.5*v*v)
        width = 8.*lam*sa*np.exp(-.5*v*v)/max(abs(d),1e-300)
        edges = [lo,max(lo,root-width),root,min(hi,root+width),hi]

    def integrand(x):
        u = z+sm*x
        q = (alpha-(1.-lam)*ndtr(u))/lam
        gap = ndtri(np.clip(q,0.,1.))-za-a-b*x-r*(u-za)
        return ndtr(gap/sa)*np.exp(-.5*(x*x+LOG2PI))

    left,right = np.array(edges[:-1]),np.array(edges[1:])
    half = .5*(right-left)
    centre = .5*(left+right)
    prev = -1.
    for n in (48,96,192):
        x,w = _legendre(n)
        p = ndtr(lo)+half@(integrand(centre[:,None]+half[:,None]*x)@w)
        if abs(p-prev)<1e-13:
            return p,abs(p-prev)
        prev = p
    p,err = quad(integrand,lo,hi,points=edges[1:-1],epsabs=1e-13,epsrel=1e-13)
    return ndtr(lo)+p,err


def _adaptive_tilt(mu,h,V,theta,tau,za,lam,diagnostics):
    """Condition on h and kappa, adapting only over nonconstant axes."""
    C = V.copy()
    axes = []
    for j in (1,3):
        if C[j,j]>1e-11*V[j,j]:
            loading = C[j]/np.sqrt(C[j,j])
            axes.append(loading)
            C -= np.outer(loading,loading)
    vm,ma,va = C[0,0],C[0,2],C[2,2]
    sm = np.sqrt(max(0.,vm))
    b = ma/sm if sm else 0.
    sa = np.sqrt(max(0.,va-b*b))
    alpha = ndtr(za)
    def integral(mean,depth):
        if depth<len(axes):
            def density(x):
                p,_ = integral(mean+x*axes[depth],depth+1)
                return p*np.exp(-.5*(x*x+LOG2PI))
            return quad(density,-10.,10.,epsabs=1e-11,epsrel=1e-11)
        m,h,a,k = mean
        sd,r = np.exp(.5*link(h)),np.exp(.5*k)
        z = (m-tau)/sd
        if lam==1.:
            gap = r*(za-z)-a
            s = np.hypot(sa,b+r*sm/sd)
            return (ndtr(gap/s) if s else float(gap>=0.)),0.
        if not sm:
            cut = ndtri(np.clip((alpha-(1.-lam)*ndtr(z))/lam,0.,1.))
            gap = cut-za-a-r*(z-za)
            return (ndtr(gap/sa) if sa else float(gap>=0.)),0.
        if not sa:
            cut = conditional_boundary(a,k,lam,za)
            return ndtr((cut-z)*sd/sm),0.
        return _mixed_pair(z,sm/sd,a,b,sa,r,za,lam)
    p,err = integral(np.array([mu,h,*theta]),0)
    if diagnostics is not None and err>1e-9:
        diagnostics.admission_unresolved_count += 1
    with np.errstate(divide="ignore"):
        p = np.clip(p,0.,1.)
        return np.log(p),np.log1p(-p)


def _tilted_admission(mu,h,V,theta,tau,za,lam,diagnostics=None):
    """Analytic location or offset conditional on the remaining Gaussian axes."""
    # Determine support before a Schur subtraction can turn an exact zero
    # into a small positive conditional variance.
    eig = np.linalg.eigvalsh(V)
    singular = eig[:,-2]<=1e-10*eig[:,-1]
    fixed = (V[:,1,1]==0.)&(V[:,3,3]==0.)&(lam!=1.)&~singular
    if (singular|fixed).any():
        lp,ln = np.zeros((2,len(mu)))
        for i in np.flatnonzero(singular):
            if eig[i,-1]>0.:
                mean = np.array([mu[i],h[i],*theta])
                lp[i],ln[i] = _support_admission(mean,V[i],tau,za,lam,diagnostics)
            else:
                u = conditional_boundary(*theta,lam,za)
                ok = mu[i]<=tau+np.exp(.5*link(h[i]))*u
                lp[i],ln[i] = (0.,-np.inf) if ok else (-np.inf,0.)
        for i in np.flatnonzero(fixed):
            lp[i],ln[i] = _adaptive_tilt(mu[i],h[i],V[i],theta,tau,za,lam,diagnostics)
        # Absolute-error quadrature settles the decision but can round a
        # remote tail to zero. Keep such tails on the two-sided log rule.
        rows = ~singular&(~fixed|(np.minimum(lp,ln)<-25.))
        if rows.any():
            if lam==1.:
                lp[rows],ln[rows] = _full_tilt_admission(mu[rows],h[rows],V[rows],theta,
                                                         tau,za,diagnostics)
            else:
                lp[rows],ln[rows] = _mixed_admission(mu[rows],h[rows],V[rows],theta,
                                                    tau,za,lam,diagnostics)
        return lp,ln
    if lam==1.:
        return _full_tilt_admission(mu,h,V,theta,tau,za,diagnostics)

    return _mixed_admission(mu,h,V,theta,tau,za,lam,diagnostics)


def _mixed_admission(mu,h,V,theta,tau,za,lam,diagnostics):
    La,sa = _conditional_factor(V,2)
    _,sm = _conditional_factor(V,0)
    u = conditional_boundary(*theta,lam,za)
    b = np.exp(.5*theta[1])
    zt = za+theta[0]+b*(u-za)
    phi_t = np.exp(-.5*zt*zt)
    location_width = (sm*np.exp(-.5*link(h)))*((1.-lam)*np.exp(-.5*u*u)+lam*b*phi_t)
    offset_width = sa*lam*phi_t
    use_a = offset_width>location_width

    # The location rule conditions on kappa and offset first so the
    # nonlinear crossing is shared by all sites with the same tilt law.
    tol = 4*np.finfo(float).eps*np.max(V.diagonal(axis1=1,axis2=2),axis=1)
    def loading(C,j):
        s = np.sqrt(np.maximum(C[:,j,j],0.))
        return np.divide(C[:,:,j],s[:,None],out=np.zeros_like(C[:,:,j]),
                         where=(C[:,j,j]>tol)[:,None])

    bk = loading(V,3)
    U = V-bk[:,:,None]*bk[:,None,:]
    ba = loading(U,2)
    C = U[:,:2,:2]-ba[:,:2,None]*ba[:,None,:2]
    C[:,0,0] = np.where(C[:,0,0]>tol,C[:,0,0],0.)
    C[:,1,1] = np.where(C[:,1,1]>tol,C[:,1,1],0.)
    C[:,0,1] = C[:,1,0] = np.where(C[:,0,0]*C[:,1,1]>0.,C[:,0,1],0.)
    bh = loading(C,1)
    shared = np.all(V[:,2:,2:]==V[:1,2:,2:])
    low,high = np.exp(LOW),np.exp(HIGH)
    width = .5*abs(za)*np.exp(.5*link(h))*link_deriv(h)*bh[:,1]
    sharp = (sm==0.)|(width>1.5*sm)
    lp,ln = np.full((2,len(mu)),-np.inf)

    def location_rule(rows,nh,na,nk):
        x,y,z,wak,w,keep = _mixed_rule(nh,na,nk)
        # State.local supplies one global tilt law for all paid or proposed
        # sites. Solve its boundary once per order, outside the row chunks.
        g = rows[:1] if shared else rows
        a = theta[0]+ba[g,2,None]*y+bk[g,2,None]*z
        k = theta[1]+bk[g,3,None]*z
        bound = conditional_boundary(a,k,lam,za)
        # Retain the entire rule when resolving a remote tail.
        if keep is not None and np.min(np.minimum(lp[rows],ln[rows]))>-14.:
            ak,ix = np.divmod(keep,nh)
            w = w[keep]
        else:
            keep = None
        size = max(1,32768//len(w))
        for start in range(0,len(rows),size):
            sl = slice(start,start+size)
            i = rows[sl]
            crit = bound if shared else bound[sl]
            loc = mu[i,None]+ba[i,0,None]*y+bk[i,0,None]*z
            scale = h[i,None]+ba[i,1,None]*y+bk[i,1,None]*z
            narrow = sharp[i] if nh>=16 else sm[i]==0.
            if narrow.any():
                # Integrate each conditional (mu,h) pair, including rank-one
                # laws, before averaging its two log tails over (a,kappa).
                j = i[narrow]
                cov = np.repeat(C[j],len(wak),axis=0)
                b = np.broadcast_to(crit,loc.shape)[narrow].ravel()
                tails = _gaussian_tails(loc[narrow].ravel(),scale[narrow].ravel(),cov,tau,b)
                for out,tail in zip((lp,ln),tails):
                    out[j] = logsumexp(np.log(wak)+tail.reshape(len(j),-1),axis=1)
                if narrow.all():
                    continue
                i,loc,scale = i[~narrow],loc[~narrow],scale[~narrow]
                if not shared:
                    crit = crit[~narrow]
            if keep is None:
                scale = scale[...,None]+bh[i,1,None,None]*x
                loc = loc[...,None]+bh[i,0,None,None]*x
                crit = crit[...,None]
            else:
                scale = scale[:,ak]+bh[i,1,None]*x[ix]
                loc = loc[:,ak]+bh[i,0,None]*x[ix]
                crit = crit[:,ak]
            t = np.exp(np.minimum(700.,scale))
            sd = np.sqrt((t+low)/(1.+t/high))
            q = (tau+sd*crit-loc).reshape(len(i),-1)/sm[i,None]
            lp[i],ln[i] = _quadrature_tails(q,w)

    def offset_rule(rows,order):
        axes = tuple(np.any(La[rows]!=0.,axis=(0,1)).tolist())
        trim = order>=24 and np.min(np.minimum(lp[rows],ln[rows]))>-14.
        x,w = _offset_rule(order,axes,trim)
        size = max(1,32768//len(w))
        for start in range(0,len(rows),size):
            i = rows[start:start+size]
            loc,scale,off,k = (La[i]@x).transpose(1,0,2)
            t = np.exp(np.minimum(700.,h[i,None]+scale))
            z = (mu[i,None]+loc-tau)*np.sqrt((1.+t/high)/(low+t))
            cut = _offset_quantile(z,za,lam)
            gap = cut-za-np.exp(.5*(theta[1]+k))*(z-za)-theta[0]-off
            # With zero conditional variance the event is inclusive.
            lp[i],ln[i] = _quadrature_tails(_standardize(gap,sa[i,None]),w)

    def evaluate(rows,order,pivot):
        a = rows[pivot[rows]]
        if len(a):
            offset_rule(a,order)
        m = rows[~pivot[rows]]
        if len(m):
            # Kappa can be the last coordinate to converge. Grow all three
            # axes together so that resolving it does not over-integrate
            # location or offset on a broad, smooth posterior.
            nh = na = nk = order
            if not V[m,1,1].any() and not V[m,3,3].any():
                nh,nk = 1,1
            location_rule(m,nh,na,nk)

    def crossing(a,b):
        return ((a>=.75)!=(b>=.75))|(abs(a-.75)<=1e-3)|(abs(b-.75)<=1e-3)

    singular = (sa==0.)&(sm==0.)
    for i in np.flatnonzero(singular):
        mean = np.array([mu[i],h[i],*theta])
        lp[i],ln[i] = _support_admission(mean,V[i],tau,za,lam,diagnostics)
    rows = np.flatnonzero(~singular)
    if not len(rows):
        return lp,ln
    evaluate(rows,3,use_a)
    near = np.zeros(len(mu),bool)
    for order in (4,6,8,12,16,24,32):
        prev = np.exp(lp[rows])
        prior = lp[rows].copy()
        evaluate(rows,order,use_a)
        p = np.exp(lp[rows])
        near[rows] |= crossing(prev,p)
        refine = np.abs(p-prev)>np.where((p>=.70)&(p<=.80),1e-8,1e-7)
        if order<=12:
            finite = np.isfinite(prior)&np.isfinite(lp[rows])
            refine[finite] |= abs(prior[finite]-lp[rows][finite])>1e-4
            refine |= sharp[rows]
            if order<12:
                refine |= use_a[rows]
            if order<8:
                refine |= np.abs(p-prev)>1e-9
        retain = refine&~near[rows]
        e0 = np.abs(p-prev)[retain]
        rows = rows[retain]
        if not len(rows):
            break

    # Away from the cutoff, resolve a discontinuous outer rule using
    # the other orientation before escalating the quadrature order.
    if len(rows):
        l0,n0 = lp[rows].copy(),ln[rows].copy()
        evaluate(rows,24,~use_a)
        prev = np.exp(lp[rows])
        evaluate(rows,32,~use_a)
        p = np.exp(lp[rows])
        unresolved = (np.minimum(e0,abs(p-prev))>1e-7)&(abs(p-np.exp(l0))>1e-7)
        near[rows] |= crossing(prev,p)|crossing(np.exp(l0),p)|unresolved
        primary = e0<=abs(p-prev)
        lp[rows] = np.where(primary,l0,lp[rows])
        ln[rows] = np.where(primary,n0,ln[rows])
    rows = np.flatnonzero(near)
    if len(rows):
        # Check both orientations and convergence of the preferred one.
        evaluate(rows,32,use_a)
        primary32 = np.exp(lp[rows])
        evaluate(rows,32,~use_a)
        other32 = np.exp(lp[rows])
        evaluate(rows,64,use_a)
        primary64 = np.exp(lp[rows])
        settled = ((abs(primary32-primary64)<1e-10)&(abs(other32-primary64)<1e-10)
                   & (abs(primary64-.75)>1e-10))
        rows = rows[~settled]
        primary64 = primary64[~settled]
    if len(rows):
        evaluate(rows,96,use_a)
        l0,n0 = lp[rows].copy(),ln[rows].copy()
        evaluate(rows,64,~use_a)
        other64 = np.exp(lp[rows])
        evaluate(rows,96,~use_a)
        l1,n1 = lp[rows],ln[rows]
        e0,e1 = abs(np.exp(l0)-primary64),abs(np.exp(l1)-other64)
        # A resolved pivot has priority over a discontinuous outer rule.
        pick_other = (e0>1e-9)&(e1<e0)
        lp[rows] = np.where(pick_other,l1,l0)
        ln[rows] = np.where(pick_other,n1,n0)
        disagreement = ((primary64>=.75)!=(other64>=.75))&((np.exp(l0)>=.75)!=(np.exp(l1)>=.75))
        unresolved = disagreement|((e0>1e-8)&(e1>1e-8))
        for i in rows[unresolved]:
            lp[i],ln[i] = _adaptive_tilt(mu[i],h[i],V[i],theta,tau,za,lam,diagnostics)
    return lp,ln


def _admission(mu,h,V,theta,tau,za,lam,diagnostics=None):
    if lam==0. or V.shape[1]==2 or not np.any(V[:,2:,2:]):
        bound = za if lam==0. or V.shape[1]==2 else conditional_boundary(*theta,lam,za)
        return _gaussian_tails(mu,h,V,tau,bound,diagnostics)
    return _tilted_admission(mu,h,V,theta,tau,za,lam,diagnostics)


def _event(mu,h,V,theta,tau,za,lam):
    out = np.zeros(len(h))
    if lam!=1.:
        for weights,_,_,_,mg,vg,_ in _conditional(mu,h,V[:,:2,:2],None,tau,za):
            out += (1-lam)*(ndtr(mg/np.sqrt(1+vg))@weights)
    if lam!=0.:
        for weights,_,_,_,mg,vg,_ in _conditional(mu,h,V,theta,tau,za):
            out += lam*(ndtr(mg/np.sqrt(1+vg))@weights)
    return out


def chance_log_and_event_probability(mu,h,V,theta,tau,za,lam=None):
    if lam is None:
        lam = float(V.shape[1]>2)
    return (*_admission(mu,h,V,theta,tau,za,lam),_event(mu,h,V,theta,tau,za,lam))


def chance_and_event_probability(mu,h,V,theta,tau,za,lam=None):
    log_pi,_,event = chance_log_and_event_probability(mu,h,V,theta,tau,za,lam)
    return np.exp(log_pi),event


def predictive_cdf(state, local, grid, tau, za, lam=None):
    """Pre-draw CDF. Positive nodes integrate each truncated side.

    The side masses are computed analytically conditional on h and kappa.
    Integrate a given location analytically and normalize the remaining
    location weights within each side to preserve the exact threshold CDF.
    """
    mu,h,V = local[:3]
    t = grid[0]
    if lam is None:
        lam = state.lam
    if lam == 0.:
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
    out = np.clip(out,0.,1.)
    if lam != 1.:
        out = (1-lam)*predictive_cdf(state,local,grid,tau,za,0.)+lam*out
    return out


def predict_cdf_at_value(state, local, y_std, tau, za):
    return float(predictive_cdf(state,local,(np.array([y_std]),),tau,za)[0])


class ResponseGP:
    use_tail_gp = False
    tail_mode = None
    threshold = za = 0.

    def __init__(self,basis="box",use_heteroscedastic=True,proj_U=None,allow_deterministic=True):
        self.basis,self.hetero = basis,use_heteroscedastic
        self.proj_U = proj_U
        self.params = self.last_qualified_params = None
        self.steps = self.active_var = 0
        self.D = self.D_tail = 0.
        self.allow_deterministic = allow_deterministic
        self.deterministic = self._mode_change = False
        self.num = self.den = self.lambda_t = 0.
        self.null_var = self.deployed_loss_sum = 0.
        self.unqualified_interior_count = self.selected_fit_nonconverged_count = 0
        self.fixed_fallback_count = self.linear_out_of_support_count = 0
        self.admission_unresolved_count = 0
        self.lambda_history = []
        self.active_tail = False
        self.tail_switch_count = self.fit_nonconverged_count = 0
        self.link_sat_low_count = self.link_sat_high_count = self.link_prox_count = 0
        self.inference_exception_count = 0
        self.ard_history = []
        self.length = 1.

    @property
    def needs_rebuild(self):
        return self._mode_change or any(s.needs_rebuild for s in self.all_states)

    @property
    def tau_eta(self):
        return 0. if self.deterministic else self.active_state.scale.tau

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

    def start_episode(self):
        """Reset even when two successive purchases select the same site."""
        for state in self.gauss_states:
            state.episode = None

    def _choose_lambda(self):
        if not self.use_tail_gp:
            return 0.
        if self.tail_mode == "always_tilt":
            return 1.
        if self.tail_mode == "switch_tilt":
            return float(self.D_tail>0)
        if not self.steps or self.den<=1e-12:
            return 0.
        A,B,V = self.num,self.den,self.null_var
        if self.tail_mode=="raw_shrink_tilt":
            lam = float(np.clip(A/B,0.,1.))
            return lam if lam>1e-6 else 0.
        if A<=0. or A*A<=V:
            return 0.
        gamma = 1.-V/(A*A)
        x = min(1.,gamma*A/B)
        C = self.D_tail-2.*A+B
        R = B*(1./gamma-1.)
        return float(x) if C+2.*A*x-(B+R)*x*x>0. else 0.

    def fit(self,U,n,y,sse,draws=None,restart=False,locked=False,*,events=None):
        X = transform_basis(U,self.basis)
        self.index = {x.tobytes():i for i,x in enumerate(np.asarray(U,float))}
        self.m,d = X.shape
        n,y,sse = (np.asarray(v,float) for v in (n,y,sse))
        df = n.sum()-self.m
        prev_det = self.deterministic
        self.deterministic = bool(self.allow_deterministic and df>0 and np.all(sse==0.))
        self._mode_change = False
        self._no_contrasts = df==0.
        # Reserve storage for new sites between model reviews.
        capacity = self.m+61
        if self.allow_deterministic:
            self.values = np.empty(capacity)
            self.values[:self.m] = y
        first = self.params is None
        if first:
            self.center = X.mean(0)
            self.spread = np.maximum(X.std(0),1e-6)
            self.init = (X-self.center)/self.spread
            self.offset = y.mean()
            self.unit = np.sqrt(max(y.var(),sse.sum()/n.sum(),1e-8))
            self.params = np.r_[0.,.5,np.full(d,.5*np.log(6/d))]
            if hasattr(self,"tau"):
                self.threshold = (self.tau-self.offset)/self.unit
            self.grid = score_grid(self.threshold if hasattr(self,"tau") else None)
            self.basis_grid = score_grid()
            self.basis_ids = np.searchsorted(self.grid[0],self.basis_grid[0])
            if self.proj_U is None:
                self.proj_U = sobol_measure(d)
            proj = transform_basis(self.proj_U,self.basis)-self.center
            self.c = float(np.mean(proj**2))
            self.proj_Z = proj/self.spread
        if first or prev_det!=self.deterministic:
            self.a0 = np.log(max(sse.sum()/df/self.unit**2 if df and sse.sum() else .25,1e-6))
            self.level = self.a0
        X = X-self.center
        Z = X/self.spread
        y,sse = (y-self.offset)/self.unit,sse/self.unit**2
        start = self.params if first else self.last_qualified_params
        params,level,ids,info = fit_kernel(X,n,y,sse,start,self.level,first or restart,
                                          c=self.c,deterministic=self.deterministic)
        self.params,self.level,self.pivot_ids = params,level,ids
        self.phi = np.exp(params[2:])
        _,self.L,B,res = mean_features(X,params,ids,c=self.c,deterministic=self.deterministic)
        self.Z = X[ids]
        self.last_qualified_params = params.copy()
        self.B = np.pad(B,((0,61),(0,0)))
        self.d = np.pad(res,(0,61))
        phases = info["phases"]
        self.tilt_state = None
        if self.deterministic:
            self.field = None
            self.F = np.ones((capacity,1))
            # Factor the noiseless covariance with the same 1e-10 Cholesky
            # stabilization as REML. Paid coordinates are equality constraints.
            precision = 1/(res+1e-10)
            self.det_L,self.det_coef = factor(B,precision,precision*y)
            self.gauss_states = self.all_states = []
            self.active_state = None
            self.ntrend,self.trend_info_I_b,self.trend_info_R_b = 0,[],0.
        else:
            self.penalty = np.sqrt(np.log(max(2,self.m))*np.log(max(d,2)))
            cold = first or prev_det
            old = None if cold or not self.hetero else self.gauss_states[1]
            scales = variance_fit(Z,self.init,B,res,n,y,sse,level,self.a0,self.penalty,
                                  old,self.length,self.hetero,proj_Z=self.proj_Z,phases=phases,
                                  previous_null=None if cold else self.gauss_states[0])
            self.field = scales[-1].field
            if self.field is not None:
                self.length = self.field.ell/np.median(pdist(self.init))
            self.F = np.pad(scales[-1].A,((0,61),(0,0)))
            self.gauss_states = [State(sc,self.B,self.d,n,y,sse,None,self) for sc in scales]
            self.active_var = int(self.hetero and (locked or self.steps>=12) and self.D>0)
            self.all_states = list(self.gauss_states)
            self.lambda_t = self._choose_lambda()
            self.lambda_history.append(self.lambda_t)
            if self.use_tail_gp:
                if events is None:
                    events = [np.sum(np.asarray(row)>self.tau) for row in draws]
                args = (scales[self.active_var],self.B,self.d,n,y,sse,np.asarray(events),self)
                self.tilt_state = State(*args,lam=1.)
                self.all_states.append(self.tilt_state)
                phases["shadow"] = self.tilt_state.phase
            self.tail_switch_count += int(self.active_tail!=(self.lambda_t>0))
            self.active_tail = self.lambda_t>0
            self.active_state = self.gauss_states[self.active_var]
            if self.lambda_t == 1.:
                self.active_state = self.tilt_state
            elif self.active_tail:
                self.active_state = State(*args,lam=self.lambda_t)
                self.all_states.append(self.active_state)
                phases["deployment"] = self.active_state.phase
            self._trend_info()
        self.linear_out_of_support_count += int(info["linear_out_of_support"])
        self.unqualified_interior_count += int(not phases["ard"]["qualified"])
        self.fixed_fallback_count += int(info["source"]=="fixed")
        self.selected_fit_nonconverged_count += int(not info["qualified"])
        failures = sum(not phase.get("submodel_qualified",phase["qualified"])
                       for phase in phases.values() if not phase.get("linear_out_of_support"))
        self.fit_nonconverged_count += failures
        info.update(active=self.active_var,active_tail=self.active_tail,failed=failures,
                    degraded=failures>0,fallback=any(s.fallback for s in self.all_states),
                    deterministic=self.deterministic,lam=self.lambda_t,length=float(self.length))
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
        B,d = new_features(X,self.Z,self.params,self.L,self.c,self.deterministic)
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
        if self.deterministic:
            if U is None:
                return self.values[:self.m].copy(),np.zeros(self.m),np.zeros(self.m)
            B,res,_,ids = self._design(U)
            W = whiten(self.det_L,B)
            mean = self.offset+self.unit*(B@self.det_coef)
            var = self.unit**2*(res+dot_rows(W,W))
            if ids is not None:
                known = ids>=0
                mean[known],var[known] = self.values[ids[known]],0.
            return mean,var,np.zeros(len(B))
        mu,h,V = self._local(U)[:3]
        return self.offset+self.unit*mu,self.unit**2*V[:,0,0],self.unit**2*np.exp(link(h))

    def predict_log_var(self,U=None):
        if self.deterministic:
            size = self.m if U is None else len(np.atleast_2d(U))
            return np.full(size,-np.inf),np.zeros(size)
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
        obs = (y-self.offset)/self.unit
        if self.deterministic:
            if i==self.m:
                self._before(x,i)
                b = self.B[i]
                w = solve_triangular(self.det_L,b,lower=True,check_finite=False)
                forecast = ndtr((self.grid[0]-b@self.det_coef)/np.sqrt(self.d[i]+w@w))
            else:
                forecast = (self.grid[0]>=(self.values[i]-self.offset)/self.unit).astype(float)
            self.last_loss = self.basis_loss = cdf_score(forecast,obs,self.grid)
            self.deployed_loss_sum += self.last_loss
            self.last_increment = self.last_tail_increment = 0.
            self.steps += 1
            return -self.basis_loss

        self.before = self._before(x,i)
        forecasts = [predictive_cdf(state,local,self.grid,self.threshold,self.za)
                     for state,local in zip(self.all_states,self.before)]
        loss = [cdf_score(f,obs,self.grid) for f in forecasts]
        self.last_loss = loss[-1] if self.active_tail else loss[self.active_var]
        self.last_increment = loss[0]-loss[len(self.gauss_states)-1]
        self.last_tail_increment = 0.
        if self.use_tail_gp:
            j = len(self.gauss_states)
            self.last_tail_increment = loss[self.active_var]-loss[j]
            # Both endpoints use exactly the same pre-draw shadow state.
            normal = predictive_cdf(self.tilt_state,self.before[j],self.grid,
                                    self.threshold,self.za,0.)
            t,w = self.grid
            delta = forecasts[j]-normal
            d = w*delta
            self.num += float(d@((obs<=t)-normal))
            self.den += float(d@delta)
            V_inc = float(np.sum(d*d*normal+2.*d*np.r_[0.,np.cumsum(d*normal)[:-1]])
                          - (normal@d)**2)
            self.null_var += max(0.,V_inc)
        self.deployed_loss_sum += self.last_loss
        self.D += self.last_increment
        self.D_tail += self.last_tail_increment
        self.steps += 1
        self.basis_loss = cdf_score(forecasts[self.active_var][self.basis_ids],
                                    obs,self.basis_grid)
        return -self.basis_loss

    def update(self,x,y,i):
        if self.allow_deterministic:
            if i==self.m:
                self.values[i] = y
            elif self.deterministic:
                self._mode_change = y!=self.values[i]
                return
            elif self._no_contrasts:
                self._mode_change = y==self.values[i]
                self._no_contrasts = False
        if self.deterministic:
            b = self.B[i]
            direction = solve(self.det_L,b)
            residual = (y-self.offset)/self.unit-b@self.det_coef
            d = self.d[i]+1e-10
            coef = self.det_coef+direction*(residual/(d+b@direction))
            L = chol_add(self.det_L,b/np.sqrt(d))
            self.det_L,self.det_coef = L,coef
        else:
            for state,local in zip(self.all_states,self.before):
                power = assimilate(state,local,i,(y-self.offset)/self.unit,self.threshold,self.za)
                self.inference_exception_count += int(power==0.)
        self.m += int(i==self.m)


def chance_from_moments(mu,h,V,theta,threshold,za,lam,offset,unit,tau,diagnostics=None):
    """Exact chance menu from a shared fitted law and site-specific moments."""
    log_pi,log_1m_pi = _admission(mu,h,V,theta,threshold,za,lam,diagnostics)
    lower = ndtri_exp(np.minimum(log_pi,log_1m_pi))
    q = np.where(log_pi<=log_1m_pi,lower,-lower)
    aux = np.empty((len(mu),12))
    aux[:,0],aux[:,1] = mu,h
    aux[:,2:9] = *theta,lam,threshold,za,offset,unit
    aux[:,9],aux[:,10] = log_pi,log_1m_pi
    aux[:,11] = tau
    return np.exp(log_pi),q,V,aux


class ConstraintModel(ResponseGP):
    def __init__(self,basis="box",use_heteroscedastic=True,tau=0.,alpha=.05,
                 tail_mode="shrink_tilt",use_tail_gp=True,proj_U=None,beta_risk=.25):
        super().__init__(basis,use_heteroscedastic,proj_U,allow_deterministic=False)
        self.tau,self.za = tau,ndtri(alpha)
        if tail_mode not in ("switch_tilt","always_tilt","shrink_tilt","raw_shrink_tilt"):
            raise ValueError(tail_mode)
        self.tail_mode,self.use_tail_gp = tail_mode,use_tail_gp
        self.beta = beta_risk

    def predict_chance(self,U=None):
        state = self.active_state
        mu,h,V = self._local(U)[:3]
        chance = chance_from_moments(mu,h,V,state.theta,self.threshold,self.za,state.lam,
                                     self.offset,self.unit,self.tau,self)
        phys = link(h)+2*np.log(self.unit)
        a,k = state.theta
        if state.tail:
            z = (mu-self.threshold)*np.exp(-.5*link(h))
            g = self.za+a+np.exp(.5*k)*(z-self.za)
            shift = state.lam*(ndtr(g)*mills(z)-ndtr(-g)*mills(-z))
            phys += np.log(np.maximum(1-z*shift-shift**2,1e-14))
        return *chance,phys

    def event_probability(self,U=None):
        mu,h,V = self._local(U)[:3]
        return _event(mu,h,V,self.theta,self.threshold,self.za,self.lambda_t)

    def correlation(self,ids):
        state = self.active_state
        design = self.B[ids],self.d[ids],self.F[ids],ids
        mu,h,V,A,M,_,W,rem = state.local(design)
        grad = _event_gradient(state,mu,h,self.threshold,self.za)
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
