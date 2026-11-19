"""Append actual study outcomes; scientific manuscripts remain untouched."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT/name).read_text(encoding='utf-8'))


def new(name, content):
    with (ROOT/name).open('x',encoding='utf-8') as stream:
        stream.write(content)


def main():
    for name in ('reviews/reliable_quantile_inversion_output_independent_audit.json',
                 'reviews/reliable_quantile_inversion_report_check.json',
                 'reviews/reliable_quantile_inversion_next_candidate_check.json'):
        assert read(name)['status'].startswith('passed'),name
    tests=read('audit/reliable_quantile_inversion_pytest_result.json')
    audit=read('reviews/reliable_quantile_inversion_output_independent_audit.json')
    data=read('outputs/reliable_quantile_inversion_summary/report_data.json')
    rows=data['geometries']
    assert len(rows)==2 and all(row['critical_precision_met'] for row in rows)
    table=['| 积分维数 | 可靠临界值区间 | 宽 | 查询数 | 累计叶 | 全部节点 | 校准计算秒数 |',
           '|---|---|---:|---:|---:|---:|---:|']
    for row in rows:
        bracket=row['final_bracket']
        table.append(f"| {row['rank']} | ({float(F(bracket['lower_exact'])):.7f}, {float(F(bracket['upper_exact'])):.7f}] | {float(F(row['critical_bracket_width_exact'])):.7f} | {row['query_count']} | {row['cumulative_leaf_count']} | {row['node_count']} | {row['compute_seconds']:.6f} |")
    progress=f'''# 95%共同临界值可靠反演：实际进展

2026-09-10。内部研究与复现档案，研究方案及统一执行管线 v3.19。本轮实现、两例各一次正式反演、全部新查询独审和完整报告已经完成。两个例子均达到临界宽≤0.01的本轮精度；完整Operations Research研究与投稿目标尚未完成。

## 预算问题的处理

用户关于评价次数预算的提醒已经采纳并写入最新方案。主仿真优化以每种方法实际获得的仿真复制次数 B_sim 计资源；初始化、重复候选观测也计入。方法预算、配对实验实际总生成次数、候选数和宏重复数分别记录，共享旧响应不产生新的独立证据。当前 N=60/240/960/3125 在每候选一次观测的设置中才同时等于不同候选点数；3125并不是一般允许重复仿真问题的评价次数上限。

本次数值校准 B_sim=0。120秒及65536累计叶只约束确定性概率校准的计算开销，不能称作算法的仿真评价预算。每个成功查询根加一叶，每次成功空间拆分再加一叶；所有查询共享额度。叶和特殊函数请求都不是仿真调用，也不必等成本。报告同时保存精度对工作量及时间的曲线，实际先触发的条件如实显示。

两例都在达到目标精度时终止，未触及任何资源上限。因此本次报告的是该实现达到精度所消耗的实际数值工作量与时间，而不是把120秒设定当成达标。若超时，只能说明该次实现未在上限内完成，不能否定统计方法或推断数学不可能。未来主算法应同时报告拟合、采集函数优化、校准和真实评价耗时；异质评价补充总评价成本，复用校准同时报告首次成本及以实际复用次数为分母的摊销成本。具体证据和一手出处见 [预算独审](reviews/reliable_quantile_inversion_budget_review.md)。

## 完整数值结果

两个公开合成例各一个控制变量 t、九候选水平；p=1/2是未知均值系数个数和Gaussian积分维数。原问题仍为5个控制变量、每维5个水平，共3125候选，未知均值系数6个。

{chr(10).join(table)}

初始已证区间来自上一轮 F(4)<0.95≤F(8) 的完整概率证据。两例均完成9次成功中点判定，最终宽1/128=0.0078125，保留可靠上端4.15625与4.109375。判号只使用包含截断尾的CDF区间；内部概率宽足够小但仍跨0.95时不能判为成功。零次原端点重新积分，零次保守常数重新求解，零次新增参考积分。

当前可靠上端满足共同覆盖下界≥0.95；临界宽0.01仅保证同一上界族的额外项≤0.01 aₓS。它不同于物理可行概率0.9、90%终端质量或完整研究目标。两例相对原有效c=8的上端明显缩小，但这一现象不能直接外推原六参数域的校准或高质量推荐。

全部18条查询、精确有理CDF、原子分割、端点来源、2120条判号状态、50行数值工作计数与2142条画图数据见 [完整报告](outputs/reliable_quantile_inversion_summary/REPORT.md)。二维最后一次查询用了1447叶；这说明靠近0.95的精确判号仍可能占主要开销。查询完成即冻结计数，所有树在计算结束后延迟写出。一维/二维转换写入约0.177401/5.924480秒，单列在校准时间之外；几何准备已包含在校准计算时间内。

## 实际验证与保留范围

完整回归 {tests['passed']} 项通过，耗时 {tests['wall_seconds']:.6f} 秒。独立复核 {audit['queries_checked']} 次查询、{audit['nodes_checked']} 个节点和{audit['split_steps_checked']}次拆分，耗时{audit['elapsed_seconds_total']:.6f}秒，未决审计项0。精确树、代数和CDF判号与90位特殊函数包含检查范围分别说明；后者不是第二份全流程向外区间证明。旧七项完成参考和三项未完状态保留，旧c参考没有被宣称直接验证新的中点。

实施测试中两次临时目录权限错误保留；root环境25项局部与1056项完整测试实际通过。首次数学审计入口沿用了五c检查，已保存该适配失败，修复新审计中的单c检查后完成全量独审；没有修改旧积分核或重跑正式反演。报告中的端点以精确有限小数显示，CDF显示向外舍入；独立展示核对及PNG视觉检查通过。

新增响应、旧响应数值解析、拟合、推荐、性能评价、原域校准及随机数调用均0。既有全域观测实验600000响应及90%安全质量成功16/64、16/64、5/64保持。原五点二维面板c=0/2未达旧精度也保持，不因本次反演成功而更改历史结果。

## 后续工作与投稿范围

根据实际结果采用 [下一研究任务](reviews/reliable_quantile_inversion_next_candidate.md)，先解决原问题校准的可扩展性及适用条件。不得无限停留在小例，也不未经验证把低维常数搬到六参数域；新任务的具体对象、预算分账和成功标准以该文为准。该后续正式研究尚未执行，不预设成功。

ZIP的Theory Notes与References继续作为需逐命题核对适用条件的理论/文献材料；当前仅支持已证明的固定设计Gaussian模型，不能替代一般异方差、自适应采样或未知方差形状情形的证明。准备投稿文本时仅纳入实际使用且已证明的假设、命题、证明与一手来源。主文和电子补充材料本轮未改，所有内部版本、管线和审计记录留在不可投稿的复现档案。

本轮方案见 [研究方案](Research_Plan_v3.19.md)、[执行管线](Unified_Pipeline_v3.19.md)；完整性检查见 [验收记录](audit/reliable_quantile_inversion_delivery_validation.json)。
'''
    new('Progress_20260910_ReliableQuantileInversion.md',progress)
    appendix=f'''

## 本轮实际完成（2026-09-10）

两例各一次正式反演完成，均9次有效中点判号、临界宽1/128。p1有效括号(4.1484375,4.15625]，0.434721秒/累计86叶；p2为(4.1015625,4.109375]，38.960044秒/累计2034叶。两者由精度条件终止，不是时间/工作量耗尽。新增仿真评价0，120秒与65536叶仅内层数值上限。

{tests['passed']}项完整测试、18查询4222节点全部独审、完整展示及视觉检查通过。全部失败/历史结果保留，主文及EC未改。详见[实际进展](Progress_20260910_ReliableQuantileInversion.md)和[完整报告](outputs/reliable_quantile_inversion_summary/REPORT.md)。下一项按[已审候选](reviews/reliable_quantile_inversion_next_candidate.md)执行，尚未进行下一正式研究。
'''
    for name in ('Research_Plan_v3.19.md','Unified_Pipeline_v3.19.md'):
        with (ROOT/name).open('a',encoding='utf-8') as stream:
            stream.write(appendix)
    prefix='''# OR研究重构与复现入口

**当前入口：** [研究方案v3.19](Research_Plan_v3.19.md)、[统一执行管线v3.19](Unified_Pipeline_v3.19.md)、[实际进展](Progress_20260910_ReliableQuantileInversion.md)、[完整报告及图](outputs/reliable_quantile_inversion_summary/REPORT.md)。

已纠正预算口径：主仿真优化按实际仿真复制次数，本轮0；120秒与65536累计叶仅内层校准计算资源。两个低维例均完成95%共同临界值可靠反演，临界宽0.0078125达标；p1 0.435秒/86叶，p2 38.960秒/2034叶。1056项测试和全部18查询4222节点独审通过。

原5维、每维5值、3125候选及6未知均值系数问题保持，原域质量仍未达研究目标。采用[下一具体任务](reviews/reliable_quantile_inversion_next_candidate.md)，其正式研究尚未执行。主文/EC未改，完整OR投稿尚未就绪。

## 既往v3.18入口（以下为各轮当时记录）

'''
    old=(ROOT/'README.md').read_text(encoding='utf-8')
    (ROOT/'README.md').write_text(prefix+old,encoding='utf-8')
    old=(ROOT/'Review_and_Decisions.md').read_text(encoding='utf-8')
    heading='## 当前决策：矩积分及切换修正完成，按实际诊断确定后续'
    assert heading in old
    decision='''## 当前决策：评价次数与数值开销分账，低维共同临界值反演完成

采纳用户的预算质疑：每种方法以实际获得的仿真复制次数计主预算；当前120秒与65536叶仅数学校准内层资源，本轮仿真评价0。两例95%临界值括号分别为(4.1484375,4.15625]和(4.1015625,4.109375]，宽均1/128；1056项测试与4222节点独审通过。详见[实际进展](Progress_20260910_ReliableQuantileInversion.md)、[预算复核及一手来源](reviews/reliable_quantile_inversion_budget_review.md)。

按[研究方案v3.19](Research_Plan_v3.19.md)完成本轮。采纳[下一候选](reviews/reliable_quantile_inversion_next_candidate.md)，继续原问题可扩展性研究，尚未正式执行。小例校准成功不等于原六参数域或高质量推荐已成功；旧结果和主文/EC保持，完整OR目标尚未达成。

## 既往v3.18决策

'''
    (ROOT/'Review_and_Decisions.md').write_text(old.replace(heading,decision+heading,1),encoding='utf-8')
    image=ROOT/'outputs/reliable_quantile_inversion_summary/critical_width_work_and_time.png'
    with Image.open(image) as handle:
        dimensions=list(handle.size)
    qa=dict(status='passed',checked_at_utc=datetime.now(timezone.utc).isoformat(),
            image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),image_dimensions=dimensions,
            method='Root inspected the actual PNG using view_image after report creation; independent checker verifies source numbers.',
            checks=['Both work and time axes explicitly describe deterministic calibration',
                    'All curves and target readable without clipping or overlapping labels',
                    'Simulation evaluations clearly zero; p1 and p2 not control-variable counts'],
            new_integral_evaluations=0)
    new('audit/reliable_quantile_inversion_visual_qa.json',json.dumps(qa,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(dict(status='completed',current_plan='v3.19',full_suite=tests['passed'],submission_ready=False)))


if __name__=='__main__':
    main()
