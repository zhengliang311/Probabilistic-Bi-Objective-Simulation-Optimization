"""Create new reviewed entrypoints from the preserved predecessor scaffolding."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    target = ROOT/'research_v3/run_second_order_quantile.py'
    test_target = ROOT/'audit/run_second_order_quantile_tests.py'
    if target.exists() or test_target.exists():
        raise FileExistsError('Second-order entrypoints already exist; do not overwrite them')
    source = (ROOT/'research_v3/run_directional_quantile_numeric.py').read_text(encoding='utf-8')
    source = source.replace('Two fixed public geometries for deterministic simultaneous quantile integration.',
                            'Activity-certified second-order Gaussian integration on two fixed public geometries.')
    source = source.replace('from .directional_quantile_numeric import (',
                            'from .directional_quantile_second_order import (')
    source = source.replace('SharedCDFPartition', 'SecondOrderCDFPartition')
    source = source.replace('outputs/directional_quantile_feasibility', 'outputs/second_order_quantile_feasibility')
    source = source.replace('audit/directional_quantile_', 'audit/second_order_quantile_')
    source = source.replace('reviews/directional_quantile_', 'reviews/second_order_quantile_')
    start = source.index('SOURCE_NAMES = (')
    end = source.index('\n\n\ndef sha(', start)
    names = '''SOURCE_NAMES = (
    'research_v3/run_second_order_quantile.py',
    'research_v3/directional_quantile_second_order.py',
    'research_v3/directional_quantile_numeric.py',
    'research_v3/certified_numeric.py',
    'reviews/second_order_quantile_protocol.md',
    'reviews/second_order_quantile_theory_contract.md',
    'reviews/second_order_quantile_audit_design_review.md',
)
EXPECTED_C0 = {1: F(2201411032141, 250000000000), 2: F(8928454763601, 1000000000000)}
PRIOR_NAMES = (
    'outputs/directional_quantile_feasibility/complete.json',
    'outputs/directional_quantile_feasibility/summary.json',
    'outputs/directional_quantile_feasibility/rank1/result.json',
    'outputs/directional_quantile_feasibility/rank2/result.json',
    'outputs/directional_quantile_feasibility/rank1/baseline.json',
    'outputs/directional_quantile_feasibility/rank2/baseline.json',
    'reviews/directional_quantile_output_independent_audit.json',
    'reviews/directional_quantile_reference_integrals.json',
)'''
    source = source[:start]+names+source[end:]
    marker = "        partition = SecondOrderCDFPartition(geometry, c_values, radius=RADIUS)"
    assert source.count(marker)==1
    source = source.replace(marker,
        "        if c_values[4] != EXPECTED_C0[rank]:\n"
        "            raise ValueError('Public conservative constant differs from the fixed previous study')\n"+marker)
    marker = "            'started_at_utc': started_utc,"
    assert source.count(marker)==1
    source = source.replace(marker,
        "            'control_variables': 1, 'candidate_levels': 9,\n"
        "            'fold_factor': 1 if rank == 1 else 2,\n"
        "            'represented_original_domain_regions': run['final_summary']['leaf_count'] * (1 if rank == 1 else 2),\n"+marker)
    source = source.replace("    sources = {name: sha(ROOT / name) for name in SOURCE_NAMES}",
        "    sources = {name: sha(ROOT / name) for name in SOURCE_NAMES}\n"
        "    previous = {name: sha(ROOT / name) for name in PRIOR_NAMES}")
    source = source.replace("'study_role': 'deterministic_public_low_dimensional_numerical_feasibility'",
        "'study_role': 'activity_certified_second_order_low_dimensional_numerical_feasibility'")
    marker = "        'source_hashes': sources, 'pre_execution_evidence_hashes': evidence,"
    assert source.count(marker)==1
    source = source.replace(marker,
        "        'previous_artifact_hashes': previous, 'previous_integrals_repeated': 0,\n"
        "        'new_reference_integrals': 0, 'fold_factors_by_rank': {'1': 1, '2': 2},\n"
        "        'expected_c0_exact': {str(k): str(v) for k,v in EXPECTED_C0.items()},\n"+marker)
    marker = "    save(output / 'summary.json', {"
    assert source.count(marker)==1
    source = source.replace(marker,
        "    for name, digest in previous.items():\n"
        "        if sha(ROOT / name) != digest:\n"
        "            raise ValueError('Previous comparison evidence changed during study: ' + name)\n"+marker)
    tests = (ROOT/'audit/run_directional_quantile_tests.py').read_text(encoding='utf-8')
    tests = tests.replace('directional_quantile_pytest_', 'second_order_quantile_pytest_')
    tests = tests.replace('passed >= 981', 'passed >= 996')
    with target.open('x',encoding='utf-8') as handle:
        handle.write(source)
    with test_target.open('x',encoding='utf-8') as handle:
        handle.write(tests)
    print('Created new runner and complete-test recorder; no numerical evaluations')


if __name__=='__main__':
    main()
