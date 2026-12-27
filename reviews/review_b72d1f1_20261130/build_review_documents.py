"""Assemble the review and typeset local document artifacts; no research analysis."""
from pathlib import Path
import subprocess
import re

ROOT = Path(__file__).resolve().parent
PARTS = [
    ('REVIEW_SYNTHESIS.md', None),
    ('COMPLETION_RECORD.md', '本轮修订与零仿真核验完成记录'),
    ('CORE_THEORY_REVIEW.md', '附录 A：算法与理论逐项依据'),
    ('EVIDENCE_REVIEW.md', '附录 B：实验与过程证据'),
    ('LITERATURE_REVIEW.md', '附录 C：本地 OR/IJOC 文献逐篇对标'),
    ('SYMBOL_REVIEW.md', '附录 D：符号、公式和简称'),
    ('SEMANTIC_SYMBOL_INVENTORY.md', '附录 D.1：逐项语义对象清单'),
    ('REFERENCE_AUDIT.md', '附录 E：原71项参考文献元数据'),
    ('CITATION_SUPPORT_REVIEW.md', '附录 F：引用支持关系与阅读范围'),
]

def assemble():
    chunks=[]
    for filename, title in PARTS:
        text=(ROOT/filename).read_text(encoding='utf8')
        if title:
            text=re.sub(r'^# .*\n', '# '+title+'\n', text, count=1)
        chunks.append(text.strip())
    out=ROOT/'Review_b72d1f1_20261130.md'
    out.write_text('\n\n'.join(chunks)+'\n', encoding='utf8')
    return out

def compile_md(path):
    header=ROOT/'report_header.tex'
    header.write_text(r'''\usepackage{fvextra}
\DefineVerbatimEnvironment{Highlighting}{Verbatim}{commandchars=\\\{\},breaklines,fontsize=\small}
\usepackage{fancyhdr}
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small S-HetMOO / OR-v10}
\fancyhead[R]{\small Scientific Review / 2026-11-30}
\fancyfoot[C]{\small \thepage}
\setlength{\headheight}{15pt}
\setlength{\emergencystretch}{5em}
\setcounter{tocdepth}{1}
\AtBeginDocument{\hypersetup{colorlinks=true,linkcolor=black,urlcolor=blue}}
\setlength{\parskip}{4pt}
\setCJKmainfont[BoldFont=SimHei]{SimSun}
\setCJKmonofont{SimSun}
''',encoding='utf8')
    tex=path.with_suffix('.tex')
    args=['pandoc',str(path),'-s','-o',str(tex),'--from=markdown+tex_math_dollars+tex_math_single_backslash+raw_tex',
          '--pdf-engine=xelatex','-V','documentclass=article','-V','fontsize=11pt',
          '-V','CJKmainfont=SimSun','-V','mainfont=Times New Roman',
          '-V','sansfont=Arial','-V','monofont=Consolas',
          '-V','geometry:margin=22mm','--include-in-header',str(header),
          '--lua-filter',str(ROOT/'readable_report.lua')]
    subprocess.run(args,check=True,cwd=ROOT)
    for k in range(2):
        r=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',tex.name],
                         cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (ROOT/(path.stem+f'_build{k+1}.txt')).write_bytes(r.stdout)
        if r.returncode:
            print(r.stdout.decode('utf8',errors='replace')[-5000:])
            raise SystemExit(r.returncode)
    print(path.with_suffix('.pdf').name)

if __name__=='__main__':
    import sys
    if '--plan-only' in sys.argv:
        compile_md(ROOT/'Improvement_Plan_b72d1f1_20261130.md')
    else:
        compile_md(assemble())
        compile_md(ROOT/'Improvement_Plan_b72d1f1_20261130.md')
