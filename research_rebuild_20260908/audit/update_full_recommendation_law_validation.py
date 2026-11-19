"""Validate the completed geometry, derived intervals, and research delivery."""
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path
import hashlib
import json
import re
import subprocess
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
STUDY='outputs/full_success_enclosure_derivation/'


def read(p):
    return json.loads((ROOT/p).read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()


def write(p,value):
    (ROOT/p).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def run():
    now=datetime.now(timezone.utc).isoformat()
    prior=read('audit/curved_margin_panel_delivery_validation.json')
    exclusions={'README.md','Review_and_Decisions.md',
        'manuscript/main_scientific_core.tex','manuscript/electronic_companion_scientific_core.tex',
        'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf'}
    preserved={p:h for p,h in prior['file_sha256'].items() if p not in exclusions}
    for p,h in preserved.items(): assert sha(p)==h,p
    for p,h in read('audit/curved_margin_panel_manuscript_source_check.json')['source_sha256'].items():
        if p not in exclusions: assert sha(p)==h,p
    tests=read('audit/full_recommendation_law_pytest_result.json')
    assert tests['passed']==366 and tests['exit_code']==0
    assert tests['geometry_targeted']['passed']==47 and tests['normal_band_targeted']['passed']==28
    gt=read('reviews/full_recommendation_geometry_test_result.json')
    assert gt['status']=='passed'
    for p,h in gt['source_hashes'].items(): assert sha(p)==h,p
    assert sha('research_v3/normal_band_integral.py')=='1d4b2f19a2126a0c3f04ed85a232931f3bad21fd6016bf69379d82def2befccf'
    rows,summary=read(STUDY+'results.json'),read(STUDY+'summary.json')
    numeric=read('reviews/full_success_enclosure_derivation_independent_audit.json')
    manuscript=read('reviews/full_recommendation_law_manuscript_numeric_check.json')
    assert numeric['status']=='passed' and manuscript['status'].lower() in ('pass','passed')
    assert len(rows)==summary['rows']==numeric['rows']==48
    assert summary['results_sha256']==numeric['source_results_sha256']==sha(STUDY+'results.json')
    assert summary['strictly_tightened_information_rows']==numeric['strictly_tighter_than_information_rows']==48
    for r in rows:
        lo,hi=map(F,r['actual_safe_quality_success_interval'])
        il,iu=map(F,r['coverage_event_interval'])
        assert lo==il and hi==iu+F(1,20)<F(r['information_upper_exact'])
        assert F(0)<=lo<=hi<=1 and hi-lo<=F(50001,1000000)
        assert F(r['display_9digits']['lower'])<=lo and hi<=F(r['display_9digits']['upper'])
        assert r['active_upper_candidates']==['coverage_plus_delta']
    for key in ('new_CDF_evaluations','production_integration_calls','independent_quadrature_calls',
                'new_simulation_calls','observed_response_reads','replayed_response_calls',
                'external_evaluation_calls','independent_confirmation_samples'):
        assert summary[key]==0 and all(r[key]==0 for r in rows),key
    manifest=read(STUDY+'source_manifest.json')
    for r in manifest['current']+manifest['historical']:
        assert sha(STUDY+r['snapshot_path'])==r['sha256'],r
    for r in manifest['current']: assert sha(r['source_path'])==r['sha256'],r
    protocol=read(STUDY+'protocol.json')
    assert protocol['source_manifest_sha256']==sha(STUDY+'source_manifest.json')
    assert summary['protocol_sha256']==sha(STUDY+'protocol.json')
    case_check=read('reviews/case_dimension_budget_inventory_root_check.json')
    assert case_check['status']=='passed' and case_check['case_count']==11
    assert case_check['inventory_sha256']==sha('reviews/case_dimension_budget_inventory.json')
    presentation=read('outputs/full_success_enclosure_summary/presentation_check.json')
    assert presentation['rows']==48 and presentation['results_sha256']==sha(STUDY+'results.json')
    assert presentation['generator_sha256']==sha('audit/summarize_full_success_enclosures.py')
    for p,h in presentation['scientific_source_hashes'].items(): assert sha(p)==h,p
    # The independent manuscript report can use either name; every listed source
    # is checked, including amendments made in response to the budget question.
    budget_addendum=read('reviews/full_recommendation_law_manuscript_budget_addendum.json')
    assert budget_addendum['status']=='passed'
    source_map=budget_addendum['current_scientific_source_hashes']
    assert isinstance(source_map,dict) and len(source_map)>=6
    source_map={p if '/' in p else 'manuscript/'+p:h for p,h in source_map.items()}
    for p,h in source_map.items(): assert sha(p)==h,p
    build=read('audit/manuscript_build_results.json')
    assert len(build)==8 and all(r['returncode']==0 for r in build)
    pages={}
    for r in read('audit/pdf_visual_qa/render_results.json'):
        stem=r['document']
        pages[stem]=len(PdfReader(ROOT/'outputs/pdf_core'/(stem+'.pdf')).pages)
        assert r['rendered_pages']==pages[stem] and not r['empty_text_pages']
        log=(ROOT/'outputs/pdf_core'/(stem+'.log')).read_text(encoding='utf-8',errors='replace')
        assert not any(t in log for t in ('Overfull','undefined','LaTeX Warning','natbib Warning'))
    qa=read('audit/full_recommendation_law_visual_qa.json')
    images={p.relative_to(ROOT).as_posix():sha(p.relative_to(ROOT)) for p in sorted((ROOT/'audit/pdf_visual_qa').glob('*/page-*.png'))}
    assert qa['final_page_sha256']==images and qa['compiled_pages']==pages
    assert qa['visual_coverage_pages']==sum(pages.values())
    assert not qa['clipping_or_overlap'] and not qa['unreadable_or_missing_symbols']
    forbidden=re.compile(r'\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock|gate)\b|版本门|审批|流水线|证书记录|资格阶段|指纹',re.I)
    tex=sorted((ROOT/'manuscript').glob('*.tex'))
    for p in tex: assert not forbidden.search(p.read_text(encoding='utf-8')),p
    scientific={'checked_at_utc':now,'scientific_tex_files':len(tex),
        'source_sha256':{p.relative_to(ROOT).as_posix():sha(p.relative_to(ROOT)) for p in tex},
        'compiled_pages':pages,'visual_coverage_pages':sum(pages.values()),
        'eight_build_steps_passed':True,'internal_project_vocabulary_occurrences':0,
        'overfull_boxes':False,'undefined_references':False,
        'independent_manuscript_check':'reviews/full_recommendation_law_manuscript_numeric_check.json'}
    write('audit/full_recommendation_law_manuscript_source_check.json',scientific)
    repo=ROOT.parent/'Final_Submission'
    tracked=subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=repo,text=True)
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=repo,text=True).strip()
    assert not tracked.strip() and head=='0dc83b5cb7465c1d17f3813c62040c0d832203bc'
    for previous,current in [('audit/previous_delivery_validation_full_recommendation.json','audit/delivery_validation.json'),
                             ('audit/previous_manuscript_core_status_full_recommendation.json','audit/manuscript_core_status.json')]:
        if not (ROOT/previous).exists(): (ROOT/previous).write_bytes((ROOT/current).read_bytes())
    status=read('audit/manuscript_core_status.json')
    status['updated_at_utc']=now
    status['files']=sorted(set(status['files']+list(source_map)))
    status['validation'].update(current_compiled_pages={'main':pages['main_scientific_core'],
        'electronic_companion':pages['electronic_companion_scientific_core'],
        'electronic_companion_not_longer_than_main':pages['electronic_companion_scientific_core']<=pages['main_scientific_core']},
        rendered_pages=sum(pages.values()),render_visual_qa=qa['method'],
        source_check_report='audit/full_recommendation_law_manuscript_source_check.json')
    status['journal_arrangement']['full_recommendation_law']='Main text gives a finite-partition proposition, outcome decomposition, actual-success intervals and explicit two-dimensional scope. EC gives boundary details, general normal bands, unresolved-label handling and all 48 derived intervals. Complete-law numerical integration is not claimed.'
    status['theory_attribution']['full_recommendation_law']='The coverage-plus-error inequality is a direct set decomposition already noted in the prior constructive section; the present calculation applies it to all matching stored results. Finite geometry and single-band integration do not by themselves implement the entire output law.'
    status['budget_scale_limitation']='The 32-design exact Gaussian example is two-dimensional (8 by 4), with only common location and variance unknown; it is a mechanism study, not evidence for high-dimensional performance. Case size, effective statistical complexity and budget scaling must be addressed before further performance conclusions.'
    write('audit/manuscript_core_status.json',status)
    paths=['Research_Plan_v3.8.md','Unified_Pipeline_v3.8.md','Progress_20260909_FullRecommendationLaw.md',
        'README.md','Review_and_Decisions.md','research_v3/full_recommendation_geometry.py',
        'research_v3/normal_band_integral.py','research_v3/derive_full_success_enclosures.py',
        'research_v3/tests/test_full_recommendation_geometry.py','research_v3/tests/test_normal_band_integral.py',
        'reviews/full_recommendation_law_theorem.md','reviews/full_recommendation_geometry_and_band_independent_review.md',
        'reviews/normal_band_numeric_specification.md','reviews/full_success_enclosure_derivation_specification.md',
        'reviews/full_success_enclosure_derivation_independent_review.md','reviews/full_success_enclosure_derivation_independent_audit.json',
        'reviews/full_recommendation_law_manuscript_review.md','reviews/full_recommendation_law_manuscript_numeric_check.json',
        'reviews/full_recommendation_law_manuscript_budget_addendum.json',
        'reviews/case_dimension_budget_inventory.md','reviews/case_dimension_budget_inventory.json',
        'reviews/case_dimension_budget_inventory_root_check.json','reviews/rebuild_case_scale_inventory.json',
        'reviews/budget_scale_theory_review.md','reviews/research_contribution_feasibility_matrix.md',
        'audit/full_recommendation_law_pytest_result.json','audit/full_recommendation_law_visual_qa.json',
        'audit/full_recommendation_law_manuscript_source_check.json','audit/summarize_full_success_enclosures.py',
        'audit/update_full_recommendation_law_validation.py',
        STUDY+'protocol.json',STUDY+'source_manifest.json',STUDY+'results.json',STUDY+'summary.json',
        'outputs/full_success_enclosure_summary/presentation_check.json',
        'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf']+list(source_map)
    validation={'updated_at_utc':now,'current_plan':'v3.8','pytest':tests,'derived_fixed_rule_intervals':summary,
        'finite_recommendation_geometry_implemented_and_reviewed':True,
        'general_normal_band_integral_implemented_and_reviewed':True,
        'complete_law_category_coordinator_implemented':False,'new_original_world_complete_law_integrals':0,
        'new_original_world_CDF_evaluations_in_derivation':0,'new_simulation_calls':0,'observed_response_reads_in_probability_derivation':0,
        'historical_response_history_entries_examined_for_budget_and_key_counts':read('reviews/case_dimension_budget_inventory.json')['distinct_saved_response_history_entries_examined_for_key_counts'],
        'independent_confirmation_samples':0,'synthetic_test_integrals_excluded_from_zero_derivation_counts':True,
        'all48_intervals_independently_checked':True,'all48_strictly_tighter_than_information_bound':True,
        'current_source_snapshots':len(manifest['current']),'historical_source_snapshots':len(manifest['historical']),
        'previous_artifacts_preserved':preserved,'original_repository':{'HEAD':head,'tracked_changes':False},
        'scientific_pdf_pages':pages,'visual_coverage_pages':sum(pages.values()),
        'internal_project_language_absent_from_scientific_sources':True,
        'file_sha256':{p:sha(p) for p in sorted(set(paths))},
        'next_research_task':'Resolve case representativeness and dimension/cardinality/budget scaling first, as requested by the user. Preserve the two-dimensional case as a mechanism study. A variance-shape extension remains a candidate, contingent on the revised experimental design.',
        'overall_research_goal_achieved':False,'submission_ready':False}
    write('audit/full_recommendation_law_delivery_validation.json',validation)
    write('audit/delivery_validation.json',validation)
    print(json.dumps({'derived_rows':48,'strictly_tighter_rows':48,'tests_passed':366,
        'scientific_pages':pages,'visual_coverage_pages':sum(pages.values()),'submission_ready':False}))


if __name__=='__main__':
    run()
