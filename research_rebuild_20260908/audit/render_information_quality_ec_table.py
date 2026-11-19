"""Populate all 48 analytical quality upper bounds with upward decimals."""
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT/'manuscript/information_quality_ec_section.tex'
rows = json.loads((ROOT/'outputs/gaussian_information_capacity_diagnostic/quality_success_bounds.json').read_text(encoding='utf-8'))
lookup = {(r['world'],r['budget'],r['rho']):r for r in rows}
assert len(lookup) == len(rows) == 48


def upward(value):
    value = F(value)
    whole = -((-value.numerator*10**6)//value.denominator)
    return f'{whole//10**6}.{whole%10**6:06d}'


table = [r'\begin{table}[htbp]', r'\centering',
         r'\caption{Upper bounds on safe relative-quality success probability. All decimals are rounded upward to six places.}',
         r'\label{tab:ec-quality-information}', r'\begin{tabular}{ccrrrrr}', r'\hline',
         r'$\theta_0$ & $v_0$ & $N$ & $\rho=1/2$ & $\rho=4/5$ & $\rho=9/10$ & $\rho=1$\\', r'\hline']
for world in range(4):
    for budget in (12,24,32):
        pair = lookup[world,budget,'1/2']['source_parameter']
        values = [upward(lookup[world,budget,rho]['inversion']['success_probability_upper_exact']) for rho in ('1/2','4/5','9/10','1')]
        table.append(' & '.join([f'${pair[0]}$',f'${pair[1]}$',str(budget),*values])+r'\\')
    if world < 3:
        table.append(r'\hline')
table += [r'\hline', r'\end{tabular}', r'\end{table}']
content = source.read_text(encoding='utf-8')
label = content.index(r'\label{tab:ec-quality-information}')
start = content.rfind(r'\begin{table}',0,label)
end = content.index(r'\end{table}',label)+len(r'\end{table}')
assert start >= 0
content = content[:start]+'\n'.join(table)+content[end:]
content = content.replace('reports the full-budget comparisons.', 'reports all 48 comparisons.')
source.write_text(content,encoding='utf-8')
report = {'quality_values':48, 'decimal_direction':'upward', 'decimal_places':6,
          'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
          'analytical_results_changed':False}
(ROOT/'audit/information_quality_ec_table_check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
