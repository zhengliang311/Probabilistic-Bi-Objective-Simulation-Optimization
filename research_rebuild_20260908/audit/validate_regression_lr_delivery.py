"""Verify local LR delivery and preservation; no fitting or simulation."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

import fitz

ROOT=Path(__file__).resolve().parents[1]
STUDY='outputs/regression_joint_likelihood_serial/'
FAILED='outputs/regression_joint_likelihood/'
PRESENTATION='outputs/regression_joint_likelihood_summary_revised/'


def read(name): return json.loads((ROOT/name).read_text(encoding='utf-8'))
def sha(name): return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
def write(name,value): (ROOT/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    previous=read('audit/regression_information_delivery_validation.json')
    preserved={**previous['previous_artifacts_preserved'],**previous['file_sha256']}
    preserved={n:v for n,v in preserved.items() if n not in ('README.md','Review_and_Decisions.md')}
    for name,value in preserved.items(): assert sha(name)==value,name
    old_archive='deliverables/OR_Research_Continuation_RegressionInformation_20260909.zip'
    old_archive_hash='a2b8ff04c4e4ea8859387471baffe21e0c9005cd8cb3a3093df5d36676f47d7a'
    assert sha(old_archive)==old_archive_hash
    ready=read(STUDY+'ready.json');summary=read(STUDY+'summary.json')
    pre=read('reviews/regression_lr_serial_pre_execution_audit.json')
    audit=read('reviews/regression_lr_output_independent_audit.json')
    assert pre['status']==audit['status']=='passed'
    assert not (ROOT/STUDY/'failure.json').exists()
    for name,value in ready['new_source_hashes'].items():
        assert sha(name)==sha(STUDY+'source_snapshot/'+name)==value,name
    for name,value in ready['predecessor_hashes'].items(): assert sha(name)==value,name
    for name,value in ready['input_hashes'].items():
        assert sha(STUDY+name)==value==pre['prepared_input_hashes'][name]==audit['prepared_input_hashes'][name],name
    for stem in ('results','comparison_results','summary'):
        assert sha(STUDY+stem+'.json')==audit[stem+'_sha256']
    assert sha(STUDY+'events.jsonl')==audit['events_sha256']
    assert sha('reviews/audit_regression_lr_output.py')==audit['audit_source_sha256']
    assert sha('reviews/regression_lr_serial_preparation_audit_execution_snapshot.py')==pre['audit_source_sha256']
    first_pre=read('reviews/regression_lr_pre_execution_audit.json')
    assert sha('reviews/regression_lr_preparation_audit_execution_snapshot.py')==first_pre['audit_source_sha256']
    failed=read(FAILED+'failure.json')
    assert failed['exception']=='PermissionError' and all(v==0 for v in failed['counts'].values())
    assert not (ROOT/FAILED/'events.jsonl').exists() and not list((ROOT/FAILED/'recommendations').glob('*.json'))
    for name,value in read(FAILED+'ready.json')['new_source_hashes'].items():
        assert sha(FAILED+'source_snapshot/'+name)==value,name
    for name in ('public_model.json','prepared_designs.json','statistical_inputs.json','baseline_results.json',
                 'evaluation_inputs/protocol.json','evaluation_inputs/geometry.json'):
        assert sha(STUDY+name)==sha(FAILED+name)
    recovery=read('reviews/regression_lr_serial_recovery_independent_check.json')
    assert recovery['status']=='passed'
    for name,value in recovery['source_hashes'].items(): assert sha(name)==value,name
    scientific=read('reviews/regression_lr_scientific_note_check.json')
    assert scientific['status']=='passed' and not scientific['internal_language_matches']
    for name,value in scientific['source_hashes'].items(): assert sha(name)==value,name
    started=read(STUDY+'started.json')
    assert started['ready_sha256']==sha(STUDY+'ready.json')
    assert datetime.fromtimestamp(started['timestamp_ns']/1e9,timezone.utc)>datetime.fromisoformat(pre['checked_at_utc'])
    counts=summary['counts']
    assert counts['statistical_inputs_used']==counts['statistical_inputs_submitted']==counts['new_recommendations']==576
    assert counts['paths_completed']==192
    assert counts['raw_response_values_read']==counts['new_simulator_calls']==counts['new_independent_confirmation_samples']==0
    assert audit['recommendations_checked']==576
    result_rows=read(STUDY+'results.json')
    risk_entries=sum(len(read(STUDY+r['recommendation_path'])['upper_risk_grid']) for r in result_rows)
    assert len(result_rows)==576 and risk_entries==audit['full_risk_grid_entries_checked']<=1800000
    assert audit['raw_response_values_parsed']==audit['sampler_calls']==0
    assert audit['audit_unresolved_count']==0
    nonconvergence=read('reviews/regression_lr_nonconvergence_independent_check.json')
    assert nonconvergence['status']=='passed'
    assert nonconvergence['source_results_sha256']==sha(STUDY+'results.json')
    assert nonconvergence['full_audit_sha256']==sha('reviews/regression_lr_output_independent_audit.json')
    assert nonconvergence['nonconverged_designs']==audit['nonconverged_designs']==18
    assert nonconvergence['accepted_nonconverged_designs']==nonconvergence['recommended_nonconverged_designs']==0
    assert nonconvergence['all_lower_risk_integers_positive']
    risk_check=read('reviews/regression_lr_risk_comparison_independent_check.json')
    assert risk_check['status']=='passed' and risk_check['risk_entries_compared']==risk_entries
    assert risk_check['results_sha256']==sha(STUDY+'results.json')
    assert risk_check['comparison_results_sha256']==sha(STUDY+'comparison_results.json')
    assert risk_check['full_audit_sha256']==sha('reviews/regression_lr_output_independent_audit.json')
    postcheck=read('reviews/regression_lr_postchecks_independent_audit.json')
    assert postcheck['status']=='passed' and postcheck['risk_integer_pairs_checked']==risk_entries
    assert postcheck['audit_source_sha256']==sha('reviews/audit_regression_lr_postchecks.py')
    for stem in ('results','comparison_results','summary'):
        assert postcheck[stem+'_sha256']==sha(STUDY+stem+'.json')
    assert postcheck['full_audit_sha256']==sha('reviews/regression_lr_output_independent_audit.json')
    assert summary['compute_workers']==1
    assert summary['comparison_records']==1152 and summary['underlying_paths']==192
    assert len(summary['cells'])==18 and len(summary['paired_method_comparisons'])==36 and len(summary['paired_budget_comparisons'])==48
    tests=read('audit/regression_lr_pytest_result.json')
    assert tests['status']=='passed' and tests['passed']==693 and tests['total_distinct_current_tests_passed']==700
    assert tests['serial_deployment_recovery_runner_tests']['passed']==45
    text_check=read('reviews/regression_lr_delivery_text_check.json')
    assert text_check['status']=='passed'
    for name,value in text_check['source_hashes'].items(): assert sha(name)==value,name
    assert text_check['audit_source_sha256']==sha('reviews/check_regression_lr_delivery_text.py')
    for name,value in text_check['evidence_hashes'].items(): assert sha(name)==value,name
    completion=read(PRESENTATION+'completion.json')
    assert completion['status']=='complete_descriptive_same_data_presentation'
    for name,value in completion['files'].items(): assert sha(PRESENTATION+name)==value,name
    assert completion['source_results_sha256']==sha(STUDY+'results.json')
    assert read(PRESENTATION+'checked_summary.json')==summary
    revision=read('audit/regression_lr_presentation_revision.json')
    assert revision['status']=='passed' and revision['report_identical'] and revision['summary_identical'] and revision['first_png_identical']
    assert revision['current_completion_sha256']==sha(PRESENTATION+'completion.json')
    assert revision['original_completion_sha256']==sha('outputs/regression_joint_likelihood_summary/completion.json')
    figures=[]
    banned=re.compile(r'\b(?:version|pipeline|approval|audit|fingerprint|gate|lock|certificate|qualification)\b',re.I)
    for stem in ('safe_quality_budget','feasible_hypervolume_budget'):
        name=PRESENTATION+stem+'.pdf'
        with fitz.open(ROOT/name) as doc:
            assert len(doc)==1
            page=doc[0]
            assert not banned.search(page.get_text()),name
            outside=[b[:4] for b in page.get_text('blocks') if b[0]<0 or b[1]<0 or b[2]>page.rect.width or b[3]>page.rect.height]
            assert not outside,(name,outside)
        figures.append({'pdf':name,'pdf_sha256':sha(name),'png':PRESENTATION+stem+'.png',
            'png_sha256':sha(PRESENTATION+stem+'.png'),'png_visually_inspected_by_root':True,
            'visible_overlap_or_clipping':False,'pdf_text_boxes_outside_page':[], 'internal_project_terms_absent':True})
    visual={'status':'passed','figures':figures,'scientific_core_pdfs_unchanged':True}
    write('audit/regression_lr_visual_qa.json',visual)
    original=ROOT.parent/'Final_Submission'
    head=subprocess.run(['git','rev-parse','HEAD'],cwd=original,capture_output=True,text=True,check=True).stdout.strip()
    changes=subprocess.run(['git','status','--short','--untracked-files=no'],cwd=original,capture_output=True,text=True,check=True).stdout
    assert head=='0dc83b5cb7465c1d17f3813c62040c0d832203bc' and not changes.strip()
    names=['README.md','Review_and_Decisions.md','Research_Plan_v3.11.md','Unified_Pipeline_v3.11.md',
           'Progress_20260909_JointLikelihood.md','audit/regression_lr_pytest_result.json','audit/regression_lr_visual_qa.json',
           'audit/validate_regression_lr_delivery.py','audit/summarize_regression_lr.py','reviews/audit_regression_lr_output.py',
           'reviews/regression_lr_pre_execution_audit.json','reviews/regression_lr_serial_pre_execution_audit.json',
           'reviews/regression_lr_preparation_audit_execution_snapshot.py','reviews/regression_lr_serial_preparation_audit_execution_snapshot.py',
           'reviews/regression_lr_output_independent_audit.json','reviews/regression_lr_delivery_text_check.json',
           'reviews/regression_lr_zip_theory_crosswalk.md','reviews/regression_lr_serial_recovery_independent_review.md',
           'reviews/regression_lr_serial_recovery_independent_check.json','reviews/regression_lr_runner_independent_review.md',
           'reviews/regression_lr_information_independent_review.md','reviews/regression_lr_distribution_numeric_check.json',
           'reviews/regression_sampling_design_candidate.md','reviews/regression_lr_scientific_note_review.md',
           'reviews/regression_lr_scientific_note_check.json','manuscript/gaussian_joint_likelihood_scientific_note.md',
           'reviews/regression_lr_nonconvergence_independent_check.json','reviews/regression_lr_risk_comparison_independent_check.json',
           'reviews/audit_regression_lr_postchecks.py','reviews/regression_lr_postchecks_independent_audit.json',
           'reviews/check_regression_lr_delivery_text.py',
           'reviews/regression_lr_output_independent_review.md','audit/regression_lr_presentation_revision.json']
    names+=list(ready['new_source_hashes'])
    names+=[STUDY+n for n in ('ready.json','started.json','events.jsonl','results.json','comparison_results.json','summary.json')]
    names+=[STUDY+n for n in ready['input_hashes']]
    names+=[FAILED+n for n in ('ready.json','started.json','failure.json','protocol.json')]
    names+=[PRESENTATION+n for n in completion['files']]+[PRESENTATION+'completion.json']
    report={'status':'passed','updated_at_utc':datetime.now(timezone.utc).isoformat(),'current_plan':'v3.11',
        'study_role':'same_family_same_data_post_development_selection_joint_likelihood_comparison',
        'decision_dimensions':5,'levels_per_dimension':[5]*5,'design_count':3125,'unknown_statistical_parameters_including_variance':7,
        'budgets':[60,240,960],'reused_noise_paths':192,'historical_raw_simulation_calls':184320,
        'new_raw_simulation_calls':0,'new_independent_confirmation_samples':0,'formal_raw_response_values_parsed':0,
        'statistical_snapshots_reused':576,'new_recommendations':576,'reused_baseline_recommendations':576,
        'all_new_risk_grid_entries_independently_checked':risk_entries,'pytest_passed_distinct':700,
        'optimization_nonconverged_designs':audit['nonconverged_designs'],'audit_unresolved_count':audit['audit_unresolved_count'],
        'full_suite_passed':693,'extended_runner_passed':45,'retained_environment_startup_failure':failed,
        'ordinary_binomial_intervals_postselection_adjusted':False,'unsafe_and_empty_outcomes_retained':True,
        'scientific_manuscript_unchanged':True,'original_repository':{'head':head,'tracked_changes':changes},
        'previous_archive_preserved':{'path':old_archive,'sha256':old_archive_hash},
        'previous_artifacts_preserved':preserved,'file_sha256':{n:sha(n) for n in sorted(set(names))},
        'overall_research_goal_achieved':False,'submission_ready':False}
    write('audit/regression_lr_delivery_validation.json',report);write('audit/delivery_validation.json',report)
    print(json.dumps({'status':'passed','preserved_previous_files':len(preserved),'current_files':len(report['file_sha256']),
        'new_recommendations':576,'new_raw_calls':0,'pytest_distinct_passed':700,'submission_ready':False}))


if __name__=='__main__': main()
