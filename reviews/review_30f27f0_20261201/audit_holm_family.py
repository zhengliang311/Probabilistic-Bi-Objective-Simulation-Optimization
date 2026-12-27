"""One bounded server-only review of stored Wilcoxon p-values; no simulations."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def adjusted(rows):
    out, previous = {}, 0.0
    for rank, row in enumerate(sorted(rows, key=lambda r: float(r['wilcoxon_p']))):
        previous = max(previous, min(1.0, (len(rows) - rank) * float(row['wilcoxon_p'])))
        out[row['vs_method']] = previous
    return out


def state(p, delta):
    return 'NS' if p >= 0.05 else ('Win' if delta > 0 else 'Loss')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    rows = list(csv.DictReader(args.input.open(encoding='utf-8')))
    groups = defaultdict(list)
    identities = set()
    for row in rows:
        key = tuple(row[k] for k in ('sample', 'problem', 'budget', 'anchor'))
        identity = key + (row['vs_method'],)
        if identity in identities:
            raise ValueError('Duplicate comparison: ' + str(identity))
        identities.add(identity)
        assert row['anchor'] == 'S-HetMOO', row
        assert int(row['n_paired']) == (20 if row['sample'] == 'original20' else 15)
        groups[key].append(row)
    assert len(groups) == 72, len(groups)
    all_retained, shifts, original_discrepancies = [], [], []
    for key, group in sorted(groups.items()):
        expected = 9 if key[1] in ('ED-Staff-24', 'Microgrid-BESS-24') else 8
        assert len(group) == expected
        old = adjusted(group)
        kept = [r for r in group if r['vs_method'] != 'Tan-GPR-KG-Fixed']
        assert len(kept) == expected - 1
        new = adjusted(kept)
        for row in group:
            if abs(old[row['vs_method']] - float(row['holm_p'])) > 1e-12:
                original_discrepancies.append({**row, 'recomputed_old': old[row['vs_method']]})
        for row in kept:
            method, delta = row['vs_method'], float(row['hv_diff_mean'])
            result = {k: row[k] for k in ('sample', 'problem', 'budget', 'anchor', 'vs_method')}
            result.update(n_paired=int(row['n_paired']), hv_diff_mean=delta,
                          raw_p=float(row['wilcoxon_p']), old_holm=old[method], new_holm=new[method],
                          old_state=state(old[method], delta), new_state=state(new[method], delta))
            all_retained.append(result)
            if result['old_state'] != result['new_state']:
                shifts.append(result)
    assert not original_discrepancies, original_discrepancies
    external = {'BoTorch-qLogNEHVI', 'SAASBO-cMOO', 'MORBO-c', 'hetGP-cParEGO', 'SK-MOO-MOCBA'}
    def counts(selected):
        c = Counter(r['new_state'] for r in selected)
        return {k: c[k] for k in ('Win', 'Loss', 'NS')}
    primary = [r for r in all_retained if r['sample'] == 'original20']
    syn800 = [r for r in primary if r['budget'] == '800' and r['problem'] not in ('ED-Staff-24', 'Microgrid-BESS-24')]
    claims = {
        'synthetic_external_n800': counts(r for r in syn800 if r['vs_method'] in external),
        'synthetic_external_by_method_n800': {m: counts(r for r in syn800 if r['vs_method'] == m) for m in sorted(external)},
        'heteroscedastic_vs_pooled_n800': counts(r for r in syn800 if r['vs_method'] == 'Pooled-S-MOO' and r['problem'] != 'Homo-Null-20'),
        'ordered_spectral_external_n800': counts(r for r in syn800 if r['problem'] == 'HD-Spectral-30' and r['vs_method'] in external),
        'ed_external_by_budget': {b: counts(r for r in primary if r['problem'] == 'ED-Staff-24' and r['budget'] == b and r['vs_method'] in external) for b in ('300', '500', '800')},
        'microgrid_n800_all_comparators': counts(r for r in primary if r['problem'] == 'Microgrid-BESS-24' and r['budget'] == '800'),
        'microgrid_n500_significant': [r for r in primary if r['problem'] == 'Microgrid-BESS-24' and r['budget'] == '500' and r['new_state'] != 'NS'],
        'n800_15seed_by_problem_external': {p: counts(r for r in all_retained if r['sample'] == 'exclude_pilot5' and r['problem'] == p and r['budget'] == '800' and r['vs_method'] in external) for p in sorted({r['problem'] for r in rows})},
    }
    output = {'scope': 'Retained-comparator Holm adjustment of stored raw Wilcoxon p-values only',
              'new_simulations': 0, 'input_comparisons': len(rows), 'groups': len(groups),
              'retained_comparisons': len(all_retained), 'old_holm_discrepancies': original_discrepancies,
              'shift_count': len(shifts), 'shifts_by_sample': dict(Counter(r['sample'] for r in shifts)),
              'shifts': shifts, 'manuscript_claims': claims}
    args.out.mkdir(parents=True, exist_ok=True)
    for name, result in [('HOLM_RETAINED_COMPARISONS.csv', all_retained), ('HOLM_FAMILY_SHIFTS.csv', shifts)]:
        with (args.out / name).open('w', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(all_retained[0]))
            writer.writeheader()
            writer.writerows(result)
    (args.out / 'HOLM_FAMILY_AUDIT.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(output, ensure_ascii=False))


if __name__ == '__main__':
    main()
