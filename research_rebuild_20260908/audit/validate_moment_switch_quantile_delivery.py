"""Verify the completed moment/switch numerical study and preserved research."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def verify(base, mapping):
    for name, digest in mapping.items():
        assert sha(base / name) == digest, name


def main():
    output = ROOT / 'audit/moment_switch_quantile_delivery_validation.json'
    if output.exists():
        raise FileExistsError('Final validation already exists')
    source = ROOT / 'outputs/moment_switch_quantile_feasibility'
    report = ROOT / 'outputs/moment_switch_quantile_summary'
    complete = read(source / 'complete.json')
    assert complete['status'] == 'completed' and complete['formal_geometry_executions'] == 2
    verify(source, complete['files'])
    protocol = read(source / 'protocol.json')
    verify(ROOT, protocol['source_hashes'])
    verify(source / 'source_snapshot', protocol['source_hashes'])
    verify(ROOT, protocol['pre_execution_evidence_hashes'])
    verify(ROOT, protocol['previous_artifact_hashes'])
    assert protocol['formal_executions_per_rank'] == 1
    assert protocol['seconds_per_geometry_including_preparation'] == 120
    assert protocol['max_live_leaves_per_geometry'] == 65536
    zero_names = ('new_scalar_responses', 'old_response_values_parsed', 'new_statistical_fits',
                  'new_recommendations', 'new_performance_evaluations', 'real_domain_calibrations',
                  'random_generator_calls')
    for name in zero_names:
        assert complete[name] == protocol[name] == 0, name
    assert protocol['previous_integrals_repeated'] == protocol['new_reference_integrals'] == 0
    tests = read(ROOT / 'audit/moment_switch_quantile_pytest_result.json')
    assert tests['status'] == 'passed' and tests['passed'] == 1031 and tests['exit_code'] == 0
    assert not tests['sources_changed_during_tests']
    assert tests['formal_two_geometry_integrals_executed_by_this_command'] == 0
    verify(ROOT, tests['source_hashes'])
    audit = read(ROOT / 'reviews/moment_switch_quantile_output_independent_audit.json')
    assert str(audit['status']).startswith('passed') and audit['audit_unresolved_count'] == 0
    assert audit['audit_source_sha256'] == sha(ROOT / 'reviews/audit_moment_switch_quantile.py')
    for name in ('complete', 'summary', 'protocol'):
        key = 'source_complete_sha256' if name == 'complete' else name + '_sha256'
        assert audit[key] == sha(source / (name + '.json'))
    verify(source, audit['output_sha256'])
    verify(ROOT, audit['production_source_hashes'])
    node_count = sum(g['nodes_checked'] for g in audit['geometry_checks'])
    assert node_count == 2974
    assert sum(g['conditional_probability_records_checked'] for g in audit['geometry_checks']) == 5 * node_count
    ref = audit['reference_reuse']
    assert ref['conditions_retained'] == 10 and ref['prior_double_order_conditions_completed'] == 7
    assert ref['prior_conditions_unfinished'] == 3 and ref['new_reference_integrals'] == 0
    assert ref['prior_reference_sha256'] == sha(ROOT / ref['prior_reference_path'])
    assert ref['prior_independent_audit_sha256'] == sha(ROOT / 'reviews/directional_quantile_output_independent_audit.json')
    check = read(ROOT / 'reviews/moment_switch_quantile_report_check.json')
    assert str(check['status']).startswith('passed')
    assert check['markdown_numeric_rows_checked'] == 32 and check['probability_endpoints_checked'] == 40
    assert check['saved_new_final_leaf_condition_entries_summed'] == 5 * sum(g['leaf_boxes_checked'] for g in audit['geometry_checks'])
    assert check['saved_old_and_new_history_points_checked'] == 3096
    verify(ROOT, check['source_hashes'])
    next_check = read(ROOT / 'reviews/moment_switch_quantile_next_candidate_check.json')
    assert str(next_check['status']).startswith('passed')
    verify(ROOT, next_check['source_hashes'])
    qa = read(ROOT / 'audit/moment_switch_quantile_visual_qa.json')
    assert qa['status'] == 'passed' and qa['image_sha256'] == sha(report / 'precision_comparison.png')
    summary = read(source / 'summary.json')
    assert summary['status'] == 'completed' and len(summary['geometries']) == 2
    comparison = read(report / 'comparison.json')
    rows = comparison['rows']
    assert len(rows) == len({(r['rank'], r['label']) for r in rows}) == 10
    precision = []
    condition_counts = []
    for rank in (1, 2):
        result = read(source / f'rank{rank}/result.json')
        partition = read(source / f'rank{rank}/partition.json')
        baseline = read(source / f'rank{rank}/baseline.json')
        s = result['final_summary']
        leaves = s['leaf_count']
        assert leaves <= 65536
        assert result['rank'] == rank and result['sample_count'] == result['design_count'] == 9
        assert result['control_variables'] == 1 and result['candidate_levels'] == 9
        assert result['residual_degrees_of_freedom'] == 9 - rank
        assert s['leaf_count'] == s['step_count'] + 1 == leaves
        assert len(partition['nodes']) == 2 * leaves - 1 and len(partition['leaf_ids']) == leaves
        assert result['fold_factor'] == rank
        assert result['represented_original_domain_regions'] == leaves * rank
        assert result['critical_values_exact'][:4] == ['0', '2', '4', '8']
        assert result['critical_values_exact'][4] == baseline['c0_exact']
        assert result['splits_started_before_deadline_and_finished_after'] <= 1
        assert all(t['before_seconds'] < 120 for t in result['timed_split_trace'])
        assert F(s['tail_mass_upper_exact']) <= F(1, 1000000)
        met = F(s['maximum_inside_width_exact']) <= F(1, 10000)
        assert met == s['target_precision_met'] == (result['stop_reason'] == 'precision_target_met')
        precision.append(met)
        condition_counts.append(sum(F(pair[1])-F(pair[0]) <= F(1,10000)
                                    for pair in s['inside_probability_bounds']))
        for name in zero_names:
            assert result[name] == 0
        for row, (c, interval) in zip([r for r in rows if r['rank'] == rank],
                                    zip(result['critical_values_exact'], s['probability_bounds'])):
            assert row['c_exact'] == c and row['new_cdf_bounds_exact'] == interval
            assert row['new_intersects_old']
        # The shared full-domain precision target is distinct from fixed-c coverage.
        assert s['probability_bounds'] == audit['geometry_checks'][rank-1]['production_probability_bounds']
    assert sum(2 * g['leaf_boxes_checked'] - 1 for g in audit['geometry_checks']) == node_count
    assert precision == [True, False] and condition_counts == [5, 3]
    verify(report, read(report / 'completion.json')['files'])
    provenance = read(report / 'provenance.json')
    assert provenance['report_generator_sha256'] == sha(ROOT / 'audit/summarize_moment_switch_quantile.py')
    assert provenance['independent_audit_sha256'] == sha(ROOT / 'reviews/moment_switch_quantile_output_independent_audit.json')
    verify(ROOT, provenance['source_hashes'])
    pre = read(ROOT / 'audit/moment_switch_quantile_preservation_precheck.json')
    assert pre['source_validation_sha256'] == sha(ROOT / pre['source_validation_path'])
    preserved = {name: digest for name, digest in pre['file_sha256'].items()
                 if name not in ('README.md', 'Review_and_Decisions.md')}
    assert len(preserved) == 5730
    verify(ROOT, preserved)
    for record in (pre['previous_archive_preserved'], pre['original_zip']):
        path = Path(record['path'])
        path = path if path.is_absolute() else ROOT / path
        assert sha(path) == record['sha256'] and path.stat().st_size == record['bytes']
    repo = ROOT.parent / 'Final_Submission'
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=repo, text=True).strip()
    changes = subprocess.check_output(['git', 'status', '--short', '--untracked-files=no'], cwd=repo, text=True).splitlines()
    assert head == pre['original_repository']['head'] and not changes
    paths = {ROOT / name for name in ('README.md', 'Review_and_Decisions.md', 'Research_Plan_v3.18.md',
             'Unified_Pipeline_v3.18.md', 'Progress_20260910_MomentSwitchQuantile.md', pre['source_validation_path'])}
    for folder in ('research_v3', 'research_v3/tests', 'reviews', 'audit'):
        for path in (ROOT / folder).glob('*moment_switch*'):
            if path.is_file() and path != output:
                paths.add(path)
            elif path.is_dir():
                paths.update(p for p in path.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    for folder in (source, report):
        paths.update(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}
    record = {
        'status': 'passed', 'current_plan': 'v3.18',
        'completed_at_utc': datetime.now(timezone.utc).isoformat(),
        'study_role': protocol['study_role'], 'full_suite_passed': tests['passed'],
        'formal_geometry_executions': 2, 'probability_evaluations': 10,
        'precision_target_met_by_rank': precision,
        'precision_target_met_condition_counts_by_rank': condition_counts,
        'all_requested_probabilities_retained': True,
        'all_new_nodes_independently_checked': node_count,
        'old_completed_reference_conditions_reused': 7, 'old_unfinished_reference_conditions_retained': 3,
        'new_reference_integrals': 0, **{name: 0 for name in zero_names},
        'previous_artifacts_preserved': preserved, 'historical_files_preserved': len(preserved),
        'previous_archive_preserved': pre['previous_archive_preserved'], 'original_zip': pre['original_zip'],
        'original_repository': {'head': head, 'tracked_changes': changes},
        'file_sha256': files, 'bound_current_files': len(files),
        'scientific_manuscript_unchanged': True,
        'overall_research_goal_achieved': False, 'submission_ready': False, 'next_study_executed': False,
    }
    with output.open('x', encoding='utf-8') as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({k: record[k] for k in ('status', 'full_suite_passed', 'formal_geometry_executions',
          'precision_target_met_by_rank', 'historical_files_preserved', 'bound_current_files', 'submission_ready')}))


if __name__ == '__main__':
    main()
