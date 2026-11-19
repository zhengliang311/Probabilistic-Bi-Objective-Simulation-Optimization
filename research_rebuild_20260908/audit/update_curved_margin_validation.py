"""Verify the curved-event implementation and its reviewed scientific text."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import re
import subprocess
import json
from pypdf import PdfReader

# These helpers only read/write metadata; importing does not execute the old validator.
from update_margin_condition_validation import ROOT, read, write, digest, check_hashes


def run(newly_inspected_pages):
    now = datetime.now(timezone.utc).isoformat()
    tests = read('audit/curved_margin_pytest_result.json')
    assert tests['passed'] == 263 and tests['new_targeted_tests_passed'] == 35 and tests['exit_code'] == 0
    module = 'research_v3/curved_margin_condition.py'
    module_hash = digest(module)
    assert module_hash == '655a5ffc47836be0cc96070af7705d75683787af0d9681d88ba13a9411da1d81'
    review = (ROOT/'reviews/curved_margin_implementation_independent_review.md').read_text(encoding='utf-8')
    assert module_hash in review
    numeric = read('reviews/curved_margin_manuscript_independent_check.json')
    assert numeric['status'] == 'PASS'
    # Preserve all previously delivered numerical sources, reviews and plans.
    previous = read('audit/margin_condition_delivery_validation.json')
    assert previous['current_plan'] == 'v3.5'
    mutable = {'README.md','Review_and_Decisions.md',
               'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf'}
    preserved = {p:h for p,h in previous['file_sha256'].items() if p not in mutable}
    check_hashes(preserved)
    for folder in ('margin_condition_limits_diagnostic','constructive_attainment_diagnostic','gaussian_information_capacity_diagnostic'):
        prefix = 'outputs/'+folder+'/'
        check_hashes(read(prefix+'protocol.json')['source_hashes'], snapshot_prefix=prefix+'source_snapshot/')
    check_hashes(read('outputs/continuous_quality_diagnostic/summary.json')['source_hashes'],
                 'research_v3/','outputs/continuous_quality_diagnostic/source_snapshot/')
    assert digest('outputs/constructive_attainment_diagnostic/results.json') == 'c17c33dde45f26d5dccd1d43b6b9612a1a0f967fd47362bbefe80cd4121a968d'
    assert digest('outputs/margin_condition_limits_diagnostic/results.json') == '43e9714bd1c17d1243b46a7410a64250ae22e2dbe36972257da5b1ca8c11fbd0'

    build = read('audit/manuscript_build_results.json')
    assert len(build) == 8 and all(r['returncode'] == 0 for r in build)
    pages = {}
    for row in read('audit/pdf_visual_qa/render_results.json'):
        stem = row['document']
        pages[stem] = len(PdfReader(ROOT/'outputs/pdf_core'/(stem+'.pdf')).pages)
        assert row['rendered_pages'] == pages[stem] and not row['empty_text_pages']
        log = (ROOT/'outputs/pdf_core'/(stem+'.log')).read_text(encoding='utf-8',errors='replace')
        assert not any(s in log for s in ('Overfull','undefined','LaTeX Warning','natbib Warning'))
    assert pages == {'main_scientific_core':22,'electronic_companion_scientific_core':21}
    old_qa = read('audit/margin_condition_visual_qa.json')
    current_images = {p.relative_to(ROOT).as_posix():digest(p.relative_to(ROOT))
                      for p in sorted((ROOT/'audit/pdf_visual_qa').glob('*/page-*.png'))}
    assert len(current_images) == sum(pages.values()) == 43
    same = [p for p,h in current_images.items() if old_qa['final_page_sha256'].get(p) == h]
    changed = [p for p in current_images if p not in same]
    assert len(same) == 31 and len(changed) == newly_inspected_pages == 12
    expected_changed = {f'audit/pdf_visual_qa/main_scientific_core/page-{i:02}.png' for i in range(15,23)}
    expected_changed |= {f'audit/pdf_visual_qa/electronic_companion_scientific_core/page-{i:02}.png' for i in range(18,22)}
    assert set(changed) == expected_changed
    qa = {'checked_at_utc':now,'compiled_pages':pages,'rendered_pages':43,
          'unchanged_pages_with_prior_visual_inspection':31,'newly_inspected_pages':12,
          'visual_coverage_pages':43,'prior_visual_record':'audit/margin_condition_visual_qa.json',
          'method':'31 final PNGs match the previously inspected pages byte for byte. Root inspected all 12 changed or added pages in five contact sheets, then main pages 15/16/17 and EC pages 19/20 individually at original rendering size.',
          'changed_or_added_pages':changed,'unchanged_pages':same,
          'clipping_or_overlap':False,'unreadable_or_missing_symbols':False,'final_page_sha256':current_images}
    write('audit/curved_margin_visual_qa.json',qa)
    forbidden = re.compile(r'\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock|gate)\b|版本门|审批|流水线|证书记录|资格阶段|指纹',re.I)
    tex_files = sorted((ROOT/'manuscript').glob('*.tex'))
    for p in tex_files:
        assert not forbidden.search(p.read_text(encoding='utf-8')),p
    source_check = {'checked_at_utc':now,'scientific_tex_files':len(tex_files),
                    'internal_project_vocabulary_occurrences':0,
                    'source_sha256':{p.relative_to(ROOT).as_posix():digest(p.relative_to(ROOT)) for p in tex_files},
                    'compiled_pages':pages,'visual_coverage_pages':43,'eight_build_steps_passed':True,
                    'undefined_references':False,'overfull_boxes':False,
                    'independent_manuscript_check':'reviews/curved_margin_manuscript_independent_check.json'}
    write('audit/curved_margin_manuscript_source_check.json',source_check)
    check_hashes(numeric['source_hashes'],'manuscript/')
    assert numeric['implementation_sha256'] == module_hash
    assert all(numeric['formula_checks'].values()) and all(numeric['scope_checks'].values())
    repository = ROOT.parent/'Final_Submission'
    tracked = subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=repository,text=True)
    head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=repository,text=True).strip()
    assert not tracked.strip() and head == '0dc83b5cb7465c1d17f3813c62040c0d832203bc'
    for old,current in [('audit/previous_delivery_validation_margin_condition.json','audit/delivery_validation.json'),
                        ('audit/previous_manuscript_core_status_margin_condition.json','audit/manuscript_core_status.json')]:
        if not (ROOT/old).exists():
            (ROOT/old).write_bytes((ROOT/current).read_bytes())
    status = read('audit/manuscript_core_status.json')
    status['updated_at_utc'] = now
    status['files'] = sorted(set(status['files']+['manuscript/curved_margin_success_scientific_section.tex','manuscript/curved_margin_success_ec_section.tex']))
    status['implemented_sources'] = sorted(set(status['implemented_sources']+[module]))
    status['review_sources'] = sorted(set(status['review_sources']+['reviews/curved_margin_success_theorem.md','reviews/curved_margin_theory_independent_review.md','reviews/curved_margin_implementation_independent_review.md','reviews/curved_margin_manuscript_independent_check.json']))
    status['journal_arrangement']['curved_margin_extension'] = 'Main text contains the sufficient curved event and proof, an explicit strictly positive probability difference over each qualifying same-r rectangle, and finite max-min witness selection. EC explains outward CDF verification, proven/possible geometry, smooth integration and tail/accuracy limitations.'
    status['theory_attribution']['curved_margin'] = 'A larger sufficient event for the same ideal Gaussian fixed-sample algorithm; strict gain compares analytical event probabilities, not actual algorithm performance. The finite scale optimization selects a witness in this event family only.'
    status['validation'].update(previous_compiled_pages={'main':20,'electronic_companion':19,'scope':'prior margin-condition delivery'},
                                current_compiled_pages={'main':22,'electronic_companion':21,'electronic_companion_not_longer_than_main':True},
                                rendered_pages=43,render_visual_qa=qa['method'],source_check_report='audit/curved_margin_manuscript_source_check.json')
    write('audit/manuscript_core_status.json',status)
    artifacts = ['Research_Plan_v3.6.md','Unified_Pipeline_v3.6.md','Progress_20260909_CurvedMargin.md',
                 'README.md','Review_and_Decisions.md',module,'research_v3/tests/test_curved_margin_condition.py',
                 'reviews/curved_margin_success_theorem.md','reviews/curved_margin_theory_independent_review.md',
                 'reviews/curved_margin_numeric_design.md','reviews/curved_margin_verification_specification.md',
                 'reviews/curved_margin_implementation_independent_review.md',
                 'reviews/curved_margin_manuscript_independent_check.json','reviews/curved_margin_manuscript_author_precheck.json',
                 'reviews/curved_margin_scientific_text_read_review.md','reviews/curved_margin_fixed_panel_next_task.md',
                 'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf',
                 'audit/curved_margin_visual_qa.json','audit/curved_margin_manuscript_source_check.json',
                 'audit/curved_margin_pytest_result.json']
    validation = {'updated_at_utc':now,'current_plan':'v3.6','pytest':tests,
                  'curved_margin_theorem_proved':True,'same_r_rectangle_strict_probability_gain_proved':True,
                  'finite_scale_max_min_witness_proved_and_implemented':True,'independent_theory_and_code_reviews_passed':True,
                  'new_integration_evaluations_scope':'deterministic correctness tests only; no new original-problem performance panel',
                  'new_simulation_calls':0,'observed_response_reads':0,'independent_confirmation_samples':0,
                  'new_original_problem_panel_rows':0,'planned_next_panel_rows_not_executed':240,
                  'previous_saved_numerical_studies_and_sources_unchanged':True,
                  'preserved_prior_artifact_sha256':preserved,
                  'original_repository':{'HEAD':head,'tracked_changes':False},'scientific_pdf_pages':pages,
                  'visual_coverage_pages':43,'unchanged_previously_inspected_pages':31,'newly_inspected_pages':12,
                  'internal_project_language_absent_from_scientific_sources':True,
                  'file_sha256':{p:digest(p) for p in artifacts},
                  'previous_validation_record':'audit/previous_delivery_validation_margin_condition.json',
                  'next_research_task':'Prepare five reliable rational r values using the fixed CDF bisection rule, then a complete 240-row fixed original-problem condition panel, retaining failures and comparing only compatible prior bounds.',
                  'next_task_completed':False,'overall_research_goal_achieved':False,'submission_ready':False}
    write('audit/curved_margin_delivery_validation.json',validation)
    write('audit/delivery_validation.json',validation)
    print(json.dumps({'tests_passed':263,'new_targeted_tests':35,'independent_reviews_passed':True,
                      'main_pages':22,'EC_pages':21,'visual_coverage_pages':43,'newly_inspected_pages':12,
                      'new_simulation_calls':0,'new_performance_panel_rows':0,'original_tracked_changes':False,'submission_ready':False}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--newly-inspected-pages',type=int,required=True)
    run(parser.parse_args().newly_inspected_pages)
