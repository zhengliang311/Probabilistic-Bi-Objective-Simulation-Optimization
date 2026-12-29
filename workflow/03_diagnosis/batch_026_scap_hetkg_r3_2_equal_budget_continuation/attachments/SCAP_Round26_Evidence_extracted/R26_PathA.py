"""Research-only source specialization for fixed-state checks. No policy trajectories."""
from R26_Part2 import P,np,Path
import inspect
def sources():
    src=P.sources_contq()
    a=src[P.acq]
    def swap(old,new):
        nonlocal a
        assert a.count(old)==1
        a=a.replace(old,new)
    swap('    return info, sol.value, label','''    own = selected[:, None, None] & (claims == top) & (top > 0)
    slope = 4*np.einsum("ijk,jk->i", own, area/np.maximum(1, own.sum(0)))
    return info, slope, label, prize.max(initial=0.)''')
    swap('info, self.base, self.label =','info, self.slope, self.label, self.prize =')
    swap('def kg(self, actions, normals, incumbent):','def kg(self, actions, normals):')
    swap('p[:, opened]) - incumbent','p[:, opened]) - (p-.75) @ self.slope')
    a=a[:a.index("    def continuation(")]+'''    def depth(self, i, H):
        k = np.arange(1, H//2+1)[:, None]
        M, L = self.M[i,i], self.L[i,i]
        s = M/(1+2*k*M/self.noise[i]) + self.t[i]**2*L/(1+k*L/2)
        z = ndtri(np.arange(1,64)/64)
        u = ndtr((np.sqrt((self.K_plan[i,i]-s).clip(0))*z-self.g[i])/np.sqrt(s))
        area = np.prod((1-self.f[i]).clip(0))
        lower = (self.prize-4*area*(1-u)).clip(0).sum(1)/k[:,0]
        return 1+int(lower.argmax()) if lower.max() > 0 else H//2
    def compare(self, plan, rng, X, H):
        m, i = self.m, self.label
        menu = {(plan[0],1)}
        for offset, gains in self.nominees:
            for paid in (False, True):
                ids = np.flatnonzero(self.paid == paid)
                if len(ids):
                    menu.add((int(min(ids, key=lambda j: (-gains[j],tuple(X[j]))))+offset,1))
        if H>=2 and i is not None:
            menu.update(((m+i,1),(m+i,self.depth(i,H))))
        z = rng.standard_normal((32, m))
        normals = np.vstack((z,-z))
        scores = {}
        for h,k in sorted(menu,key=lambda v:(v[0]!=plan[0],tuple(X[v[0]%m]),v[0]//m,v[1])):
            completion = plan if (h,k)==(plan[0],1) else self.complete(H,[h]*k)
            scores[h,k] = float(self.kg(completion,normals).mean())
        top = max(scores.values())
        best = next(h for (h,k),v in scores.items() if v >= top-1e-12)
        return best, list(scores.values())
''' + a[a.index('\ndef objective_kg'):]
    a=a[:a.index('            short, gains, _ = opt.compare')]+'''            h, gains = opt.compare(plan,self.cont,X,H)
            diag.update(kg=gains, kg_flip=h != plan[0])
''' +a[a.index('            plan = [h]'):]
    # Drop redundant scope and return expressions. No helper arithmetic outside the measured core.
    swap("def revelation(f, p, paid, scope, X):","def revelation(f, p, paid, X):")
    swap("revelation(f, p, paid, np.ones_like(paid), X)","revelation(f, p, paid, X)")
    swap("    valid = cover & scope[:, None, None]\n","")
    swap("np.where(valid, r, 0.)","np.where(cover, r, 0.)")
    swap("won = valid &","won = cover &")
    swap("        top = max(scores.values())\n        best = next(h for (h,k),v in scores.items() if v >= top-1e-12)","        best = next(h for (h,k),v in scores.items() if v >= max(scores.values())-1e-12)")
    swap("    label = None\n    if prize.max(initial=0.) > 1e-12:\n        label = int(ids[min(range(len(u)), key=lambda j: (-prize[j], tuple(X[ids[j]])))])","    order = lambda j: (-prize[j],tuple(X[ids[j]]))\n    label = int(ids[min(range(len(u)),key=order)]) if prize.max(initial=0.) > 1e-12 else None")
    src[P.acq]=a
    return src
def config(arm,unsplit=False):
    # Reuse the pinned loader, substituting the above solver source only during compilation.
    old=P.sources_contq
    proposed=sources()
    P.sources_contq=lambda:proposed
    try:return P.configure(P.ARM,unsplit)
    finally:P.sources_contq=old
def check():
    loc,sha=P.manifest(sources())
    P.C.configure=config
    inv=P.C.invariance(P.ARM)
    assert inv['passed']
    return dict(loc=loc,total=sum(loc.values()),sha=sha,invariance=inv)
if __name__=='__main__':print(check())
