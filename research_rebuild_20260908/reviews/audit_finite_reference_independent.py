"""Independent read-only replay of finite-reference JSON; no production imports."""
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path
import json
import math
import sys
import numpy as np
from scipy.special import logsumexp, ndtr
from scipy.stats import multivariate_normal, beta

ROOT = Path(__file__).resolve().parents[1]
REVISED = '--revised' in sys.argv
SOURCE = ROOT / ('outputs/r0_reference_revised' if REVISED else 'outputs/r0_reference')
OUT = Path(__file__).resolve().parent / ('finite_reference_revised_independent_audit.json' if REVISED else 'finite_reference_independent_audit.json')
features = np.array(list(product((-1., 1.), repeat=4)))
means, covariances = [], []
corr = np.array([[1., .25, .2], [.25, 1., -.15], [.2, -.15, 1.]])
for shift, scale, direction in product((-.07, -.03, .02, .06), (.8, 1., 1.25), (-1., 1.)):
    mu = np.array([[.5+.16*a+.09*b+.05*c+.025*direction*d,
                    .5-.16*a-.07*b+.06*d-.025*direction*c,
                    -.14+shift+.055*a-.025*b+.02*a*c] for a,b,c,d in features])
    sigma = np.array([[.035*(1+.1*c), .035*(1-.1*d), scale*.07*(1+.25*c)*(1+.12*d)]
                      for a,b,c,d in features])
    means.append(mu)
    covariances.append(np.array([np.diag(s) @ corr @ np.diag(s) for s in sigma]))
means, covariances = np.array(means), np.array(covariances)
distributions = [[multivariate_normal(mean=means[h,x], cov=covariances[h,x]) for x in range(16)] for h in range(24)]
z = -means[:,:,2] / np.sqrt(covariances[:,:,2,2])
pg = ndtr(z)
pt = .5*ndtr(z/math.sqrt(.2)) + .5*ndtr(z/math.sqrt(1.8))

def hv(points):
    points = np.asarray(points).reshape(-1,2)
    # Independent rectangle-union calculation using a vertical strip partition.
    boundaries = sorted(set([0., 1.] + list(points[:,0])))
    total = 0.
    for left, right in zip(boundaries, boundaries[1:]):
        cover = points[points[:,0] <= left]
        if len(cover):
            total += (right-left)*(1-float(cover[:,1].min()))
    return total

def best(mu, feasible, q=3):
    value, chosen = 0., ()
    for size in range(1, min(q, len(feasible))+1):
        for subset in combinations(feasible, size):
            area = hv(mu[list(subset),:2])
            if area > value + 1e-14:
                value, chosen = area, subset
    return chosen, value

normal_best = [best(means[h], tuple(np.flatnonzero(pg[h]>=.95))) for h in range(24)]
tail_best = [best(means[h], tuple(np.flatnonzero(pt[h]>=.95))) for h in range(24)]
best_sum = np.argmin(means[:,:,0]+means[:,:,1], axis=1)
relevant = np.any((pg>=.95)[:,None] != (pg>=.95)[None,:], axis=2) | (best_sum[:,None]!=best_sum[None,:])
if REVISED:
    relevant = np.any((pg>=.95)[:,None] != (pg>=.95)[None,:], axis=2) | np.array([
        [normal_best[h][0] != normal_best[k][0] for k in range(24)] for h in range(24)])
missed_pairs = [(h,k) for h in range(24) for k in range(h+1,24)
                if not relevant[h,k] and normal_best[h][0]!=normal_best[k][0]]
kl = np.zeros((24,24,16))
for h,k,x in product(range(24), range(24), range(16)):
    ch, ck = covariances[h,x], covariances[k,x]
    diff = means[k,x]-means[h,x]
    kl[h,k,x] = max(0., .5*(np.trace(np.linalg.solve(ck,ch)) + diff@np.linalg.solve(ck,diff)
                           -3 + np.linalg.slogdet(ck)[1]-np.linalg.slogdet(ch)[1]))

histories = defaultdict(list)
for line in (SOURCE/'online_history.jsonl').read_text(encoding='utf-8').splitlines():
    row = json.loads(line)
    histories[(row['regime'], row['policy'], row['seed'])].append(row)
runs = json.loads((SOURCE/'run_results.json').read_text(encoding='utf-8'))
summary = json.loads((SOURCE/'summary.json').read_text(encoding='utf-8'))
failures, maxerr, evaluated_draws = [], defaultdict(float), 0
action_mismatches=[]

def close(label, actual, expected, tol=2e-10):
    error = float(np.max(np.abs(np.asarray(actual)-np.asarray(expected))))
    maxerr[label] = max(maxerr[label], error)
    if error > tol:
        failures.append({'check': label, 'error': error})

all_run_findings=[]
for run in runs:
    regime=run['evaluation']['regime']; policy=run['policy']; seed=run['seed']
    history=histories[(regime,policy,seed)]
    htruth=run['evaluation']['reference_parameter_index']
    ll=np.zeros(24); max_e=np.zeros(24); used=[]
    rng=np.random.default_rng(np.random.SeedSequence([seed,13]))
    lower_failure=False; unsafe_at_any=False
    truth_p=pg[htruth] if regime=='correct_gaussian' else pt[htruth]
    for t, row in enumerate(history,1):
        key=row['key']; response=np.array(row['joint_response'])
        available=[x for x in range(16) if x not in used]
        if key not in available or row['t']!=t:
            failures.append({'check':'unique_key_or_chronology', 'seed':seed})
        w=np.exp(ll-logsumexp(ll))
        if policy=='uniform':
            expected_key=int(rng.choice(available))
        else:
            score=np.einsum('hk,hkx->x',w[:,None]*w[None,:]*relevant,kl)
            expected_key=available[int(np.argmax(score[available]))]
            if REVISED:
                top=score[expected_key]
                expected_key=min(x for x in available if abs(score[x]-top)<=1e-12+1e-10*abs(top))
        if key!=expected_key:
            gap=float(score[expected_key]-score[key]) if policy=='decision_information' else None
            detail={'check':'action_argmax_identity', 'regime':regime, 'seed':seed, 't':t,
                    'policy':policy, 'stored_key':key, 'independent_key':expected_key,
                    'independent_score_regret':gap}
            action_mismatches.append(detail)
            if gap is None or gap>1e-12:
                failures.append(detail)
        densities=np.array([distributions[h][key].logpdf(response) for h in range(24)])
        log_q=logsumexp(ll+densities)-logsumexp(ll)
        ll+=densities
        log_e=logsumexp(ll)-math.log(24)-ll
        max_e=np.maximum(max_e,log_e)
        active=np.flatnonzero(max_e<math.log(20)+1e-12)
        lower=pg[active].min(axis=0) if len(active) else np.zeros(16)
        upper=pg[active].max(axis=0) if len(active) else np.ones(16)
        close('pre_response_log_q',row['pre_response_log_q'],log_q)
        close('log_e',row['log_e'],log_e)
        close('max_log_e',row['max_log_e'],max_e)
        close('lower_probabilities',row['lower_probabilities'],lower)
        close('upper_probabilities',row['upper_probabilities'],upper)
        if list(active)!=row['active_hypotheses']:
            failures.append({'check':'complete_confidence_projection','seed':seed,'t':t})
        lower_failure|=bool(np.any(lower>truth_p+1e-12))
        unsafe_at_any|=bool(np.any((lower>=.95+1e-12)&(truth_p<.95)))
        used.append(key)
    rec=run['recommendation']; ev=run['evaluation']
    candidates=tuple(np.flatnonzero(lower>=.95+1e-12)) if len(active) else ()
    prediction=np.einsum('h,hxd->xd',np.exp(ll-logsumexp(ll)),means)
    chosen,pred_hv=best(prediction,candidates)
    if list(chosen)!=rec['keys'] or list(candidates)!=rec['candidate_keys']:
        failures.append({'check':'portfolio_optimization','seed':seed,'policy':policy})
    close('predicted_hypervolume',rec['predicted_hypervolume'],pred_hv)
    feasible=tuple(np.flatnonzero(truth_p>=.95))
    oracle,oracle_hv=best(means[htruth],feasible)
    clean_chosen=[x for x in chosen if x in feasible]
    feasible_hv=hv(means[htruth,clean_chosen,:2])
    close('true_probabilities',ev['true_probabilities'],truth_p)
    close('oracle_hypervolume',ev['oracle_hypervolume'],oracle_hv)
    close('true_feasible_only_hypervolume',ev['true_feasible_only_hypervolume'],feasible_hv)
    close('feasible_hypervolume_regret',ev['feasible_hypervolume_regret'],max(0.,oracle_hv-feasible_hv))
    if len(active):
        envelope=max(max(0.,normal_best[h][1]-hv(means[h,[x for x in chosen if pg[h,x]>=.95],:2])) for h in active)
        close('finite_family_regret_upper_bound',run['finite_family_regret_upper_bound'],envelope)
    elif run['finite_family_regret_upper_bound'] is not None:
        failures.append({'check':'empty_family_regret_bound','seed':seed})
    for name, expected in [('simultaneous_lower_bound_failure',lower_failure),
                           ('any_false_certification_at_any_time',unsafe_at_any),
                           ('reference_parameter_eliminated',htruth not in active)]:
        if run[name]!=expected: failures.append({'check':name,'seed':seed})
    if regime=='correct_gaussian' and htruth in active:
        if ev['feasible_hypervolume_regret']>run['finite_family_regret_upper_bound']+2e-10:
            failures.append({'check':'regret_envelope_on_coverage','seed':seed})
    evaluated_draws+=sum(x['draws'] for x in ev['independent_evaluation'])
    all_run_findings.append({'regime':regime,'policy':policy,'truth_index':htruth,
                            'label_flips':int(np.count_nonzero((pg[htruth]>=.95)!=(pt[htruth]>=.95)))})

for cell in summary['summaries']:
    panel=[r for r in runs if r['policy']==cell['policy'] and r['evaluation']['regime']==cell['regime']]
    n=len(panel); bad=sum(r['evaluation']['any_unsafe_recommendation'] for r in panel)
    close('binomial_upper',cell['unsafe_rate_one_sided_95pct_binomial_upper'],beta.ppf(.95,bad+1,n-bad) if bad<n else 1.)
    close('mean_feasible_hypervolume_regret',cell['mean_feasible_hypervolume_regret'],np.mean([r['evaluation']['feasible_hypervolume_regret'] for r in panel]))

result={'scope':'Independent SciPy joint-density, rectangle-union, exact-state projection, action and saved-data replay; no production-module import',
        'reviewed_output':str(SOURCE.relative_to(ROOT)), 'revised_action_semantics':REVISED,
        'run_count':len(runs),'history_row_count':sum(map(len,histories.values())),
        'failure_count':len(failures),'failures':failures,'maximum_absolute_errors':dict(maxerr),
        'exact_action_identity_mismatch_count':len(action_mismatches),
        'maximum_action_score_regret_on_mismatches':max((x['independent_score_regret'] or 0. for x in action_mismatches),default=0.),
        'action_mismatch_examples':action_mismatches[:12],
        'observed_total_independent_evaluation_draws':evaluated_draws,
        'tail_label_flips_across_all_24_worlds_16_designs':int(np.count_nonzero((pg>=.95)!=(pt>=.95))),
        'tail_label_flip_world_indices':[h for h in range(24) if np.any((pg[h]>=.95)!=(pt[h]>=.95))],
        'tail_changes_optimal_portfolio_worlds':[h for h in range(24) if normal_best[h][0]!=tail_best[h][0]],
        'tail_maximum_probability_difference':float(np.max(np.abs(pg-pt))),
        'scalarized_best_distinct_keys':sorted(set(map(int,best_sum))),
        'relevance_rule_misses_different_optimal_portfolio_pairs':missed_pairs,
        'all_design_feature_rows_unique':len(set(map(tuple,features)))==16,
        'roundoff_limitation':'Absolute replay tolerance is diagnostic; it is not an interval-arithmetic proof of coverage.'}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
