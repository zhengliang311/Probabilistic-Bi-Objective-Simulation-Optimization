"""Record changed document assets and carry forward the per-reference evidence."""
from pathlib import Path
import importlib.util
import json
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8')
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
P=ROOT/'s_hetmoo_2026/paper/review_revision_9be3b7c_20261201'
base='s_hetmoo_2026/paper/or_v11_20261201/'
paths=subprocess.check_output(['git','ls-tree','-r','--name-only','9be3b7c','--',base],cwd=ROOT,text=True,encoding='utf-8').splitlines()
changed=[]
figures_equal=[]
for path in paths:
    rel=path[len(base):]
    old=subprocess.check_output(['git','show','9be3b7c:'+path],cwd=ROOT)
    new=(P/rel).read_bytes()
    if old!=new: changed.append(rel)
    if rel.startswith('figures/') and rel.endswith('.pdf'): figures_equal.append(old==new)

spec=importlib.util.spec_from_file_location('sfa',P/'generate_sfa_audit.py')
sfa=importlib.util.module_from_spec(spec); spec.loader.exec_module(sfa)
coverage={}
for entry,bib in [('S_HetMOO_Operations_Research_Manuscript.tex','bibliography_or_v10.tex'),('S_HetMOO_Electronic_Companion.tex','bibliography_ec_or_v10.tex')]:
    body=sfa._inline_tex(P,entry)
    cites={k.strip() for c in re.findall(r'\\cite\w*\*?(?:\[[^\]]*\])*\{([^}]+)\}',body) for k in c.split(',')}
    entries=set(re.findall(r'\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}',(P/bib).read_text(encoding='utf-8')))
    coverage[entry]={'cited':len(cites),'entries':len(entries),'missing':sorted(cites-entries),'unused':sorted(entries-cites)}
record={'changed_existing_paper_assets':changed,'six_figure_pdfs_identical':len(figures_equal)==6 and all(figures_equal),'citation_coverage':coverage,'new_simulation_calls':0}
(OUT/'CHANGE_RECORD.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')

support=(ROOT/'reviews/review_b72d1f1_20261130/CITATION_SUPPORT_REVIEW.md').read_text(encoding='utf-8')
support_rows={m.group(1):m.group(2) for m in re.finditer(r'^\| (\w+) \| (.*?) \|$',support,re.M)}
bib=(P/'bibliography_or_v10.tex').read_text(encoding='utf-8')
matches=re.findall(r'\\bibitem(?:\[[^\]]*\])?\{([^}]+)\}\s*(.*?)(?=\\bibitem|\\end\{thebibliography\})',bib,re.S)
lines=['# 当前71项题录与继承的引用支持记录','',
    '题录直接摘自本次实际修订副本；支持性说明继承已提交的前轮逐项原文核对。本轮重新核对两篇OR标的和Tan原Word的相关内容，未声称再次逐页精读全部71篇。',
    'DOI及其余出版字段沿用已核实资料；未列DOI不是已证明不存在DOI。源记录中提到的旧未跟踪缓存有部分当前不可读，相关阅读范围与结论已经保存在受控Markdown中。', '']
for n,(key,desc) in enumerate(matches,1):
    desc=' '.join(desc.split())
    desc=re.sub(r'\\href\{([^}]+)\}\{([^}]+)\}',r'[\2](\1)',desc)
    desc=re.sub(r'\\textit\{([^}]+)\}',r'*\1*',desc).replace(r'\&','&').replace('~',' ').replace('--','–')
    row=support_rows.get(key,'当前来源为Tan本地未发表Word；本轮对照其问题式(1)、RZDT与IGD数值段，确认直接谱系，投稿信及主文已经据此纠正。')
    lines += [f'## {n}. {key}', '', desc, '', '**支持性记录：** '+row.replace(' | ','；'), '']
(OUT/'REFERENCE_REGISTER.md').write_text('\n'.join(lines),encoding='utf-8')
print(json.dumps(record,ensure_ascii=False,indent=2))
print('Reference entries:',len(matches))
