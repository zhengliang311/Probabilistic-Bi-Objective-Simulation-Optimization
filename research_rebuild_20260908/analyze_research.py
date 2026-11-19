"""Instance-level descriptive analysis of the prespecified development panels."""
import os
os.environ['MPLBACKEND']='Agg'
import argparse,json,collections
from pathlib import Path
import numpy as np
from scipy.stats import t as student_t
from research_v3.journal import atomic_json

METRICS=('any_false_feasible','nonabstention','q_hypervolume_regret','true_feasible_hypervolume',
         'unseen_probability_mae','boundary_probability_mae','converged','fit_wall_seconds')
LABELS={'pooled':'Common variance','small':'Low complexity','gaussian':'Sparse location-scale','event':'Event probability',
        'uniform':'Uniform','geometry':'Geometric design','decision':'Chance-boundary information'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('folder');args=parser.parse_args();folder=Path(args.folder)
    rows=json.loads((folder/'all_results.json').read_text(encoding='utf-8'))
    config=json.loads((folder/'protocol.json').read_text(encoding='utf-8'))
    groups=collections.defaultdict(list)
    for row in rows:groups[(row['family'],row['budget'],row['method'])].append(row)
    descriptive=[]
    for (family,budget,method),group in sorted(groups.items()):
        item={'family':family,'budget':budget,'method':method,'runs':len(group),
              'independent_instances':len(set(r['instance'] for r in group))}
        for metric in METRICS:
            values=[float(r[metric]) for r in group if r.get(metric) is not None]
            item[metric]=float(np.mean(values)) if values else None
            item[metric+'_available']=len(values)
        descriptive.append(item)
    baseline='pooled' if config['stage']=='fixed' else 'uniform';paired=[]
    lookup={(r['family'],r['instance'],r['seed'],r['budget'],r['method']):r for r in rows}
    methods=sorted(set(r['method'] for r in rows)-{baseline})
    for family in config['families']:
        for budget in config['budgets']:
            for method in methods:
                for metric in ('q_hypervolume_regret','any_false_feasible','unseen_probability_mae'):
                    perinstance=[];raw=[]
                    for instance in range(config['instances']):
                        differences=[]
                        for seed in range(config['seeds']):
                            a=lookup[(family,instance,seed,budget,method)].get(metric)
                            b=lookup[(family,instance,seed,budget,baseline)].get(metric)
                            if a is not None and b is not None:differences.append(float(a)-float(b))
                        if differences:perinstance.append(float(np.mean(differences)));raw.extend(differences)
                    n=len(perinstance);mean=float(np.mean(perinstance)) if n else None
                    half=float(student_t.ppf(.975,n-1)*np.std(perinstance,ddof=1)/np.sqrt(n)) if n>1 else None
                    paired.append({'family':family,'budget':budget,'method':method,'baseline':baseline,'metric':metric,
                                   'mean_difference':mean,'instance_means':perinstance,'independent_instances':n,
                                   'descriptive_t_interval':([mean-half,mean+half] if half is not None else None),
                                   'strict_improvements':sum(d< -1e-12 for d in raw),'ties':sum(abs(d)<=1e-12 for d in raw),
                                   'deteriorations':sum(d>1e-12 for d in raw),'paired_runs':len(raw)})
    unique_calls=(config['instances']*config['seeds']*len(config['families'])*max(config['budgets']) if config['stage']=='fixed'
                  else sum(r['simulation_calls'] for r in rows))
    summary={'evidence_role':'development_only','statistical_unit':'independent_problem_instance',
             'interval_caveat':'Small-sample descriptive t intervals, no multiplicity correction, no confirmatory claims. Seed replicates are averaged within each instance.',
             'exception_count':sum(r.get('numerical_exception',False) for r in rows),
             'nonconverged_terminal_fits':sum(not r['converged'] for r in rows),
             'result_rows':len(rows),'raw_trajectory_calls':unique_calls,
             'prediction_metrics_condition':'Computed for available finite numerical models; missing exception metrics retained as null. Decision losses include all abstentions.',
             'descriptive':descriptive,'paired':paired}
    atomic_json(folder/'analysis.json',summary)
    lines=['# Development experiment results','',
           'All comparisons are exploratory. Instance averages are the independent analysis units; additional seeds within an instance are dependent replicates.',
           '',f'Raw trajectory calls: {unique_calls}. Result rows: {len(rows)}. Nonconverged terminal fits: {summary["nonconverged_terminal_fits"]}.',
           '', '| Family | N | Method | Probability MAE | Any false recommendation | Nonabstention | HV regret |',
           '|---|---:|---|---:|---:|---:|---:|']
    def fmt(x):return 'NA' if x is None else f'{x:.4f}'
    for r in descriptive:
        lines.append('| '+ ' | '.join([r['family'],str(r['budget']),LABELS[r['method']],fmt(r['unseen_probability_mae']),fmt(r['any_false_feasible']),fmt(r['nonabstention']),fmt(r['q_hypervolume_regret'])])+' |')
    lines+=['','The plug-in empirical procedures do not provide a statistical probability bound. A low prediction error does not establish reliable terminal recommendations. Full paired instance differences and descriptive intervals are in analysis.json.']
    (folder/'results_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    import matplotlib.pyplot as plt
    families=config['families'];fig,axes=plt.subplots(2,len(families),figsize=(4.3*len(families),6.4),squeeze=False)
    latest=max(config['budgets']);colors=['#466a8a','#ab704b','#1a8c7a','#8e6aa6']
    for col,family in enumerate(families):
        data=[r for r in descriptive if r['family']==family and r['budget']==latest]
        labels=[LABELS[r['method']].replace(' ','\n',1) for r in data]
        for row,metric,title in ((0,'unseen_probability_mae','Probability mean absolute error'),(1,'any_false_feasible','Probability of any false recommendation')):
            ax=axes[row,col];ax.bar(np.arange(len(data)),[r[metric] for r in data],color=colors[:len(data)],width=.65)
            ax.set_xticks(np.arange(len(data)),labels,fontsize=8);ax.set_ylabel(title,fontsize=9)
            ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
            if row==0:ax.set_title(family.replace('_',' ').title(),fontsize=11)
            else:ax.set_ylim(0,1.05)
    fig.tight_layout(pad=2)
    fig.savefig(folder/'probability_and_recommendation.png',dpi=180)
    plt.close(fig)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('descriptive','paired')},ensure_ascii=False))

if __name__=='__main__':main()
