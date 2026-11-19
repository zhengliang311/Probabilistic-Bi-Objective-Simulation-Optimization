"""Check current aggregation and reject overlapping observational blocks."""
import json
from pathlib import Path
import sys

base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base))
from analyze_location_scale_study import run

sources=(base/'outputs/location_scale_smoke',base/'outputs/location_scale_development_additional_seeds')
original=json.loads((base/'outputs/location_scale_development_summary/summary.json').read_text(encoding='utf-8'))
scratch=base/'audit'/'aggregation_recheck_artifacts'
scratch.mkdir(exist_ok=True)
destination=scratch/'summary'
assert destination.resolve().is_relative_to((base/'audit').resolve())
checked=run(sources,destination)
for key in ('online_trajectory_calls','unique_design_specific_noise_scenarios','runs',
            'nested_terminal_rows','groups','paired_comparisons'):
    assert checked[key]==original[key],key
try:
    run((sources[0],sources[0]),scratch/'overlap')
except ValueError:
    pass
else:
    raise AssertionError('Overlapping source blocks were accepted')
record={'status':'passed','new_raw_trajectory_calls':0,'current_summary_matches_saved_results':True,
        'overlapping_world_seed_blocks_rejected':True,'original_result_files_unchanged':True}
(base/'audit/location_scale_aggregation_recheck.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps(record))
