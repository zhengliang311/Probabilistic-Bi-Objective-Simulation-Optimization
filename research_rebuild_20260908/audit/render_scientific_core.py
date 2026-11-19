from pathlib import Path
import subprocess,shutil,json
from PIL import Image,ImageOps,ImageDraw
from pypdf import PdfReader

base=Path(__file__).resolve().parents[1]
out=base/'outputs'/'pdf_core';qa=base/'audit'/'pdf_visual_qa';qa.mkdir(parents=True,exist_ok=True)
records=[]
for stem in ('main_scientific_core','electronic_companion_scientific_core'):
    folder=qa/stem;folder.mkdir(exist_ok=True)
    if not folder.resolve().is_relative_to(qa.resolve()):
        raise ValueError('The derived image directory must stay inside the QA directory')
    # Poppler changes page-number padding when a document exceeds nine pages.
    # Remove only previous derived images so old and new names cannot mix.
    for old_image in (*folder.glob('page-*.png'), *qa.glob(stem+'_sheet_*.png')):
        if not old_image.resolve().is_relative_to(qa.resolve()):
            raise ValueError('A derived image resolved outside the QA directory')
        old_image.unlink()
    subprocess.run([shutil.which('pdftoppm'),'-r','100','-png',str(out/(stem+'.pdf')),str(folder/'page')],check=True,capture_output=True)
    images=sorted(folder.glob('page-*.png'))
    pages=PdfReader(out/(stem+'.pdf')).pages
    if len(images)!=len(pages):
        raise RuntimeError('Rendered page count does not match the current PDF')
    for i in range(0,len(images),4):
        tiles=[]
        for p in images[i:i+4]:
            im=Image.open(p).convert('RGB');tile=ImageOps.expand(im,border=(12,32,12,12),fill='#dddddd')
            ImageDraw.Draw(tile).text((14,10),stem+' / '+p.stem,fill='black');tiles.append(tile)
        width=max(im.width for im in tiles);height=max(im.height for im in tiles)
        canvas=Image.new('RGB',(2*width,2*height),'#dddddd')
        for j,im in enumerate(tiles):canvas.paste(im,((j%2)*width,(j//2)*height))
        canvas.save(qa/f'{stem}_sheet_{i//4+1}.png')
    records.append({'document':stem,'pages':len(pages),'rendered_pages':len(images),'empty_text_pages':[i+1 for i,p in enumerate(pages) if not (p.extract_text() or '').strip()]})
(qa/'render_results.json').write_text(json.dumps(records,indent=2),encoding='utf-8')
print(json.dumps(records))
