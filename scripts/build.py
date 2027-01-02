"""Laver de færdige datafiler, som hjemmesiden læser: site/data/."""
import collections as C,copy,datetime as D,difflib,glob,json,math,os,re,shutil,sys,zlib
sys.path.insert(0,os.path.dirname(__file__)); from parse import slug; import points as P
alias=json.load(open('aliases.json',encoding='utf-8'))
cfg=json.load(open('config.json')); FLAG=json.load(open('data/ref/countries.json')); OUT='site/data'
def dump(p,o):
    p=f'{OUT}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True)
    json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
shutil.rmtree(OUT,ignore_errors=True)
REF={}
BUILT=D.datetime.now(D.timezone.utc).strftime('%Y-%m-%dT%H:%MZ')
for p in glob.glob('data/ref/2*.json'):
    r=json.loads(re.sub(r'\[/?url[^\]]*\]','',re.sub(r' ?– ?',' - ',open(p,encoding='utf-8').read()))); REF[int(p[-9:-5])]={'r':{slug(x[1]):x for x in r['riders']},'t':{slug(t['name']):t for t in r['teams']}}
NONE={'r':{},'t':{}}
ST=alias.get('season_teams',{})            # samme hold skrevet på to måder i en sæson
for y,q in ST.items():
    r=REF[int(y)]
    for k,n in q.items():
        if k in r['t']: t=r['t'].pop(k); t['name']=n; r['t'][slug(n)]=t
        for x in r['r'].values():
            if slug(x[2] or '')==k: x[2]=n
SER=json.load(open('data/ref/race-names.json')); line=lambda k:SER.get(k,k)      # samme løb under et andet navn i en anden sæson
CAL={int(p[-9:-5]):{slug(r['name']):r for r in json.load(open(p,encoding='utf-8'))} for p in glob.glob('data/ref/calendar-*.json')}
NAT={**json.load(open('data/ref/race-countries.json')),'tour-of-turkey':'tr','volta-ciclista-a-catalunya':'es','aca-cyclevanadzor':'am'}      # løbets land fra andre sæsoner, når kalenderen ikke har flag
for y in sorted(CAL):
    for k,r in CAL[y].items():
        if r.get('nat'): NAT[line(k)]=r['nat']
for y in CAL:
    for k,r in CAL[y].items(): r['nat']=r.get('nat') or NAT.get(line(k))
TTN=int(os.environ.get('TTN','5'))
PUBLIC=[]                                  # 'Data notes' på siden: fejl i forummets egne opslag, og hvad siden gør ved dem
for y,c in CAL.items():
    for k,r in c.items(): r['nat']=alias['flags'].get(k,r['nat'])
    for k,v in alias.get('season_classes',{}).get(str(y),{}).items():
        if k in c and c[k]['cls']!=v: PUBLIC.append([f'{y}-{k}',y,None,None,'Class',f"Listed as {c[k]['cls']} in the season calendar, but scored as {v}. This site uses {v}.",3,'']); c[k]['cls']=v
KMS=json.load(open('data/ref/lengths.json')) if os.path.exists('data/ref/lengths.json') else {}      # km læst på profilbillederne
PROF={int(p[-9:-5]):json.load(open(p,encoding='utf-8')) for p in glob.glob('data/ref/profiles-*.json')}
def planned(y,sl):
    """Løbet i sæsonens kalender. Små staveforskelle ('Tour du Romandie') accepteres."""
    c=CAL.get(y,{}); m=sl if sl in c else next((k for k in c if line(k)==line(sl)),None) or next(iter(difflib.get_close_matches(sl,c,1,.8)),None); return m,c.get(m)
CLSX={int(p[-9:-5]):json.load(open(p,encoding='utf-8')) for p in glob.glob('data/ref/classes-*.json')}; DUMP={int(y):[] for y in os.environ.get('MGCS_DUMP','').split(',') if y}
MGR=alias.get('managers',{})
TF=json.load(open('data/ref/team-flags.json',encoding='utf-8'))      # hold uden flag i kilderne: sat ud fra navn, forummets holdliste for 2012 eller rytternes lande
TN=json.load(open('data/ref/team-nat.json',encoding='utf-8')) if os.path.exists('data/ref/team-nat.json') else {}      # holdets nationalitet, som manageren har bekræftet den i trådene 'Sponsor Confirmation' og 'Continuation' (forum 70), hvor kilden til flagene siger noget andet
for yy,q in REF.items():
    for k,t in q['t'].items():
        if not t.get('nat') and k in TF: t['nat']=[TF[k]]
        if (nk:=f"{slug(t['name'])}-{yy}") in TN: t['nat']=TN[nk]
        t['managers']=[MGR.get(n,n) for n in t.get('managers') or []]      # samme manager, stavet på én måde i alle sæsoner
        if t.get('managers')==['n','a']: t.update(managers=[],div=None)      # "n/a": pladsholdere for ryttere uden hold, ikke rigtige hold
TWIN=alias.get('namesakes',[])              # to forskellige ryttere med samme navn: skilles ad på sæson og hold, så de får hver sin side
def twin(n,y,team=''):
    for q in TWIN:
        if slug(n)==slug(q['name']) and q['from']<=y<=q['to'] and (str(y) not in q.get('teams',{}) or any(slug(team or '').startswith(p) for p in q['teams'][str(y)])): return q['new']
    return n
for q in TWIN:
    a,b=slug(q['name']),slug(q['new'])
    for y in REF:
        if not q['from']<=y<=q['to']: continue
        L=[x for x in json.load(open(f'data/ref/{y}.json',encoding='utf-8'))['riders'] if slug(x[1])==a]; me=next((x for x in L if x[0]==q['id']),None); you=next((x for x in L if x[0]!=q['id']),None)
        if me is None and str(y) in q.get('ref',{}): me=[q['id'],q['name'],q['ref'][str(y)],q['nat'],q['born'],None,None]
        if me: REF[y]['r'][b]=[me[0],q['new'],*me[2:]]
        if you: REF[y]['r'][a]=you
        elif REF[y]['r'].get(a,[None])[0]==q['id']: del REF[y]['r'][a]
MERGE=alias.get('same',{})                  # én side pr. rytter, også når navnet er stavet på flere måder
NM={}
for y in sorted(REF):
    for k,x in REF[y]['r'].items():
        if k not in MERGE: NM[k]=x[1]
for y in REF:
    q=REF[y]['r']
    for k in [k for k in q if k in MERGE]:
        x=list(q.pop(k)); x[1]=NM[MERGE[k]]; q.setdefault(MERGE[k],x)
INFO={}                                   # nyeste oplysninger om hver rytter
for y in sorted(REF):
    for k,x in REF[y]['r'].items(): INFO[k]=x
EXTRA=json.load(open('data/ref/rider-info.json')) if os.path.exists('data/ref/rider-info.json') else {}      # fødselsdato og land slået op for ryttere, databaserne mangler
iso=lambda k:alias.get('rider_flags',{}).get(k) or EXTRA.get(k,{}).get('nat') or (FLAG['ioc'].get(INFO[k][3]) if k in INFO else None)
riders=C.defaultdict(lambda:{'name':'','teams':{},'res':[],'pts':C.Counter(),'wc':C.Counter()})
teams=C.defaultdict(lambda:{'name':'','season':0,'riders':{},'res':[],'tot':[0,0,0],'pts':0,'wc':0,'races':{}})
def public(R,n,what,text,lv=3): PUBLIC.append([f"{R['season']}-{slug(R['name'])}",R['season'],n,R['stages'][str(n)]['tid'],what,text,lv,''])
KN={'points':'points','kom':'mountains','youth':'youth','teams':'team'}
def audit(R):
    """Samlet tid skal være forrige samlede tid + etapetid - bonus, og de samme ryttere skal stå i begge lister."""
    S=sorted((int(k),v['tables']) for k,v in R['stages'].items() if k.isdigit()); prev=None
    for n,T in S:
        if (q:=R['stages'][str(n)].get('reb')): 
            if q=='text' and not R.get('extra'): public(R,n,'From the report','The results were not exported to the forum. What the race report says about the result has been entered by hand.')
        elif 'stage' in T and all(r[3] is None for r in T['stage']['rows']):
            short=len(T['stage']['rows'])<60; public(R,n,'Times',f"The post has no times{', and only the first '+str(len(T['stage']['rows']))+' riders are listed' if short else ''}.",2)
    if R.get('oneday') or not S: return
    many=lambda L:f"{len(L)} riders" if len(L)>3 else ', '.join(sorted(L))
    for n,T in S:
        ab=lambda t:{r[1]:T[t]['lead']+r[3] for r in T[t]['rows'] if r[3] is not None} if t in T and 'lead' in T[t] else {}
        g,st=ab('gc'),ab('stage')
        if g and st:
            if prev and (L:=[r for r in g if r in prev and r in st and not -1<=prev[r]+st[r]-g[r]<=30]):
                public(R,n,'Times',f"Stage time and overall time do not add up for {many(L)}. Both are shown as posted.",4)
        prev=g or prev
AFT={'gc':'general','points':'points','kom':'mountains','youth':'youth','teams':'team'}
PTS,LACK,OWN,ASIS=1,2,3,4           # gruppen på siden Data notes: mangler med betydning for point, mangler uden, sidens egne antagelser, vist som i opslaget
OLDY={int(k[:4]) for k in json.load(open('data/ref/official-old.json',encoding='utf-8'))}      # sæsoner, hvor totalen er kopieret fra de officielle lister: huller ændrer ikke pointene
def paid(T,k='pos'):
    """Sidste placering, der giver point"""
    if not T: return 0
    if k=='pos' and any(v>0 for _,v in T['over']): return max(l for l,v in T['over'] if v>0)
    return max((i for i,v in enumerate(T[k],1) if v>0),default=0)
def holes(rows,hid=()):
    """Placeringer, der springes over i listen"""
    out=[]; off=0; was=0
    for i,r in enumerate(sorted(rows,key=lambda r:r[0]),1):
        if r[0]>was and (d:=r[0]-i-off)>0: out+=range(r[0]-d,r[0]); off+=d
        was=max(was,r[0])
    return [p for p in out if p not in hid]
def spell(L): return ', '.join(map(str,L[:4]))+(f' and {len(L)-4} more' if len(L)>4 else '')
def lost(rid,y,n,tid,sc):
    live=bool(sc) and y not in OLDY
    PUBLIC.append([rid,y,n,tid,'No result','The post has no result that can be read.' if tid else 'No post with the result of this stage has been found on the forum.',PTS if live else LACK,('Race points' if n is None else 'Stage points') if live else ''])
def gaps(R,rid,y,one,S,final,SC,cs,cd,done):
    """Hvad mangler der i løbets opslag, og betyder det noget for MG Points?"""
    if R.get('extra'): return
    live=bool(SC and cs) and y not in OLDY; wrong=R.get('wrong',{}); many=lambda L:f"{len(L)} riders" if len(L)>3 else ', '.join(sorted(L)); rows=lambda T,k:T.get(k,{}).get('rows',[])
    def add(n,tid,what,text,eff=''): PUBLIC.append([rid,y,None if one else n,tid,what,text,PTS if live and eff else LACK,eff if live else ''])
    sc=lambda part:(SC or {}).get(part,{}).get(cd if part=='day' else cs) if SC else None
    fields=[max(len(rows(q['tables'],'stage')),len(rows(q['tables'],'gc'))) for _,q in S]
    for i,(n,s) in enumerate(S):
        T=s['tables']; end=i==len(S)-1 and not final; tid=s['tid']; ttt=s['type']=='TTT'; D=paid(sc('day' if one else 'stage')); text=s.get('reb') in('text','pic'); F=max(fields[i:] or [0]); short=False
        main='ttt' if ttt and 'ttt' in T else 'stage' if 'stage' in T else 'ttt' if 'ttt' in T else None; eff='Race points' if one else 'Stage points'
        if (n,'stage') in wrong: add(n,tid,'Wrong table',wrong[n,'stage'],'' if main else eff)
        elif not main: add(n,tid,'No result','The post has no '+('result' if one else 'stage result')+', or it cannot be read.',eff)
        else:
            q=rows(T,main); N=len(q); H=[] if ttt and main=='stage' else [h for h in holes(q,T[main].get('hid',())) if h<=max(D,20)]
            if q[0][0]>1 and 1 not in T[main].get('hid',()): add(n,tid,'Incomplete result',f"The result starts at place {q[0][0]}. The places before that are missing.",eff)
            elif H: add(n,tid,'Incomplete result',f"Place{'s' if len(H)>1 else ''} {spell(H)} {'are' if len(H)>1 else 'is'} missing in the result.",eff if min(H)<=D else '')
            short=main=='stage' and (N<.9*F or one and N<60)
            if short: add(n,tid,'Incomplete result',f"{'The race report only gives' if text else 'The post only lists'} the first {N} rider{'s' if N>1 else ''}{'' if one else f' of about {F}'}.",eff if N<min(D,F if not one else 999) else '')
        if one: continue
        g,st={r[1] for r in rows(T,'gc')},{r[1] for r in rows(T,'stage')}; gs=len(g)<.9*F
        if g and st and not short and not gs:
            if L:=g-st: add(n,tid,'Missing riders',f"In the general classification but not in the stage result: {many(L)}.")
            if L:=st-g: add(n,tid,'Missing riders',f"In the stage result but not in the general classification: {many(L)}.",'Final points' if end and done and len(g)<paid(sc('gc')) else '')
        if end and done: continue
        if not text or i<len(S)-1:
            for lab,part,K in(('gc','stage',['gc']),('jersey','jersey',['points','kom']),('youth','youth',['youth']),('teams',None,['teams'])):
                L=[k for k in K if k not in T and (n,k) not in wrong and (k=='gc' and i or k=='youth' or k=='points' and any(q['type']!='TTT' for _,q in S[:i+1]) or any(k in q['tables'] for _,q in S[:i])) and (any(k in q['tables'] for _,q in S[i+1:]) or final)]
                if final and i==len(S)-1: L=[]
                if L: add(n,tid,'Missing table',f"The {' and '.join(AFT[k] for k in L)} classification{'s' if len(L)>1 else ''} after this stage {'are' if len(L)>1 else 'is'} not in the post, or cannot be read.",'Daily bonus' if part and paid(sc(part),'lead') else '')
        for k in('points','kom','youth'):
            if (n,k) in wrong: add(n,tid,'Wrong table',wrong[n,k],'Daily bonus' if paid(sc('youth' if k=='youth' else 'jersey'),'lead') else '')
    if one or not done: return
    n,s=S[-1]; q=final or s; T=q['tables']; tid=q['tid']
    for k,part in(('gc','gc'),('points','jersey'),('kom','jersey'),('youth','youth'),('teams','teams')):
        D=paid(sc(part)); t=rows(T,k)
        if (n,k) in wrong: add(n,tid,'Wrong table',wrong[n,k],'Final points' if D else '')
        elif not t:
            if k in('gc','points') or any(k in x['tables'] for _,x in S) or k in('youth','teams') and y>=2010: add(n,tid,'Missing table',f"The final {AFT[k]} classification is not in the post, or cannot be read.",'Final points' if D else '')
        elif H:=[h for h in holes(t,T[k].get('hid',())) if h<=max(D,10)]: add(n,tid,'Incomplete result',f"Place{'s' if len(H)>1 else ''} {spell(H)} {'are' if len(H)>1 else 'is'} missing in the final {AFT[k]} classification.",'Final points' if min(H)<=D else '')
        if k=='gc' and t and len(t)<.9*fields[-1]: add(n,tid,'Incomplete result',f"The final general classification only lists the first {len(t)} of about {fields[-1]} riders.",'Final points' if len(t)<min(D,fields[-1]) else '')
races=[]; notes=[]; USED=set(); CALID={}
files=[json.loads(open(p,encoding='utf-8').read().replace('&#322;','ł')) for p in sorted(glob.glob('data/results/*/*.json'))]
REB=json.load(open('data/ref/rebuilt.json',encoding='utf-8')) if os.path.exists('data/ref/rebuilt.json') else {}
def rebuild():
    """Etaper uden læsbar resultattabel: resultatet er sat ind fra rapportens egen tekst ('text') eller fra en tabel i et særligt format ('table')"""
    F={(q['season'],q['name']):q for q in files}
    for t,q in REB.items():
        d=F.get((q['season'],q['name']))
        if not d: d=F[q['season'],q['name']]={'name':q['name'],'season':q['season'],'cat':q['cat'],'oneday':q['oneday'],'stages':{}}; files.append(d)
        s=d['stages'].setdefault(str(q['stage'] or 1),{'tid':int(t),'posted':q['posted'],'type':None,'tables':{}}); T=s['tables']
        if s['tid']!=int(t): continue                                      # et andet opslag har nu resultatet
        fixed=T and zlib.crc32(json.dumps(T,ensure_ascii=False,sort_keys=True).encode())!=q.get('base',0); own=set()
        if fixed:                                                          # opslaget er rettet på forummet, siden dette blev aflæst: det rettede går forud, hvor det er mindst lige så langt
            own={k for k,x in T.items() if x['rows'] and x['rows'][0][0]==1 and len(x['rows'])>=len(q['tables'].get(k,{'rows':[]})['rows'])}
            if own&{'stage','ttt'} or q['src']!='text' and 'gc' in own and not {'stage','ttt'}&set(q['tables']): continue
        if q.get('type'): s['type']=q['type']
        for k,x in q['tables'].items():
            if k in own: continue
            x=copy.deepcopy(x)
            if q['src'] in('pic','late'): T[k]=x; continue      # aflæst af et billede eller et senere indlæg: listen er hel, som den står der
            if k in T and T[k]['rows'][0][0]>1: T[k]['rows']=[w for w in x['rows'] if w[0]<T[k]['rows'][0][0]]+T[k]['rows']      # top 10 var kun et billede
            elif k not in T: T[k]=x; s['part']=q['src']=='text' or 'stage' not in q['tables']
        if q['src'] in('pic','late'): s['part']='stage' not in T or q['src']=='pic' and bool({'stage','ttt'}&set(q['tables'])) and len(T['stage']['rows'])<40
        if q.get('back'): s['back']=q['back']
        s['reb']=q['src'] if q['src']!='pic' or s['part'] else 'late'
rebuild(); files.sort(key=lambda q:(q['season'],slug(q['name'])))
def cut(T):
    """Manglende overskrift i tråden: to lister er læst som én, og placeringerne begynder forfra midtvejs"""
    for a,b in(('stage','gc'),('points','kom')):
        if a not in T: continue
        R=T[a]['rows']; k=next((i for i in range(10,len(R)) if isinstance(R[i][0],int) and isinstance(R[i-1][0],int) and R[i][0]<=R[i-1][0]-(60 if a=='stage' else 8)),0)
        if not k: continue
        X=R[k:]; T[a]['rows']=R[:k]
        if X[0][0]==1 and b not in T: T[b]={'rows':X} if b=='kom' else {'rows':[[*X[0][:3],0],*X[1:]],'lead':X[0][3]}
for q in files:
    for x in q['stages'].values(): cut(x['tables'])
for R in files:
    if TWIN:
        for x in R['stages'].values():
            for t in x['tables'].values():
                for w in t['rows']:
                    if len(w)==4 and isinstance(w[1],str): w[1]=twin(w[1],R['season'],w[2])
            for w in x.get('otl') or []:
                if len(w)>1: w[0]=twin(w[0],R['season'],w[1])
    if q:=ST.get(str(R['season'])):
        for s in R['stages'].values():
            for r in [r for t in s['tables'].values() for r in t['rows']]+[r for r in s.get('otl') or [] if len(r)>1]:
                i=2 if len(r)==4 else 1; r[i]=q.get(slug(str(r[i])),r[i])
files+=[json.loads(open(p,encoding='utf-8').read().replace('&#322;','ł')) for p in sorted(glob.glob('data/champs/2*/*.json'))]      # mesterskaber og Tour de l'Avenir: vises, men tæller ikke med
for R in files:                           # stavefejl i opslagene rettes til rytterens rigtige navn
    for s in R['stages'].values():
        for q in [r for t in s['tables'].values() for r in t['rows'] if len(r)==4]:
            if (k:=slug(q[1])) in MERGE: q[1]=NM[MERGE[k]]
            if q[1]=='Bernhard' and q[2].startswith('Eisel '): q[1],q[2]='Bernhard Eisel',q[2][6:].title()
            if q[2]=='AGRICOLE': q[2]='Credit Agricole'
        for q in s.get('otl',[]):
            if (k:=slug(q[0])) in MERGE: q[0]=NM[MERGE[k]]
for R in files:                           # samme rytter under to navne i samme løb: den bedste placering bliver stående
    if R.get('extra'):
        for s in R['stages'].values():
            for q in s['tables'].values():
                seen=set(); q['rows']=[r for r in q['rows'] if len(r)!=4 or not((k:=slug(r[1])) in seen or seen.add(k))]
HIDE=set(alias.get('hidden_riders',[]))   # ikke rigtige ryttere: fjernes fra resultaterne, de øvriges placering står som på forummet
for R in files:
    for s in R['stages'].values():
        for t in s['tables'].values(): ok=[not(len(r)==4 and all(slug(n) in HIDE for n in r[1].split(' / '))) for r in t['rows']]; t.setdefault('hid',[]).extend(r[0] for r,v in zip(t['rows'],ok) if not v); t['rows']=[r for r,v in zip(t['rows'],ok) if v]
        if s.get('otl'): s['otl']=[r for r in s['otl'] if slug(r[0]) not in HIDE]
LANDS={**{v[1].lower():k for k,v in FLAG['flags'].items()},'usa':'us','great britain':'gb','russia':'ru','czech republic':'cz'}; EXID=set(); SNAP=None
newest=max((s['posted'] or '' for R in files for s in R['stages'].values()),default='')

def repair(R,ref):
    """Opslag fra før 2014, hvor navn og hold er delt forkert, kun efternavnet står der, eller tabellen har fået forkert overskrift."""
    N=ref['r']; start={}; TM=set(ref['t'])|{slug(x[2]) for x in N.values() if x[2]}
    for s in R['stages'].values():
        for t in s['tables'].values():
            for r in t['rows']:
                if len(r)==4 and slug(r[1]) in N and r[2] and len(r[2])>3 and re.search('[A-Za-z]{3}',r[2]): start.setdefault(slug(r[1]),r[2])
    last=C.defaultdict(set); sur=C.defaultdict(set)          # sur: efternavne blandt alle med kontrakt, når opslaget slet ingen fulde navne har
    for k,x in N.items():
        if x[2] and slug(x[2])!='free-agent':
            w=k.split('-')
            for i in range(1,len(w)): sur['-'.join(w[i:])].add(k)
    for k in start:
        w=k.split('-')
        for i in range(1,len(w)): last['-'.join(w[i:])].add(k)
    def who(a,b=''):
        """-> nøgle på rytteren eller None"""
        a=re.sub(r'^\d+ ','',a); k=slug(a)
        if k in N: return k
        for q in (f'{a} {b}',f'{b} {a}'):
            if b and slug(q) in N: return slug(q)
        w=k.split('-')
        for i in range(1,len(w)):
            if '-'.join(w[i:]) in TM and '-'.join(w[:i]) in N: return '-'.join(w[:i])
        if len(w[0])==1 and len(w)>1:
            c=[x for x in last.get('-'.join(w[1:]),()) if x[0]==w[0]]; return c[0] if len(c)==1 else None
        c=last.get(k,()) or (sur.get(k,()) if not start else ()); return next(iter(c)) if len(c)==1 else None
    for s in R['stages'].values():
        T=s['tables']
        for k in list(T):
            L=T[k]['rows']
            for r in L:
                if re.match(r'\d+ [A-Za-z]',str(r[1])): r[1]=re.sub(r'^\d+ ','',r[1])
            if len(L[0])==3:
                m=[who(r[1]) if slug(r[1]) not in TM else None for r in L]
                if sum(map(bool,m))>.5*len(L):
                    del T[k]; T.setdefault('stage' if k=='ttt' else 'youth',{**{'lead':0},'rows':[[r[0],N[q][1] if q else r[1],start.get(q) or (N[q][2] if q else '?') or '?',r[2]] for r,q in zip(L,m)]})
                elif sum(not r[1] for r in L)>.4*len(L): del T[k]
                continue
            if k in('youth','points','kom') and sum(slug(r[1]) in TM for r in L)>.5*len(L):
                del T[k]
                if k=='youth': T.setdefault('teams',{'lead':0,'rows':[[r[0],r[1],r[3]] for r in L]})
                continue
            for r in L:
                if len(r)==4 and slug(r[1]) not in N and (slug(r[2] or '') not in TM or ' ' not in r[1]) and (q:=who(r[1],r[2] or '')): r[1]=N[q][1]; r[2]=start.get(q) or N[q][2] or r[2]
TEAMNAMES={k:t['name'] for y in sorted(REF,reverse=True) for k,t in REF[y]['t'].items()}
SAME={}
def tie(T,r,rows,part='pos'):
    """Point- og bjergtrøjen: ryttere med lige mange point deler placeringernes point (regel fra 2011, forummets tråd 11494)."""
    L=[q[0] for q in rows if q[3]==r[3]] if r[3] else []      # 0 = pointtallet er ikke oplyst ('n/a'): rækkefølgen i opslaget gælder
    if len(L)<2: return P.at(T,r[0],part)
    x=sum(P.at(T,p,part) for p in L); return max(1,x//len(L)) if x else 0      # rundes ned, dog mindst 1, når der er point at dele (reglen 'Ranking Points Calculation' fra 2013)
TIED=[]; CUTT=set()
def teamtie(S,ends,tid,rid):
    """Hold med samme tid i det endelige holdklassement: summen af placeringerne for holdets tre bedste på hver etape afgør det, laveste sum først.
    Reglen er udledt af de officielle ranglister 2025-2026 (alle 14 tilfælde passer). Mangler en etape helt eller delvist, gælder rækkefølgen i opslaget.
    Viser opslaget kun de første hold, og står den sidste lige med dem i pointzonen, regnes de udeladte hold på samme tid med."""
    X=[]; GAP={}; NAMES={}
    for q in S:
        T=q['tables']; c=C.defaultdict(list)
        if 'stage' in T:
            for r in T['stage']['rows']: c[tid(r[2])].append(r[0])
            n=len(T['stage']['rows'])
        elif 'ttt' in T:
            for r in T['ttt']['rows']: c[tid(r[1])]=[r[0]]*3
            n=None
        else: return
        if q.get('part') or q.get('wl') or any(not isinstance(v,int) for L in c.values() for v in L): return
        X.append((n,{t:sorted(L)[:3] for t,L in c.items()}))
        for t,L in c.items():
            g=sorted(r[3] for r in T['stage']['rows'] if r[3] is not None and tid(r[2])==t)[:3] if 'stage' in T and q['type']!='TTT' else []
            GAP[t]=GAP.get(t,0)+sum(g) if len(g)==3 and GAP.get(t,0) is not None else None
        if 'stage' in T: NAMES.update({tid(r[2]):r[2] for r in T['stage']['rows']})
    big=max((n for n,_ in X if n),default=0)
    if any(n is not None and n<.6*big for n,_ in X) or big<60: return
    for q in ends:
        R=q['tables'].get('teams',{}).get('rows',[]); G=C.defaultdict(list)
        if R and R[-1][2] is not None and next(i for i,r in enumerate(R) if r[2]==R[-1][2])<6:
            same=[r for r in R if r[2]==R[-1][2]]; v0={GAP.get(tid(r[1])) for r in same}; inn={tid(r[1]) for r in R}
            if len(v0)==1 and None not in v0:
                for t in sorted(t for t,v in GAP.items() if v in v0 and t not in inn and all(len(c.get(t,[]))==3 for _,c in X)): R.append([len(R)+1,NAMES[t],R[-1][2]]); CUTT.add(rid)
        for i,r in enumerate(R):
            if r[2] is not None: G[r[2]].append(i)
        for I in G.values():
            if len(I)<2: continue
            v=lambda i:sum(sum(c.get(tid(R[i][1]),[])) if len(c.get(tid(R[i][1]),[]))==3 else 10**6 for _,c in X)
            N=sorted(I,key=v)
            if N!=I:
                P_=[R[i][0] for i in I]; new=[[p,*R[i][1:]] for p,i in zip(sorted(P_),N)]
                TIED.append((rid,P_[0],len(I)))
                for i,r in zip(I,new): R[i]=r
NOTEAM=re.compile(r'\?|\d+|\+.*|free agents?|s\.t\.|',re.I)
def clean(R):
    """Ret holdnavne pr. rytter, og fjern tabeller som tydeligvis hører til et andet løb."""
    y=R['season']; ref=REF.get(y,NONE); seen=C.defaultdict(C.Counter)
    filler=lambda x:isinstance(x,str) and re.fullmatch(r'(ct-|pct-|pt-|the-|my-)?z?control-?(team)?(-i+)?|division-2-team',slug(x))
    for s in R['stages'].values():            # Control Team er kun fyld i simulationen og må aldrig vises
        for t in s['tables'].values(): t.setdefault('hid',[]).extend(r[0] for r in t['rows'] if any(map(filler,r[1:3])) or not r[1]); t['rows']=[r for r in t['rows'] if not any(map(filler,r[1:3])) and r[1]]
        if s.get('otl'): s['otl']=[r for r in s['otl'] if not any(map(filler,r))]
        for k in [k for k,t in s['tables'].items() if not t['rows']]: del s['tables'][k]
    for s in R['stages'].values():            # parløb: 'A / B' er to ryttere med samme placering
        for t in s['tables'].values():
            if sum(len(r)==4 and ' / ' in r[1] for r in t['rows'])>.5*len(t['rows']): t['rows']=[[r[0],n.strip(),*r[2:]] for r in t['rows'] for n in r[1].split(' / ')]
    if y<2010:                                 # 2007-2009 blev hold skrevet med store bogstaver: brug den kendte stavemåde
        nice=lambda n:TEAMNAMES.get(slug(n),n) if isinstance(n,str) and n.isupper() else n
        for s in R['stages'].values():
            for t in s['tables'].values():
                for r in t['rows']:
                    i=2 if len(r)==4 else 1; r[i]=nice(r[i])
            for r in s.get('otl') or []:
                if len(r)>1: r[1]=nice(r[1])
    if y<2014 and ref['r']:
        only=[s for s in R['stages'].values() if s['type']=='TTT' and 'ttt' in s['tables'] and 'stage' not in s['tables']]
        repair(R,ref)
        for s in only:                         # en rytterliste uden hold blev læst som en holdliste: ikke en holdtidskørsel
            if 'stage' in s['tables'] and 'ttt' not in s['tables']: s['type']=None
        for s in R['stages'].values():
            for t in s['tables'].values():
                for r in t['rows']:
                    if len(r)==4 and NOTEAM.fullmatch(str(r[2] or '').strip()): r[2]='Unknown team'
                    if len(r)==4 and str(r[2]).startswith('zU23_'): r[2]=r[2][5:]
    for q in alias.get('surnames',{}).get(str(y),{}).items():          # opslag med kun efternavn eller forkert fornavn: afgjort ud fra resten af løbet
        x=ref['r'].get(q[1])
        for s in R['stages'].values():
            for t in s['tables'].values():
                for r in t['rows']:
                    if len(r)==4 and slug(r[1])==q[0] and x: r[1]=x[1]; r[2]=x[2]
    if ref['r']:                               # navne, der ikke findes i sæsonens database: byttet om, tastefejl eller ødelagte bogstaver
        byname={}; squad=C.defaultdict(list)
        for k,q in ref['r'].items():
            byname.setdefault('-'.join(sorted(k.split('-'))),k)
            if q[2]: squad[slug(q[2])].append(k)
        for s in R['stages'].values():
            for tb in s['tables'].values():
                for r in tb['rows']:
                    if len(r)!=4 or (k:=slug(r[1])) in ref['r']: continue
                    key=(y,k,slug(r[2] or ''))
                    if key not in SAME:
                        m=byname.get('-'.join(sorted(k.split('-')))) or next(iter(difflib.get_close_matches(k,squad.get(slug(r[2] or ''),[]),1,.72)),None) or next(iter(difflib.get_close_matches(k,ref['r'],1,.88)),None)
                        SAME[key]=ref['r'][m][1] if m else None
                    if SAME[key]: r[1]=SAME[key]
            for r in s.get('otl') or []:
                if len(r)<2 or slug(r[0]) in ref['r']: continue
                k=slug(r[0]); m=byname.get('-'.join(sorted(k.split('-')))) or next(iter(difflib.get_close_matches(k,squad.get(slug(r[1] or ''),[]),1,.72)),None) or next(iter(difflib.get_close_matches(k,ref['r'],1,.88)),None)
                if m: r[0]=ref['r'][m][1]
    first=lambda n:slug(n).split('-')[0]
    def known(n):                              # 'SEE Turtels', 'JEWA TIROL' og lignende -> holdets rigtige navn
        if not ref['t'] or slug(n) in ref['t']: return n
        core=lambda k:re.sub(r'^(the-)?team-|-(cycling-)?team$','',k); c=core(slug(n)); K={core(k):k for k in ref['t']}
        if len(c)<3 or re.search('control|national',c) or slug(n).replace('-',' ') in LANDS: return n      # 'Team 1', 'Team A' og 'The Control Team' er fyldhold, ikke rigtige hold
        m=difflib.get_close_matches(c,K,1,.86) or [k for k in K if k.startswith(c+'-') or c.startswith(k+'-')][:1] or [k for k in difflib.get_close_matches(c,K,1,.6) if k.split('-')[0]==c.split('-')[0]]
        m=[K[k] for k in m]
        if m and os.environ.get('MGCS_DEBUG') and not {w for w in slug(n).split('-') if len(w)>2 and w not in('team','cycling','pro')}&set(m[0].split('-')): print('NAVN',R['season'],n,'=>',ref['t'][m[0]]['name'])
        return ref['t'][m[0]]['name'] if m else n
    fix={}
    for s in R['stages'].values():
        for t in s['tables'].values():
            for r in t['rows']:
                j=2 if len(r)==4 else 1
                if r[j]:
                    if r[j] not in fix: fix[r[j]]=known(r[j])
                    r[j]=fix[r[j]]
    for s in R['stages'].values():
        for t in s['tables'].values():
            for r in t['rows']:
                if len(r)==4 and r[2]: seen[slug(r[1])][r[2]]+=1+5*(slug(r[2]) in ref['t'])
    for n,s in R['stages'].items():           # holdtidskørsel med volapyk-tider: udregn tiderne fra den samlede stilling
        T=s['tables']; p=R['stages'].get(str(int(n)-1),{}).get('tables',{}) if n.isdigit() else {}
        if s['type']!='TTT' or not all(k in T for k in('ttt','stage','gc')) or 'gc' not in p: continue
        was={slug(r[1]):p['gc']['lead']+r[3] for r in p['gc']['rows']}; now={slug(r[1]):T['gc']['lead']+r[3]-was[slug(r[1])] for r in T['gc']['rows'] if slug(r[1]) in was}
        bad=sum(k in now and abs(now[k]-T['stage']['lead']-r[3])>30 for r in T['stage']['rows'] for k in[slug(r[1])])
        if now and bad>.5*len(T['stage']['rows']) and len(now)>=len(T['stage']['rows']):
            low=min(now.values()); T['stage']={'lead':low,'rows':sorted(([r[0],r[1],r[2],now[slug(r[1])]-low] for r in T['stage']['rows']),key=lambda r:(r[0],r[3]))}
            notes.append(f"{R['name']} {y} etape {n}: rytternes tider i holdtidskørslen er forkerte på forummet og er udregnet fra den samlede stilling"); public(R,n,'Worked out',"The riders' times in the team time trial are garbled in the post. They are worked out from the general classification instead.")
    side=C.Counter(slug(r[2]) for s in R['stages'].values() for k in('stage','gc') for r in s['tables'].get(k,{}).get('rows',[]))
    def team(k,given):
        t=seen[k].most_common(1)[0][0] if seen[k] else given
        if ref['t'] and slug(t) not in ref['t'] and k in ref['r'] and slug(ref['r'][k][2] or '') in ref['t']: t=ref['r'][k][2]
        return ref['t'].get(slug(t),{'name':t})['name']
    base={slug(r[1]) for s in R['stages'].values() for k in('stage','gc') for r in s['tables'].get(k,{}).get('rows',[])}
    for n,s in R['stages'].items():
        T=s['tables']
        for k in('points','kom','youth'):
            if k in T and base:
                miss=[r[1] for r in T[k]['rows'] if slug(r[1]) not in base]
                if len(miss)>max(3,.25*len(T[k]['rows'])):
                    notes.append(f"{R['name']} {y} etape {n}: {k}-tabellen er udeladt, {len(miss)} af {len(T[k]['rows'])} ryttere kørte ikke løbet"); R.setdefault('wrong',{})[int(n) if n.isdigit() else n,k]=f"The {KN[k]} classification belongs to another race ({len(miss)} of {len(T[k]['rows'])} riders did not start here). It is left out."; del T[k]
        for t in T.values():
            for r in t['rows']:
                if len(r)==4: r[2]=team(slug(r[1]),r[2])
                else: r[1]=ref['t'].get(slug(r[1]),{'name':r[1]})['name']
    return R

# Etaper, hvor opslaget findes, men resultatet ikke kan læses (som regel et billede): vises med link til opslaget
MISS=C.defaultdict(dict); LOST=[]; TYPED=[]; ODD=[]
PATCH=json.load(open('data/ref/patches.json'))
TTTO={k:v for k,v in json.load(open('data/ref/ttt-order.json',encoding='utf-8')).items() if k[0]!='_'}
ordn=lambda n:f"{n}{'th' if 10<n%100<14 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
GTS={'giro-d-italia','tour-de-france','vuelta-a-espana'}
def shown(plan,k,level):
    """Kategorien på siden: Grand Tours og monumenter har deres egen, også før 2013, hvor kalenderen mangler."""
    if plan: return {'Monument':'MON'}.get(plan['cls'],plan['cls'])
    return level if level!='PT' else 'GT' if line(k) in GTS else 'MON' if line(k) in {line(m) for m in P.MONUMENTS} else level
def kms(y,ck,n,nums):
    """Etapens længde. Billede 1 er løbets første etape, også når den hedder prolog (0)."""
    return KMS.get(f'{y}/{ck}-{n+(0 in nums)}') if ck in PROF.get(y,{}) else None
def solo(s,km):
    """Kørte rytterne hver for sig? Prologer og enkeltstarter kendes på højst 15 km eller på, at (næsten) ingen har samme tid."""
    st=s['tables'].get('stage')
    if not st or s['type']=='TTT' or (st.get('lead') or 0)<120 or len(st['rows'])<10: return False
    t=[r[3] for r in st['rows'] if r[3] is not None]; big=max(C.Counter(t).values(),default=0)/max(1,len(t)); same=sum(a==b for a,b in zip(t,t[1:]))/max(1,len(t)-1)
    if km and not 12<=km/st['lead']*3600<=75: km=None                  # tiden eller længden er læst forkert
    if km and km>85: return False
    if big>.6: return False
    return bool(km and km<=15 or big<.2 and (km and km<=60 or re.search(r'chrono|(^|-)itt($|-)',s.get('race',''))) or st['lead']<1200 or st['lead']<4800 and (same<.5 or big<.2))
for t,(nm,y,st,fo,posted) in sorted(json.load(open('data/state.json')).get('missing',{}).items(),key=lambda q:int(q[0])):
    if t not in REB: MISS[(y,slug(nm))].setdefault(1 if st is None else st,{'tid':int(t),'posted':posted,'one':st is None,'name':nm,'cat':{28:'PT/PTHC',37:'HC/C1',124:'C2HC/C2'}[fo]})
for R in map(clean,files):
    X=R.get('extra')
    if X and SNAP is None: SNAP=copy.deepcopy(teams)
    audit(R); y=R['season']; ref=REF.get(y,NONE); sl=slug(R['name']); rid=f'{y}-{sl}'
    for n,s in R['stages'].items():           # etaperesultatet er en kopi af den samlede stilling
        T=s['tables']
        if n.isdigit() and int(n)>1 and 'stage' in T and 'gc' in T and T['stage']==T['gc']:
            p=R['stages'].get(str(int(n)-1),{'tables':{}})['tables'].get('gc'); was={r[1]:p['lead']+r[3] for r in p['rows']} if p else {}
            L=sorted(((T['gc']['lead']+r[3]-was[r[1]],i,r) for i,r in enumerate(T['gc']['rows']) if r[1] in was),key=lambda x:x[:2]); del T['stage']
            if len(L)>20 and L[1][0]-L[0][0]>12:       # klar vinder: etapen kan regnes ud af den samlede stilling
                T['stage']={'lead':L[0][0],'rows':[[i,r[1],r[2],d-L[0][0]] for i,(d,_,r) in enumerate(L,1)]}
                public(R,n,'Worked out','The stage result in the post is a copy of the general classification. The result shown here is worked out from the overall times before and after the stage, so gaps can be off by a few bonus seconds.')
            else: R.setdefault('wrong',{})[int(n),'stage']='The stage result in the post is a copy of the general classification. The real stage result is unknown.'
    for n,s in R['stages'].items():           # holdtidskørsel, hvor opslaget kun har en rytterliste: holdets tid er den fjerde rytters fra 2025 (ny spilmotor), før det den femtes. Pointene går til de fem først nævnte på holdet
        T=s['tables']
        if R.get('extra') and R.get('oneday'): continue
        if {'ttt','stage'}<=set(T) and T['ttt'].get('lead') and T['stage'].get('lead') and len(T['stage']['rows'])>=60 and T['stage']['lead']-T['ttt']['lead']>60: del T['ttt']      # holdlisten er en mellemtid, ikke resultatet
        if not(s['type']=='TTT' or 'ttt' in sl.split('-') and n=='1') or 'ttt' in T or 'stage' not in T: continue
        s['type']='TTT'; by={}
        for r in T['stage']['rows']: by.setdefault(r[2],[]).append(r[3])
        if len({r[0] for r in T['stage']['rows']})<=len(by): continue                  # rækkerne har allerede holdets placering
        L=sorted((sorted(g)[min(4 if y>=2025 else TTN,len(g))-1],i,t) for i,(t,g) in enumerate(by.items())); low=L[0][0]
        for u,v in TTTO.get(str(s['tid']),[]):        # samme tid, hvor holdlisten i spillet viser den anden rækkefølge
            i,j=(next((k for k,q in enumerate(L) if q[2]==w),None) for w in(u,v))
            if i is not None and j is not None and i>j and L[i][0]==L[j][0]: L.insert(j,L.pop(i)); public(R,n,'Worked out',f"{u} and {v} finished in the same time. The rider list in the post has {v} first, but the team result in the game has {u} first, and so do the official points. {u} is therefore placed {ordn(j+1)} here.")
        T['ttt']={'lead':T['stage']['lead']+low,'rows':[[i,t,g-low] for i,(g,_,t) in enumerate(L,1)]}
    S=sorted((int(k),v) for k,v in R['stages'].items() if k.isdigit()); final=R['stages'].get('final')
    if len(S)>1 and not R.get('extra') and not R.get('oneday') and S[0][0]<2 and 'gc' not in S[0][1]['tables'] and len(S[0][1]['tables'].get('stage',{'rows':[]})['rows'])>=20 and any('gc' in q['tables'] for _,q in S[1:]):      # samlet stilling efter første etape: det er etapens resultat
        T=S[0][1]['tables']; T['gc']={'lead':T['stage'].get('lead'),'rows':[[i if S[0][1]['type']=='TTT' else r[0],*r[1:]] for i,r in enumerate(T['stage']['rows'],1)]}; public(R,S[0][0],'Worked out','The post has no general classification after the first stage, so the stage result is used. Bonus seconds are not included.')
    if len(S)>1 and not R.get('extra') and not R.get('oneday') and S[0][0]<2 and (j:=next((j for j,(_,q) in enumerate(S) if q['type']!='TTT'),None)) is not None and not any('points' in q['tables'] for _,q in S[:j+1]) and any('points' in q['tables'] for _,q in S[j+1:]):      # pointstillingen efter første linjeetape eller enkeltstart: de fleste point ligger på målstregen, så etapens top 3 bruges
        T=S[j][1]['tables']; top=T.get('stage',{'rows':[]})['rows'][:3]
        if len(top)==3 and [r[0] for r in top]==[1,2,3]: T['points']={'rows':[[r[0],r[1],r[2],None] for r in top]}; public(R,S[j][0],'Worked out','The post has no points classification after this stage, so the first three of the stage are used as the first three in the points classification.')
    if not S and not final: continue
    last=S[-1][1] if S else final
    ck,plan=(sl,None) if X else planned(y,sl); USED.add((y,ck))
    if X: EXID.add(rid)
    want=plan['stages'] if plan else cfg['stages'].get(sl); one=R.get('oneday',False)
    quiet=(D.date.fromisoformat(newest)-D.date.fromisoformat(last['posted'])).days
    done=bool(one or final or (S[-1][0]>=want if want else quiet>7))
    # Alle datoer på siden følger kalenderen: løbets startdag + etapenummer. 'posted' er dagen, resultatet kom på forummet.
    d0=D.date(y,*plan['date']) if plan and plan.get('date') else None
    def on(i,s): return str(d0+D.timedelta(days=i)) if d0 else s['posted']
    when={id(s):on(i,s) for i,(n,s) in enumerate(S)}
    if final: when[id(final)]=when[id(S[-1][1])] if S else on(0,final)
    ri,ti={},{}; tid=lambda t:f'{slug(t)}-{y}'
    def tx(t):
        k=tid(t); q=teams[k]; g=ref['t'].get(slug(t),{}); q['name']=t; q['season']=y
        q.update(div=g.get('div'),managers=g.get('managers',[]),since=g.get('since'),nat=(g.get('nat') or [None])[0]); return ti.setdefault(k,len(ti))
    def rx(n,t):
        n=NM[MERGE[slug(n)]] if slug(n) in MERGE else n; k=slug(n); T=tx(t); riders[k]['name']=INFO[k][1] if k in INFO else n; riders[k]['teams'][str(y)]=[t,tid(t)] if not X else riders[k]['teams'].get(str(y),[t,tid(t)])
        return ri.setdefault(k,len(ri)),T
    # Kategorien kommer altid fra sæsonens kalender. Står løbet der ikke, gættes der ikke: forummets kategori vises, og der gives ingen point.
    allt={tid(r[2]):ref['t'].get(slug(r[2]),{}).get('div') for _,s in S for k in('stage','gc') for r in s['tables'].get(k,{}).get('rows',[])}
    level=R.get('class') or R['cat']
    if y<2014 and level=='PT/PTHC': level='PT'                     # ProTour HC fandtes ikke endnu
    if plan: level={'GT':'PT','Monument':'PT','PCT GTM':'HC','CT GTM':'C2'}.get(plan['cls'],plan['cls'])     # kalenderen er facit
    elif CAL.get(y) and not X: notes.append(f"{R['name']} {y} findes ikke i kalenderen; kategori {level} er forummets"); PUBLIC.append([rid,y,None,None,'Class','The race is not in the season calendar. The forum category is shown and no MG Points are given.',3,''])
    if y in CLSX and not X: level=CLSX[y].get(sl,level)            # kategorier uden kalender: udledt af de officielle slutranglister
    if os.environ.get('MGCS_CLASS') and y in DUMP and not X and level!='PT': level=os.environ['MGCS_CLASS']
    cat=shown(plan,ck or sl,level)
    guest=({'PT':('PCT','CT','DEV'),'PTHC':('CT','DEV')} if P.scale(y) else {}).get(level,())
    wild=[t for t,d in allt.items() if d in guest]
    nums=[n for n,_ in S]; KM={n:v for n in range(max(nums,default=0)+1) if (v:=kms(y,ck,n,nums)) and (n or 0 in nums)}
    for n,s in S:                              # læselængden skal passe med vindertiden, ellers er billedet eller tiden forkert
        ld=next((s['tables'][k].get('lead') for k in('stage','ttt') if k in s['tables']),0) or 0
        if n in KM and ld>120 and not 15<=KM[n]/ld*3600<=70: ODD.append([rid,n,KM.pop(n),ld])
    for n,s in S:
        if s['type']!='TTT' and not(X and one):
            s['race']=sl if one else ''
            t='ITT' if solo(s,KM.get(n)) else None
            if t!=s['type']: TYPED.append([y,R['name'],n,s['type'],t,KM.get(n),s['tables'].get('stage',{}).get('lead')])
            s['type']=t
    SC=None if X else P.scale(y); cs,cd,ct=P.columns(sl,level); nopay={t for t,d in allt.items() if d is None}
    if SC and y>=2026 and not one and any(q['type'] not in('ITT','TTT') for _,q in S):      # fra 2026: færre end 6 ryttere til start i et etapeløb giver ingen point (gælder ikke løb med kun TT/TTT)
        few=C.defaultdict(set); nm={}
        for _,q in S:
            for z in('stage','gc'):
                for r in q['tables'].get(z,{}).get('rows',[]):
                    if len(r)==4 and r[2]: few[tid(r[2])].add(slug(r[1])); nm[tid(r[2])]=r[2]
        if max((len(q['tables'].get('stage',{}).get('rows',[])) for _,q in S),default=0)>=100:
            for t,z in few.items():
                if len(z)<6 and t in allt and t not in nopay: nopay.add(t); PUBLIC.append([rid,y,None,S[0][1]['tid'],'Too few riders',f'{nm[t]} started with {len(z)} riders. From 2026 a team needs at least 6 riders at the start of a stage race to get MG Points, so the team and its riders get none here.',3,''])
    gaps(R,rid,y,one,S,final,SC,cs,cd,done)
    def entry(k,t): return teams[t]['races'].setdefault(rid,{}).setdefault(k,[None,0,0,0,0,0,0])
    def give(k,t,parts):
        v=sum(parts.values())
        if y in DUMP: DUMP[y].append([rid,k,allt.get(t),v,list(parts.items())])
        if not v or t in nopay: return 0
        e=entry(k,t)
        for c,x in parts.items(): e[c]+=x
        if t in wild: riders[k]['wc'][str(y)]+=v; teams[t]['wc']+=v
        else: riders[k]['pts'][str(y)]+=v; teams[t]['pts']+=v
        return v
    T_=lambda s:s['tables']
    if SC and done and not one: teamtie([q for _,q in S],[q for q in (final,last) if q],tid,rid)
    here=[]; stages=[]                     # here: ryttere til start pr. etape
    for n,s in S:
        T=s['tables']; src=T.get('stage') or T.get('gc') or {'rows':[]}
        here.append({slug(r[1]):(r[1],r[2]) for r in src['rows'] if len(r)==4})
    for i,(n,s) in enumerate(S):              # kun de første er kendt: resten af feltet kørte også etapen
        if not s.get('part'): continue
        a=next((here[j] for j in range(i-1,-1,-1) if not S[j][1].get('part')),None); b=next((here[j] for j in range(i+1,len(S)) if not S[j][1].get('part')),None)
        crew={k:v for k,v in (b if b is not None else a or {}).items() if a is None or b is None or k in a}
        if s['type']=='TTT' and 'stage' not in T_(s):
            ord_=[slug(r[1]) for r in T_(s).get('gc',{}).get('rows',[])]; m={k:here[i].get(k) or crew[k] for k in dict.fromkeys(ord_+list(crew)) if k in here[i] or k in crew}; s['crew']=[[None,*v,None] for v in m.values()]
        here[i]={**crew,**{slug(r[1]):(r[1],r[2]) for r in T_(s).get('gc',{}).get('rows',[])},**here[i]}
    # Udgået: kun når det kan ses. Mange gamle opslag viser kun top 15-50, og så siger det intet, at en rytter mangler på listen.
    alive=[{**h,**{slug(r[1]):(r[1],r[2]) for r in s['tables'].get('gc',{}).get('rows',[])}} for h,(n,s) in zip(here,S)]; size=[0 if s.get('part') else len(h) for h,(n,s) in zip(alive,S)]; full=[]; was=0
    for i,(n,s) in enumerate(S):
        c=size[i]; a,g=(len(s['tables'].get(k,{}).get('rows',[])) for k in('stage','gc')); ok=c>0 and c>=max(size[i:],default=0)
        if ok and (c%5==0 and c<=100 or c<60): ok=bool(was) and (c>=.85*was or c%5 and a==g)      # rundt tal eller kort liste: et uddrag, medmindre feltet i forvejen var så lille
        if ok and was and c<.6*was: ok=a==g and c%5>0                    # et stort fald i feltet skal ses i begge lister
        if any(q.get('back') for _,q in S[:i+1]): ok=False               # arrangøren tog de faldne ryttere med igen
        full.append(ok); was=c if ok else was
    lastseen={k:i for i,h in enumerate(alive) for k in h}; quit_={k:q for k,j in lastseen.items() if (q:=next((i for i in range(j+1,len(S)) if full[i]),None)) is not None}
    for i,(n,s) in enumerate(S+([('final',final)] if final else [])):
        T=s['tables']; tb={}
        for k,t in T.items():
            rows=[]
            for r in t['rows']:
                if len(r)==4: a,b=rx(r[1],r[2]); rows.append([r[0],a,b,r[3]])
                else: rows.append([r[0],tx(r[1]),r[2]])
            tb[k]={'rows':rows,**({'lead':t['lead']} if 'lead' in t else {})}
        out=[k for k,j in quit_.items() if j==i] if i<len(here) and i else []
        st={'n':n,'tid':s['tid'],'date':when[id(s)],'posted':s['posted'],'type':s['type'],'t':tb}
        if s.get('reb') in('text','pic'):
            a=max((r[0] for r in (T.get('stage') or T.get('ttt') or {'rows':[[0]]})['rows']),default=0); st['part']=1
            if a: st['note']='The results were not exported to the forum. '+('The team times' if s['type']=='TTT' else f'The result shown')+' below '+('are' if s['type']=='TTT' else 'is')+' taken from '+('a picture in' if s['reb']=='pic' else 'the text of')+' the race report.'
        elif s.get('crew') and SC: st['note']='The post only has the team result. MG Points go to the five best placed riders of each team in the general classification.'
        if s.get('back'): st['note']=s['back']
        if s.get('wl'): st['note']='Only the winner is known. The name is from a season win list, as the result has not been found on the forum.'
        if (nt:=PATCH.get(str(s['tid']),{}).get('note')) and len(s['tables'].get('stage',{'rows':[]})['rows'])==len(PATCH[str(s['tid'])]['top']): st['note']=nt; PUBLIC.append([rid,y,None if one else n,s['tid'],'Corrected table',nt,3,''])
        for z in('nations','shared'):
            if z in s: st[z]=[[*r[:3],FLAG['ioc'].get(r[1]) or LANDS.get(r[1].lower())] for r in s[z]] if z=='nations' else s[z]
        if out: st['dnf']=[list(rx(*alive[lastseen[k]][k])) for k in out]
        if one:                             # endagsløb: uden for tidsgrænsen
            for nm,tn in s.get('otl',[]):
                tn=ref['t'].get(slug(tn),{'name':tn})['name']; st.setdefault('dnf',[]).append(list(rx(nm,tn))); riders[slug(nm)]['res'].append([rid,'day',when[id(s)],'DNF',None,None,tid(tn),s['type']])
        stages.append(st)
        if n=='final': continue
        wear=C.defaultdict(lambda:[0,0]); pay=C.defaultdict(C.Counter)                    # point på denne etape: (rytter, hold) -> point
        if SC and cs:
            order=[(slug(r[1]),tid(r[2])) for r in (T.get('stage') or ({'rows':s['crew']} if s.get('crew') else None) or T.get('gc') or {'rows':[]})['rows']]; src=(T.get('stage') or {'rows':[]})['rows']; own={}
            if s['type']=='TTT':
                tpos={}
                for r in (T['ttt']['rows'] if 'ttt' in T else [[r[0],r[2]] for r in src]): tpos.setdefault(tid(r[1]),r[0])
                own=P.ttt(SC['ttt'][ct if one else cs],order,tpos); of=dict(order)
                for r,q in zip(T.get('ttt',{'rows':[]})['rows'],tb.get('ttt',{'rows':[]})['rows']):
                    L=[v for k,v in own.items() if of[k]==tid(r[1])]
                    if L and tid(r[1]) not in nopay: q+=[L[0],len(L)]
            else: own={slug(r[1]):P.at(SC['day'][cd] if one else SC['stage'][cs],r[0]) for r in src}
            for r in tb.get('stage',{'rows':[]})['rows']:
                k=list(ri)[r[1]]; t=list(ti)[r[2]]
                if own.get(k) and t not in nopay: r.append(own[k])
            for k,t in order:
                if own.get(k): pay[k][1 if one else 2]+=own[k]
            if not one and not(done and i==len(S)-1):
                for kind,T2 in(('gc',SC['stage'][cs]),('points',SC['jersey'][cs]),('kom',SC['jersey'][cs]),('youth',SC['youth'][cs])):
                    for j,r in enumerate(T.get(kind,{}).get('rows',[])[:5]):
                        if v:=(tie(T2,r,T[kind]['rows'],'lead') if kind in('points','kom') else P.at(T2,r[0],'lead')):
                            pay[slug(r[1])][3]+=v; wear[slug(r[1])][kind in('points','kom')]+=v      # trøjedage: [GC og ungdom, point og bjerg]
                            if tid(r[2]) not in nopay: tb[kind]['rows'][j].append(v)      # MG Points vises på fanen
        num='day' if one else n; ttt=s['type']=='TTT' and not(X and one); gc={slug(r[1]):r[0] for r in T.get('gc',{}).get('rows',[])}
        tp={}                              # holdtidskørsel: holdets placering gælder alle dets ryttere
        if ttt:
            for r in (T['ttt']['rows'] if 'ttt' in T else [[r[0],r[2],r[3]] for r in T.get('stage',{'rows':[]})['rows']]): tp.setdefault(tid(r[1]),(r[0],r[2]))
            for t,(p,g) in tp.items():
                q=teams[t]; q['tot'][0]+=p==1; q['tot'][1]+=p<=3; q['tot'][2]+=p<=10
                if p<=10: q['res'].append([rid,num,when[id(s)],p,None,None])
        for r in (T.get('stage') or ({'rows':s['crew']} if s.get('crew') else None) or (T.get('gc') if ttt else None) or {'rows':[]})['rows']:
            k=slug(r[1]); t=tid(r[2]); p,g=(tp.get(t,(None,None)) if ttt else (r[0],r[3]))
            if p is None: continue
            riders[k]['res'].append([rid,num,when[id(s)],p,gc.get(k),g,t,s['type'],give(k,t,pay.pop(k,{}))]+([wear[k]] if k in wear and t not in nopay else []))
            e=entry(k,t); e[0]=p if one else gc.get(k,e[0])
            q=teams[t]['riders'].setdefault(k,[riders[k]['name'],0,0,0,0]); q[1]+=2 if one else 1
            if ttt: continue
            for a,b in((p==1,0),(p<=3,1),(p<=10,2)): q[2+b]+=a; teams[t]['tot'][b]+=a
            if p<=10: teams[t]['res'].append([rid,num,when[id(s)],p,k,riders[k]['name']])
    for k,q in quit_.items():              # udgået: DNF på alle resterende etaper og i det samlede
        t=tid(alive[lastseen[k]][k][1]); entry(k,t)[0]='DNF'
        for i in range(q,len(S)): riders[k]['res'].append([rid,S[i][0],when[id(S[i][1])],'DNF',None,None,t,S[i][1]['type']])
        if done: riders[k]['res'].append([rid,'gc',when[id(last)],'DNF',None,None,t,None])
    fin=(final or last)['tables']
    if last.get('part') and not final and 'gc' not in fin:                  # sidste etape er kun kendt fra rapportens tekst: seneste kendte stilling
        fin={**next((q['tables'] for _,q in reversed(S[:-1]) if 'gc' in q['tables']),{}),**fin}
    if done and not one:
        for kind in('gc','points','kom','youth'):
            for r in fin.get(kind,{}).get('rows',[]):
                k=slug(r[1]); t=tid(r[2])
                if kind!='gc' and r[0]>10 or k in quit_: continue
                v=tie(SC['jersey'][cs],r,fin[kind]['rows']) if SC and cs and kind in('points','kom') else P.at(SC['gc' if kind=='gc' else 'youth' if kind=='youth' else 'jersey'][cs],r[0]) if SC and cs else 0
                riders[k]['res'].append([rid,kind,when[id(last)],r[0],None,r[3],t,None,give(k,t,{{'gc':1,'points':4,'kom':4,'youth':5}[kind]:v})])
                if v and t not in nopay and kind in stages[-1]['t']: next(q for q in stages[-1]['t'][kind]['rows'] if list(ri)[q[1]]==k).append(v)
                if kind=='gc':
                    q=teams[t]['riders'].setdefault(k,[riders[k]['name'],0,0,0,0])
                    for a,b in((r[0]==1,0),(r[0]<=3,1),(r[0]<=10,2)): q[2+b]+=a; teams[t]['tot'][b]+=a
                if r[0]<=(10 if kind=='gc' else 3): teams[t]['res'].append([rid,kind,when[id(last)],r[0],k,riders[k]['name']])
        if SC and cs and 'teams' in fin:   # holdkonkurrencen: point til holdets fem bedste i den samlede stilling
            tpos={tid(r[1]):r[0] for r in fin['teams']['rows']}
            order=[(slug(r[1]),tid(r[2])) for r in fin.get('gc',{}).get('rows',[])]; tm=dict(order)
            got=P.ttt(SC['teams'][cs],order,tpos)
            for r,q in zip(fin['teams']['rows'],stages[-1]['t'].get('teams',{'rows':[]})['rows']):
                L=[v for k,v in got.items() if tm[k]==tid(r[1])]
                if L and tid(r[1]) not in nopay: q+=[L[0],len(L)]
            for k,v in got.items(): riders[k]['res'].append([rid,'teams',when[id(last)],tpos[tm[k]],None,None,tm[k],None,give(k,tm[k],{6:v})])
    def who(r): return [slug(r[1]),riders[slug(r[1])]['name'],r[2],iso(slug(r[1]))]
    def head(k): return who(fin[k]['rows'][0]) if fin.get(k,{}).get('rows') and fin[k]['rows'][0][0]<2 else None      # listen kan begynde ved nr. 11, når top 10 kun var et billede
    def win(s):
        T=s['tables']
        if s.get('nations'): t=s['nations'][0][1]; return [None,None,t,FLAG['ioc'].get(t) or LANDS.get(t.lower())]
        if s['type']=='TTT' and {'ttt','stage'}&set(T):
            t=T['ttt']['rows'][0][1] if 'ttt' in T else T['stage']['rows'][0][2]; return [None,None,t,teams[tid(t)].get('nat')]
        return who(T['stage']['rows'][0]) if 'stage' in T and T['stage']['rows'][0][0]<2 else [None]*4
    log=[[n,when[id(s)],*win(s),s['type'],s['posted'],s['tid']] for n,s in S]
    for n,s in S:                             # etaper, der er på siden, men uden (helt) resultat
        T=s['tables']; f='stage' if 'stage' in T else 'ttt' if 'ttt' in T else None
        if not X and (not f or T[f]['rows'][0][0]>1): LOST.append([y,R['name'],None if one else n,s['tid'],'none' if not f else T[f]['rows'][0][0],'gc' in T])
    if not one:
        nums=[n for n,_ in S]; ms={n:m for n,m in MISS.pop((y,sl),{}).items() if n not in nums and not m['one']}; top=max(nums+list(ms),default=0)
        for n in range(1,top):
            if n not in nums and n not in ms and not(n==1 and 0 in nums): ms[n]={'tid':None,'posted':None}
        for n,m in sorted(ms.items()):
            i=sum(e[0]!='final' and e[0]<n for e in log); dt=str(d0+D.timedelta(days=n-1)) if d0 else m['posted']
            log.insert(i,[n,dt,None,None,None,None,None,m['posted'],m['tid'] or (log[i-1][-1] if i else 0)]); stages.insert(i,{'n':n,'tid':m['tid'],'date':dt,'posted':m['posted'],'type':None,'t':{},'miss':1}); LOST.append([y,R['name'],n,m['tid'],'none',False]); lost(rid,y,n,m['tid'],SC and cs)
    CALID[(y,ck)]=rid
    races.append({'id':rid,'key':ck or sl,'line':line(ck or sl),'name':R['name'],'season':y,'cat':cat,'nat':R.get('nat') if X else plan['nat'] if plan else NAT.get(line(sl)),**({'extra':1} if X else {}),'cal':plan and plan.get('date'),'prof':[ck,PROF[y][ck]['n']] if ck in PROF.get(y,{}) else None,'oneday':one,'done':done,'of':want,'from':when[id(S[0][1] if S else final)],'to':when[id(last)],'posted':last['posted'],
      'gc':log[0][2:6] if one else head('gc'),'points':head('points'),'kom':head('kom'),'youth':head('youth'),'teams':(lambda t:[t,teams[tid(t)].get('nat')])(fin['teams']['rows'][0][1]) if 'teams' in fin else None,'km':KM or None,'wild':wild,'scale':((ct if S and S[0][1]['type']=='TTT' else cd) if one else cs) if SC else None,'log':log})
    dump(f'races/{rid}.json',{**races[-1],'riders':[[k,riders[k]['name'],iso(k)] for k in ri],'teamlist':[[k,teams[k]['name'],teams[k].get('nat'),k in wild] for k in ti],'stages':stages})

if SNAP is not None: teams.clear(); teams.update(SNAP)
for (y,sl),L in MISS.items():                 # løb, hvor intet kunne læses: med på siden, så opslaget kan findes
    rid=f'{y}-{sl}'
    if any(r['id']==rid for r in races): continue
    a=next(iter(L.values())); one=len(L)==1 and a['one']; ck,plan=planned(y,sl); level=plan['cls'] if plan else 'PT' if y<2014 and a['cat']=='PT/PTHC' else a['cat']; level={'GT':'PT','Monument':'PT','PCT GTM':'HC','CT GTM':'C2'}.get(level,level)
    d0=D.date(y,*plan['date']) if plan and plan.get('date') else None; log=[]; stages=[]
    for n,m in sorted(L.items()):
        dt=str(d0+D.timedelta(days=n-1)) if d0 else m['posted']; log.append([n,dt,None,None,None,None,None,m['posted'],m['tid']]); stages.append({'n':n,'tid':m['tid'],'date':dt,'posted':m['posted'],'type':None,'t':{},'miss':1}); LOST.append([y,a['name'],None if one else n,m['tid'],'none',False]); lost(rid,y,None if one else n,m['tid'],P.scale(y) and plan)
    USED.add((y,ck)); CALID[(y,ck)]=rid
    races.append({'id':rid,'key':ck or sl,'line':line(ck or sl),'name':a['name'],'season':y,'cat':shown(plan,ck or sl,level),'nat':plan['nat'] if plan else NAT.get(line(sl)),'cal':plan and plan.get('date'),'prof':[ck,PROF[y][ck]['n']] if ck in PROF.get(y,{}) else None,'oneday':one,'done':True,'of':None,'from':log[0][1],'to':log[-1][1],'posted':log[-1][-2],'gc':None,'points':None,'kom':None,'youth':None,'teams':None,'wild':[],'scale':None,'miss':1,'log':log})
    dump(f'races/{rid}.json',{**races[-1],'riders':[],'teamlist':[],'stages':stages})
dump('missing.json',LOST)
nb=150; nt=150;                              # faste tal: ellers flytter ryttere og hold fil, når der kommer nye til
hsh=lambda k,n:zlib.crc32(k.encode())%n
# Rytternes evner i hver sæsons database (18 tal, se stats() i sources.py) og hvert holds trup, også ryttere uden løbsdage.
STAT={int(p[-9:-5]):json.load(open(p,encoding='utf-8')) for p in glob.glob('data/ref/stats-*.json')}
for q in STAT.values():
    for k in [k for k in q if k in MERGE]: q.setdefault(MERGE[k],q.pop(k))
SQ=C.defaultdict(dict); NOSQ=C.Counter()
for y,f in REF.items():
    if y not in STAT: continue
    ids={k for k,t in teams.items() if t['season']==y}
    G=C.defaultdict(dict)
    for k,x in f['r'].items():
        if x[2] and slug(x[2])!='free-agent': G[slug(x[2])][k]=x[1]
    own={g:next((i for i in(f"{slug(f['t'][g]['name']) if g in f['t'] else g}-{y}",f'{g}-{y}') if i in ids),None) for g in G}
    for g,L in sorted(G.items(),key=lambda q:-len(q[1])):      # skrevet anderledes i databasen: holdet findes på rytterne
        if not own[g]:
            n,i=max([(len(set(teams[i]['riders'])&set(L)),i) for i in ids if i not in own.values()],default=(0,None))
            like=next(iter(difflib.get_close_matches(f'{g}-{y}',[q for q in ids if q not in own.values()],1,.86)),None)
            if n>=3 and n>=.6*min(len(L),len(teams[i]['riders'])): own[g]=i
            elif like: own[g]=i=like
            else: NOSQ[(y,g)]+=len(L); continue
            if os.environ.get('MGCS_DEBUG'): print(y,g,'=',i,n)
        SQ[own[g]].update(L)
if os.environ.get('MGCS_DEBUG'): print('trup uden hold',len(NOSQ),NOSQ.most_common(25))
# Træning (se scripts/training.py): [sæson, rytter, navn, land, evne (nr. i STAT), før, efter, pris, hold, hold-id, 1 = rytteren har en side]
SNO={n:i for i,n in enumerate(['Flat','Mountain','MidMountain','Hill','TT','Stamina','Resistance','Recovery','Cobbles','Sprint','Acceleration','Fighter','Downhill','Prologue'])}; TRAIN=[]; TRR=C.defaultdict(list); TRT=C.defaultdict(list)
for p in sorted(glob.glob('data/ref/training-*.json'),reverse=True):
    y=int(p[-9:-5])
    for k,n,tm,st,a,b,c in json.load(open(p,encoding='utf-8')):
        k=MERGE.get(k,k); t=riders[k]['teams'].get(str(y)) if k in riders else None
        i=t[1] if t else next((i for i,q in SQ.items() if k in q and teams[i]['season']==y),None)
        x=[y,k,riders[k]['name'] if k in riders else n,iso(k),SNO[st],a,b,c,teams[i]['name'] if i in teams else tm,i if i in teams else None,int(k in riders)]
        TRAIN.append(x); TRR[k].append(x); TRT[x[9]].append(x)
import training as TRN; dump('training.json',{'t':{**TRN.THREADS,**(json.load(open('data/ref/training-threads.json')) if os.path.exists('data/ref/training-threads.json') else {})},'d':TRAIN}); print('træning:',len(TRAIN),'uden side',sum(not x[10] for x in TRAIN),'uden hold',[x[:3]+[x[8]] for x in TRAIN if not x[9]][:8])
RB=C.defaultdict(dict); TB=C.defaultdict(dict); order={r['id']:(r['season'],r.get('extra',0),r['from'] or '',(r['log'][-1][-1] or 0) if r['log'] else 0) for r in races}      # kalenderorden
for k,r in riders.items():
    r['res']=list({(x[0],x[1]):x for x in reversed(r['res'])}.values())[::-1]     # to ryttere med samme navn i samme løb: kun én løbsdag
    r['res'].sort(key=lambda x:(order[x[0]],isinstance(x[1],str),x[1] if isinstance(x[1],int) else 0),reverse=True)
    if k in INFO: x=INFO[k]; r.update(nat=iso(k),born=x[4],height=x[5],weight=x[6])
    if k in alias.get('born',{}): r['born']=alias['born'][k]
    if k in EXTRA:
        r['nat']=iso(k); r['born']=r.get('born') or EXTRA[k].get('born'); r['name']=EXTRA[k].get('name',r['name'])
    r['st']={y:STAT[y][k] for y in sorted(STAT,reverse=True) if k in STAT[y]}
    if k in TRR: r['tr']=[[x[0],*x[4:10]] for x in TRR[k]]
    RB[hsh(k,nb)][k]=r
# Officielle ranglister: links for alle sæsoner, og selve listerne for dem, der ikke kan beregnes
OF={'src':{k:v for k,v in json.load(open('data/ref/official.json',encoding='utf-8')).items()},'old':{}}; MISS=C.Counter()
FILL={'team','pro','cycling','procycling','the','and','racing','project','club','bank','group','sport','sports','continental','presented','professional','development','air','airlines','procyclingteam','p','b','pb','acc','by','of','for','com'}
words=lambda n:{w for w in slug(n).split('-') if len(w)>2 and w not in FILL}
OLDK=json.load(open('data/ref/official-old.json',encoding='utf-8')); FIN=json.load(open('data/ref/official-final.json',encoding='utf-8')) if os.path.exists('data/ref/official-final.json') else {}
shutil.rmtree('site/data/final',ignore_errors=True); FT={}; OF['fin']=sorted(FIN)
def ours(o,y=None): return o['pts'] if y is None else o['pts'].get(str(y),0)
for k,q in {**FIN,**OLDK}.items():
    for w in q['r']: w[1]=twin(w[1],int(k[:4]),w[2])
    y=int(k[:4]); TY={i:t for i,t in teams.items() if t['season']==y}; RY={i:r for i,r in riders.items() if str(y) in r['teams']}
    def ot(n):
        i=f'{slug(n)}-{y}'
        if i not in TY: i=next(iter(difflib.get_close_matches(i,TY,1,.88)),None) or next((z for z in TY if z.startswith(slug(n)+'-') and TY[z].get('div')),None)
        return i
    def rd(n,t=None):
        s=slug(n); s=MERGE.get(s,s)
        if s in RY or s in riders: return s
        if t:                                  # de ældste lister har kun efternavnet: find rytteren på holdet
            h=[i for i in RY if f'-{s}-' in f'-{i}-']; g=[i for i in h if slug(RY[i]['teams'][str(y)][0])==slug(t) or RY[i]['teams'][str(y)][1]==ot(t)]
            if len(g)==1 or len(h)==1: return (g or h)[0]
            g=[i for i in RY if RY[i]['teams'][str(y)][1]==ot(t)]; m=[i for i in g if any(difflib.SequenceMatcher(None,s,'-'.join(i.split('-')[-c:])).ratio()>.84 for c in(1,2,3))]
            if len(m)==1: return m[0]
        return next((m for m in difflib.get_close_matches(s,RY,1,.9)),None)
    A=[[p,ot(n),n,(teams[ot(n)].get('nat') if ot(n) else None) or (TF.get(slug(n))),v] for p,n,v in q['t']]; B=[]
    for p,n,t,v in q['r']:
        if slug(n) in HIDE: continue
        i=rd(n,t); MISS[k]+=not i; B.append([p,i,riders[i]['name'] if i else n,iso(i) if i else None,ot(t),t,v])
    if k in FIN:                            # 2013 og frem: kun til visning ved siden af sidens egne tal. Afvigelsen er officielle point minus sidens
        dv=k[5:]; have={x[1] for x in A if x[1]}
        for x in A:
            if not x[1]:
                w=words(x[2]); c=[i for i,t in TY.items() if t.get('div')==dv and i not in have and w&words(t['name'])]
                if len(c)==1: x[1]=c[0]; x[3]=TY[c[0]].get('nat') or x[3]; have.add(c[0])
        own=lambda i:i in TY and TY[i].get('div')==dv
        for x in A: x.append(round(ours(TY[x[1]])) if own(x[1]) else None)
        for x in B:
            z=x[1] and riders[x[1]]['teams'][str(y)][1] if x[1] and str(y) in riders[x[1]]['teams'] else None
            if not own(x[4]) and own(z): x[4]=z
            x.append(round(ours(riders[x[1]],y)) if own(z) else 0 if x[1] is None else None)
        dump(f'final/{k}.json',{'t':A,'r':B,'src':q['src']})
        FT[k]=(sum(x[-1] is None for x in A),[x[2] for x in A if x[-1] is None],sum(x[-1] is None for x in B),MISS[k],[(x[2],x[5],x[6]) for x in B if not x[1] and x[6]>0][:4],sum(1 for x in A if x[-1] is not None and x[-1]!=x[4]),sum(1 for x in B if x[-1] is not None and x[-1]!=x[6]),len(B)); continue
    if P.scale(y):
        for x in A: x.append(round(TY[x[1]]['pts']) if x[1] in TY and TY[x[1]].get('div')==k[5:] else None)
        for x in B: x.append(round(riders[x[1]]['pts'].get(str(y),0)) if x[1] and str(y) in riders[x[1]]['teams'] and (TY.get(riders[x[1]]['teams'][str(y)][1]) or {}).get('div')==k[5:] else None)
    OF['old'][k]={'t':A,'r':B,'src':q['src']}; print('officiel',k,len(A),'hold, uden side',[a[2] for a in A if not a[1]],len(B),'ryttere, uden side',MISS[k],[b[2] for b in B if not b[1]][:8])
# Pointene regnes med i alle totaler. Kun hold og ryttere i listens egen division: point som wildcard i en anden division tæller ikke
for y in {int(k[:4]) for k in OF['old']}:                     # skala og officiel liste for samme sæson: løbene viser beregnede point, sæsonens total er den officielle
    if P.scale(y):
        for t in teams.values():
            if t['season']==y: t['pts']=t['wc']=0
        for q in riders.values():
            if str(y) in q['teams']: q['pts'][str(y)]=q['wc'][str(y)]=0
OFY=C.Counter(); div=lambda t:teams[t].get('div') if t in teams else None
for k,q in OF['old'].items():
    y,dv=int(k[:4]),k[5:]
    for p,t,n,c,v,*_ in q['t']:
        if t: teams[t]['pts' if div(t)==dv else 'wc']+=v
    for p,i,n,c,t,tn,v,*_ in q['r']:
        if not i: continue
        if str(y) not in riders[i]['teams']: OFY['uden løbsdage']+=1; continue
        own=(div(t) or div(riders[i]['teams'][str(y)][1]) or dv)==dv
        riders[i]['pts' if own else 'wc'][str(y)]+=v; OFY[k if own else k+' wildcard']+=1
print('officielle point',dict(OFY)); [print('SLUT',k,*v) for k,v in FT.items()]
OUTL=C.defaultdict(list); LOANS=C.defaultdict(dict)                  # sæson -> rytter -> [udlejer, udlejerens side]. Lånet tæller kun, når rytteren kører for et andet hold end udlejeren
for p in glob.glob('data/ref/loans-*.json'):
    y=int(p[-9:-5]); T=REF[y]['t']
    def lender(n):
        k=slug(n); k=k if k in T else next((q for q in T if k in q or q in k),None) or next(iter(difflib.get_close_matches(k,T,1,.75)),None); n=T[k]['name'] if k else n; i=f'{slug(n)}-{y}'; return [n,i if i in teams else None]
    for k,(n,own) in json.load(open(p,encoding='utf-8')).items():
        k=MERGE.get(k,k); l=lender(n); now=riders[k]['teams'].get(str(y),[own])[0] if k in riders else own
        if slug(now)!=slug(l[0]):
            LOANS[y][k]=l; i=f'{slug(now)}-{y}'
            if l[1]: OUTL[l[1]].append([k,riders[k]['name'] if k in riders else INFO[k][1] if k in INFO else k,iso(k),k in riders,now,i if i in teams else None])      # udlejet: står hos ejeren, men kører for et andet hold
for k,r in riders.items(): r['ln']={y:LOANS[y][k] for y in LOANS if k in LOANS[y]}
for b in range(nb): dump(f'riders/{b}.json',RB[b])
def rdn(r):
    """Løbsdage, som løbet koster en rytter: 2 for et endagsløb, ellers alle etaper, også når han udgår. Passer med holdenes RD i de officielle ranglister."""
    if r['id'] in EXID or r.get('extra'): return 0
    if r['oneday']: return 2
    p=PLAN.get(r['id']); return p if r.get('done') and p else NST.get(r['id'],0)
def other(r):
    """Dage i løb uden for kalenderen (mesterskaber, OL, l'Avenir): koster ikke løbsdage"""
    c=C.Counter()
    for i in {x[0] for x in r['res'] if x[0] in EXID}: c[int(i[:4])]+=len({x[1] for x in r['res'] if x[0]==i and (x[1]=='day' or isinstance(x[1],int))}) or 1
    return dict(c)
NST={r['id']:sum(1 for x in json.load(open(f"site/data/races/{r['id']}.json",encoding='utf-8'))['stages'] if x['n']!='final') for r in races if not r['oneday']}
PLAN={}
for y,c in CAL.items():
    for k,r in c.items():
        if r.get('stages'): PLAN[CALID.get((y,k),f'{y}-{k}')]=r['stages']
RDN={r['id']:rdn(r) for r in races}
RDT=C.defaultdict(C.Counter)                        # hold -> rytter -> løbsdage for holdet
for k,r in riders.items():
    for i,t in {(x[0],x[6]) for x in r['res'] if x[0] not in EXID and x[6]}: RDT[t][k]+=RDN.get(i,0)
def quits(r):
    c=C.Counter(int(i[:4]) for i in {x[0] for x in r['res'] if x[3]=='DNF' and x[0] not in EXID}); return dict(c)
for k,t in teams.items():
    t['races']=[[r,[[k,riders[k]['name'],iso(k),*e] for k,e in sorted(E.items(),key=lambda q:(-sum(q[1][1:]),q[1][0] if isinstance(q[1][0],int) else 999))]] for r,E in sorted(t['races'].items(),key=lambda q:order[q[0]],reverse=True)]
    t['res'].sort(key=lambda x:(x[3],x[2])); t['riders']=sorted([[a,*b,iso(a),riders[a]['pts'][str(t['season'])],riders[a]['wc'][str(t['season'])]] for a,b in t['riders'].items()],key=lambda x:(-x[7],-x[3],-x[4],-x[5],x[1])); y=t['season']; u={x[0] for x in t['riders']}
    for x in t['riders']: x[2]=RDT[k].get(x[0],x[2])
    t['oq']={x[0]:q for x in t['riders'] if (q:=other(riders[x[0]]).get(t['season']))}
    t['dq']={x[0]:q for x in t['riders'] if (q:=quits(riders[x[0]]).get(t['season']))}      # løb, rytteren ikke gennemførte
    t['sq']=[[q,riders[q]['name'] if q in riders else n,0,0,0,0,iso(q),0,0,*([] if q in riders else [1])] for q,n in sorted(SQ[k].items(),key=lambda z:z[1]) if q not in u]; t['lo']=sorted(OUTL.get(k,[]),key=lambda z:(-(STAT.get(y,{}).get(z[0],[0]*15)[14] or 0),z[1])); t['ln']={q:LOANS[y][q][0] for q in [*u,*(z[0] for z in t['sq'])] if q in LOANS[y]}; t['st']={q:STAT[y][q] for q in [*u,*(z[0] for z in t['sq']+t['lo'])] if q in STAT.get(y,{})}; TB[hsh(k,nt)][k]=t
for k,L in TRT.items():
    if k in teams: teams[k]['tr']=[[*x[1:8],x[10]] for x in sorted(L,key=lambda x:-x[7])]
for b in range(nt): dump(f'teams/{b}.json',TB[b])
def stat(r):
    by=C.defaultdict(lambda:[0,0,0,0])
    for i in {x[0] for x in r['res'] if x[0] not in EXID}: by[int(i[:4])][0]+=RDN.get(i,0)
    for x in r['res']:
        if x[0] in EXID or x[1] in('points','kom','youth','teams') or x[3]=='DNF': continue
        q=by[int(x[0][:4])]
        if x[7]!='TTT': q[1]+=x[3]==1; q[2]+=x[3]<=3; q[3]+=x[3]<=10
    for x in r['res']:                               # mesterskaber, OL og l'Avenir: tæller i sejre, top 3 og top 10, men ikke i løbsdage og point
        if x[0] in EXID and (x[1] in('day','gc') or isinstance(x[1],int)) and x[3]!='DNF' and x[7]!='TTT' and x[3]<=10: q=by[int(x[0][:4])]; q[1]+=x[3]==1; q[2]+=x[3]<=3; q[3]+=1
    return by
extra=[r for r in races if r.get('extra')]; races=[r for r in races if not r.get('extra')]
races.sort(key=lambda r:(r['log'][-1][-1] or 0) if r['log'] else 0,reverse=True)
# index.json er lille og hentes altid; ryttere.json (stor) kun når en side skal bruge den.
cal={y:[[r['name'],r['nat'],shown(r,k,r['cls']),r.get('date'),r['stages'],k,PROF.get(y,{}).get(k,{}).get('n',0),CALID.get((y,k)),line(k)] for k,r in sorted(c.items(),key=lambda q:q[1].get('date') or [99])] for y,c in CAL.items() if y>=max(r['season'] for r in races) or any(r['season']==y for r in races)}
# Et holds historik følger manageren, fra sæson til sæson. Har han flere hold samme år, afgør beviserne, hvilke to der hører sammen: fælles sponsornavn,
# ryttere, der går igen, og divisionen. Holder han pause og vender tilbage, er det et nyt hold. Udviklingshold og B-hold holdes adskilt.
LINE={k:k for k in teams}; NEXT={}
isb=lambda t:bool(re.search(r' B$',t['name'])); real=lambda t:bool(t.get('div') or t.get('managers')); crew=C.defaultdict(set)
for k,t in teams.items(): crew[k]={x[0] for x in t['riders']}|set(SQ.get(k,{}))
EV=[]
def near(a,b):
    """Hvor meget taler for, at hold a i den ene sæson er hold b i den næste? (navn, ryttere, division)"""
    A,B=teams[a],teams[b]; w=words(A['name'])&words(B['name']); same=slug(A['name'])==slug(B['name']); r=len(crew[a]&crew[b])/max(1,min(len(crew[a]),len(crew[b]))); d=A.get('div')==B.get('div')
    return 4*same+3*bool(w)+5*r+.5*d,bool(w or same),r,d
for y in range(min(REF),max(REF)):
    now=[k for k,t in teams.items() if t['season']==y and real(t)]; nxt=[k for k,t in teams.items() if t['season']==y+1 and real(t)]; PAIR=[]
    for a in now:
        for b in nxt:
            A,B=teams[a],teams[b]; ma,mb=set(A.get('managers') or []),set(B.get('managers') or [])
            if (A.get('div')=='DEV')!=(B.get('div')=='DEV') or isb(A)!=isb(B) or not(ma&mb or not(ma and mb) and slug(A['name'])==slug(B['name'])): continue
            PAIR.append((*near(a,b),a,b))
    left=lambda q,L:[k for k in L if set(teams[k].get('managers') or [])&set(teams[q].get('managers') or []) and not isb(teams[k]) and (teams[k].get('div')=='DEV')==(teams[q].get('div')=='DEV')]
    ga=set(); gb=set()
    for sc,w,r,d,a,b in sorted(PAIR,reverse=True):
        if a in ga or b in gb: continue
        if not w and r<.2 and (len(left(a,nxt))>1 or len(left(b,now))>1) and (ga&set(left(b,now)) or gb&set(left(a,nxt))) and not d: EV.append(('ikke koblet',a,b,round(r,2))); continue      # hans andet hold er allerede fundet, og intet taler for dette
        ga.add(a); gb.add(b); NEXT[a]=b
        if len(left(a,nxt))>1 or len(left(b,now))>1: EV.append((a,b,'navn' if w else '',round(r,2),'div' if d else ''))
for k in sorted(teams,key=lambda q:-teams[q]['season']):
    if k in NEXT: LINE[k]=LINE[NEXT[k]]
if os.environ.get('MGCS_DEBUG'): [print('KOBLING',*e) for e in EV]
feed=sorted([[r['id'],r['name'],r['season'],r['nat'],r['oneday'],*l] for r in races for l in r['log']],key=lambda x:-x[-1])[:10]
# Hvor rytteren er nu, efter den nyeste database: hold, 'No Contract', eller 'Retired' (ikke i databasen, eller 37 år og uden kontrakt).
NY=max(REF); today=D.date.today(); tkey=lambda n:slug(n) if slug(n) in REF[NY]['t'] else next((k for k in REF[NY]['t'] if slug(n) in k or k in slug(n)),None) or next(iter(difflib.get_close_matches(slug(n),REF[NY]['t'],1,.8)),None)
def status(k):
    x=REF[NY]['r'].get(k)
    if not x: return ['Retired',None]
    if not x[2] or slug(x[2])=='free-agent':
        b=D.date.fromisoformat(x[4]) if x[4] else today; return ['Retired' if today.year-b.year-((today.month,today.day)<(b.month,b.day))>=37 else 'No Contract',None]
    t=tkey(x[2]); n=REF[NY]['t'][t]['name'] if t else x[2]; i=f'{slug(n)}-{NY}'; return [n,i if i in teams else None]
RL=sorted([[k,r['name'],[[y,*v,*r['teams'][str(y)],r['pts'][str(y)],r['wc'][str(y)],REF.get(y,NONE)['t'].get(slug(r['teams'][str(y)][0]),{}).get('div') if v[0] else None,*([LOANS[y][k][0]] if k in LOANS[y] else [])] for y,v in sorted(stat(r).items(),reverse=True)],r.get('nat'),status(k),1 if all(x[0] in EXID for x in r['res']) and r['res'] else 0,int(r['born'][:4]) if r.get('born') else None,quits(r) or 0,other(r) or 0,{y:w for y in r['teams'] if (w:=(STAT.get(int(y),{}).get(k) or [None]*19)[18])} or 0] for k,r in riders.items()],key=lambda x:x[1])
# De stærkeste ryttere uden en sejr: [rytter, OVL, sæson, MG Points indtil da, top 3 indtil da]. Pr. sæson: ingen sejr til og med sæsonen
WL={}
for k,n,Q,c,s_,ex,*_ in RL:
    if ex: continue
    best=None; p=t3=0; won=False
    for q in sorted(Q,key=lambda q:q[0]):
        won=won or q[2]>0; p+=q[7]; t3+=q[3]; v=(STAT.get(q[0],{}).get(k) or [None]*15)[14]
        if won: break
        if v is not None and q[1]: WL.setdefault(q[0],[]).append([k,v,q[0],p,t3]); best=max(best or (0,0),(v,q[0]))
    if not won and best: WL.setdefault('all',[]).append([k,*best,p,t3])
dump('winless.json',{y:sorted(L,key=lambda x:(-x[1],-x[3],x[0]))[:200 if y=='all' else 100] for y,L in WL.items()})
dump('ovl.json',{k:o for k,n,Q,*_ in RL if (o:={q[0]:v for q in Q if q[1] and (v:=(STAT.get(q[0],{}).get(k) or [None]*15)[14]) is not None})})
now=races[0]['season']; top=sorted([[r[0],r[1],r[3],q[2],q[7]] for r in RL for q in r[2] if q[0]==now and q[2]],key=lambda x:(-x[3],-x[4]))[:10]
# Ranglister pr. måned og kategori: point (uden wildcard) og sejre, lagt sammen pr. rytter og hold. Måned 0: løbet har ingen dato i kalenderen.
XC={r['id']:r['cat'] for r in extra}; RI={r['id']:r for r in races}; mon=lambda i,d:int(d[5:7]) if RI[i]['cal'] and d else 0; iswin=lambda q:q[3]==1 and (q[1] in('day','gc') or isinstance(q[1],int))
PR=C.defaultdict(lambda:C.defaultdict(lambda:[0,0])); PT=C.defaultdict(lambda:C.defaultdict(lambda:[0,0])); RDV={(k,q[0]):q[9] for k,_,Q,*_ in RL for q in Q}; WP=C.defaultdict(C.Counter)
for k,r in riders.items():
    for q in r['res']:
        if q[0] in EXID or q[3]=='DNF': continue
        i=q[0]; y=RI[i]['season']; c=RI[i]['cat']; m=mon(i,q[2]); v=0 if q[6] in RI[i]['wild'] else q[8] or 0; w=iswin(q) and q[7]!='TTT'
        if v or w: x=PR[y][k,m,c]; x[0]+=v; x[1]+=w
        if v: PT[y][q[6],m,c][0]+=v; WP[k][y*12+m-1 if m else None]+=v
    for q in r['res']:
        if q[0] in EXID and iswin(q) and q[7]!='TTT': PR[int(q[0][:4])][k,0,XC[q[0]]][1]+=1      # mesterskaber: kun rytterens sejre
for t,q in teams.items():
    for x in q['res']:
        if iswin(x) and x[0] in RI: PT[q['season']][t,mon(x[0],x[2]),RI[x[0]]['cat']][1]+=1
AR=C.defaultdict(lambda:[0,0]); AT=C.defaultdict(lambda:[0,0])
for y in PR:
    dump(f'pts/{y}.json',{'r':[[*a,*b] for a,b in PR[y].items()],'t':[[*a,*b] for a,b in PT[y].items()]})
    for (k,m,c),v in PR[y].items(): q=AR[k,RDV.get((k,y)) or '',c]; q[0]+=v[0]; q[1]+=v[1]
    for (t,m,c),v in PT[y].items():
        if t in teams: q=AT[LINE[t],teams[t].get('div') or '',c]; q[0]+=v[0]; q[1]+=v[1]
dump('pts/all.json',{'r':[[*a,*b] for a,b in AR.items()],'t':[[*a,*b] for a,b in AT.items()]})
# Eksport fra Rankings (Excel): point pr. rytter/hold, løb og måned. Kun sæsoner, hvor siden selv beregner pointene
FO=json.load(open('data/ref/forum.json',encoding='utf-8')); OLDS={int(k[:4]) for k in OF['old']}
for y in sorted({r['season'] for r in races if P.scale(r['season'])}-OLDS):
    L=sorted([r for r in races if r['season']==y],key=lambda r:(r['from'] or '9',r['name'])); N={r['id']:i for i,r in enumerate(L)}; TI=[k for k,t in teams.items() if t['season']==y and t.get('div')]; TN={k:i for i,k in enumerate(TI)}
    K={k:r['teams'][str(y)][1] for k,r in riders.items() if str(y) in r['teams'] and r['teams'][str(y)][1] in TN}; nm={k:riders[k]['name'] for k in K}
    for t in TI:
        for k,n in SQ.get(t,{}).items():
            if k not in K: K[k]=t; nm[k]=riders[k]['name'] if k in riders else n
    RI_=[[k,nm[k],FO['nat'].get(iso(k),''),TN[t]] for k,t in K.items()]; RN={q[0]:i for i,q in enumerate(RI_)}; X=C.defaultdict(lambda:[0,0]); E=C.defaultdict(set)
    for k,r in riders.items():
        for q in r['res']:
            if q[0] not in N: continue
            if q[6] in TN and q[6] not in RI[q[0]]['wild']: E[TN[q[6]]].add(N[q[0]])
            if q[3]=='DNF': continue
            m=mon(q[0],q[2]); v=0 if q[6] in RI[q[0]]['wild'] else q[8] or 0; w=iswin(q)
            if k in RN and (v or w and q[7]!='TTT'): x=X['r',RN[k],N[q[0]],m]; x[0]+=v; x[1]+=w and q[7]!='TTT'
            if v and q[6] in TN: X['t',TN[q[6]],N[q[0]],m][0]+=v
    for t in TI:
        for x in teams[t]['res']:
            if iswin(x) and x[0] in N: X['t',TN[t],N[x[0]],mon(x[0],x[2])][1]+=1
    mic=FO['mic'].get(str(y),{}); run=y==max(CAL) and not all(q.get('date') and any(CALID.get((y,c))==r['id'] and r['done'] for r in L) for c,q in CAL[y].items())
    dump(f'export/{y}.json',{'races':[[r['id'],r['name'],r['cat'],mon(r['id'],r['from']),RDN.get(r['id'],0)] for r in L],'t':[[i,mic.get(slug(teams[i]['name'])),sorted(E[TN[i]])] for i in TI],'r':RI_,'p':{z:[[*k[1:],*map(int,v)] for k,v in X.items() if k[0]==z] for z in 'tr'},'rd':{d:FO['rd'].get(str(y),{}).get(d) or {'PT':180,'PCT':163,'CT':140}[d] for d in('PT','PCT','CT')} if run and y>=2023 else None})
# Eksport fra landesiderne: løb, top 10, evner og træning for landets ryttere. Prøves først på ét land
XNAT={'gr'}; BYN=C.defaultdict(list)
for k,n,Q,c,*_ in RL:
    if Q and c in XNAT: BYN[c].append(k)
for c,L in BYN.items():
    ids={}; idx=lambda i:ids.setdefault(i,len(ids)); O_={'r':[],'x':[],'t':[],'st':[],'tr':[]}
    for n,k in enumerate(L):
        r=riders[k]; G={}; O_['r'].append([k,r['name'],r.get('born'),r.get('height'),r.get('weight')])
        for q in r['res']:
            g=G.setdefault(q[0],[None,0,q[2],q[6]]); g[1]+=(q[8] if len(q)>8 else 0) or 0; g[2]=max(g[2],q[2])
            if q[1] in('day','gc') and g[0] is None: g[0]=q[3]
            if isinstance(q[3],int) and q[3]<=10 and q[1]!='teams': O_['t'].append([n,idx(q[0]),q[1],q[2],q[3],q[5],q[6],(q[8] if len(q)>8 else 0) or 0,q[7]])
        for i,g in G.items(): O_['x'].append([n,idx(i),*g,RDN.get(i,0),1 if i in RI and g[3] in RI[i]['wild'] else 0])
        O_['st']+=[[n,int(y),*v] for y,v in (r.get('st') or {}).items()]; O_['tr']+=[[n,*x] for x in r.get('tr') or []]
    dump(f'export/nation-{c}.json',{'ids':list(ids),'xt':{t:teams[t]['name'] for t in {x[5] for x in O_['x']}|{x[6] for x in O_['t']} if t in teams},**O_})
for y in PR:                                  # kontrol: summerne skal give de samme totaler som ranglisterne
    S=C.Counter(); W=C.Counter()
    for (t,_,_),v in PT[y].items(): S[t]+=v[0]; W[t]+=v[1]
    if y in {int(k[:4]) for k in OF['old']}: continue
    if bad:=[t for t,q in teams.items() if q['season']==y and (S[t]!=q['pts'] or W[t]!=q['tot'][0])]: print('OBS pts: hold',y,len(bad),bad[:3])
    S=C.Counter(); W=C.Counter()
    for (k,_,_),v in PR[y].items(): S[k]+=v[0]; W[k]+=v[1]
    if bad:=[k for k,_,Q,*_ in RL for q in Q if q[0]==y and (q[7]!=S[k] or q[2]!=W[k])]: print('OBS pts: ryttere',y,len(bad),bad[:3])
# MG World Rankings: 0,6 x point i de seneste 12 hele måneder + 0,3 x de 12 før + 0,1 x de 12 før det. En måned er med, når alle dens løb er kørt.
CY=max(CAL); DN=[r for r in races if r['season']==CY and r['cal'] and r['from']]; last=max(int(r['log'][-1][1][5:7]) if r['log'] else r['cal'][0] for r in DN) if DN else 0
left=[r for k,r in CAL[CY].items() if r.get('date') and r['date'][0]<=last and not any(q['id']==CALID.get((CY,k)) and q['done'] for q in races)]
END=(CY*12+last-1 if last and not left else CY*12+last-2) if last else max(r['season'] for r in races)*12+11
def coef(k): p=[0,0,0]; [p.__setitem__((END-m)//12,p[(END-m)//12]+v) for m,v in WP[k].items() if m is not None and 0<=END-m<36]; return p
CO=lambda p:round((6*p[0]+3*p[1]+p[2])/10,1); WR=[]; WN=C.defaultdict(lambda:[0,0,0,0])
for k,x in REF[NY]['r'].items():
    k=MERGE.get(k,k); n,i=status(k)
    if n=='Retired': continue
    p=coef(k); dv=REF[NY]['t'].get(slug(n),{}).get('div')
    if n!='No Contract':
        q=WN[iso(k)]; q[0]+=1; q[1]+=p[0]; q[2]+=p[1]; q[3]+=p[2]
    if any(p): WR.append([k,riders[k]['name'],iso(k),n,i,dv,*p,CO(p)])
LP=C.defaultdict(C.Counter)            # hold: point, holdet selv har hentet, også under tidligere navne
for y in PT:
    for (t,m,c),v in PT[y].items():
        if t in teams and m: LP[LINE[t]][y*12+m-1]+=v[0]
WP.update({('hold',t):LP[LINE[t]] for t in teams}); WT=[[k,t['name'],t.get('nat'),t['div'],' & '.join(t.get('managers',[])),*(p:=coef(('hold',k))),CO(p)] for k,t in teams.items() if t['season']==NY and t.get('div') in('PT','PCT','CT')]
WR.sort(key=lambda x:(-x[-1],x[1])); ym=lambda m:[m//12,m%12+1]
dump('world.json',{'per':[[ym(END-12*j-11),ym(END-12*j)] for j in range(3)],'r':WR,'t':sorted(WT,key=lambda x:-x[-1]),'c':sorted([[c,*v,CO(v[1:]),round(CO(v[1:])/v[0],1)] for c,v in WN.items() if c],key=lambda x:-x[-2])})
print('verdensrangliste til og med',ym(END),len(WR),len(WT),len(WN),'uden land',WN.get(None))
for x in PUBLIC: x[0]=next((r['id'] for r in races if r['id']==x[0]),x[0])
PUBLIC+=[[i,int(i[:4]),None,None,'Worked out','The posted list of teams stops in the middle of a group of teams with the same time. The other teams on that time are included, and all of them are ranked by the places of their three best riders on every stage.',3,''] for i in sorted(CUTT)]; PUBLIC=[x for x in PUBLIC if x[0] not in EXID]
extra.sort(key=lambda r:(-r['season'],r['name']))
XR={r['id']:r for r in extra}; MED=C.defaultdict(list)      # medaljer til landesiderne: internationale mesterskaber og Tour de l'Avenir
for k,r in riders.items():
    for q in r['res']:
        if q[0] in XR and XR[q[0]]['cat']!='NC' and q[1] in('day','gc') and q[3] in(1,2,3) and q[7]!='TTT' and iso(k): MED[iso(k)].append([XR[q[0]]['season'],q[0],q[3],k,r['name']])
for r in extra:                               # podiet til VM-, OL- og EM-siderne
    if r['cat']!='NC' and r['line']!='tour-de-l-avenir': r['pod']=[]
for k,r in riders.items():
    for q in r['res']:
        if q[0] in XR and 'pod' in XR[q[0]] and q[1]=='day' and q[3] in(1,2,3) and q[7]!='TTT': XR[q[0]]['pod'].append([q[3],k,r['name'],r['teams'].get(str(XR[q[0]]['season']),[''])[0],iso(k)])
for r in extra:
    if 'pod' in r: r['pod'].sort(key=lambda x:x[0])
# Tour de l'Avenir: vindere, hvad de blev til, og sjov statistik til U23-fanen.
def career(k,y):
    """[sejre, point, grand tours (samlet), GT-etaper, monumenter, VM/OL-titler, bedste GT-placering] efter sæson y"""
    o=[0,0,0,0,0,0,99]
    for q in riders[k]['res']:
        i=q[0]; z=int(i[:4])
        if z<y or q[3]=='DNF' or q[7]=='TTT': continue
        if i in EXID:
            o[5]+=q[3]==1 and XR.get(i,{}).get('cat') in('WC','OL'); o[0]+=iswin(q) and XR.get(i,{}).get('cat')!='U23'
            continue
        c=RI[i]['cat']; o[1]+=0 if q[6] in RI[i]['wild'] else q[8] or 0; w=q[3]==1 and (q[1] in('day','gc') or isinstance(q[1],int)); o[0]+=w
        if c=='GT':
            if q[1]=='gc': o[2]+=q[3]==1; o[6]=min(o[6],q[3])
            elif isinstance(q[1],int): o[3]+=w
        if c=='MON': o[4]+=w
    return o
def agey(k,y): b=riders[k].get('born'); return y-int(b[:4]) if b else None
AV={'ed':[],'stages':[],'lead':[],'nat':[],'late':[]}; SW=C.Counter(); LD=C.Counter(); NW=C.Counter(); NP3=C.Counter(); TOP=C.defaultdict(list)
for r in sorted([r for r in extra if r['line']=='tour-de-l-avenir'],key=lambda r:-r['season']):
    d=json.load(open(f"site/data/races/{r['id']}.json",encoding='utf-8')); y=r['season']; L=next((s['t']['gc']['rows'] for s in reversed(d['stages']) if s['t'].get('gc',{}).get('rows')),[]); N=lambda q:d['riders'][q[1]][0]; me=lambda q:[N(q),riders[N(q)]['name'],iso(N(q)),d['teamlist'][q[2]][1]]
    st=[s['t']['stage']['rows'][0] for s in d['stages'] if s['t'].get('stage',{}).get('rows') and s['t']['stage']['rows'][0][0]==1 and s['type']!='TTT']; ld=[s['t']['gc']['rows'][0] for s in d['stages'] if s['t'].get('gc',{}).get('rows')]
    for q in st: SW[N(q)]+=1
    for q in ld: LD[N(q)]+=1
    if not L or L[0][0]!=1: continue
    w=N(L[0]); NW[iso(w)]+=1
    for q in L[:3]: NP3[iso(N(q))]+=1
    for q in L[:20]: TOP[N(q)].append([y,q[0]])
    AV['ed'].append([y,r['id'],[me(q) for q in L[:3]],L[1][3] if len(L)>1 else None,agey(w,y),sum(N(q)==w for q in st),sum(N(q)==w for q in ld),len(d['stages']),career(w,y)])
nm=lambda k:[k,riders[k]['name'],iso(k)]
AV['stages']=[[*nm(k),n] for k,n in SW.most_common(12)]; AV['lead']=[[*nm(k),n] for k,n in LD.most_common(12)]; AV['nat']=[[c,NW[c],n] for c,n in sorted(NP3.items(),key=lambda x:(-NW[x[0]],-x[1])) if c][:14]
AV['late']=sorted([[*nm(k),min(v,key=lambda x:x[1]),career(k,min(x[0] for x in v))] for k,v in TOP.items()],key=lambda x:-(x[4][2]*1000+x[4][5]*700+x[4][4]*500+x[4][3]*60+x[4][1]/100))[:25]
dump('avenir.json',AV)
dump('medals.json',{c:sorted(v,key=lambda x:(-x[0],x[1],x[2])) for c,v in MED.items()})
dump('champs.json',[{k:v for k,v in r.items() if k in('id','key','line','name','season','cat','nat','oneday','done','extra','gc','points','kom','youth','teams','wild','from','to','of','posted','pod') and v is not None} for r in extra])
dump('notes.json',PUBLIC)
RID={r['id'] for r in races}; dump('changes.json',[x for x in (json.load(open('data/changes.json',encoding='utf-8')) if os.path.exists('data/changes.json') else []) if x[2] in RID])
dump('official.json',OF)
dump('riders.json',RL)
SRC=json.load(open('data/ref/sources.json')); dump('sources.json',[[y,*[(lambda f:[f['file'],round(os.path.getsize('site/'+f['file'])/1000),f.get('note'),f.get('tid')] if f and f.get('file') and os.path.exists('site/'+f['file']) else None)(SRC['files'].get(f'{y}-{k}')) for k in('db','pts','cal')]] for y in sorted({r['season'] for r in races},reverse=True)])
json.dump([TYPED,ODD],open('/tmp/typed.json','w')) if os.environ.get('MGCS_DEBUG') else None
# Statistik pr. kategori: ét kort referat af hvert løb, lagt sammen på siden, så man kan vælge ét løb eller alle
import statcat; statcat.dump(races,riders,teams,LINE,iso,dump)
import news
FEED=sorted([[r['id'],r['name'],r['season'],r['nat'],r['oneday'],*l] for r in races for l in r['log']],key=lambda x:-x[-1])
NEWS=lambda L:news.make(L,races,riders,EXID,FLAG['flags'],lambda i:json.load(open(f'site/data/races/{i}.json',encoding='utf-8')),iso,extra,teams,mark)
MARK=lambda y:news.marks(y,races,riders,teams,LINE,EXID,FLAG['flags'],iso,extra); mark=MARK(now)
if os.environ.get('MGCS_DEBUG'): [print('MILEPÆL',y,k,v) for y in(now-1,now) for k,v in MARK(y).items()]
import datetime as _dt; watch,_pool=news.watch(races,riders,teams,LINE,EXID,FLAG['flags'],iso,_dt.date.fromisoformat(BUILT[:10]))
if os.environ.get('MGCS_DEBUG'): [print('TAL',round(z[0]),z[1],z[3],'||',z[4]) for z in _pool]
hot=NEWS(FEED[:6]); topr=sorted([[r[0],r[1],r[3],q[5],q[7]] for r in RL for q in r[2] if q[0]==now and q[9]=='PT' and q[7]],key=lambda x:(-x[4],x[1]))[:10]
if os.environ.get('MGCS_DEBUG'): [print('NYHED',h['why'] if h.get('why') else '-',h['news']) for i in range(0,150,3) for h in NEWS(FEED[i:i+3])]
dump('index.json',{'nopts':sorted({r['season'] for r in races if not P.scale(r['season'])}|{int(k[:4]) for k in OF['old']}),'nz':sorted({r['season'] for r in races if not P.scale(r['season'])}),'hot':hot,'mark':mark,'watch':watch,'rd':{k:v for k,v in RDN.items() if v and v!=2},'topr':topr,'built':BUILT,'rb':nb,'tb':nt,'flags':FLAG['flags'],'cal':cal,'feed':feed,'top':top,'races':[{k:v for k,v in r.items() if k!='log'} for r in races],
 'teams':sorted([[k,t['name'],t['season'],len(t['riders']),*t['tot'],t.get('div'),' & '.join(t.get('managers',[])),t.get('nat'),t['pts'],t['wc'],LINE[k]] for k,t in teams.items()],key=lambda x:x[1].lower())})
h=open('site/index.html',encoding='utf-8').read()
for f in('app.js','style.css'): h=re.sub(re.escape(f)+r'(\?v=\w+)?"',f'{f}?v={zlib.crc32(open("site/"+f,"rb").read()):08x}"',h)
dump('version.json',{'b':BUILT,'a':''.join(re.findall(r'(?:style\.css|app\.js)\?v=(\w+)',h))})      # åbne sider spørger her, om der er kommet nyt
open('site/index.html','w',encoding='utf-8').write(h)
for n in notes: print('OBS',n)
print('afkortede holdlister udvidet:',len(CUTT),sorted(CUTT)); print('hold med samme tid omrokeret:',len({t[0] for t in TIED if t[1]<=10}),'løb'); print(len(races),'løb',len(riders),'ryttere',len(teams),'hold;',sum(k not in INFO for k in riders),'ryttere uden oplysninger')

for y,v in DUMP.items(): json.dump(v,open(f'/tmp/dump-{y}.json','w'))
