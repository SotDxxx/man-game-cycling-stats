"""Mesterskaber og Tour de l'Avenir (delforum 45). Et opslag kan rumme både linjeløb og enkeltstart og flere lande på én gang."""
import glob,collections as C,html,json,os,re,sys
sys.path.insert(0,os.path.dirname(__file__))
import fetch; from parse import TABLE,text,unmangle,secs,slug,oneline,known
TT=re.compile(r'\b(?:individual )?time[ -]?trials?\b|\bI?TTs?\b|chrono|contre',re.I); RR=re.compile(r'\broad ?race|\bRRs?\b|line race',re.I); TTT=re.compile(r'team time|\bTTT\b',re.I)
WIDE=re.compile(r"<table style='width:75%;'>(.*?)</table>",re.S)      # VM 2021 er skrevet i smallere tabeller
def first(page):
    if 'forum_breadcrumbs' not in page: return page
    """Kun det første indlæg i tråden."""
    b=page[page.find('forum_breadcrumbs'):]; i=re.search(r'#1<',b) or re.search(r'#1\b',b); j=re.search(r'>\s*#2\s*<',b)
    return b[i.start() if i else 0:j.start() if j else len(b)]
def tables(page):
    """[(tekst siden forrige tabel, rækker)] med rækker [plads, navn, hold, sekunder efter, vindertid]."""
    b=first(page); out=[]; last=0
    for m in (TABLE if TABLE.search(b) else WIDE).finditer(b):
        pre=text(re.sub(r'<br ?/?>|</div>|</p>',' | ',b[last:m.start()])); last=m.end()
        raw=[[unmangle(text(x)) for x in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)] for r in re.findall(r'<tr>(.*?)</tr>',m[1],re.S)]
        raw=oneline([r for r in raw if any(r)]); rows=[]; hd=''
        for r in raw:
            r=[x for x in r if x]
            if len(r)==1 and not r[0][0].isdigit(): hd+=' '+r[0]; continue
            if not r or not re.fullmatch(r'\d+\.?',r[0]) or len(r)<2: continue
            rows.append(r)
        out.append([pre+' '+hd,rows,raw])
    return out
FLAG=json.load(open('data/ref/countries.json')); IOC=FLAG['ioc']; LAND={v[1].lower():k for k,v in FLAG['flags'].items()}; NAME=lambda c:FLAG['flags'][c][1]
REFS={}
def ref(y):
    if y not in REFS:
        p=f'data/ref/{y}.json'; REFS[y]={slug(x[1]):x for x in json.load(open(p,encoding='utf-8'))['riders']} if os.path.exists(p) else {}
    return REFS[y]
ANY={}
def nat(n,y):
    """Rytterens land ('dk') fra sæsonens database, ellers fra den nyeste, hvor han står."""
    k=slug(n); x=ref(y).get(k)
    if x and IOC.get(x[3]): return IOC[x[3]]
    if not ANY:
        for q in range(2007,2040):
            for a,b in ref(q).items():
                if IOC.get(b[3]): ANY[a]=IOC[b[3]]
        for a,b in json.load(open('aliases.json')).get('same',{}).items(): ANY.setdefault(a,ANY.get(b))
        for a,b in json.load(open('data/ref/rider-info.json')).items(): ANY.setdefault(a,b['nat'])
    return ANY.get(k) or json.load(open('aliases.json')).get('rider_flags',{}).get(k)
START=[(0,2008),(4100,2009),(8000,2010),(12000,2011),(17000,2012),(27000,2013),(34000,2014),(39000,2015),(43500,2016),(48000,2017),(51000,2018),(54000,2019),(57000,2020),(59500,2021),(62300,2022),(65000,2023),(67100,2024),(71500,2025),(73516,2026)]      # hvilken sæson hører tråden til? Mesterskaberne køres sidst på sæsonen
START+=[(a,y) for a,y in json.load(open('config.json',encoding='utf-8')).get('season_starts',[]) if y>START[-1][1]]      # nye sæsoner findes af update.py
season=lambda t:max(y for a,y in START if t>=a)
SKIPT=re.compile(r'^\[|discussion|sign up|qualif|track|list of|about|history|crit|sachsen|bay cycl|hill climb|announced|keirin|pursuit|sprint|mtb|heat|preliminary|olympics$|champions$|nordic and baltic|balkan|caribbean|puncheur|vlaanderen|roubaix',re.I)
CONT=[('Oceanian',r'oceani'),('African',r'afric'),('Asian',r'asia'),('Pan American',r'america|panameri'),('European',r'europ')]
def group(n,y):
    """Titel -> (nøgle, navn) for et mesterskab; None for nationale mesterskaber; '' når det ikke skal med."""
    if re.search('avenir',n,re.I): return ''
    if SKIPT.search(n) and not re.search(r"'B' Olympics",n): return ''
    if re.search('olymp',n,re.I): return 'og','Olympic Games'
    if re.search(r'intercontinental',n,re.I): return 'ic','Intercontinental Championships'
    if re.search(r'\bworlds?\b',n,re.I): return 'wc','World Championships'
    if re.search(r'mix|national|south african|I{1,3}\b',n,re.I) or re.search(r'\(.*,',n): return None
    if re.search(r'continental ch|european road|^(african|asian|panamerican|east asian|west asian|south american) ',n,re.I):
        if re.search(r'east asian|west asian|south american',n,re.I): return ''      # regionale
        k=next((a for a,r in CONT if re.search(r,n,re.I)),None)
        if not k: return ''
        return {'Oceanian':'oc','African':'af','Asian':'as','Pan American':'am','European':'ec'}[k],k+' Championships'
    return None
GAPS=re.compile(r'^(s\.?\s?t\.?|-|"|,,|same)$',re.I)
def norm(rows):
    """-> ([[plads, navn, hold, sekunder efter]], vindertid)"""
    out=[]; lead=None; g=0
    for i,r in enumerate([r for r in rows if r[-1].strip().upper() not in('DNF','DNS','OTL','DSQ')]):      # udgåede står med plads og DNF i én tråd
        p=int(r[0].rstrip('.')); t=r[-1] if len(r)>2 and (secs(r[-1]) is not None or GAPS.match(r[-1])) else None
        body=r[1:-1] if t is not None else r[1:]
        if len(body)>2 and re.fullmatch(r'[A-Z]{3}',body[0]): body=body[1:]
        if len(body)==3 and not known(body[1]): body=[body[1]+' '+body[0],body[2]] if slug(body[1]+' '+body[0]) in ANY else [body[0]+' '+body[1],body[2]]
        body[0]=re.sub(r'\s*\([A-Z]{3}\)$|\*+$','',body[0])
        v=secs(t.replace('’',"'")) if t is not None else None
        if i==0 and v is not None: lead=v; g=0
        elif t is not None:
            if v is not None and lead and v>=lead: v-=lead      # samlet tid i stedet for tidsforskel
            g=v if v is not None else g
        out.append([p,body[0],body[1] if len(body)>1 else '',g if t is not None or i==0 and lead is not None else None])
    return out,lead
def kind(title,pre,rows,lead):
    """RR, ITT eller TTT"""
    if TTT.search(title) and not RR.search(title): return 'TTT'
    if TT.search(title): return 'ITT'
    if RR.search(title): return 'RR'
    t=[r[3] for r in rows if r[3] is not None]; same=sum(a==b for a,b in zip(t,t[1:]))/max(1,len(t)-1)
    if lead and lead<4500 and (same<.45 or len(t)<4): return 'ITT'
    if lead and lead>5400: return 'RR'
    a=[m.start() for m in TT.finditer(pre)]; b=[m.start() for m in RR.finditer(pre)]
    if a and (not b or a[-1]>b[-1]): return 'ITT'
    return 'RR'
LONG={'RR':'Road Race','ITT':'Time Trial','TTT':'Team Time Trial'}
CODES=re.compile(r'\b[A-Z]{3}\b')
def later(page):
    """Forfatterens egne senere opslag i tråden: enkeltstarten ligger tit i opslag nr. 2."""
    Q=re.split(r'(?=<!--forum_thread_prepost)',page)[1:]; who=lambda q:(re.search(r'profile\.php\?lookup=(\d+)',q) or [0,0])[1]
    return [q for q in Q[1:] if who(q)==who(Q[0]) and TABLE.search(q)]
def read(tid,title,page):
    """Alle løb i tråden: først det første opslag, så det, som senere opslag føjer til."""
    out=read1(tid,title,page); top=lambda e:[(r[1],r[3]) for r in e['rows'][:4]]
    for q in later(page):
        for e in read1(tid,title,q,True):
            same=[o for o in out if o['nat']==e['nat'] and o['group']==e['group']]
            if any(top(o)==top(e) or [r[1] for r in o['rows']]==[r[1] for r in e['rows']] and len(e['rows'])>3 for o in same): continue
            if any(o['kind']==e['kind'] for o in same):
                k={'RR':'ITT','ITT':'RR'}.get(e['kind']); 
                if e['group']!='nc' or not k or any(o['kind']==k for o in same) or e['sure']: continue
                e=ev(e['season'],e['group'],e['name'].rsplit(' - ',1)[0],k,e['nat'],e['rows'],e['lead'],tid,e['posted'])
            out.append(e)
    for a in [e for e in out if e['group']=='nc' and e['kind']=='RR' and len(CODES.findall(title))>1]:      # en enkeltstart er aldrig længere end linjeløbet
        b=next((e for e in out if e['nat']==a['nat'] and e['kind']=='ITT' and e['group']=='nc'),None)
        if b and a['lead'] and b['lead'] and b['lead']>a['lead']*1.05 and a['lead']<4500: 
            for q,k in((a,'ITT'),(b,'RR')): q.update({z:v for z,v in ev(q['season'],'nc',q['name'].rsplit(' - ',1)[0],k,q['nat'],q['rows'],q['lead'],q['tid'],q['posted']).items() if z in('id','line','name','kind')})
    return out
def read1(tid,title,page,more=False):
    """Ét opslag -> liste af løb: {id, name, group, kind, nat, season, rows, lead, tid, posted}"""
    y=season(tid); g=group(title,y); out=[]
    if g=='': return []
    m=re.search(r'#\d+ Posted on (\d\d)-(\d\d)-(\d{4})',text(page[0 if more else page.find('forum_breadcrumbs'):][:60000])); posted=f'{m[3]}-{m[2]}-{m[1]}' if m else None
    nat('',y); T=[]
    for pre,rows,raw in tables(page):
        if raw and raw[0][0]=='Country' and 'Winner' in raw[0][1:3]:      # kun vindere og nr. 2 pr. land
            q=[m.start() for m in TT.finditer(pre[-90:])]; k='ITT' if q and q[-1]>max([m.start() for m in RR.finditer(pre[-90:])],default=-1) else 'RR'
            for r in raw[1:]:
                c=IOC.get(r[0]) or IOC.get({'ABW':'ARU','AIA':'AIA'}.get(r[0],''))
                if c and len(r)>=3: out.append(ev(y,'nc',f'National Championships {NAME(c)}',k,c,[[i+1,r[1+2*i],r[2+2*i] if len(r)>2+2*i else '',None] for i in range((len(r)-1)//2) if r[1+2*i] not in('-','')],None,tid,posted))
            continue
        if not rows or re.search(r'start ?list|favou?rites|time ?check|check ?point|intermediate|spoiler:? *$',pre[-60:],re.I) and rows[0][-1][:1].isalpha() and not GAPS.match(rows[0][-1]): continue
        if re.search('check',pre[-40:],re.I): continue
        p0=rows[0][0].rstrip('.')
        if p0=='1' and not g and all(len(r)>=3 and all(nat(q,y) for q in r[1:]) for r in rows[:2]):      # én kolonne pr. land
            k='ITT' if TT.search(pre[-80:]) else 'RR'
            for j in range(1,len(rows[0])):
                c=nat(rows[0][j],y); out.append(ev(y,'nc',f'National Championships {NAME(c)}',k,c,[[i,r[j],'',None] for i,r in enumerate([r for r in rows if len(r)>j and nat(r[j],y)==c],1)],None,tid,posted))
            continue
        if T and p0!='1' and int(p0)>1: T[-1][1].extend(rows); continue
        if p0!='1': continue
        T.append([pre,list(rows)])
    if not T: return out
    N=[]
    for pre,rows in T:
        R,lead=norm(rows); N.append([pre,R,lead])
    two=sum(1 for _,R,_ in N if R[0][2]=='' or len(R[0])<4)
    if g:                                       # internationale mesterskaber
        key,name=g; u23=bool(re.search(r'u-?23|under 23',title,re.I)); b=bool(re.search(r"(^|[^\w])'?B'?[ -]+(world|race|road|rr|olymp|champ)",title,re.I)); 
        k0='TTT' if TTT.search(title) else None
        if k0:
            tt=[x for x in N if len({r[2] for r in x[1]})<=1 and not x[1][0][2]] ; full=[x for x in N if x not in tt]
            tm=tt[-1] if tt else None; rd=max(full,key=lambda x:len(x[1])) if full else None
            e=ev(y,key,name,'TTT',None,(rd or tm)[1] if rd else [],(tm or rd)[2],tid,posted); 
            if tm: e['nations']=[[r[0],r[1],r[3]] for r in tm[1]]
            return [e]
        x=max(N,key=lambda x:(len(x[1]),)); k=kind(title,x[0],x[1],x[2])
        return [ev(y,key+('-u23' if u23 else '-b' if b else ''),name+(' U23' if u23 else ' B' if b else ''),k,None,x[1],x[2],tid,posted)]
    multi=bool(re.search(r'mix|other|minor|baltic|czechoslov|small countr|\bafrica\b|\(.*,|/|&|\+|PLB|LAH|south american',title,re.I)) or len(CODES.findall(title))>1
    KK=[kind(re.sub(r'national.*|champ.*','',title,flags=re.I)+' '+' '.join(re.findall(r'\b(?:RR|TT|ITT|Road Race|Time Trial)\b',title)),pre,R,lead) for pre,R,lead in N]
    if len(N)==1 and not more and y!=2014 and (y<2020 or not TT.search(title+pre)) and not TT.search(title): KK=['RR']      # ét resultat i opslaget: linjeløbet
    if len(N)==2 and KK[0]==KK[1] and all(x[2] for x in N) and not re.search(r'\b(RR|TT|ITT)\b',title):      # to løb af samme slags kan ikke passe: det længste er linjeløbet
        KK=['RR','ITT'] if N[0][2]>N[1][2] else ['ITT','RR']
    for k,(pre,R,lead) in zip(KK,N):
        ct=C.Counter(c for r in R if (c:=nat(r[1],y)))
        R=[r for r in R if slug(r[1])!='fake-rider']; top=ct.most_common(1)[0][1] if ct else 0; multi=multi or sum(v>=2 for v in ct.values())>=3 and top<.6*sum(ct.values())
        if not ct: UNK.append((tid,title,len(R))); continue
        if not multi or len(ct)==1 or ct.most_common(1)[0][1]>=.85*len(R) and not multi:
            c=ct.most_common(1)[0][0]
            al=lambda n:nat(n,y) not in(c,None) and ANY.get(slug(n))!=c
            if al(R[0][1]): q0=[q for q in R if not al(q[1])]; g0=q0[0][3]; lead=None if lead is None or g0 is None else lead+g0; R=[[i,q[1],q[2],None if q[3] is None or g0 is None else q[3]-g0] for i,q in enumerate(q0,1)]      # udlændinge kan ikke blive mestre
            e=ev(y,'nc',f'National Championships {NAME(c)}',k,c,R,lead,tid,posted); out.append(e); continue
        for c in ct:                             # fælles løb: bedste rytter fra hvert land er national mester
            r=[q for q in R if nat(q[1],y)==c]; g0=r[0][3]
            e=ev(y,'nc',f'National Championships {NAME(c)}',k,c,[[i,q[1],q[2],None if q[3] is None or g0 is None else q[3]-g0] for i,q in enumerate(r,1)],None if lead is None or g0 is None else lead+g0,tid,posted); e['shared']=sorted(ct); out.append(e)
    return out
UNK=[]
def ev(y,g,name,k,c,rows,lead,tid,posted):
    i=f"{g}{'-'+slug(NAME(c)) if c else ''}-{k.lower()}"
    return {'id':f'{y}-{i}','line':i,'name':f'{name} - {LONG[k]}','group':g,'kind':k,'nat':c,'season':y,'rows':rows,'lead':lead,'tid':tid,'posted':posted,'sure':False}
NATION={'Usa','USA','Great Britain','Britain','Russia','Mix','Mixed','Mixed team','World','Europe','Africa','Asia','America','Oceania','South Korea','Iran','Holland'}
CAT={'wc':'WC','og':'OL','ec':'EC','af':'CC','as':'CC','am':'CC','oc':'CC','ic':'CC','nc':'NC'}
def result(e):
    """Løbet i samme form som de almindelige resultater. Rytterne står med det hold, de kørte for i sæsonen - aldrig med et land."""
    y=e['season']; g=e['group']; R=ref(y); rows=[]; nr={}
    if e['kind']=='TTT':
        for q in e.get('nations',[]): nr[slug(q[1])]=q[0]
    for p,n,t,gap in e['rows']:
        if slug(n)=='fake-rider': continue
        x=R.get(slug(n)); land=t
        if g!='nc' or not t: t=(x[2] if x and x[2] and slug(x[2])!='free-agent' else '') or 'No Contract'
        if e['kind']=='TTT': p=nr.setdefault(slug(land),len(nr)+1)
        rows.append([p,n,t,gap])
    s={'tid':e['tid'],'posted':e['posted'],'type':None if e['kind']=='RR' else e['kind'],'tables':{'stage':{'lead':e['lead'],'rows':rows}} if rows else {}}
    if e['kind']=='TTT': s['nations']=e.get('nations') or [[nr[slug(t)],t,None] for t in dict.fromkeys(r[2] for r in e['rows'])]
    if e.get('shared'): s['shared']=[NAME(c) for c in e['shared']]
    c=CAT[g.split('-')[0]]
    return {'name':e['name'],'season':y,'cat':c+(' U23' if g.endswith('-u23') else ' B' if g.endswith('-b') else ''),'oneday':True,'extra':1,'nat':e['nat'],'line':e['line'],'stages':{'1':s}}
def save(d,i):
    p=f"data/champs/{d['season']}/{i}.json"; old=json.load(open(p,encoding='utf-8')) if os.path.exists(p) else None
    if old and old['oneday'] and i!='x':
        a,b=(len(q['stages']['1']['tables'].get('stage',{}).get('rows',[])) for q in(old,d))
        if old['stages']['1'].get('wl'): a=0
        if a>b and old['stages']['1']['tid']!=d['stages']['1']['tid']: return
    os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
def avenir(tid,title,page):
    """En etape af Tour de l'Avenir lægges ind i sæsonens løb."""
    from parse import parse,stage_type
    nat('',2025)
    m=re.search(r'stage\s*(\d+)',title,re.I)
    if not m: return
    n=int(m[1]); y=season(tid) if tid!=70004 else 2024; posted,T,_=parse(page); T.pop('otl',None)
    if 'stage' in T and len(T['stage']['rows'])<10:      # efternavn og fornavn i hver sin kolonne
        from parse import blocks
        for _,q in blocks(page[page.find('forum_breadcrumbs'):]):
            if len(q)>=15 and secs(q[0][-1]) and sum(len(x)==5 for x in q)>.8*len(q): q=[x for x in q if len(x)==5 and x[0].isdigit()]; g=[secs(x[4]) for x in q]; T['stage']={'lead':g[0],'rows':[[int(x[0]),x[2]+' '+x[1],x[3],0 if not i else g[i]] for i,x in enumerate(q)]}
    for k in('stage','gc'):
        g=0
        for r in T.get(k,{'rows':[]})['rows']:
            if T[k].get('lead') is not None and r[3] is None: r[3]=g
            g=r[3]
    if 'gc' in T and not {'stage','ttt'}&set(T) and n==1: T['stage']=json.loads(json.dumps(T['gc']))
    for tb in T.values():                       # kørte de for landshold, vises sæsonens hold i stedet
        for r in tb['rows']:
            if len(r)==4 and (r[2].lower() in LAND or IOC.get(r[2]) or r[2] in NATION): x=ref(y).get(slug(r[1])); r[2]=(x[2] if x and slug(x[2] or '')!='free-agent' else '') or 'No Contract'
    if 'teams' in T and not known(T['teams']['rows'][0][1]): del T['teams']
    p=f'data/champs/{y}/tour-de-l-avenir.json'
    d=json.load(open(p,encoding='utf-8')) if os.path.exists(p) else {'name':"Tour de l'Avenir",'season':y,'cat':'U23','oneday':False,'extra':1,'nat':'fr','line':'tour-de-l-avenir','stages':{}}
    d['stages'][str(n)]={'tid':tid,'posted':posted,'type':stage_type(T),'tables':T}
    d['stages']=dict(sorted(d['stages'].items(),key=lambda q:int(q[0]))); os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
def want(n):
    return bool(re.search(r'avenir.*stage',n,re.I) and not SKIPT.search(n) or group(n,0)!='' and re.search(r'champ|world|olymp|continental|national|\bNC\b|european road',n,re.I))
def take(t,n,force=False):
    page=fetch.thread(t,force)
    if re.search('avenir',n,re.I): avenir(t,n,page); return 1
    X=read(t,n,page)
    for e in X: d=result(e); save(d,e['line'])
    return len(X)
def fill():
    """Nationale mestre, som kun findes i winlisten. Et resultat fra forummet går altid forud."""
    n=0; day={}
    for p in glob.glob('data/champs/2*/nc-*.json'):
        s=json.load(open(p,encoding='utf-8'))['stages']['1']; y=int(p.split(os.sep)[-2])
        if s.get('posted') and not s.get('wl'): day[y]=max(day.get(y,''),s['posted'])
    for y,c,k,r,t in json.load(open('data/ref/nc-winlist.json',encoding='utf-8')):
        e=ev(y,'nc',f'National Championships {NAME(c)}',k,c,[[1,r,t,None]],None,None,day.get(y,f'{y}-12-01')); p=f"data/champs/{y}/{e['line']}.json"
        if os.path.exists(p): continue
        d=result(e); d['stages']['1']['wl']=1; n+=1; json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    return n
if __name__=='__main__':
    import argparse; a=argparse.ArgumentParser(); a.add_argument('--all',action='store_true',help='læs alle kendte tråde igen'); a=a.parse_args()
    P='data/champs/threads.json'; K=json.load(open(P,encoding='utf-8')) if os.path.exists(P) else {}; old=set(K); lost=set(K.get('_lost',[])) if 0 else set()
    for row in(0,20,40):
        for t,n in fetch.listing(45,row): K[str(t)]=n
    # Resultatet kommer tit først senere i tråden: nye tråde læses igen i 14 dage, og i 60 dage, hvis der intet resultat var
    import datetime as D; Q='data/champs/seen.json'; seen=json.load(open(Q,encoding='utf-8')) if os.path.exists(Q) else {}; now=D.date.today(); M='data/champs/unread.json'; u=json.load(open(M,encoding='utf-8')) if os.path.exists(M) and not a.all else []; bad={str(x[0]) for x in u}
    for t in K:
        if t not in old: seen.setdefault(t,str(now))
    again={t for t,d in seen.items() if (now-D.date.fromisoformat(d)).days<=(60 if t in bad else 14)}; json.dump({t:seen[t] for t in seen if t in again},open(Q,'w',encoding='utf-8'),indent=0)
    todo=sorted((int(t),n) for t,n in K.items() if (a.all or t not in old or t in again) and want(n)); ok=0; no=[]
    for t,n in todo:
        try: c=take(t,n,not a.all and str(t) in old)
        except Exception as x: print('FEJL',t,n,repr(x)[:150]); c=0
        ok+=c; no+=[] if c else [[t,season(t),n]]
    os.makedirs('data/champs',exist_ok=True); json.dump(K,open(P,'w',encoding='utf-8'),ensure_ascii=False,indent=0)
    done={t for t,_ in todo}; json.dump([x for x in u if x[0] not in done]+no,open(M,'w',encoding='utf-8'),ensure_ascii=False)
    print(len(todo),'tråde,',ok,'resultater, uden resultat:',len(no)); [print('OBS ukendt land',q) for q in UNK]
    print(fill(),'mestre fra winlisten')
