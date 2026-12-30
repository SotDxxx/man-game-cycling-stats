"""Træning: hvilke ryttere er trænet, i hvilken evne, og hvad det kostede. Listerne står i forum 70 (én tråd pr. sæson).
  python scripts/training.py            henter kun sæsoner, der mangler
  python scripts/training.py --all      læser alle lister igen
Resultat: data/ref/training-<år>.json  [[rytter-slug, navn, hold som skrevet, evne, før, efter, pris], ...]"""
import re,json,os,sys,html,glob,difflib
sys.path.insert(0,os.path.dirname(__file__))
import fetch
from parse import slug
THREADS={2011:12364,2012:18612,2013:27821,2014:34618,2015:40085,2016:44915,2017:48954,2018:51687,2019:54897,2020:57657,2021:60095,2022:62928,2023:65540,2024:67821,2025:71794,2026:73491}
KEY={'fl':'Flat','flat':'Flat','mo':'Mountain','mountain':'Mountain','mountains':'Mountain','mou':'Mountain','mm':'MidMountain','mid mountain':'MidMountain','midmountain':'MidMountain','medium mountain':'MidMountain','med mountain':'MidMountain',
 'hi':'Hill','hill':'Hill','hills':'Hill','hil':'Hill','tt':'TT','time trial':'TT','timetrial':'TT','st':'Stamina','stamina':'Stamina','sta':'Stamina','rs':'Resistance','resistance':'Resistance','res':'Resistance','resist':'Resistance',
 'rc':'Recovery','recovery':'Recovery','rec':'Recovery','recup':'Recovery','recuperation':'Recovery','cb':'Cobbles','co':'Cobbles','cobble':'Cobbles','cobbles':'Cobbles','cob':'Cobbles','sp':'Sprint','sprint':'Sprint','spr':'Sprint',
 'ac':'Acceleration','acc':'Acceleration','acceleration':'Acceleration','accel':'Acceleration','accelaration':'Acceleration','fi':'Fighter','fighter':'Fighter','fight':'Fighter','fig':'Fighter','dh':'Downhill','downhill':'Downhill','down hill':'Downhill','descending':'Downhill','dow':'Downhill','do':'Downhill',
 'pr':'Prologue','pro':'Prologue','prl':'Prologue','prologue':'Prologue'}
KEY.update({'h':'Hill','hl':'Hill','m':'Mountain','mon':'Mountain','mt':'Mountain','acceleratio':'Acceleration','accelerations':'Acceleration'})
FIX={2012:{'van den Hugenhaben':'van der Hugenhaben'},2013:{'Dan Martin':'Daniel Martin','Chris Sutton':'Christopher Sutton'},2022:{'McKenna Rth':'McKenna Sean'}}      # navne, der ikke kan genkendes (kontrolleret mod databasen)
DROP={(2011,'walter-pedraza','Hill',79),(2024,'takeaki-amezawa','Mountain',80)}      # skrevet ved en fejl og rettet længere nede i samme indlæg ('It will be: ...')
STATS=['Flat','Mountain','MidMountain','Hill','TT','Stamina','Resistance','Recovery','Cobbles','Sprint','Acceleration','Fighter','Downhill','Prologue']
ROW=re.compile(r'^(.+?)\s+('+'|'.join(sorted(map(re.escape,KEY),key=len,reverse=True))+r')\.?\s+(\d\d)\s*(?:->|-|–|to|→)?\s*(\d\d)\s*(?:€|EUR)?\s*([\d.,]{5,11})\s*(?:€|EUR)?\W*$',re.I)
NEAR=re.compile(r'\b\d\d\s+\d\d\b\D{0,6}\d{1,3}[.,]\d{3}')
def page(t,r=0):
    p=f'cache/{t}{"-"+str(r) if r else ""}.html'
    if not os.path.exists(p):
        os.makedirs('cache',exist_ok=True); open(p,'wb').write(fetch._get(f'https://pcmdaily.com/forum/viewthread.php?thread_id={t}'+(f'&rowstart={r}' if r else '')))
    return fetch.decode(open(p,'rb').read())
def lines(t):
    h=page(t); n=max([int(q) for q in re.findall(rf'thread_id={t}&(?:amp;)?rowstart=(\d+)',h)]+[0]); out=[]
    for r in range(0,n+1,20):
        x=re.sub(r'<[^>]+>',' ',re.sub(r'(?i)<br ?/?>|</tr>|</div>|</li>','\n',page(t,r)))
        out+=[re.sub(r'\s+',' ',html.unescape(l)).strip() for l in x[x.find('Posted on'):].split('\n')]
    return out
def read(y,t,log=print):
    D=json.load(open(f'data/ref/{y}.json',encoding='utf-8')); S=json.load(open(f'data/ref/stats-{y}.json',encoding='utf-8'))
    P=[(set(slug(r[1]).split('-')),slug(r[1]),r[1],slug(r[2] or '')) for r in D['riders']]; out=[]; seen=set()
    for l in lines(t):
        for x,z in FIX.get(y,{}).items(): l=l.replace(x,z)
        m=ROW.match(l)
        if not m:
            if NEAR.search(l) and len(l)<140: log('  ikke læst',y,l)
            continue
        pre,st,a,b,c=m.groups(); st=KEY[st.lower()]; a,b,c=int(a),int(b),int(re.sub(r'\D','',c)); w=slug(pre).split('-'); W=set(w)
        C=[(len(q[0]),difflib.SequenceMatcher(None,'-'.join(x for x in w if x not in q[0]),q[3]).ratio(),q) for q in P if len(q[0])>1 and q[0]<=W]
        if not C:      # lille stavefejl i navnet
            for q in P:
                T=q[1].split('-'); z=[max((difflib.SequenceMatcher(None,x,v).ratio(),v) for v in w) for x in T]
                if len(T)>1 and min(x for x,_ in z)>.74 and sum(x for x,_ in z)/len(z)>.86: C.append((sum(x for x,_ in z)/len(z),difflib.SequenceMatcher(None,'-'.join(x for x in w if x not in {v for _,v in z}),q[3]).ratio(),q))
            if C: log('  stavefejl',y,l,'->',max(C)[2][2],round(max(C)[0],2))
        if not C: log('  UKENDT rytter',y,l); continue
        q=max(C,key=lambda x:(x[0],x[1]))[2]; k=(q[1],st,a,b)
        if k in seen or (y,q[1],st,a) in DROP: continue
        seen.add(k); out.append([q[1],q[2],' '.join(x for x in pre.split() if slug(x) not in q[0]) ,st,a,b,c])
    bad=0      # kontrol: står den trænede værdi i sæsonens database?
    for k in {(r[0],r[3]) for r in out}:
        v=(S.get(k[0]) or [None]*14)[STATS.index(k[1])]; top=max(r[5] for r in out if (r[0],r[3])==k)
        if v!=top: bad+=1; log('  database',y,k,'database',v,'liste',top)
    log(y,len(out),'træninger',len({r[0] for r in out}),'ryttere',f"{sum(r[6] for r in out):,}",'afviger fra databasen',bad); return out
def find(y):
    """En ny sæsons liste: et opslag i forum 70 med 'training' i titlen, der er nyere end den sidste kendte og kan læses mod sæsonens database."""
    import sources as Z
    q=lambda *a:None
    for t,n in Z.topics(70,0)+Z.topics(70,20)+Z.topics(70,40):
        if t<=max(THREADS.values()) or not re.search('(?i)training',n): continue
        R=read(y,t,q); S=json.load(open(f'data/ref/stats-{y}.json',encoding='utf-8'))
        bad=sum((S.get(r[0]) or [0]*14)[STATS.index(r[3])]!=max(z[5] for z in R if (z[0],z[3])==(r[0],r[3])) for r in R)
        if len(R)>=20 and bad<.15*len(R): return t,R
    return None,None
if __name__=='__main__':
    for y,t in THREADS.items():
        p=f'data/ref/training-{y}.json'
        if os.path.exists(p) and '--all' not in sys.argv: continue
        json.dump(read(y,t),open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=0)
    y=max(int(p[-9:-5]) for p in glob.glob('data/ref/stats-*.json'))
    if y not in THREADS and not os.path.exists(f'data/ref/training-{y}.json'):
        t,R=find(y)
        if t: json.dump(R,open(f'data/ref/training-{y}.json','w',encoding='utf-8'),ensure_ascii=False,indent=0); json.dump({str(y):t},open('data/ref/training-threads.json','w')); print('ny træningsliste',y,t,len(R))
