"""Prepare a read-only comparison writer; this builder evaluates no probabilities."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    text = (ROOT / 'audit/summarize_second_order_quantile.py').read_text(encoding='utf-8')
    text = text.replace('second_order_quantile', 'moment_switch_quantile')
    text = text.replace("old=ROOT/'outputs/directional_quantile_feasibility'", "old=ROOT/'outputs/second_order_quantile_feasibility'")
    text = text.replace('Read-only comparison of first- and second-order quantile integrators.',
                        'Read-only comparison of second-order and Gaussian-moment switching integrators.')
    text = text.replace("'Range bounds'", "'Active-branch second order'")
    text = text.replace("('new',colors[col],'Active-branch second order')", "('new',colors[col],'Moments and switching')")
    text = text.replace("('new',.10,colors[col],'Second order')", "('new',.10,colors[col],'Moments and switching')")
    text = text.replace('Reliable Gaussian integration: range and active-branch bounds',
                        'Reliable Gaussian integration: moments and branch switching')
    text = text.replace('活动分支二阶积分界：完整可行性比较', 'Gaussian 矩积分与分支切换：完整可行性比较')
    text = text.replace('新方法包含精确分支化简、二维对称折叠与可靠Taylor余项，这是整个方案的比较，不隔离单一公式的因果效果。',
                        '旧法为活动分支二阶界；新法保持同分支化简、折叠和树策略，增加可靠Gaussian二阶矩及锚定分支切换修正。最终分割可不同，局部非增不等于同时间最终宽度必然更小。')
    text = text.replace("'new_leaf_diagnostic':current['branch_diagnostics']['rows'][i]", "'new_leaf_diagnostic':current['branch_diagnostics']['rows'][i],\n                'moment_switch_diagnostic':current['moment_switch_diagnostics']['rows'][i]")
    text = text.replace('活动 / 零分支 / 回退叶', '活动 / 切换修正 / 零分支 / 回退叶')
    text = text.replace("('verified_active','verified_zero','unresolved_range_fallback')",
                        "('verified_active','moment_switch_corrected','verified_zero','unresolved_range_fallback')")
    marker = "    lines += ['', '![精度与概率比较](precision_comparison.png)', '',"
    insertion = """    lines += ['', '| p | c标签 | 同盒旧法叶宽之和 | 新法叶宽之和 | 同盒宽缩减 | 旧/新余项上界之和 | 切换惩罚上界之和 |',
              '|---|---|---:|---:|---:|---:|---:|']
    for r in rows:
        d=r['moment_switch_diagnostic']
        lines.append(f\"| {r['rank']} | {r['label']} | {float(F(d['full_domain_previous_leaf_width_sum_exact'])):.8g} | \"
            f\"{float(F(d['full_domain_final_leaf_width_sum_exact'])):.8g} | {float(F(d['full_domain_same_cell_width_reduction_exact'])):.8g} | \"
            f\"{float(F(d['full_domain_old_remainder_upper_sum_exact'])):.8g}/{float(F(d['full_domain_moment_remainder_upper_sum_exact'])):.8g} | \"
            f\"{float(F(d['full_domain_switch_penalty_upper_sum_exact'])):.8g} |\")
    lines += ['', '同盒比较只在新方法最终分割上重建旧有效局部界，未重新执行旧积分。余项和惩罚是积分误差上界之和，不是最终根宽的精确分解；锚定积分未扣切换惩罚时不能作为目标下界。', '']
"""
    assert marker in text
    text = text.replace(marker, insertion + marker)
    text = text.replace("'diagnostic_rows':10,'report'", "'diagnostic_rows':20,'report'")
    path = ROOT / 'audit/summarize_moment_switch_quantile.py'
    with path.open('x', encoding='utf-8') as handle:
        handle.write(text)
    print('Created the read-only comparison writer without running it.')


if __name__ == '__main__':
    main()
