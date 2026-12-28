"""Retter holdnavne i data/ref/<år>.json for gamle sæsoner, så de er som i resultaterne (forummets holdliste har ofte sidste års navn)."""
import json,glob,sys,re,difflib,collections as C
from parse import slug
A=json.load(open('aliases.json')); WL=json.load(open('/tmp/wlman.json'))
for y in map(int,sys.argv[1:]):
    p=f'data/ref/{y}.json'; ref=json.load(open(p)); used=C.Counter()
    for f in glob.glob(f'data/results/{y}/*'):
        for s in json.load(open(f))['stages'].values():
            for r in s['tables'].get('stage',{}).get('rows',[]):
                if len(r)==4 and r[2]: used[r[2].strip()]+=1
    by={slug(n):n for n,c in used.items() if c>200}; have={slug(t['name']) for t in ref['teams']}; free=[n for k,n in by.items() if k not in have and 'control' not in k]
    norm=lambda m:slug(m).replace('-','')
    for t in ref['teams']:
        if slug(t['name']) in by: continue
        ms={norm(m) for m in t['managers']}; c=[n for n in free if ms&{norm(x) for x in WL.get(f'{y}|{slug(n)}',[])}]
        if not c: c=[n for n in free if difflib.SequenceMatcher(None,slug(n),slug(t['name'])).ratio()>.6 or slug(n).split('-')[0]==slug(t['name']).split('-')[0]]
        print(y,t['name'],'->',c, '' if len(c)==1 else ('?? '+str(t['managers'])))
        if len(c)==1: t['name']=c[0]; free.remove(c[0])
    print(y,'tilbage',[(n,used[n],WL.get(f'{y}|{slug(n)}')) for n in free])
    json.dump(ref,open(p,'w'),ensure_ascii=False,separators=(',',':'))
