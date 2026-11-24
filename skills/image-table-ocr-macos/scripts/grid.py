# Split a ruled table image into cells using its dark grid lines and OCR each cell
# with the compiled ocr tool next to this script.
# Usage: python3 grid.py <table.png> <workdir>  -> JSON {rows, cols, cells[row][col]}
import sys, subprocess, json, os
OCR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ocr')
import numpy as np
from PIL import Image
path, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
im = Image.open(path).convert('L'); a = np.array(im) < 110
H, W = a.shape
def runs(mask):
    idx = np.where(mask)[0]; out=[]
    for i in idx:
        if out and i - out[-1][1] <= 2: out[-1][1] = i
        else: out.append([i, i])
    return [int((s+e)//2) for s,e in out]
rows = runs(a.sum(1) > W*0.6)
cols = runs(a.sum(0) > (rows[-1]-rows[0])*0.6) if rows else []
res=[]
for r in range(len(rows)-1):
    cells=[]
    for c in range(len(cols)-1):
        box=(cols[c]+3, rows[r]+3, cols[c+1]-2, rows[r+1]-2)
        if box[2]-box[0] < 5 or box[3]-box[1] < 5: cells.append(''); continue
        crop = im.crop(box); big = crop.resize((crop.width*3, crop.height*3), Image.LANCZOS)
        f=f'{outdir}/c.png'; Image.new('L',(big.width+60,big.height+60),255).save(f)
        canvas=Image.open(f); canvas.paste(big,(30,30)); canvas.save(f)
        out=subprocess.run([OCR,f],capture_output=True,text=True).stdout
        lines=[l.split('\t',1) for l in out.splitlines() if '\t' in l]
        lines.sort(key=lambda l: float(l[0].split()[1]))
        cells.append(' | '.join(t for _,t in lines))
    res.append(cells)
print(json.dumps({'rows':rows,'cols':cols,'cells':res},ensure_ascii=False))
