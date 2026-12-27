"""Assemble the review artifacts and make PDFs; no research computations."""
from pathlib import Path
import json
import re
import subprocess
import sys
import fitz

sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PAPER = ROOT / 's_hetmoo_2026/paper/review_revision_30f27f0_20261201'

review = OUT / 'Review_30f27f0_20261201.md'
t = review.read_text(encoding='utf-8').split('\n# 附录A：')[0].rstrip()
for title, filename in [
    ('附录A：理论、公式与实现的逐项依据', 'THEORY_REVIEW.md'),
    ('附录B：统计、成本与完整11项变化', 'STATISTICS_REVIEW.md'),
    ('附录C：文献标的与41篇逐篇取用判断', 'LITERATURE_REVIEW.md'),
    ('附录D：实际PDF视觉观察', 'VISUAL_REVIEW.md')]:
    part = (OUT / filename).read_text(encoding='utf-8').split('\n', 1)[1].strip()
    t += '\n\n# ' + title + '\n\n' + part
review.write_text(t+'\n', encoding='utf-8')

header = OUT / 'report_header.tex'
header.write_text(r'''\usepackage{xurl}
\usepackage{longtable,booktabs}
\usepackage{fvextra}
\DefineVerbatimEnvironment{Highlighting}{Verbatim}{breaklines,commandchars=\\\{\}}
\setlength{\emergencystretch}{3em}

''', encoding='utf-8')
records = []
for stem in ['Review_30f27f0_20261201', 'Improvement_Plan_30f27f0_20261201']:
    # The long per-paper comparison is more readable as paragraphs in a PDF.
    # All row content is preserved; the editable Markdown retains its table.
    md = (OUT / (stem+'.md')).read_text(encoding='utf-8')
    # Long reproduction paths need legal line breaks in the printed report.
    # Keep the editable Markdown verbatim and use url-style path breaking here.
    md = re.sub(r'`([^`\n]{55,})`', lambda m: r'\path{'+m.group(1)+'}' if '/' in m.group(1) and '{' not in m.group(1) and ' ' not in m.group(1) else m.group(0), md)
    def literow(m):
        a,b,c = [x.strip() for x in m.group(0).strip().strip('|').split('|')]
        return '\n### '+a+' — '+b.replace('<br>', '\n\n')+'\n\n'+c+'\n'
    md = re.sub(r'^\| \d{3} · (?:OR|IJOC) \|[^\n]*$', literow, md, flags=re.M)
    md = md.replace('| 编号与期刊 | 论文 | 结构、叙事与可取用判断 |\n|---|---|---|', '')
    md = md.replace("| 样本 | 问题 | N | 比较器 | 旧 Holm p | 新 Holm p | S-HetMOO 方向 |", "\\newpage\n\n| 样本 | 问题 | N | 比较器 | 旧 Holm p | 新 Holm p | S-HetMOO 方向 |")
    source = OUT / (stem+'_print.md')
    source.write_text(md, encoding='utf-8')
    target = OUT / (stem+'.pdf')
    command = ['pandoc', str(source), '-o', str(target), '--pdf-engine=xelatex',
        '-V', 'mainfont=Times New Roman', '-V', 'CJKmainfont=Microsoft YaHei',
        '-V', 'monofont=Consolas', '-V', 'fontsize=10pt', '-V', 'geometry:margin=22mm',
        '-V', 'linestretch=1.12', '-V', 'colorlinks=true', '--include-in-header', str(header)]
    proc = subprocess.run(command, cwd=OUT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (OUT / (stem+'_build.txt')).write_bytes(proc.stdout)
    print(stem, 'exit', proc.returncode, flush=True)
    if proc.returncode:
        print(proc.stdout.decode('utf-8', errors='replace')[-6000:])
        raise SystemExit(proc.returncode)
    doc = fitz.open(target)
    records.append({'file': target.name, 'pages': len(doc), 'exit': proc.returncode})
    doc.close()
(OUT / 'REPORT_BUILD_RECORD.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(records, ensure_ascii=False))
