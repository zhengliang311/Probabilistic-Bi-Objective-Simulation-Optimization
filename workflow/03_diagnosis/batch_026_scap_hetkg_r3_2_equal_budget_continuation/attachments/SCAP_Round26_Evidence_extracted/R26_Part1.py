"""Fresh Linux history replication using saved Linux c64 rows as same-platform checks."""
from pathlib import Path
import sys,os,json,gzip
from concurrent.futures import ProcessPoolExecutor, as_completed
folder=Path(os.environ.get('SCAP_ROOT','R26')).resolve()/'workflow/03_diagnosis'
sys.path.insert(0,str(next(folder.glob('batch_026*/exp_cont'))))
import run_part1_diagnostic as d
def run(t):
    c,s=t
    assert c in (1,5) and s in range(100,105)
    base=d.R25/'attachments/SCAP_Round25_Evidence_extracted/rows25'
    r=json.loads((base/f'c64_{c}_Full_{s}.json').read_bytes())
    # Verify every completion, including fresh coverage and repeated forced prefixes.
    original=d.complete
    counts=[0,0]
    def checked(self,H,prefix):
        out=original(self,H,prefix)
        assert sum(1+int(i>=self.m) for i in out)==H and list(prefix)==out[:len(prefix)]
        counts[0]+=1
        counts[1]+=int(len(prefix)==1 and prefix[0]>=self.m and out.count(prefix[0])==1)
        return out
    d.complete=checked
    try:
        out=d.replay(r)
    finally:
        d.complete=original
    out['completions_checked']=counts[0]
    target=Path(f'r26data/shadow_{c}_{s}.json.gz')
    with gzip.open(target,'wt') as f:json.dump(out,f,default=d.plain,allow_nan=False,separators=(',',':'))
    return (t,len(out['steps']),counts[0])
if __name__=='__main__':
    Path('r26data').mkdir(exist_ok=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        for job in as_completed([pool.submit(run,(c,s)) for c in (1,5) for s in range(100,105)]):
            print(job.result(),flush=True)
