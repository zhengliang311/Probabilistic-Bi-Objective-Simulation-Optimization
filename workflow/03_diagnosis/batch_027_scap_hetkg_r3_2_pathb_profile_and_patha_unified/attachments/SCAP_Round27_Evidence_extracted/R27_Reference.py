"""Instrument only the previously scored R25 Linux RZDT2 c64 and label64. Never reprice or change a choice."""
import sys,os,json
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
root=Path(os.getenv('SCAP_ROOT','R27')).resolve()
db=root/'workflow/03_diagnosis'
att=next(db.glob('batch_025*/attachments/SCAP_Round25_Evidence_extracted'))
sys.path.insert(0,str(att))
sys.path.insert(0,str(next(db.glob('batch_025*/exp_dp_r2_refinement'))))
import run_dp4c_64anti as R
import alternatives25 as alt
from run_dp4c_64anti import C,np
def one(task):
    arm,s=task
    assert arm in ('c64','label64') and 100<=s<=104
    saved=json.loads((att/'rows25'/f'{arm}_1_Full_{s}.json').read_bytes())
    opts=R.configure_64(R.ARM) if arm=='c64' else alt.build(arm)
    ns=opts['Policy'].choose.__globals__
    cls=ns['Plan']
    compare,init,kg=cls.compare,cls.__init__,cls.kg
    c=Counter()
    menu=[]
    def constructor(self,*args,**kw):
        self.prior=args[8].copy()
        init(self,*args,**kw)
    def cost(self,seq,z,base):
        menu.append((seq[0],len(seq)))
        return kg(self,seq,z,base)
    def observe(self,plan,rng,base,X,H):
        menu.clear()
        ans=compare(self,plan,rng,base,X,H)
        choice,scores,flip=ans
        assert len(menu)==len(scores)
        m=self.m
        paid=bool(self.paid[choice[0]%m])
        active=present=False
        for h,k in menu:
            j=h%m
            if self.paid[j]:continue
            c['fresh']+=1
            J=self.paid.copy()
            J[j]=True
            acc=ns['solve'](self.f[J],self.prior[J]).value-base
            assert acc>=-1e-12
            if acc>1e-12:
                c['positive']+=1
                present=True
                if k==2:
                    c['positive_k2']+=1
                    active=True
        c['states']+=1
        c['fallback']+=int(max(scores)<1e-12)
        c['paid']+=int(paid)
        c['any_positive']+=int(present)
        c['positive_k2_menus']+=int(active)
        c['positive_k2_paid']+=int(active and paid)
        return ans
    cls.__init__,cls.compare,cls.kg=constructor,observe,cost
    config=C.configure
    C.configure=lambda *args,**kwargs:opts
    try:r=C.run((saved['arm'],1,'Full',s))
    finally:C.configure=config
    for k in ('hv_disp','arch','u_cov','cvr','charge','omission','discovered'):assert abs(r[k]-saved[k])<1e-12,(arm,s,k)
    for k in ('unique','blocks','splits','dual','size','kg_flips','repeat_calls'):assert r[k]==saved[k]
    assert c['states']==saved['audit']['decisions'] and c['fallback']==saved['audit']['fallback']
    return arm,s,c
if __name__=='__main__':
    out={k:{} for k in ('c64','label64')}
    with ProcessPoolExecutor(max_workers=5) as pool:
        for arm,s,c in pool.map(one,[(k,s) for k in out for s in range(100,105)]):out[arm][s]=dict(c)
    for k,t in out.items():
        total=Counter()
        for v in t.values():total.update(v)
        t['total']=dict(total)
        print(k,total)
    Path('R27_Reference.json').write_text(json.dumps(out,indent=2)+'\n')
