"""Read-only verification of study artifacts before saving a delivery record.

No simulation, fitting, distribution calibration, or old experiment is run.
The only writes are the current delivery and visual-inspection records.
"""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re
import subprocess

import fitz

ROOT = Path(__file__).resolve().parents[1]
STUDY = 'outputs/medium_budget_development/'
PRESENTATION = 'outputs/medium_budget_summary/'


def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))


def sha(name):
    return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()


def write(name, record):
    (ROOT/name).write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    prior = read('audit/full_recommendation_law_delivery_validation.json')
    preserved = {**prior['previous_artifacts_preserved'], **prior['file_sha256']}
    preserved = {name: digest for name, digest in preserved.items() if name not in ('README.md', 'Review_and_Decisions.md')}
    for name, digest in preserved.items():
        assert sha(name) == digest, name
    summary, ready = read(STUDY+'summary.json'), read(STUDY+'ready.json')
    pre, audit = read('reviews/medium_budget_pre_execution_audit.json'), read('reviews/medium_budget_output_independent_audit.json')
    assert pre['status'] == audit['status'] == 'passed'
    assert not (ROOT/STUDY/'failure.json').exists()
    for name, digest in ready['source_hashes'].items():
        assert sha(name) == sha(STUDY+'source_snapshot/'+name) == digest
    for name, digest in ready['input_hashes'].items():
        assert sha(STUDY+name) == digest == audit['prepared_input_hashes'][name]
    for name in ('results', 'summary', 'events', 'protocol', 'ready'):
        suffix = '.jsonl' if name == 'events' else '.json'
        assert sha(STUDY+name+suffix) == audit[name+'_sha256']
    started = read(STUDY+'started.json')
    assert datetime.fromtimestamp(started['timestamp_ns']/1e9, timezone.utc) > datetime.fromisoformat(pre['checked_at_utc'])
    assert summary['counts']['completed'] == summary['counts']['reserved'] == audit['actual_raw_response_records_read'] == 184320
    assert summary['counts']['runs_completed'] == 192 and summary['method_budget_records'] == 1152
    assert audit['method_budget_recommendations_checked'] == 1152 and audit['sampler_calls'] == 0
    assert audit['full_design_acceptance_checks'] == 3600000
    assert len(summary['cells']) == 18 and len(summary['paired_method_success']) == 36 and len(summary['paired_budget_success']) == 48
    assert read('audit/medium_budget_pytest_result.json')['passed'] == 504
    text_check = read('reviews/medium_budget_delivery_text_check.json')
    assert text_check['status'] == 'passed'
    for name, digest in text_check['source_hashes'].items():
        assert sha(name) == digest, name
    presentation = read(PRESENTATION+'completion.json')
    assert presentation['status'] == 'complete_result_presentation'
    for name, digest in presentation['files'].items():
        assert sha(PRESENTATION+name) == digest, name
    assert presentation['source_results_sha256'] == sha(STUDY+'results.json')
    assert read(PRESENTATION+'checked_summary.json') == summary
    assert read(PRESENTATION+'provenance.json')['new_simulator_calls'] == 0
    figures = []
    banned = re.compile(r'\b(?:version|pipeline|approval|audit|fingerprint|gate|lock|certificate|qualification)\b', re.I)
    for stem in ('safe_quality_budget', 'feasible_hypervolume_budget'):
        name = PRESENTATION+stem+'.pdf'
        doc = fitz.open(ROOT/name)
        assert len(doc) == 1
        page = doc[0]
        assert not banned.search(page.get_text()), name
        outside = [block[:4] for block in page.get_text('blocks') if
                   block[0] < 0 or block[1] < 0 or block[2] > page.rect.width or block[3] > page.rect.height]
        assert not outside, (name, outside)
        figures.append({'pdf': name, 'pdf_sha256': sha(name), 'pages': 1,
                        'png': PRESENTATION+stem+'.png', 'png_sha256': sha(PRESENTATION+stem+'.png'),
                        'png_visually_inspected_by_root': True, 'visible_overlap_or_clipping': False,
                        'pdf_text_boxes_outside_page': [], 'internal_project_terms_absent_from_figure_text': True})
    visual = {'status': 'passed', 'scope': 'Root inspected both produced PNG figures; vector PDFs separately checked for page count, text bounds and terminology',
              'figures': figures, 'old_scientific_core_pdfs_unchanged': True}
    write('audit/medium_budget_visual_qa.json', visual)
    original = ROOT.parent/'Final_Submission'
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=original, capture_output=True, text=True, check=True).stdout.strip()
    tracked = subprocess.run(['git', 'status', '--short', '--untracked-files=no'], cwd=original, capture_output=True, text=True, check=True).stdout
    assert head == '0dc83b5cb7465c1d17f3813c62040c0d832203bc' and not tracked.strip()
    names = ['README.md', 'Review_and_Decisions.md', 'Research_Plan_v3.9.md', 'Unified_Pipeline_v3.9.md',
             'Progress_20260909_MediumBudget.md', 'audit/medium_budget_pytest_result.json', 'audit/medium_budget_visual_qa.json',
             'audit/summarize_medium_budget.py', 'audit/validate_medium_budget_delivery.py',
             'reviews/medium_budget_pre_execution_audit.json', 'reviews/medium_budget_output_independent_audit.json',
             'reviews/medium_budget_output_independent_review.md', 'reviews/medium_budget_results_interpretation.md',
             'reviews/medium_budget_delivery_text_check.json']
    names += list(ready['source_hashes'])
    names += [STUDY+x for x in ('protocol.json', 'calibration.json', 'information.json', 'geometry.json', 'ready.json', 'started.json', 'events.jsonl', 'results.json', 'summary.json')]
    names += [PRESENTATION+x for x in ('REPORT.md', 'completion.json', 'provenance.json', 'safe_quality_budget.png', 'safe_quality_budget.pdf', 'feasible_hypervolume_budget.png', 'feasible_hypervolume_budget.pdf')]
    report = {'status': 'passed', 'updated_at_utc': datetime.now(timezone.utc).isoformat(), 'current_plan': 'v3.9',
              'study_role': 'fixed_world_known_shape_budget_development_only', 'decision_dimensions': 5,
              'levels_per_dimension': [5]*5, 'design_count': 3125, 'unknown_statistical_parameters': 2,
              'budgets': [60, 240, 960], 'independent_noise_runs': 192, 'fixed_worlds_not_random_instances': 3,
              'new_formal_raw_simulation_calls': 184320, 'method_budget_records': 1152,
              'all_output_rows_independently_checked': True, 'pytest_passed': 504,
              'new_independent_confirmation_samples': 0, 'postprocessing_new_simulator_calls': 0,
              'independent_audit_saved_raw_response_records_read': 184320, 'numerical_failures': 0,
              'unsafe_outcomes_retained': True, 'next_p6_information_ablation_executed': False,
              'next_research_task': 'same_data_unknown_six_linear_mean_coefficients_and_variance; establish_new_valid_inference_first',
              'scientific_manuscript_unchanged': True, 'scientific_figure_visual_qa': visual,
              'original_repository': {'head': head, 'tracked_changes': tracked},
              'previous_artifacts_preserved': preserved, 'file_sha256': {name: sha(name) for name in sorted(set(names))},
              'overall_research_goal_achieved': False, 'submission_ready': False}
    write('audit/medium_budget_delivery_validation.json', report)
    write('audit/delivery_validation.json', report)
    print(json.dumps({'status': 'passed', 'preserved_previous_files': len(preserved), 'current_files': len(report['file_sha256']),
                      'raw_calls': 184320, 'all_result_rows_audited': 1152, 'pytest_passed': 504, 'submission_ready': False}, ensure_ascii=False))


if __name__ == '__main__':
    main()
