"""Executable development studies. Does not perform confirmation or deployment."""
import os
for variable in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[variable]='1'
import argparse, hashlib, json, sys, time, collections
from pathlib import Path
import numpy as np
import scipy
from scipy.special import ndtr
from research_v3.mechanisms import public_problem, MechanismEnvironment
from research_v3.sparse_models import fit_location_scale, fit_event, fit_homoscedastic
from research_v3.decisions import optimal_portfolio, hypervolume, local_information_action
from research_v3.journal import AttemptJournal, atomic_json

BASE=Path(__file__).resolve().parent


def fit_model(kind,H,y,domain,regularization,max_iter,threshold=0.):
    opts=dict(regularization=regularization)
    if kind=='event': return fit_event(H,(np.asarray(y)<=threshold).astype(float),**opts)
    opts.update(variance_bounds=(.01,10.),max_iter=max_iter,bound_features=domain,n_starts=2)
    if kind=='pooled': return fit_homoscedastic(H,y,**opts)
    return fit_location_scale(H,y,**opts)


def probabilities(model,H,threshold=0.0):
    if hasattr(model,'predict_proba'):
        return model.predict_proba(H)
    mean,var=model.predict(H)
    return ndtr((threshold-mean)/np.sqrt(var))


def freeze_decision(model,H,problem,output):
    prob=probabilities(model,H,problem.threshold)
    converged=bool(model.diagnostics['converged'])
    eligible=(prob>=1-problem.alpha) if converged else np.zeros(len(H),dtype=bool)
    selected,hv=optimal_portfolio(problem.objectives,eligible,3,problem.reference)
    value={'recommended_indices':selected,'recommended_keys':problem.keys[selected].tolist(),
           'predicted_probability':prob.tolist(),'model_diagnostics':model.diagnostics,
           'predicted_hypervolume':hv,'abstained':not bool(selected),
           'inference_status':'empirical_uncertified','converged':converged,
           'rule':'plug_in_chance_probability_at_least_0.9; numerical_failure_abstains',
           'certified_recommendations':[]}
    atomic_json(output,value)
    return value


def freeze_failure(error,problem,output,n_rows):
    value={'recommended_indices':[],'recommended_keys':[],
           'predicted_probability':[.5]*len(problem.keys),
           'model_diagnostics':{'converged':False,'n_rows':n_rows,'status':'numerical_exception',
                                'error_type':type(error).__name__,'error':str(error)},
           'predicted_hypervolume':0.,'abstained':True,'converged':False,
           'inference_status':'empirical_uncertified','certified_recommendations':[],
           'rule':'numerical_failure_abstains; probability_vector_is_placeholder_not_a_fit'}
    atomic_json(output,value);return value


def evaluate_frozen(frozen,model,H,problem,truth,observed):
    # Called after recommendations have been durably written. Never rewrites them.
    p=truth['probability']; phat=np.asarray(frozen['predicted_probability'])
    selected=np.asarray(frozen['recommended_indices'],dtype=int)
    feasible=p>=1-problem.alpha
    true_selected=selected[feasible[selected]]
    _,optimal=optimal_portfolio(problem.objectives,feasible,3,problem.reference)
    hv=hypervolume(problem.objectives[true_selected],problem.reference)
    unseen=np.ones(len(H),dtype=bool);unseen[np.asarray(observed,dtype=int)]=False
    boundary=unseen & (np.abs(p-(1-problem.alpha))<=.05)
    clipped=np.clip(phat,1e-12,1-1e-12)
    result={'any_false_feasible':bool(np.any(~feasible[selected])),
            'false_feasible_count':int(np.sum(~feasible[selected])),
            'abstained':frozen['abstained'],'nonabstention':not frozen['abstained'],
            'true_feasible_hypervolume':hv,'optimal_true_q_hypervolume':optimal,
            'q_hypervolume_regret':max(0.,optimal-hv),'converged':frozen['converged'],
            'unseen_probability_mae':float(np.mean(abs(phat[unseen]-p[unseen]))),
            'boundary_probability_mae':float(np.mean(abs(phat[boundary]-p[boundary]))) if np.any(boundary) else None,
            'unseen_expected_brier':float(np.mean((phat[unseen]-p[unseen])**2+p[unseen]*(1-p[unseen]))),
            'unseen_expected_event_nll':float(np.mean(-p[unseen]*np.log(clipped[unseen])-(1-p[unseen])*np.log1p(-clipped[unseen]))),
            'truth_feasible_fraction':float(np.mean(feasible))}
    if hasattr(model,'predict'):
        mean,var=model.predict(H)
        result.update(unseen_mean_rmse=float(np.sqrt(np.mean((mean[unseen]-truth['mean'][unseen])**2))),
                      unseen_sd_rmse=float(np.sqrt(np.mean((np.sqrt(var[unseen])-truth['sd'][unseen])**2))),
                      unseen_expected_gaussian_nll=float(np.mean(.5*(np.log(2*np.pi*var[unseen])+(truth['sd'][unseen]**2+(truth['mean'][unseen]-mean[unseen])**2)/var[unseen]))))
    if model is None:
        for key in list(result):
            if key.startswith(('unseen_','boundary_')):result[key]=None
        result['numerical_exception']=True
    return result


def common_order(problem,instance,seed):
    return np.random.default_rng(np.random.SeedSequence([350218,instance,seed])).permutation(len(problem.keys))


def fixed_study(problem,family,instance,seed,config,folder):
    folder.mkdir(parents=True,exist_ok=True)
    env=MechanismEnvironment(problem,family,instance,seed)
    journal=AttemptJournal(folder/'raw_observations.jsonl',problem.keys)
    if journal.reserved: raise RuntimeError('An unfinished fixed dataset needs explicit recovery; no calls repeated')
    order=common_order(problem,instance,seed); budgets=config['budgets'];y=[]
    for idx in order[:max(budgets)]:
        y.append(journal.attempt(int(idx),problem.keys[idx],{'density':'Normal(0,4)','probability':.5,'role':'response_independent_data_collection'},env.simulate))
    y=np.asarray(y); rows=[]
    for budget in budgets:
        observed=order[:budget]
        for kind in ('pooled','small','gaussian','event'):
            start=time.perf_counter();H=problem.features[:,:3] if kind=='small' else problem.features
            model=None
            try:
                model=fit_model(kind,H[observed],y[:budget],H,config['regularization'],config['max_iter'],problem.threshold)
                fit_seconds=time.perf_counter()-start
                frozen=freeze_decision(model,H,problem,folder/f'budget_{budget}_{kind}_recommendation.json')
            except (ValueError,RuntimeError,FloatingPointError,ArithmeticError,np.linalg.LinAlgError) as error:
                fit_seconds=time.perf_counter()-start;model=None
                frozen=freeze_failure(error,problem,folder/f'budget_{budget}_{kind}_recommendation.json',budget)
            metrics=evaluate_frozen(frozen,model,H,problem,env.evaluator_truth(),observed)
            rows.append(dict(family=family,instance=instance,seed=seed,budget=budget,method=kind,
                             simulation_calls=budget,total_shared_dataset_calls=max(budgets),
                             fit_wall_seconds=fit_seconds,**metrics))
    atomic_json(folder/'results.json',rows)
    return rows


def sequential_study(problem,family,instance,seed,budget,method,config,folder):
    folder.mkdir(parents=True,exist_ok=True)
    env=MechanismEnvironment(problem,family,instance,seed)
    journal=AttemptJournal(folder/'raw_observations.jsonl',problem.keys)
    if journal.reserved: raise RuntimeError('An unfinished sequential run needs explicit recovery; no calls repeated')
    order=common_order(problem,instance,seed); observed=[];y=[];H=problem.features
    n0=int(np.ceil(budget/3)); model=None; fit_seconds=0.;acquisition_seconds=0.; fit_failures=0
    start=time.perf_counter()
    for t in range(budget):
        if t>=n0 and (model is None or (t-n0)%config['refit_every']==0):
            fit_start=time.perf_counter()
            try:
                model=fit_model('gaussian',H[observed],y,H,config['regularization'],config['max_iter'],problem.threshold)
            except (ValueError,RuntimeError,FloatingPointError,ArithmeticError,np.linalg.LinAlgError):
                model=None;fit_failures+=1
            fit_seconds+=time.perf_counter()-fit_start
            fit_failures+=int(model is not None and not model.diagnostics['converged'])
        available=np.array([i for i in order if i not in observed],dtype=int)
        reason='shared_initial_design';details={}
        acquisition_start=time.perf_counter()
        if t<n0 or method=='uniform' or (t-n0+1)%5==0 or model is None or not model.diagnostics['converged']:
            idx=int(available[0])
            if t>=n0:reason='uniform_or_periodic_structural_exploration'
        else:
            reason=method
            idx,details=local_information_action(H,observed,available,model,problem.alpha,problem.threshold,mode=method)
        acquisition_seconds+=time.perf_counter()-acquisition_start
        if model is None:
            pred={'mean':0.,'variance':4.,'probability':.5,'density':'Gaussian'}
        else:
            m,v=model.predict(H[[idx]])
            pred={'mean':float(m[0]),'variance':float(v[0]),'probability':float(ndtr((problem.threshold-m[0])/np.sqrt(v[0]))),
                  'density':'Gaussian','trained_on_rows':int(model.diagnostics['n_rows'])}
        pred.update(reason=reason,**details)
        response=journal.attempt(idx,problem.keys[idx],pred,env.simulate)
        observed.append(idx);y.append(response)
    fit_start=time.perf_counter();model=None
    try:
        model=fit_model('gaussian',H[observed],y,H,config['regularization'],config['max_iter'],problem.threshold)
        fit_seconds+=time.perf_counter()-fit_start;fit_failures+=int(not model.diagnostics['converged'])
        frozen=freeze_decision(model,H,problem,folder/'recommendation.json')
    except (ValueError,RuntimeError,FloatingPointError,ArithmeticError,np.linalg.LinAlgError) as error:
        fit_seconds+=time.perf_counter()-fit_start;fit_failures+=1;model=None
        frozen=freeze_failure(error,problem,folder/'recommendation.json',len(y))
    metrics=evaluate_frozen(frozen,model,H,problem,env.evaluator_truth(),observed)
    gram=H[observed].T@H[observed]/len(observed)
    row=dict(family=family,instance=instance,seed=seed,budget=budget,method=method,simulation_calls=budget,
             fit_wall_seconds=fit_seconds,acquisition_wall_seconds=acquisition_seconds,
             total_wall_seconds=time.perf_counter()-start,fit_failures=fit_failures,
             data_gram_rank=int(np.linalg.matrix_rank(gram)),data_gram_min_eigenvalue=float(np.linalg.eigvalsh(gram).min()),**metrics)
    atomic_json(folder/'results.json',[row]);return [row]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['fixed','sequential'],default='fixed')
    parser.add_argument('--output',required=True);parser.add_argument('--instances',type=int,default=6)
    parser.add_argument('--seeds',type=int,default=4);parser.add_argument('--budgets',type=int,nargs='+',default=[60,120])
    parser.add_argument('--families',nargs='+',default=['sparse_aligned','homoscedastic','skew_tail'])
    parser.add_argument('--regularization',type=float,default=.05);parser.add_argument('--max-iter',type=int,default=60)
    parser.add_argument('--refit-every',type=int,default=10);parser.add_argument('--resume',action='store_true')
    args=parser.parse_args();folder=Path(args.output).resolve();problem=public_problem()
    if min(args.instances,args.seeds,min(args.budgets),args.refit_every)<1 or max(args.budgets)>=len(problem.keys):
        raise ValueError('Invalid study size or no held-out designs')
    config=vars(args).copy();config.pop('resume');config['output']=str(folder)
    config.update(evidence_role='development_only',alpha=.1,statistical_delta=None,recommendation_capacity=3,
                  inference_status='empirical_uncertified',source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),*sorted((BASE/'research_v3').glob('*.py'))]},
                  python=sys.version,numpy=np.__version__,scipy=scipy.__version__,randomness='design_specific_independent_trajectory_stream',
                  objectives='public_deterministic_biobjective_risk_mitigation',minimum_probability=.9,
                  failure_policy='numerical_failure_abstains; unfinished_physical_attempt_never_repeated',
                  stopping_rule='execute_predeclared_development_panel_without_outcome_dependent_early_stopping')
    if folder.exists():
        if not args.resume or json.loads((folder/'protocol.json').read_text(encoding='utf-8'))!=config:
            raise ValueError('Output exists or source/config changed; use a new output directory')
    else:
        folder.mkdir(parents=True);atomic_json(folder/'protocol.json',config)
        atomic_json(folder/'public_dictionary.json',{'feature_names':problem.feature_names,'domain_keys':problem.keys.tolist(),
                    'features':problem.features.tolist(),'reference_measure':'uniform_on_complete_17_by_17_integer_grid',
                    'response_dependent_construction':False})
    allrows=[]
    for family in args.families:
        for instance in range(args.instances):
            for seed in range(args.seeds):
                jobs=[(None,'shared_dataset')] if args.stage=='fixed' else [(b,m) for b in args.budgets for m in ('uniform','geometry','decision')]
                for budget,method in jobs:
                    sub=folder/f'{family}_i{instance}_s{seed}_n{budget}_{method}'
                    if (sub/'results.json').exists():rows=json.loads((sub/'results.json').read_text(encoding='utf-8'))
                    elif args.stage=='fixed':rows=fixed_study(problem,family,instance,seed,config,sub)
                    else:rows=sequential_study(problem,family,instance,seed,budget,method,config,sub)
                    allrows.extend(rows)
                    atomic_json(folder/'progress.json',{'completed_result_rows':len(allrows),'last_job':sub.name})
                    print(json.dumps({'completed':sub.name,'rows':len(allrows)},ensure_ascii=False),flush=True)
    atomic_json(folder/'all_results.json',allrows)
    print(json.dumps({'status':'completed','result_rows':len(allrows),'output':str(folder)},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
