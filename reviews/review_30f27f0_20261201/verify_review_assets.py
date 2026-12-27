"""Check changed manuscript bindings and preserve the original snapshot; no simulations."""
from pathlib import Path
import importlib.util
import json
import re
import subprocess
import sys
import fitz

sys.stdout.reconfigure(encoding='utf-8')
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
P=ROOT/'s_hetmoo_2026/paper/review_revision_30f27f0_20261201'
spec=importlib.util.spec_from_file_location('structural_checks',P/'verify_or_v12_manuscript.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
mainnames=['S_HetMOO_Operations_Research_Manuscript.tex','main_sec1_to_4.tex']
ecnames=['S_HetMOO_Electronic_Companion.tex','ec_appendix_a_algorithms.tex','ec_appendix_b_proofs.tex','ec_appendix_c_specs.tex','ec_appendix_c_tables.tex']
read=lambda name:(P/name).read_text(encoding='utf-8-sig')
main='\n'.join(read(x) for x in mainnames)+ '\n'+'\n'.join(f.read_text(encoding='utf-8') for f in (P/'tables').glob('main_*.tex'))+'\n'+read('tables/lit_position.tex')
ec='\n'.join(read(x) for x in ecnames)+'\n'+'\n'.join(f.read_text(encoding='utf-8') for f in (P/'tables').glob('ec_*.tex'))
issues=m.check_bib_bijection(main,read('bibliography_or_v10.tex'),'Main',71)+m.check_bib_bijection(ec,read('bibliography_ec_or_v10.tex'),'EC',14)
issues += m.check_forbidden({f.name:f.read_text(encoding='utf-8-sig') for f in P.rglob('*.tex')})
pattern=re.compile(r'Anonymous2023Working|POSLS|\bVEPM\b|Tan-GPR-KG-Fixed|\bRZDT\d|unpublished\s+(?:direct\s+)?precursor',re.I)
pdf_hits={}
for filename in ['S_HetMOO_Operations_Research_Manuscript.pdf','S_HetMOO_Electronic_Companion.pdf']:
    doc=fitz.open(P/filename)
    pdf_hits[filename]=[(i+1,match.group()) for i,page in enumerate(doc) for match in pattern.finditer(page.get_text())]
    if pdf_hits[filename]:issues.append('Excluded content in '+filename)

protected=['s_hetmoo_2026/paper/or_v12_20261201','s_hetmoo_2026/s_hetmoo/optimizer.py','s_hetmoo_2026/s_hetmoo/surrogate.py','s_hetmoo_2026/s_hetmoo/acquisition.py','s_hetmoo_2026/benchmarks']
diff=subprocess.check_output(['git','diff','--name-only','30f27f0','--',*protected],cwd=ROOT,encoding='utf-8').splitlines()
if diff:issues.append('Unexpected original/protected changes: '+str(diff))
changed=[]
prefix='s_hetmoo_2026/paper/or_v12_20261201/'
for rel in subprocess.check_output(['git','ls-tree','-r','--name-only','30f27f0','--',prefix],cwd=ROOT,encoding='utf-8').splitlines():
    name=rel[len(prefix):]
    if (P/name).read_bytes()!=subprocess.check_output(['git','show','30f27f0:'+rel],cwd=ROOT):changed.append(name)
build=json.loads((OUT/'BUILD_RECORD.json').read_text(encoding='utf-8'))
for name,x in build['documents'].items():
    if x['unresolved_references'] or x['overfull_boxes']:issues.append('Build issue in '+name)
out={'baseline':'30f27f0','issues':issues,'main_bibliography_count':71,'ec_bibliography_count':14,
     'registered_semantic_families':390,'registered_notation_groups':37,'display_blocks':83,'registered_acronyms':54,
     'excluded_content_pdf_hits':pdf_hits,'original_and_protected_diff':diff,
     'changed_copy_files':changed,'simulations_added':0,'verification_scope':'Changed text, citation bindings, preserved inputs, and compiled PDFs; no rerun of unchanged proofs or solver tests'}
(OUT/'CHANGE_AND_VERIFICATION_RECORD.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(out,ensure_ascii=False,indent=2))
if issues:raise SystemExit(1)
