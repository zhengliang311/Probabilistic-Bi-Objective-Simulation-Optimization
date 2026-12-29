from pathlib import Path
from run_dp4c_64anti import C,acq,runner,variance_event, np,sources_64
import inspect,hashlib
def source(arm):
    src=sources_64()
    a=src[acq]
    def edit(old,new):
        nonlocal a
        assert a.count(old)==1,old
        a=a.replace(old,new)
    if arm in ('alt','streams','funded','bridge'):
        if arm=='alt':
            edit('kg_compare_interval=1','kg_compare_interval=2')
            src[runner]=src[runner].replace('kg_compare_interval=1','kg_compare_interval=2')
        if arm=='streams':
            edit('self.zero, self.fixed, self.obj = zero_rep, fixed_stage, obj_only_kg','self.zero, self.fixed, self.obj = zero_rep, fixed_stage, obj_only_kg\n        self.discovery, self.kg = rng.spawn(2)')
            edit('tangent, rng, prob_f,','tangent, self.discovery, prob_f,')
            edit('opt.compare(plan, rng,','opt.compare(plan, self.kg,')
        if arm in ('funded','bridge'):
            old=next(x for x in a.splitlines() if 'scores = {h:' in x)
            if arm=='funded':
                edit(old,old.replace('min(2, max(1, H//(1+h//m)))','max(1, plan.count(h))'))
            else:
                edit(old,old+"""
        h, k = plan[0], plan.count(plan[0])
        if scores[h] <= 0 and k > 2:
            scores[h] = self.kg([h]*k, normals, incumbent).mean()/(k*(1+h//m))""")
    elif arm in ('h32','label32','label64','upside64'):
        if arm.endswith('32'):
            edit('standard_normal((32, m))','standard_normal((16, m))')
        if arm.startswith(('label','upside')):
            edit('return info, sol.value',"""u = p[paid]
    win = inside(f[paid], np.maximum(u, np.eye(len(u))))
    prize = np.where(selected[paid], 0., u*(win-sol.value))
    return info, sol.value, np.flatnonzero(paid)[prize.argmax()] if prize.max(initial=0.) > 1e-12 else None""")
            edit('info, self.base = revelation','info, self.base, self.label = revelation')
            edit('menu = {plan[0]}',"""menu = {plan[0]}
        if H >= 2 and self.label is not None:
            menu.add(int(m+self.label))""")
            edit('    """Site-space Gaussian statistics. Actions i and m+i are singletons and pairs."""\n','')
            edit('    """One label per distinct site, as in proposals. All rectangles end at (1,1)."""\n','')
        if arm.startswith('upside'):
            edit('u*(win-sol.value)', 'win-sol.value')
            edit('np.maximum(u, np.eye(len(u))))','np.maximum(u, np.eye(len(u)))) if len(u) else u')
            edit("""        if H >= 2 and self.label is not None:
            menu.add(int(m+self.label))
""","")
            edit('        best = plan[0] if max(scores.values())',"""        if H >= 2 and self.label is not None:
            h, k = int(m+self.label), H//2
            scores[h] = max(scores.get(h, -np.inf), self.kg([h]*k, normals, incumbent).mean()/(2*k))
        best = plan[0] if max(scores.values())""")
            edit('            current = opt.base\n','')
            edit('opt.compare(plan, rng, current, X, H)','opt.compare(plan, rng, opt.base, X, H)')
    else:
        raise ValueError(arm)
    src[acq]=a
    # Remove two comment-only lines to keep each experimental core within the limit.
    src[runner]=src[runner].replace('# Frozen modules use absolute imports from the experiment root.\n','')
    src[variance_event]=src[variance_event].replace('            # Same fitted channels, clean local totals indexed in the full archive.\n','')
    return src

def build(arm,unsplit=False,record=None):
    src=source(arm)
    scopes={}
    for mod,s in src.items():
        scope=scopes[mod]=vars(mod).copy()
        exec(compile(s,mod.__file__,'exec'),scope)
    r,v,aq=scopes[runner],scopes[variance_event],scopes[acq]
    if unsplit:v['Variance']._screen=lambda *args:None
    if record is not None:
        fun=aq['Plan'].compare
        def log(self,*args):
            act,scores,flip=fun(self,*args)
            record['decisions']+=1
            record['fallback']+=int(max(scores)<1e-12)
            return act,scores,flip
        aq['Plan'].compare=log
    r.update(Policy=aq['Policy'],Event=v['Event'],Variance=v['Variance'])
    return r

def core(arm):
    files={x.name:x.read_bytes() for x in C.CORE.glob('*.py') if not x.name.startswith('test')}
    files.update({Path(m.__file__).name:s.encode() for m,s in source(arm).items()})
    return files
def manifest(arm):
    files=core(arm)
    return sum(len(s.splitlines()) for s in files.values()),hashlib.sha256(''.join(f's_hetmoo_scap/{n}:{hashlib.sha256(files[n]).hexdigest()}\n' for n in sorted(files)).encode()).hexdigest()
def experiment(t):
    stats={'decisions':0,'fallback':0}
    C.configure=lambda a,unsplit=False:build(a,unsplit,stats)
    loc,sha=manifest(t[0])
    assert loc<=1100
    return dict(C.run(t),audit=stats,loc=loc,sha=sha)
