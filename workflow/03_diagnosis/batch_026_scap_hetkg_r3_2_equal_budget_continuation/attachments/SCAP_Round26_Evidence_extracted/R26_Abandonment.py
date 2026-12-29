"""Extra instrumentation of previously nominated c64 prefixes, using unmodified history choices."""
import R26_Part1 as one
from R26_Part1 import d,Path,json,gzip,ProcessPoolExecutor,as_completed
def pair_check(s):
    assert s in (100,102,104)
    c=1
    src=d.R25/'attachments/SCAP_Round25_Evidence_extracted/rows25'
    f=Path('r26data')/f'shadow_1_{s}.json.gz'
    ref=json.loads(gzip.decompress(f.read_bytes()))
    counts=[]
    original=d.complete
    def probe(self,H,prefix):
        seq=original(self,H,prefix)
        i=prefix[0]%self.m
        counts.append([seq.count(i),seq.count(i+self.m),prefix[0],H])
        return seq
    d.complete=probe
    try:z=d.replay(json.loads((src/f'c64_1_Full_{s}.json').read_bytes()))
    finally:d.complete=original
    idx=0
    late=[]
    for frame,src0 in zip(z['steps'],ref['steps'],strict=True):
        v=frame['variants']
        if not v:continue
        idx+=1
        for name,x in v.items():
            singles,pairs,b,H=counts[idx]
            idx+=1
            assert b==x['b'] and H==frame['H'] and pairs==x['b_in_nb_count']
            assert x['delta']==src0['variants'][name]['delta']
            if frame['t']>=100 and x['is_all_zero_left'] and name==d.VARIANTS[0]:
                late.append(dict(t=frame['t'],H=H,singles=singles,pairs=pairs))
    assert idx==len(counts)
    return s,late
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows=dict(pool.map(pair_check,(100,102,104)))
    for s,v in rows.items():print(s,len(v),sum(r['singles']>0 for r in v),sum(r['singles'] for r in v))
    Path('r26data/abandonment.json').write_text(json.dumps(rows))
