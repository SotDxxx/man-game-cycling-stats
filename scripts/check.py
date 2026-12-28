"""Regnskabskontrol: samlet tid = forrige samlede tid + etapetid - bonus (+-1 sek. afrunding). Finder fejltolkede tider."""
import glob,json,sys
bad=0
for p in sorted(glob.glob('data/results/*/*.json')):
    R=json.load(open(p,encoding='utf-8')); S=sorted(((int(k),v) for k,v in R['stages'].items() if k.isdigit())); prev=None; n=ok=0; odd=[]; out={}
    for k,s in S:
        T=s['tables']; ab=lambda t:{(r[1],r[2]):(T[t]['lead'] or 0)+r[3] for r in T[t]['rows'] if len(r)==4 and r[3] is not None} if t in T and 'lead' in T[t] else {}
        g,st=ab('gc'),ab('stage')
        if set(g)!=set(st) and g: odd.append((k,'gc og etape har ikke samme ryttere',list(set(g)^set(st))[:4]))
        if prev:
            for r in g:
                if r in prev and r in st:
                    n+=1; d=prev[r]+st[r]-g[r]
                    if -1<=d<=30: ok+=1
                    else: odd.append((k,r[0],d))
            if set(g)-set(prev): odd.append((k,'nye ryttere',sorted(set(g)-set(prev))[:4]))
            if set(prev)-set(g): out[k]=sorted(r[0] for r in set(prev)-set(g))
        prev=g or prev
    print(R['name'],R['season'],len(S),'etaper;',ok,'af',n,'tider stemmer; udgået',out); print('  afvigelser',len(odd),odd[:12]); bad+=len(odd)
