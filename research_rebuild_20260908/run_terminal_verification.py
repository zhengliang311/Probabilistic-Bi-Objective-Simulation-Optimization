"""Costed external validation of already frozen development recommendations."""
import os
for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
import argparse
import hashlib
import json
import time
from pathlib import Path
from collections import defaultdict
import numpy as np

from research_v3.mechanisms import public_problem, MechanismEnvironment
from research_v3.decisions import hypervolume
from research_v3.journal import atomic_json
from research_v3.terminal_verification import verify_frozen_recommendations, exact_acceptance

BASE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_recommendation(source, row):
    return source / f"{row['family']}_i{row['instance']}_s{row['seed']}_nNone_shared_dataset" / f"budget_{row['budget']}_{row['method']}_recommendation.json"


def external_seed(online_seed, replicate):
    # Shared across methods/budgets for paired comparisons. Distinct from every
    # online seed 0..3, and distinct between the 120 replicates of one design.
    return 700000 + int(online_seed) * 1000000 + int(replicate)


def summarize(rows):
    groups = defaultdict(list)
    by_method = defaultdict(list)
    for row in rows:
        original = row['original_result']
        groups[(original['family'], original['budget'], original['method'])].append(row)
        by_method[original['method']].append(row)
    table = []
    for (family, budget, method), group in sorted(groups.items()):
        originals = [r['original_result'] for r in group]
        evaluations = [r['post_verification_evaluation'] for r in group]
        table.append({'family': family, 'budget': budget, 'method': method,
            'original_runs': len(group),
            'independent_instances': len(set(r['instance'] for r in originals)),
            'original_any_false_feasible_rate': float(np.mean([r['any_false_feasible'] for r in originals])),
            'verified_any_false_feasible_rate': float(np.mean([r['any_false_feasible'] for r in evaluations])),
            'original_abstention_rate': float(np.mean([r['abstained'] for r in originals])),
            'verified_abstention_rate': float(np.mean([r['abstained'] for r in evaluations])),
            'original_mean_true_feasible_hv': float(np.mean([r['true_feasible_hypervolume'] for r in originals])),
            'verified_mean_true_feasible_hv': float(np.mean([r['true_feasible_hypervolume'] for r in evaluations])),
            'external_raw_calls': sum(r['external_raw_trajectory_calls'] for r in group)})
    costs = {method: {'original_runs': len(group),
                      'external_raw_calls': sum(r['external_raw_trajectory_calls'] for r in group),
                      'original_nominal_learning_budget_sum': sum(r['original_result']['simulation_calls'] for r in group),
                      'failed_external_calls': sum(r['failed_external_calls'] for r in group)}
             for method, group in sorted(by_method.items())}
    return {'groups': table, 'cost_by_method': costs,
            'total_external_raw_trajectory_calls': sum(r['external_raw_trajectory_calls'] for r in rows),
            'total_original_runs': len(rows),
            'total_verified_false_feasible_runs': sum(r['post_verification_evaluation']['any_false_feasible'] for r in rows),
            'total_verified_abstained_runs': sum(r['post_verification_evaluation']['abstained'] for r in rows),
            'dependence_warning': 'methods and budgets share external random streams; seeds within instances are not independent instances; these are descriptive rates, not 576 independent Bernoulli trials'}


def write_report(output, summary, seconds):
    minimum_successes = min(s for s in range(121) if exact_acceptance(s, 120))
    lines = ['# Optional independent terminal validation: development results', '',
        'This experiment permits repeated independent trajectories outside an optimization run. It does not satisfy a prohibition on same-design replication throughout the entire procedure. The original development results and original erroneous recommendations remain unchanged.', '',
        f"The frozen study contains {summary['total_original_runs']} original method/budget runs. Each original design receives exactly 120 additional raw trajectories; the original capacity is 3. The study executed {summary['total_external_raw_trajectory_calls']} external simulator calls in {seconds:.2f} seconds. Costs count every actual call even when paired methods replay the same random scenario.", '',
        f'At least {minimum_successes} successes among 120 are needed to retain a design. The acceptance decision uses the exact binomial upper-tail comparison at p=0.9 and a=0.05/3=1/60; the reported one-sided Clopper–Pearson endpoint is descriptive floating-point output. Only original recommendations can survive, and there is no replacement or refitting.', '',
        '| Family | Budget | Method | Original false recommendation rate | After validation | After-validation abstention | Original feasible HV | After-validation feasible HV | External calls |',
        '|---|---:|---|---:|---:|---:|---:|---:|---:|']
    for r in summary['groups']:
        lines.append(f"| {r['family']} | {r['budget']} | {r['method']} | {r['original_any_false_feasible_rate']:.3f} | {r['verified_any_false_feasible_rate']:.3f} | {r['verified_abstention_rate']:.3f} | {r['original_mean_true_feasible_hv']:.4f} | {r['verified_mean_true_feasible_hv']:.4f} | {r['external_raw_calls']} |")
    lines += ['', '## Conditional coverage argument', '',
        'Let H contain the complete optimization history and freeze R(H), with |R(H)| <= q=3, before validation. For x in R(H), let B_x,1,...,B_x,n be independent conditional on H, each Bernoulli with the original simulator event probability p_x. The external random streams are independent of H. For S_x=sum B_x,j, define L_x=0 when S_x=0 and otherwise the Beta(S_x,n-S_x+1) quantile at a=delta/q. By inversion of the exact binomial upper-tail test, Pr_p(L_x > p_x | H) <= a for every p_x. This is a finite-sample statement and requires no Gaussian response assumption.', '',
        'A retained point with p_x < 0.9 necessarily has L_x >= 0.9 > p_x. Therefore, conditional on H, the probability of retaining any truly infeasible point is at most the sum over x in R(H) of Pr(L_x > p_x | H), which is bounded by |R(H)|*delta/q <= delta=0.05. Taking expectation over H preserves the bound. Independence between different selected designs is unnecessary for this union bound. If a failed call is conservatively coded as event zero, the observed success count cannot exceed the potential complete success count, so monotonic acceptance cannot increase the false-retention probability, provided the potential independent responses exist.', '',
        'The exact implementation compares sum_{k=s}^n binom(n,k)*(9/10)^k*(1/10)^(n-k) <= 1/60 using integer arithmetic. This is equivalent to L_x >= 0.9 and avoids a floating-point decision at a confidence endpoint.', '',
        '## Limits and tradeoffs', '',
        'The 5% bound applies simultaneously to at most three recommendations within one original run. It is not a study-wide 5% statement for all 576 runs, methods, budgets or families. Shared external random streams create deliberate dependence across methods and budgets. Descriptive results must be analyzed with paired instance-level or appropriately clustered procedures; a zero observed error count is not evidence that the true risk is zero.', '',
        'Validation was added after the original development results were opened. It is a new development regime, not independent confirmation, an alteration of the old verdict, or evidence that online probability estimates are calibrated. The selected sets and original error statistics are preserved. Analytic truth is read only after the validation-selected set is written to disk.', '',
        'The original Gaussian and skewed Gaussian-mixture simulators supply raw trajectories. Skewed responses are not replaced by a moment-matched Gaussian. Thus Bernoulli validation covers the modeled event distribution in either family, while saying nothing about real traffic reliability or a misspecified engineering simulator.', '',
        'The procedure can incur up to 360 extra trajectories after a learning budget of 60 or 120. Close-to-boundary feasible designs have limited retention probability, so feasible hypervolume and nonabstention can decrease substantially. It guarantees neither full recovery of the chance-feasible Pareto frontier nor near-optimal portfolio quality. A setting that forbids all external same-design validation must keep the original unverified conclusions.', '',
        '## Cost by original method', '',
        '| Method | Original runs | Nominal learning-budget sum | Additional raw calls | Failed external calls |',
        '|---|---:|---:|---:|---:|']
    for method, r in summary['cost_by_method'].items():
        lines.append(f"| {method} | {r['original_runs']} | {r['original_nominal_learning_budget_sum']} | {r['external_raw_calls']} | {r['failed_external_calls']} |")
    lines += ['', 'The nominal learning-budget sums are method-attributed budgets, not additional physical calls: the fixed-data study shared 8,640 original trajectories. All external calls above were actually executed, with no caching discount.', '']
    (output / 'REPORT.md').write_text('\n'.join(lines), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', default='outputs/fixed_development')
    parser.add_argument('--output', default='outputs/terminal_verification_development')
    parser.add_argument('--allow-independent-external-replication', action='store_true')
    args = parser.parse_args()
    if not args.allow_independent_external_replication:
        raise ValueError('This optional regime requires explicitly permitted external same-design replication')
    source, output = Path(args.source).resolve(), Path(args.output).resolve()
    if output.exists():
        raise ValueError('Use a new output directory; partial external validation is never silently rerun')
    rows = json.loads((source / 'all_results.json').read_text(encoding='utf-8'))
    source_protocol = json.loads((source / 'protocol.json').read_text(encoding='utf-8'))
    if len(rows) != 576 or source_protocol['recommendation_capacity'] != 3 or source_protocol['minimum_probability'] != .9:
        raise ValueError('This study is bound to all 576 frozen development rows, original q=3 and p0=.9')
    if set(r['family'] for r in rows) != {'sparse_aligned', 'homoscedastic', 'skew_tail'}:
        raise ValueError('Original opened families must all be retained')
    mechanism_path = BASE / 'research_v3/mechanisms.py'
    if digest(mechanism_path) != source_protocol['source_hashes']['mechanisms.py']:
        raise ValueError('Simulator changed since original recommendations')
    original_paths = [source_recommendation(source, row) for row in rows]
    frozen_originals = [json.loads(path.read_text(encoding='utf-8')) for path in original_paths]
    problem = public_problem()
    for frozen in frozen_originals:
        indices = frozen['recommended_indices']
        if len(indices) > 3 or len(set(indices)) != len(indices) or problem.keys[indices].tolist() != frozen['recommended_keys']:
            raise ValueError('Original frozen keys or capacity do not match')
    output.mkdir(parents=True)
    protocol = {'evidence_role': 'new_development_extension_after_opened_results',
        'regime': 'optimization_unique_designs_plus_independent_costed_external_same_design_repeats',
        'source': str(source), 'original_all_results_sha256': digest(source / 'all_results.json'),
        'original_protocol_sha256': digest(source / 'protocol.json'),
        'original_recommendation_sha256': {str(p.relative_to(source)): digest(p) for p in original_paths},
        'replications_per_original_design': 120, 'delta_per_original_run': .05,
        'bonferroni_denominator_original_capacity': 3, 'minimum_probability': .9,
        'external_seed_rule': '700000 + online_seed*1000000 + replicate; original simulator SeedSequence([270911,instance,external_seed,index])',
        'cross_method_and_cross_budget_random_streams_paired': True,
        'all_raw_calls_charged_even_when_random_scenarios_match': True,
        'no_candidate_addition_refitting_or_early_stopping': True,
        'original_raw_study_calls': 8640,
        'source_hashes': {p.name: digest(p) for p in [Path(__file__), BASE / 'research_v3/terminal_verification.py', mechanism_path]},
        'partial_failure_policy': 'leave reserved panel and raw records; do not rerun into the same output'}
    atomic_json(output / 'protocol.json', protocol)
    atomic_json(output / 'original_results_snapshot.json', rows)
    results = []
    start = time.perf_counter()
    with (output / 'raw_external_trajectories.jsonl').open('w', encoding='utf-8') as raw_file:
        for ordinal, (original, frozen, path) in enumerate(zip(rows, frozen_originals, original_paths)):
            identifier = f"{original['family']}_i{original['instance']}_s{original['seed']}_n{original['budget']}_{original['method']}"
            sub = output / identifier
            sub.mkdir()
            atomic_json(sub / 'validation_reservation.json', {'original_recommendation_path': str(path),
                'original_recommendation_sha256': digest(path),
                'original_recommended_indices': frozen['recommended_indices'],
                'external_replicate_seeds': [external_seed(original['seed'], rep) for rep in range(120)],
                'reserved_raw_call_slots': 120 * len(frozen['recommended_indices'])})
            environments = [MechanismEnvironment(problem, original['family'], original['instance'], external_seed(original['seed'], rep)) for rep in range(120)]
            def draw(index, replicate):
                return environments[replicate].simulate(index)
            def record(value):
                value = {'original_run': identifier,
                         'external_simulator_seed': external_seed(original['seed'], value['replicate']), **value}
                raw_file.write(json.dumps(value, allow_nan=False) + '\n')
            validated = verify_frozen_recommendations(frozen['recommended_indices'], draw, threshold=problem.threshold, record=record)
            raw_file.flush(); os.fsync(raw_file.fileno())
            validated['verified_recommended_keys'] = problem.keys[validated['verified_recommended_indices']].tolist()
            atomic_json(sub / 'frozen_validation_result.json', validated)
            # Truth is read strictly after the validation decision is persisted.
            truth = MechanismEnvironment(problem, original['family'], original['instance'], 0).evaluator_truth()
            selected = np.array(validated['verified_recommended_indices'], dtype=int)
            feasible = truth['probability'] >= 1 - problem.alpha
            false = ~feasible[selected]
            hv = hypervolume(problem.objectives[selected[~false]], problem.reference)
            evaluation = {'any_false_feasible': bool(np.any(false)), 'false_feasible_count': int(np.sum(false)),
                          'abstained': len(selected) == 0, 'true_feasible_hypervolume': hv,
                          'q_hypervolume_regret': max(0., original['optimal_true_q_hypervolume'] - hv),
                          'worst_probability_shortfall': max(0., max((.9 - truth['probability'][i] for i in selected), default=0.))}
            row = {'original_result': original, 'original_recommendation_sha256': digest(path),
                   **validated, 'post_verification_evaluation': evaluation}
            atomic_json(sub / 'result.json', row)
            results.append(row)
            if (ordinal + 1) % 24 == 0:
                print(json.dumps({'completed_original_runs': ordinal + 1,
                                  'external_calls': sum(r['external_raw_trajectory_calls'] for r in results)}), flush=True)
    summary = summarize(results)
    seconds = time.perf_counter() - start
    summary['wall_seconds'] = seconds
    atomic_json(output / 'all_results.json', results)
    atomic_json(output / 'summary.json', summary)
    write_report(output, summary, seconds)
    if digest(source / 'all_results.json') != protocol['original_all_results_sha256']:
        raise RuntimeError('Original results changed during validation')
    print(json.dumps({'status': 'completed', 'output': str(output),
        'external_calls': summary['total_external_raw_trajectory_calls'],
        'false_feasible_runs': summary['total_verified_false_feasible_runs'],
        'abstained_runs': summary['total_verified_abstained_runs'], 'wall_seconds': seconds}), flush=True)


if __name__ == '__main__':
    main()
