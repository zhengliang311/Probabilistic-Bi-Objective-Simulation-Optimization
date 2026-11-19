"""Present a completed joint-likelihood comparison using saved records only.

No producer, inference, calibration or sampler is imported. Binomial intervals
are ordinary unadjusted references on the same development observations.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = (60, 240, 960)
RHOS = ('1/2', '4/5', '9/10', '1')
METHODS = ('ellipsoid_and_variance_upper', 'joint_likelihood_region')
SHORT = dict(zip(METHODS, ('椭球与方差上界', '联合似然域')))
LABELS = dict(zip(METHODS, ('Ellipsoid and variance upper bound', 'Joint likelihood region')))
CP = 'ordinary_unadjusted_95_binomial_reference'
COLORS = ('#1261A0', '#D55E00')


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def save(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def inside(root, path):
    root = Path(root).resolve()
    path = Path(path)
    result = (path if path.is_absolute() else root / path).resolve()
    if not result.is_relative_to(root):
        raise ValueError('Path escapes its declared research directory')
    return result


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(a, b, message):
    require(math.isfinite(float(a)) and abs(float(a) - float(b)) <= 2e-10, message)


def identity(row):
    return row['world_index'], row['seed'], row['budget']


def moments(values):
    values = [float(v) for v in values]
    require(values and all(math.isfinite(v) for v in values), 'Invalid descriptive values')
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    return {'count': len(values), 'mean': statistics.fmean(values),
            'sample_standard_deviation': sd,
            'descriptive_standard_error': sd / math.sqrt(len(values)),
            'minimum': min(values), 'maximum': max(values)}


def numeric_record(rec, key):
    """Check compact saved numerical diagnostics, without redoing inference."""
    grid = rec['upper_risk_grid']
    absent = rec['empty_parameter_intersection'] or rec.get('numerical_abstention', False)
    if absent:
        require(not grid and not rec['accepted_keys'] and not rec['recommended_keys'],
                'Whole-run abstention contains a decision or numeric grid')
        return {'identity': list(key), 'grid_available': False,
                'empty_parameter_intersection': rec['empty_parameter_intersection'],
                'numerical_abstention': rec.get('numerical_abstention', False),
                'status': rec['status']}
    require(len(grid) == 3125 and all(type(v) is int for v in grid), 'Incomplete integer risk grid')
    require(rec['accepted_keys'] == [i for i, value in enumerate(grid) if value <= 0],
            'Acceptance differs from the complete upper-risk grid')
    fields = ('lower_risk_grid', 'per_design_gap_grid', 'optimization_converged',
              'evaluations_per_design', 'tangent_counts_per_design')
    require(all(len(rec[f]) == 3125 for f in fields), 'Incomplete optimization diagnostics')
    require(F(rec['risk_quantum_exact']) == F(1, 10**12)
            and F(rec['optimization_tolerance_exact']) == F(1, 10**8)
            and rec['max_evaluations_per_design'] == 12, 'Changed numerical accuracy or resources')
    missing = 0
    for upper, lower, gap, converged, evaluations, tangents in zip(grid, *(rec[f] for f in fields)):
        require(type(converged) is bool and type(evaluations) is int and 1 <= evaluations <= 12
                and type(tangents) is int and 0 <= tangents <= evaluations, 'Invalid numerical count')
        if lower is None:
            missing += 1
            require(gap is None and not converged, 'Missing lower endpoint was reported as converged')
        else:
            require(type(lower) is int and type(gap) is int and gap == upper - lower and gap >= 0,
                    'Quantized optimization gap is inconsistent')
            if converged:
                require(gap <= 10002, 'Converged gap exceeds tolerance plus two rounding units')
    require(rec['missing_finite_lower_count'] == missing
            and rec['nonconverged_design_count'] == rec['optimization_converged'].count(False),
            'Saved convergence count differs from the full domain')
    maximum = rec.get('max_unrounded_gap_exact')
    require((maximum is None) == (missing > 0), 'Unrounded gap omitted without a missing lower endpoint')
    if maximum is not None:
        require(F(maximum) >= 0, 'Negative global optimization gap')
    finite = [g for g in rec['per_design_gap_grid'] if g is not None]
    return {'identity': list(key), 'grid_available': True, 'designs': 3125,
            'converged_designs': rec['optimization_converged'].count(True),
            'nonconverged_designs': rec['nonconverged_design_count'],
            'missing_finite_lower_count': missing,
            'maximum_quantized_gap_exact': None if not finite else str(F(max(finite), 10**12)),
            'max_unrounded_gap_exact': maximum,
            'point_evaluations': sum(rec['evaluations_per_design']),
            'evaluation_count_distribution': dict(Counter(rec['evaluations_per_design'])),
            'tangent_count': sum(rec['tangent_counts_per_design']),
            'empty_parameter_intersection': False, 'numerical_abstention': False,
            'status': rec['status']}


def verify(source):
    require(not (source / 'failure.json').exists(), 'The requested source failed or is incomplete')
    names = ('protocol.json', 'ready.json', 'started.json', 'summary.json', 'results.json',
             'comparison_results.json', 'statistical_inputs.json', 'baseline_results.json',
             'public_model.json', 'calibration.json', 'events.jsonl', 'evaluation_inputs/geometry.json')
    hashes = {name: sha(source / name) for name in names}
    p, ready, summary, new, rows, inputs, baseline, model, geometry = [load(source / name) for name in
        ('protocol.json', 'ready.json', 'summary.json', 'results.json', 'comparison_results.json',
         'statistical_inputs.json', 'baseline_results.json', 'public_model.json', 'evaluation_inputs/geometry.json')]
    require(tuple(p['methods']) == METHODS and tuple(p['budgets']) == BUDGETS
            and tuple(str(F(r)) for r in p['rhos']) == RHOS and p['seeds'] == list(range(64))
            and p['model_rank'] == 6 and p['design_count'] == 3125
            and p['levels_per_dimension'] == [5] * 5 and p['capacity'] == 3
            and F(p['beta']) == F(9, 10) and F(p['delta']) == F(1, 20), 'Changed public comparison')
    require(p['role'] == 'same_family_post_development_selection_LR_comparison'
            and p['compute_workers'] == summary['compute_workers'] == 1, 'Changed scope or serial execution')
    require(load(source / 'started.json')['ready_sha256'] == hashes['ready.json']
            and summary['protocol_sha256'] == hashes['protocol.json']
            and summary['events_sha256'] == hashes['events.jsonl']
            and summary['new_source_hashes'] == p['new_source_hashes'] == ready['new_source_hashes'],
            'Preparation, execution or completion source identity differs')
    for name, digest in ready['input_hashes'].items():
        require(sha(inside(source, name)) == digest, 'Prepared input changed: ' + name)
    for name, digest in ready['new_source_hashes'].items():
        require(sha(inside(source / 'source_snapshot', name)) == digest, 'Executed source changed: ' + name)
    # Historical sources are authenticated by their saved paths, never replaced by current code.
    require(p['predecessor_hashes'] == ready['predecessor_hashes'], 'Predecessor identity differs')
    for name, digest in ready['predecessor_hashes'].items():
        require(sha(inside(ROOT, name)) == digest, 'Historical input changed: ' + name)
    counts = summary['counts']
    require(all(counts[f] == 0 for f in ('raw_response_values_read', 'new_simulator_calls',
                                       'new_independent_confirmation_samples'))
            and all(counts[f] == 576 for f in ('statistical_inputs_submitted', 'statistical_inputs_used', 'new_recommendations'))
            and counts['paths_completed'] == 192 and summary['comparison_records'] == 1152
            and summary['underlying_historical_raw_responses'] == 184320,
            'Incomplete counts or unexpectedly new observations')
    expected = {(w, s, n) for w in range(3) for s in range(64) for n in BUDGETS}
    new_index = {identity(r): r for r in new}; old_index = {identity(r): r for r in baseline}
    input_index = {identity(r): r for r in inputs}
    require(len(new) == len(baseline) == len(inputs) == 576
            and set(new_index) == set(old_index) == set(input_index) == expected, 'Incomplete paired records')
    comparison = {(identity(r), r['method']): r for r in rows}
    require(len(rows) == len(comparison) == 1152
            and set(comparison) == {(k, m) for k in expected for m in METHODS}, 'Incomplete method panel')
    numeric, risk_pairs, rec_ids = [], [], {}
    for key in sorted(expected):
        old, newrow, source_input = old_index[key], new_index[key], input_index[key]
        require(comparison[key, METHODS[1]] == newrow and comparison[key, METHODS[0]] ==
                dict(old, method=METHODS[0], source_role='reused_predecessor_p6_recommendation'),
                'Comparison changed an old or new result')
        oldpath = inside(ROOT, source_input['source_recommendation'])
        newpath = inside(source, newrow['recommendation_path'])
        require(sha(oldpath) == source_input['source_sha256'] == old['recommendation_sha256']
                and sha(newpath) == newrow['recommendation_sha256'], 'Frozen recommendation changed')
        a, b = load(oldpath), load(newpath)
        require(identity(a) == identity(b) == key and b['method'] == METHODS[1]
                and b['public_identity'] == source_input['public_identity'] == model['public_identity'],
                'Recommendation public identity differs')
        for field in ('coefficient_estimate_intervals', 'sse_interval'):
            require(a[field] == b[field] == source_input[field], 'Sufficient-statistic enclosure changed')
        for rec, row in ((a, old), (b, newrow)):
            selected = rec['recommended_keys']
            require(len(selected) <= 3 and len(selected) == len(set(selected))
                    and set(selected) <= set(rec['accepted_keys']) and row['accepted_count'] == len(rec['accepted_keys'])
                    and row['empty'] == (not selected)
                    and row['empty_parameter_intersection'] == rec['empty_parameter_intersection'],
                    'Frozen recommendation/result mismatch')
            require(row.get('numerical_abstention', False) == rec.get('numerical_abstention', False),
                    'Numerical abstention was relabeled')
            close(row['inference_seconds'], rec['inference_seconds'], 'Inference timing differs')
        numeric.append(numeric_record(b, key))
        x, y = a['upper_risk_grid'], b['upper_risk_grid']
        pair = {'identity': list(key), 'old_grid_available': bool(x), 'new_grid_available': bool(y),
                'paired_design_count': 0, 'scope': 'saved_risk_upper_difference; not_confidence_set_containment'}
        if x and y:
            require(len(x) == len(y) == 3125 and F(a['risk_quantum_exact']) == F(b['risk_quantum_exact']) == F(1, 10**12),
                    'Unmatched full-domain quantized risk bounds')
            diff = [v - u for u, v in zip(x, y)]
            pair.update(paired_design_count=3125, decreased=sum(v < 0 for v in diff),
                        equal=diff.count(0), increased=sum(v > 0 for v in diff),
                        minimum_difference_exact=str(F(min(diff), 10**12)),
                        mean_difference_exact=str(F(sum(diff), 3125 * 10**12)),
                        maximum_difference_exact=str(F(max(diff), 10**12)))
        risk_pairs.append(pair)
        rec_ids[(newrow['run_id'], key[2])] = (newpath, newrow['recommendation_sha256'], source_input['source_sha256'])
    # All three saved recommendations of each path must precede its evaluation.
    completed, pending = set(), {}
    for line in (source / 'events.jsonl').read_text(encoding='utf-8-sig').splitlines():
        event = json.loads(line); runid = event['run_id']
        if event['event'] == 'recommendation_saved':
            k = (runid, event['budget']); path, digest, stat_digest = rec_ids[k]
            require(runid not in completed and k not in pending
                    and (not pending or next(iter(pending))[0] == runid)
                    and inside(source, event['path']) == path and event['sha256'] == digest
                    and event['statistic_source_sha256'] == stat_digest, 'Incorrect saved-decision event')
            pending[k] = True
        elif event['event'] == 'run_evaluated':
            require(set(pending) == {(runid, n) for n in BUDGETS} and event['recommendations'] == 3,
                    'Evaluation preceded all three new recommendations')
            completed.add(runid); pending = {}
        else:
            raise ValueError('Unknown execution event')
    require(not pending and len(completed) == 192, 'Incomplete execution sequence')
    cells = {}; descriptive = []
    for cell in summary['cells']:
        w, n, method = cell['world_index'], cell['budget'], cell['method']; k = w, n, method
        require(k not in cells and cell['replications'] == 64, 'Duplicate aggregate cell')
        chosen = [comparison[(w, s, n), method] for s in range(64)]
        for field in ('unsafe', 'empty'):
            require(cell[field]['count'] == sum(r[field] for r in chosen), 'Count differs from all 64 outcomes')
            close(cell[field]['proportion'], cell[field]['count'] / 64, 'Incorrect proportion')
        require(set(cell['success']) == set(RHOS), 'Missing prescribed quality level')
        for rho in RHOS:
            entry = cell['success'][rho]
            require(entry['count'] == sum(r['safe_quality_success'][rho] for r in chosen), 'Quality count differs')
            close(entry['proportion'], entry['count'] / 64, 'Incorrect quality proportion')
        for entry in [cell['unsafe'], cell['empty'], *cell['success'].values()]:
            interval = entry[CP]
            require(len(interval) == 2 and 0 <= interval[0] <= entry['proportion'] <= interval[1] <= 1,
                    'Invalid ordinary binomial reference interval')
        metrics = {f: moments([r[f] for r in chosen]) for f in
                   ('relative_hypervolume', 'feasible_hypervolume_loss', 'accepted_count', 'inference_seconds')}
        for f, values in metrics.items():
            close(cell['mean_' + f], values['mean'], 'Aggregate mean changed')
        for flag in ('empty_parameter_intersection', 'numerical_abstention'):
            require(cell[flag + '_count'] == sum(r.get(flag, False) for r in chosen), 'Abstention aggregate changed')
        descriptive.append({'world_index': w, 'budget': n, 'method': method, 'metrics': metrics,
                            'safe_nonempty_count': sum(not r['unsafe'] and not r['empty'] for r in chosen)})
        cells[k] = cell
    require(set(cells) == {(w, n, m) for w in range(3) for n in BUDGETS for m in METHODS}, 'Missing aggregate cells')
    pairids = set()
    for pair in summary['paired_method_comparisons']:
        w, n, rho = pair['world_index'], pair['budget'], pair['rho']; k = w, n, rho
        require(k not in pairids, 'Duplicate method pair'); pairids.add(k)
        delta = [int(comparison[(w, s, n), METHODS[1]]['safe_quality_success'][rho])
                 - int(comparison[(w, s, n), METHODS[0]]['safe_quality_success'][rho]) for s in range(64)]
        require([pair[f] for f in ('joint_only_success', 'ellipsoid_only_success', 'same')]
                == [delta.count(1), delta.count(-1), delta.count(0)], 'Method pairing differs')
        close(pair['paired_difference'], sum(delta) / 64, 'Method paired difference changed')
    require(pairids == {(w, n, r) for w in range(3) for n in BUDGETS for r in RHOS}, 'Missing 36 method pairs')
    pairids = set()
    for pair in summary['paired_budget_comparisons']:
        w, method, lo, hi, rho = [pair[f] for f in ('world_index', 'method', 'low_budget', 'high_budget', 'rho')]
        k = w, method, lo, hi, rho
        require(k not in pairids, 'Duplicate budget pair'); pairids.add(k)
        delta = [int(comparison[(w, s, hi), method]['safe_quality_success'][rho])
                 - int(comparison[(w, s, lo), method]['safe_quality_success'][rho]) for s in range(64)]
        require([pair[f] for f in ('improved', 'worsened', 'same')]
                == [delta.count(1), delta.count(-1), delta.count(0)], 'Budget pairing differs')
        close(pair['paired_difference'], sum(delta) / 64, 'Budget paired difference changed')
    require(pairids == {(w, m, lo, hi, r) for w in range(3) for m in METHODS
                        for lo, hi in zip(BUDGETS[:-1], BUDGETS[1:]) for r in RHOS}, 'Missing 48 budget pairs')
    numeric_cells = []
    for w in range(3):
        for n in BUDGETS:
            nr = [r for r in numeric if r['identity'][0] == w and r['identity'][2] == n]
            available = [r for r in nr if r['grid_available']]
            rp = [r for r in risk_pairs if r['identity'][0] == w and r['identity'][2] == n]
            paired = [r for r in rp if r['paired_design_count']]
            evaluations = Counter()
            for r in available:
                evaluations.update({int(k): v for k, v in r['evaluation_count_distribution'].items()})
            gaps = [F(r['max_unrounded_gap_exact']) for r in available if r['max_unrounded_gap_exact'] is not None]
            numeric_cells.append({'world_index': w, 'budget': n, 'available_grids': len(available),
                'converged_designs': sum(r['converged_designs'] for r in available),
                'nonconverged_designs': sum(r['nonconverged_designs'] for r in available),
                'missing_finite_lower_count': sum(r['missing_finite_lower_count'] for r in available),
                'maximum_unrounded_gap_on_complete_lower_grids_exact': None if not gaps else str(max(gaps)),
                'grids_missing_a_finite_lower': sum(r['missing_finite_lower_count'] > 0 for r in available),
                'point_evaluations': sum(r['point_evaluations'] for r in available),
                'evaluation_count_distribution': dict(evaluations),
                'tangent_count': sum(r['tangent_count'] for r in available),
                'paired_risk_grids': len(paired), 'paired_design_count': 3125 * len(paired),
                'risk_upper_decreased': sum(r['decreased'] for r in paired),
                'risk_upper_equal': sum(r['equal'] for r in paired),
                'risk_upper_increased': sum(r['increased'] for r in paired),
                'minimum_paired_risk_difference_exact': None if not paired else str(min(F(r['minimum_difference_exact']) for r in paired)),
                'mean_paired_risk_difference_exact': None if not paired else str(sum((F(r['mean_difference_exact']) for r in paired), F(0)) / len(paired)),
                'maximum_paired_risk_difference_exact': None if not paired else str(max(F(r['maximum_difference_exact']) for r in paired))})
    failure_path = ROOT / 'outputs/regression_joint_likelihood/failure.json'
    failed = load(failure_path)
    require(failed['exception'] == 'PermissionError' and 'WinError 5' in failed['message']
            and all(failed['counts'][f] == 0 for f in ('statistical_inputs_submitted', 'statistical_inputs_used',
                                                     'new_recommendations', 'new_simulator_calls', 'inference_seconds')),
            'Initial environment failure scope differs from the declared zero-task failure')
    hashes['initial_environment_failure'] = sha(failure_path)
    return {'protocol': p, 'summary': summary, 'hashes': hashes, 'cells': cells, 'rows': rows,
            'geometry': geometry, 'descriptive': descriptive, 'numeric_records': numeric,
            'numeric_cells': numeric_cells, 'risk_pairs': risk_pairs, 'initial_failure': failed}


def outward(value, places=3, upper=True):
    scale = Decimal(10) ** places
    return format((Decimal(str(value)) * scale).to_integral_value(
        rounding=ROUND_CEILING if upper else ROUND_FLOOR) / scale, f'.{places}f')


def probability(entry):
    lo, hi = entry[CP]
    return f"{entry['count']}/64 [{outward(lo, upper=False)}, {outward(hi)}]"


def figures(output, data):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FixedFormatter
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.titlesize': 11,
                         'legend.fontsize': 9, 'pdf.fonttype': 42, 'savefig.facecolor': 'white'})
    cells = data['cells']; worlds = data['geometry']['worlds']
    def decorate(ax):
        ax.set_xscale('log', base=4); ax.set_xlim(48, 1200); ax.set_ylim(-.025, 1.025)
        ax.xaxis.set_major_locator(FixedLocator(BUDGETS))
        ax.xaxis.set_major_formatter(FixedFormatter([str(n) for n in BUDGETS]))
        ax.set_xlabel('Number of original responses, N'); ax.grid(alpha=.22)
    fig, axes = plt.subplots(2, 3, figsize=(12, 7.2), sharex=True, sharey=True)
    for i, rho in enumerate(('4/5', '9/10')):
        for w in range(3):
            ax = axes[i, w]
            for j, method in enumerate(METHODS):
                entries = [cells[w, n, method]['success'][rho] for n in BUDGETS]
                y = [e['proportion'] for e in entries]
                err = [[max(0, p - e[CP][0]) for p, e in zip(y, entries)],
                       [max(0, e[CP][1] - p) for p, e in zip(y, entries)]]
                ax.errorbar([n * (.965 if j == 0 else 1.035) for n in BUDGETS], y, yerr=err,
                            color=COLORS[j], marker=('o', 's')[j], capsize=3, label=LABELS[method])
            decorate(ax)
            ax.set_title(rf"$\theta={float(F(worlds[w]['theta'])):.2f},\ v={float(F(worlds[w]['variance'])):.1f}$; $\rho={float(F(rho)):.1f}$")
            if w == 0: ax.set_ylabel('Observed safe quality success proportion')
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(.5, .05), ncol=2, frameon=False)
    fig.suptitle('Gaussian regression: joint likelihood inference and budget', y=.975, fontsize=13)
    fig.text(.5, .015, 'Same development observations; 64 paired paths per condition.\nOrdinary 95% Clopper-Pearson reference intervals, unadjusted for method selection.', ha='center', fontsize=9)
    fig.subplots_adjust(left=.085, right=.99, top=.905, bottom=.20, hspace=.40, wspace=.15)
    for ext in ('png', 'pdf'): fig.savefig(output / ('safe_quality_budget.' + ext), dpi=200)
    plt.close(fig)
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.4), sharey=True)
    for w, ax in enumerate(axes):
        for j, method in enumerate(METHODS):
            ax.plot(BUDGETS, [cells[w, n, method]['mean_relative_hypervolume'] for n in BUDGETS],
                    color=COLORS[j], marker=('o', 's')[j], label=LABELS[method])
        ax.axhline(0, color='#555555', linestyle=':', label='Common zero-observation reference')
        decorate(ax)
        ax.set_title(rf"$\theta={float(F(worlds[w]['theta'])):.2f},\ v={float(F(worlds[w]['variance'])):.1f}$")
    axes[0].set_ylabel('Mean feasible hypervolume\nrelative to the optimum')
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', bbox_to_anchor=(.5, .06), ncol=2, frameon=False)
    fig.suptitle('Feasible recommendation quality, including all outcomes', y=.98, fontsize=13)
    fig.text(.5, .015, 'Same development observations; descriptive means, not independent confirmation.', ha='center', fontsize=9)
    fig.subplots_adjust(left=.085, right=.99, top=.85, bottom=.32, wspace=.15)
    for ext in ('png', 'pdf'): fig.savefig(output / ('feasible_hypervolume_budget.' + ext), dpi=200)
    plt.close(fig)


def report(data):
    s = data['summary']; c = s['counts']
    cells = sorted(s['cells'], key=lambda x: (x['world_index'], x['budget'], METHODS.index(x['method'])))
    descriptions = {(r['world_index'], r['budget'], r['method']): r for r in data['descriptive']}
    historical_seconds = sum(r['inference_seconds'] for r in data['rows'] if r['method'] == METHODS[0])
    lines = ['# 联合似然推断：同开发数据的固定预算比较', '',
        '**本报告不是新增独立确认。** 方法在先前开发结果后选择；两方法复用同一批观测及相同预算前缀。所有世界与种子共用同一条预定采样顺序，64次是噪声重复，不是64条设计序列。完整保留18格、每格64条路径、四个质量目标、36项方法配对和48项相邻预算配对。', '',
        '五个决策变量各五值，共3125个设计；N=60/240/960分别占1.92%/7.68%/30.72%，同一路径每个设计至多一次。两方法均未知六个均值系数和方差倍率，公开相同基函数、相对尺度、确定性双目标、截距[-.7,-.2]和v∈[.5,1.6]。两者零观测安全组合的HV均为0。', '',
        f"底层历史数据为184320条响应、192条路径。本轮复用{c['statistical_inputs_used']}条已审外向统计量，生成{c['new_recommendations']}条联合似然推荐，另复用576条历史p6推荐，共1152条比较记录。正式原响应值读取{c['raw_response_values_read']}，新模拟调用{c['new_simulator_calls']}，新独立确认样本{c['new_independent_confirmation_samples']}。方法和嵌套预算不能再乘入独立样本数。", '',
        '首次三进程启动遇到WinError 5权限错误：提交任务0、完成推断0、推荐0、模拟0，该失败原样保留。随后只将执行方式改为单进程串行，在新的目录重新准备；统计方法、每设计最多12次可靠点评价和1e-8精度目标均未改变。', '',
        f"成功串行执行使用{s['compute_workers']}个worker；准备{s['preparation_seconds']:.3f}秒，执行主体墙钟{s['wall_seconds']:.3f}秒，新推断逐推荐耗时合计{c['inference_seconds']:.3f}秒，评价{c['evaluation_seconds']:.3f}秒。历史基线保存的推断耗时合计{historical_seconds:.3f}秒，属于之前运行，不是本轮重算。执行主体计时包含数值计算、保存和评价，不含启动前来源摘要复查；未将elapsed时间称为测得CPU时间或受控性能对比。", '',
        '## 完整安全质量结果', '',
        '每格为成功次数/64及保存的普通未调整双侧95% Clopper–Pearson参考区间（`ordinary_unadjusted_95_binomial_reference`）。显示端点向外三位；它们不是可靠数值证明，也不是事后选择调整或跨世界/预算/方法的同时区间。成功要求非空、所有推荐均真实可行且可行HV≥rho H0。', '',
        '| 世界 | N | 方法 | rho=.5 | rho=.8 | rho=.9 | rho=1 |', '|---:|---:|---|---|---|---|---|']
    for cell in cells:
        values = ' | '.join(probability(cell['success'][r]) for r in RHOS)
        lines.append(f"| {cell['world_index']} | {cell['budget']} | {SHORT[cell['method']]} | {values} |")
    lines += ['', '![Safe quality across budgets](safe_quality_budget.png)', '',
        '图展示rho=.8/.9，四个目标完整列于上表。横轴微移仅用于区分方法。', '',
        '## 安全、空推荐及质量损失', '',
        '| 世界 | N | 方法 | 不安全/64 | 不安全率单侧95%参考上端 | 空推荐/64 | 安全非空/64 | 参数交集空/64 | 数值弃权/64 | 平均可行HV/H0 ± 样本SD | 平均HV损失 | 平均接受数 | 推断秒/次 |',
        '|---:|---:|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|']
    for cell in cells:
        d = descriptions[cell['world_index'], cell['budget'], cell['method']]
        m = d['metrics']['relative_hypervolume']
        lines.append(f"| {cell['world_index']} | {cell['budget']} | {SHORT[cell['method']]} | {cell['unsafe']['count']} | {outward(cell['unsafe']['ordinary_unadjusted_one_sided_95_upper'], 6)} | {cell['empty']['count']} | {d['safe_nonempty_count']} | {cell['empty_parameter_intersection_count']} | {cell['numerical_abstention_count']} | {m['mean']:.6f} ± {m['sample_standard_deviation']:.6f} | {cell['mean_feasible_hypervolume_loss']:.6f} | {cell['mean_accepted_count']:.3f} | {cell['mean_inference_seconds']:.5f} |")
    lines += ['', '![Feasible hypervolume](feasible_hypervolume_budget.png)', '',
        '空推荐保留为HV=0；若某推荐含不安全设计，其剩余可行HV不能将该次结果改判为安全成功。参数交集已证空与SSE等数值原因弃权分别列出。描述性标准误和范围保存在JSON，不赋予选择后置信含义。', '',
        '## 联合似然的全域数值诊断', '',
        '| 世界 | N | 完整网格/64 | 收敛设计数 | 未达精度设计数 | 缺有限下端设计数 | 最大未量化间隙（完整下端网格） | 缺下端网格数 | 可靠点求值总数 | 切线总数 |',
        '|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|']
    for r in data['numeric_cells']:
        gap = r['maximum_unrounded_gap_on_complete_lower_grids_exact']
        gaptext = 'NA' if gap is None else f'{float(F(gap)):.7g}'
        lines.append(f"| {r['world_index']} | {r['budget']} | {r['available_grids']} | {r['converged_designs']} | {r['nonconverged_designs']} | {r['missing_finite_lower_count']} | {gaptext} | {r['grids_missing_a_finite_lower']} | {r['point_evaluations']} | {r['tangent_count']} |")
    lines += ['', '停止目标是每设计未量化全局上、下界差≤1e-8；上下端以1e-12向外量化后，显示间隙可能额外增大不足2e-12。资源耗尽仍保留有效上端和未收敛标志；只要可靠上端≤0仍可接受，不能把未收敛自动改成数学失败。缺少共同可行点下端记为缺失，不填0。JSON保留每推荐诊断与每格1至12次求值分布；完整逐设计数组仍在原推荐文件，未作候选截取。', '',
        '## 同设计风险上端变化', '',
        '差值为新方法减历史椭球方法的保存风险上端，仅比较两者均有完整网格的同世界/种子/N记录；不填补缺失网格。以下是数值上端的变化，不是两个置信域具有包含关系的证明，也不预设任何方法逐点占优。', '',
        '| 世界 | N | 配对网格/64 | 配对设计数 | 上端下降 | 相等 | 上升 | 差值最小/均值/最大 |',
        '|---:|---:|---:|---:|---:|---:|---:|---|']
    for r in data['numeric_cells']:
        diffs = [r[f'{name}_paired_risk_difference_exact'] for name in ('minimum', 'mean', 'maximum')]
        text = '/'.join('NA' if v is None else f'{float(F(v)):.7g}' for v in diffs)
        lines.append(f"| {r['world_index']} | {r['budget']} | {r['paired_risk_grids']} | {r['paired_design_count']} | {r['risk_upper_decreased']} | {r['risk_upper_equal']} | {r['risk_upper_increased']} | {text} |")
    lines += ['', '## 完整方法配对', '', '| 世界 | N | rho | 仅联合似然成功 | 仅椭球成功 | 相同结局 | 配对比例差 |',
              '|---:|---:|---:|---:|---:|---:|---:|']
    for r in s['paired_method_comparisons']:
        lines.append(f"| {r['world_index']} | {r['budget']} | {float(F(r['rho'])):g} | {r['joint_only_success']} | {r['ellipsoid_only_success']} | {r['same']} | {r['paired_difference']:.6f} |")
    lines += ['', '## 完整相邻预算配对', '', '| 世界 | 方法 | N变化 | rho | 新增成功 | 丧失成功 | 相同结局 | 配对比例差 |',
              '|---:|---|---|---:|---:|---:|---:|---:|']
    for r in s['paired_budget_comparisons']:
        lines.append(f"| {r['world_index']} | {SHORT[r['method']]} | {r['low_budget']}→{r['high_budget']} | {float(F(r['rho'])):g} | {r['improved']} | {r['worsened']} | {r['same']} | {r['paired_difference']:.6f} |")
    lines += ['', '## 适用范围', '',
        '- 比较两种同一正确p6线性Gaussian模型、相同先验和固定N下的置信构造。历史方法使用覆盖至少.975的均值椭球和覆盖至少.975的方差上界，联合覆盖由并集界至少.95；新方法校准联合似然枢轴，使覆盖至少.95。并非一个方法的置信域自动包含另一个。',
        '- delta=.05的理论要求正确理想Gaussian、公开相对尺度、响应无关固定设计和事先指定的单个N及规则；不提供任意停止、全部三个预算联合或方法事后选择的覆盖保证。报告中的普通参考区间不替代这些条件。',
        '- 保存的定向区间包围历史binary64响应所定义的精确WLS统计；有限伪随机输出不因此等同理想实数Gaussian。优化可靠包络与历史统计审查不能消除模型失配。',
        '- 这是有限公开基函数的系数与方差倍率未知问题；未知稀疏结构、未知异方差形状、随机双目标和真实工程响应成本仍未验证。标准似然推断和数值优化工具不作为首创结论。',
        '- 两种方法同时改变联合置信域的几何与校准，观察到的差异不能全部归因于均值与方差联动这一单一因素。',
        '- 本整理步骤未新增模拟、拟合、分布校准或事件积分；此前推断准备已实际进行了新方法的有限样本校准，不能把整理步骤的零调用误说成整个研究没有校准。所有不利结果保留。三个固定世界及当前预算不是广泛代表性或充足性保证，未声称完成Operations Research投稿。', '']
    return '\n'.join(lines)


def run(input_path, output_path):
    source, output = inside(ROOT, input_path), inside(ROOT, output_path)
    require(source.is_dir(), 'Input directory does not exist')
    if output.exists(): raise FileExistsError('Refusing to overwrite ' + str(output))
    require(output != ROOT and not output.is_relative_to(source) and not source.is_relative_to(output),
            'Input and new output must be disjoint research directories')
    data = verify(source)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'source_snapshot').mkdir()
    shutil.copyfile(__file__, output / 'source_snapshot/summarize_regression_lr.py')
    (output / 'saved_inputs').mkdir()
    for name in ('protocol.json', 'ready.json', 'summary.json'):
        shutil.copyfile(source / name, output / 'saved_inputs' / name)
    save(output / 'provenance.json', {'input_directory': str(source), 'input_hashes': data['hashes'],
        'formatter_sha256': sha(__file__), 'executed_producer_hashes': data['summary']['new_source_hashes'],
        'retained_result_rows': 1152, 'retained_cells': 18, 'retained_rhos': list(RHOS),
        'paired_method_rows': 36, 'paired_budget_rows': 48, 'complete_seed_sets_checked': True,
        'decision_before_evaluation_log_checked': True, 'ordinary_CP_intervals': 'saved references; not recalibrated',
        'raw_response_values_read': 0, 'historical_event_file_bytes_hashed_only': True,
        'new_simulator_calls': 0, 'new_response_draws': 0, 'new_fits': 0,
        'new_calibrations': 0, 'new_event_integrals': 0, 'new_independent_confirmation_samples': 0,
        'scope': 'same_development_observations; no_selection_adjustment_or_independent_confirmation',
        'numerical_check_scope': 'saved grid/count/gap consistency, not a second proof of risk bounds',
        'environment': {'python': sys.version}})
    save(output / 'checked_summary.json', data['summary'])
    save(output / 'descriptive_statistics.json', data['descriptive'])
    save(output / 'paired_method_comparisons.json', data['summary']['paired_method_comparisons'])
    save(output / 'paired_budget_comparisons.json', data['summary']['paired_budget_comparisons'])
    save(output / 'numerical_diagnostics.json', {'cells': data['numeric_cells'], 'records': data['numeric_records']})
    save(output / 'paired_risk_upper_differences.json', data['risk_pairs'])
    save(output / 'initial_environment_failure.json', data['initial_failure'])
    (output / 'REPORT.md').write_text(report(data), encoding='utf-8')
    figures(output, data)
    files = {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob('*')) if p.is_file()}
    save(output / 'completion.json', {'status': 'complete_descriptive_same_data_presentation',
        'files': files, 'source_results_sha256': data['hashes']['results.json'],
        'new_simulator_calls': 0, 'comparison_records': 1152})
    return {'status': 'complete', 'output': str(output), 'rows': 1152, 'cells': 18,
            'method_pairs': 36, 'budget_pairs': 48, 'new_simulator_calls': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('outputs/regression_joint_likelihood_serial'))
    parser.add_argument('--output', type=Path, default=Path('outputs/regression_joint_likelihood_summary'))
    args = parser.parse_args()
    print(json.dumps(run(args.input, args.output), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
