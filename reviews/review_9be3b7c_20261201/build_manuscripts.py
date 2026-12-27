"""Compile only the edited documents and record build-dependent checks."""
from pathlib import Path
import ast
import json
import re
import subprocess
import sys
import fitz

sys.stdout.reconfigure(encoding='utf-8')
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PAPER = ROOT / 's_hetmoo_2026/paper/review_revision_9be3b7c_20261201'
stems = ['S_HetMOO_Operations_Research_Manuscript', 'S_HetMOO_Electronic_Companion']
identity = {}
for rel in ['s_hetmoo_2026/s_hetmoo/optimizer.py', 's_hetmoo_2026/s_hetmoo/surrogate.py']:
    trees = []
    for rev in ['b72d1f1', '9be3b7c']:
        b = subprocess.check_output(['git', 'show', f'{rev}:{rel}'], cwd=ROOT)
        trees.append(ast.dump(ast.parse(b.decode('utf-8-sig')), include_attributes=False))
    identity[rel] = trees[0] == trees[1]

exits = []
for iteration in range(1, 4):
    for stem in stems:
        res = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', stem + '.tex'], cwd=PAPER, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (OUT / f'{stem}_pass{iteration}.txt').write_bytes(res.stdout)
        exits.append({'document': stem, 'pass': iteration, 'exit': res.returncode})
        print(f'{stem} pass {iteration}: exit={res.returncode}', flush=True)
        if res.returncode:
            print(res.stdout.decode('utf-8', errors='replace')[-6000:])
            raise SystemExit(res.returncode)
checks = {}
for stem in stems:
    log = (PAPER / (stem + '.log')).read_text(encoding='utf-8', errors='replace')
    doc = fitz.open(PAPER / (stem + '.pdf'))
    checks[stem] = {'pages': len(doc), 'unresolved_references': re.findall(r'^.*(?:undefined|Rerun to get cross-references right|Label\(s\) may have changed).*$' , log, re.M), 'overfull_boxes': re.findall(r'Overfull \\[hv]box[^\n]*', log)}
    if 'Manuscript' in stem:
        aux = (PAPER / (stem + '.aux')).read_text(encoding='utf-8', errors='replace')
        m = re.search(r'\\newlabel\{bib:start\}\{\{[^}]*\}\{(\d+)\}', aux)
        if m:
            ref_start = int(m.group(1))
            table_start = next((i+1 for i,p in enumerate(doc) if re.search(r'^Tables\s*$', p.get_text(), re.M)), None)
            checks[stem].update(reference_start=ref_start, tables_start=table_start, nonreference_pages=(ref_start-1 + (len(doc)-table_start+1 if table_start else 0)))
    doc.close()
record = {'baseline': '9be3b7c', 'algorithm_AST_identical_b72d1f1_to_9be3b7c': identity, 'simulation_calls_this_review': 0, 'compilation_exits': exits, 'documents': checks}
(OUT / 'BUILD_RECORD.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(record, ensure_ascii=False, indent=2))
