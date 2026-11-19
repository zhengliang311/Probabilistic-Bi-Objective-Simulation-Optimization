"""Independently verify every numerical row in the sampling-design report."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'outputs/sampling_design_information'
RECOVERY=ROOT/'outputs/sampling_design_information_recovered'
REPORT=ROOT/'outputs/sampling_design_information_summary/REPORT.md'
text=REPORT.read_text(encoding='utf-8')
load=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
METHODS=('existing_fixed_order','greedy_information_order')
LABELS=('原有固定顺序','确定性贪心信息顺序')
BUDGETS=(60,240,960)

def up(value):
    value=F(value)
    scaled=-(-value.numerator*10**6//value.denominator)
    return f'{scaled//10**6}.{scaled%10**6:06d}'

def stats(record):
    return '/'.join(up(record[name]) for name in ('minimum_exact','mean_exact','maximum_exact'))

sources={REPORT.relative_to(ROOT).as_posix():sha(REPORT)}
numeric_rows=0
for method,label in zip(METHODS,LABELS):
    for n in BUDGETS:
        path=SOURCE/'rows'/f'{method}_n{n}.json'
        row=load(path);sources[path.relative_to(ROOT).as_posix()]=sha(path)
        link=f'[精确原记录](../sampling_design_information/rows/{method}_n{n}.json)'
        expected=f"| {label} | {n} | {stats(row['h_statistics'])} | {stats(row['ell_statistics'])} | {up(row['M00_exact'])} | {link} |"
        assert expected in text, (method,n,'all-six-information-scalars')
        expected=f"| {label} | {n} | {row['h_statistics']['maximum_keys']} | {row['ell_statistics']['maximum_keys']} | 6 | {F(6,n)} | [{row['selected_scale_minimum_exact']}, {row['selected_scale_maximum_exact']}] |"
        assert expected in text, (method,n,'extrema-hat-scales')
        numeric_rows+=2
for n in BUDGETS:
    path=RECOVERY/'comparisons'/f'n{n}.json';row=load(path)
    sources[path.relative_to(ROOT).as_posix()]=sha(path)
    ratio=row['h_pointwise_ratio_statistics']
    negative=sum(F(item['determinant_exact'])<0 for item in row['principal_minors'])
    psd='是' if row['covariance_difference_psd'] else '否'
    link=f'[精确原记录](../sampling_design_information_recovered/comparisons/n{n}.json)'
    expected=f"| {n} | {up(row['h_mean_new_over_old_exact'])} | {up(row['h_maximum_new_over_old_exact'])} | {up(row['determinant_new_over_old_exact'])} | {row['h_decreased_count']}/{row['h_equal_count']}/{row['h_increased_count']} | {up(ratio['minimum_exact'])}/{up(ratio['maximum_exact'])} | {psd} | {negative}/63 | {link} |"
    assert expected in text,(n,'comparison')
    numeric_rows+=1
    cv_row=re.search(r'^\| '+str(n)+r' \| '+str(n-6)+r' \| ([^|]+) \| \[([0-9.]+), ([0-9.]+)\] \|$',text,re.M)
    assert cv_row,n
    exact,lo,hi=map(F,cv_row.groups())
    assert exact==F(2,n-6) and 0<=lo<=hi and lo*lo<=exact<=hi*hi
    assert hi-lo==F(1,10**6)
    numeric_rows+=1
summary=load(RECOVERY/'summary.json')
embedded=json.loads(re.search(r'```json\s*(.*?)\s*```',text,re.S).group(1))
for name,value in embedded.items():
    assert summary[name]==value,name
sources[(RECOVERY/'summary.json').relative_to(ROOT).as_posix()]=sha(RECOVERY/'summary.json')
full=load(ROOT/'reviews/sampling_design_output_independent_audit.json')
assert full['status']=='passed' and full['summary_sha256']==sha(RECOVERY/'summary.json')
assert '2,520,945次候选评分、18,750条h、18,750条ell及三组189个主子式' in text
assert '向上显示六位' in text
result={'status':'passed','checked_at_utc':datetime.now(timezone.utc).isoformat(),
        'source_hashes':sources,'complete_numeric_table_rows_checked':numeric_rows,
        'information_rows':6,'extrema_hat_scale_rows':6,'comparison_rows':3,'cv_interval_rows':3,
        'rounding_scope':'all table scalars independently recomputed by exact rational upward rounding to six decimals; CV bounds verified by exact squaring',
        'embedded_execution_counts_and_times_match':True,
        'source_math_provenance':'full exact audit already passed and its summary hash matches',
        'sampler_calls':0,'raw_response_values_parsed':0,
        'audit_source_sha256':sha(Path(__file__))}
output=ROOT/'reviews/sampling_design_report_numeric_check.json'
with output.open('x',encoding='utf-8') as handle:json.dump(result,handle,ensure_ascii=False,indent=2)
print(json.dumps({'status':'passed','numeric_rows_checked':numeric_rows}))
