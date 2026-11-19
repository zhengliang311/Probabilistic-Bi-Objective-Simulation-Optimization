"""Verify completed public-design delivery and retention without new inference."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
ORIGINAL='outputs/sampling_design_information/'
RECOVERY='outputs/sampling_design_information_recovered/'
PRESENTATION='outputs/sampling_design_information_summary/'


def read(name): return json.loads((ROOT/name).read_text(encoding='utf-8'))
def sha(name): return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def write(name,value): (ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    previous=read('audit/regression_lr_delivery_validation.json')
    preserved={**previous['previous_artifacts_preserved'],**previous['file_sha256']}
    preserved={n:v for n,v in preserved.items() if n not in ('README.md','Review_and_Decisions.md')}
    for name,value in preserved.items(): assert sha(name)==value,name
    old_archive='deliverables/OR_Research_Continuation_JointLikelihood_20260909.zip'
    old_hash='7baf005717a9ce5e2d5337fb9239fe6f065d6e4dddbc5fff5648ca75145c7776'
    assert sha(old_archive)==old_hash
    audit=read('reviews/sampling_design_output_independent_audit.json')
    assert audit['status']=='passed' and audit['audit_mode']=='recovery-full'
    assert sha('reviews/audit_sampling_design_information.py')==audit['audit_source_sha256']
    assert sha(ORIGINAL+'ready.json')==audit['original_prepared_ready_sha256']
    assert sha(RECOVERY+'ready.json')==audit['prepared_ready_sha256']
    assert sha(ORIGINAL+'failure.json')==audit['retained_failure_sha256']
    assert sha(ORIGINAL+'checkpoint.json')==audit['original_checkpoint_sha256']
    assert sha(ORIGINAL+'started.json')==audit['original_started_sha256']
    assert sha('reviews/sampling_design_pre_execution_audit.json')==audit['original_pre_execution_audit_sha256']
    old_pre=read('reviews/sampling_design_pre_execution_audit.json')
    snapshot='reviews/sampling_design_pre_execution_audit_source_snapshot.py'
    assert sha(snapshot)==old_pre['audit_source_sha256']==audit['original_pre_execution_auditor_snapshot_sha256']
    pre=read('reviews/sampling_design_recovery_pre_execution_audit.json')
    assert pre['status']=='passed' and pre['audit_source_sha256']==audit['audit_source_sha256']
    assert sha('reviews/sampling_design_recovery_pre_execution_audit.json')==audit['pre_execution_audit_sha256']
    for prefix in (ORIGINAL,RECOVERY):
        ready=read(prefix+'ready.json')
        for name,value in ready['new_source_hashes'].items():
            assert sha(name)==sha(prefix+'source_snapshot/'+name)==value,name
        for name,value in ready['input_hashes'].items(): assert sha(prefix+name)==value,name
        for name,value in ready.get('predecessor_hashes',{}).items(): assert sha(name)==value,name
        for name,value in ready.get('inherited_hashes',{}).items(): assert sha(name)==value,name
    for name,value in audit['row_hashes'].items(): assert sha(ORIGINAL+name)==value,name
    for name,value in audit['comparison_hashes'].items(): assert sha(RECOVERY+name)==value,name
    for stem in ('results','summary','started','checkpoint'):
        assert sha(RECOVERY+stem+'.json')==audit[stem+'_sha256']
    for name in ('selected_order.json','selection_steps.jsonl'):
        assert sha(ORIGINAL+name)==audit[name.split('.')[0]+'_sha256']
    for name in ('summary.json','results.json','comparisons','resource_limit.json'):
        assert not (ROOT/ORIGINAL/name).exists(),name
    for name in ('failure.json','resource_limit.json'):
        assert not (ROOT/RECOVERY/name).exists(),name
    expected={'selection_steps_checked':954,'candidate_scores_independently_recomputed':2520945,
        'rows_checked':6,'full_h_entries_checked':18750,'full_ell_entries_checked':18750,
        'cross_method_principal_minors_checked':189,'within_order_principal_minors_checked':252,
        'raw_response_values_parsed':0,'estimated_statistics_read':0,'recommendation_records_read':0,'sampler_calls':0}
    for name,value in expected.items(): assert audit[name]==value,name
    assert audit['production_modules_imported']==[] and audit['original_directory_remains_failed']
    summary=read(RECOVERY+'summary.json');failure=read(ORIGINAL+'failure.json')
    assert summary['counts']==audit['recorded_counts_checked']
    assert summary['new_counts']==audit['recovery_new_counts_checked']
    assert summary['new_counts']['comparisons_completed']==3
    assert all(v==0 for k,v in summary['new_counts'].items() if k!='comparisons_completed')
    assert 0<summary['execution_body_seconds']<1800
    assert summary['previous_execution_body_seconds']==failure['execution_body_seconds']
    assert summary['overall_research_goal_achieved'] is False and summary['submission_ready'] is False
    checks=['reviews/sampling_design_information_independent_check.json',
        'reviews/sampling_design_runner_independent_check.json',
        'reviews/sampling_design_finalizer_independent_check.json',
        'reviews/sampling_design_performance_candidate_numeric_check.json',
        'reviews/sampling_design_report_numeric_check.json',
        'reviews/sampling_design_delivery_text_check.json']
    for name in checks:
        check=read(name)
        expected_status='passed_saved_comparison_and_cost_check' if name.endswith('performance_candidate_numeric_check.json') else 'passed'
        assert check['status']==expected_status,name
        for path,value in check['source_hashes'].items(): assert sha(path)==value,path
    text_check=read('reviews/sampling_design_delivery_text_check.json')
    assert text_check['full_exact_audit_sha256']==sha('reviews/sampling_design_output_independent_audit.json')
    assert text_check['report_numeric_check_sha256']==sha('reviews/sampling_design_report_numeric_check.json')
    candidate=read('reviews/sampling_design_performance_candidate_numeric_check.json')
    assert sha('reviews/sampling_design_performance_candidate.md')==candidate['candidate_document_sha256']
    assert candidate['new_simulator_calls']==candidate['random_generators_called']==candidate['new_recommendations']==0
    tests=read('audit/sampling_design_pytest_result.json')
    assert tests['status']=='passed' and tests['full_suite']['passed']==746
    assert tests['finalization_recovery_tests']['passed']==14 and tests['total_distinct_current_tests_passed']==760
    for name,value in tests['source_hashes'].items(): assert sha(name)==value,name
    for n,up in ((60,54),(240,19),(960,12)):
        comparison=read(RECOVERY+f'comparisons/n{n}.json')
        assert len(comparison['h_pointwise_new_over_old_exact'])==3125
        assert comparison['h_increased_count']==up and comparison['h_equal_count']==0
        assert comparison['h_decreased_count']==3125-up
        assert F(comparison['h_mean_new_over_old_exact'])<1 and F(comparison['h_maximum_new_over_old_exact'])<1
        assert not comparison['covariance_difference_psd'] and len(comparison['principal_minors'])==63
        assert 'mean_exact' not in comparison['h_pointwise_ratio_statistics']
    completion=read(PRESENTATION+'completion.json')
    assert completion['status']=='complete_public_information_presentation'
    assert completion['source_results_sha256']==sha(RECOVERY+'results.json')
    assert completion['rows']==6 and completion['comparisons']==3 and completion['figures_generated']==0
    for name,value in completion['files'].items(): assert sha(PRESENTATION+name)==value,name
    assert read(PRESENTATION+'checked_summary.json')['source_summary']==summary
    original=ROOT.parent/'Final_Submission'
    head=subprocess.run(['git','rev-parse','HEAD'],cwd=original,capture_output=True,text=True,check=True).stdout.strip()
    changes=subprocess.run(['git','status','--short','--untracked-files=no'],cwd=original,capture_output=True,text=True,check=True).stdout
    assert head=='0dc83b5cb7465c1d17f3813c62040c0d832203bc' and not changes.strip()
    names=['README.md','Review_and_Decisions.md','Research_Plan_v3.12.md','Unified_Pipeline_v3.12.md',
        'Progress_20260909_SamplingDesign.md','audit/validate_sampling_design_delivery.py',
        'audit/sampling_design_pytest_result.json','audit/summarize_sampling_design_information.py',
        'reviews/audit_sampling_design_information.py']
    for pattern in ('sampling_design*.md','sampling_design*.json','sampling_design*.py','check_sampling_design*.py'):
        names += [p.relative_to(ROOT).as_posix() for p in (ROOT/'reviews').glob(pattern) if p.is_file()]
    for prefix in (ORIGINAL,RECOVERY,PRESENTATION):
        names += [p.relative_to(ROOT).as_posix() for p in (ROOT/prefix).rglob('*') if p.is_file()]
    names += list(read(ORIGINAL+'ready.json')['new_source_hashes'])
    names += list(read(RECOVERY+'ready.json')['new_source_hashes'])
    report={'status':'passed','updated_at_utc':datetime.now(timezone.utc).isoformat(),'current_plan':'v3.12',
        'study_role':'two_fixed_sequences_public_information_diagnostic','decision_dimensions':5,
        'levels_per_dimension':[5]*5,'design_count':3125,'budgets':[60,240,960],
        'formal_sequences':2,'new_sequence_length':960,'formal_rows':6,'same_budget_comparisons':3,
        'all_candidate_scores_independently_recomputed':2520945,'physical_h_entries_checked':18750,
        'whitened_ell_entries_checked':18750,'new_raw_simulation_calls':0,'new_fits':0,'new_recommendations':0,
        'pytest_distinct_passed':760,'full_suite_passed':746,'new_finalizer_tests_passed':14,
        'original_failure_preserved':failure,'recovery_new_counts':summary['new_counts'],
        'cumulative_execution_body_seconds':summary['execution_body_seconds'],
        'original_repository':{'head':head,'tracked_changes':changes},'scientific_manuscript_unchanged':True,
        'next_performance_experiment_executed':False,'next_planned_unique_response_count':312384,
        'previous_archive_preserved':{'path':old_archive,'sha256':old_hash},
        'previous_artifacts_preserved':preserved,'file_sha256':{n:sha(n) for n in sorted(set(names))},
        'overall_research_goal_achieved':False,'submission_ready':False}
    write('audit/sampling_design_delivery_validation.json',report);write('audit/delivery_validation.json',report)
    print(json.dumps({'status':'passed','previous_files_preserved':len(preserved),'current_files':len(report['file_sha256']),
        'exact_candidate_scores':2520945,'new_raw_calls':0,'pytest_distinct_passed':760,'submission_ready':False}))


if __name__=='__main__': main()
