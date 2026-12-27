"""Render document pages for visual inspection, not numerical analysis."""
from pathlib import Path
import fitz
from PIL import Image,ImageDraw
import json

root=Path(__file__).resolve().parent
paper=root.parents[1]/'s_hetmoo_2026/paper/review_revision_b72d1f1_20261130'
docs={
 'main':paper/'S_HetMOO_Operations_Research_Manuscript.pdf',
 'ec':paper/'S_HetMOO_Electronic_Companion.pdf',
 'review':root/'Review_b72d1f1_20261130.pdf',
 'plan':root/'Improvement_Plan_b72d1f1_20261130.pdf',
}
out=root/'rendered';out.mkdir(exist_ok=True)
result={}
for tag,path in docs.items():
 doc=fitz.open(path); thumbs=[];bounds=[]
 for i,p in enumerate(doc):
  pix=p.get_pixmap(matrix=fitz.Matrix(0.75,0.75));im=Image.frombytes('RGB',[pix.width,pix.height],pix.samples)
  canvas=Image.new('RGB',(im.width,im.height+24),'white');canvas.paste(im,(0,24))
  ImageDraw.Draw(canvas).text((10,4),f'{tag} {i+1}',fill='black');thumbs.append(canvas)
  for b in p.get_text('blocks'):
   if b[0]<-1 or b[1]<-1 or b[2]>p.rect.width+1 or b[3]>p.rect.height+1: bounds.append(i+1)
  if tag in ['main','ec']:
   pix=p.get_pixmap(matrix=fitz.Matrix(1.1,1.1));pix.save(str(out/f'{tag}_{i+1:03}.png'))
 for k in range(0,len(thumbs),12):
  batch=thumbs[k:k+12];w=max(im.width for im in batch);h=max(im.height for im in batch)
  sheet=Image.new('RGB',(w*3,h*((len(batch)+2)//3)),'#cccccc')
  for j,im in enumerate(batch):sheet.paste(im,((j%3)*w,(j//3)*h))
  sheet.save(out/f'{tag}_contact_{k//12+1:02}.png')
 result[tag]={'pages':len(doc),'text_outside_page':sorted(set(bounds))}
(out/'render_summary.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result))
