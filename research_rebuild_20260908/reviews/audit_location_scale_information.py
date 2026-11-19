"""Independent rational unsafe-witness check; no production inference imports."""
from fractions import Fraction as F
from pathlib import Path
import argparse
import hashlib
import json

from audit_location_scale_outputs import rational_log_bounds


def audit(directory):
    protocol=json.loads((directory/'protocol.json').read_text(encoding='utf8'))
    rows=json.loads((directory/'results.json').read_text(encoding='utf8'))
    summary=json.loads((directory/'summary.json').read_text(encoding='utf8'))
    theta=F(protocol['witness']['theta'])
    variance=F(protocol['witness']['variance_multiplier'])
    all_prefixes={}
    reference_problem=None
    log_variance_lower,log_variance_upper=rational_log_bounds(variance,24)
    log20_lower,log20_upper=rational_log_bounds(F(20),192)
    for source in protocol['sources']:
        source_dir=Path(source['path'])
        assert hashlib.sha256((source_dir/'protocol.json').read_bytes()).hexdigest()==source['protocol_sha256']
        source_protocol=json.loads((source_dir/'protocol.json').read_text(encoding='utf8'))
        problem=source_protocol['public_problem']
        assert reference_problem is None or problem==reference_problem
        reference_problem=problem
        means=tuple(map(F,problem['means']))
        scales=tuple(map(F,problem['standard_deviations']))
        domain=tuple(map(F,problem['theta_bounds']+problem['variance_multiplier_bounds']))
        states={}
        for line in (source_dir/'execution_events.jsonl').read_text(encoding='utf8').splitlines():
            event=json.loads(line)
            if event['state']!='inference_updated':
                continue
            name=event['run_id']
            n,t0,t1,t2,q,error=states.get(name,(0,F(0),F(0),F(0),F(0),F(0)))
            predictor=t1/t0 if n else F(0)
            key=event['key']
            center=F(event['response']['midpoint'])-means[key]
            radius=F(event['response']['radius'])
            s2=scales[key]**2
            error+=radius*(max(abs(center-domain[0]),abs(center-domain[1]))/domain[2]+abs(center-predictor))/s2
            error+=radius**2*max(abs(1/domain[2]-1),abs(1/domain[3]-1))/(2*s2)
            n,t0,t1,t2,q=n+1,t0+1/s2,t1+center/s2,t2+center*center/s2,q+(center-predictor)**2/(2*s2)
            assert event['iteration']==n
            states[name]=(n,t0,t1,t2,q,error)
            residual=t2-2*theta*t1+theta*theta*t0
            rest=residual/(2*variance)-q+error
            all_prefixes[name,n]=F(n,2)*log_variance_upper+rest
    problem=reference_problem
    assert theta==F(problem['theta_bounds'][1]) and variance==F(problem['variance_multiplier_bounds'][1])==F(8,5)
    # A deliberately loose, independent probability upper bound suffices.
    # sqrt(v)>1.26, sqrt(2*pi)>sqrt(6)>2.449, and for x>=0,
    # exp(-x)<=1-x+x*x/2. Integrate this polynomial from 0 to z_upper.
    assert F(126,100)**2<variance
    assert F(2449,1000)**2<6
    uppers=[]
    for mean,sd in zip(map(F,problem['means']),map(F,problem['standard_deviations'])):
        margin=F(problem['threshold'])-mean-theta
        if margin<0:
            upper=F(1,2)
        else:
            z=margin/(F(126,100)*sd)
            upper=F(1,2)+F(1000,2449)*(z-z**3/6+z**5/40)
        uppers.append(upper)
    probability_upper=max(uppers)
    assert probability_upper<1-F(problem['alpha'])
    retained_count=0
    minimum_proved_margin=None
    groups={}
    for row in rows:
        stored_upper=F(row['largest_log_ratio_upper'])
        stored_cutoff=F(row['log20_lower'])
        assert (stored_upper<=stored_cutoff)==row['witness_in_every_exact_confidence_set_through_budget']
        assert log20_lower<=stored_cutoff<=log20_upper
        independent_upper=max(all_prefixes[row['run_id'],n] for n in range(1,row['budget']+1))
        assert stored_upper<=independent_upper
        if row['refinement_cannot_remove_this_abstention_obstruction']:
            assert row['recorded_abstention']
            assert independent_upper<log20_lower
            retained_count+=1
            margin=log20_lower-independent_upper
            minimum_proved_margin=margin if minimum_proved_margin is None else min(minimum_proved_margin,margin)
        group=groups.setdefault(row['budget'],{'budget':row['budget'],'rows':0,'abstentions':0,'certified_obstructions':0})
        group['rows']+=1
        group['abstentions']+=int(row['recorded_abstention'])
        group['certified_obstructions']+=int(row['refinement_cannot_remove_this_abstention_obstruction'])
    for group in summary['groups']:
        independent=groups[group['budget']]
        assert group['rows']==independent['rows'] and group['abstentions']==independent['abstentions']
        assert group['abstentions_with_proved_fixed_witness_obstruction']==independent['certified_obstructions']
    return {'observational_rows':len(rows),'raw_prefixes_independently_reconstructed':len(all_prefixes),
            'certified_obstruction_rows':retained_count,
            'independent_all_designs_probability_upper':str(probability_upper),
            'independent_all_designs_probability_upper_float':float(probability_upper),
            'minimum_rational_log20_minus_witness_upper':float(minimum_proved_margin),
            'groups':list(groups.values()),'production_inference_imported':False,'new_simulator_calls':0,
            'scope':'obstruction for the current q and confidence construction, not an all-method information lower bound'}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    result=json.dumps(audit(args.directory),indent=2)
    if args.output:
        args.output.write_text(result+'\n',encoding='utf8')
    print(result)
