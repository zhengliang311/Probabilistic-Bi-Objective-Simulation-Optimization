"""Recover the unique rational CVR profile compatible with the displayed mean and SD."""
import csv,json,sys
from fractions import Fraction
from pathlib import Path
from statistics import stdev
h=Path(sys.argv[1])/'workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/hpc_summary'
with (h/'v7_1_ident_summary.csv').open() as f:
    d=next(z for z in csv.DictReader(f) if z['problem']=='Homo-Null-20' and z['method']=='FH-HetKG')
assert d['budget']=='500' and int(d['n_seeds'])==5
# Cap 48 from allocation_v7_1._shortlist. Allow far wider reporting precision than .8g.
S=float(d['cvr_mean'])*5
err=1e-6
assert 3/48>S+5*err
pool=sorted({Fraction(k,n) for n in range(1,49) for k in range(0,n+1) if k/n<=S+5*err})
a=[]
for i,x in enumerate(pool):
    for y in pool[i:]:
        rows=[0,0,0,float(x),float(y)]
        if abs(sum(rows)-S)<=5*err and abs(stdev(rows)-float(d['cvr_std']))<=err:
            a.append((x,y))
assert a==[(0,Fraction(1,20))]
print(json.dumps(dict(cvr_profile=['0','0','0']+[str(q) for q in a[0]],exact_mean=str(sum(a[0])/5),
                      binary64=float(1.-19/20)/5),indent=2))

