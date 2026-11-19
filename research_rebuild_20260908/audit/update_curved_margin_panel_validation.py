"""Validate the completed fixed study, scientific text, and final local delivery."""
from datetime import datetime,timezone
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json
import re
import subprocess
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
STUDY='outputs/curved_margin_fixed_panel/'


def read(path):
    return json.loads((ROOT/path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def write(path,data):
    (ROOT/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def run():
    now=datetime.now(timezone.utc).isoformat()
    previous=read('audit/curved_margin_delivery_validation.json')
    excluded={'README.md','Review_and_Decisions.md',
              'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf'}
    preserved={p:h for p,h in previous['file_sha256'].items() if p not in excluded}
    for p,h in preserved.items():assert sha(p)==h,p
    previous_tex=read('audit/curved_margin_manuscript_source_check.json')['source_sha256']
    wrappers={'manuscript/main_scientific_core.tex','manuscript/electronic_companion_scientific_core.tex'}
    for p,h in previous_tex.items():
        if p not in wrappers:assert sha(p)==h,p
    tests=read('audit/curved_margin_panel_pytest_result.json')
    assert tests['passed']==291 and tests['new_targeted_tests_passed']==28 and tests['exit_code']==0
    numeric=read('reviews/curved_margin_panel_numeric_audit.json')
    provenance=read('reviews/curved_margin_panel_provenance_audit.json')
    manuscript=read('reviews/curved_margin_panel_manuscript_check.json')
    for report in (numeric,provenance,manuscript):
        assert report['status'].lower() in ('pass','passed')
    results=read(STUDY+'results.json'); summary=read(STUDY+'summary.json')
    assert len(results)==summary['rows']==240
    for report in (summary,numeric,provenance):assert report['results_sha256']==sha(STUDY+'results.json')
    for p,h in manuscript['source_hashes'].items():assert sha(p)==h,p
    assert manuscript['presentation_source_sha256']==sha('audit/summarize_curved_margin_panel.py')
    positive=[r for r in results if r['integral_evaluated']]
    assert len(positive)==147 and len(results)-len(positive)==93
    assert summary['actual_integration_calls']==summary['unique_integrals']==126
    assert summary['reused_integral_rows']==21 and summary['converged_unique_integrals']==126
    assert summary['total_unique_final_leaves']==numeric['leaves_checked']==8710
    assert numeric['priority_splits_replayed']==8584
    assert all(2*F(r['curve_event_probability_interval'][1])<F(r['comparison']['old_full_event_probability_interval'][0]) for r in positive)
    assert all(r['quality_status']=='proven_not_satisfied' and r['integral_id'] is None and F(r['safe_success_lower_exact'])==0 for r in results if not r['integral_evaluated'])
    source_manifest=read(STUDY+'source_manifest.json')
    for item in source_manifest['current']+source_manifest['historical']:
        assert sha(STUDY+item['snapshot_path'])==item['sha256']
    for item in source_manifest['current']:assert sha(item['source_path'])==item['sha256']
    assert len(source_manifest['current'])==35 and len(source_manifest['historical'])==21
    protocol=read(STUDY+'protocol.json')
    assert protocol['source_manifest_sha256']==sha(STUDY+'source_manifest.json')
    assert protocol['new_simulation_calls']==summary['new_simulation_calls']==0
    assert protocol['observed_response_files_read']==summary['observed_response_files_read']==[]
    build=read('audit/manuscript_build_results.json')
    assert len(build)==8 and all(r['returncode']==0 for r in build)
    pages={}
    for r in read('audit/pdf_visual_qa/render_results.json'):
        stem=r['document'];pages[stem]=len(PdfReader(ROOT/'outputs/pdf_core'/(stem+'.pdf')).pages)
        assert r['rendered_pages']==pages[stem] and not r['empty_text_pages']
        log=(ROOT/'outputs/pdf_core'/(stem+'.log')).read_text(encoding='utf-8',errors='replace')
        assert not any(term in log for term in ('Overfull','undefined','LaTeX Warning','natbib Warning'))
    assert pages=={'main_scientific_core':23,'electronic_companion_scientific_core':23}
    old_qa=read('audit/curved_margin_visual_qa.json')
    image_hashes={p.relative_to(ROOT).as_posix():sha(p.relative_to(ROOT)) for p in sorted((ROOT/'audit/pdf_visual_qa').glob('*/page-*.png'))}
    same=[p for p,h in image_hashes.items() if old_qa['final_page_sha256'].get(p)==h]
    changed=[p for p in image_hashes if p not in same]
    inspected={f'audit/pdf_visual_qa/main_scientific_core/page-{i:02}.png' for i in range(17,24)}
    inspected|={f'audit/pdf_visual_qa/electronic_companion_scientific_core/page-{i:02}.png' for i in range(20,24)}
    assert len(same)==35 and set(changed)==inspected and len(image_hashes)==46
    qa={'checked_at_utc':now,'compiled_pages':pages,'rendered_pages':46,'visual_coverage_pages':46,
        'unchanged_pages_with_prior_visual_inspection':35,'newly_inspected_pages':11,
        'prior_visual_record':'audit/curved_margin_visual_qa.json',
        'method':'35 rendered PNGs match the prior visually checked pages byte for byte. Root inspected all 11 changed pages in four contact sheets, then main page 17 and EC pages 21/22 individually at original render resolution.',
        'changed_or_added_pages':changed,'unchanged_pages':same,'final_page_sha256':image_hashes,
        'clipping_or_overlap':False,'unreadable_or_missing_symbols':False}
    write('audit/curved_margin_panel_visual_qa.json',qa)
    forbidden=re.compile(r'\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock|gate)\b|版本门|审批|流水线|证书记录|资格阶段|指纹',re.I)
    tex=sorted((ROOT/'manuscript').glob('*.tex'))
    for p in tex:assert not forbidden.search(p.read_text(encoding='utf-8')),p
    scientific={'checked_at_utc':now,'scientific_tex_files':len(tex),'internal_project_vocabulary_occurrences':0,
        'source_sha256':{p.relative_to(ROOT).as_posix():sha(p.relative_to(ROOT)) for p in tex},
        'compiled_pages':pages,'visual_coverage_pages':46,'eight_build_steps_passed':True,
        'undefined_references':False,'overfull_boxes':False,
        'independent_manuscript_check':'reviews/curved_margin_panel_manuscript_check.json'}
    write('audit/curved_margin_panel_manuscript_source_check.json',scientific)
    repository=ROOT.parent/'Final_Submission'
    tracked=subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=repository,text=True)
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repository,text=True).strip()
    assert not tracked.strip() and head=='0dc83b5cb7465c1d17f3813c62040c0d832203bc'
    for new,old in [('audit/previous_delivery_validation_curved_margin.json','audit/delivery_validation.json'),
                    ('audit/previous_manuscript_core_status_curved_margin.json','audit/manuscript_core_status.json')]:
        if not (ROOT/new).exists():(ROOT/new).write_bytes((ROOT/old).read_bytes())
    status=read('audit/manuscript_core_status.json')
    status['updated_at_utc']=now
    status['files']=sorted(set(status['files']+list(manuscript['source_hashes'])))
    status['validation'].update(current_compiled_pages={'main':23,'electronic_companion':23,'electronic_companion_not_longer_than_main':True},
        rendered_pages=46,render_visual_qa=qa['method'],source_check_report='audit/curved_margin_panel_manuscript_source_check.json')
    status['journal_arrangement']['curved_margin_fixed_results']='Main text gives all twelve world-budget group summaries and the strict conservatism result; EC retains every one of the 240 conditions.'
    status['theory_attribution']['curved_margin_fixed_results']='A fixed analytical evaluation of sufficient conditions for an unchanged algorithm. All 147 evaluated curved events have less than half the probability of their corresponding full coverage-and-attainment events.'
    write('audit/manuscript_core_status.json',status)
    paths=['Research_Plan_v3.7.md','Unified_Pipeline_v3.7.md','Progress_20260909_CurvedMarginPanel.md',
           'README.md','Review_and_Decisions.md','research_v3/run_curved_margin_panel.py',
           'research_v3/curved_margin_geometry.py','research_v3/tests/test_curved_margin_panel.py',
           'reviews/curved_margin_panel_implementation_review.md','reviews/curved_margin_panel_numeric_review.md',
           'reviews/curved_margin_panel_numeric_audit.json','reviews/curved_margin_panel_provenance_audit.json',
           'reviews/curved_margin_panel_manuscript_check.json','reviews/full_recommendation_law_candidate.md',
           'reviews/curved_margin_panel_provenance_review.md','reviews/full_recommendation_law_candidate_review.md',
           'audit/summarize_curved_margin_panel.py','audit/update_curved_margin_panel_validation.py',
           STUDY+'protocol.json',STUDY+'source_manifest.json',STUDY+'results.json',STUDY+'summary.json',STUDY+'quantile_records.json',
           'outputs/curved_margin_panel_summary/comparison_summary.json','outputs/curved_margin_panel_summary/presentation_check.json',
           'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf',
           'audit/curved_margin_panel_pytest_result.json','audit/curved_margin_panel_visual_qa.json',
           'audit/curved_margin_panel_manuscript_source_check.json']+list(manuscript['source_hashes'])
    validation={'updated_at_utc':now,'current_plan':'v3.7','pytest':tests,'completed_fixed_study':summary,
        'all_240_conditions_independently_checked':True,'all_126_unique_integrals_independently_checked':True,
        'all_147_curve_events_strictly_less_than_half_of_corresponding_full_event':True,
        'new_simulation_calls':0,'observed_response_reads':0,'independent_confirmation_samples':0,
        'new_original_problem_analytical_condition_rows':240,'new_original_problem_unique_event_integrals':126,
        'current_source_snapshots':35,'historical_source_snapshots':21,'previous_artifacts_preserved':preserved,
        'original_repository':{'HEAD':head,'tracked_changes':False},'scientific_pdf_pages':pages,
        'visual_coverage_pages':46,'unchanged_previously_inspected_pages':35,'newly_inspected_pages':11,
        'internal_project_language_absent_from_scientific_sources':True,
        'file_sha256':{p:sha(p) for p in sorted(set(paths))},
        'next_research_task':'Prove and independently check a complete finite partition of the fixed terminal recommendation law before defining a new complete probability study. No additional margin search is authorized by these results.',
        'next_task_completed':False,'overall_research_goal_achieved':False,'submission_ready':False}
    write('audit/curved_margin_panel_delivery_validation.json',validation)
    write('audit/delivery_validation.json',validation)
    print(json.dumps({'conditions':240,'positive':147,'excluded':93,'unique_integrals':126,
        'tests_passed':291,'scientific_pages':pages,'visual_coverage_pages':46,'submission_ready':False}))


if __name__=='__main__':
    run()
