"""Check completed same-data analysis and delivery; never fit or simulate."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

import fitz

ROOT = Path(__file__).resolve().parents[1]
STUDY = 'outputs/regression_information_ablation/'
PRESENTATION = 'outputs/regression_information_summary_revised/'


def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))


def sha(name):
    return hashlib.sha256((ROOT/name).read_bytes()).hexdigest()


def write(name, record):
    (ROOT/name).write_text(json.dumps(record, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def main():
    previous = read('audit/medium_budget_delivery_validation.json')
    preserved = {**previous['previous_artifacts_preserved'], **previous['file_sha256']}
    preserved = {n: v for n, v in preserved.items() if n not in ('README.md', 'Review_and_Decisions.md')}
    for name, value in preserved.items():
        assert sha(name) == value, name
    old_archive = 'deliverables/OR_Research_Continuation_MediumBudget_20260909.zip'
    old_archive_sha256 = 'f9d015edac7ed33bbbc86668100dc3823081e37e18d03b11d089ef457dd71bc9'
    assert sha(old_archive) == old_archive_sha256
    ready, summary = read(STUDY+'ready.json'), read(STUDY+'summary.json')
    pre = read('reviews/regression_information_pre_execution_audit.json')
    audit = read('reviews/regression_information_output_independent_audit.json')
    assert pre['status'] == audit['status'] == 'passed'
    assert not (ROOT/STUDY/'failure.json').exists()
    for name, value in ready['new_source_hashes'].items():
        assert sha(name) == sha(STUDY+'source_snapshot/'+name) == value
    for name, value in ready['old_source_hashes'].items():
        assert sha('outputs/medium_budget_development/'+name) == value
        if name != 'events.jsonl':
            assert sha(STUDY+'source_inputs/'+name) == value
    for name, value in ready['input_hashes'].items():
        assert sha(STUDY+name) == value == pre['prepared_input_hashes'][name] == audit['prepared_input_hashes'][name]
    for stem, extension in [('results', '.json'), ('summary', '.json'), ('analysis_events', '.jsonl')]:
        assert sha(STUDY+stem+extension) == audit[stem+'_sha256']
    assert sha('reviews/audit_regression_information_output.py') == audit['audit_source_sha256']
    started = read(STUDY+'started.json')
    assert started['ready_sha256'] == sha(STUDY+'ready.json')
    assert datetime.fromtimestamp(started['timestamp_ns']/1e9, timezone.utc) > datetime.fromisoformat(pre['checked_at_utc'])
    assert summary['counts']['formal_response_records_read'] == audit['raw_response_records_read'] == 184320
    assert summary['counts']['runs_completed'] == 192
    assert summary['method_budget_records'] == audit['recommendations_checked'] == 1152
    assert audit['full_risk_grid_entries_checked'] == 3600000
    assert audit['alternative_conservative_grid_matches'] == 0
    assert audit['retained_outer_set_exact_emptiness_unresolved_records'] == 0
    assert sha('reviews/regression_information_preparation_audit_execution_snapshot.py') == pre['audit_source_sha256']
    assert summary['counts']['new_simulator_calls'] == audit['sampler_calls'] == 0
    assert summary['counts']['new_independent_confirmation_samples'] == 0
    assert ready['formal_response_records_parsed_by_prepare'] == 0
    assert ready['separate_root_format_preview_old_records'] == summary['prior_root_format_preview_records'] == 60
    assert len(summary['cells']) == 18 and len(summary['paired_knowledge_comparisons']) == 36
    assert len(summary['paired_budget_comparisons']) == 48
    assert read('audit/regression_information_pytest_result.json')['passed'] == 604
    text_check = read('reviews/regression_information_delivery_text_check.json')
    assert text_check['status'] == 'passed'
    for name, value in text_check['source_hashes'].items():
        assert sha(name) == value, name
    presentation = read(PRESENTATION+'completion.json')
    assert presentation['status'] == 'complete_descriptive_same_data_presentation'
    for name, value in presentation['files'].items():
        assert sha(PRESENTATION+name) == value, name
    assert presentation['source_results_sha256'] == sha(STUDY+'results.json')
    assert read(PRESENTATION+'checked_summary.json') == summary
    provenance = read(PRESENTATION+'provenance.json')
    assert provenance['new_simulator_calls'] == provenance['new_independent_confirmation_samples'] == 0
    assert len(read(PRESENTATION+'all_paired_budget_comparisons.json')) == 72
    revision = read('audit/regression_information_presentation_revision.json')
    assert revision['status'] == 'passed' and revision['only_report_changed_lines']
    for entry in revision['png_checks']:
        assert entry['identical'] and entry['original_png_visually_inspected_by_root']
        assert sha(PRESENTATION+entry['name']) == entry['old_sha256'] == entry['current_sha256']
    figures = []
    banned = re.compile(r'\b(?:version|pipeline|approval|audit|fingerprint|gate|lock|certificate|qualification)\b', re.I)
    for stem in ('safe_quality_budget', 'feasible_hypervolume_budget'):
        name = PRESENTATION+stem+'.pdf'
        with fitz.open(ROOT/name) as doc:
            assert len(doc) == 1
            page = doc[0]
            assert not banned.search(page.get_text()), name
            outside = [b[:4] for b in page.get_text('blocks') if
                       b[0] < 0 or b[1] < 0 or b[2] > page.rect.width or b[3] > page.rect.height]
            assert not outside, (name, outside)
        figures.append({'pdf': name, 'pdf_sha256': sha(name), 'pages': 1,
                        'png': PRESENTATION+stem+'.png', 'png_sha256': sha(PRESENTATION+stem+'.png'),
                        'png_visually_inspected_by_root': True, 'visible_overlap_or_clipping': False,
                        'pdf_text_boxes_outside_page': [], 'internal_project_terms_absent': True})
    visual = {'status': 'passed', 'scope': 'Root inspected both initial PNGs. Current PNG bytes are identical after a one-sentence report clarification; current vector PDF text bounds and terms checked separately.',
              'figures': figures, 'old_scientific_core_pdfs_unchanged': True}
    write('audit/regression_information_visual_qa.json', visual)
    original = ROOT.parent/'Final_Submission'
    head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=original, capture_output=True, text=True, check=True).stdout.strip()
    tracked = subprocess.run(['git', 'status', '--short', '--untracked-files=no'], cwd=original, capture_output=True, text=True, check=True).stdout
    assert head == '0dc83b5cb7465c1d17f3813c62040c0d832203bc' and not tracked.strip()
    names = ['README.md', 'Review_and_Decisions.md', 'Research_Plan_v3.10.md', 'Unified_Pipeline_v3.10.md',
             'Progress_20260909_RegressionInformation.md', 'audit/regression_information_pytest_result.json',
             'audit/regression_information_visual_qa.json', 'audit/regression_information_presentation_revision.json',
             'audit/summarize_regression_information.py',
             'audit/validate_regression_information_delivery.py', 'reviews/audit_regression_information_output.py',
             'reviews/regression_information_pre_execution_audit.json', 'reviews/regression_information_output_independent_audit.json',
             'reviews/regression_information_runner_independent_review.md', 'reviews/regression_information_delivery_text_check.json',
             'reviews/regression_information_results_interpretation.md',
             'reviews/regression_joint_likelihood_candidate.md', 'reviews/regression_information_zip_theory_crosswalk.md',
             'reviews/regression_information_output_independent_review.md',
             'reviews/regression_information_preparation_audit_execution_snapshot.py',
             'reviews/regression_information_auditor_fixture_check.json']
    names += list(ready['new_source_hashes'])
    names += [STUDY+n for n in ('protocol.json', 'public_models.json', 'prepared_designs.json', 'calibration.json', 'information.json',
                              'prior_reference.json', 'ready.json', 'started.json', 'analysis_events.jsonl', 'results.json', 'summary.json')]
    names += [PRESENTATION+n for n in ('REPORT.md', 'completion.json', 'provenance.json', 'safe_quality_budget.png',
                                     'safe_quality_budget.pdf', 'feasible_hypervolume_budget.png', 'feasible_hypervolume_budget.pdf')]
    report = {'status': 'passed', 'updated_at_utc': datetime.now(timezone.utc).isoformat(), 'current_plan': 'v3.10',
              'study_role': 'same_data_post_development_selection_information_ablation', 'decision_dimensions': 5,
              'levels_per_dimension': [5]*5, 'design_count': 3125, 'unknown_statistical_parameters_including_variance': [2, 7],
              'budgets': [60, 240, 960], 'reused_noise_paths': 192, 'fixed_worlds_not_random_instances': 3,
              'historical_formal_raw_simulation_calls': 184320, 'new_formal_raw_simulation_calls': 0,
              'new_independent_confirmation_samples': 0, 'formal_old_response_records_read': 184320,
              'separate_root_prior_format_preview_records': 60, 'independent_audit_old_response_records_read': 184320,
              'new_method_budget_records': 1152, 'all_output_rows_independently_checked': True,
              'independent_audit_exact_scope': audit['exact_scope'], 'independent_audit_high_precision_scope': audit['high_precision_scope'],
              'pytest_passed': 604, 'unsafe_and_empty_outcomes_retained': True,
              'ordinary_binomial_intervals_postselection_adjusted': False, 'scientific_manuscript_unchanged': True,
              'previous_archive_preserved': {'path': old_archive, 'sha256': old_archive_sha256},
              'scientific_figure_visual_qa': visual, 'original_repository': {'head': head, 'tracked_changes': tracked},
              'previous_artifacts_preserved': preserved, 'file_sha256': {n: sha(n) for n in sorted(set(names))},
              'overall_research_goal_achieved': False, 'submission_ready': False}
    write('audit/regression_information_delivery_validation.json', report)
    write('audit/delivery_validation.json', report)
    print(json.dumps({'status': 'passed', 'preserved_previous_files': len(preserved), 'current_files': len(report['file_sha256']),
                      'new_raw_calls': 0, 'all_result_rows_audited': 1152, 'pytest_passed': 604, 'submission_ready': False}))


if __name__ == '__main__':
    main()
