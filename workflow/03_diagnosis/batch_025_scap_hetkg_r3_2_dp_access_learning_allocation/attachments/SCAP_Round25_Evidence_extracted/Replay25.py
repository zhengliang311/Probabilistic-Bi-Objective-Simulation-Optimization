from pathlib import Path
import sys,json,os,time
from concurrent.futures import ProcessPoolExecutor,as_completed
ROOT=Path(os.getenv('SCAP_ROOT','R25')).resolve()
sys.path.insert(0,str(next((ROOT/'workflow/03_diagnosis').glob('batch_025*/exp_dp_r2_refinement'))))
import run_dp4c_64anti as A,run_dp4j_splitnom as J
from run_dp4c_64anti import R2,C,D
os.makedirs('rows25',exist_ok=True)
def filename(t):return Path('rows25')/('%s_%d_%s_%d.json'%t)
def run(t):
 arm,c,mode,seed=t
 assert 100<=seed<=104 and 0<=c<6 and mode in ('Full','NoCross','NoSplit')
 if arm in ('c32','c64','j64'):
  module,name={'c32':(R2,'DP4c_Union_K2'),'c64':(A,A.ARM),'j64':(J,J.ARM)}[arm]
  row=module.run_one((name,c,mode,seed))
 else:
  import alternatives25
  row=alternatives25.experiment(t)
 filename(t).write_text(json.dumps(row,default=lambda x:x.tolist(),allow_nan=False)+'\n')
 return f"{t} U={row['u_cov']:.6f} HV={row['hv_disp']:.5f} arch={row['arch']} CVR={row['cvr']:.4f} {row['splits']} {row['wall_sec']:.1f}s"
if __name__=='__main__':
 tasks=[]
 for spec in sys.argv[2:]:
  arms,cells,mode,*seeds=spec.split(':')
  tasks.extend((a,int(c),mode,100+int(s)) for c in cells for a in arms.split(',') for s in (seeds[0] if seeds else '01234'))
 todo=[t for t in tasks if not filename(t).exists()]
 print('start',len(todo),time.ctime(),flush=True)
 with ProcessPoolExecutor(max_workers=int(sys.argv[1])) as pool:
  for fut in as_completed([pool.submit(run,t) for t in todo]):
   print(fut.result(),time.ctime(),flush=True)
