"""Bind completed research artifacts and preserve all historical evidence."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    source = ROOT/'outputs/sampling_design_performance'
    ready, summary, completion = (read(source/name) for name in ('ready.json','summary.json','complete.json'))
    audit = read(ROOT/'reviews/sampling_design_performance_output_independent_audit.json')
    tests = read(ROOT/'audit/sampling_design_performance_pytest_result.json')
    assert completion['status'] == summary['status'] == 'completed'
    assert audit['status'] == tests['status'] == 'passed' and tests['passed'] == 818
    assert audit['audit_unresolved_count'] == 0 and audit['recommendations_checked'] == 1152
    for stem in ('results','summary'):
        assert sha(source/(stem+'.json')) == completion[stem+'_sha256'] == audit[stem+'_sha256']
    for folder, hashes in ((ROOT,ready['predecessor_hashes']), (ROOT,ready['new_source_hashes']),
                            (source/'source_snapshot',ready['new_source_hashes']), (source,ready['input_hashes'])):
        for name, digest in hashes.items():
            assert sha(folder/name) == digest, name
    assert summary['new_scalar_responses'] == audit['raw_response_values_parsed'] == 312384
    assert len(summary['primary_rho_09_tests']) == 9
    assert all(t['p_two_sided_exact'] == t['holm_adjusted_p_exact'] == '1'
               and not t['reject_familywise_05'] for t in summary['primary_rho_09_tests'])
    interpretation = read(ROOT/'reviews/sampling_design_performance_results_interpretation_check.json')
    numerical = read(ROOT/'reviews/sampling_design_performance_numerical_status_review.json')
    assert interpretation['status'] == 'PASS'
    assert [interpretation[k] for k in ('checked_records','checked_cells','checked_method_pairs',
            'checked_budget_pairs','checked_primary_tests')] == [1152,18,36,48,9]
    assert numerical['status'] == 'passed_saved_status_consistency'
    assert numerical['counts']['nonconverged_design_count'] == 22
    assert numerical['counts']['nonconverged_accepted_designs'] == 0
    assert numerical['counts']['nonconverged_recommended_designs'] == 0
    for review in (interpretation,numerical):
        for name, digest in review['source_hashes'].items():
            assert sha(ROOT/name) == digest, name
    for name, digest in numerical['recommendation_hashes'].items():
        assert sha(source/name) == digest, name
    previous = read(ROOT/'audit/sampling_design_delivery_validation.json')
    preserved = previous['previous_artifacts_preserved'] | previous['file_sha256']
    for name in ('README.md','Review_and_Decisions.md'):
        preserved.pop(name, None)
    for name, digest in preserved.items():
        assert sha(ROOT/name) == digest, name
    old_archive = 'deliverables/OR_Research_Continuation_SamplingDesign_20260909.zip'
    old_digest = '58ffbb2f60adbe010b834485147d1ad3cade0c068fd11557cd7a342f33414496'
    assert sha(ROOT/old_archive) == old_digest
    repository = ROOT.parent/'Final_Submission'
    git_head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=repository,text=True).strip()
    tracked = subprocess.check_output(['git','status','--short','--untracked-files=no'],cwd=repository,text=True).splitlines()
    assert git_head == '0dc83b5cb7465c1d17f3813c62040c0d832203bc' and tracked == []
    paths = {ROOT/name for name in ('README.md','Review_and_Decisions.md','Research_Plan_v3.13.md',
        'Unified_Pipeline_v3.13.md','Progress_20260910_SamplingPerformance.md',
        'research_v3/sampling_design_performance.py','research_v3/run_sampling_design_performance.py',
        'research_v3/tests/test_sampling_design_performance.py','research_v3/tests/test_sampling_design_performance_runner.py',
        'reviews/audit_sampling_design_performance.py','reviews/check_sampling_design_performance_statistics.py',
        'audit/summarize_sampling_design_performance.py','audit/plot_sampling_design_performance_setup.py',
        'audit/validate_sampling_design_performance_delivery.py','audit/sampling_design_performance_pytest_result.json',
        'audit/sampling_design_performance_preservation_precheck.json')}
    for pattern in ('sampling_design_performance*','sampling_design_allocation*','sampling_design_acceptance_gap*',
                    'high_quality_acceptance_gap*','check_sampling_design_performance*'):
        paths.update(p for p in (ROOT/'reviews').glob(pattern) if p.is_file())
    for folder in (ROOT/'outputs').glob('sampling_design_performance*'):
        if folder.is_dir():
            paths.update(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    paths.update(p for p in (ROOT/'reviews/sampling_design_performance_stream').rglob('*') if p.is_file())
    files = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    cells = summary['cells']
    record = {'status':'passed','completed_at_utc':datetime.now(timezone.utc).isoformat(),
        'current_plan':'v3.13','study_role':'fresh_noise_fixed_sampling_design_comparison',
        'decision_dimensions':5,'levels_per_dimension':[5]*5,'design_count':3125,'budgets':[60,240,960],
        'worlds':3,'replications_per_world':64,'new_scalar_responses':312384,'new_recommendations':1152,
        'new_statistics_updates':368640,'view_response_reads':483840,'repeated_budget_view_reads':115200,
        'new_independent_confirmation_samples':0,'full_suite_passed':818,
        'audit_unresolved':0,'full_risk_grid_entries_checked':audit['full_risk_grid_entries_checked'],
        'primary_exact_pvalues':['1']*9,'primary_holm_adjusted_pvalues':['1']*9,
        'unsafe_recommendations':sum(c['unsafe']['count'] for c in cells),
        'empty_recommendations_by_method':{m:sum(c['empty']['count'] for c in cells if c['method']==m)
            for m in ('existing_fixed_order','greedy_information_order')},
        'nonconverged_designs':audit['numerical_totals']['nonconverged_designs'],
        'world_body_seconds':summary['world_body_seconds'],
        'observed_execution_span_seconds':summary['observed_execution_span_seconds'],
        'original_repository':{'head':git_head,'tracked_changes':tracked},
        'previous_archive_preserved':{'path':old_archive,'sha256':old_digest},
        'previous_artifacts_preserved':preserved,'historical_files_preserved':len(preserved),
        'updated_current_entry_files':['README.md','Review_and_Decisions.md'],
        'file_sha256':files,'bound_current_files':len(files),
        'scientific_manuscript_unchanged':True,'next_diagnostic_executed':False,
        'overall_research_goal_achieved':False,'submission_ready':False}
    path = ROOT/'audit/sampling_design_performance_delivery_validation.json'
    with path.open('x',encoding='utf-8') as handle:
        json.dump(record,handle,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps({'status':'passed','historical_files_preserved':len(preserved),
        'bound_current_files':len(files),'new_scalar_responses':312384,'submission_ready':False}))


if __name__ == '__main__':
    main()
