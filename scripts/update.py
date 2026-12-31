"""Finder nye resultattråde og gemmer dem i data/results/<sæson>/<løb>.json.
  python scripts/update.py                   daglig kørsel: forsiden af de tre delfora
  python scripts/update.py --backfill 60     hent højst 60 ældre tråde og fortsæt, hvor sidste kørsel slap"""
import argparse,datetime as D,difflib,glob,json,os,re,sys,zlib
sys.path.insert(0,os.path.dirname(__file__))
import fetch; from parse import parse,title,slug,stage_type,race_class
def load(p,d): return json.load(open(p,encoding='utf-8')) if os.path.exists(p) else d
def save(p,o):
    os.makedirs(os.path.dirname(p) or '.',exist_ok=True)
    json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
crc=lambda x:zlib.crc32(json.dumps(x,ensure_ascii=False,sort_keys=True).encode())
cfg=load('config.json',{}); alias=load('aliases.json',{}); state=load('data/state.json',{'done':{},'cursor':{},'problems':{}})
def season(tid,posted=None):
    """Sæsonen skifter i den lange pause efter Giro di Lombardia: over 30 dage efter, og med et senere tråd-id."""
    s=[y for t,y in cfg['season_starts'] if tid>=t]
    if not s: return None
    y=max(s); L=load(f'data/results/{y}/giro-di-lombardia.json',None)
    if posted and L:
        l=L['stages']['1']
        if tid>l['tid'] and (D.date.fromisoformat(posted)-D.date.fromisoformat(l['posted'])).days>30:
            y+=1; cfg['season_starts'].append([tid,y]); json.dump(cfg,open('config.json','w',encoding='utf-8'),ensure_ascii=False,indent=2); print('NY SÆSON',y,'fra tråd',tid)
    return y
def wanted(t):
    if re.search(r'rankings? archive|at a glance|^pt rankings',t,re.I): return False
    n,_=title(t); s=slug(alias['races'].get(n,n))
    return not(cfg['only_races'] and s not in cfg['only_races'])
NAMES=load('data/ref/race-names.json',{}); OLDN=load('data/ref/old-names.json',{})      # titler 2007-2012, hvor der ingen kalender er at rette efter
KNOWN={slug(r['name']) for p in glob.glob('data/ref/calendar-*.json') for r in load(p,[])}      # rigtige løb fra andre sæsoner er ikke stavefejl
def canon(name,y):
    """Løbets navn efter sæsonens kalender, så stavefejl i trådtitler ikke giver to løb."""
    if y<2013: name=OLDN.get(slug(name),name)
    c={slug(r['name']):r['name'] for r in load(f'data/ref/calendar-{y}.json',[])}; s=slug(name)
    if not c or s in c or s in NAMES.values() or s in KNOWN and s not in NAMES: return name
    line=lambda k:NAMES.get(k,k); L=[k for k in c if line(k)==line(s)] or [k for k in c if sorted(k.replace('-of-','-').split('-'))==sorted(s.replace('-of-','-').split('-'))] or [k for k in c if len(s)>8 and k.startswith(s)] or difflib.get_close_matches(s,c,1,.8)
    return c[L[0]] if L else name
def take(forum,tid,t,again=False):
    """again: opslaget er læst før (recheck.py). Så må det hverken fjerne et resultat eller overtage en anden tråds etape."""
    name,st=title(t); name=alias['races'].get(name,name)
    if season(tid) is None: return False
    state.setdefault('titles',{})[str(tid)]=[forum,t]
    page=fetch.thread(tid,force=str(tid) in state['done']); posted,tables,warn=parse(page,st=='final')
    if (pa:=load('data/ref/patches.json',{}).get(str(tid))) and pa['from'] in tables and pa.get('base') in(None,crc(tables[pa['from']])):      # er opslaget rettet siden, bruges det rettede
        old=tables.pop(pa['from']); tables[pa['to']]={**old,'lead':None,'rows':pa['top']+([] if pa.get('replace') else old['rows'])}
    if not {'stage','gc','ttt'}&set(tables) and (more:=fetch.rest(tid,page,str(tid) in state['done'])): posted,tables,warn=parse(page+more,st=='final')
    if tables and (not {'gc','points','youth'}<=set(tables) if st is not None else len(tables.get('stage',{'rows':[]})['rows'])<60) and (more:=fetch.rest(tid,page,str(tid) in state['done'])):      # resten af stillingerne kan stå i et svar på side 2
        q=parse(page+more,st=='final')
        if (set(q[1])>set(tables) or st is None and set(q[1])>=set(tables)) and all(len(q[1][k]['rows'])>=len(tables[k]['rows']) for k in tables if k!='otl'): posted,tables,warn=q
    y=season(tid,posted)
    if again and not {'stage','gc','ttt'}&set(tables): return False
    if not {'stage','gc','ttt'}&set(tables):
        state['problems'][str(tid)]=[t,'ingen læsbar resultattabel']
        if not re.search(r'preview|rankings?\b',t,re.I) and st!='final': state.setdefault('missing',{})[str(tid)]=[canon(name,y),y,st,forum,posted]      # etapen vises på siden med link til opslaget
        return True
    name=canon(name,y); p=f'data/results/{y}/{slug(name)}.json'
    race=load(p,{'name':name,'season':y,'cat':fetch.FORUMS[forum],'stages':{}})
    otl=tables.pop('otl',None)
    if st is None: tables={k:t for k,t in tables.items() if k in('stage','gc','ttt')}      # endagsløb har ingen trøjer; andre tabeller er ranglister
    for tb in tables.values():
        for r in tb['rows']:
            if len(r)==4: r[1]=alias['riders'].get(r[1],r[1]); r[2]=alias['teams'].get(r[2],r[2])
            else: r[1]=alias['teams'].get(r[1],r[1])
    for r in otl or []:
        if len(r)>1: r[0]=alias['riders'].get(r[0],r[0]); r[1]=alias['teams'].get(r[1],r[1])
    if st is not None:                                       # etapeløb: ukendte tider sættes til gruppen foran
        for k in('stage','gc'):
            g=0
            for r in tables.get(k,{'rows':[]})['rows']:
                if tables[k].get('lead') is not None and r[3] is None: r[3]=g
                g=r[3]
    if isinstance(st,int) and st>1 and {'stage','gc'}<=set(tables) and ((tables['gc'].get('lead') or 0)>3600 or tables['gc'].get('lead') and (tables['stage'].get('lead') or 0)>32400) and (tables['stage'].get('lead') or 0)>1.5*tables['gc']['lead']:
        tables['stage'],tables['gc']=tables['gc'],tables['stage']; warn.append('etape og samlet stilling stod i omvendt rækkefølge')
    if isinstance(st,int) and st>1 and 'stage' in tables and 'gc' not in tables and (tables['stage'].get('lead') or 0)>32400: tables['gc']=tables.pop('stage')      # ingen etape varer ni timer
    if st=='final':
        g=tables.pop('stage',None)
        if g and 'gc' not in tables: tables['gc']=g
    if 'gc' in tables and not {'stage','ttt'}&set(tables) and st in(None,0,1):      # én fælles tabel: første etape er også den samlede stilling
        tables['stage']=json.loads(json.dumps(tables['gc']))
    if st is None and 'gc' in tables and 'stage' in tables and (not tables['gc'].get('lead') or tables['gc']['lead']<=(tables['stage'].get('lead') or 0) or len(tables['gc']['rows'])<.9*len(tables['stage']['rows'])): del tables['gc']
    if st is None and 'gc' in tables: tables['stage']=tables.pop('gc')                # f.eks. en enkeltstart over to dage: det samlede resultat tæller
    key='1' if st is None else str(st)
    old=race['stages'].get(key)
    if again and old and old['tid']!=tid: return False
    if old and old['tid']!=tid: warn.append(f'etape {key} findes allerede fra tråd {old["tid"]}')
    race['oneday']=st is None
    if c:=race_class(page): race['class']=c
    race['stages'][key]={'tid':tid,'posted':posted,'type':stage_type(tables),'tables':tables,**({'otl':otl} if otl else {})}
    state['touched']=[p,key]; save(p,race); state['done'].setdefault(str(tid),D.date.today().isoformat())
    state.setdefault('missing',{}).pop(str(tid),None)
    if warn: state['problems'][str(tid)]=[t,*warn]
    else: state['problems'].pop(str(tid),None)
    print('gemt',tid,t,'|',len(tables),'tabeller',*warn[:3],f'(+{len(warn)-3} advarsler)' if len(warn)>3 else '',sep='  '); return True
def recent(tid):
    d=state['done'].get(str(tid)); return d and (D.date.today()-D.date.fromisoformat(d)).days<cfg['recheck_days'] and tid in newest
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--backfill',type=int,default=0); a.add_argument('--reparse',action='store_true'); a=a.parse_args()
    if state.get('scope')!=cfg['only_races']: state['scope']=cfg['only_races']; state['cursor']={}   # nyt udvalg: begynd forfra
    if a.reparse:      # tolk alle allerede hentede tråde igen (uden at spørge efter nye)
        import shutil; T=state['titles']; keep=state['done']; state['done']={}; state['problems']={}; state['missing']={}; shutil.rmtree('data/results',ignore_errors=True)
        for t in sorted(T,key=int): take(T[t][0],int(t),T[t][1])
        state['done']=keep; save('data/state.json',state); sys.exit()
    n=0; newest=set(); limit=a.backfill or cfg['daily_max_threads']
    for f in cfg['forums']:
        row=state['cursor'].get(str(f),0) if a.backfill else 0; empty=0
        while n<limit:
            L=[q for q in fetch.listing(f,row) if wanted(q[1])and season(q[0])]
            if not a.backfill and row==0: newest={t for t,_ in L}
            new=[q for q in L if str(q[0]) not in state['done'] and str(q[0]) not in state['problems']]
            again=[q for q in L if q not in new and recent(q[0])] if not a.backfill else []
            full=True
            for t,ti in sorted(new,reverse=bool(a.backfill))+again:     # nyeste sidst, så sæsonskift opdages i rækkefølge
                if n>=limit: full=False; break
                n+=bool(take(f,t,ti))
            save('data/state.json',state)
            if not full: break
            if a.backfill:
                row+=20; empty=0 if L else empty+1; state['cursor'][str(f)]=max(0,row-20)
                if empty>=6: break
            elif not new or row>=60: break
            else: row+=20
        state.pop('touched',None); save('data/state.json',state)
    # Månedligt livstegn, så GitHub ikke slår den daglige kørsel fra mellem to sæsoner.
    open('data/last-run.txt','w').write(D.date.today().strftime('%Y-%m'))
    print(n,'tråde behandlet,',len(state['problems']),'til gennemsyn')
