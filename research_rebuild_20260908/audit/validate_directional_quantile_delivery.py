"""Verify completed deterministic study, presentation, and preserved history."""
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
        for block in iter(lambda: handle.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    output = ROOT/'audit/directional_quantile_delivery_validation.json'
    if output.exists():
        raise FileExistsError('Final validation already exists')
    source = ROOT/'outputs/directional_quantile_feasibility'
    report = ROOT/'outputs/directional_quantile_summary'
    complete = read(source/'complete.json')
    assert complete['status']=='completed' and complete['formal_geometry_executions']==2
    for name,digest in complete['files'].items():
        assert sha(source/name)==digest, name
    protocol = read(source/'protocol.json')
    for name,digest in protocol['source_hashes'].items():
        assert sha(ROOT/name)==sha(source/'source_snapshot'/name)==digest, name
    for name,digest in protocol['pre_execution_evidence_hashes'].items():
        assert sha(ROOT/name)==digest, name
    zero_names = ('new_scalar_responses','old_response_values_parsed','new_statistical_fits',
                  'new_recommendations','new_performance_evaluations','real_domain_calibrations','random_generator_calls')
    for name in zero_names:
        assert complete[name]==protocol[name]==0, name
    tests = read(ROOT/'audit/directional_quantile_pytest_result.json')
    assert tests['status']=='passed' and tests['passed']>=981 and tests['exit_code']==0
    for name,digest in tests['source_hashes'].items():
        assert sha(ROOT/name)==digest, name
    audit = read(ROOT/'reviews/directional_quantile_output_independent_audit.json')
    check = read(ROOT/'reviews/directional_quantile_report_check.json')
    assert str(audit['status']).startswith('passed') and str(check['status']).startswith('passed')
    assert audit['audit_source_sha256']==sha(ROOT/'reviews/audit_directional_quantile_numeric.py')
    assert audit['source_complete_sha256']==sha(source/'complete.json')
    assert audit['summary_sha256']==sha(source/'summary.json')
    assert audit['reference_conditions_retained']==10 and not audit['reference_discrepancies']
    assert audit['reference_sha256']==sha(ROOT/audit['reference_path'])
    assert check['checker_sha256']==sha(ROOT/'reviews/check_directional_quantile_report.py')
    for name,digest in check['source_hashes'].items():
        assert sha(ROOT/name)==digest,name
    next_check = read(ROOT/'reviews/directional_quantile_refinement_candidate_check.json')
    assert str(next_check['status']).startswith('passed')
    for name,digest in next_check['source_hashes'].items():
        assert sha(ROOT/name)==digest,name
    qa = read(ROOT/'audit/directional_quantile_visual_qa.json')
    assert qa['status']=='passed' and qa['image_sha256']==sha(report/'coverage_and_precision.png')
    summary = read(source/'summary.json')
    assert summary['status']=='completed' and len(summary['geometries'])==2
    rows = read(report/'probabilities.json')
    assert len(rows)==10 and len({(r['rank'],r['label']) for r in rows})==10
    precision = []
    for rank in (1,2):
        result = read(source/f'rank{rank}/result.json')
        partition = read(source/f'rank{rank}/partition.json')
        baseline = read(source/f'rank{rank}/baseline.json')
        s = result['final_summary']
        assert result['rank']==rank and result['sample_count']==9
        assert result['residual_degrees_of_freedom']==9-rank
        assert s['leaf_count']==s['step_count']+1<=65536
        assert len(partition['nodes'])==2*s['leaf_count']-1
        assert len(partition['leaf_ids'])==s['leaf_count']
        assert result['critical_values_exact'][:4]==['0','2','4','8']
        assert result['critical_values_exact'][4]==baseline['c0_exact']
        assert result['splits_started_before_deadline_and_finished_after']<=1
        assert all(t['before_seconds']<120 for t in result['timed_split_trace'])
        assert F(s['tail_mass_upper_exact'])<=F(1,1000000)
        met = F(s['maximum_inside_width_exact'])<=F(1,10000)
        assert met==s['target_precision_met']==(result['stop_reason']=='precision_target_met')
        precision.append(met)
        for row,(c,interval) in zip([r for r in rows if r['rank']==rank],
                                  zip(result['critical_values_exact'],s['probability_bounds'])):
            assert row['c_exact']==c and row['cdf_bounds_exact']==interval
            assert row['integral_confirms_at_least_95_percent']==(F(interval[0])>=F(19,20))
    report_complete = read(report/'completion.json')
    for name,digest in report_complete['files'].items():
        assert sha(report/name)==digest, name
    provenance = read(report/'provenance.json')
    assert provenance['report_generator_sha256']==sha(ROOT/'audit/summarize_directional_quantile.py')
    assert provenance['independent_audit_sha256']==sha(ROOT/'reviews/directional_quantile_output_independent_audit.json')
    for name,digest in provenance['source_hashes'].items():
        assert sha(ROOT/name)==digest, name
    pre = read(ROOT/'audit/directional_quantile_preservation_precheck.json')
    preserved = {name:digest for name,digest in pre['file_sha256'].items()
                 if name not in ('README.md','Review_and_Decisions.md')}
    for name,digest in preserved.items():
        assert sha(ROOT/name)==digest, name
    for record in (pre['previous_archive_preserved'],pre['original_zip']):
        path = Path(record['path'])
        path = path if path.is_absolute() else ROOT/path
        assert sha(path)==record['sha256'] and path.stat().st_size==record['bytes']
    repo = ROOT.parent/'Final_Submission'
    head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
    changes = subprocess.check_output(['git','status','--short','--untracked-files=no'],cwd=repo,text=True).splitlines()
    assert head==pre['original_repository']['head'] and not changes
    paths = {ROOT/name for name in ('README.md','Review_and_Decisions.md','Research_Plan_v3.16.md',
                                   'Unified_Pipeline_v3.16.md','Progress_20260910_DirectionalQuantile.md')}
    for folder in ('research_v3','research_v3/tests','reviews','audit'):
        paths.update(p for p in (ROOT/folder).glob('*directional*')
                     if p.is_file() and p!=output)
        if folder=='reviews':
            for directory in (ROOT/folder).glob('*directional*'):
                if directory.is_dir():
                    paths.update(p for p in directory.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    for folder in (source,report,ROOT/'reviews/directional_quantile_audit_artifacts'):
        if folder.exists():
            paths.update(p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files = {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)}
    record = {
        'status':'passed', 'current_plan':'v3.16',
        'completed_at_utc':datetime.now(timezone.utc).isoformat(),
        'study_role':'deterministic_directional_quantile_numerical_feasibility',
        'full_suite_passed':tests['passed'], 'formal_geometry_executions':2,
        'probability_evaluations':10, 'all_requested_probabilities_retained':True,
        'precision_target_met_by_rank':precision,
        **{name:0 for name in zero_names},
        'previous_artifacts_preserved':preserved, 'historical_files_preserved':len(preserved),
        'previous_archive_preserved':pre['previous_archive_preserved'],
        'original_repository':{'head':head,'tracked_changes':changes},
        'file_sha256':files,'bound_current_files':len(files),
        'scientific_manuscript_unchanged':True,
        'overall_research_goal_achieved':False,'submission_ready':False,
        'next_study_executed':False,
    }
    with output.open('x',encoding='utf-8') as handle:
        json.dump(record,handle,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps({k:record[k] for k in ('status','full_suite_passed','formal_geometry_executions',
          'precision_target_met_by_rank','historical_files_preserved','bound_current_files','submission_ready')}))


if __name__=='__main__':
    main()
