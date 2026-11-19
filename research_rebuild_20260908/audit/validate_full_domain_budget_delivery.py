"""Verify final complete-study evidence and preservation before local delivery."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''): h.update(block)
    return h.hexdigest()


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    source=ROOT/'outputs/full_domain_budget_performance'
    report=ROOT/'outputs/full_domain_budget_summary'
    ready=read(source/'ready.json'); complete=read(source/'complete.json'); summary=read(source/'summary.json')
    audit=read(ROOT/'reviews/full_domain_budget_output_independent_audit.json')
    tests=read(ROOT/'audit/full_domain_budget_pytest_result.json')
    assert complete['status']==summary['status']=='completed' and audit['status']==tests['status']=='passed'
    assert tests['passed']==971
    assert complete['ready_sha256']==sha(source/'ready.json')
    for stem in ('results','summary'):
        assert complete[stem+'_sha256']==sha(source/(stem+'.json'))
    for name,digest in complete['world_artifact_hashes'].items(): assert sha(source/name)==digest,name
    for name,digest in ready['input_hashes'].items(): assert sha(source/name)==digest,name
    for name,digest in ready['predecessor_hashes'].items(): assert sha(ROOT/name)==digest,name
    for name,digest in ready['new_source_hashes'].items():
        assert sha(ROOT/name)==sha(source/'source_snapshot'/name)==digest,name
    for name,digest in tests['source_hashes'].items(): assert sha(ROOT/name)==digest,name
    assert audit['prepared_ready_sha256']==sha(source/'ready.json')
    assert audit['audit_source_sha256']==sha(ROOT/'reviews/audit_full_domain_budget.py')
    assert audit['audit_unresolved_count']==0
    for key,value in {'new_scalar_responses':600000,'new_recommendations':576,'new_statistics_updates':968640,
                      'view_response_reads':968640,'unique_method_key_reads':968640,'repeated_budget_view_reads':0}.items():
        assert summary[key]==value,key
    assert len(summary['cells'])==9 and len(summary['budget_pairs'])==24 and len(summary['primary_tests'])==6
    rows=read(source/'results.json')
    assert len(rows)==576
    for row in rows:
        shard=source/row['world_directory']
        for kind in ('statistics','recommendation'):
            assert sha(shard/row[kind+'_path'])==row[kind+'_sha256']
    assert sum(c['replications'] for c in summary['cells'] if c['method']=='full_domain')==192
    check=read(ROOT/'reviews/full_domain_budget_report_check.json')
    assert check['status'].lower().startswith('pass')
    assert check['check_source_sha256']==sha(ROOT/'reviews/check_full_domain_budget_report.py')
    assert check['audit_sha256']==sha(ROOT/'reviews/full_domain_budget_output_independent_audit.json')
    assert check['results_sha256']==sha(source/'results.json') and check['summary_sha256']==sha(source/'summary.json')
    for name,digest in check['presentation_checks']['report_file_hashes'].items(): assert sha(report/name)==digest,name
    report_complete=read(report/'completion.json')
    assert report_complete['status']=='complete_read_only_presentation'
    for name,digest in report_complete['files'].items(): assert sha(report/name)==digest,name
    provenance=read(report/'provenance.json')
    assert provenance['summary_source_sha256']==sha(ROOT/'audit/summarize_full_domain_budget.py')
    assert provenance['independent_audit_sha256']==sha(ROOT/'reviews/full_domain_budget_output_independent_audit.json')
    for name,digest in provenance['source_hashes'].items(): assert sha(source/name)==digest,name
    assert provenance['new_simulator_calls']==provenance['new_inference_calls']==0
    applicability=read(ROOT/'reviews/full_domain_budget_manuscript_applicability_check.json')
    assert applicability['status']=='passed_scope_and_source_review'
    assert applicability['review_sha256']==sha(ROOT/applicability['review_path'])
    for name,record in applicability['source_records'].items(): assert sha(ROOT/name)==record['sha256'],name
    pre=read(ROOT/'audit/full_domain_budget_preservation_precheck.json')
    preserved={k:v for k,v in pre['file_sha256'].items() if k not in ('README.md','Review_and_Decisions.md')}
    for name,digest in preserved.items(): assert sha(ROOT/name)==digest,name
    prior_archive=ROOT/'deliverables/OR_Research_Continuation_AcceptanceGap_20260910.zip'
    assert sha(prior_archive)=='fcf8e4436d4a7582ed6bf111d20c46fa0b1dcc52b780fb7bb7a3ea5baad6abf4'
    repository=ROOT.parent/'Final_Submission'
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repository,text=True).strip()
    changes=subprocess.check_output(['git','status','--short','--untracked-files=no'],cwd=repository,text=True).splitlines()
    assert head=='0dc83b5cb7465c1d17f3813c62040c0d832203bc' and not changes
    paths={ROOT/name for name in ('README.md','Review_and_Decisions.md','Research_Plan_v3.15.md',
        'Unified_Pipeline_v3.15.md','Progress_20260910_FullDomainBudget.md',
        'audit/validate_full_domain_budget_delivery.py','audit/summarize_full_domain_budget.py',
        'reviews/audit_full_domain_budget.py','reviews/check_full_domain_budget_report.py')}
    for folder in ('research_v3','research_v3/tests','reviews','audit'):
        paths.update(p for p in (ROOT/folder).glob('*full_domain*') if p.is_file()
                     and p.name!='full_domain_budget_delivery_validation.json')
    for folder in (source,report,ROOT/'reviews/full_domain_budget_stream'):
        paths.update(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    record={'status':'passed','completed_at_utc':datetime.now(timezone.utc).isoformat(),'current_plan':'v3.15',
        'study_role':'fresh_noise_paired_no_repeat_full_domain_budget_comparison','full_suite_passed':971,
        'new_scalar_responses':600000,'new_recommendations':576,'new_statistics_updates':968640,
        'world_replication_identities':192,'views_per_identity':3,'full_domain_recommendations':192,
        'new_independent_confirmation_samples':0,'primary_family_size':6,'all_quality_pair_rows':24,
        'actual_risk_grid_entries':sum(r['complete_risk_grid_design_count'] for r in rows),
        'maximum_risk_grid_entries_without_whole_record_abstention':1800000,
        'unsafe_recommendations':sum(r['unsafe'] for r in rows),'empty_recommendations':sum(r['empty'] for r in rows),
        'previous_artifacts_preserved':preserved,'historical_files_preserved':len(preserved),
        'previous_archive_preserved':{'path':prior_archive.relative_to(ROOT).as_posix(),'sha256':sha(prior_archive)},
        'original_repository':{'head':head,'tracked_changes':changes},'file_sha256':files,'bound_current_files':len(files),
        'scientific_manuscript_unchanged':True,'next_study_executed':False,
        'overall_research_goal_achieved':False,'submission_ready':False}
    path=ROOT/'audit/full_domain_budget_delivery_validation.json'
    with path.open('x',encoding='utf-8') as f: json.dump(record,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps({k:record[k] for k in ('status','historical_files_preserved','bound_current_files',
        'new_scalar_responses','new_recommendations','submission_ready')}))


if __name__=='__main__': main()
