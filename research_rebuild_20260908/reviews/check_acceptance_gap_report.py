"""Independent standard-library verification of acceptance-gap presentation.

Reads saved diagnostic rows and presentation files only. No producer import,
raw response, point reconstruction, fit, optimization, RNG or plotting call.
"""
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
import argparse
import hashlib
import json
import re
import time

ROOT = Path(__file__).resolve().parents[1]
METHODS = ('existing_fixed_order', 'greedy_information_order')
BUDGETS = (60, 240, 960)
COMPONENTS = ('estimation_error_interval', 'support_expansion_interval',
              'variance_scale_shift_interval', 'quantile_bracket_correction_interval')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def local(path):
    path = path.resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError('All input and output files must stay in the research directory')
    return path


def statistics(values):
    values = tuple(Fraction(v) for v in values)
    if not values:
        return None
    return {'count': len(values), 'minimum_exact': str(min(values)),
            'maximum_exact': str(max(values)),
            'mean_exact': str(sum(values, Fraction())/len(values))}


def independently_group(rows):
    groups = {}
    for row in rows:
        key = tuple(row[name] for name in ('world_index', 'design_key', 'budget', 'method'))
        group = groups.setdefault(key, {})
        rep = row['replication']
        assert type(rep) is int and 0 <= rep < 64 and rep not in group
        group[rep] = row
    assert len(groups) == 54 and all(set(g) == set(range(64)) for g in groups.values())
    output = {}
    for key, indexed in groups.items():
        selected = [indexed[i] for i in range(64)]
        display = []
        for row in selected:
            index = row['display_point_index']
            if index is not None:
                assert type(index) is int and 0 <= index < len(row['point_records'])
                display.append(row['point_records'][index])
        component_records = {}
        for name in COMPONENTS:
            endpoints = []
            for point in display:
                components = point.get('signed_components')
                if components is None:
                    continue
                assert name in components
                interval = tuple(Fraction(v) for v in components[name])
                assert len(interval) == 2 and interval[0] <= interval[1]
                endpoints.append(interval)
            count = len(endpoints)
            signs = [sum(lo > 0 for lo, hi in endpoints), sum(hi < 0 for lo, hi in endpoints),
                     sum(lo <= 0 <= hi for lo, hi in endpoints)]
            assert sum(signs) == count
            component_records[name] = {
                'count': count, 'missing_component_count': 64-count,
                'mean_interval_exact': None if not count else
                    [str(sum((v[j] for v in endpoints), Fraction())/count) for j in range(2)],
                'strictly_positive_count': signs[0], 'strictly_negative_count': signs[1],
                'contains_zero_count': signs[2]}
        truth = selected[0]['true_quantile_interval']
        assert all(row['true_quantile_interval'] == truth for row in selected)
        output[key] = dict(zip(('world_index', 'design_key', 'budget', 'method'), key)) | {
            'records': 64, 'accepted_count': sum(row['accepted'] for row in selected),
            'positive_lower_count': sum(row['risk_classification'] == 'positive_lower' for row in selected),
            'physical_region_blocked_count': sum(row['physical_region_blocked'] is True for row in selected),
            'qL_statistics': statistics(row['qL_exact'] for row in selected if row['qL_exact'] is not None),
            'qU_statistics': statistics(row['qU_exact'] for row in selected if row['qU_exact'] is not None),
            'gap_statistics': statistics(row['gap_exact'] for row in selected if row['gap_exact'] is not None),
            'true_quantile_interval': truth, 'display_point_count': len(display),
            'display_branch_counts': dict(Counter(point['branch'] for point in display)),
            'signed_component_descriptions': component_records}
    return output


def check(source, report, audit_path):
    started = time.monotonic()
    completion, audit, provenance = read(source/'complete.json'), read(audit_path), read(report/'provenance.json')
    assert completion['status'] == 'completed' and audit['status'] == 'passed'
    assert audit['diagnostic_complete_sha256'] == provenance['source_complete_sha256'] == sha(source/'complete.json')
    assert audit['diagnostic_output_sha256'] == provenance['source_output_sha256'] == completion['output_sha256']
    assert provenance['independent_audit_sha256'] == sha(audit_path)
    formatter = ROOT/'audit/summarize_acceptance_gap_diagnostic.py'
    assert provenance['generator_sha256'] == sha(formatter)
    for name, digest in completion['output_sha256'].items():
        assert sha(local(source/name)) == digest, name
    for name, digest in provenance['output_sha256'].items():
        assert sha(local(report/name)) == digest, name
    for field in ('new_point_evaluations', 'new_scalar_responses'):
        assert provenance[field] == 0
    rows = read(source/'rows.json'); portfolios = read(source/'portfolios.json')
    witnesses = read(source/'witnesses.json'); source_summary = read(source/'summary.json')
    presented = read(report/'per_design_summary.json')
    assert len(rows) == 3456 and len(portfolios) == 1152 and len(witnesses) == 3
    assert all(presented[name] == 0 for name in ('new_point_evaluations', 'new_scalar_responses', 'new_recommendations'))
    expected = independently_group(rows)
    actual = {tuple(g[n] for n in ('world_index', 'design_key', 'budget', 'method')): g for g in presented['groups']}
    assert len(actual) == len(presented['groups']) == 54 and actual == expected

    plot_sources = []
    for w, witness in enumerate(witnesses):
        assert witness['world_index'] == w and len(witness['keys']) == 3
        for key in witness['keys']:
            true_interval = next(r['true_quantile_interval'] for r in witness['per_design'] if r['design_key'] == key)
            true_midpoint = sum(map(Fraction, true_interval))/2
            curves = []
            for method in METHODS:
                statistics_by_budget = [expected[w, key, n, method]['qL_statistics'] for n in BUDGETS]
                eligible = all(g is not None and g['count'] == 64 for g in statistics_by_budget)
                curve = {'method': method, 'budgets': list(BUDGETS), 'plotted': eligible}
                if eligible:
                    for field in ('mean_exact', 'minimum_exact', 'maximum_exact'):
                        values = [g[field] for g in statistics_by_budget]
                        curve[field] = values
                        curve[field+'_binary64_hex'] = [float(Fraction(v)).hex() for v in values]
                curves.append(curve)
            plot_sources.append({'world_index': w, 'design_key': key, 'curves': curves,
                                 'true_quantile_midpoint_exact': str(true_midpoint),
                                 'true_quantile_midpoint_binary64_hex': float(true_midpoint).hex(),
                                 'feasibility_boundary_exact': '0'})
    assert len(plot_sources) == 9

    table_expected = {}
    portfolio_index = {(p['world_index'], p['replication'], p['method'], p['budget']): p for p in portfolios}
    assert len(portfolio_index) == 1152
    for w in range(3):
        for n in BUDGETS:
            for method in METHODS:
                selected_p = [portfolio_index[w, rep, method, n] for rep in range(64)]
                selected_r = [r for r in rows if (r['world_index'], r['budget'], r['method']) == (w, n, method)]
                assert len(selected_r) == 192
                table_expected[w+1, n, '原' if method == METHODS[0] else '信息'] = [
                    sum(r['accepted'] for r in selected_r),
                    sum(r['risk_classification'] == 'positive_lower' for r in selected_r),
                    sum(p['all_witness_accepted'] for p in selected_p),
                    sum(p['safe_quality_success']['9/10'] for p in selected_p),
                    sum(p['unsafe'] for p in selected_p)]
    text = (report/'REPORT.md').read_text(encoding='utf-8')
    table_actual = {}
    for line in text.splitlines():
        if not re.match(r'^\|[123]\|(?:60|240|960)\|(?:原|信息)\|', line):
            continue
        fields = line.strip('|').split('|')
        key = (int(fields[0]), int(fields[1]), fields[2])
        assert key not in table_actual and len(fields) == 8
        table_actual[key] = list(map(int, fields[3:]))
    assert len(table_actual) == 18 and table_actual == table_expected
    for phrase in ('不是置信区间', '不对未定项补零', '分量均值仅对可重建项计算', '原上界判断', '保守正态分位数上端'):
        assert phrase in text, phrase
    classes = Counter(r['risk_classification'] for r in rows)
    assert all(source_summary['risk_classification_counts'][k] == classes[k] for k in source_summary['risk_classification_counts'])
    assert f'原规则已接受{classes["accepted"]}项' in text
    assert f'正下界阻断{classes["positive_lower"]}项' in text
    assert f'跨零{classes["cross_zero"]}项' in text
    assert f'缺下界{classes["missing_lower"]}项' in text
    # Bind the visual files; their pixels/layout are separately inspected.
    for extension in ('png', 'svg'):
        assert (report/f'acceptance_quantile_bounds.{extension}').is_file()
    source_hashes = {p.relative_to(ROOT).as_posix(): sha(p) for p in (
        source/'complete.json', source/'rows.json', source/'portfolios.json', source/'witnesses.json',
        source/'summary.json', report/'per_design_summary.json', report/'REPORT.md', report/'provenance.json',
        report/'acceptance_quantile_bounds.png', report/'acceptance_quantile_bounds.svg', audit_path, formatter)}
    return {'status': 'passed', 'checked_at_utc': datetime.now(timezone.utc).isoformat(),
            'source_hashes': source_hashes, 'check_source_sha256': sha(Path(__file__)),
            'diagnostic_rows_read': 3456, 'original_portfolio_records_read': 1152,
            'exact_design_summary_groups_checked': 54, 'exact_component_mean_intervals_checked': 216,
            'component_sign_partitions_checked': 216, 'missing_component_counts_checked': 216,
            'risk_endpoint_summary_groups_checked': 162, 'report_condition_rows_checked': 18,
            'plot_panels_checked': 9, 'plot_series_checked': 18,
            'plot_source_values': plot_sources,
            'component_counts': {name: {'reconstructed': sum(g['signed_component_descriptions'][name]['count'] for g in expected.values()),
                                      'missing': sum(g['signed_component_descriptions'][name]['missing_component_count'] for g in expected.values())}
                                 for name in COMPONENTS},
            'plot_scope': 'Exact source mean/minimum/maximum and subsequent binary64 conversion checked; observed ranges are not confidence intervals. Rendering/layout is not checked by this script.',
            'numeric_scope': 'Standard-library Fraction reaggregation only, from saved diagnostic endpoints. No LR point, interval primitive or inference is recomputed.',
            'new_raw_response_values_read': 0, 'new_point_evaluations': 0, 'new_fits': 0,
            'new_optimization_calls': 0, 'new_recommendations': 0, 'new_rng_calls': 0,
            'elapsed_seconds': time.monotonic()-started}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT/'outputs/acceptance_gap_diagnostic')
    parser.add_argument('--report', type=Path, default=ROOT/'outputs/acceptance_gap_summary')
    parser.add_argument('--audit', type=Path, default=ROOT/'reviews/acceptance_gap_output_independent_audit.json')
    parser.add_argument('--output', type=Path, default=ROOT/'reviews/acceptance_gap_report_check.json')
    args = parser.parse_args()
    paths = {name: local(getattr(args, name)) for name in ('source', 'report', 'audit', 'output')}
    if paths['output'].exists():
        raise FileExistsError(paths['output'])
    result = check(paths['source'], paths['report'], paths['audit'])
    with paths['output'].open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')
    print(json.dumps({'status': result['status'], 'groups': result['exact_design_summary_groups_checked'],
                      'elapsed_seconds': result['elapsed_seconds'], 'output_sha256': sha(paths['output'])}))


if __name__ == '__main__':
    main()
