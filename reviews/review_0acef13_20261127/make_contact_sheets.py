from pathlib import Path
from PIL import Image, ImageDraw
import sys

base=Path(__file__).resolve().parent/'tmp'
for prefix in sys.argv[1:] or ['main','ec']:
    files=sorted(base.glob(prefix+'-*.png'))
    for start in range(0,len(files),12):
        batch=files[start:start+12]
        sheet=Image.new('RGB',(1600,1850),'#d8dce2')
        draw=ImageDraw.Draw(sheet)
        for j,path in enumerate(batch):
            im=Image.open(path).convert('RGB'); im.thumbnail((382,580))
            x=(j%4)*400+(400-im.width)//2; y=(j//4)*615+25
            sheet.paste(im,(x,y)); draw.text(((j%4)*400+10,(j//4)*615+5),path.stem,fill='black')
        sheet.save(base/f'{prefix}_contact_{start//12+1}.png')
        print(base/f'{prefix}_contact_{start//12+1}.png')
