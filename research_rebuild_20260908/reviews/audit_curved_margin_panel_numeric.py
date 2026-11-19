"""Independent numerical audit of the fixed 240-row curved-margin panel.

Only independent audit helpers and the Python standard library/mpmath are
imported. Production quantile, geometry, decision and integration functions
are never invoked. Previously completed full integrals are read, not rerun.
"""
from fractions import Fraction as F
from pathlib import Path
from functools import lru_cache
import argparse
import hashlib
import heapq
import json
import time
import mpmath as mp

from attainment_audit_helpers import (
    M, Phi, inside, public_model, all_portfolios, hypervolume,
    check_leaf, integrate_reference,
)

mp.mp.dps = 160
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / 'outputs/curved_margin_fixed_panel'
DEFAULT_DESTINATION = ROOT / 'reviews/curved_margin_panel_numeric_audit.json'
WORLDS = ((F(-1,20),F(3,5)),(F(-1,20),F(7,5)),
          (F(1,5),F(3,5)),(F(1,5),F(7,5)))
KAPPAS = (F(1,200),F(1,100),F(1,50),F(3,100),F(1,20))
RHOS = (F(1,2),F(4,5),F(9,10),F(1))
BUDGETS = (12,24,32)
Z_PLUS = F(1281551565545,10**12)
PROVEN, EXCLUDED, UNKNOWN = 'proven_satisfied','proven_not_satisfied','undetermined'
CRITICAL = {11:(F('2.2009851601'),F('3.8157482522')),
            23:(F('2.0686576105'),F('11.6885519224')),
            31:(F('2.0395134464'),F('17.5387385814'))}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def classify_at_least(enclosure, threshold):
    lower, upper = map(F,enclosure)
    assert lower <= upper
    return PROVEN if lower >= threshold else EXCLUDED if upper < threshold else UNKNOWN


def check_interval(value, enclosure):
    # Special-function checks are high-precision diagnostics. The reliable
    # production enclosures rely on the separately reviewed analytic bounds.
    inside(value,enclosure)


def source_coordinates(value):
    if isinstance(value,dict):
        return F(value['theta']),F(value['variance_multiplier'])
    return tuple(map(F,value))


class GeometryAudit:
    def __init__(self):
        self.means,self.scales,self.objectives = public_model()
        self.portfolios = [(sum(1<<k for k in keys),keys,hv)
                           for keys,hv in all_portfolios(self.objectives)]
        assert len(self.portfolios) == 5489
        self.thresholds = sorted(set(self.scales),reverse=True)
        self.order = sorted(range(32),key=lambda k:(self.scales[k]**2,k))
        self.probabilities = {}
        for world,(theta,variance) in enumerate(WORLDS):
            for k in range(32):
                z=(-M(self.means[k])-M(theta))/(M(self.scales[k])*mp.sqrt(M(variance)))
                self.probabilities[world,k] = (z,Phi(z))
        self.checked_geometry = 0
        self.checked_thresholds = 0

    @lru_cache(maxsize=None)
    def optimum(self,mask):
        best=F(0)
        for pmask,keys,hv in self.portfolios:
            if pmask & mask == pmask and hv > best:
                best=hv
        return best

    def check_prior_margin_rows(self):
        prior=read(ROOT/'reviews/location_scale_margin_quality_diagnostic.json')
        seen=set()
        for row in prior['rows']:
            world,kappa=row['world_index'],F(row['kappa'])
            assert (world,kappa) not in seen;seen.add((world,kappa))
            assert (F(row['theta']),F(row['variance_multiplier']))==WORLDS[world]
            threshold=F(9,10)+kappa
            keys=[k for k in range(32) if self.probabilities[world,k][1]>=M(threshold)]
            assert keys==row['feasible_keys']
            mask=sum(1<<k for k in keys)
            best=self.optimum(mask)
            assert F(row['optimal_hypervolume_exact'])==best
            ties=[list(pkeys) for pmask,pkeys,hv in self.portfolios if pmask&mask==pmask and hv==best]
            assert ties==row['all_optimal_portfolios']
        assert seen=={(w,k) for w in range(4) for k in (F(0),)+KAPPAS}
        return len(seen)

    def portfolio_record(self,saved,statuses):
        proven=[k for k,status in enumerate(statuses) if status==PROVEN]
        possible=[k for k,status in enumerate(statuses) if status!=EXCLUDED]
        unknown=[k for k,status in enumerate(statuses) if status==UNKNOWN]
        assert saved['proven_keys']==proven and saved['possible_keys']==possible
        assert saved['undetermined_keys']==unknown
        for prefix,keys in (('L',proven),('U',possible)):
            mask=sum(1<<k for k in keys)
            best=self.optimum(mask)
            assert F(saved['H_'+prefix+'_exact'])==best
            witness=tuple(saved['lower_optimizer_keys' if prefix=='L' else 'upper_optimizer_keys'])
            assert len(witness)<=3 and tuple(sorted(set(witness)))==witness
            assert set(witness)<=set(keys)
            assert hypervolume(self.objectives,witness)==best
        return F(saved['H_L_exact']),F(saved['H_U_exact'])

    def geometry(self,saved,world,kappa,rho):
        assert source_coordinates(saved['source_parameter'])==WORLDS[world]
        assert tuple(map(F,saved['public_domain']['theta_bounds']))==(F(-1,5),F(3,10))
        assert tuple(map(F,saved['public_domain']['variance_multiplier_bounds']))==(F(1,2),F(8,5))
        assert F(saved['kappa'])==kappa and F(saved['rho'])==rho
        assert saved['capacity']==3 and F(saved['beta'])==F(9,10)
        base_statuses,margin_statuses=[],[]
        assert len(saved['per_design'])==32
        for k,row in enumerate(saved['per_design']):
            assert row['key']==k
            z,p=self.probabilities[world,k]
            check_interval(z,row['source_standardized_argument_interval'])
            check_interval(p,row['source_probability_interval'])
            base_statuses.append(classify_at_least(row['source_probability_interval'],F(9,10)))
            margin_statuses.append(classify_at_least(row['source_probability_interval'],F(9,10)+kappa))
            assert row['base_status']==base_statuses[-1] and row['margin_status']==margin_statuses[-1]
        bl,bu=self.portfolio_record(saved['base'],base_statuses)
        ml,mu=self.portfolio_record(saved['margin'],margin_statuses)
        for key,value in (('H_base_L',bl),('H_base_U',bu),('H_margin_L',ml),('H_margin_U',mu)):
            assert F(saved[key])==value
        rows=saved['scale_thresholds']
        assert [F(row['minimum_scale_threshold_exact']) for row in rows]==self.thresholds
        first=None
        for row,b in zip(rows,self.thresholds):
            statuses=[status if self.scales[k]>=b else EXCLUDED
                      for k,status in enumerate(margin_statuses)]
            low,high=self.portfolio_record(row,statuses)
            passed=low>0 and low>=rho*bu
            possible=high>=rho*bl if bl>0 else None
            assert row['quality_proven']==passed
            assert row['possible_quality_not_excluded']==possible
            if passed and first is None:
                first=(b,row)
            self.checked_thresholds+=1
        expected=('relative_reference_undefined' if bu==0 else PROVEN if first is not None
                  else EXCLUDED if bl>0 and mu<rho*bl else UNKNOWN)
        assert saved['quality_status']==expected
        if first is None:
            assert saved['selected_scale_threshold_exact'] is None
            assert saved['selected_minimum_scale_exact'] is None and saved['proof_portfolio_keys']==[]
        else:
            b,row=first
            witness=tuple(saved['proof_portfolio_keys'])
            assert list(witness)==row['lower_optimizer_keys'] and witness
            s=min(self.scales[k] for k in witness)
            assert F(saved['selected_scale_threshold_exact'])==b
            assert F(saved['selected_minimum_scale_exact'])==s==b
            assert hypervolume(self.objectives,witness)>=rho*bu>0
            assert all(margin_statuses[k]==PROVEN for k in witness)
        self.checked_geometry+=1
        return expected, None if first is None else F(saved['selected_minimum_scale_exact'])


def audit_quantiles(rows):
    assert len(rows)==5
    result={}
    comparisons=steps=0
    for row in rows:
        kappa=F(row['kappa'])
        assert kappa in KAPPAS and kappa not in result
        target=F(9,10)+kappa
        assert F(row['target'])==target
        left,right=map(F,row['initial_bracket'])
        assert (left,right)==(Z_PLUS,F(2))
        lenc,renc=row['initial_left_CDF_interval'],row['initial_right_CDF_interval']
        check_interval(Phi(M(left)),lenc);check_interval(Phi(M(right)),renc)
        comparisons+=2
        initial_ok=F(lenc[1])<=target and F(renc[0])>target
        assert row['initial_bracket_verified']==initial_ok
        assert row['initial_bracket_proven']==initial_ok
        assert row['arithmetic_digits']==80 and row['configured_bisections']==40
        completed=0
        unresolved=False
        for step_number,step in enumerate(row['trace'],1):
            assert initial_ok and step_number<=40
            assert step['step']==step_number
            assert (F(step['left_before']),F(step['right_before']))==(left,right)
            midpoint=(left+right)/2
            assert F(step['midpoint'])==midpoint
            enclosure=step['cdf_interval']
            check_interval(Phi(M(midpoint)),enclosure);comparisons+=1
            if F(enclosure[1])<=target:
                left=midpoint;completed+=1
                action='move_left'
            elif F(enclosure[0])>target:
                right=midpoint;completed+=1
                action='move_right'
            else:
                unresolved=True
                assert step_number==len(row['trace'])
                action='undetermined_stop'
            assert step['action']==action
            assert (F(step['left_after']),F(step['right_after']))==(left,right)
            steps+=1
        assert row['completed_bisections']==completed<=40
        if initial_ok:
            assert completed==40 or unresolved
        else:
            assert completed==0 and row['trace']==[]
        assert tuple(map(F,row['final_bracket']))==(left,right)
        assert F(row['bracket_width_exact'])==right-left
        assert F(row['final_width_exact'])==right-left
        reason=('initial_bracket_unproved' if not initial_ok else
                'early_CDF_interval_undetermined' if unresolved else 'completed_40_bisections')
        assert row['termination_reason']==reason
        assert row['width_below_1e_12_proved']==(completed==40)
        if completed==40:
            assert not unresolved and right-left==(F(2)-Z_PLUS)/2**40<F(1,10**12)
        if initial_ok:
            assert Phi(M(left))<=M(target)<Phi(M(right))
        if initial_ok:
            r=F(row['r_exact'])
            assert r==left and row['r_status']==PROVEN
            check_interval(Phi(M(r)),row['r_CDF_interval']);comparisons+=1
            assert F(row['r_CDF_interval'][1])<=target
            usable=r>Z_PLUS
        else:
            r=None;usable=False
            assert row['r_exact'] is None and row['r_CDF_interval'] is None
            assert row['r_status']==UNKNOWN
        assert row['usable_for_positive_event']==usable
        result[kappa]=dict(r=r,usable=usable,completed=completed,
                          lower=left,upper=right,unresolved=unresolved)
    assert set(result)==set(KAPPAS)
    return result,{'quantile_records':5,'bisection_steps_checked':steps,'cdf_enclosures_checked':comparisons}


def check_trace(integration):
    active={};heap=[];serial=0
    tail=F(integration['tail_success_interval'][1])
    for cell in integration['initial_cell_intervals']:
        key=F(cell['left']),F(cell['right']);pair=tuple(map(F,cell['integral_interval']))
        assert key not in active and 0<=pair[0]<=pair[1]
        active[key]=pair
        heapq.heappush(heap,(-(pair[1]-pair[0]),key[0],serial,key));serial+=1
    assert len(active)==1
    lower=sum(p[0] for p in active.values());upper=sum(p[1] for p in active.values())+tail
    for number,step in enumerate(integration['split_trace'],1):
        assert min(F(1),upper)-lower>F(integration['tolerance_exact'])
        assert len(active)<integration['max_leaves']
        negwidth,left,_,key=heapq.heappop(heap)
        assert step['split']==number
        assert key==(F(step['parent_left']),F(step['parent_right']))
        pair=active.pop(key)
        assert pair[1]-pair[0]==F(step['parent_uncertainty'])==-negwidth>0
        lower-=pair[0];upper-=pair[1]
        midpoint=(key[0]+key[1])/2
        assert [(F(x['left']),F(x['right'])) for x in step['children']]==[(key[0],midpoint),(midpoint,key[1])]
        for child in step['children']:
            k=F(child['left']),F(child['right']);p=tuple(map(F,child['integral_interval']))
            assert k not in active and 0<=p[0]<=p[1]
            active[k]=p;lower+=p[0];upper+=p[1]
            heapq.heappush(heap,(-(p[1]-p[0]),k[0],serial,k));serial+=1
    final={(F(x['left']),F(x['right'])):tuple(map(F,x['integral_interval'])) for x in integration['final_leaves']}
    assert active==final
    assert integration['splits']==len(integration['split_trace'])
    assert integration['leaves']==len(final)==1+integration['splits']<=4096
    assert integration['max_leaves']==4096 and F(integration['tolerance_exact'])==F(1,10**6)
    assert tuple(map(F,integration['integral_interval']))==(lower,min(F(1),upper))
    width=min(F(1),upper)-lower
    assert F(integration['integral_width_exact'])==width
    assert integration['converged']==(width<=F(1,10**6))
    if not integration['converged']:
        assert len(final)==4096 or all(p[0]==p[1] for p in final.values())


def audit_integral(record):
    data=record['integration']
    n=data['sample_size'];nu=n-1
    assert n in BUDGETS and data['degrees_of_freedom']==nu
    T,s,r=map(F,(data['precision_exact'],data['minimum_scale_exact'],data['r_exact']))
    assert T>0 and s>0 and Z_PLUS<r<=2 and not data['empty_event']
    critical=data['critical_values']
    t,c,z=map(F,(critical['student_upper_critical'],critical['chi_square_lower_critical'],critical['z_plus']))
    assert z==Z_PLUS and (t,c)==CRITICAL[nu]
    declared=record['integration_identity']
    assert declared['sample_size']==n and declared['degrees_of_freedom']==nu
    assert tuple(map(F,(declared['precision_exact'],declared['minimum_scale_exact'],declared['r_exact'])))==(T,s,r)
    assert tuple(map(F,(declared['student_critical_exact'],declared['chi_square_critical_exact'],declared['z_plus_exact'])))==(t,c,z)
    assert F(declared['tolerance_exact'])==F(1,10**6)
    assert declared['max_leaves']==4096 and F(declared['tail_cutoff'])==256
    assert declared['arithmetic_digits']==80
    canonical=json.dumps(declared,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode('utf-8')
    assert hashlib.sha256(canonical).hexdigest()==record['integration_signature']
    assert critical['degrees_of_freedom']==nu and critical['sample_size']==n
    assert critical['one_sided_error_allocation']=='1/40'
    assert critical['fixed_look_joint_error_bound']=='1/20'
    assert F(critical['student_cdf_interval'][0])>=F(39,40)
    assert F(critical['chi_square_cdf_interval'][1])<=F(1,40)
    assert F(critical['z_plus_cdf_interval'][0])>=F(9,10)
    student=1-mp.betainc(mp.mpf(nu)/2,mp.mpf('0.5'),0,nu/(nu+M(t)**2),regularized=True)/2
    chi=mp.gammainc(mp.mpf(nu)/2,0,M(c)/2)/mp.gamma(mp.mpf(nu)/2)
    check_interval(student,critical['student_cdf_interval'])
    check_interval(chi,critical['chi_square_cdf_interval'])
    check_interval(Phi(M(z)),critical['z_plus_cdf_interval'])
    qmax=c*(r/z)**2
    assert F(data['q_max_exact'])==qmax
    end=min(F(256),qmax)
    assert F(data['finite_integration_upper_exact'])==end
    assert F(data['tail_cutoff'])==256
    assert len(data['initial_segments'])==1
    segment=data['initial_segments'][0]
    assert (F(segment['left']),F(segment['right']))==(c,end)
    assert segment['branch']=='finite_location'
    D=M(t)/mp.sqrt(nu);A=mp.sqrt(M(T))*M(s)*M(r)
    B=D+mp.sqrt(M(T)/M(c))*M(s)*M(z)
    for value,name in ((A,'A_interval'),(B,'B_interval'),(D,'D_interval')):
        check_interval(value,segment[name])
    assert data['tail_success_interval'][0]=='0'
    if qmax<=256:
        assert data['tail_success_interval']==['0','0'] and data['raw_tail_probability_interval'] is None
    else:
        tail=mp.gammainc(mp.mpf(nu)/2,128,mp.inf)/mp.gamma(mp.mpf(nu)/2)
        check_interval(tail,data['raw_tail_probability_interval'])
        assert F(data['tail_success_interval'][1])==F(data['raw_tail_probability_interval'][1])
    check_trace(data)
    previous=c
    for leaf in data['final_leaves']:
        assert F(leaf['left'])==previous
        check_leaf(leaf,segment,(A,B,D),nu)
        previous=F(leaf['right'])
    assert previous==end
    numerical=integrate_reference([segment],[(A,B,D)],nu)
    check_interval(numerical,data['integral_interval'])
    assert data['new_simulation_calls']==0 and data['observed_response_reads']==0
    return {'identity':(n,T,s,r),'reference':mp.nstr(numerical,50),
            'leaves':data['leaves'],'splits':data['splits'],
            'interval':tuple(map(F,data['integral_interval']))}


def read_events(source):
    event_path=source/'execution_events.jsonl'
    if not event_path.exists():return []
    text=event_path.read_text(encoding='utf-8')
    lines=text.splitlines()
    if text and not text.endswith('\n'):lines=lines[:-1]
    return [json.loads(line) for line in lines]


def require_quantiles_saved(source,watch):
    deadline=time.monotonic()+7200
    while not any(e['event']=='all_quantiles_saved' for e in read_events(source)):
        if not watch:raise RuntimeError('The post-write all_quantiles_saved event is not present')
        if time.monotonic()>deadline:raise TimeoutError('Quantile records did not complete')
        time.sleep(2)


def saved_integrals(source,watch):
    seen=set();deadline=time.monotonic()+7200
    while True:
        events=read_events(source)
        for event in events:
            if event['event']!='integral_saved' or event['integral_id'] in seen:continue
            path=source/event['path']
            assert path.resolve().is_relative_to(source.resolve())
            assert sha(path)==event['sha256']
            seen.add(event['integral_id'])
            yield event['integral_id'],path
        if any(e['event']=='all_results_saved' for e in events):return
        if not watch:raise RuntimeError('The complete result event is not present; use --watch only during the authorized run')
        if time.monotonic()>deadline:raise TimeoutError('Panel did not complete; no final audit is produced')
        time.sleep(2)


def audit(source,destination,watch=False):
    if not source.is_dir():raise FileNotFoundError(source)
    if destination.exists():raise FileExistsError('An existing audit result cannot be replaced')
    if destination.is_relative_to(source):raise ValueError('Audit output must remain outside the read-only study directory')
    started=time.perf_counter()
    require_quantiles_saved(source,watch)
    quantiles,qstats=audit_quantiles(read(source/'quantile_records.json'))
    geometry=GeometryAudit()
    prior_margin_rows=geometry.check_prior_margin_rows()
    integrations={};unique_inputs={};total_leaves=total_splits=0
    for identity,path in saved_integrals(source,watch):
        record=read(path)
        assert identity==record['integral_id'] and identity not in integrations
        with mp.workdps(100):
            checked=audit_integral(record)
        assert checked['identity'] not in unique_inputs
        unique_inputs[checked['identity']]=identity
        integrations[identity]=(record,checked)
        total_leaves+=checked['leaves'];total_splits+=checked['splits']
        print(json.dumps({'audited_integral':identity,'leaves':checked['leaves'],'reference':checked['reference']}),flush=True)
    # Only completed results are read. Old full integrals are never recomputed.
    records=read(source/'results.json')
    old_full={(r['world'],r['budget'],F(r['rho'])):r for r in read(ROOT/'outputs/constructive_attainment_diagnostic/results.json') if r['kind']=='quality'}
    old_kl={(r['world'],r['budget'],F(r['rho'])):F(r['inversion']['success_probability_upper_exact']) for r in read(ROOT/'outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json')}
    expected={(w,n,k,rho) for w in range(4) for n in BUDGETS for k in KAPPAS for rho in RHOS}
    assert [(row['world'],row['budget'],F(row['kappa']),F(row['rho'])) for row in records]==[
        (w,n,k,rho) for w in range(4) for n in BUDGETS for k in KAPPAS for rho in RHOS]
    seen=set();uses={identity:0 for identity in integrations}
    valid=0;compatibility=[]
    for row in records:
        world,n,kappa,rho=row['world'],row['budget'],F(row['kappa']),F(row['rho'])
        key=world,n,kappa,rho
        assert key in expected and key not in seen;seen.add(key)
        assert row['condition_id']==f'condition_{len(seen)-1:03d}'
        assert source_coordinates(row['source_parameter'])==WORLDS[world]
        assert row['sampling_keys']==geometry.order[:n]
        precision=sum((1/geometry.scales[k]**2 for k in geometry.order[:n]),F(0))
        assert F(row['precision_exact'])==precision
        quality,scale=geometry.geometry(row['geometry'],world,kappa,rho)
        assert row['quality_status']==quality
        r=quantiles[kappa]['r']
        assert (None if row['r_exact'] is None else F(row['r_exact']))==r
        assert row['quantile_index']==KAPPAS.index(kappa)
        assert row['r_status']==(PROVEN if r is not None else UNKNOWN)
        assert row['r_usable_for_positive_event']==quantiles[kappa]['usable']
        available=quality==PROVEN and quantiles[kappa]['usable']
        assert row['integral_evaluated']==available
        prior=old_full[world,n,rho]
        old_interval=tuple(map(F,prior['coverage_event_probability_interval']))
        kl=old_kl[world,n,rho]
        comparison=row['comparison']
        assert F(comparison['source_h0_exact'])==F(prior['h0_upper_exact'])
        assert F(comparison['geometric_target_exact'])==rho*F(prior['h0_upper_exact'])
        assert F(row['geometry']['H_base_L'])==F(row['geometry']['H_base_U'])==F(prior['h0_upper_exact'])
        assert F(comparison['information_success_upper_exact'])==kl
        assert tuple(map(F,comparison['old_full_event_probability_interval']))==old_interval
        assert comparison['old_full_integral_id']==prior['integral_id']
        assert comparison['old_full_integral_path']==prior['integral_path']
        assert comparison['old_information_source_sha256']==sha(ROOT/'outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json')
        assert comparison['old_full_results_sha256']==sha(ROOT/'outputs/constructive_attainment_diagnostic/results.json')
        assert comparison['old_margin']=={'base':'same_resolved_exact_value','margin':'same_resolved_exact_value'}
        assert row['eta'] is None and row['eta_status']=='not_specified'
        assert row['application_requirement_proven'] is None
        assert row['new_simulation_calls']==0 and row['observed_response_reads']==0
        if available:
            identity=row['integral_id'];record,checked=integrations[identity]
            assert checked['identity']==(n,precision,scale,r)
            interval=checked['interval']
            assert tuple(map(F,row['curve_event_probability_interval']))==interval
            assert F(row['safe_success_lower_exact'])==interval[0]
            assert row['integral_reused']==(uses[identity]>0)
            assert row['integral_path']==f'integration_records/{identity}.json'
            assert row['integration_signature']==record['integration_signature']
            assert row['converged']==record['integration']['converged']
            assert row['nonpublication_reason'] is None
            uses[identity]+=1;valid+=1
            assert interval[0]<=old_interval[1] and interval[0]<=kl
            compatibility.append({'world':world,'N':n,'kappa':str(kappa),'rho':str(rho),
                'curve_strictly_below_old_full_proven':interval[1]<old_interval[0],
                'old_full_minus_curve_lower_exact':str(old_interval[0]-interval[1]),
                'old_full_enclosure_compatible':True,'information_bound_compatible':True})
            status=('curve_event_strictly_below_full_event_from_disjoint_bounds' if interval[1]<old_interval[0]
                    else 'enclosures_overlap_or_touch; no_strict_numerical_comparison')
        else:
            assert row['integral_id'] is None and row['integral_path'] is None
            assert row['curve_event_probability_interval'] is None
            assert not row['integral_reused'] and F(row['safe_success_lower_exact'])==0
            assert row['integration_signature'] is None and row['converged'] is None
            status='not_evaluated_no_proved_event'
            assert row['nonpublication_reason']==('no_proved_positive_quality_witness' if quality!=PROVEN
                    else 'r_bracket_or_positive_event_not_proved')
        lower=F(row['safe_success_lower_exact'])
        assert comparison['published_lower_not_above_information_upper']==(lower<=kl)
        assert comparison['published_lower_not_above_full_event_upper']==(lower<=old_interval[1])
        assert comparison['curve_vs_full_event_comparison']==status
    assert seen==expected and len(records)==240
    assert all(value>0 for value in uses.values())
    summary=read(source/'summary.json')
    expected_counts={'rows':240,'quantile_records':5,'geometry_records':80,
        'integral_evaluated_rows':valid,'integral_not_evaluated_rows':240-valid,
        'actual_integration_calls':len(integrations),'unique_integrals':len(integrations),
        'reused_integral_rows':sum(v-1 for v in uses.values()),'total_unique_final_leaves':total_leaves,
        'converged_evaluated_rows':sum(bool(row['converged']) for row in records),
        'unconverged_evaluated_rows':sum(row['converged'] is False for row in records),
        'converged_unique_integrals':sum(record['integration']['converged'] for record,checked in integrations.values()),
        'positive_published_lower_rows':sum(F(row['safe_success_lower_exact'])>0 for row in records),
        'new_simulation_calls':0,'replayed_response_calls':0,'external_evaluation_calls':0,'independent_confirmation_samples':0}
    for key,value in expected_counts.items():assert summary[key]==value,(key,summary[key],value)
    assert summary['results_sha256']==sha(source/'results.json')
    assert summary['quantile_records_sha256']==sha(source/'quantile_records.json')
    assert summary['observed_response_files_read']==[]
    result={'status':'passed','conditions':240,'positive_premise_integral_rows':valid,
            'unique_integrals':len(integrations),'reuse_rows':sum(v-1 for v in uses.values()),
            'unevaluated_rows':240-valid,'quantiles':qstats,
            'prior_margin_rows_independently_rechecked':prior_margin_rows,
            'geometry_rows_checked':geometry.checked_geometry,'scale_threshold_rows_checked':geometry.checked_thresholds,
            'complete_portfolios':5489,'unique_candidate_set_optima':geometry.optimum.cache_info().currsize,
            'leaves_checked':total_leaves,'priority_splits_replayed':total_splits,
            'references':{identity:checked['reference'] for identity,(record,checked) in integrations.items()},
            'compatibility':compatibility,'production_math_imported':False,'new_simulation_calls':0,
            'old_integrals_rerun':0,'quantile_and_source_probability_digits':160,
            'coefficient_and_leaf_diagnostic_digits':100,'independent_quadrature_digits':50,
            'elapsed_seconds':time.perf_counter()-started,'elapsed_includes_producer_wait':watch,
            'source':str(source),'results_sha256':sha(source/'results.json'),
            'audit_source_hashes':{p.name:sha(p) for p in (Path(__file__),Path(__file__).with_name('attainment_audit_helpers.py'))},
            'scope':'Independent exact combinatorial/arithmetic checks and high-precision numerical diagnostics; analytic interval proofs are documented separately.'}
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('x',encoding='utf-8') as handle:json.dump(result,handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('references','compatibility')},ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=DEFAULT_SOURCE)
    parser.add_argument('--output',type=Path,default=DEFAULT_DESTINATION)
    parser.add_argument('--watch',action='store_true',help='Audit post-write integral events during the authorized running study')
    args=parser.parse_args()
    audit(args.source.resolve(),args.output.resolve(),args.watch)
