"""Verify this delivery after completing its numerical and visual reviews."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import subprocess

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]


def read(relative):
    return json.loads((ROOT/relative).read_text(encoding='utf-8'))


def write(relative, value):
    (ROOT/relative).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def digest(relative):
    return hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()


def run(visual_pages):
    now = datetime.now(timezone.utc).isoformat()
    tests = read('audit/constructive_attainment_pytest_result.json')
    assert tests['passed'] == 193 and tests['exit_code'] == 0
    summary = read('outputs/constructive_attainment_diagnostic/summary.json')
    provenance = read('reviews/constructive_attainment_provenance_audit.json')
    mathematics = read('reviews/constructive_attainment_output_independent_audit.json')
    numeric = read('reviews/constructive_attainment_manuscript_numeric_check.json')
    assert provenance['status'] == mathematics['status'] == numeric['status'] == 'passed'
    assert summary['rows'] == summary['converged_rows'] == mathematics['result_rows'] == numeric['displayed_comparisons'] == 60
    assert summary['quality_rows'] == 48 and summary['nonempty_rows'] == 12
    assert summary['unique_integrals'] == mathematics['unique_integrals'] == 54
    assert summary['total_unique_final_leaves'] == mathematics['final_leaves_checked'] == 36921
    assert provenance['checks']['priority_splits_independently_replayed'] == mathematics['priority_splits_replayed'] == 36756
    assert summary['maximum_unique_final_leaves'] == 1698
    assert Fraction(summary['max_interval_width_exact']) <= Fraction(1, 1000000)
    for key in ('new_simulation_calls','new_raw_calls','replayed_response_calls','external_evaluation_calls','independent_confirmation_samples'):
        assert summary[key] == 0
    results_hash = digest('outputs/constructive_attainment_diagnostic/results.json')
    assert results_hash == summary['results_sha256'] == provenance['result_sha256'] == numeric['source_results_sha256']
    protocol = read('outputs/constructive_attainment_diagnostic/protocol.json')
    assert len(protocol['source_hashes']) == 14
    for name, expected in protocol['source_hashes'].items():
        assert digest(name) == expected
        assert digest('outputs/constructive_attainment_diagnostic/source_snapshot/'+name) == expected
    # Preserve the older mathematical inputs and their executed snapshots too.
    quality = read('outputs/continuous_quality_diagnostic/summary.json')
    assert read('reviews/information_quality_output_complete_independent_check.json')['passed']
    for name, expected in quality['source_hashes'].items():
        assert digest('research_v3/'+name) == expected
        assert digest('outputs/continuous_quality_diagnostic/source_snapshot/'+name) == expected
    for name, expected in read('outputs/gaussian_information_capacity_diagnostic/protocol.json')['source_hashes'].items():
        assert digest(name) == expected
        assert digest('outputs/gaussian_information_capacity_diagnostic/source_snapshot/'+name) == expected
    for name, expected in numeric['source_hashes'].items():
        assert digest('manuscript/'+name) == expected
    presentation = read('outputs/constructive_attainment_summary/presentation_check.json')
    assert presentation['all_display_endpoints_outward']
    assert presentation['source_results_sha256'] == results_hash
    for name, expected in presentation['files'].items():
        assert digest('outputs/constructive_attainment_summary/'+name) == expected
    assert presentation['results_tex_sha256'] == digest('manuscript/constructive_attainment_results_section.tex')

    build = read('audit/manuscript_build_results.json')
    assert len(build) == 8 and all(r['returncode'] == 0 for r in build)
    pages = {}
    for row in read('audit/pdf_visual_qa/render_results.json'):
        stem = row['document']
        pages[stem] = len(PdfReader(ROOT/'outputs/pdf_core'/(stem+'.pdf')).pages)
        assert row['rendered_pages'] == pages[stem] and not row['empty_text_pages']
        log = (ROOT/'outputs/pdf_core'/(stem+'.log')).read_text(encoding='utf-8',errors='replace')
        assert not any(s in log for s in ('Overfull','undefined','LaTeX Warning','natbib Warning'))
    assert pages == {'main_scientific_core':19,'electronic_companion_scientific_core':17}
    assert sum(pages.values()) == visual_pages == 36
    old_pages = read('audit/constructive_pre_scope_correction_page_hashes.json')
    changed_pages = [p for p, old in old_pages.items() if digest(p) != old]
    assert sorted(Path(p).name for p in changed_pages) == ['page-13.png','page-14.png']
    assert all('electronic_companion_scientific_core' in p for p in changed_pages)
    qa = {'checked_at_utc':now,'compiled_pages':pages,'visually_inspected_pages':36,
          'method':'Root inspected all 36 pages in ten contact sheets, then the N32 figure and complete results tables at original rendering size. After the rational-source clarification, all 36 pages were rendered again: 34 retained identical PNG hashes; the two changed EC pages were inspected at original size.',
          'post_clarification_changed_pages':changed_pages,
          'clipping_or_overlap':False,'unreadable_or_missing_symbols':False,
          'final_page_sha256':{str(p.relative_to(ROOT)):digest(p.relative_to(ROOT)) for p in sorted((ROOT/'audit/pdf_visual_qa').glob('*/page-*.png'))}}
    write('audit/constructive_attainment_visual_qa.json',qa)
    forbidden = re.compile(r'\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock|gate)\b', re.I)
    sources = sorted((ROOT/'manuscript').glob('*.tex'))
    for p in sources:
        assert not forbidden.search(p.read_text(encoding='utf-8')), p
    source_check = {'checked_at_utc':now,'scientific_tex_files':len(sources),
                    'internal_project_vocabulary_occurrences':0,
                    'source_sha256':{p.relative_to(ROOT).as_posix():digest(p.relative_to(ROOT)) for p in sources},
                    'compiled_pages':pages,'rendered_and_visually_inspected_pages':36,
                    'eight_build_steps_passed':True,'undefined_references':False,'overfull_boxes':False,
                    'numerical_manuscript_check':'reviews/constructive_attainment_manuscript_numeric_check.json'}
    write('audit/constructive_attainment_manuscript_source_check.json',source_check)
    repository = ROOT.parent/'Final_Submission'
    tracked = subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=repository,text=True)
    assert not tracked.strip()
    head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=repository,text=True).strip()
    assert head == '0dc83b5cb7465c1d17f3813c62040c0d832203bc'
    for old, current in [('audit/previous_delivery_validation_information_quality.json','audit/delivery_validation.json'),
                         ('audit/previous_manuscript_core_status_information_quality.json','audit/manuscript_core_status.json')]:
        if not (ROOT/old).exists():
            (ROOT/old).write_bytes((ROOT/current).read_bytes())
    status = read('audit/manuscript_core_status.json')
    status['updated_at_utc'] = now
    status['files'] = sorted(set(status['files']+[f'manuscript/constructive_attainment_{s}_section.tex' for s in ('scientific','ec','results')]))
    status['implemented_sources'] = sorted(set(status['implemented_sources']+[f'research_v3/{s}.py' for s in ('attainment_distributions','attainment_geometry','fixed_look_attainment_decision','constructive_attainment')]))
    status['review_sources'] = sorted(set(status['review_sources']+['reviews/constructive_success_integral_review.md','reviews/constructive_attainment_manuscript_review.md','reviews/constructive_attainment_manuscript_numeric_check.json']))
    status['journal_arrangement']['constructive_attainment_extension'] = 'Main text contains the exact fixed-sample decision, full coverage-and-attainment probability proof, its restricted precision-ordering corollary, and N32 results. EC gives reliable distribution constants, exact geometry partitions for rational source parameters, derivative and quadrature error proofs, and all 60 comparisons.'
    status['theory_attribution']['constructive_attainment'] = 'Uses standard Gaussian weighted least squares and independent normal/chi-square statistics. Derives a sufficient-event probability for the specified cardinality-constrained recommendation rule and verified numerical evaluation. No general optimality, new Gaussian inference theory, or uniform high-success claim.'
    status['validation'].update(previous_compiled_pages={'main':15,'electronic_companion':13,'scope':'prior information-quality delivery'},
                                current_compiled_pages={'main':19,'electronic_companion':17,'electronic_companion_not_longer_than_main':True},
                                rendered_pages=36,render_visual_qa=qa['method'],
                                source_check_report='audit/constructive_attainment_manuscript_source_check.json')
    write('audit/manuscript_core_status.json',status)
    artifacts = ['Research_Plan_v3.4.md','Unified_Pipeline_v3.4.md','Progress_20260908_ConstructiveAttainment.md',
                 'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf',
                 'outputs/constructive_attainment_diagnostic/results.json','outputs/constructive_attainment_diagnostic/summary.json',
                 'outputs/constructive_attainment_summary/requirements_regions.json','outputs/constructive_attainment_summary/attainability_N32.png',
                 'reviews/constructive_attainment_provenance_audit.json','reviews/constructive_attainment_output_independent_audit.json',
                 'reviews/constructive_attainment_manuscript_numeric_check.json','reviews/margin_sufficient_condition_next_task.md',
                 'audit/constructive_attainment_visual_qa.json']
    validation = {'updated_at_utc':now,'current_plan':'v3.4','pytest':tests,
                  'constructive_comparisons':60,'constructive_quality_comparisons':48,'constructive_nonempty_comparisons':12,
                  'unique_integrals':54,'reused_rows':6,'converged_rows':60,'final_leaves':36921,'priority_splits':36756,
                  'maximum_integral_leaves':1698,'integration_tolerance':'1/1000000',
                  'analytical_study_elapsed_seconds':summary['elapsed_seconds'],
                  'new_simulation_calls':0,'replayed_response_calls':0,'independent_confirmation_samples':0,
                  'all_study_source_hashes_match_saved_snapshots':True,'all_three_independent_reviews_passed':True,
                  'original_repository':{'HEAD':head,'tracked_changes':False},'scientific_pdf_pages':pages,
                  'rendered_and_visually_inspected_pages':36,'internal_project_language_absent_from_scientific_sources':True,
                  'file_sha256':{p:digest(p) for p in artifacts},
                  'previous_validation_record':'audit/previous_delivery_validation_information_quality.json',
                  'next_research_task':'A single conditional sufficient-success theorem linking probability margin, cardinality-constrained quality and fixed-budget precision; specified but not yet proved.',
                  'overall_research_goal_achieved':False,'submission_ready':False}
    write('audit/constructive_attainment_delivery_validation.json',validation)
    write('audit/delivery_validation.json',validation)
    print(json.dumps({'tests_passed':193,'comparisons':60,'independent_reviews_passed':True,
                      'main_pages':19,'EC_pages':17,'visually_inspected_pages':36,
                      'new_simulation_calls':0,'original_tracked_changes':False,'overall_research_goal_achieved':False}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--visual-pages',type=int,required=True)
    run(parser.parse_args().visual_pages)
