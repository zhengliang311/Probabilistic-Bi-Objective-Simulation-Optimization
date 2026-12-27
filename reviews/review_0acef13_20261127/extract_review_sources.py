from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET
import re
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / 'tmp'
OUT.mkdir(exist_ok=True)
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
sources = [ROOT/'Paper submission'/'Draft_1017-Bao.docx',
           ROOT/'Paper submission'/'A probabilistically constrained bi-objective simulation-based stochastic optimization.docx',
           ROOT/'Section3and4(20221021)-Tan.docx', ROOT/'Section5and6(20221021)-Tan.docx']
for n, path in enumerate(sources):
    with ZipFile(path) as z:
        doc = ET.fromstring(z.read('word/document.xml'))
        lines=[]; heads=[]
        for p in doc.iter(W+'p'):
            text=''.join(t.text or '' for t in p.iter(W+'t')).strip()
            if not text: continue
            style=p.find(W+'pPr/'+W+'pStyle')
            s=style.attrib.get(W+'val','') if style is not None else ''
            lines.append(f'[{len(lines)+1}] [{s}] {text}')
            if len(text)<180 and (re.match(r'^(\d[.\s]|[A-C][.\s]|Appendix|Introduction|Literature|Numerical|Conclusion|Abstract)', text, re.I) or 'head' in s.lower()):
                heads.append(lines[-1])
        (OUT/f'tan_source_{n+1}.txt').write_text(str(path)+'\n'+'\n'.join(lines),encoding='utf-8')
        print(path.name, len(lines), 'paragraphs')
        print('\n'.join(heads[:55]))
        if 'word/comments.xml' in z.namelist():
            cs=ET.fromstring(z.read('word/comments.xml'))
            comments=[''.join(t.text or '' for t in c.iter(W+'t')) for c in cs]
            (OUT/f'tan_comments_{n+1}.txt').write_text('\n'.join(comments),encoding='utf-8')
            print('comments',len(comments))
for stem in ['S_HetMOO_Operations_Research_Manuscript','S_HetMOO_Electronic_Companion']:
    path=ROOT/'s_hetmoo_2026/paper/or_v6_20261126'/f'{stem}.pdf'
    doc=PdfReader(path)
    (OUT/f'{stem}.txt').write_text('\n'.join(f'\nPAGE {i+1}\n'+p.extract_text() for i,p in enumerate(doc.pages)),encoding='utf-8')
    print(stem, 'pages',len(doc.pages))
