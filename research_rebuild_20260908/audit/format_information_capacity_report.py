"""Render rational probability upper bounds with upward decimal rounding.

This presentation correction preserves the analytical JSON and source snapshot.
"""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
output = ROOT/'outputs/gaussian_information_capacity_diagnostic'


def upper_decimal(value, places=9):
    value = F(value)
    scale = 10**places
    integer = -((-value.numerator*scale)//value.denominator)
    return f'{integer//scale}.{integer%scale:0{places}d}'


original = output/'REPORT.md'
old_hash = hashlib.sha256(original.read_bytes()).hexdigest()
common = json.loads((output/'common_bad_world_bounds.json').read_text(encoding='utf-8'))
quality = json.loads((output/'quality_success_bounds.json').read_text(encoding='utf-8'))
lines = ['# Gaussian information capacity: fixed analytical diagnostic', '',
         'No new observations were generated or replayed. The study reads only the public analytical model.', '',
         'Every displayed probability upper endpoint is rounded upwards to nine decimal places. The JSON retains exact rational endpoints.', '',
         'The same geometric recommendation event is used in both worlds. All logarithms are natural.', '',
         '| Source world | N | Common-bad nonempty probability upper |', '|---|---:|---:|']
lines += [f"| {row['world']} | {row['budget']} | {upper_decimal(row['inversion']['success_probability_upper_exact'])} |" for row in common]
lines += ['', '| World | N | Relative target | Qualified witnesses | Success probability upper |', '|---|---:|---:|---:|---:|']
lines += [f"| {row['world']} | {row['budget']} | {row['rho']} | {len(row['qualified_candidate_indices'])} | {upper_decimal(row['inversion']['success_probability_upper_exact'])} |" for row in quality]
lines += ['', 'The common-bad upper bound applies directly to nonempty output, without subtracting a second safety allowance.',
          'Quality bounds also limit safe high-quality success, since it is a subset of the geometric event.',
          'Passing a necessary-information test does not establish attainability. The finite alternative search does not optimize the full continuous domain.',
          'The restrictions are known deterministic objectives, known designwise mean/scale functions, conditional Gaussian original responses, a common parameter-independent algorithm, at most N original calls and each complete design at most once.',
          'All analytical JSON and initial source snapshots are preserved. This report corrects decimal presentation only.', '']
original.write_text('\n'.join(lines),encoding='utf-8')
record = {'report': original.relative_to(ROOT).as_posix(), 'previous_report_sha256': old_hash,
          'report_sha256': hashlib.sha256(original.read_bytes()).hexdigest(),
          'reason': 'Original display used round-to-nearest; formal decimal upper bounds now round upwards.',
          'analytical_json_modified': False, 'source_snapshots_modified': False, 'new_simulation_calls': 0}
(ROOT/'audit/information_report_presentation_correction.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
print(json.dumps(record))
