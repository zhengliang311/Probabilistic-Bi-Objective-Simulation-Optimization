"""Extract Word review comments and revision text without editing originals."""
from pathlib import Path
from zipfile import ZipFile
import json
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'
files = list(ROOT.glob('*.docx')) + list((ROOT/'Paper submission').glob('*.docx'))
results = []
for path in files:
    if path.name.startswith('~$'): continue
    with ZipFile(path) as archive:
        document=ET.fromstring(archive.read('word/document.xml'))
        contexts={}
        for paragraph in document.iter(W+'p'):
            text=''.join(el.text or '' for el in paragraph.iter() if el.tag in (W+'t',W+'delText',M+'t'))
            for el in paragraph.iter(W+'commentRangeStart'):
                contexts[el.attrib.get(W+'id')]=text
        comments=[]
        if 'word/comments.xml' in archive.namelist():
            for comment in ET.fromstring(archive.read('word/comments.xml')).iter(W+'comment'):
                cid=comment.attrib.get(W+'id')
                comments.append({'id':cid,'author':comment.attrib.get(W+'author'),
                                 'text':'\n'.join(''.join(el.text or '' for el in p.iter() if el.tag in (W+'t',M+'t')) for p in comment.iter(W+'p')),
                                 'context':contexts.get(cid,'')})
        revisions=[]
        for kind in ('ins','del','moveFrom','moveTo'):
            for rev in document.iter(W+kind):
                content=''.join(el.text or '' for el in rev.iter() if el.tag in (W+'t',W+'delText',M+'t'))
                if content: revisions.append({'kind':kind,'author':rev.attrib.get(W+'author'),'text':content})
        results.append({'source':str(path.relative_to(ROOT)),'comments':comments,'tracked_revisions':revisions})
(OUT/'legacy_comments_and_revisions.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps([{'source':x['source'],'comments':len(x['comments']),'tracked_revisions':len(x['tracked_revisions'])} for x in results],ensure_ascii=False,indent=2))
for row in results:
    if row['source'].split('\\')[-1].startswith('Comment '):
        print(json.dumps(row,ensure_ascii=False,indent=2))
