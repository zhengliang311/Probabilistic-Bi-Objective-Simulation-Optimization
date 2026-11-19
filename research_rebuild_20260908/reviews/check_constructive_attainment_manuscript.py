"""Independent, lightweight final scientific-text and display checks.

No production mathematics or presentation modules are imported. The completed
mathematics audit is separate; this script verifies representation and identity.
"""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'outputs/constructive_attainment_diagnostic'
PRESENT = ROOT / 'outputs/constructive_attainment_summary'
MANUSCRIPT = ROOT / 'manuscript'
NAMES = ('constructive_attainment_scientific_section.tex',
         'constructive_attainment_ec_section.tex',
         'constructive_attainment_results_section.tex')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def outward(value, upper=False):
    x = F(value) * 1000000
    n = x.numerator // x.denominator
    if upper and x.denominator != 1:
        n += 1
    return str(n // 1000000) + '.' + str(n % 1000000).zfill(6)


def check():
    records = read_json(SOURCE / 'results.json')
    summary = read_json(SOURCE / 'summary.json')
    regions = read_json(PRESENT / 'requirements_regions.json')
    presentation = read_json(PRESENT / 'presentation_check.json')
    constants = read_json(SOURCE / 'constants.json')
    texts = {name: (MANUSCRIPT / name).read_text(encoding='utf-8') for name in NAMES}
    keyed = {(r['world'], r['budget'], r['rho']): r for r in records}
    expected = {(w, n, rho) for w in range(4) for n in (12, 24, 32)
                for rho in (None, '1/2', '4/5', '9/10', '1')}
    assert set(keyed) == expected and len(records) == 60
    assert sha(SOURCE / 'results.json') == summary['results_sha256']
    assert regions['interpretation']['results_sha256'] == summary['results_sha256']
    assert presentation['source_results_sha256'] == summary['results_sha256']
    worlds = {(F('-1/20'), F('3/5')): 0, (F('-1/20'), F('7/5')): 1,
              (F('1/5'), F('3/5')): 2, (F('1/5'), F('7/5')): 3}
    table_seen = set()
    interval_pattern = re.compile(r'^\[(\d+\.\d{6}), (\d+\.\d{6})\]$')
    for line in texts[NAMES[2]].splitlines():
        if not re.match(r'^-?\d', line) or '&' not in line:
            continue
        fields = [x.strip() for x in line.rstrip('\\').split('&')]
        world = worlds[F(fields[0]), F(fields[1])]
        if fields[2].startswith('['):
            identities = [(world, n, None) for n in (12, 24, 32)]
            displays = fields[2:]
        else:
            identities = [(world, int(fields[2]), rho) for rho in ('1/2', '4/5', '9/10', '1')]
            displays = fields[3:]
        assert len(identities) == len(displays)
        for identity, display in zip(identities, displays):
            found = interval_pattern.fullmatch(display)
            assert found and identity not in table_seen, (identity, display)
            r = keyed[identity]
            lo, hi = found.groups()
            assert lo == outward(r['safe_event_success_lower'])
            assert hi == outward(r['information_success_upper'], True)
            assert F(lo) <= F(r['safe_event_success_lower']) <= F(r['information_success_upper']) <= F(hi)
            table_seen.add(identity)
    assert table_seen == expected
    region_seen = set()
    for row in regions['rows']:
        identity = row['world'], row['N'], row['rho']
        assert identity not in region_seen
        region_seen.add(identity)
        r = keyed[identity]
        l, u = F(r['safe_event_success_lower']), F(r['information_success_upper'])
        il, iu = map(F, r['coverage_event_probability_interval'])
        assert 0 <= il == l <= iu <= 1 and l <= u <= 1
        assert F(row['L_exact']) == l and F(row['U_exact']) == u
        assert row['source_parameter'] == r['source_parameter']
        assert row['L_display_down'] == outward(l)
        assert row['U_display_up'] == outward(u, True)
        assert row['constructed_region'] == {'eta_lower': '0', 'eta_upper': str(l), 'upper_inclusive': True}
        assert row['unresolved_region'] == {'eta_lower': str(l), 'eta_upper': str(u), 'lower_inclusive': False, 'upper_inclusive': True}
        assert row['excluded_region'] == {'eta_lower': str(u), 'eta_upper': '1', 'lower_inclusive': False, 'upper_inclusive': True}
        assert F(r['attainability_gap']) == u - l
        assert r['converged'] and iu - il <= F(1, 1000000)
    assert region_seen == expected and len(regions['rows']) == 60

    critical_seen = set()
    for line in texts[NAMES[1]].splitlines():
        if not re.match(r'^\d+ & \d+ &', line):
            continue
        n, nu, t, c = (s.strip() for s in line.rstrip('\\').split('&'))
        data = constants[nu]
        assert int(n) == data['sample_size'] and int(nu) == int(n)-1
        assert F(t) == F(data['student_upper_critical'])
        assert F(c) == F(data['chi_square_lower_critical'])
        assert F(data['student_cdf_interval'][0]) >= F(39,40)
        assert F(data['chi_square_cdf_interval'][1]) <= F(1,40)
        assert F(data['z_plus']) == F('1.281551565545')
        assert F(data['z_plus_cdf_interval'][0]) >= F(9,10)
        critical_seen.add(int(nu))
    assert critical_seen == {11,23,31}

    quoted = [((0,32,None), False, '0.951817'), ((0,32,'4/5'), False, '0.643030'),
              ((3,32,'4/5'), False, '0.000303'), ((3,32,'4/5'), True, '0.186905')]
    for identity, upper, display in quoted:
        assert display in texts[NAMES[0]]
        field = 'information_success_upper' if upper else 'safe_event_success_lower'
        assert display == outward(keyed[identity][field], upper)

    svg = (PRESENT / 'attainability_N32.svg').read_text(encoding='utf-8')
    figure_intervals = re.findall(r'\[(\d+\.\d{6}), (\d+\.\d{6})\]', svg)
    figure_expected = [(outward(keyed[w,32,rho]['safe_event_success_lower']),
                        outward(keyed[w,32,rho]['information_success_upper'], True))
                       for w in range(4) for rho in (None,'1/2','4/5','9/10','1')]
    assert figure_intervals == figure_expected
    presentation_files = []
    for name, digest in presentation['files'].items():
        assert sha(PRESENT / name) == digest, name
        presentation_files.append(name)
    assert presentation['results_tex_sha256'] == sha(MANUSCRIPT / NAMES[2])
    assert summary['converged_rows'] == 60 and summary['unique_integrals'] == 54
    assert F(summary['max_interval_width_exact']) <= F(1,1000000)
    for field in ('new_simulation_calls', 'new_raw_calls', 'replayed_response_calls',
                  'external_evaluation_calls', 'independent_confirmation_samples'):
        assert summary[field] == 0
    forbidden = re.compile(r'\b(?:pipeline|approval|fingerprint|audit|version(?:ing)?|qualification|lock(?:ing)?|certificate)\b|版本|审批|流水线|指纹|资格阶段|门槛|审计', re.I)
    banned_hits = {name: forbidden.findall(text) for name, text in texts.items()}
    assert not any(banned_hits.values()), banned_hits
    local_labels = set(re.findall(r'\\label\{([^}]+)\}', texts[NAMES[1]]))
    local_references = set(re.findall(r'\\(?:eqref|ref)\{([^}]+)\}', texts[NAMES[1]]))
    assert local_references <= local_labels
    assert 'rational source parameters' in texts[NAMES[1]], 'Scope clarification still pending'
    result = {
        'status': 'passed', 'method': 'independent Fraction arithmetic, TeX and SVG text parsing; no production module imported',
        'displayed_comparisons': 60, 'nonempty_comparisons': 12, 'quality_comparisons': 48,
        'exact_requirement_regions': 60, 'n32_svg_numeric_intervals': 20,
        'main_quoted_bounds': 4, 'critical_constant_pairs': 3,
        'all_display_rounding_outward': True, 'formal_plot_endpoints_match_exact_results': True,
        'figure_source_read_review': 'Uses actual safe_event_success_lower and information_success_upper; binary floats solely for drawing, never integral upper substituted for information bound.',
        'all_ec_references_local': True, 'forbidden_internal_language_hits': banned_hits,
        'scope': 'Representation and scientific-mathematics review; no PDF layout verification and no repeated expensive integration audit.',
        'new_simulation_calls': 0, 'source_results_sha256': sha(SOURCE / 'results.json'),
        'source_hashes': {name: sha(MANUSCRIPT / name) for name in NAMES},
        'other_hashes': {'requirements_regions.json': sha(PRESENT / 'requirements_regions.json'),
                         'presentation_check.json': sha(PRESENT / 'presentation_check.json'),
                         'summarize_constructive_attainment.py': sha(ROOT / 'audit/summarize_constructive_attainment.py')},
        'verified_presentation_files': presentation_files,
    }
    destination = ROOT / 'reviews/constructive_attainment_manuscript_numeric_check.json'
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    check()
