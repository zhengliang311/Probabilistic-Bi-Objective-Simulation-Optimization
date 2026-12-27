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
from time import perf_counter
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


def matern(t,decay=None):
    return (1 + t + t*t/3)*(np.exp(-t) if decay is None else decay)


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


def chol_add(L, x, sign=1.):
    """L chol(I + u u') using suffix sums of columns, u = inv(L) x."""
    u = solve_triangular(L, x, lower=True, check_finite=False)
    diag = 1. + sign*np.cumsum(u*u)
    if diag[-1] <= 0. or not np.isfinite(diag[-1]):
        raise np.linalg.LinAlgError("Nonpositive rank-one update")
    s = np.sqrt(diag)
    prev = np.r_[1., s[:-1]]
    T = np.cumsum((L*u)[:, ::-1], axis=1)[:, ::-1]
    return L*(prev/s) + sign*T*(u/(prev*s))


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


def _matern_basis(X, Z, ids, phi):
    """Keep the Matérn exponential for the length-scale gradient."""
    t = np.sqrt(5.)*cdist(X*phi,Z*phi)
    decay = np.exp(-t)
    K = matern(t,decay)
    G = K[ids]
    G.flat[::len(G)+1] += 1e-10
    L = np.linalg.cholesky(G)
    return L,whiten(L,K),t,K,decay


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
        L,W,t,K,_ = _matern_basis(X,X[ids],ids,phi)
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
            L,W,t,K,decay = _matern_basis(X,Z,ids,np.exp(p[3:]))
            B,res = _assemble(X,W,p,c,deterministic)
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
            R = np.outer(a,v)
            R -= TW
            R -= h[:,None]*W
            R *= sf
            R = solve_triangular(L.T,R.T,lower=False,check_finite=False).T
            A = R.copy()
            A[ids] -= .5*solve(L,K.T@R)
            A *= -5./3
            t += 1.
            A *= t
            A *= decay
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
    # Select pivots once. The first objective evaluation builds its own
    # factors at the candidate hyperparameters.
    phi = np.exp(params[2:])
    ids = pivots(X*phi, lambda x,z: matern(np.sqrt(5.)*cdist(x,z)), np.ones(m), 96)
    loss = kernel_loss(X,n,y,sse,ids,c=c,deterministic=deterministic)
    out_of_support = deterministic and not loss.spectrum[-1]
    phases,solutions = {},{}
    budget = 120 if restart else 100
    base = [0] if deterministic else [0,2]
    ard = list(range(3,d+3))
    active = sorted(base+[1])+ard

    def record(name,p,phase,final=None):
        value,g = loss(p) if final is None else final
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
        final = None
        def objective(q):
            nonlocal final
            p = start.copy()
            p[free] = q*scales
            value,g = loss(p,face)
            if not face:
                final = (p, value, g)
            return value,g[free]*scales
        fit = stationary_fit(objective,start[free]/scales,120 if independent else budget,
                             bounds,gtol=5e-4,ftol=1e-10,maxcor=25)
        p = start.copy()
        p[free] = fit.x*scales
        # Face fits still need the free one-sided weight derivative.
        result = final[1:] if final is not None and np.array_equal(p, final[0]) else None
        record(name,p,dict(fit.phase,submodel_qualified=fit.phase["qualified"]),result)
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


def crossing_g(z, b, kappa, za):
    return za+np.exp(.5*kappa)*(z-za+b)


def tilt_prior(b, kappa):
    """Negative log p_old(s b, kappa) - log(s), and its exact gradient."""
    pb, pk = TILT_PREC
    w = pb*np.exp(kappa)
    return (.5*(w*b*b+pk*kappa*kappa-kappa),
            np.array([w*b, .5*w*b*b+pk*kappa-.5]))


def _log_mix(z, g, lam):
    if lam not in (0., 1.):
        raise ValueError("Expected an endpoint")
    return log_ndtr(g if lam else z)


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
    dg = hits*mills(g)-misses*mills(-g)
    dz = r*dg-(hits*mills(z)-misses*mills(-z))
    return dg,dz


def tilt_fisher(z, g, sd, grad, lam=1.):
    """Conditional Fisher for location, log variance, offset, log slope squared."""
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
    b,k = theta
    r = np.exp(.5*k)
    g = za+r*(z-za+b)
    s = np.where(np.asarray(y)>tau,1.,-1.)[...,None]
    lz, lg = log_ndtr(s*z), log_ndtr(s*g)
    full = LOG_INNER_W+(lg-lz)
    log_ratio = logsumexp(full,axis=-1)
    weights = s*np.exp(full-log_ratio[...,None])
    dg = weights*mills(s*g)
    dz = r*dg-weights*mills(s*z)
    score[...,0] += dz.sum(-1)*f/sd
    score[...,1] += dh*(dz*(-gain*f*e+.5*(gain*u-z))).sum(-1)
    score[...,2] = r*dg.sum(-1)
    score[...,3] = .5*r*(dg*(z-za+b)).sum(-1)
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
        self.gram = (B.T*(w*self.p))@B
        self.gram.flat[len(self.gram)+1::len(self.gram)+1] += 1.
        self.rhs = B.T@(w*self.h)
        self.L = np.linalg.cholesky(self.gram)
        self.coef = solve(self.L,self.rhs)
        self.cross = np.zeros((len(B), dim))
        self.slope = np.zeros((B.shape[1], dim))
        self.needs_rebuild = False

    def append(self, i, delta_p, delta_rhs, cross=None):
        """Update cached sufficient products after integrating the FITC residual.

        A rejected update leaves all quantities at their previous values. The
        optimizer rebuilds from raw sufficient statistics including this draw.
        """
        b, d = self.B[i], self.d[i]
        p = self.p[i]+delta_p
        h = self.h[i]+delta_rhs
        if 1+d*p <= 0. or not np.isfinite(p+h):
            self.needs_rebuild = True
            return False
        w, old = 1/(1+d*p), 1/(1+d*self.p[i])
        dw = delta_p*w*old
        try:
            if np.any(self.L.diagonal()<=0.) or not np.isfinite(self.L).all():
                raise np.linalg.LinAlgError
            L = chol_add(self.L, np.sqrt(abs(dw))*b, np.sign(dw))
            rhs = self.rhs+b*(w*h-old*self.h[i])
            coef = solve(L,rhs)
            gram = self.gram+dw*np.outer(b,b)
            # O(r^2) factor check on the diagonal and the current solution.
            if (not np.isfinite(coef).all() or not np.isfinite(L).all()
                    or np.any(abs(dot_rows(L,L)-gram.diagonal())>1.e-10*gram.diagonal())
                    or np.max(abs(gram@coef-rhs))>1.e-9*(1.+np.max(abs(rhs)))):
                raise np.linalg.LinAlgError
            if cross is not None:
                slope = self.slope+np.outer(solve(L,b),
                    w*cross-dw*(b@self.slope+d*self.cross[i]))
                if not np.isfinite(slope).all():
                    raise np.linalg.LinAlgError
                self.slope = slope
                self.cross[i] += cross
        except (np.linalg.LinAlgError, FloatingPointError):
            self.needs_rebuild = True
            return False
        self.L, self.coef, self.gram, self.rhs = L, coef, gram, rhs
        self.p[i], self.h[i] = p,h
        return True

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
        g = za+r*(z-za+x[-2])
        ll = tilt_likelihood(counts,y[:,None],sse[:,None],hits,loc,eta,tau,g,lam)
        cost,pg,ph = prior(x[:k],a0,d,penalty)
        tilt_cost, tilt_grad = tilt_prior(*x[-2:])
        val = kl+cost+tilt_cost-(ll@GW).sum()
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
        dk = .5*(g-za)
        dh = link_deriv(h)
        grad = np.r_[pg-A.T@(dh*(se@GW)), tilt_grad-
                     np.array([r*(sign@GW).sum(),((sign*dk)@GW).sum()])]
        jac = np.stack((np.broadcast_to(r/sd,z.shape),-.5*r*z,np.full_like(z,r),dk),axis=-1)
        J = tilt_fisher(z.ravel(),g.ravel(),np.broadcast_to(sd,z.shape).ravel(),
                        jac.reshape(-1,4),lam).reshape(m,len(GH),4,4)
        J = np.einsum("ijkl,j,i->ikl",J,GW,n)
        F = A*dh[:,None]
        # Pull back the positive prior metric for the Fisher step. The
        # exact prior gradient above includes the log-Jacobian.
        J0 = np.array([[r,.5*r*x[-2]],[0.,1.]])
        info = np.diag(np.r_[ph,0.,0.])
        info[k:,k:] = (J0.T*TILT_PREC)@J0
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
    """A single Gaussian or crossing-tilted posterior."""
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
    """First-order dependence of the admission margin, conditional on model."""
    u = np.exp(-.5*link(h))
    grad = np.column_stack((u,-.5*(mu-tau)*u*link_deriv(h)))
    return np.column_stack((grad,np.ones(len(u)),np.zeros(len(u)))) if state.tail else grad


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
        if not site.append(i,p,rhs,cross):
            raise FloatingPointError("invalid location factor")
    except (np.linalg.LinAlgError, FloatingPointError):
        state.inference_exception_count += 1
        state.needs_rebuild = True
        return 0.
    state.x,state.C = x,C
    if not state.tail:
        state.episode = block
    return 1.


def _scale_loadings(V):
    """Return the h loading and residual rows of the (mu, b) factor.

    Use Cholesky in pivot order (h, mu, b) for full-rank batches. Singular
    supports are rotated in factor space, without subtracting variances.
    """
    n = len(V)
    if V.shape[1]==2 and not V[:,0,1].any():
        zero = np.zeros(n)
        return np.sqrt(V[:,1,1]),zero,zero,np.sqrt(V[:,0,0:1]),zero[:,None]
    order = [1,0] if V.shape[1]==2 else [1,0,2]
    C = V[:,order][:,:,order]
    try:
        R = np.linalg.cholesky(C)
        if np.any(R.diagonal(axis1=1,axis2=2)**2 <=
                  4*np.finfo(float).eps*C.diagonal(axis1=1,axis2=2)):
            raise np.linalg.LinAlgError
        sh = R[:,0,0]
        lmu,rmu = R[:,1,0],R[:,1,1:]
        if len(order)==2:
            return sh,lmu,np.zeros(n),rmu,np.zeros_like(rmu)
        return sh,lmu,R[:,2,0],rmu,R[:,2,1:]
    except np.linalg.LinAlgError:
        R = psd_root(C)[0]
        sh = np.linalg.norm(R[:,0],axis=1)
        axis = R[:,0]/np.where(sh>0.,sh,1.)[:,None]
        coeff = R[:,1:]@axis[:,:,None]
        rest = R[:,1:]-coeff*axis[:,None,:]
        eps = np.finfo(float).eps
        rest[np.linalg.norm(rest,axis=2)<=8*eps*np.abs(coeff[:,:,0])] = 0.
        lmu,rmu = coeff[:,0,0],rest[:,0]
        if len(order)==2:
            return sh,lmu,np.zeros(n),rmu,np.zeros_like(rmu)
        return sh,lmu,coeff[:,1,0],rmu,rest[:,1]


def _standardize(gap, sd):
    return np.divide(gap,sd,where=sd>0.,out=np.where(gap>=0.,np.inf,-np.inf))


def _singular_tails(mu,h,b,sh,lmu,lb,tau,za,return_intervals=False):
    """Exact normal masses between roots on a one-dimensional support.

    Squaring the crossing gives P(t)+exp(h+sh*t) Q(t)=0 with quadratic
    polynomials. After three derivatives the remaining roots are polynomial.
    Rolle subdivision isolates the original crossings. Extra roots introduced
    by squaring only split a constant-sign interval into two intervals.
    """
    def square(x,y):
        return np.array([x*x, 2*x*y, y*y])
    def value(p,t):
        return p[0]+t*(p[1]+t*p[2])
    def derivative(p):
        return np.array([p[1], 2*p[2], 0.])
    a,c = square(mu-tau,lmu),square(b-za,lb)
    p,q = a-1.e-6*c,1.e-4*a-c
    extent = 48.
    def roots(p,q):
        if not p.any():
            return sorted([r.real for r in np.roots(q[::-1])
                           if r.imag==0. and abs(r.real)<extent])
        def f(t):
            z = h+sh*t
            return np.exp(min(-z,0.))*value(p,t)+np.exp(min(z,0.))*value(q,t)
        edges = [-extent,*roots(derivative(p),derivative(q)+sh*q),extent]
        return [brentq(f,x,y,xtol=1.e-14) for x,y in zip(edges,edges[1:])
                if np.sign(f(x))*np.sign(f(y))<0.]
    # A simultaneous zero of both affine terms is a double root of
    # the squared equation even when the unsquared margin changes sign.
    cuts = roots(p,q)
    if lmu:
        cuts.append((tau-mu)/lmu)
    if lb:
        cuts.append((za-b)/lb)
    edges = [-np.inf,*sorted(set(cuts)),np.inf]
    logs = [-np.inf,-np.inf]
    intervals = []
    for x,y in zip(edges,edges[1:]):
        if x==y:
            continue
        t = y-1. if x==-np.inf else x+1. if y==np.inf else .5*(x+y)
        if not np.isfinite(t):
            t = 0.
        side = int((mu+lmu*t-tau)*np.exp(-.5*link(h+sh*t))+b+lb*t>za)
        left,right = (-y,-x) if x>0 else (x,y)
        large,small = log_ndtr(right),log_ndtr(left)
        if large>small:
            mass = large+np.log(-np.expm1(small-large))
            logs[side] = np.logaddexp(logs[side],mass)
            intervals.append((x,y,not side,mass))
    return intervals if return_intervals else logs


def _admission_tails(q,w):
    log_w = np.log(w)
    lp = logsumexp(log_w+log_ndtr(q),axis=1)
    ln = logsumexp(log_w+log_ndtr(-q),axis=1)
    norm = np.logaddexp(lp,ln)
    return lp-norm,ln-norm


def _quadrature_tails(q,w,cdf=None):
    """Sum both tails independently. Keep remote masses in log space."""
    p = (ndtr(q) if cdf is None else cdf)@w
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


@lru_cache(None)
def _legendre(n):
    return roots_legendre(n)


def _refine_panels(evaluate, ids):
    """Batched one-dimensional subdivision, with normal tail mass retained."""
    count = len(ids)
    p = np.zeros(count)
    error = np.full(count,2*ndtr(-10.))
    rows = np.repeat(np.arange(count),4)
    left = np.tile([-10.,-3.,0.,3.],count)
    half = np.full(len(rows),.5)*(np.tile([7.,3.,3.,7.],count))
    def panel(k):
        x,w = _legendre(k)
        t = mid[:,None]+half[:,None]*x
        y = ndtr(evaluate(ids[rows],t))
        return half*((y*np.exp(-.5*(t*t+LOG2PI)))@w),y
    for depth in range(43):
        mid = left+half
        val,y = panel(20)
        err = abs(val-panel(10)[0])
        # A near-step can lie between the last quadrature node and an
        # endpoint. Subdivide there even if both rules missed its mass.
        end = ndtr(evaluate(ids[rows],np.column_stack((left,left+2*half))))
        jump = np.max(abs(end-y[:,[0,-1]]),axis=1)
        split = (err>1.e-13)|((jump>.02)&(half>2.e-13))
        if depth==42:
            err[split] += 2*half[split]
            split[:] = False
        keep = ~split
        p += np.bincount(rows[keep],weights=val[keep],minlength=count)
        error += np.bincount(rows[keep],weights=err[keep],minlength=count)
        if not split.any():
            break
        left = np.concatenate((left[split],mid[split]))
        half = np.tile(.5*half[split],2)
        rows = np.tile(rows[split],2)
    return p,error


def _admission(mu,h,V,theta,tau,za,lam=1.,diagnostics=None):
    """Endpoint log probabilities. Classification conditions only on h."""
    if lam not in (0.,1.):
        raise ValueError("Admission is integrated separately at each endpoint")
    mu,h = np.asarray(mu,float),np.asarray(h,float)
    if not lam:
        V = V[:,:2,:2]
    b = np.broadcast_to(0. if V.shape[1]==2 else theta[0],mu.shape)
    sh,lmu,lb,rmu,rb = _scale_loadings(V)
    def evaluate(ids,t):
        z = h[ids,None]+sh[ids,None]*t
        e = np.exp(np.minimum(z,700.))
        u = np.sqrt((1.+1.e-4*e)/(1.e-6+e))
        d = (mu[ids,None]-tau+lmu[ids,None]*t)*u+b[ids,None]+lb[ids,None]*t
        sd = abs(rmu[ids,0,None]*u+rb[ids,0,None])
        for j in range(1,rmu.shape[1]):
            sd = np.hypot(sd,rmu[ids,j,None]*u+rb[ids,j,None])
        return _standardize(za-d,sd)

    boundary = 1.-getattr(diagnostics,"beta",.25)
    lp,ln = np.empty((2,len(mu)))
    error = np.zeros(len(mu))
    fixed = sh==0.
    if fixed.any():
        u = np.exp(-.5*link(h[fixed]))
        gap = za-b[fixed]-(mu[fixed]-tau)*u
        sd = np.linalg.norm(u[:,None]*rmu[fixed]+rb[fixed],axis=1)
        # Match the atom projection when the two PSD loadings cancel.
        scale = u*np.sqrt(np.maximum(V[fixed,0,0],0.))
        if V.shape[1]>2:
            scale += np.sqrt(np.maximum(V[fixed,2,2],0.))
        sd[sd<=32.*np.finfo(float).eps*scale] = 0.
        q = _standardize(gap,sd)
        lp[fixed],ln[fixed] = log_ndtr(q),log_ndtr(-q)
    singular = ~fixed&~rmu.any(1)&~rb.any(1)
    for i in np.flatnonzero(singular):
        lp[i],ln[i] = _singular_tails(mu[i],h[i],b[i],sh[i],lmu[i],lb[i],tau,za)
        error[i] = 5.e-14
    ids = np.flatnonzero(~fixed&~singular)
    if len(ids):
        x,w = _hermite(24)
        q = evaluate(ids,x)
        cdf = ndtr(q)
        lp[ids],ln[ids] = _quadrature_tails(q,w,cdf)
        prob = np.exp(lp[ids])
        dx,dw = _hermite(12)
        err = abs(prob-ndtr(evaluate(ids,dx))@dw)
        refine = (err>5.e-10)|(abs(prob-boundary)<.002)
        # Also separate very steep transitions with nearly equal GH estimates.
        refine |= np.max(abs(np.diff(cdf,axis=1)),axis=1)>.45
        error[ids] = err+2.e-14
        ii = ids[refine]
        if len(ii):
            p,uncertainty = _refine_panels(evaluate,ii)
            interior = (p>1.e-14)&(p<1.-1.e-14)
            lp[ii[interior]] = np.log(p[interior])
            ln[ii[interior]] = np.log1p(-p[interior])
            error[ii] = uncertainty+3.e-14
    for i in np.flatnonzero(~fixed&(abs(np.exp(lp)-boundary)<=error)):
        low,high = _interval_admission(mu[i],h[i],b[i],sh[i],lmu[i],lb[i],
                                      rmu[i],rb[i],tau,za,boundary)
        if diagnostics is not None:
            diagnostics.admission_interval_count = getattr(diagnostics,"admission_interval_count",0)+1
            if low<boundary<=high:
                diagnostics.admission_unresolved_count += 1
        estimate = np.clip(np.exp(lp[i]),low,high)
        with np.errstate(divide="ignore"):
            lp[i],ln[i] = np.log(estimate),np.log1p(-estimate)
    return lp,ln


def _event_logs(mu,h,V,theta,tau,za,lam):
    """Integrate both predictive bit masses, without subtracting a small tail.

    Given h and kappa, g is Gaussian because it is affine in (mu,b). For
    G, only h is random after that analytic marginalization.
    """
    if lam==0. or V.shape[1]==2:
        sh,lmu,_,rmu,_ = _scale_loadings(V[:,:2,:2])
        x,w = _hermite(32)
        var = np.exp(link(h[:,None]+sh[:,None]*x))+dot_rows(rmu,rmu)[:,None]
        q = (mu[:,None]-tau+lmu[:,None]*x)/np.sqrt(var)
    else:
        root = psd_root(V)[0]
        def remove(R,j):
            sd = np.linalg.norm(R[:,j],axis=1)
            e = R[:,j]/np.where(sd>0.,sd,1.)[:,None]
            load = np.einsum('nij,nj->ni',R,e)
            return load,R-load[:,:,None]*e[:,None,:]
        ah,R = remove(root,1)
        ak,R = remove(R,3)
        x,weight = _hermite(16)
        t,u = np.repeat(x,len(x)),np.tile(x,len(x))
        w = np.outer(weight,weight).ravel()
        b,k = theta
        mh = h[:,None]+ah[:,1,None]*t
        s = np.exp(.5*(k+ah[:,3,None]*t+ak[:,3,None]*u))
        d = np.exp(-.5*link(mh))
        m = mu[:,None]-tau+ah[:,0,None]*t+ak[:,0,None]*u
        mb = b+ah[:,2,None]*t+ak[:,2,None]*u
        mg = za+s*(m*d-za+mb)
        r = R[:,0,None,:]*d[:,:,None]+R[:,2,None,:]
        q = mg/np.sqrt(1+s*s*np.einsum("nij,nij->ni",r,r))
    event,safe = _quadrature_tails(q,w)
    return np.column_stack((safe,event))


def _event(mu,h,V,theta,tau,za,lam):
    return np.exp(_event_logs(mu,h,V,theta,tau,za,lam)[:,1])


def chance_log_and_event_probability(mu,h,V,theta,tau,za,lam=None):
    if lam is None:
        lam = float(V.shape[1]>2)
    return (*_admission(mu,h,V,theta,tau,za,lam),_event(mu,h,V,theta,tau,za,lam))


def chance_and_event_probability(mu,h,V,theta,tau,za,lam=None):
    log_pi,_,event = chance_log_and_event_probability(mu,h,V,theta,tau,za,lam)
    return np.exp(log_pi),event


@lru_cache(None)
def _score_nodes():
    return ndtri(qmc.Sobol(4,scramble=True,seed=20260601).random_base2(7))


def predictive_cdf(state,local,grid,tau,za,logs=None):
    """CDF diagnostic. Integrate G analytically given h. For T, stratify
    the whole joint law, calibrating each truncated side to the bit forecast.
    """
    mu,h,V = local[:3]
    t = grid[0]
    if not state.tail:
        sh = np.sqrt(max(0.,V[0,1,1]))
        shift = V[0,0,1]/sh if sh>0 else 0.
        var = max(0.,V[0,0,0]-shift**2)
        scale = np.sqrt(var+np.exp(link(h[0]+sh*GH)))
        return GW@ndtr((t-mu[0]-shift*GH[:,None])/scale[:,None])
    if logs is None:
        logs = _event_logs(mu,h,V,state.theta,tau,za,1.)[0]
    draws = _score_nodes()@psd_root(V[0])[0]+np.array([mu[0],h[0],*state.theta])
    loc,scale,b,k = draws.T
    sd = np.exp(.5*link(scale))
    z = (loc-tau)/sd
    g = crossing_g(z,b,k,za)
    result = np.empty(len(t))
    for sign,mask in ((-1,t<=tau),(1,t>tau)):
        if not mask.any():
            continue
        lp = log_ndtr(sign*g)
        weights = np.exp(lp-np.logaddexp.reduce(lp)+logs[int(sign>0)])
        tail = log_ndtr(sign*(loc[:,None]-t[mask])/sd[:,None])
        mass = weights@np.exp(np.minimum(0.,tail-log_ndtr(sign*z)[:,None]))
        result[mask] = mass if sign<0 else 1.-mass
    return np.clip(result,0.,1.)


class ExpertWeights:
    """Sequential likelihood aggregation over two live laws on one history."""
    def __init__(self, gaussian_only=False):
        self.log_weights = np.array([0.,-np.inf]) if gaussian_only else np.full(2,-np.log(2.))
        self.losses = np.zeros(3)
        self.history = [float(np.exp(self.log_weights[1]))]

    def observe(self,log_forecasts,bit):
        logp = np.asarray(log_forecasts)[:,int(bit)]
        joint = self.log_weights+logp
        z = np.logaddexp(*joint)
        if np.isneginf(z):
            # A simultaneous zero forecast carries no relative evidence.
            z = np.log(np.nextafter(0.,1.))
            logp = np.maximum(logp,z)
        else:
            self.log_weights = joint-z
        self.losses[:2] -= logp
        self.losses[2] -= z
        self.history.append(float(np.exp(self.log_weights[1])))
        return z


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
        self.lambda_t = 0.
        self.timings = dict(kernel_opt=0.,var_fit=0.,tail_fit=0.)
        self._prepared = None
        self.null_var = self.deployed_loss_sum = 0.
        self.unqualified_interior_count = self.selected_fit_nonconverged_count = 0
        self.fixed_fallback_count = self.linear_out_of_support_count = 0
        self.admission_interval_count = self.admission_unresolved_count = 0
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
        self._prepared = None
        t = perf_counter()
        params,level,ids,info = fit_kernel(X,n,y,sse,start,self.level,first or restart,
                                          c=self.c,deterministic=self.deterministic)
        self.timings['kernel_opt'] += perf_counter()-t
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
            t = perf_counter()
            scales = variance_fit(Z,self.init,B,res,n,y,sse,level,self.a0,self.penalty,
                                  old,self.length,self.hetero,proj_Z=self.proj_Z,phases=phases,
                                  previous_null=None if cold else self.gauss_states[0])
            self.timings['var_fit'] += perf_counter()-t
            self.field = scales[-1].field
            if self.field is not None:
                self.length = self.field.ell/np.median(pdist(self.init))
            self.F = np.pad(scales[-1].A,((0,61),(0,0)))
            self.gauss_states = [State(sc,self.B,self.d,n,y,sse,None,self) for sc in scales]
            self.active_var = int(self.hetero and (locked or self.steps>=12) and self.D>0)
            self.all_states = list(self.gauss_states)
            self.lambda_history.append(self.lambda_t)
            if self.use_tail_gp:
                if events is None:
                    events = [np.sum(np.asarray(row)>self.tau) for row in draws]
                args = (scales[self.active_var],self.B,self.d,n,y,sse,np.asarray(events),self)
                t = perf_counter()
                self.tilt_state = State(*args,lam=1.)
                self.timings['tail_fit'] += perf_counter()-t
                self.all_states.append(self.tilt_state)
                phases["shadow"] = self.tilt_state.phase
            self.tail_switch_count += int(self.active_tail!=(self.lambda_t>0))
            self.active_tail = self.lambda_t>0
            self.active_state = self.gauss_states[self.active_var]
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

    def _design(self,U,*,fresh=False):
        if U is None:
            return self.B[:self.m],self.d[:self.m],self.F[:self.m],slice(self.m)
        U = np.atleast_2d(np.asarray(U,float))
        # Raw proposals and polished additions were de-duplicated against
        # the paid lattice before any of the three projections.
        if not fresh:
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
        if not fresh and known.any():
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

    def predict(self,U=None,*,fresh=False):
        if self.deterministic:
            if U is None:
                return self.values[:self.m].copy(),np.zeros(self.m),np.zeros(self.m)
            B,res,_,ids = self._design(U,fresh=fresh)
            W = whiten(self.det_L,B)
            mean = self.offset+self.unit*(B@self.det_coef)
            var = self.unit**2*(res+dot_rows(W,W))
            if ids is not None:
                known = ids>=0
                mean[known],var[known] = self.values[ids[known]],0.
            return mean,var,np.zeros(len(B))
        # Objective acquisition needs the location variance and the
        # response noise, without the scale-parameter covariance block.
        B, d, F, ids = self._design(U, fresh=fresh)
        state = self.active_state
        mu, W, rem = state.site.project(B, d, ids)
        h = (F if state.scale.field else F[:, :1]) @ state.x
        self.link_sat_low_count += int(np.sum(h<=LOW))
        self.link_sat_high_count += int(np.sum(h>=HIGH))
        self.link_prox_count += int(np.sum(((LOW<h)&(h<LOW+.25))|((HIGH-.25<h)&(h<HIGH))))
        return (self.offset+self.unit*mu, self.unit**2*(dot_rows(W,W)+rem),
                self.unit**2*np.exp(link(h)))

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

    def prepare_forecast(self,x,i):
        """Freeze predictions before the simulator consumes its next draw."""
        self.before = self._before(x,i)
        logs = None
        if self.use_tail_gp:
            logs = np.vstack([_event_logs(*self.before[j][:3],self.all_states[j].theta,
                               self.threshold,self.za,self.all_states[j].lam)
                              for j in (self.active_var,-1)])
        forecasts = [predictive_cdf(state,local,self.grid,self.threshold,self.za,
                                    logs[1] if state.tail else None)
                     for state,local in zip(self.all_states,self.before)]
        if hasattr(self,'experts') and logs is None:
            ell = _event_logs(*self.before[self.active_var][:3],None,self.threshold,self.za,0.)[0]
            logs = np.vstack((ell,ell))
        self._prepared = i,forecasts,logs
        return logs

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

        if self._prepared is None or i!=self._prepared[0]:
            self.prepare_forecast(x,i)
        _, forecasts,logs = self._prepared
        self._prepared = None
        loss = [cdf_score(f,obs,self.grid) for f in forecasts]
        deployed = forecasts[self.active_var]
        self.last_increment = loss[0]-loss[len(self.gauss_states)-1]
        self.last_tail_increment = 0.
        if self.use_tail_gp:
            self.last_tail_increment = loss[self.active_var]-loss[-1]
            deployed = np.exp(self.experts.log_weights[0])*deployed+self.lambda_t*forecasts[-1]
        self.last_loss = cdf_score(deployed,obs,self.grid)
        if logs is not None:
            self.experts.observe(logs,y>self.tau)
            self.lambda_t = self.experts.history[-1]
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
            try:
                L = chol_add(self.det_L,b/np.sqrt(d))
                if (not np.isfinite(coef).all() or not np.isfinite(L).all()
                        or np.any(L.diagonal()<=0.)):
                    raise np.linalg.LinAlgError
                self.det_L,self.det_coef = L,coef
            except np.linalg.LinAlgError:
                self._mode_change = True
                self.inference_exception_count += 1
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
                 tail_mode="aggregate",use_tail_gp=True,proj_U=None,beta_risk=.25):
        super().__init__(basis,use_heteroscedastic,proj_U,allow_deterministic=False)
        self.tau,self.za = tau,ndtri(alpha)
        self.tail_mode,self.use_tail_gp = tail_mode,use_tail_gp
        self.beta = beta_risk
        self.experts = ExpertWeights(gaussian_only=not use_tail_gp)
        self.lambda_t = self.experts.history[-1]

    @property
    def w_T_history(self):
        return self.experts.history

    @property
    def expert_logloss_G(self):
        return float(self.experts.losses[0])

    @property
    def expert_logloss_T(self):
        return float(self.experts.losses[1])

    @property
    def expert_logloss_agg(self):
        return float(self.experts.losses[2])

    @property
    def endpoints(self):
        return [self.active_state,self.tilt_state] if self.use_tail_gp else [self.active_state]

    def _laws(self,U,*,fresh=False):
        design = self._design(U,fresh=fresh)
        return [state.local(design) for state in self.endpoints]

    def _moments(self,U):
        laws = self._laws(U)
        mu,h,V = laws[0][:3]
        if not self.use_tail_gp:
            return mu,h,V[:,0,0],V[:,1,1],np.exp(link(h))
        m,g,C = laws[1][:3]
        a,b = np.exp(self.experts.log_weights)
        return (a*mu+b*m,a*h+b*g,a*V[:,0,0]+b*C[:,0,0]+a*b*(mu-m)**2,
                a*V[:,1,1]+b*C[:,1,1]+a*b*(h-g)**2,
                a*np.exp(link(h))+b*np.exp(link(g)))

    def predict(self,U=None):
        mu,_,v,_,noise = self._moments(U)
        return self.offset+self.unit*mu,self.unit**2*v,self.unit**2*noise

    def predict_log_var(self,U=None):
        _,h,_,v,noise = self._moments(U)
        return np.log(noise)+2*np.log(self.unit),link_deriv(h)**2*v

    def predict_chance(self,U=None,*,fresh=False,physical=True):
        """Return mixed marginals and the two full laws for joint planning.

        Columns 9:11 of aux are the aggregate log tails. Columns 12:24
        and 24:36 describe G and T. The last two columns hold log weights.
        """
        laws = self._laws(U, fresh=fresh)
        n = len(laws[0][0])
        aux = np.zeros((n,38))
        cov = np.zeros((n,2,4,4))
        weights = np.exp(self.experts.log_weights)
        aux[:,36:38] = self.experts.log_weights
        phys = np.zeros(n)
        for j,(state,local) in enumerate(zip(self.endpoints,laws)):
            mu,h,V = local[:3]
            self.link_sat_low_count += int(np.sum(h<=LOW))
            self.link_sat_high_count += int(np.sum(h>=HIGH))
            self.link_prox_count += int(np.sum(((LOW<h)&(h<LOW+.25))|((HIGH-.25<h)&(h<HIGH))))
            cov[:,j,:V.shape[1],:V.shape[1]] = V
            row = aux[:,12+12*j:24+12*j]
            row[:,0],row[:,1] = mu,h
            row[:,2:9] = *state.theta,state.lam,self.threshold,self.za,self.offset,self.unit
            row[:,9],row[:,10] = _admission(mu,h,V,state.theta,self.threshold,self.za,state.lam,self)
            row[:,11] = self.tau
            if not physical:
                continue
            sd = np.exp(.5*link(h))
            if state.tail:
                z = (mu-self.threshold)/sd
                g = crossing_g(z,*state.theta,self.za)
                shift = ndtr(g)*mills(z)-ndtr(-g)*mills(-z)
                phys += weights[j]*sd**2*np.maximum(1.-z*shift-shift**2,1.e-14)
                phys += weights.prod()*(mu+sd*shift-laws[0][0])**2
            else:
                phys += weights[j]*sd**2
        if not self.use_tail_gp:
            aux[:,24:36],cov[:,1] = aux[:,12:24],cov[:,0]
        aux[:,:12] = aux[:,12:24]
        aux[:,:4] = weights[0]*aux[:,12:16]+weights[1]*aux[:,24:28]
        aux[:,4] = weights[1]
        aux[:,9:11] = np.logaddexp(aux[:,21:23]+aux[:,36,None],
                                   aux[:,33:35]+aux[:,37,None])
        lp,ln = aux[:,9:11].T
        lower = ndtri_exp(np.minimum(lp,ln))
        answer = np.exp(lp),np.where(lp<=ln,lower,-lower),cov,aux
        return (*answer, np.log(phys)+2*np.log(self.unit)) if physical else answer

    def event_probability(self,U=None):
        return sum(w*_event(*law[:3],state.theta,self.threshold,self.za,state.lam)
                   for w,law,state in zip(np.exp(self.experts.log_weights),self._laws(U),self.endpoints))

    def correlation(self,ids,state=None):
        state = self.active_state if state is None else state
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

    def pair_failure(self,ids,pi=None,aux=None):
        """Mix endpoint joint failures under a single shared latent index.

        The empirical guard may rescale admissions. Apply it within each
        endpoint by the same thinning of successful (or failed) outcomes.
        """
        from .allocation_v7_2 import bvnorm_cdf
        ids = np.asarray(ids,int)
        if aux is None:
            aux = self.predict_chance()[3]
        aux = aux[ids]
        raw = np.exp(aux[:,9])
        target = raw if pi is None else np.asarray(pi)[ids]
        failure = np.zeros((len(ids),len(ids)))
        for j,state in enumerate(self.endpoints):
            lp,ln = aux[:,21+12*j:23+12*j].T
            t = ndtri_exp(np.minimum(lp,ln))
            z = np.where(lp<=ln,-t,t)
            if np.any(target!=raw):
                p = np.exp(lp)
                ratio = np.divide(target,raw,out=np.ones_like(raw),where=raw>0.)
                adjust = np.divide(1.-target,1.-raw,out=np.ones_like(raw),where=raw<1.)
                clipped = np.where(target<raw,p*ratio,1.-np.exp(ln)*adjust)
                z = np.where(target!=raw,-ndtri(np.clip(clipped,0.,1.)),z)
            corr = self.correlation(ids,state)
            failure += np.exp(self.experts.log_weights[j])*bvnorm_cdf(z[:,None],z[None,:],corr)
        np.fill_diagonal(failure,1.-target)
        return failure


@dataclass
class Scenarios:
    """Physical objectives divided by ref, constraint in fitted response units."""
    weights: np.ndarray
    tilted: np.ndarray
    f: np.ndarray
    feasible: np.ndarray
    mu: np.ndarray
    sd: np.ndarray
    b: np.ndarray
    kappa: np.ndarray
    log_event: np.ndarray
    log_safe: np.ndarray
    nu2: np.ndarray


@lru_cache(8)
def _scenario_nodes(size,width):
    """Nested antithetic Gaussian net, with an origin for odd sizes."""
    pairs = size//2
    nodes = np.zeros((size,width))
    if pairs:
        u = qmc.Sobol(width,scramble=True,seed=20260601).random_base2((pairs-1).bit_length())
        nodes[:2*pairs:2] = ndtri(u[:pairs])
        nodes[1::2] = -nodes[:2*pairs:2]
    return nodes


def _scenario_plan(L,width,wg,wt):
    """Integrate each expert on the same balanced net with its own mass."""
    if min(wg,wt)<=1.e-12:
        return _scenario_nodes(L,width),np.full(L,wt>wg),np.full(L,1./L)
    ng = L//2
    nodes = np.concatenate((_scenario_nodes(ng,width),_scenario_nodes(L-ng,width)))
    tilted = np.arange(L)>=ng
    return nodes,tilted,np.where(tilted,wt/(L-ng),wg/ng)


def coupled_scenarios(models,U_all,ref,n_scenarios=32):
    """Stratify by expert with exact mass and share posterior GP coefficients.

    The latent locations have a joint FITC feature component, independent
    residuals per distinct site, and (T) a regression on the nuisance draw.
    """
    L = int(n_scenarios)
    if L<2:
        raise ValueError("Need at least two scenarios for two endpoints")
    U,inv = np.unique(np.asarray(U_all,float),axis=0,return_inverse=True)
    inv = inv.ravel()
    n = len(U)
    tail = models[2]
    wg,wt = np.exp(tail.experts.log_weights)
    width = sum(m.B.shape[1]+n for m in models)+max(len(s.x) for s in tail.endpoints)
    nodes,tilted,weights = _scenario_plan(L,max(1024,1<<(width-1).bit_length()),wg,wt)
    f = np.empty((L,n,2))
    cursor = 0
    def draw(mean,W,rem,Z):
        r = W.shape[1]
        return mean+Z[:,:r]@W.T+Z[:,r:r+n]*np.sqrt(rem)
    for j,model in enumerate(models[:2]):
        design = model._design(U)
        if model.deterministic:
            B,rem,_,ids = design
            W = whiten(model.det_L,B)
            sample = draw(B@model.det_coef,W,rem,nodes[:L,cursor:])
            physical = model.offset+model.unit*sample
            if ids is not None:
                known = ids>=0
                physical[:,known] = model.values[ids[known]]
            noise = np.zeros(n)
        else:
            m,h,_,_,_,_,W,rem = model.active_state.local(design)
            sample = draw(m,W,rem,nodes[:L,cursor:])
            physical = model.offset+model.unit*sample
            noise = model.unit**2*np.exp(link(h))
        f[:,:,j] = physical/ref[j]
        cursor += W.shape[1]+n
    mu,sd,b,k = np.zeros((4,L,n))
    design = tail._design(U)
    for j,state in enumerate(tail.endpoints):
        rows = tilted if j else ~tilted
        if not rows.any():
            continue
        m,h,_,A,M,_,W,rem = state.local(design)
        Z = nodes[:L,cursor:][rows]
        nuisance = Z[:,W.shape[1]+n:W.shape[1]+n+len(state.x)]@np.linalg.cholesky(state.C).T
        mu[rows] = draw(m,W,rem,Z)
        if j:
            mu[rows] += nuisance@M.T
            b[rows] = state.x[-2]+nuisance[:, -2,None]
            k[rows] = state.x[-1]+nuisance[:, -1,None]
        sd[rows] = np.exp(.5*link(h+nuisance[:,:state.k]@A.T))
    z = (mu-tail.threshold)/sd
    g = crossing_g(z,b,k,tail.za)
    return Scenarios(weights,tilted,f[:,inv],(z+b<=tail.za)[:,inv],
                     mu[:,inv],sd[:,inv],b[:,inv],k[:,inv],
                     log_ndtr(g[:,inv]),log_ndtr(-g[:,inv]),noise[inv]/ref[1]**2)


def _normal_bounds(x):
    """Enclose Phi at a binary64 endpoint. The positive series avoids cancellation."""
    from decimal import Decimal as D, localcontext
    from math import inf, nextafter
    if x < 0:
        a, b = _normal_bounds(-x)
        return max(0., nextafter(1-b, -inf)), min(1., nextafter(1-a, inf))
    if x >= 9:  # Mills bound < 1.2e-19
        return nextafter(1., 0.), 1.
    with localcontext() as c:
        c.prec = 48
        z = D(float(x))
        z2 = z*z
        total = term = z
        # Integral of exp(-t^2/2) from 0 to z, divided by exp(-z^2/2).
        for k in range(1, 240):
            term *= z2/(2*k+1)
            total += term
            if 2*k+1 > 2*z2 and term < D('1e-36'):
                break
        # Remaining geometric tail < 1e-36. At most 240 positive terms
        # at 48 digits give < 1e-42 propagated absolute rounding error.
        v = D('.5') + total*(-z2/2).exp()*D('0.398942280401432677939946059934381868475858631165')
        return (nextafter(float(v-D('1e-32')), -inf),
                min(1., nextafter(float(v+D('1e-32')), inf)))


def _interval_admission(mu, h, b, sh, lmu, lb, rmu, rb, tau, za, boundary=.75,
                        max_panels=4096):
    """Outward enclosures on disjoint intervals of standard normal mass.

    Refine the interval contributing the largest uncertainty. An overlap
    remaining at the work limit is explicitly unresolved by the caller.
    """
    from decimal import Decimal as D, localcontext
    from heapq import heappush, heappop
    from math import nextafter, inf, sqrt

    def down(x):
        return nextafter(x, -inf)

    def up(x):
        return nextafter(x, inf)

    def scale(t):
        # u decreases in h. Decimal exp/sqrt are correctly rounded.
        with localcontext() as c:
            c.prec = 48
            t = max(-150., min(150., t))  # changes u by less than 1e-54
            e = D(float(t)).exp()
            v = ((1+D('1e-4')*e)/(D('1e-6')+e)).sqrt()
            return down(float(v-D('1e-36'))), up(float(v+D('1e-36')))

    def affine(a, slope, x, y):
        if slope < 0:
            x, y = y, x
        return down(a+down(slope*x)), up(a+up(slope*y))

    mu, h, b, sh, lmu, lb, tau, za = map(float, (mu,h,b,sh,lmu,lb,tau,za))
    rows = list(zip(map(float, rmu), map(float, rb)))
    queue = []

    def place(x, y, px, py):
        hx, hy = affine(h, sh, x, y)
        u, v = scale(hy)[0], scale(hx)[1]
        a, c = affine(mu, lmu, x, y)
        a, c = down(a-tau), up(c-tau)
        e, f = affine(b, lb, x, y)
        low = down(za-up(up(max(u*c,v*c))+f))
        high = up(za-down(down(min(u*a,v*a))+e))
        smin = smax = 0.
        for slope, offset in rows:
            if slope == offset == 0.:
                continue
            l, r = affine(offset, slope, u, v)
            least = max(l, -r, 0.)
            most = max(-l, r)
            smin = max(0., down(smin+down(least*least)))
            smax = up(smax+up(most*most))
        if smax == 0.:
            pl, ph = float(low >= 0.), float(high >= 0.)
        else:
            a, c = max(0., down(sqrt(smin))), up(sqrt(smax))
            pl = (0. if low < 0. and not a else
                  _normal_bounds(down(low/(a if low < 0. else c)))[0])
            ph = (1. if high >= 0. and not a else
                  _normal_bounds(up(high/(a if high >= 0. else c)))[1])
        left = max(0., down(pl*down(py[0]-px[1])))
        right = up(ph*up(py[1]-px[0]))
        heappush(queue, (left-right, x, y, px, py, left, right))
        return left, right

    px, py = _normal_bounds(-9.), _normal_bounds(9.)
    lo, hi = place(-9., 9., px, py)
    hi = up(up(hi+px[1])+up(1.-py[0]))
    while lo < boundary <= hi and len(queue) < max_panels:
        _, x, y, px, py, left, right = heappop(queue)
        m = (x+y)/2
        if m in (x,y):
            break
        pm = _normal_bounds(m)
        a, c = place(x,m,px,pm)
        e, f = place(m,y,pm,py)
        lo, hi = down(down(lo-left)+down(a+e)), up(up(hi-right)+up(c+f))
    return max(0.,lo), min(1.,hi)
