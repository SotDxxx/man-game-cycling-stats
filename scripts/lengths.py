"""Læser løbets længde (km) på profilbillederne med tesseract -> data/ref/lengths.json. Kun nye billeder læses."""
import collections as C,glob,json,os,re,subprocess,sys,io
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageOps
OUT='data/ref/lengths.json'
RX=re.compile(r'(\d{1,3})\s?[.,]\s?(\d)\s?k?\s?m',re.I)
def ocr(im,psm):
    b=io.BytesIO(); im.save(b,'PNG')
    return subprocess.run(['tesseract','-','-','--psm',str(psm),'-l','eng'],input=b.getvalue(),capture_output=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout.decode('utf8','ignore')
INT=re.compile(r'(?<!\d)(\d{1,3})\s?km',re.I)
def cands(p):
    """Alle læsninger af længden, i flere udsnit og størrelser, talt op."""
    im=Image.open(p).convert('L'); w,h=im.size; n=C.Counter()
    for box,psm in (((int(w*.82),0,w,min(h,60)),7),((int(w*.86),0,w,min(h,60)),7),((int(w*.62),0,w,min(h,60)),7),((int(w*.5),0,w,min(h,80)),6),((0,0,int(w*.36),h),6)):
        for k in(3,4):
            c=ImageOps.autocontrast(ImageOps.invert(im.crop(box))); c=ImageOps.expand(c.resize((c.width*k,c.height*k),Image.LANCZOS),20,255); t=ocr(c,psm)
            L={float(a+'.'+b) for a,b in RX.findall(t)} or {float(a) for a in INT.findall(t)}
            if len(L)==1: n[L.pop()]+=1
    return {v:c for v,c in n.items() if .5<=v<=330}
def fits(v,lead):
    """Passer længden med vindertiden (sekunder)?"""
    return not lead or lead<120 or (28<=v/lead*3600<=55 if lead>7200 else 15<=v/lead*3600<=62)
def read(p,lead=None):
    n=cands(p); L=[v for v in n if fits(v,lead)]
    return max(L,key=lambda v:(n[v],v)) if L else None
if __name__=='__main__':
    D=json.load(open(OUT)) if os.path.exists(OUT) else {}; new='--new' in sys.argv      # --new: er der noget at læse?
    L=[p for p in sorted(glob.glob('site/profiles/20*/*.webp')) if p[14:-5] not in D]
    if new: sys.exit(not L)
    with ThreadPoolExecutor(os.cpu_count()) as X:
        for i,(p,v) in enumerate(zip(L,X.map(read,L)),1):
            D[p[14:-5]]=v
            if i%500==0: json.dump(D,open(OUT,'w'),separators=(',',':')); print(i,flush=True)
    json.dump(D,open(OUT,'w'),separators=(',',':'),sort_keys=True); print(len(L),'læst;',sum(v is None for v in D.values()),'uden længde')
