import sys,os,numpy as np,scipy
from threadpoolctl import threadpool_info
sys.path.insert(0,os.path.join(sys.argv[1],'s_hetmoo_2026'))
from s_hetmoo_v6.test_fh_hetkg_v6 import _gaussian_constraint_fixture,belief,alloc,_integrated_log_option,ndtri
model,u=_gaussian_constraint_fixture()
f=np.full((1,2),.2)
rare=belief([[3.,.8]],[.6]);rare[1][0,0]=.004
p=alloc.whole_block_plan(8,rare,(f,np.zeros_like(f),np.ones_like(f),*model.predict_chance(u)[:-1]),[])
b=alloc.resolve_probe_continuation(p,np.array([0.,0.,-2.5]))
r1,r8=p.j_state.rho[[0,-1]]
q=(p.j_state.q-2.5*r1)/np.sqrt(1-r1**2)
r=np.sqrt((r8**2-r1**2)/(1-r1**2))
t=(q-np.sqrt(1.-r*r)*ndtri(.75))/r
expected=np.log(.8**2)+_integrated_log_option(t,r)
print(np.__version__,scipy.__version__,[r.get('architecture') for r in threadpool_info()],p.F_static,b.block,b.log_value,expected,b.log_value-expected,model.ard_history[0]['source'],flush=True)
