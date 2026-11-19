"""Validate the margin-condition continuation after numerical and visual review."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import subprocess

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))


def write(name, value):
    (ROOT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def digest(name):
    return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()


def check_hashes(mapping, source_prefix='', snapshot_prefix=None):
    for name, expected in mapping.items():
        assert digest(source_prefix+name) == expected, name
        if snapshot_prefix is not None:
            assert digest(snapshot_prefix+name) == expected, name


def run(visual_pages):
    now = datetime.now(timezone.utc).isoformat()
    tests = read('audit/margin_condition_pytest_result.json')
    assert tests['passed'] == 228 and tests['exit_code'] == 0
    assert tests['new_targeted_tests_passed'] == 35
    prefix = 'outputs/margin_condition_limits_diagnostic/'
    summary, protocol, rows = (read(prefix+n+'.json') for n in ('summary','protocol','results'))
    independent = read('reviews/margin_condition_limits_independent_audit.json')
    numeric = read('reviews/margin_condition_manuscript_numeric_check.json')
    assert independent['status'] == numeric['status'] == 'PASS'
    assert summary['rows'] == protocol['expected_rows'] == independent['rows'] == len(rows) == 3
    assert [r['N'] for r in rows] == protocol['sample_sizes'] == [12,24,32]
    assert not protocol['auxiliary_thresholds_searched'] and not protocol['observed_response_files_read']
    assert not protocol['comparison_probability_is_application_requirement']
    assert len(protocol['source_hashes']) == 6
    check_hashes(protocol['source_hashes'], snapshot_prefix=prefix+'source_snapshot/')
    assert digest(prefix+'results.json') == summary['results_sha256'] == independent['results_sha256']
    assert digest(prefix+'results.json') == '43e9714bd1c17d1243b46a7410a64250ae22e2dbe36972257da5b1ca8c11fbd0'
    assert digest(prefix+'protocol.json') == independent['protocol_sha256']
    for r in rows:
        lo, hi = map(F, r['rectangular_event_supremum_interval'])
        assert 0 < lo <= hi < F(19,20)
        assert F(r['display_lower']) <= lo <= hi <= F(r['display_upper'])
        assert F(r['a0_squared_exact']) < F(31,20)**2
        assert not r['algorithm_success_upper_bound']
    for key in ('new_simulation_calls','replayed_response_calls','external_evaluation_calls','independent_confirmation_samples'):
        assert summary[key] == 0
    assert independent['production_calculation_modules_imported'] is False
    assert independent['old_integrations_recomputed'] == 0
    assert all(r['all_saved_intervals_contain_independent_values'] and r['outward_products_verified_as_rationals'] for r in independent['numeric_checks'])
    assert numeric['table_rows_independently_recomputed'] == 3
    for key, name in [('main_sha256','margin_sufficient_success_scientific_section.tex'),
                      ('ec_sha256','margin_sufficient_success_ec_section.tex')]:
        assert digest('manuscript/'+name) == numeric[key]
    assert numeric['nine_decimal_bounds_mechanically_outward']
    assert numeric['strict_CDF_three_state_comparisons_present']

    cap = read('reviews/margin_success_rectangular_cap_exact_check.json')
    assert cap['status'] == 'passed' and cap['target_19_over_20_excluded_for_this_rectangular_event']
    assert F(cap['strict_rectangle_probability_upper']) == F(11629,12249) < F(19,20)
    assert all(cap[k] == 0 for k in ('new_simulation_calls','threshold_scan_rows','new_integration_calls'))
    old_margin = read('reviews/margin_existing_sources_check_20260909.json')
    assert old_margin['status'] == 'passed' and old_margin['complete_margin_rows'] == 24
    assert old_margin['new_exact_portfolio_values_computed'] == 5489
    assert old_margin['saved_160_digit_classifications_compared'] == 768
    assert old_margin['new_cdf_enclosures_computed'] == old_margin['new_simulation_calls'] == 0
    assert not old_margin['response_files_read']
    check_hashes(old_margin['source_hashes'])
    assert digest('reviews/audit_margin_existing_sources.py') == old_margin['script_sha256']

    # Historical numerical studies remain historical; verify their saved data, not rerun them.
    old_prefix = 'outputs/constructive_attainment_diagnostic/'
    old_summary = read(old_prefix+'summary.json')
    old_protocol = read(old_prefix+'protocol.json')
    assert old_summary['rows'] == old_summary['converged_rows'] == 60
    assert old_summary['unique_integrals'] == 54
    old_results_hash = digest(old_prefix+'results.json')
    assert old_results_hash == old_summary['results_sha256'] == 'c17c33dde45f26d5dccd1d43b6b9612a1a0f967fd47362bbefe80cd4121a968d'
    assert len(old_protocol['source_hashes']) == 14
    check_hashes(old_protocol['source_hashes'], snapshot_prefix=old_prefix+'source_snapshot/')
    quality = read('outputs/continuous_quality_diagnostic/summary.json')
    check_hashes(quality['source_hashes'], 'research_v3/', 'outputs/continuous_quality_diagnostic/source_snapshot/')
    info = read('outputs/gaussian_information_capacity_diagnostic/protocol.json')
    check_hashes(info['source_hashes'], snapshot_prefix='outputs/gaussian_information_capacity_diagnostic/source_snapshot/')
    old_numeric = read('reviews/constructive_attainment_manuscript_numeric_check.json')
    assert old_numeric['status'] == 'passed' and old_numeric['source_results_sha256'] == old_results_hash
    check_hashes(old_numeric['source_hashes'], 'manuscript/')
    presentation = read('outputs/constructive_attainment_summary/presentation_check.json')
    assert presentation['all_display_endpoints_outward'] and presentation['source_results_sha256'] == old_results_hash
    check_hashes(presentation['files'], 'outputs/constructive_attainment_summary/')

    build = read('audit/manuscript_build_results.json')
    assert len(build) == 8 and all(r['returncode'] == 0 for r in build)
    pages = {}
    for row in read('audit/pdf_visual_qa/render_results.json'):
        stem = row['document']
        pages[stem] = len(PdfReader(ROOT/'outputs/pdf_core'/(stem+'.pdf')).pages)
        assert row['rendered_pages'] == pages[stem] and not row['empty_text_pages']
        log = (ROOT/'outputs/pdf_core'/(stem+'.log')).read_text(encoding='utf-8', errors='replace')
        assert not any(s in log for s in ('Overfull','undefined','LaTeX Warning','natbib Warning'))
    assert pages == {'main_scientific_core':20,'electronic_companion_scientific_core':19}
    assert sum(pages.values()) == visual_pages == 39
    qa = {'checked_at_utc':now, 'compiled_pages':pages, 'visually_inspected_pages':visual_pages,
          'method':'Root inspected all 39 final rendered pages in ten contact sheets and the newly added theorem and EC calculation pages individually at original rendering size.',
          'clipping_or_overlap':False, 'unreadable_or_missing_symbols':False,
          'final_page_sha256':{p.relative_to(ROOT).as_posix():digest(p.relative_to(ROOT)) for p in sorted((ROOT/'audit/pdf_visual_qa').glob('*/page-*.png'))}}
    write('audit/margin_condition_visual_qa.json', qa)
    forbidden = re.compile(r'\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock|gate)\b|版本门|审批|流水线|证书记录|资格阶段|指纹', re.I)
    sources = sorted((ROOT/'manuscript').glob('*.tex'))
    for path in sources:
        assert not forbidden.search(path.read_text(encoding='utf-8')), path
    source_check = {'checked_at_utc':now, 'scientific_tex_files':len(sources),
                    'internal_project_vocabulary_occurrences':0,
                    'source_sha256':{p.relative_to(ROOT).as_posix():digest(p.relative_to(ROOT)) for p in sources},
                    'compiled_pages':pages, 'rendered_and_visually_inspected_pages':visual_pages,
                    'eight_build_steps_passed':True, 'undefined_references':False, 'overfull_boxes':False,
                    'numerical_manuscript_check':'reviews/margin_condition_manuscript_numeric_check.json'}
    write('audit/margin_condition_manuscript_source_check.json', source_check)
    repository = ROOT.parent/'Final_Submission'
    tracked = subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'], cwd=repository, text=True)
    assert not tracked.strip()
    head = subprocess.check_output(['git','rev-parse','HEAD'], cwd=repository, text=True).strip()
    assert head == '0dc83b5cb7465c1d17f3813c62040c0d832203bc'
    for old, current in [('audit/previous_delivery_validation_constructive_attainment.json','audit/delivery_validation.json'),
                         ('audit/previous_manuscript_core_status_constructive_attainment.json','audit/manuscript_core_status.json')]:
        if not (ROOT/old).exists():
            (ROOT/old).write_bytes((ROOT/current).read_bytes())
    status = read('audit/manuscript_core_status.json')
    status['updated_at_utc'] = now
    status['files'] = sorted(set(status['files']+['manuscript/margin_sufficient_success_scientific_section.tex','manuscript/margin_sufficient_success_ec_section.tex']))
    status['implemented_sources'] = sorted(set(status['implemented_sources']+['research_v3/margin_sufficient_condition.py','research_v3/analyze_margin_condition_limits.py']))
    status['review_sources'] = sorted(set(status['review_sources']+['reviews/margin_sufficient_success_theorem.md','reviews/margin_condition_core_read_review.md','reviews/margin_condition_limits_independent_review.md','reviews/margin_condition_manuscript_numeric_check.json']))
    status['journal_arrangement']['margin_condition_extension'] = 'Main text derives a conditional margin-quality-precision success bound. EC states reliable joint-set evaluation, a stronger public-minimum precision condition, three rectangular-event ceilings and an independent rational proof that those ceilings are below 0.95.'
    status['theory_attribution']['margin_condition'] = 'A sufficient-event consequence of the same ideal Gaussian model and fixed-sample confidence rule. Not a general sparse-model theorem, actual-algorithm upper bound, or independent performance confirmation.'
    status['validation'].update(previous_compiled_pages={'main':19,'electronic_companion':17,'scope':'prior constructive-attainment delivery'},
                                current_compiled_pages={'main':20,'electronic_companion':19,'electronic_companion_not_longer_than_main':True},
                                rendered_pages=visual_pages, render_visual_qa=qa['method'],
                                source_check_report='audit/margin_condition_manuscript_source_check.json')
    write('audit/manuscript_core_status.json', status)
    artifacts = ['Research_Plan_v3.5.md','Unified_Pipeline_v3.5.md','Progress_20260909_MarginCondition.md',
                 'README.md','Review_and_Decisions.md',
                 'research_v3/margin_sufficient_condition.py','research_v3/tests/test_margin_sufficient_condition.py',
                 'research_v3/analyze_margin_condition_limits.py','reviews/margin_condition_verification_specification.md',
                 'reviews/margin_sufficient_success_theorem.md','reviews/curved_margin_event_next_task.md',
                 'reviews/margin_condition_core_read_review.md','reviews/margin_condition_limits_independent_audit.json',
                 'reviews/margin_condition_limits_independent_review.md','reviews/margin_condition_manuscript_numeric_check.json',
                 'reviews/margin_manuscript_author_precheck.json','reviews/margin_existing_sources_check_20260909.json',
                 'reviews/margin_success_rectangular_cap_exact_check.json',
                 'outputs/margin_condition_limits_diagnostic/results.json','outputs/margin_condition_limits_diagnostic/summary.json',
                 'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf',
                 'audit/margin_condition_visual_qa.json','audit/margin_condition_manuscript_source_check.json']
    validation = {'updated_at_utc':now, 'current_plan':'v3.5', 'pytest':tests,
                  'conditional_margin_theorem_proved':True, 'joint_set_checker_implemented':True,
                  'rectangular_event_ceiling_rows':3, 'all_rectangular_event_ceilings_strictly_below_19_over_20':True,
                  'ceiling_does_not_bound_actual_algorithm_success':True,
                  'independent_numeric_digits':160, 'independent_reviews_passed':True,
                  'historical_margin_rows_crosschecked':24, 'historical_constructive_rows_preserved':60,
                  'historical_constructive_integrals_not_recomputed':54,
                  'new_simulation_calls':0, 'replayed_response_calls':0, 'independent_confirmation_samples':0,
                  'all_study_source_hashes_match_saved_snapshots':True,
                  'original_repository':{'HEAD':head,'tracked_changes':False}, 'scientific_pdf_pages':pages,
                  'rendered_and_visually_inspected_pages':visual_pages,
                  'internal_project_language_absent_from_scientific_sources':True,
                  'file_sha256':{p:digest(p) for p in artifacts},
                  'previous_validation_record':'audit/previous_delivery_validation_constructive_attainment.json',
                  'next_research_task':'Prove a curved coverage-and-margin sufficient event and its same-margin rectangular inclusion; define reliable quantile and one-dimensional integration before any numerical study.',
                  'next_task_completed':False, 'overall_research_goal_achieved':False, 'submission_ready':False}
    write('audit/margin_condition_delivery_validation.json', validation)
    write('audit/delivery_validation.json', validation)
    print(json.dumps({'tests_passed':228,'ceiling_rows':3,'independent_reviews_passed':True,
                      'main_pages':20,'EC_pages':19,'visually_inspected_pages':visual_pages,
                      'new_simulation_calls':0,'original_tracked_changes':False,'submission_ready':False}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--visual-pages', type=int, required=True)
    run(parser.parse_args().visual_pages)
