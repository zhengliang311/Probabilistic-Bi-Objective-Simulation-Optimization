"""Compile the revised documents and report document errors only."""
from pathlib import Path
import subprocess
import json
import re

root=Path(__file__).resolve().parent
names=['S_HetMOO_Operations_Research_Manuscript','S_HetMOO_Electronic_Companion']
exits=[]
for iteration in range(3):
    for name in names:
        result=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error',name+'.tex'],
                              cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (root/f'{name}_build{iteration+1}.txt').write_bytes(result.stdout)
        exits.append({'document':name,'pass':iteration+1,'exit':result.returncode})
        if result.returncode:
            print(result.stdout.decode('utf8',errors='replace')[-6000:])
            raise SystemExit(result.returncode)
issues={}
for name in names:
    log=(root/(name+'.log')).read_text(encoding='utf8',errors='replace')
    issues[name]=[line for line in log.splitlines() if re.search(r'Overfull|undefined|multiply defined|Rerun to get|Label\(s\) may have changed',line)]
receipt={'purpose':'document compilation only','exits':exits,'log_findings':issues}
(root/'DOCUMENT_BUILD.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(receipt,ensure_ascii=False,indent=2))
