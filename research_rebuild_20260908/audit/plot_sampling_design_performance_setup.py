"""Describe the fixed public allocations; never read simulation responses."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'outputs/sampling_design_performance'
OUTPUT = ROOT/'outputs/sampling_design_performance_setup'
METHODS = ('existing_fixed_order', 'greedy_information_order')
BUDGETS = (60, 240, 960)
CONTROLS = ('a', 'r', 'b', 'd', 'h')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    ready = json.loads((SOURCE/'ready.json').read_text(encoding='utf-8'))
    for name in ('public_model.json', 'orders.json'):
        assert sha(SOURCE/name) == ready['input_hashes'][name]
    model = json.loads((SOURCE/'public_model.json').read_text(encoding='utf-8'))
    orders = json.loads((SOURCE/'orders.json').read_text(encoding='utf-8'))
    features = [tuple(map(F, row[1:])) for row in model['features']]
    levels = tuple(F(i,4) for i in range(5))
    counts = {m: {str(n): [[sum(features[k][j] == level for k in orders[m][:n])
                           for level in levels] for j in range(5)] for n in BUDGETS} for m in METHODS}
    assert all(sum(row) == int(n) for by_budget in counts.values() for n, rows in by_budget.items() for row in rows)
    OUTPUT.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'svg.fonttype':'none'})
    fig, axes = plt.subplots(5, 3, figsize=(12, 12), sharex=True, layout='constrained')
    colors = ('#4477AA', '#228833')
    x = np.arange(5)
    for j, symbol in enumerate(CONTROLS):
        for i, n in enumerate(BUDGETS):
            ax = axes[j,i]
            for t, method in enumerate(METHODS):
                ax.bar(x+(t-.5)*.36, counts[method][str(n)][j], width=.34,
                       color=colors[t], label=('Existing fixed design','Information-based design')[t], zorder=3)
            ax.set_ylim(bottom=0)
            ax.set_axisbelow(True)
            ax.grid(axis='y', color='#dddddd', linewidth=.6)
            ax.set_xticks(x, ['0','0.25','0.50','0.75','1.00'])
            if j == 0:
                ax.set_title(f'N = {n}', fontsize=13)
            if i == 0:
                ax.set_ylabel(f'Control ${symbol}$\nNumber of observations')
            if j == 4:
                ax.set_xlabel('Decision level')
    handles, labels = axes[0,0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='outside upper center', ncol=2, frameon=False, fontsize=12)
    fig.savefig(OUTPUT/'sampling_allocations.png', dpi=160)
    fig.savefig(OUTPUT/'sampling_allocations.svg')
    plt.close(fig)
    record = {'role':'Descriptive public sampling allocation; not a performance result',
        'decision_dimensions':5,'levels_per_dimension':5,'candidate_count':3125,
        'levels_exact':list(map(str,levels)),'controls':CONTROLS,'budgets':BUDGETS,
        'marginal_allocation_counts':counts,'new_simulator_calls':0,'raw_response_values_read':0,
        'input_hashes':{n:sha(SOURCE/n) for n in ('public_model.json','orders.json')},
        'source_sha256':sha(__file__), 'figure_sha256':{n:sha(OUTPUT/n) for n in ('sampling_allocations.png','sampling_allocations.svg')}}
    (OUTPUT/'allocation_counts.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'output':str(OUTPUT),'new_simulator_calls':0,'raw_response_values_read':0},ensure_ascii=False))


if __name__ == '__main__':
    main()
