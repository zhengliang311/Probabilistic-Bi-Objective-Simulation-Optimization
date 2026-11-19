"""Check current artifacts and record the completed information/quality study.

The pytest result is an observed tool result, not a simulated rerun. Invoke
only after inspecting all final rendered pages; --visual-pages records that
explicit completed human/agent inspection.
"""
import argparse
from datetime import datetime, timezone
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
    (ROOT/relative).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def digest(relative):
    return hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()


def run(visual_pages):
    now = datetime.now(timezone.utc).isoformat()
    tests = read('audit/information_quality_pytest_result.json')
    assert tests['passed'] == 144 and tests['exit_code'] == 0
    quality = read('outputs/continuous_quality_diagnostic/summary.json')
    quality_audit = read('reviews/information_quality_output_complete_independent_check.json')
    information = read('outputs/gaussian_information_capacity_diagnostic/summary.json')
    information_audit = read('reviews/gaussian_information_capacity_output_independent_audit.json')
    assert quality['quality_records'] == quality_audit['counts']['records'] == 192
    assert quality_audit['passed']
    assert quality_audit['full_record_checks']['pre_truth_event_order_checked']
    assert len(quality_audit['full_record_checks']['retained_cover_failure_records']) == 2
    assert quality['new_online_trajectory_calls'] == quality['new_independent_evaluation_calls'] == quality['replayed_response_calls'] == 0
    assert information['quality_rows'] == information_audit['quality_success_rows'] == 48
    assert information['capacity_candidate_rows'] == information_audit['capacity_candidates'] == 972
    assert information['new_raw_calls'] == information['external_evaluation_calls'] == information['independent_confirmation_samples'] == 0
    assert information_audit['all_KL_intervals_contain_independent_rational_log_enclosures']
    assert information_audit['all_nontrivial_inverse_upper_endpoints_certified_by_independent_rational_log_series']
    assert information_audit['all_quality_witnesses_pass_strict_upper_less_than_target']
    for name, expected in quality['source_hashes'].items():
        assert digest('research_v3/'+name) == expected
        assert digest('outputs/continuous_quality_diagnostic/source_snapshot/'+name) == expected
    for name, expected in read('outputs/gaussian_information_capacity_diagnostic/protocol.json')['source_hashes'].items():
        assert digest(name) == expected
        assert digest('outputs/gaussian_information_capacity_diagnostic/source_snapshot/'+name) == expected
    build = read('audit/manuscript_build_results.json')
    assert len(build) == 8 and all(row['returncode']==0 for row in build)
    render = read('audit/pdf_visual_qa/render_results.json')
    pages = {}
    for row in render:
        stem = row['document']
        reader = PdfReader(ROOT/'outputs/pdf_core'/(stem+'.pdf'))
        pages[stem] = len(reader.pages)
        assert row['rendered_pages'] == len(reader.pages) and not row['empty_text_pages']
        log = (ROOT/'outputs/pdf_core'/(stem+'.log')).read_text(encoding='utf-8',errors='replace')
        assert not any(token in log for token in ('Overfull','undefined','LaTeX Warning','natbib Warning'))
    assert pages == {'main_scientific_core':15,'electronic_companion_scientific_core':13}
    assert sum(pages.values()) == visual_pages == 28
    banned = re.compile(r'\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock|gate)\b', re.I)
    scientific_sources = sorted((ROOT/'manuscript').glob('*.tex'))
    for source in scientific_sources:
        assert not banned.search(source.read_text(encoding='utf-8')), source
    source_check = {'checked_at_utc':now,'scientific_tex_files':len(scientific_sources),
                    'internal_project_vocabulary_occurrences':0,
                    'source_sha256':{s.relative_to(ROOT).as_posix():hashlib.sha256(s.read_bytes()).hexdigest() for s in scientific_sources},
                    'compiled_pages':pages,'rendered_and_visually_inspected_pages':visual_pages,
                    'eight_build_steps_passed':True,'undefined_references':False,'overfull_boxes':False,
                    'numerical_manuscript_check':'reviews/information_quality_manuscript_numeric_check.json'}
    write('audit/information_quality_manuscript_source_check.json',source_check)
    tracked = subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=ROOT.parent/'Final_Submission',text=True)
    assert not tracked.strip()
    head = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT.parent/'Final_Submission',text=True).strip()
    for previous,current in [('audit/previous_delivery_validation_mixture.json','audit/delivery_validation.json'),
                             ('audit/previous_manuscript_core_status_mixture.json','audit/manuscript_core_status.json')]:
        if not (ROOT/previous).exists():
            (ROOT/previous).write_bytes((ROOT/current).read_bytes())
    status = read('audit/manuscript_core_status.json')
    status['updated_at_utc'] = now
    status['files'] = sorted(set(status['files']+['manuscript/information_quality_scientific_section.tex','manuscript/information_quality_ec_section.tex']))
    status['implemented_sources'] = sorted(set(status['implemented_sources']+['research_v3/continuous_quality_bounds.py','research_v3/gaussian_information_capacity.py']))
    status['review_sources'] = sorted(set(status['review_sources']+['reviews/information_quality_independent_review.md','reviews/gaussian_information_capacity_independent_review.md','reviews/information_quality_manuscript_numeric_check.json']))
    status['journal_arrangement']['information_quality_extension'] = 'Main text contains full proofs of continuous-cover quality and raw Gaussian information necessary conditions, with explicit assumptions. EC gives numerical realization, the 32-design mechanism, all 12 nonempty bounds and all 48 fixed quality comparisons.'
    status['journal_arrangement']['format'] = 'Standalone scientific core, 11 pt, 1.5 line spacing, 1 inch margins, empty author/date. Includes proved conditional analytical results; no abstract, introduction, complete empirical study, conclusion, or claim to be a full manuscript.'
    status['theory_attribution']['distinct_gaussian_information'] = 'Application of Gaussian KL, the chain rule and sequential change of measure (Kaufmann, Cappe and Garivier 2016); finite no-repetition and cardinality-constrained quality consequences derived explicitly. No generic novelty, attainability or contraction-rate claim.'
    if not any(r['key']=='kaufmann2016' for r in status['references']):
        status['references'].append({'key':'kaufmann2016','verified_primary_url':'https://www.jmlr.org/papers/volume17/kaufman16a/kaufman16a.pdf','note':'JMLR 17(1):1-42, 2016; Lemma 1 and Appendix A support the sequential change-of-measure principle. Not a direct theorem for our constrained hypervolume objective.'})
    status['validation'].update(previous_compiled_pages={'main':12,'electronic_companion':9,'scope':'prior mixture delivery'},
                                current_compiled_pages={'main':15,'electronic_companion':13,'electronic_companion_not_longer_than_main':True},
                                rendered_pages=28,render_visual_qa='Root inspected all 28 final rendered pages in eight contact sheets; no clipping, overlap or unresolved references.',
                                source_check_report='audit/information_quality_manuscript_source_check.json')
    write('audit/manuscript_core_status.json',status)
    artifacts = ['Research_Plan_v3.3.md','Unified_Pipeline_v3.3.md','Progress_20260908_InformationQuality.md',
                 'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf',
                 'outputs/continuous_quality_diagnostic/quality_records.json',
                 'outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json',
                 'outputs/gaussian_information_capacity_diagnostic/common_bad_world_bounds.json',
                 'reviews/information_quality_output_complete_independent_check.json',
                 'reviews/gaussian_information_capacity_output_independent_audit.json',
                 'reviews/information_quality_manuscript_numeric_check.json',
                 'audit/information_report_presentation_correction.json']
    validation = {'updated_at_utc':now,'current_plan':'v3.3','pytest':tests,'quality_records':192,
                  'information_source_points':4,'information_alternative_points':81,'information_capacity_candidates':972,
                  'common_nonempty_bounds':12,'quality_success_bounds':48,'new_simulation_calls':0,
                  'independent_confirmation_samples':0,'all_study_source_hashes_match_saved_snapshots':True,
                  'quality_protocol_timing_note':'The quality study saved its earlier specification before running; the common-event clarification was appended during that run, without access to its results and without changing its calculation. The later information study saved the clarified specification before execution.',
                  'original_repository':{'HEAD':head,'tracked_changes':False},'scientific_pdf_pages':pages,
                  'rendered_and_visually_inspected_pages':visual_pages,'internal_project_language_absent_from_scientific_sources':True,
                  'file_sha256':{relative:digest(relative) for relative in artifacts},
                  'previous_validation_record':'audit/previous_delivery_validation_mixture.json',
                  'next_constructive_attainment_study_status':'specified in v3.3, not implemented or executed',
                  'overall_research_goal_achieved':False,'submission_ready':False}
    write('audit/information_quality_delivery_validation.json',validation)
    write('audit/delivery_validation.json',validation)
    print(json.dumps({'tests_passed':144,'main_pages':15,'EC_pages':13,'new_simulation_calls':0,
                      'original_tracked_changes':False,'overall_research_goal_achieved':False}))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--visual-pages',type=int,required=True)
    run(parser.parse_args().visual_pages)
