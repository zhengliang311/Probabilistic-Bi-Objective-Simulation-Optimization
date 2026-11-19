"""Independent source and outward-number review of the four new TeX sections."""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
MAN=ROOT/'manuscript'
NAMES=('full_recommendation_law_scientific_section.tex','full_recommendation_law_ec_section.tex',
       'full_success_enclosure_results_scientific_section.tex','full_success_enclosure_results_ec_section.tex')
WRAPPERS=('main_scientific_core.tex','electronic_companion_scientific_core.tex')
RHOS=(F(1,2),F(4,5),F(9,10),F(1))
WORLDS=((F(-1,20),F(3,5)),(F(-1,20),F(7,5)),(F(1,5),F(3,5)),(F(1,5),F(7,5)))


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def ceil9(value):
    z=F(value)*10**9;n=-(-z.numerator//z.denominator)
    return f'{n//10**9}.{n%10**9:09d}'


def expanded(path,seen=None):
    seen=[] if seen is None else seen
    if path in seen:raise AssertionError('Recursive or repeated TeX input')
    seen.append(path)
    value=path.read_text(encoding='utf-8')
    def include(match):
        name=match.group(1)
        child=path.parent/(name if name.endswith('.tex') else name+'.tex')
        return expanded(child,seen)
    return re.sub(r'\\input\{([^}]+)\}',include,value)


def main():
    destination=ROOT/'reviews/full_recommendation_law_manuscript_numeric_check.json'
    report=ROOT/'reviews/full_recommendation_law_manuscript_review.md'
    if destination.exists() or report.exists():raise FileExistsError('Preserve previous reviews')
    source=ROOT/'outputs/full_success_enclosure_derivation/results.json'
    rows=read(source);data={(x['world'],x['budget'],F(x['rho'])):x for x in rows}
    numerical=read(ROOT/'reviews/full_success_enclosure_derivation_independent_audit.json')
    assert numerical['status']=='passed' and numerical['source_results_sha256']==sha(source)
    assert len(rows)==len(data)==48
    text={name:(MAN/name).read_text(encoding='utf-8') for name in NAMES}
    ec=text[NAMES[3]];main_table=text[NAMES[2]]
    assert '\\begin{tabular}{rrrr}' in main_table
    ec_checked=[]
    for line in ec.splitlines():
        if not re.match(r'^[1-4]\s*&\s*(12|24|32)\s*&',line):continue
        parts=[x.strip() for x in line.split('&')]
        assert len(parts)==6
        world,n=int(parts[0])-1,int(parts[1])
        for rho,part in zip(RHOS,parts[2:]):
            shown=re.findall(r'\d+\.\d{9}',part)
            row=data[world,n,rho]
            assert shown==[row['display_9digits']['lower'],row['display_9digits']['upper']]
            lo,hi=map(F,row['actual_safe_quality_success_interval'])
            assert F(shown[0])<=lo<=hi<=F(shown[1])
            ec_checked.append((world,n,str(rho),shown))
    assert [(w,n,F(r)) for w,n,r,_ in ec_checked]==[(w,n,r) for w in range(4) for n in (12,24,32) for r in RHOS]
    main_checked=[]
    for line in main_table.splitlines():
        match=re.match(r'^\$\(([-\d.]+),([-\d.]+)\)\$\s*&',line)
        if not match:continue
        parameter=tuple(map(F,match.groups()));world=WORLDS.index(parameter)
        parts=[x.strip() for x in line.split('&')]
        assert len(parts)==4
        shown=[re.search(r'\d+\.\d{9}',part).group() for part in parts[1:]]
        row=data[world,32,F(4,5)]
        assert shown==[row['display_9digits']['lower'],row['display_9digits']['upper'],ceil9(row['information_upper_exact'])]
        main_checked.append({'world':world,'budget':32,'rho':'4/5','numbers':shown})
    assert [x['world'] for x in main_checked]==list(range(4))
    assert '0.050001000' in main_table
    assert max(F(x['interval_width_exact']) for x in rows)<=F('0.050001000')
    assert all(x['active_upper_candidates']==['coverage_plus_delta'] and F(x['tightening_from_information_exact'])>0 for x in rows)
    assert data[3,32,F(4,5)]['display_9digits']['upper']=='0.050304547'
    assert data[0,32,F(4,5)]['display_9digits']=={'lower':'0.643030050','upper':'0.693031051'}
    for number in ('0.050304547','0.643030050','0.693031051'):assert number in main_table
    for value in ('9649/19600','547/1225','989/2450','3469/19600'):assert value in ec
    presentation=read(ROOT/'outputs/full_success_enclosure_summary/presentation_check.json')
    assert presentation['rows']==48 and presentation['results_sha256']==sha(source)
    assert presentation['all_display_directions_verified']
    for key,digest in presentation['scientific_source_hashes'].items():assert sha(ROOT/key)==digest
    assert len(presentation['main_table_rows'])==4 and len(presentation['complete_ec_rows'])==48
    for row in presentation['main_table_rows']:
        data_row=data[row['world'],row['budget'],F(row['rho'])]
        assert row['lower']==data_row['display_9digits']['lower'] and row['upper']==data_row['display_9digits']['upper']
        assert row['information_upper']==ceil9(data_row['information_upper_exact'])
    for row in presentation['complete_ec_rows']:
        assert row['display_9digits']==data[row['world'],row['budget'],F(row['rho'])]['display_9digits']
    assert r'a_{\rm raw}=vQ/c' in text[NAMES[1]]
    assert r'y=\theta+\sqrt{v/T}(Z+t\sqrt{Q/\nu})' in text[NAMES[1]]
    assert 'This is a set decomposition' in text[NAMES[0]]
    assert 'that calculation is not reported here' in ec
    forbidden=re.compile(r'\b(?:audit|pipeline|approval|fingerprint|version|gate|certificate|qualification|lock)\b',re.I)
    assert not any(forbidden.search(value) for value in text.values())
    doc_stats={}
    for name,new_names in ((WRAPPERS[0],(NAMES[0],NAMES[2])),(WRAPPERS[1],(NAMES[1],NAMES[3]))):
        body=expanded(MAN/name)
        labels=re.findall(r'\\label\{([^}]+)\}',body)
        assert len(labels)==len(set(labels))
        for filename in new_names:
            refs=re.findall(r'\\(?:eqref|ref)\{([^}]+)\}',text[filename])
            assert set(refs)<=set(labels),(name,filename,set(refs)-set(labels))
        wrapper=(MAN/name).read_text(encoding='utf-8')
        assert wrapper.count('\\input{'+new_names[0].removesuffix('.tex')+'}')==1
        assert text[new_names[0]].count('\\input{'+new_names[1].removesuffix('.tex')+'}')==1
        doc_stats[name]={'unique_labels':len(labels),'new_section_references_resolve_in_same_document':True}
    result={'status':'passed','source_results_sha256':sha(source),
        'derived_result_audit_sha256':sha(ROOT/'reviews/full_success_enclosure_derivation_independent_audit.json'),
        'scientific_source_hashes':{name:sha(MAN/name) for name in NAMES+WRAPPERS},
        'ec_interval_rows':48,'ec_numeric_endpoints':96,'main_table_rows':main_checked,
        'main_table_numbers':12,'source_optima_exact':['9649/19600','547/1225','989/2450','3469/19600'],
        'all_48_active_coverage_plus_delta':True,'all_48_strictly_below_information_upper':True,
        'all_display_directions_independently_checked':True,'same_document_references':doc_stats,
        'internal_project_terms_in_new_scientific_sections':False,
        'full_distribution_execution_claimed':False,'complete_distribution_integrals_performed':0,
        'new_CDF_evaluations':0,'new_integrals':0,'new_simulation_calls':0,
        'production_or_presentation_modules_imported':False,'audit_source_sha256':sha(Path(__file__)),
        'visual_or_compilation_QA_performed_by_this_auditor':False}
    with destination.open('x',encoding='utf-8') as handle:json.dump(result,handle,ensure_ascii=False,indent=2);handle.write('\n')
    content='''# 完整推荐律新科学小节：独立数学与数字审查

2026-09-09。**通过。** 本次完整只读审查四个新科学小节及两个独立文档的接入关系，未修改科学源文件或生成器。受审六个文件的 SHA256、所有数字检查及引用结果见 `full_recommendation_law_manuscript_numeric_check.json`。

## 理论与范围

有限设计线分层给出整个开放单元的顺序不变证明，明确保留所有截断原像以及共同饱和的正概率区域。一般阈值图的零测性来自条件连续性，未用于删除饱和区域。公开参数退化、位置下界相等、上界饱和和设计等值组的处理与新严格证明一致。

实际推荐保持前沿优化的确定性并列规则以及零超体积时非空回退。四类按实际输出划分；没有用“存在一个安全高质量子集”代替实际被选组合。CDF 未定情况下的证明/可能集合方向、质量不足的严格不等号以及达标的非严格不等号均正确。

一般边界 `A−B√q` 的坐标变换方向正确，EC 已明确写出未裁剪 y 与 a_raw。正态两侧导数界可相加，符号任意的 B 使用绝对值界；无穷端点、直接卡方质量及带顺序前提均被说明。全局累计误差与单一遗漏尾质量仍被列为完整输出概率计算的必要条件，没有宣称本轮已经完成四类概率积分。

`P=I_cov+P(Eᶜ∩实际安全达标)` 以及加 δ 的上界是已知覆盖事件的集合分解。新主文明确说这是沿用已建立的概率界，没有包装为新发明。新上端仅适用于指定固定规则，KL 上界独立保留更广的算法类范围。宽度包括旧积分误差，不是恰好 0.05。H₀ 的正性与两旧研究相同阈值已由独立 48 行推导审查确认。

## 数值与接入

- 不导入任何生产或展示模块，直接从已独立审过的 48 行精确结果复核 EC 的全部 96 个九位端点。
- 主表固定 N=32、ρ=0.8，完整列出四个源参数。其 4×3 个数字（下端、指定规则上端、KL 上端）及正文所引用的三个概率端点均与相同源行精确对应，方向正确。EC 保留另外所有情况，没有把主表四行冒称完整结果。
- 全 48 行上端的最小项都是覆盖积分上端加 1/20，并均严格低于对应 KL 上界。最大宽度的显示上界 0.050001000 正确。四个 H₀ 的分数与源参数顺序一致。
- 主表列规格已与四个实际列一致。主文及 EC 的新增输入各接入一次；新增小节的全部公式/表/章节引用在各自独立文档中有定义，无跨 PDF 未定义引用。
- 新小节未使用版本、资格、审批、锁、指纹、门槛、流水线或证书等内部项目语言。没有新增模拟结果、经验成功率点估计或算法性能改进的宣称。

这些结果更精确地描述原固定规则，并不提高其性能。继续完整分布计算的科学价值应主要由区分弃权、不安全与安全低质量的诊断需求决定，或由一个事先给定的决策目标是否落在剩余区间内决定；本轮未选择这样的应用目标。

本审查仅执行源级数学、精确数字及引用核查，没有执行 LaTeX 编译或目视版面检查。根代理另行负责这两项，因此此报告不替代最终 PDF 视觉验证，也不判断整篇稿件已达到 Operations Research 的篇幅或科学贡献要求。
'''
    with report.open('x',encoding='utf-8') as handle:handle.write(content)
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
