"""Laver de færdige datafiler, som hjemmesiden læser: site/data/."""
import collections as C,datetime as D,glob,json,os,shutil,sys,zlib
sys.path.insert(0,os.path.dirname(__file__)); from parse import slug
cfg=json.load(open('config.json')); FLAG=json.load(open('data/ref/countries.json')); OUT='site/data'
def dump(p,o):
    p=f'{OUT}/{p}'; os.makedirs(os.path.dirname(p),exist_ok=True)
    json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
shutil.rmtree(OUT,ignore_errors=True)
REF={}
for p in glob.glob('data/ref/2*.json'):
    r=json.load(open(p,encoding='utf-8')); REF[int(p[-9:-5])]={'r':{slug(x[1]):x for x in r['riders']},'t':{slug(t['name']):t for t in r['teams']}}
NONE={'r':{},'t':{}}
INFO={}                                   # nyeste oplysninger om hver rytter
for y in sorted(REF):
    for k,x in REF[y]['r'].items(): INFO[k]=x
iso=lambda k:FLAG['ioc'].get(INFO[k][3]) if k in INFO else None
riders=C.defaultdict(lambda:{'name':'','teams':{},'res':[]})
teams=C.defaultdict(lambda:{'name':'','season':0,'riders':{},'res':[],'tot':[0,0,0]})
races=[]; notes=[]
files=[json.load(open(p,encoding='utf-8')) for p in sorted(glob.glob('data/results/*/*.json'))]
newest=max((s['posted'] or '' for R in files for s in R['stages'].values()),default='')

def clean(R):
    """Ret holdnavne pr. rytter, og fjern tabeller som tydeligvis hører til et andet løb."""
    y=R['season']; ref=REF.get(y,NONE); seen=C.defaultdict(C.Counter)
    for s in R['stages'].values():
        for t in s['tables'].values():
            for r in t['rows']:
                if len(r)==4 and r[2]: seen[slug(r[1])][r[2]]+=1+5*(slug(r[2]) in ref['t'])
    side=C.Counter(slug(r[2]) for s in R['stages'].values() for k in('stage','gc') for r in s['tables'].get(k,{}).get('rows',[]))
    def team(k,given):
        t=seen[k].most_common(1)[0][0] if seen[k] else given
        if ref['t'] and slug(t) not in ref['t'] and side[slug(t)]<3 and k in ref['r'] and slug(ref['r'][k][2] or '') in ref['t']: t=ref['r'][k][2]
        return ref['t'].get(slug(t),{'name':t})['name']
    for n,s in R['stages'].items():
        T=s['tables']; base={slug(r[1]) for k in('stage','gc') for r in T.get(k,{}).get('rows',[])}
        for k in('points','kom','youth'):
            if k in T and base:
                miss=[r[1] for r in T[k]['rows'] if slug(r[1]) not in base]
                if len(miss)>max(3,.25*len(T[k]['rows'])):
                    notes.append(f"{R['name']} {y} etape {n}: {k}-tabellen er udeladt, {len(miss)} af {len(T[k]['rows'])} ryttere kørte ikke løbet"); del T[k]
        for t in T.values():
            for r in t['rows']:
                if len(r)==4: r[2]=team(slug(r[1]),r[2])
                else: r[1]=ref['t'].get(slug(r[1]),{'name':r[1]})['name']
    return R

for R in map(clean,files):
    y=R['season']; ref=REF.get(y,NONE); sl=slug(R['name']); rid=f'{y}-{sl}'
    S=sorted((int(k),v) for k,v in R['stages'].items() if k.isdigit()); final=R['stages'].get('final')
    if not S and not final: continue
    last=S[-1][1] if S else final
    want=cfg['stages'].get(sl); one=R.get('oneday',False)
    quiet=(D.date.fromisoformat(newest)-D.date.fromisoformat(last['posted'])).days
    done=bool(one or final or (S[-1][0]>=want if want else quiet>7))
    ri,ti={},{}; tid=lambda t:f'{slug(t)}-{y}'
    def tx(t):
        k=tid(t); q=teams[k]; g=ref['t'].get(slug(t),{}); q['name']=t; q['season']=y
        q.update(div=g.get('div'),managers=g.get('managers',[]),since=g.get('since'),nat=(g.get('nat') or [None])[0]); return ti.setdefault(k,len(ti))
    def rx(n,t):
        k=slug(n); T=tx(t); riders[k]['name']=INFO[k][1] if k in INFO else n; riders[k]['teams'][str(y)]=[t,tid(t)]
        return ri.setdefault(k,len(ri)),T
    here=[]; stages=[]                     # here: ryttere til start pr. etape
    for n,s in S:
        T=s['tables']; src=T.get('stage') or T.get('gc') or {'rows':[]}
        here.append({slug(r[1]):(r[1],r[2]) for r in src['rows'] if len(r)==4})
    lastseen={k:i for i,h in enumerate(here) for k in h}
    for i,(n,s) in enumerate(S+([('final',final)] if final else [])):
        T=s['tables']; tb={}
        for k,t in T.items():
            rows=[]
            for r in t['rows']:
                if len(r)==4: a,b=rx(r[1],r[2]); rows.append([r[0],a,b,r[3]])
                else: rows.append([r[0],tx(r[1]),r[2]])
            tb[k]={'rows':rows,**({'lead':t['lead']} if 'lead' in t else {})}
        out=[k for k,j in lastseen.items() if j==i-1 and j<len(here)] if i<len(here) and i else []
        st={'n':n,'tid':s['tid'],'date':s['posted'],'type':s['type'],'t':tb}
        if out: st['dnf']=[list(rx(*here[i-1][k])) for k in out]
        stages.append(st)
        if n=='final': continue
        num='day' if one else n; ttt=s['type']=='TTT'; gc={slug(r[1]):r[0] for r in T.get('gc',{}).get('rows',[])}
        tp={}                              # holdtidskørsel: holdets placering gælder alle dets ryttere
        if ttt:
            for r in (T['ttt']['rows'] if 'ttt' in T else [[r[0],r[2],r[3]] for r in T['stage']['rows']]): tp.setdefault(tid(r[1]),(r[0],r[2]))
            for t,(p,g) in tp.items():
                q=teams[t]; q['tot'][0]+=p==1; q['tot'][1]+=p<=3; q['tot'][2]+=p<=10
                if p<=10: q['res'].append([rid,num,s['posted'],p,None,None])
        for r in (T.get('stage') or (T.get('gc') if ttt else None) or {'rows':[]})['rows']:
            k=slug(r[1]); t=tid(r[2]); p,g=(tp.get(t,(None,None)) if ttt else (r[0],r[3]))
            if p is None: continue
            riders[k]['res'].append([rid,num,s['posted'],p,gc.get(k),g,t,s['type']])
            q=teams[t]['riders'].setdefault(k,[riders[k]['name'],0,0,0,0]); q[1]+=1
            if ttt: continue
            for a,b in((p==1,0),(p<=3,1),(p<=10,2)): q[2+b]+=a; teams[t]['tot'][b]+=a
            if p<=10: teams[t]['res'].append([rid,num,s['posted'],p,k,riders[k]['name']])
    for k,j in lastseen.items():           # udgået: DNF på alle resterende etaper og i det samlede
        for i in range(j+1,len(S)): riders[k]['res'].append([rid,S[i][0],S[i][1]['posted'],'DNF',None,None,tid(here[j][k][1]),S[i][1]['type']])
        if j<len(S)-1 and done and not one: riders[k]['res'].append([rid,'gc',last['posted'],'DNF',None,None,tid(here[j][k][1]),None])
    fin=(final or last)['tables']
    if done and not one:
        for kind in('gc','points','kom','youth'):
            for r in fin.get(kind,{}).get('rows',[]):
                k=slug(r[1]); t=tid(r[2])
                if kind!='gc' and r[0]>10 or lastseen.get(k,99)<len(S)-1: continue
                riders[k]['res'].append([rid,kind,last['posted'],r[0],None,r[3],t,None])
                if kind=='gc':
                    q=teams[t]['riders'].setdefault(k,[riders[k]['name'],0,0,0,0])
                    for a,b in((r[0]==1,0),(r[0]<=3,1),(r[0]<=10,2)): q[2+b]+=a; teams[t]['tot'][b]+=a
                if r[0]<=(10 if kind=='gc' else 3): teams[t]['res'].append([rid,kind,last['posted'],r[0],k,riders[k]['name']])
    def who(r): return [slug(r[1]),riders[slug(r[1])]['name'],r[2],iso(slug(r[1]))]
    def head(k): return who(fin[k]['rows'][0]) if fin.get(k,{}).get('rows') else None
    def win(s):
        T=s['tables']
        if s['type']=='TTT': return [None,None,T['ttt']['rows'][0][1] if 'ttt' in T else T['stage']['rows'][0][2],None]
        return who(T['stage']['rows'][0]) if 'stage' in T else [None]*4
    # Niveau og wildcards: er alle PT-hold med, er det et PT-løb, og hold fra lavere division kører på wildcard.
    pt={tid(t['name']) for t in ref['t'].values() if t['div']=='PT'}; level=R['cat']; wild=[]
    if R['cat']=='PT/PTHC' and pt:
        level='PT' if pt<=set(ti) else 'PTHC'
        if level=='PT': wild=[t for t in ti if teams[t]['div'] not in('PT',None)]
    log=[[n,s['posted'],*win(s),s['type'],s['tid']] for n,s in S]
    races.append({'id':rid,'name':R['name'],'season':y,'cat':level,'oneday':one,'done':done,'of':want,'from':(S[0][1] if S else final)['posted'],'to':last['posted'],
      'gc':log[0][2:6] if one else head('gc'),'points':head('points'),'kom':head('kom'),'youth':head('youth'),'teams':fin['teams']['rows'][0][1] if 'teams' in fin else None,'wild':wild,'log':log})
    dump(f'races/{rid}.json',{**races[-1],'riders':[[k,riders[k]['name'],iso(k)] for k in ri],'teamlist':[[k,teams[k]['name'],teams[k].get('nat'),k in wild] for k in ti],'stages':stages})

nb=max(8,len(riders)//60); nt=max(4,len(teams)//20); hsh=lambda k,n:zlib.crc32(k.encode())%n
RB=C.defaultdict(dict); TB=C.defaultdict(dict); order={r['id']:r['log'][-1][-1] for r in races}
for k,r in riders.items():
    r['res'].sort(key=lambda x:(order[x[0]],isinstance(x[1],str),x[1] if isinstance(x[1],int) else 0),reverse=True)
    if k in INFO: x=INFO[k]; r.update(nat=iso(k),born=x[4],height=x[5],weight=x[6])
    RB[hsh(k,nb)][k]=r
for b in range(nb): dump(f'riders/{b}.json',RB[b])
for k,t in teams.items():
    t['res'].sort(key=lambda x:(x[3],x[2])); t['riders']=sorted([[a,*b,iso(a)] for a,b in t['riders'].items()],key=lambda x:(-x[3],-x[4],-x[5],x[1])); TB[hsh(k,nt)][k]=t
for b in range(nt): dump(f'teams/{b}.json',TB[b])
def stat(r):
    by=C.defaultdict(lambda:[0,0,0,0])
    for x in r['res']:
        if x[1] in('points','kom','youth') or x[3]=='DNF': continue
        q=by[int(x[0][:4])]; q[0]+=x[1]!='gc'
        if x[7]!='TTT': q[1]+=x[3]==1; q[2]+=x[3]<=3; q[3]+=x[3]<=10
    return by
races.sort(key=lambda r:r['log'][-1][-1],reverse=True)
dump('index.json',{'built':D.datetime.now(D.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),'rb':nb,'tb':nt,'flags':FLAG['flags'],'races':races,
 'riders':sorted([[k,r['name'],[[y,*v,*r['teams'][str(y)]] for y,v in sorted(stat(r).items(),reverse=True)],r.get('nat')] for k,r in riders.items()],key=lambda x:x[1]),
 'teams':sorted([[k,t['name'],t['season'],len(t['riders']),*t['tot'],t.get('div'),' & '.join(t.get('managers',[])),t.get('nat')] for k,t in teams.items()],key=lambda x:x[1].lower())})
for n in notes: print('OBS',n)
print(len(races),'løb',len(riders),'ryttere',len(teams),'hold;',sum(k not in INFO for k in riders),'ryttere uden oplysninger')
