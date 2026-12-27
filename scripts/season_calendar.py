"""Køres én gang pr. sæson (kræver openpyxl): spillets kalender -> data/ref/calendar-<sæson>.json.
  python scripts/season_calendar.py 2026 kalender.xlsx
Kategorien gælder kun den ene sæson, så et løb kan skifte klasse fra år til år."""
import difflib,json,os,re,sys
sys.path.insert(0,os.path.dirname(__file__)); from parse import slug
import openpyxl
y,f=sys.argv[1:3]; wb=openpyxl.load_workbook(f,data_only=True); w=wb['Categories']
FIX={"Qatar/UAE/Oman":None,'Benelux':None,'Czech Republic':'Czechia','Various':None,'Baltic Area':None,'USA':'United States of America','Great Britain':'United Kingdom'}
names={v[1]:k for k,v in json.load(open('data/ref/countries.json'))['flags'].items()}
R={}; cur={}
def cls(h):
    h=h.strip()
    for k,rx in(('GT',r'Monuments & GTs'),('PCT GTM','PCT GTM'),('CT GTM','CT GTM'),('PTHC','PTHC$'),('PT','PT$'),('HC','HC'),('C1','C1$'),('C2','C2$')):
        if re.match(rx,h): return k
rows=[list(r) for r in w.iter_rows(values_only=True)]; off=next(i for i,c in enumerate(rows[0]) if c)
for col in range(off,len(rows[0])):
    k=None
    if not rows[0][col]: continue
    for r in rows:
        v=r[col]
        if v is None: continue
        v=str(v).strip()
        if cls(v): k=cls(v); continue
        if re.match(r'Band \d|World Champs',v): 
            if v.startswith('World'): break
            continue
        land=r[col+1]; n=next((x for x in r[col+2:col+4] if isinstance(x,(int,float))),None)
        k2='Monument' if k=='GT' and not re.search("Tour de France|Giro d'Italia|Vuelta a Esp",v) else k
        R[slug(v)]={'name':v,'cls':k2,'land':land,'nat':names.get(FIX.get(land,land)),'n':21 if k2=='GT' else int(n or 2)}
M={'J':1,'F':2,'M':3,'A':4,'My':5,'Jn':6,'Jl':7,'Au':8,'S':9,'O':10,'N':11,'D':12}; un=[]
for s in wb:
    if s.title not in M: continue
    cells=[list(r) for r in s.iter_rows(values_only=True)]
    for i,r in enumerate(cells):
        for j,v in enumerate(r[1:],1):
            if not isinstance(v,str) or re.fullmatch(r'\s*\d+ stages?\s*',v,re.I): continue
            k=slug(v); k=k if k in R else next(iter(difflib.get_close_matches(k,R,1,.8)),None)
            if not k or 'date' in R[k]: un.append((s.title,i+1,v)); continue
            R[k]['date']=[M[s.title],i+1]
            b=cells[i+1][j] if i+1<len(cells) else None
            if isinstance(b,str) and (g:=re.match(r'\s*(\d+) stages?',b,re.I)): R[k]['stages']=int(g[1])
for r in R.values(): r.setdefault('stages',r['n'] if r['n']>2 else None)
json.dump(sorted(R.values(),key=lambda r:r.get('date',[99,0])),open(f'data/ref/calendar-{y}.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(len(R),'løb; uden dato:',[r['name'] for r in R.values() if 'date' not in r]); print('ikke genkendt:',un); print('uden flag:',{r['land'] for r in R.values() if not r['nat']})
