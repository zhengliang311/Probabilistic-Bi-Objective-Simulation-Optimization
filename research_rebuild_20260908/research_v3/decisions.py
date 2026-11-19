"""Exact two-objective portfolio selection and local information allocation."""
import numpy as np
from scipy.special import ndtr, ndtri


def hypervolume(points, reference=(1.1,1.1)):
    points = np.asarray(points,dtype=float).reshape(-1,2)
    if not len(points):
        return 0.0
    points = points[np.all(points < reference,axis=1)]
    total, best_y = 0.0,float(reference[1])
    for x,y in points[np.argsort(points[:,0],kind='stable')]:
        if y < best_y:
            total += (reference[0]-x)*(best_y-y)
            best_y = y
    return float(total)


def optimal_portfolio(objectives, eligible, q=3, reference=(1.1,1.1)):
    """Dynamic programming, exact for at most q points in two objectives."""
    if q < 0:
        raise ValueError('Negative capacity')
    f = np.asarray(objectives,dtype=float)
    indices = np.flatnonzero(np.asarray(eligible,dtype=bool) & np.all(f < reference,axis=1))
    indices = indices[np.lexsort((indices,f[indices,1],f[indices,0]))]
    front, best_y = [],np.inf
    for i in indices:
        if f[i,1] < best_y:
            front.append(int(i)); best_y = f[i,1]
    if not front or q==0:
        return [],0.0
    a = f[front]; n=len(a); q=min(q,n)
    dp = np.full((q,n),-np.inf); prev=np.full((q,n),-1,dtype=int)
    dp[0] = (reference[0]-a[:,0])*(reference[1]-a[:,1])
    for k in range(1,q):
        for j in range(k,n):
            values = dp[k-1,:j]+(reference[0]-a[j,0])*(a[:j,1]-a[j,1])
            prev[k,j] = int(np.argmax(values)); dp[k,j]=values[prev[k,j]]
    k,j=np.unravel_index(np.argmax(dp),dp.shape); value=float(dp[k,j]); selected=[]
    while k>=0:
        selected.append(front[j]); j=prev[k,j]; k-=1
    return selected[::-1],value


def local_information_action(H, observed, available, model, alpha=.1, threshold=0.0, mode='decision', ridge=1.0, margin_scale=.05):
    """Frozen full-library local Fisher approximation; no coverage claim.

    All objective values in this mechanism are deterministic and public. Only
    chance-boundary gradients require statistical information. Full dictionary
    columns are retained even when the penalized point estimate is sparse.
    """
    H=np.asarray(H); observed=np.asarray(observed,dtype=int); available=np.asarray(available,dtype=int)
    mu,var=model.predict(H); sd=np.sqrt(var); p=H.shape[1]
    A=ridge*np.eye(p)+(H[observed].T/var[observed])@H[observed]
    B=ridge*np.eye(p)+.5*H[observed].T@H[observed]
    Ai,Bi=np.linalg.inv(A),np.linalg.inv(B)
    if mode=='geometry':
        score=np.einsum('ij,jk,ik->i',H[available],np.linalg.inv(ridge*np.eye(p)+H[observed].T@H[observed]),H[available])
        return int(available[np.argmax(score)]),{'geometry_max':float(max(score))}
    z=float(ndtri(1-alpha)); margin=mu+z*sd-threshold
    den=np.maximum(np.abs(margin),margin_scale)**2
    gmu=H; geta=(z*sd/2)[:,None]*H
    base=np.einsum('ij,jk,ik->i',gmu,Ai,gmu)+np.einsum('ij,jk,ik->i',geta,Bi,geta)
    # Sherman-Morrison updates for each of the two Fisher blocks.
    scores=[]
    for index in available:
        v1=H[index]/sd[index]; v2=H[index]/np.sqrt(2)
        w1=Ai@v1; w2=Bi@v2
        reduced=base-(gmu@w1)**2/(1+v1@w1)-(geta@w2)**2/(1+v2@w2)
        scores.append(float(np.max(np.maximum(reduced,0)/den)))
    best=int(np.argmin(scores))
    return int(available[best]),{'worst_scaled_width':scores[best], 'criterion':'local_full_dictionary_fisher'}
