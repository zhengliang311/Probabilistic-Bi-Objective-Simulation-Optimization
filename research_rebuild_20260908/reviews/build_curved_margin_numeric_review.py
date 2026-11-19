"""Summarize the independently audited fixed panel without new integration."""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
REVIEWS = ROOT / 'reviews'
SOURCE = ROOT / 'outputs/curved_margin_fixed_panel'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def outward(value, upper=False, places=9):
    scaled = F(value) * 10**places
    integer = -(-scaled.numerator // scaled.denominator) if upper else scaled.numerator // scaled.denominator
    return f'{integer // 10**places}.{integer % 10**places:0{places}d}'


def main():
    audit = read(REVIEWS / 'curved_margin_panel_numeric_audit.json')
    assert audit['status'] == 'passed' and audit['results_sha256'] == sha(SOURCE / 'results.json')
    rows, summary = read(SOURCE / 'results.json'), read(SOURCE / 'summary.json')
    selected = [row for row in rows if row['integral_evaluated']]
    detail = []
    for row in selected:
        curve_l, curve_u = map(F, row['curve_event_probability_interval'])
        full_l, full_u = map(F, row['comparison']['old_full_event_probability_interval'])
        assert full_l > 0 and 2 * curve_u < full_l
        detail.append({'condition_id': row['condition_id'], 'world': row['world'], 'budget': row['budget'],
            'kappa': row['kappa'], 'rho': row['rho'], 'curve_interval_exact': list(map(str, (curve_l, curve_u))),
            'full_interval_exact': list(map(str, (full_l, full_u))),
            'curve_upper_over_full_lower_exact': str(curve_u / full_l),
            'full_lower_minus_curve_upper_exact': str(full_l - curve_u),
            'twice_curve_upper_strictly_below_full_lower': True})
    groups = []
    for kappa in ('1/200', '1/100', '1/50', '3/100', '1/20'):
        group = [row for row in detail if F(row['kappa']) == F(kappa)]
        lower = min(F(row['curve_interval_exact'][0]) for row in group)
        upper = max(F(row['curve_interval_exact'][1]) for row in group)
        ratio = max(F(row['curve_upper_over_full_lower_exact']) for row in group)
        groups.append({'kappa': kappa, 'condition_rows': 48, 'integrated_rows': len(group),
            'excluded_rows': 48-len(group), 'curve_probability_range_outward_9': [outward(lower), outward(upper, True)],
            'maximum_curve_upper_over_full_lower_outward_9': outward(ratio, True)})
    max_ratio = max(F(row['curve_upper_over_full_lower_exact']) for row in detail)
    min_gap = min(F(row['full_lower_minus_curve_upper_exact']) for row in detail)
    qmax = [F(read(path)['integration']['q_max_exact']) for path in (SOURCE / 'integration_records').glob('*.json')]
    assert len(qmax) == audit['unique_integrals'] and max(qmax) < 256
    result = {'status': 'passed', 'results_sha256': audit['results_sha256'],
        'numeric_audit_sha256': sha(REVIEWS / 'curved_margin_panel_numeric_audit.json'),
        'strict_full_event_separations': len(detail), 'strict_below_half_full_event': len(detail),
        'maximum_curve_upper_over_full_lower_exact': str(max_ratio),
        'maximum_curve_upper_over_full_lower_outward_9': outward(max_ratio, True),
        'minimum_full_lower_minus_curve_upper_exact': str(min_gap),
        'minimum_full_lower_minus_curve_upper_downward_9': outward(min_gap),
        'kappa_groups': groups, 'integrated_counts_by_world': dict(sorted(Counter(row['world'] for row in selected).items())),
        'integrated_counts_by_budget': dict(sorted(Counter(row['budget'] for row in selected).items())),
        'all_unique_integrals_have_zero_omitted_tail': True, 'largest_q_max_outward_9': outward(max(qmax), True),
        'rows': detail, 'new_simulation_calls': 0, 'new_integrations': 0,
        'scope': 'Only sufficient-event comparisons; curve upper is not an algorithm-success upper bound.'}
    output = REVIEWS / 'curved_margin_panel_comparison_summary.json'
    report = REVIEWS / 'curved_margin_panel_numeric_review.md'
    snapshots = REVIEWS / 'curved_margin_panel_numeric_audit_sources'
    assert not output.exists() and not report.exists() and not snapshots.exists()
    table = '\n'.join('| {kappa} | {integrated_rows} | {excluded_rows} | [{lo}, {hi}] | {ratio} |'.format(
        **item, lo=item['curve_probability_range_outward_9'][0], hi=item['curve_probability_range_outward_9'][1],
        ratio=item['maximum_curve_upper_over_full_lower_outward_9']) for item in groups)
    core = read(SOURCE / 'protocol.json')['source_hashes']['research_v3/curved_margin_condition.py']
    content = f'''# 固定曲线余量面板：独立数学与数值审查

审查结论：**通过**。本次审查仅核查新增的固定 240 行解析面板；没有读取仿真响应、调用仿真器、重跑旧 54 个完整积分或改变固定参数。受审结果为 `outputs/curved_margin_fixed_panel`，结果 SHA256 为 `{audit['results_sha256']}`；曲线核心 SHA256 为 `{core}`。

## 数学对象与适用范围

受审概率是既定、固定样本量 Gaussian 推荐规则的一个充分事件。令 ν=N−1，T 为预先确定的设计顺序的精度和，s 为同一达标余量组合的最小已知标准差，r 为已证 Φ(r)≤0.9+κ 且 r>z₊ 的有理数。计算对象严格为

`∫_[c,c(r/z₊)²] {{Φ(√T·s·r − (t/√ν + √(T/c)·s·z₊)√q) − Φ(−t√(q/ν))}} f_χ²ν(q) dq`。

积分域内两正态 CDF 的差非负；它表示覆盖事件内、同一余量组合必被接受的概率。源参数余量条件及正超体积条件通过后，积分的**下端**才是实际安全质量成功概率的下界。其上端仅约束这个充分事件。93 行质量条件不满足而未积分，不是 93 次算法失败，也不是计算出了 93 个零概率事件。三种样本量分别采用单次查看的 5% 同时误差分配；这不是跨三个样本量的联合保证。

## 独立复算范围

- 5 条分位记录完整重放 200 次有理二分，以 160 位独立 `erfc` 核对 215 个 CDF 包络。初始端点、每次移动方向、40 次停止理由、最终宽度及 r 的可用条件全部一致；固定宽度小于 10⁻¹²。
- 独立重建 32 个公开设计、四个源参数及每个源参数下的真实 Gaussian 概率。完整枚举包括空集在内的 5489 个容量不超过三的组合，以有理数包含—排除计算超体积。核查全部 240 行、7680 个尺度阈值，证明集/可能集、全部最优值及所取最高可证明最小尺度的见证均一致。旧 24 行余量记录亦以独立概率与完整组合重新核对。
- 147 行成立条件对应 126 个实际新增积分，21 行复用数学对象完全相同的记录；其余 93 行未积分。126 个积分全部达到既定 10⁻⁶ 绝对包络宽度，包含 8710 个终端子区间和 8584 次拆分。
- 每个新积分用 100 位独立算术核对系数、临界常数、全部子区间的中点值、正态导数范围、χ² 密度/质量及二阶误差界；以精确分数重放最大不确定度优先的拆分、加和、交集及收敛标记。126 个新积分另以 50 位独立求积复算，均在保存的可靠包络内。本面板全部 q 上端小于 256，遗漏尾项均为零。
- 全部 240 行与同世界、同 N、同 ρ 的旧完整覆盖且达标积分及信息论上界精确配对。每条已发布下界不高于对应的两个旧上界；所有缓存身份、条件索引和状态与结果汇总一致。

高精度特殊函数与求积是独立数值诊断，不替代解析证明。可靠性依据仍是已另行审查的定向舍入、解析函数包络、局部二阶导数界及 `M₂h³/24` 中点误差。审计器只导入独立审计辅助文件与标准库/mpmath，不导入生产分位、几何、判定或积分模块。

## 已证的数值含义

下表保留所有五个预设 κ。范围是对应可积分行的概率包络端点汇总，下端向下、上端及比值向上保留九位小数；它不是置信区间汇总，也不是从五个余量中挑出的最优设定。

| κ | 已积分行 | 未积分行 | 曲线事件概率包络范围 | 最大 U曲线/L完整 的上界 |
|---:|---:|---:|---:|---:|
{table}

全部 147 个可积分条件都严格满足 `2·U曲线 < L完整`。最大的端点比值向上为 **{outward(max_ratio, True)}**；因而每一条新曲线事件概率都能证明不足旧完整覆盖且达标事件概率的一半。最小 `L完整−U曲线` 向下为 {outward(min_gap)}。这是可靠端点的逐条件比较，未依赖普通浮点估计或数值区间重叠的猜测。

这说明统一余量及单个组合的充分条件在当前固定面板中损失明显。曲线扩展相对于相同 r 的矩形充分事件在数学上严格增加，但仍包含在既有的完整覆盖且达标事件内，不能把它描述为新的推荐算法、较旧完整成功下界更强的方法、或实际成功率改善。93 个未满足条件的行不能借由放大积分精度解决；对这些行尚未得到要积分的正质量见证。没有给定应用目标 η，因此没有宣布应用充分性。

下一步若要了解原规则的实际安全质量成功率，可先严格定义包含覆盖失败区域的完整输出事件，并按最终推荐组合的真实可行性分解，再证明可计算表达。当前结果没有证明该候选表达、没有计算该事件，也没有把曲线积分上端当作实际成功率上端。

## 复现材料与成本

主要材料：`audit_curved_margin_panel_numeric.py`、`curved_margin_panel_numeric_audit.json`、`curved_margin_panel_comparison_summary.json`，以及 `curved_margin_panel_numeric_audit_sources` 中保存的独立审计源文件副本。独立辅助文件为 `attainment_audit_helpers.py`。

生产计算耗时 {summary['elapsed_seconds']:.3f} 秒；独立复算耗时 {audit['elapsed_seconds']:.3f} 秒，后者含等待生产记录写完的时间。两者分别报告，不应相加解释为采样成本。本次新增仿真、响应重放、外部评价和独立确认样本均为零。240 行共享源参数、嵌套样本量或积分记录，是相关的解析条件，不是 240 个独立实验。
'''
    with output.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2); handle.write('\n')
    with report.open('x', encoding='utf-8') as handle:
        handle.write(content)
    snapshots.mkdir()
    manifest = {}
    for path in (REVIEWS / 'audit_curved_margin_panel_numeric.py', REVIEWS / 'attainment_audit_helpers.py', Path(__file__)):
        data = path.read_bytes()
        (snapshots / path.name).write_bytes(data)
        manifest[path.name] = hashlib.sha256(data).hexdigest()
    (snapshots / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({key:value for key,value in result.items() if key != 'rows'}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
