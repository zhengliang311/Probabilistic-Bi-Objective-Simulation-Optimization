"""Validate the completed diagnosis and preservation of prior research."""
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
    source = ROOT/'outputs/acceptance_gap_diagnostic'
    summary = read(source/'summary.json')
    completion = read(source/'complete.json')
    audit = read(ROOT/'reviews/acceptance_gap_output_independent_audit.json')
    tests = read(ROOT/'audit/acceptance_gap_pytest_result.json')
    assert completion['status'] == 'completed' and audit['status'] == tests['status'] == 'passed'
    assert tests['passed'] == 871
    assert audit['audit_unresolved_count'] == audit['diagnostic_unresolved_fixed_points'] == 0
    assert audit['audit_source_sha256'] == sha(ROOT/'reviews/audit_acceptance_gap_diagnostic.py')
    assert audit['diagnostic_complete_sha256'] == sha(source/'complete.json')
    assert audit['diagnostic_output_sha256'] == completion['output_sha256']
    for name,digest in completion['output_sha256'].items():
        assert sha(source/name) == digest, name
    for name,digest in completion['source_hashes'].items():
        assert sha(ROOT/name) == sha(source/'source_snapshot'/name) == digest, name
    for name,digest in tests['source_hashes'].items():
        assert sha(ROOT/name) == digest, name
    core_review = read(ROOT/'reviews/acceptance_gap_core_mathematical_review_check.json')
    report_review = read(ROOT/'reviews/acceptance_gap_report_check.json')
    interpretation = read(ROOT/'reviews/acceptance_gap_results_interpretation_check.json')
    assert core_review['status'] == 'PASS' and not core_review['blocking_findings']
    assert report_review['status'] == 'passed' and report_review['exact_design_summary_groups_checked'] == 54
    assert report_review['check_source_sha256'] == sha(ROOT/'reviews/check_acceptance_gap_report.py')
    assert interpretation['status'] == 'PASS_saved_result_arithmetic'
    assert interpretation['rows_checked'] == 3456 and interpretation['portfolios_checked'] == 1152
    for review in (core_review,report_review,interpretation):
        for name,digest in review['source_hashes'].items():
            assert sha(ROOT/name) == digest, name
    provenance = read(source/'provenance.json')
    for name,record in provenance['input_files'].items():
        assert sha(ROOT/name) == record['sha256'], name
    assert summary['design_checks'] == 3456 and summary['portfolio_records'] == 1152
    assert len(summary['cells']) == 18 and summary['optimizer_consistency_violations'] == 0
    assert summary['new_fixed_point_arithmetic_evaluations'] == 3456
    assert summary['risk_classification_counts'] == dict(accepted=18,positive_lower=3438,cross_zero=0,missing_lower=0)
    assert summary['all_witness_accepted_count'] == 1
    assert all(provenance[k] == 0 for k in ('new_scalar_responses','raw_response_values_parsed',
                                          'new_fits','new_recommendations','new_variance_searches'))
    precheck = read(ROOT/'audit/acceptance_gap_preservation_precheck.json')
    preserved = dict(precheck['file_sha256'])
    for name in ('README.md','Review_and_Decisions.md'):
        preserved.pop(name)
    for name,digest in preserved.items():
        assert sha(ROOT/name) == digest, name
    prior_archive = ROOT/'deliverables/OR_Research_Continuation_SamplingPerformance_20260910.zip'
    assert sha(prior_archive) == '16489e59960c068d23b076e0b7a21f80bc67253bc9743c4e3c7fb286a6ec049a'
    repository = ROOT.parent/'Final_Submission'
    head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=repository,text=True).strip()
    changes = subprocess.check_output(['git','status','--short','--untracked-files=no'],cwd=repository,text=True).splitlines()
    assert head == '0dc83b5cb7465c1d17f3813c62040c0d832203bc' and not changes
    report = ROOT/'outputs/acceptance_gap_summary'
    report_source = read(report/'provenance.json')
    assert report_source['source_complete_sha256'] == sha(source/'complete.json')
    assert report_source['independent_audit_sha256'] == sha(ROOT/'reviews/acceptance_gap_output_independent_audit.json')
    for name,digest in report_source['output_sha256'].items():
        assert sha(report/name) == digest, name
    paths = {ROOT/name for name in ('README.md','Review_and_Decisions.md','Research_Plan_v3.14.md',
        'Unified_Pipeline_v3.14.md','Progress_20260910_AcceptanceGap.md',
        'research_v3/acceptance_gap_diagnostic.py','research_v3/run_acceptance_gap_diagnostic.py',
        'research_v3/tests/test_acceptance_gap_diagnostic.py','research_v3/tests/test_acceptance_gap_diagnostic_runner.py',
        'reviews/audit_acceptance_gap_diagnostic.py','audit/summarize_acceptance_gap_diagnostic.py',
        'audit/validate_acceptance_gap_delivery.py')}
    for directory in ('reviews','audit'):
        paths.update(p for p in (ROOT/directory).glob('acceptance_gap*') if p.is_file())
        paths.update(p for p in (ROOT/directory).glob('check_acceptance_gap*') if p.is_file())
    for folder in (source,report):
        paths.update(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    record = {'status':'passed','completed_at_utc':datetime.now(timezone.utc).isoformat(),
        'current_plan':'v3.14','study_role':'post_hoc_fixed_portfolio_acceptance_diagnosis',
        'full_suite_passed':871,'design_checks':3456,'existing_recommendations':1152,
        'new_fixed_point_arithmetic_evaluations':3456,'new_scalar_responses':0,'new_recommendations':0,
        'new_fits':0,'new_variance_searches':0,'new_independent_confirmation_samples':0,
        'risk_classification_counts':summary['risk_classification_counts'],
        'all_witness_accepted_count':1,'optimizer_consistency_violations':0,
        'prior_unsafe_recommendations_retained':2,'prior_empty_recommendations_retained':240,
        'previous_artifacts_preserved':preserved,'historical_files_preserved':len(preserved),
        'previous_archive_preserved':{'path':prior_archive.relative_to(ROOT).as_posix(),'sha256':sha(prior_archive)},
        'original_repository':{'head':head,'tracked_changes':changes},
        'file_sha256':files,'bound_current_files':len(files),
        'scientific_manuscript_unchanged':True,'next_study_executed':False,
        'overall_research_goal_achieved':False,'submission_ready':False}
    path = ROOT/'audit/acceptance_gap_delivery_validation.json'
    with path.open('x',encoding='utf-8') as handle:
        json.dump(record,handle,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps({'status':'passed','historical_files_preserved':len(preserved),
        'bound_current_files':len(files),'new_scalar_responses':0,'submission_ready':False}))


if __name__ == '__main__':
    main()
