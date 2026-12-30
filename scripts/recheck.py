"""Læser gamle opslag igen, så rettelser på forummet også når siden.
  python scripts/recheck.py                 to gange i døgnet: løb med rettelser de sidste 14 dage, 800 opslag med en note på siden og 150 af de øvrige, de længst usete først
  python scripts/recheck.py --tids 123,456  læs bestemte opslag nu
  python scripts/recheck.py --season 2017   læs en hel sæson nu
Et opslag, der ikke længere kan læses, eller som har mistet over halvdelen af rækkerne, ændrer ikke noget: det skrives på listen 'held' til gennemsyn."""
import argparse,copy,datetime as D,glob,json,os,re,sys,html,subprocess,time
sys.path.insert(0,os.path.dirname(__file__))
import fetch,update as U
from parse import slug
SITE='https://sotdxxx.github.io/man-game-cycling-stats/data/notes.json'; OUT='data/recheck.json'; LOG='data/changes.json'
NAME={'stage':'Stage result','gc':'General classification','ttt':'Team time trial','points':'Points classification','kom':'Mountains classification','youth':'Youth classification','teams':'Team classification'}
KEEP=('type','tables','otl')
def index():
    I={}
    for p in glob.glob('data/results/*/*.json'):
        for k,s in json.load(open(p,encoding='utf-8'))['stages'].items(): I[s['tid']]=(p,k)
    return I
def stage(loc):
    if not loc or not os.path.exists(loc[0]): return None
    return json.load(open(loc[0],encoding='utf-8'))['stages'].get(loc[1])
def pl(n,w): return f"{n} {w}{'' if n==1 else 's'}"
def diff(a,b):
    """Hvad er rettet? Korte engelske sætninger til siden."""
    A,B=a['tables'],b['tables']; out=[]
    for k in NAME:
        if k in B and k not in A: out.append(f'{NAME[k]} added ({pl(len(B[k]["rows"]),"row")})'); continue
        if k in A and k not in B: out.append(f'{NAME[k]} removed'); continue
        if k not in A or A[k]==B[k]: continue
        one=k in('teams','ttt'); w='team' if one else 'rider'; K=lambda T:{(slug(str(r[1]))):r for r in T['rows']}
        x,y=K(A[k]),K(B[k]); new=len(y.keys()-x.keys()); gone=len(x.keys()-y.keys()); both=x.keys()&y.keys()
        pos=sum(x[q][0]!=y[q][0] for q in both); val=sum(x[q][-1]!=y[q][-1] for q in both); tm=0 if one else sum(x[q][2]!=y[q][2] for q in both)
        q=[f'{pl(new,w)} added'] if new else []
        if gone: q.append(f'{pl(gone,w)} removed')
        if pos: q.append(f'{pl(pos,"position")} changed')
        if val or A[k].get('lead')!=B[k].get('lead'): q.append((pl(val,'score') if k in('points','kom') else pl(val,'time'))+' changed' if val else 'winning time changed')
        if tm: q.append(f'{pl(tm,"team name")} changed')
        out.append(f'{NAME[k]}: '+(', '.join(q) or 'corrected'))
    if (a.get('otl') or [])!=(b.get('otl') or []): out.append('List of riders outside the time limit changed')
    if not out and a.get('type')!=b.get('type'): out.append('Stage type changed')
    return out
def heading(page):
    m=re.search(r'<title>[^<]*Discussion Forum:\s*([^<]+)</title>',page); return html.unescape(m[1]).strip() if m else None
def again(tid,I,state,log,held):
    """-> 'same' | 'changed' | 'held' | 'none'"""
    f,t=state['titles'][str(tid)]; loc=I.get(tid); old=stage(loc); had=str(tid) in state['done']; state['done'].setdefault(str(tid),D.date.today().isoformat())
    cp=json.dumps([state['problems'].get(str(tid)),state['missing'].get(str(tid))])
    def undo():
        for k,v in zip(('problems','missing'),json.loads(cp)): state[k].pop(str(tid),None) if v is None else state[k].__setitem__(str(tid),v)
        if not had: state['done'].pop(str(tid),None)
    raw=open(loc[0],encoding='utf-8').read() if loc else None
    page=fetch.thread(tid,force=FORCE); new=heading(page)
    if new and new!=t and U.wanted(new): t=new
    force,fetch.thread=fetch.thread,lambda i,force=False:page      # opslaget er lige hentet
    try: ok=U.take(f,tid,t,True)
    finally: fetch.thread=force
    if not ok:
        undo()
        state['titles'][str(tid)][1]=state['titles'][str(tid)][1] if not old else t
        if old: held[str(tid)]=[str(D.date.today()),t,'no readable result any more, or the stage belongs to another post']; return 'held'
        return 'none'
    now=json.loads(json.dumps(state['touched'])); nw=stage(now)
    if old:
        n=lambda s:max([len(x['rows']) for k,x in s['tables'].items() if k in('stage','gc','ttt')]+[0])
        if n(nw)<.5*n(old):
            if now!=list(loc):      # skal ikke efterlade en halv kopi et andet sted
                q=json.load(open(now[0],encoding='utf-8')); q['stages'].pop(now[1],None); U.save(now[0],q) if q['stages'] else os.remove(now[0])
            open(loc[0],'w',encoding='utf-8').write(raw); undo(); held[str(tid)]=[str(D.date.today()),t,f'{n(old)} rows before, {n(nw)} now']; return 'held'
        if list(loc)!=now:          # titlen er rettet: etapen hører til et andet sted
            q=json.load(open(loc[0],encoding='utf-8'))
            if q['stages'].get(loc[1],{}).get('tid')==tid: q['stages'].pop(loc[1]); U.save(loc[0],q) if q['stages'] else os.remove(loc[0])
        elif all(old.get(k)==nw.get(k) for k in KEEP): 
            open(loc[0],'w',encoding='utf-8').write(raw); held.pop(str(tid),None); return 'same'
    held.pop(str(tid),None); I[tid]=tuple(now); R=json.load(open(now[0],encoding='utf-8'))
    what=diff(old,nw) if old else ['Result added']
    if old and list(loc)!=now: what.insert(0,'Post title corrected')
    log.insert(0,[str(D.date.today()),tid,f"{R['season']}-{slug(R['name'])}",R['season'],None if R.get('oneday') else now[1],R['name'],what]); print('RETTET',tid,t,what)
    return 'changed'
FORCE=True
def noted():
    """De opslag, siden har en note om, og dem uden læsbart resultat"""
    try: N={n[3] for n in json.loads(subprocess.run(['curl','-sSf','-m','60',SITE],capture_output=True).stdout) if n[3]}
    except Exception as x: print('noterne kunne ikke hentes',repr(x)[:80]); N=set()
    return N
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--noted',type=int,default=800); a.add_argument('--rest',type=int,default=150); a.add_argument('--tids',default=''); a.add_argument('--season',type=int); a=a.parse_args()
    S=U.state; C=U.load(OUT,{'seen':{},'held':{}}); log=U.load(LOG,[]); I=index(); seen=C['seen']; key=lambda t:(seen.get(str(t),''),-t)
    allt=[int(t) for t,v in S['titles'].items() if v[0] in fetch.FORUMS and U.wanted(v[1])]
    if a.tids: todo=[int(t) for t in re.findall(r'\d+',a.tids) if t in S['titles']]
    elif a.season: todo=[t for t in allt if t in I and f'/{a.season}/' in I[t][0].replace(os.sep,'/') or S['missing'].get(str(t),[0,0])[1]==a.season]
    else:
        N=(noted()|{int(t) for t in S['missing']})&set(allt); hot={(x[3],x[2][5:]) for x in log if (D.date.today()-D.date.fromisoformat(x[0])).days<14}
        H={t for t in allt if t in I and (int(I[t][0].split(os.sep)[-2]),os.path.basename(I[t][0])[:-5]) in hot}; H=set(sorted(H,key=key)[:400])      # retter en admin ét opslag i et løb, retter han tit flere
        todo=sorted(H,key=key)+sorted(N-H,key=key)[:a.noted]+sorted(set(allt)-N-H,key=key)[:a.rest]
    n={}; bad=0
    for i,t in enumerate(todo):
        try: r=again(t,I,S,log,C['held']); bad=0
        except Exception as x:
            print('FEJL',t,repr(x)[:120]); bad+=1; r='error'
            if bad>=8: print('forummet svarer ikke; stopper'); break
        n[r]=n.get(r,0)+1
        if r!='error': seen[str(t)]=D.datetime.now().strftime('%Y-%m-%dT%H:%M')
        if i%50==49: S.pop('touched',None); U.save('data/state.json',S); U.save(OUT,C); U.save(LOG,log[:2000])
    S.pop('touched',None); U.save('data/state.json',S); U.save(OUT,C); U.save(LOG,log[:2000]); print(len(todo),'opslag genlæst',n)
