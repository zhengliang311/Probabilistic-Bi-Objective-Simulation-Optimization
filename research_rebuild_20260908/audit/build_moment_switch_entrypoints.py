"""Create distinct entrypoints while keeping the preceding study immutable."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def create(relative, content):
    with (ROOT / relative).open('x', encoding='utf-8') as handle:
        handle.write(content)


def main():
    runner = (ROOT / 'research_v3/run_second_order_quantile.py').read_text(encoding='utf-8')
    runner = runner.replace('second_order_quantile', 'moment_switch_quantile')
    runner = runner.replace('directional_quantile_second_order', 'directional_quantile_moment_switch')
    runner = runner.replace('SecondOrderCDFPartition', 'MomentSwitchCDFPartition')
    runner = runner.replace('Activity-certified second-order Gaussian integration', 'Gaussian moment and branch-switching integration')
    runner = runner.replace('activity_certified_second_order_low_dimensional_numerical_feasibility',
                            'gaussian_moment_switching_low_dimensional_numerical_feasibility')
    runner = runner.replace("    'research_v3/directional_quantile_moment_switch.py',",
                            "    'research_v3/directional_quantile_moment_switch.py',\n    'research_v3/directional_quantile_second_order.py',")
    runner = runner.replace('outputs/directional_quantile_feasibility/', 'outputs/second_order_quantile_feasibility/')
    runner = runner.replace("    'reviews/directional_quantile_output_independent_audit.json',",
                            "    'reviews/second_order_quantile_output_independent_audit.json',\n    'reviews/directional_quantile_output_independent_audit.json',")
    create('research_v3/run_moment_switch_quantile.py', runner)
    recorder = (ROOT / 'audit/run_second_order_quantile_tests.py').read_text(encoding='utf-8')
    recorder = recorder.replace('second_order_quantile', 'moment_switch_quantile').replace('passed >= 996', 'passed >= 1009')
    create('audit/run_moment_switch_quantile_tests.py', recorder)
    test = (ROOT / 'research_v3/tests/test_second_order_quantile_runner.py').read_text(encoding='utf-8')
    test = test.replace('run_second_order_quantile', 'run_moment_switch_quantile')
    create('research_v3/tests/test_moment_switch_quantile_runner.py', test)
    print('Created runner, complete-suite recorder, and resource/diagnostic tests without executing integrals.')


if __name__ == '__main__':
    main()
