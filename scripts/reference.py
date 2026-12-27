"""Køres én gang pr. sæson (kræver openpyxl): rytterdatabase + managerliste -> data/ref/<sæson>.json.
  python scripts/reference.py 2026 database.xlsm managertraad.html"""
import json,os,re,sys
sys.path.insert(0,os.path.dirname(__file__))
from fetch import decode; from parse import text
import openpyxl
y,db,mg=sys.argv[1:4]
w=openpyxl.load_workbook(db,read_only=True,data_only=True)['DYN_cyclist']; it=w.iter_rows(values_only=True); H=next(it); R=[]
for r in it:
    if r[0] is None: break
    g=dict(zip(H,r)); d=f"{g['Year']:04d}-{g['Month']:02d}-{g['Day']:02d}" if g['Year'] and g['Month'] and g['Day'] else None
    R.append([r[0],f"{g['First name'] or ''} {g['Last name'] or ''}".strip(),g['2026 Team'] if y=='2026' else g.get(f'{y} Team'),g['Country'],d,g['Height'] or None,g['Weight'] or None])
x=decode(open(mg,'rb').read()); x=x[x.find('forum_breadcrumbs'):]; T=[]; div=None
for m in re.finditer(r"Pro Tour|Pro Continental Tour|(?<!Pro )Continental Tour|DEV Teams|<tr>((?:(?!<tr>).)*?)</tr>",x,re.S):
    if not m[1]: div={'Pro Tour':'PT','Pro Continental Tour':'PCT','Continental Tour':'CT','DEV Teams':'DEV'}.get(m[0],div); continue
    c=re.findall(r'<td[^>]*>(.*?)</td>',m[1],re.S); f=[a.lower() for a in re.findall(r'flags/(\w+)\.png',m[1])]
    c=[text(a) for a in c]
    if len(c)!=5 or c[0].startswith('Manager') or not div: continue
    T.append({'name':c[2],'div':div,'managers':[c[0],c[1]],'nat':f,'since':None} if div=='DEV' else {'name':c[1],'div':div,'managers':[c[0]],'nat':f,'since':int(c[4]) if c[4].isdigit() else None})
    if m.end()>x.find('#2'): pass
os.makedirs('data/ref',exist_ok=True); json.dump({'riders':R,'teams':T},open(f'data/ref/{y}.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(len(R),'ryttere',len(T),'hold')
