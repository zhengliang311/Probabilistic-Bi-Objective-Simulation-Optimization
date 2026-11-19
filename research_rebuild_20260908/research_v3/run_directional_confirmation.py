"""Independent shared-observation confirmation of two fixed recommendation rules."""
import argparse
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import time

from threadpoolctl import threadpool_limits

from .directional_confirmation_sampling import ConfirmationSampler, ROOT_ENTROPY
from .directional_confirmation_summary import summarize
from .full_domain_lr_information import recommend_from_snapshot as recommend_lr
from .radial_recommendation import prepare_margins, recommend_from_snapshot as recommend_directional
from .regression_information import RegressionStatistics, load_prepared_design
from .run_regression_lr import public_model, evaluate
from .run_directional_tolerance_performance import validate_calibration

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT/'outputs/directional_confirmation'
OLD = ROOT/'outputs/full_domain_budget_performance'
CALIBRATION = ROOT/'outputs/directional_tolerance_calibration'
METHODS = ('directional_tolerance','joint_likelihood')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path,data,compressed=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    opener = gzip.open if compressed else open
    with opener(path,'xt',encoding='utf-8') as handle:
        json.dump(data,handle,ensure_ascii=False,allow_nan=False,separators=(',',':'))


def context():
    public = public_model(read(OLD/'public_model.json'))
    prepared = read(OLD/'prepared_designs.json')['full_domain']['3125']
    design = load_prepared_design(public,prepared)
    if design.sampling_keys != tuple(range(3125)):
        raise ValueError('Independent confirmation must use the same full-domain sampling order')
    geometry = read(ROOT/'outputs/radial_quantile_calibration/geometry.json')
    calibration = read(CALIBRATION/'result.json')
    critical = validate_calibration(calibration,public,geometry)
    if prepared['prepared_identity'] != geometry['prepared_identity']:
        raise ValueError('The LR and directional methods use different observation designs')
    return {'public':public,'design':design,'prepared_identity':prepared['prepared_identity'],
            'critical':critical,'lr_calibration':read(OLD/'calibration.json')['3125'],
            'margins':prepare_margins(public,geometry['h_exact'],critical)}


def prepare():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    power = read(ROOT/'outputs/directional_confirmation_design/power.json')
    n = power['recommended_replications_per_world']
    ctx = context()
    OUTPUT.mkdir(parents=True,exist_ok=False)
    protocol = {'replications_per_world':n,'world_count':3,'budget_per_method':3125,
        'methods':list(METHODS),'root_entropy':list(ROOT_ENTROPY),
        'stream_allocation':'SeedSequence((*root_entropy,world_index,replication)); PCG64',
        'sampling_order':'one scalar standard_normal per key in ascending order 0..3124',
        'response_rule':'float(exact_mean)+float(exact_scale)*binary64_standard_normal',
        'planned_new_simulation_evaluations':3*n*3125,'planned_new_recommendations':6*n,
        'primary_quality_ratio':'9/10','primary_tests':3,'family_error_exact':'1/20',
        'primary_test':'two-sided exact McNemar with Holm correction',
        'power_source':'outputs/directional_confirmation_design/power.json',
        'critical_upper_exact':str(ctx['critical']),
        'joint_likelihood_critical_exact':ctx['lr_calibration']['c_upper'],
        'optimization_tolerance_exact':'1/100000000','max_evaluations_per_design':12,
        'risk_quantum_exact':'1/1000000000000',
        'public_identity':ctx['public'].public_identity,'prepared_identity':ctx['prepared_identity'],
        'shards':[{'world_index':w,'part':p,'start':(n*p)//2,'stop':(n*(p+1))//2}
                  for w in range(3) for p in range(2)],
        'raw_record_columns':['standard_normal_hex','response_hex'],
        'raw_key_rule':'zero-based line index; exact binary64 hex values',
        'failure_policy':'preserve attempted identities and observations; no automatic replay or replacement',
        'scope':'Independent new-noise comparison on three fixed previously developed models, conditional on the fixed calibrated constants. Not external model validation.'}
    save(OUTPUT/'protocol.json',protocol)
    print(json.dumps({'status':'prepared','replications_per_world':n,
        'planned_new_simulation_evaluations':3*n*3125,'new_simulation_evaluations':0}),flush=True)


def snapshot_record(snapshot):
    pair = lambda v:[str(v.lo),str(v.hi)]
    return {'coefficient_estimate_intervals':[pair(v) for v in snapshot['coefficient_intervals']],
        'sse_interval':pair(snapshot['sse']),'sse_natural_interval':pair(snapshot['sse_natural']),
        'sse_nonnegative_intersection_applied':snapshot['sse_nonnegative_intersection_applied']}


def run_pair(directory,world,replication,ctx):
    directory.mkdir(parents=True,exist_ok=False)
    started = time.perf_counter()
    public = ctx['public']
    sampler = ConfirmationSampler(public.features,public.scales,world,replication)
    if sampler.normal_source_kind != 'numpy_generator_standard_normal':
        raise ValueError('Formal confirmation requires the independent prescribed generator')
    save(directory/'reservation.json',{'world_index':world,'replication':replication,
        'seed_entropy':list(sampler.seed_entropy),'reserved_keys':3125,'actual_calls_at_reservation':0})
    updates = saved_recommendations = 0
    inference_times = {}
    try:
        statistics = RegressionStatistics(public)
        with gzip.open(directory/'responses.jsonl.gz','xt',encoding='utf-8',compresslevel=1) as raw:
            for key in range(3125):
                sample = sampler.draw(key)
                raw.write(json.dumps([sample['standard_normal_hex'],sample['response_hex']],separators=(',',':'))+'\n')
                statistics.observe(key,float.fromhex(sample['response_hex']))
                updates += 1
        snapshot = statistics.snapshot(ctx['design'])
        save(directory/'statistics.json',snapshot_record(snapshot) | {
            'world_index':world,'replication':replication,'budget':3125,
            'public_identity':public.public_identity,'prepared_identity':ctx['prepared_identity']})
        sampling_and_statistics_seconds = time.perf_counter()-started
        recommendations = {}
        for method in METHODS:
            tick = time.perf_counter()
            if method == 'directional_tolerance':
                rec = recommend_directional(public,snapshot,ctx['margins'])
                rec['statistical_scope'] = ('Finite-direction tolerance calibration held fixed for independent new observations; '
                    'conditional coverage content is at least 950/999 with calibration confidence at least 999/1000.')
            else:
                rec = recommend_lr(public,snapshot,ctx['design'],ctx['lr_calibration'],
                    optimization_tolerance=F(1,10**8),max_evaluations_per_design=12,quantum=F(1,10**12))
            inference_times[method] = time.perf_counter()-tick
            rec.update(method=method,world_index=world,replication=replication,
                       inference_seconds=inference_times[method],statistics_source='statistics.json')
            save(directory/(method+'.json.gz'),rec,compressed=True)
            saved_recommendations += 1
            recommendations[method] = rec
        # Both decisions are persisted before evaluation truth is made available.
        truth = read(OLD/'evaluation_inputs/geometry.json')['worlds'][world]
        row = {'world_index':world,'replication':replication,'status':'completed'}
        row.update({method:evaluate(public,recommendations[method],truth) for method in METHODS})
        counts = {'simulator_calls_attempted':sampler.attempted,'new_simulation_evaluations':sampler.completed,
            'new_statistics_updates':updates,'new_recommendations':saved_recommendations,
            'sampling_and_statistics_seconds':sampling_and_statistics_seconds,
            'inference_seconds':inference_times,'total_seconds':time.perf_counter()-started,
            'lr_nonconverged_design_count':recommendations['joint_likelihood']['nonconverged_design_count'],
            'lr_missing_finite_lower_count':recommendations['joint_likelihood']['missing_finite_lower_count']}
        save(directory/'evaluation.json',row | {'counts':counts})
        return row,counts
    except BaseException as error:
        save(directory/'failure.json',{'world_index':world,'replication':replication,
            'exception':type(error).__name__,'message':str(error),
            'simulator_calls_attempted':sampler.attempted,'new_simulation_evaluations':sampler.completed,
            'new_statistics_updates':updates,'saved_recommendations':saved_recommendations,
            'failed_key':sampler.failed_key,'total_seconds':time.perf_counter()-started})
        raise


def execute_shard(world,part):
    protocol = read(OUTPUT/'protocol.json')
    shard = next(x for x in protocol['shards'] if (x['world_index'],x['part'])==(world,part))
    directory = OUTPUT/'shards'/f'world{world}_part{part}'
    directory.mkdir(parents=True,exist_ok=False)
    started = time.perf_counter()
    rows,counts = [],[]
    try:
        ctx = context()
        if (str(ctx['critical']) != protocol['critical_upper_exact']
                or ctx['lr_calibration']['c_upper'] != protocol['joint_likelihood_critical_exact']):
            raise ValueError('A fixed recommendation constant changed after preparation')
        with threadpool_limits(limits=1):
            for replication in range(shard['start'],shard['stop']):
                row,cost = run_pair(directory/f'rep{replication:04d}',world,replication,ctx)
                rows.append(row);counts.append(cost)
                if len(rows)%8==0 or replication+1==shard['stop']:
                    progress = {'world_index':world,'part':part,'completed':len(rows),'planned':shard['stop']-shard['start'],
                        'new_simulation_evaluations':sum(x['new_simulation_evaluations'] for x in counts),
                        'seconds':time.perf_counter()-started}
                    with (directory/'progress.json').open('w',encoding='utf-8') as handle:
                        json.dump(progress,handle)
                    print(json.dumps(progress),flush=True)
        result = {'status':'completed',**shard,'rows':rows,'counts':counts,
                  'total_seconds':time.perf_counter()-started}
        save(directory/'result.json',result)
        return result
    except BaseException as error:
        save(directory/'failure.json',{'exception':type(error).__name__,'message':str(error),
            **shard,'completed_pairs':len(rows),'completed_pair_counts':counts,
            'seconds':time.perf_counter()-started})
        raise


def collect():
    protocol = read(OUTPUT/'protocol.json')
    shards = [read(OUTPUT/'shards'/f"world{x['world_index']}_part{x['part']}"/'result.json')
              for x in protocol['shards']]
    if any(x['status']!='completed' for x in shards):
        raise ValueError('Every prescribed shard must finish before complete-study inference')
    rows = [row for shard in shards for row in shard['rows']]
    costs = [row for shard in shards for row in shard['counts']]
    summary = summarize(rows,replications=protocol['replications_per_world'])
    actual = sum(c['new_simulation_evaluations'] for c in costs)
    if actual != protocol['planned_new_simulation_evaluations']:
        raise ValueError('Simulation budget does not match the completed paired panel')
    summary.update(status='completed',new_simulation_evaluations=actual,
        simulator_calls_attempted=sum(c['simulator_calls_attempted'] for c in costs),
        new_statistics_updates=sum(c['new_statistics_updates'] for c in costs),
        new_recommendations=sum(c['new_recommendations'] for c in costs),
        inference_seconds={m:sum(c['inference_seconds'][m] for c in costs) for m in METHODS},
        shard_elapsed_seconds=[s['total_seconds'] for s in shards],
        lr_nonconverged_design_count=sum(c['lr_nonconverged_design_count'] for c in costs),
        lr_missing_finite_lower_count=sum(c['lr_missing_finite_lower_count'] for c in costs),
        scope=protocol['scope'],critical_upper_exact=protocol['critical_upper_exact'])
    save(OUTPUT/'results.json',rows)
    save(OUTPUT/'summary.json',summary)
    print(json.dumps({k:summary[k] for k in ('status','new_simulation_evaluations','new_recommendations','primary_tests')}),flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=('prepare','execute-shard','collect'))
    parser.add_argument('--world',type=int)
    parser.add_argument('--part',type=int)
    args = parser.parse_args()
    if args.action=='prepare': prepare()
    elif args.action=='collect': collect()
    else: execute_shard(args.world,args.part)
