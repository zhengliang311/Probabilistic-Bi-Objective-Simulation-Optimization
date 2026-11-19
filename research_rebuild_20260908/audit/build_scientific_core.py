"""Compile the two scientific excerpts with shell execution/installation disabled."""
from pathlib import Path
import subprocess, shutil, os, json

base=Path(__file__).resolve().parents[1]
source=base/'manuscript';output=base/'outputs'/'pdf_core';output.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env['BIBINPUTS']=str(source)+os.pathsep
records=[]
for stem in ('main_scientific_core','electronic_companion_scientific_core'):
    tex=[shutil.which('pdflatex'),'-disable-installer','-disable-write18','-interaction=batchmode','-halt-on-error',f'-output-directory={output}',stem+'.tex']
    commands=[(tex,source),([shutil.which('bibtex'),stem],output),(tex,source),(tex,source)]
    for step,(command,cwd) in enumerate(commands):
        r=subprocess.run(command,cwd=cwd,env=env,text=True,encoding='utf-8',errors='replace',capture_output=True)
        (output/f'{stem}_build_{step}.txt').write_text(r.stdout+r.stderr,encoding='utf-8')
        records.append({'document':stem,'step':step,'returncode':r.returncode})
        if r.returncode:raise RuntimeError(f'{stem} step {step}: '+(r.stdout+r.stderr)[-2000:])
    log=(output/(stem+'.log')).read_text(encoding='utf-8',errors='replace')
    warning=[s for s in log.splitlines() if any(t in s for t in ('Overfull','undefined','LaTeX Warning','natbib Warning'))]
    if warning: print(json.dumps({'document':stem,'warnings':warning}))
    from pypdf import PdfReader
    print(json.dumps({'document':stem,'pages':len(PdfReader(output/(stem+'.pdf')).pages)}))
(base/'audit'/'manuscript_build_results.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
