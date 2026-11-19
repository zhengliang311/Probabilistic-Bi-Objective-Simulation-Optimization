"""Record observed test results and inspect the final artifact state.

The pytest result below was returned by the executed root tool session 99507;
this bookkeeping command does not claim to rerun that test suite.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

from pypdf import PdfReader

base=Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((base/path).read_text(encoding='utf-8'))
def write(path,data):
    (base/path).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def digest(path):
    return hashlib.sha256((base/path).read_bytes()).hexdigest()

now=datetime.now(timezone.utc).isoformat()
previous=read('audit/delivery_validation.json')
historical=base/'audit/previous_delivery_validation_20260908_072542.json'
if not historical.exists():
    historical.write_text(json.dumps(previous,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
page_counts={stem:len(PdfReader(base/'outputs/pdf_core'/f'{stem}.pdf').pages)
             for stem in ('main_scientific_core','electronic_companion_scientific_core')}
assert page_counts=={'main_scientific_core':11,'electronic_companion_scientific_core':7}
build=read('audit/manuscript_build_results.json')
assert len(build)==8 and all(row['returncode']==0 for row in build)
render=read('audit/pdf_visual_qa/render_results.json')
assert sum(row['rendered_pages'] for row in render)==18 and all(not row['empty_text_pages'] for row in render)
for stem in page_counts:
    log=(base/'outputs/pdf_core'/f'{stem}.log').read_text(encoding='utf-8',errors='replace')
    assert not any(word in log for word in ('Overfull','undefined','LaTeX Warning','natbib Warning'))
for source in (base/'manuscript').glob('*.tex'):
    assert re.search(r'\b(pipeline|fingerprint|approval|audit|checkpoint|version|certificate|qualification|lock)\b',
                     source.read_text(encoding='utf-8'),flags=re.I) is None
tracked=subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=no'],cwd=base.parent/'Final_Submission',text=True)
assert not tracked.strip()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=base.parent/'Final_Submission',text=True).strip()

status=read('audit/manuscript_core_status.json')
status['updated_at_utc']=now
status['files']=sorted(set(status['files']+['manuscript/continuous_location_scale_scientific_section.tex']))
status['implemented_sources']=sorted(set(status['implemented_sources']+[
    'research_v3/location_scale_reference.py','research_v3/certified_numeric.py','research_v3/fixed_order_gaussian_reference.py']))
status['review_sources']=sorted(set(status['review_sources']+[
    'reviews/location_scale_theory_review.md','reviews/fixed_order_gaussian_independent_review.md']))
status['journal_arrangement']['essential_main_text']+=' Complete conditional common-location/variance-multiplier confidence construction, global box profiling, interval containment, filtration and simultaneous-feasibility proof.'
status['journal_arrangement']['electronic_companion']+=' Outward normal probability evaluation and traditional Gaussian pivots at prescribed sample sizes with response-interval corrections.'
status['validation']['previous_compiled_pages']={'main':9,'electronic_companion':5,'scope':'preceding delivery, preserved in the original archive'}
status['validation']['current_compiled_pages']={'main':11,'electronic_companion':7,'electronic_companion_not_longer_than_main':True}
status['validation']['rendered_pages']=18
status['validation']['render_visual_qa']='Root visually inspected all 18 rendered pages; final modified EC pages re-rendered and inspected. Render count matches PDF page count.'
write('audit/manuscript_core_status.json',status)

validation={'recorded_at_utc':now,'scope':'Two unknown continuous common parameters, numerical refinement and fixed-order Gaussian baseline; not general sparse unknown-scale inference.',
    'tests':{'command':'python -m pytest -q tests research_v3/tests -p no:cacheprovider','exit_code':0,'passed':92,
             'pytest_reported_seconds':9.27,'evidence':'Executed root tool session 99507 completed: 92 passed in 9.27s; recorded here without rerunning.'},
    'additional_aggregation_recheck':read('audit/location_scale_aggregation_recheck.json'),
    'original_project_tracked_changes':'none','original_project_commit':head,
    'scientific_core':{'main_pages':11,'electronic_companion_pages':7,'compile_steps_succeeded':8,
        'all_18_pages_visually_inspected':True,'undefined_citations_or_references':False,'overfull_boxes_reported':False,
        'internal_project_terminology_word_scan':'no matches in scientific TeX sources','complete_submission_manuscript':False},
    'new_observations':{'online_reserved_and_completed':768,'unique_design_specific_noise_scenarios':492,'runs':32,'nested_terminal_rows':64,'external_evaluation':0},
    'same_data_reprocessing':{'refinement_responses':192,'fixed_order_baseline_responses':768,'new_simulation_calls':0},
    'independent_recomputations':[
        '768 raw responses and all original predictions/statistics/8471 splits/4449 exclusions/probabilities/recommendations/costs',
        '192-response refinement: 10506 splits and 6485 exclusions, original responses unchanged',
        '64 fixed-order baseline results, all critical CDF inequalities, WLS interval corrections and exact portfolios',
        '9-anchor known-parameter probability-bound diagnostics and all 288 probabilities',
        '39 retained unsafe-parameter witness results and their exact-rational independent proofs',
        'Independent raw-ledger aggregation of 768 actual calls, 492 scenarios and disjoint seed blocks'],
    'preserved_failure':'One baseline run excludes the true parameter rectangle at both fixed sample sizes; retained in reported results.',
    'transient_environment_note':'Windows TemporaryDirectory created an inaccessible scratch directory during the aggregation recheck; no research result was changed. The check was completed using an ordinary workspace directory. Transient inaccessible scratch directories are omitted from the archive.',
    'previous_validation_record':'audit/previous_delivery_validation_20260908_072542.json',
    'file_sha256':{path:digest(path) for path in ['Research_Plan_v3.1.md','Unified_Pipeline_v3.1.md','Progress_20260908_LocationScale.md',
        'outputs/pdf_core/main_scientific_core.pdf','outputs/pdf_core/electronic_companion_scientific_core.pdf']},
    'archive_integrity':'build_delivery.py verifies each archived content digest; archive identity is provided separately after construction.',
    'overall_research_goal_achieved':False}
write('audit/delivery_validation.json',validation)
write('audit/location_scale_delivery_validation.json',validation)
write('outputs/location_scale_probability_bound_diagnostic/source_provenance_addendum.json',{
    'recorded_at_utc':now,'role':'post-study source identification addendum, not a contemporaneous protocol amendment',
    'original_protocol_not_changed':True,'omitted_source_in_original_hash_list':'research_v3/continuous_reference.py',
    'sha256':digest('research_v3/continuous_reference.py'),
    'independent_recalculation':'reviews/location_scale_probability_bounds_independent_check.json',
    'future_runner_fix':'analyze_location_scale_probability_bounds.py now includes the old tail-bound source in its initial source list'})
print(json.dumps({'tests_passed':92,'main_pages':11,'EC_pages':7,'new_raw_calls':768,'tracked_changes':bool(tracked.strip())}))
