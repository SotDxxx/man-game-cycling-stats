"""De officielle ranglister fra forum 31 (ProTour) og 39 (Continental).
2009-2012: tabellerne gemmes i data/ref/official-old.json, fordi sæsonerne ikke kan beregnes. Alle andre år: kun et link til tråden."""
import re,json,os,html,datetime as D,sys,collections
import fetch
from parse import slug
OLD='data/ref/official-old.json'; OUT='data/ref/official.json'
ARCH={67072:('PT',(2007,2008,2009)),67073:('PT',(2011,)),67077:('PCT',(2008,2009)),67078:('PCT',(2011,))}      # 'Rankings Archive': alle sæsoner i én tråd
HIST=[(2010,'PT',11169,'rt'),(2010,'PCT',11159,'rt'),(2012,'PT',25425,'t'),(2012,'PT',25447,'r'),(2012,'PCT',25448,'t'),(2012,'PCT',25465,'r')]
def page(t):
    p=f'cache/{t}.html'
    if not os.path.exists(p): os.makedirs('cache',exist_ok=True); open(p,'wb').write(fetch._get(f'https://pcmdaily.com/forum/viewthread.php?thread_id={t}'))
    return fetch.decode(open(p,'rb').read())
txt=lambda c:re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',c))).strip()
def blocks(h):
    """Tabeller som lister af rækker; i 2009 er de skrevet med tabulatorer."""
    B=[[[txt(c) for c in re.findall(r'(?s)<td[^>]*>(.*?)</td>',r)] for r in re.findall(r'(?s)<tr>(.*?)</tr>',b)] for b in re.findall(r"(?s)<table style='width:\d+%;'>(.*?)</table>",h)]
    if B: return B
    out=[]
    for l in h.split('<br />'):
        c=[txt(x) for x in l.split('\t')]
        if len(c)>2 and c[0].isdigit():
            if c[0]=='1' or not out: out.append([])
            out[-1].append(c)
    return out
def read(t,what):
    """-> (hold [[plads,navn,point]], ryttere [[plads,navn,hold,point]]). En tabel, der fortsætter hvor den forrige slap, hører med til den."""
    T=[]
    for b in blocks(page(t)):
        R=[[x for x in r if x!=''] for r in b if r and r[0].isdigit()]; R=[r for r in R if len(r)>=3 and r[-1].isdigit()]
        if not R: continue
        k='t' if len(R[0])==3 else 'r'
        if int(R[0][0])>1 and T and T[-1][0]==k and int(R[0][0])-1<=int(T[-1][1][-1][0])+1: T[-1][1].extend(R)
        else: T.append([k,R])
    tm=[x[1] for x in T if x[0]=='t']; rd=[x[1] for x in T if x[0]=='r' and int(x[1][0][-1])>300]
    pick=(lambda L:L[-1]) if t==15750 else (lambda L:L[0])      # 2011: den sidste tabel i tråden er slutstillingen
    def rider(r):
        b=r[1:-2]; b=b[:-1] if re.fullmatch('[A-Z]{3}',b[-1]) and len(b)>1 else b; return [int(r[0]),' '.join(b),r[-2],int(r[-1])]
    return ([[int(r[0]),r[1],int(r[2])] for r in pick(tm)] if 't' in what and tm else [],[rider(r) for r in pick(rd)] if 'r' in what and rd else [])
def archive(t,want):
    """{år: (hold, ryttere)}: årstal, 'Teams' og 'Individual' står som overskrifter mellem tabellerne."""
    h=page(t); O={}; y=k=None
    for m in re.finditer(r"(?s)<table style='width:\d+%;'>(.*?)</table>|>\s*(20\d\d)\s*<|>\s*(Teams?|Individual)\s*<",h):
        if m[2]: y=int(m[2]); k=None
        elif m[3]: k='r' if m[3]=='Individual' else 't'
        elif y in want and k:
            q=O.setdefault(y,([],[]))
            for r in re.findall(r'(?s)<tr>(.*?)</tr>',m[1]):
                r=[x for x in (txt(c) for c in re.findall(r'(?s)<td[^>]*>(.*?)</td>',r)) if x]
                if len(r)<3 or not r[0].isdigit() or not r[-1].isdigit(): continue
                if k=='t': q[0].append([int(r[0]),r[1],int(r[-1])])
                else:
                    b=r[1:-2]; b=b[:-1] if len(b)>1 and re.fullmatch('[A-Z]{3}',b[-1]) else b; q[1].append([int(r[0]),' '.join(b),re.sub(r'^Wildcard: |\s*\(S\)$','',r[-2]),int(r[-1])])
    return O
# forkortede eller fejlskrevne navne i de gamle lister
FIX={'Jose Rujano Guillen':'Jose Rujano','J-M Mercado':'Juan Miguel Mercado','A Lund':'Anders Lund','Samuel Sanchez G.':'Samuel Sanchez Gonzalez','J. A. G. Marchante':'Jose Angel Gomez Marchante','L. Bak':'Lars Ytting Bak','S. M. M. Paulinho':'Sergio Paulinho','Volodomyr Bileka':'Vladimir Bileka','J. Nazon':'Jean-Patrick Nazon','Francisco Echarri':'Francisco Javier Echarri','Andres Díaz Corrales':'Andres Miguel Diaz Corrales','Martin Mata Cabello':'Martin Mata','Roman Te Brake':'Remco Te Brake'}
clean=lambda n:(lambda n:FIX.get(n,n))(re.sub(r'^.*(?:/>|\[/flag|#N/A)\s*','',n).strip())
def old():
    O={}
    for t,(d,Y) in ARCH.items():
        for y,(a,b) in archive(t,Y).items(): O[f'{y}-{d}']={'t':a,'r':b,'src':[[t,'Teams and riders']]}
    for y,d,t,what in HIST:
        q=O.setdefault(f'{y}-{d}',{'t':[],'r':[],'src':[]}); a,b=read(t,what)
        for k,v in(('t',a),('r',b)):
            if v: q[k]=v
        q['src'].append([t,{'t':'Teams','r':'Riders'}.get(what,'Teams and riders')])
    for q in O.values(): q['r']=[[p,clean(html.unescape(n)),t,v] for p,n,t,v in q['r']]
    json.dump(O,open(OLD,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')); return O
FIN='data/ref/official-final.json'
def final(t,dv):
    """Den afsluttende rangliste i én division: (hold [[plads,navn,point]], ryttere [[plads,navn,hold,point]]). Kun til visning; tallene bruges ikke i beregninger."""
    G=[]; now=None; n0=lambda x:re.fullmatch(r'-?\d+',x)
    for b in blocks(page(t)):
        hd=next(([c.lower() for c in r] for r in b if any(c.lower() in('team','rider','total','total points') for c in r)),[]); R=[]
        for r in b:
            c=[x for x in r if x!='']
            if len(c)<3 or not n0(c[0]) or any(x in('captain','percentage','real ranking') for x in hd): continue
            i=next((k for k,x in enumerate(c) if not n0(x) and x!='='),None)
            if i is None: continue
            W=c[i:]; w=[x for x in W if re.search(r'[^\W\d_]',x)]; nums=[x for x in W if n0(x)]
            if not nums: continue
            if len(w)==1:                                                    # hold: 'Total' efter overskriften, ellers det første hele tal
                j=hd.index('total') if 'total' in hd and len(hd)==len(r) else None
                v=r[j] if j is not None and n0(r[j]) else nums[0]; R.append(['t',int(c[0]),w[0],int(v)])
            else:
                k=next((q for q in range(1,len(w)) if re.fullmatch('[A-Z]{3}',w[q])),None)
                if k is None: nm,tm=w[:-1],w[-1]
                elif k==len(w)-1: nm,tm=w[:k-1],w[k-1]                       # 2013: landet står sidst
                else: nm,tm=w[:k],w[-1]
                R.append(['r',int(c[0]),' '.join(nm[1:]+nm[:1]),tm,int(nums[-1])])
        T=[x[1:] for x in R if x[0]=='t']; Q=[x[1:] for x in R if x[0]=='r']
        if len(T)>=8:
            if now is None or now['r']: now={'t':[],'r':[]}; G.append(now)
            if sum(x[2] for x in T)>sum(x[2] for x in now['t']): now['t']=T
        elif Q and now is not None and (not now['r'] and Q[0][0]==1 or now['r'] and Q[0][0]==now['r'][-1][0]+1): now['r']+=Q
    G=[g for g in G if g['r']]
    return G[1] if dv=='CT' and len(G)>1 and FIXED.get('2013-CT')==t or dv=='CT' and FIXED.get('2014-CT')==t else G[0]
def finals(S):
    F=json.load(open(FIN,encoding='utf-8')) if os.path.exists(FIN) else {}
    for k,(t,f) in S.items():
        if f!='Final' or k in F or int(k[:4])<2013: continue
        try: g=final(t,k[5:]); assert len(g['t'])>=10 and len(g['r'])>=50,'for kort'; F[k]={**g,'src':[[t,'Teams and riders']]}; print('slutrangliste',k,len(g['t']),g['t'][0],g['t'][-1],len(g['r']),g['r'][0],g['r'][-1])
        except Exception as x: print('OBS slutrangliste kan ikke læses',k,t,repr(x)[:120])
    json.dump(dict(sorted(F.items(),reverse=True)),open(FIN,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
NAME=re.compile(r'\brank',re.I); NOT=re.compile(r'predict|nation|graph|rider of|region|progress',re.I)
# de afsluttende ranglister, som titlen ikke giver et årstal til at kende
FIXED={'2013-PT':32833,'2013-PCT':32831,'2013-CT':32831,'2014-PT':38102,'2014-PCT':38099,'2014-CT':38099,'2015-PT':42451,'2015-PCT':42452,'2015-CT':42453,'2016-PT':47000,'2016-PCT':47001,'2016-CT':46998,'2017-PT':50079,'2017-PCT':50074,'2017-CT':50080,'2018-PT':53452,'2018-PCT':53453,'2018-CT':53455,'2019-PT':56421,'2019-PCT':56419,'2019-CT':56418,'2020-PT':59037,'2020-PCT':59038,'2020-CT':59039,'2021-PT':61449,'2021-PCT':61447,'2021-CT':61448,'2022-PT':64572,'2022-PCT':64567,'2022-CT':64568,'2023-PT':66551,'2023-PCT':66556,'2023-CT':66557,'2024-PT':69823,'2024-PCT':69824,'2024-CT':69825,'2025-PT':72421,'2025-PCT':72420,'2025-CT':72423}
def new():
    """Nyeste rangliste i den sæson, der køres nu, og den afsluttende, når den kommer."""
    S={k:[t,'Final'] for k,t in FIXED.items()}
    if os.path.exists(OUT): S={**json.load(open(OUT,encoding='utf-8')),**S}
    y=max(int(p[9:13]) for p in os.listdir('data/ref') if re.fullmatch(r'calendar-\d{4}\.json',p)); top=max(FIXED.values())
    for f in(31,39):
        for row in(0,20,40):
            h=fetch.decode(fetch._get(f'https://pcmdaily.com/forum/viewforum.php?forum_id={f}&rowstart={row}'))
            for t,n in re.findall(r'viewthread\.php\?(?:forum_id=\d+&(?:amp;)?)?thread_id=(\d+)[^>]*>([^<]{3,})<',h):
                m=re.search(r'\b(PT|PCT|CT)\b',n); t=int(t)
                if not m or t<=top or not NAME.search(n) or NOT.search(n): continue
                k=f'{y}-{m[1]}'; fin='Final' if re.search(r'\bfinal\b',n,re.I) and not re.search('pre-?final',n,re.I) else html.unescape(n)
                if k not in S or S[k][1]!='Final' and t>S[k][0]: S[k]=[t,fin]
    json.dump(S,open(OUT,'w',encoding='utf-8'),ensure_ascii=False,indent=0); return S
def forum(S,F='data/ref/forum.json'):
    """Til eksporten af ranglister: holdenes ikoner, landekoder og sæsonens antal løbsdage pr. division, som de står i de seneste ranglister."""
    O=json.load(open(F,encoding='utf-8')) if os.path.exists(F) else {'nat':{},'mic':{},'rd':{}}; C=collections.defaultdict(collections.Counter)
    for k,(t,_) in S.items():
        y=k[:4]
        if not os.path.exists(f'cache/{t}.html') and y in O['mic'] and k in O.get('seen',{}) and O['seen'][k]==t: continue
        try: h=page(t)
        except Exception as x: print('OBS rangliste kan ikke hentes',t,repr(x)[:80]); continue
        O.setdefault('seen',{})[k]=t; M=O['mic'].setdefault(y,{})
        for u,n in re.findall(r"pcmdaily\.com/(images/mg/[\w/]*?[Mm]icros?/\w+\.png)'[^>]*class='forum-img' />(?:</span>)?\s*</td>\s*<td>([^<]+)</td>",h): M[slug(html.unescape(n))]=u
        for n,c in re.findall(r'<td>([^<]+)</td><td>([A-Z]{3})</td>',h): C[slug(html.unescape(n))][c]+=1
        for q in blocks(h):
            H=[x.lower() for x in q[0]] if q else []
            if 'pprd' in H and 'proj' in H:
                f=lambda r,x:float(r[H.index(x)].replace(',','.')); v=sorted(round(f(r,'proj')/(f(r,'total')/f(r,'rd'))) for r in q[1:] if len(r)==len(H) and f(r,'total')>200); 
                if v: O['rd'].setdefault(y,{})[k[5:]]=v[len(v)//2]
    json.dump(O,open(F,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':')); return O,C
if __name__=='__main__':
    if '--old' in sys.argv or not os.path.exists(OLD):
        for k,v in old().items(): print(k,len(v['t']),v['t'][:1],v['t'][-1:],len(v['r']),v['r'][:1],v['r'][-1:],v['src'])
    S=new(); finals(S); forum(S); print(len(S),'officielle ranglister;',{k:v for k,v in S.items() if k[:4]=='2026'})
