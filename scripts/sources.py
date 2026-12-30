"""Finder og henter selv sæsonens grunddata fra annonce-forummet (70) og forummene med løbsprofiler.
  python scripts/sources.py                 natlig kørsel: aktuel sæson + nye sæsoner
  python scripts/sources.py --season 2025   hent alt for en bestemt sæson
Pr. sæson: ryttere+managere (<år>.json), kalender, pointskala og profiler. Nye filer kontrolleres, før de erstatter de gamle."""
import argparse,datetime as D,difflib,glob,hashlib,io,json,os,re,subprocess,sys,time,urllib.parse
sys.path.insert(0,os.path.dirname(__file__))
from fetch import _get,decode,BASE; from parse import text,slug
import html as H
ANN=70; REF='data/ref'; TMP='cache/files'
KIND={'mgr':r'teams (?:&|and) managers? list','pts':r'stat gains?, xp|points? (?:scales|system)','cal':r'calendar, goals and race|goals and calendar|20\d\d calendar\b(?! and)','db':r'pre-season db|post.?transfers? d|updated .*?(?:db|database)|season db'}
FILE={'pts':r'points?[ _%20]*scales?','cal':r'calendar','db':r'(?:DB|ManGameDB)[^/]*\.xls'}
def load(p,d=None): return json.load(open(p,encoding='utf-8')) if os.path.exists(p) else d
def save(p,o): os.makedirs(os.path.dirname(p),exist_ok=True); json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
S=load(f'{REF}/sources.json',{'threads':{},'profile_forums':{},'files':{},'log':[]})
def log(*a):
    m=' '.join(map(str,a)); print(m); S['log']=(S['log']+[f'{D.date.today()} {m}'])[-60:]
def page(u): return decode(_get(BASE+u))
def topics(forum,row=0): return [(int(a),H.unescape(b).strip()) for a,b in re.findall(r"viewthread\.php\?thread_id=(\d+)'[^>]*>([^<]+)",page(f'viewforum.php?forum_id={forum}&rowstart={row}'))]
def discover(deep=False):
    """Hvilke tråde hører til hvilken sæson?"""
    row=0
    while True:
        L=topics(ANN,row)
        for t,n in L:
            for k,rx in KIND.items():
                if not re.search(rx,n,re.I): continue
                y=re.search(r'20\d\d',n); y=int(y[0]) if y else None
                if not y:
                    m=re.search(r'#1 Posted on \d\d-\d\d-(\d{4})',text(page(f'viewthread.php?thread_id={t}')[:90000])); y=int(m[1]) if m else None
                if y: S['threads'].setdefault(str(y),{}).setdefault(k,{})[str(t)]=n
        row+=20
        if row>(1000 if deep else 20) or len(L)<15: break
    for f,n in re.findall(r"viewforum\.php\?forum_id=(\d+)'[^>]*>([^<]+)",page('index.php')):
        if m:=re.search(r'(20\d\d) race profiles',n,re.I): S['profile_forums'][m[1]]=int(f)

# ---------- filer ----------
def sheets(b):
    if b[:4]==b'PK\x03\x04':
        import openpyxl; return {w.title:[list(r) for r in w.iter_rows(values_only=True)] for w in openpyxl.load_workbook(io.BytesIO(b),data_only=True,read_only=True)}
    import xlrd; k=xlrd.open_workbook(file_contents=b)
    return {s.name:[[None if c.value=='' else int(c.value) if c.ctype==2 and c.value==int(c.value) else c.value for c in s.row(i)] for i in range(s.nrows)] for s in k.sheets()}
def head(u):
    time.sleep(1); r=subprocess.run(['curl','-sSIL','-m','30',u],capture_output=True,text=True).stdout
    return '|'.join(sorted(m.strip().lower() for m in re.findall(r'(?im)^(?:etag|last-modified|content-length):.*$',r)))
def links(tid,kind):
    x=page(f'viewthread.php?thread_id={tid}'); L=list(dict.fromkeys(H.unescape(u) for u in re.findall(r"href=['\"](https?://[^'\"\s]+?\.xls[xm]?(?:\?[^'\"]*)?)['\"]",x)))
    L=[u for u in L if '....' not in u and re.search(FILE[kind],u.split('/')[-1].replace('%20',' '),re.I) and 'statgain' not in u.lower()]
    return sorted(L,key=lambda u:-int((re.search(r'v(\d+)\.xls',u) or [0,0])[1]))      # nyeste version først
def fetch_file(y,kind):
    """Nyeste fil, hvis den er ny eller ændret siden sidst; ellers None."""
    T=S['threads'].get(str(y),{}).get(kind,{}); prio=lambda q:(0 if re.search('season db',q[1],re.I) else 1 if re.search('updated',q[1],re.I) else 2,-int(q[0]))
    for tid,_ in sorted(T.items(),key=prio):
        for u in links(tid,kind):
            d=re.sub(r'\?dl=0$','',u)+'?dl=1' if 'dropbox.com' in u else u; key=f'{y}-{kind}'; old=S['files'].get(key,{}); h=head(d)
            if old.get('url')==u and old.get('head')==h and h and not FORCE: return None
            time.sleep(1); r=subprocess.run(['curl','-sSL','-f','-m','120',d],capture_output=True)
            if r.returncode or r.stdout[:1]==b'<': log(y,kind,'kunne ikke hentes:',u); continue
            sha=hashlib.sha256(r.stdout).hexdigest()
            n=re.sub(r'[^\w.\- ()]','_',urllib.parse.unquote(u.split('?')[0].split('/')[-1])); os.makedirs(f'site/files/{y}',exist_ok=True); open(f'site/files/{y}/{n}','wb').write(r.stdout)      # kopi til siden 'Sources'
            if old.get('file') and old['file']!=f'files/{y}/{n}' and sum(f.get('file')==old['file'] for f in S['files'].values())==1 and os.path.exists('site/'+old['file']): os.remove('site/'+old['file'])
            S['files'][key]={'url':u,'head':h,'sha':sha,'tid':int(tid),'date':str(D.date.today()),'file':f'files/{y}/{n}'}
            return None if old.get('sha')==sha and not FORCE else r.stdout
    return None
# ---------- tolkning ----------
FLAG=load(f'{REF}/countries.json'); LAND={v[1].lower():k for k,v in FLAG['flags'].items()}
ALIAS={'usa':'us','great britain':'gb','united states':'us','england':'gb','czech republic':'cz','uae':'ae','south korea':'kr','korea':'kr','ivory coast':'ci','russia':'ru','macedonia':'mk','swaziland':'sz','vietnam':'vn','iran':'ir','venezuela':'ve','bolivia':'bo','tanzania':'tz','syria':'sy','moldova':'md','taiwan':'tw','brunei':'bn','laos':'la','the netherlands':'nl','holland':'nl','cape verde':'cv','curacao':'cw','dr congo':'cd','isle of man':'im','faroe islands':'fo','burkina faso':'bf','antigua':'ag'}
def nation(l):
    l=(l or '').strip().lower(); return ALIAS.get(l) or LAND.get(l)
def riders(y,b):
    X=sheets(b); R=X.get('DYN_cyclist') or max(X.values(),key=len); i=next(i for i,r in enumerate(R[:6]) if r and 'Last name' in r and 'First name' in r); h=R[i]; c={str(n).strip():j for j,n in enumerate(h) if n is not None}; tm=c[f'{y} Team']; out=[]
    for r in R[i+1:]:
        g=lambda n:r[c[n]] if n in c and c[n]<len(r) else None
        nm=f"{g('First name') or ''} {g('Last name') or ''}".strip()
        if not nm or not isinstance(g('CyclistID'),(int,float)): continue
        try: dob=f"{int(g('Year')):04d}-{int(g('Month')):02d}-{int(g('Day')):02d}" if g('Year') and g('Month') and g('Day') else None
        except (TypeError,ValueError): dob=None
        num=lambda v:int(v) if isinstance(v,(int,float)) and v>0 else None
        out.append([int(g('CyclistID')),nm,r[tm],g('Country'),dob,num(g('Height')),num(g('Weight'))])
    return out
STATS=['Flat','Mountain','MidMountain','Hill','TT','Stamina','Resistance','Recovery','Cobbles','Sprint','Acceleration','Fighter','Downhill','Prologue','OVL','Age','XP Level','XP Points','Wage']      # FL MO MM HI TT ST RS RC CB SP AC FI DH PR OVL Age XPL XPP løn
def stats(y,b):
    """{rytter: [de 14 evner, OVL, alder, XP-niveau, XP-point, løn]}; None, hvor sæsonens database ikke har tallet."""
    X=sheets(b); R=X.get('DYN_cyclist') or max(X.values(),key=len); i=next(i for i,r in enumerate(R[:6]) if r and 'Last name' in r and 'First name' in r); c={}
    for j,n in enumerate(R[i]):
        if n is not None: c.setdefault(str(n).strip(),j)
    out={}
    for r in R[i+1:]:
        g=lambda n:r[c[n]] if n in c and c[n]<len(r) else None
        nm=f"{g('First name') or ''} {g('Last name') or ''}".strip()
        if not nm: continue
        v=[g(n) if isinstance(g(n),(int,float)) else None for n in STATS]
        if not any(v[:14]): continue
        v=[None if x is None or (i<16 or i==18) and x<=0 else round(x,1) if i==14 else int(x) for i,x in enumerate(v)]; k=slug(nm)
        if k not in out or not(g(f'{y} Team') or g('Team')) in(None,'Free Agent'): out[k]=v
    return out
def loans(y,b):
    """{rytter: holdet han er lejet af}. Kolonnen hedder 'Loaned From?' (2012-13 uden 'On Loan?', 2014-15 'Loaned From?2')."""
    X=sheets(b); R=X.get('DYN_cyclist') or max(X.values(),key=len); i=next(i for i,r in enumerate(R[:6]) if r and 'Last name' in r and 'First name' in r); c={}
    for j,n in enumerate(R[i]):
        if n is not None: c.setdefault(str(n).strip(),j)
    f=next((c[n] for n in c if n.startswith('Loaned From')),None); out={}
    if f is None: return out
    for r in R[i+1:]:
        g=lambda j:str(r[j] or '').strip() if j is not None and j<len(r) else ''
        v=g(f); on=g(c.get('On Loan?')); team=g(c.get(f'{y} Team',c.get('Team')))
        if not v or v in('NOT','-','0') or 'On Loan?' in c and on.lower()!='yes': continue
        nm=f"{g(c['First name'])} {g(c['Last name'])}".strip()
        if nm: out[slug(nm)]=[v,team]
    return out
def managers(x,db=()):
    """Rækken er [evt. billede] manager(e), hold, flag, flag, år. Divisionen står som overskrift før eller inde i tabellen."""
    x=x[x.find('#1'):]; T=[]; div=None; known={slug(r[2]) for r in db if r[2]}
    F=((r'Pro ?-?Continental(?: Tour)?','PCT'),(r'Pro ?Tour','PT'),(r'Continental(?: Tour)?','CT'),(r'DEV(?:elopment)? Teams','DEV'))
    def label(t):
        t=t.strip().rstrip(':').strip()
        return next((d for rx,d in F if re.fullmatch(rx,t,re.I)),None)
    for m in re.finditer(r'<tr>((?:(?!<tr>).)*?)</tr>|<strong>([^<]{2,40})</strong>',x,re.S):
        if m[2]: div=label(H.unescape(m[2])) or div; continue
        raw=re.findall(r'<td[^>]*>(.*?)</td>',m[1],re.S); c=[text(a) for a in raw]; fl=[k for k,a in enumerate(raw) if 'flags/' in a]
        if not fl:
            if d:=next((label(t) for t in c if label(t)),None): div=d; continue
            k=next((k for k,t in enumerate(c) if k and slug(t) in known),None)     # hold uden flag
            if k is None or not c[k-1]: continue
            fl=[k+1]
        n=[t for t in c[:fl[0]] if t]
        while len(n)>2 and re.fullmatch(r'[A-Z]{3}',n[-1]) and slug(n[-2]) in known: n.pop()          # landekode i stedet for flag
        if len(n)<2 or not div or n[0].lower().startswith('manager'): continue
        f=[a.lower() for a in re.findall(r'flags/(\w+)\.(?:png|gif)',m[1])]; yr=next((int(v) for v in c[::-1] if re.fullmatch(r'20[012]\d',v)),None)
        n[-1]=re.sub(r'\s*\(HQ\)$','',n[-1]); T.append({'name':n[-1],'div':div,'managers':n[:-1] if div=='DEV' else [n[-2]],'nat':f,'since':yr})
    return list({slug(t['name']):t for t in T if slug(t['name'])}.values())
def calendar(b):
    X=sheets(b); A=next(iter(X.values())); R={}
    def cls(v):
        v=v.strip()
        for k,rx in(('GT',r'Monuments? & GTs?$|Grand Tours$'),('GT',r'Monuments$'),('PCT GTM','PCT GTM'),('CT GTM','CT GTM'),('PTHC',r'PT ?HC$'),('PT',r'PT( stage races| classics)?$'),('C2HC','C2HC$'),('HC',r'HC( \(|$)'),('C1','C1( (africa|america|asia|europe))?$'),('C2','C2( (africa|america|asia|europe))?$')):
            if re.match(rx,v,re.I): return k
    wide=max(map(len,A)); A=[r+[None]*(wide+4-len(r)) for r in A]
    for col in range(wide):
        k=None
        for r in A:
            v=r[col]
            if not isinstance(v,str): continue
            v=v.strip()
            if cls(v): k=cls(v); continue
            if re.match(r'world champ|under ?23',v,re.I): k=None; continue
            if not k or re.match(r'band \d',v,re.I) or len(v)<4: continue
            land=r[col+1] if isinstance(r[col+1],str) else None; n=next((x for x in r[col+1:col+4] if isinstance(x,(int,float))),None)
            if k!='GT' and n is None and not land: continue
            gt=re.search(r"Tour de France|Giro d.?Italia|Vuelta a Esp",v); k2=('GT' if gt else 'Monument') if k=='GT' else k
            R.setdefault(slug(v),{'name':v,'cls':k2,'land':land,'nat':nation(land),'n':21 if k2=='GT' else int(n or 2)})
    M={'j':1,'f':2,'m':3,'a':4,'my':5,'jn':6,'jl':7,'au':8,'s':9,'o':10,'n':11,'d':12}
    for t,C in X.items():
        if t.lower() not in M: continue
        for i,r in enumerate(C):
            for j,v in enumerate(r[1:],1):
                if not isinstance(v,str) or re.fullmatch(r'\s*\d+ stages?\s*',v,re.I): continue
                k=slug(v); k=k if k in R else next(iter(difflib.get_close_matches(k,R,1,.8)),None)
                if not k or 'date' in R[k]: continue
                R[k]['date']=[M[t.lower()],i+1]; b2=C[i+1][j] if i+1<len(C) and j<len(C[i+1]) else None
                if isinstance(b2,str) and (g:=re.match(r'\s*(\d+) stages?',b2,re.I)): R[k]['stages']=int(g[1])
    for r in R.values(): r.setdefault('stages',r['n'] if r['n']>2 else None)
    return sorted(R.values(),key=lambda r:r.get('date',[99,0]))
def scales(b):
    key={'Stage Race GC':'gc','Stage Race Stages':'stage','One Day Races':'day','KoM and Points':'jersey','Young Rider':'youth','Teams Classification':'teams','TTT':'ttt'}; out={}
    for n,R in sheets(b).items():
        if n not in key: continue
        i=next(i for i,r in enumerate(R) if r and str(r[0]).strip()=='Position'); cols=[(j,re.sub('^PT HC$','PTHC',str(c).strip())) for j,c in enumerate(R[i]) if j and c]; T={c:{'pos':[],'lead':[],'over':[]} for _,c in cols}
        for r in R[i+1:]:
            k=str(r[0] if r and r[0] is not None else '').strip()
            if not k or not re.match(r'\d|>|.*(leader|2nd|3rd|4th|5th)',k,re.I): break
            for j,c in cols:
                v=r[j] if j<len(r) and isinstance(r[j],(int,float)) else 0
                if k.isdigit(): T[c]['pos'].append(v)
                elif k[0].isdigit() and '-' in k: T[c]['over'].append([int(re.split(r'\D+',k)[1]),v])
                elif k[0]=='>': T[c]['over'].append([9999,v])
                else: T[c]['lead'].append(v)
        out[key[n]]=T
    return out
def put(path,new,old,n,minimum,name):
    """Skriv kun, hvis den nye fil ser hel ud."""
    if n(new)<max(minimum,.8*(n(old) if old else 0)): log('AFVIST',name,': kun',n(new),'poster mod før',n(old) if old else 0); return False
    if new==old: return False
    save(path,new); log('opdateret',name,':',n(new),'poster'); return True
def season(y):
    for k,fn,path,cnt,mi in(('cal',calendar,f'{REF}/calendar-{y}.json',len,60),('pts',scales,f'{REF}/points-{y}.json',len,7)):
        try:
            if b:=fetch_file(y,k): put(path,fn(b),load(path),cnt,mi,f'{y} {k}')
        except Exception as e: log('FEJL',y,k,repr(e)[:160])
    p=f'{REF}/{y}.json'; R=load(p,{'riders':[],'teams':[]}); new=dict(R)
    try:
        if b:=fetch_file(y,'db'):
            new['riders']=riders(y,b); save(f'{REF}/stats-{y}.json',stats(y,b)); save(f'{REF}/loans-{y}.json',loans(y,b))
    except Exception as e: log('FEJL',y,'db',repr(e)[:160])
    try:
        for t in sorted(S['threads'].get(str(y),{}).get('mgr',{}),key=int,reverse=True)[:1]:
            T=managers(page(f'viewthread.php?thread_id={t}'),new['riders'])
            if len(T)>=max(20,.8*len(R['teams'])): new['teams']=T
            else: log('AFVIST',y,'managere: kun',len(T))
    except Exception as e: log('FEJL',y,'managere',repr(e)[:160])
    if new['riders']: put(p,new,R if R['riders'] else None,lambda r:len(r['riders']),500,f'{y} ryttere og managere')
# ---------- løbsprofiler ----------
def profiles(y,recheck=()):
    from PIL import Image
    f=S['profile_forums'].get(str(y)); cal={slug(r['name']):r for r in load(f'{REF}/calendar-{y}.json',[])}
    if not f or not cal: return
    P=load(f'{REF}/profiles-{y}.json',{}); row=0; seen=set()
    if set(cal)<=set(P) and not recheck: return
    while True:
        L=[q for q in topics(f,row) if q[0] not in seen]
        if not L: break
        for t,n in L:
            seen.add(t); m=re.sub(r'^\s*\[[^\]]*\]\s*','',n); k=slug(m); k=k if k in cal else next(iter(difflib.get_close_matches(k,cal,1,.8)),None)
            if not k or k in P and k not in recheck: continue
            x=page(f'viewthread.php?thread_id={t}'); U=list(dict.fromkeys(H.unescape(u) for u in re.findall(r"<img[^>]+src='([^']+)'",x) if re.search(r'/profiles?/',u,re.I)))
            if not U or k in P and P[k]['src']==U: continue
            i=0
            try:
                ims=[]
                for u in U:
                    time.sleep(1); r=subprocess.run(['curl','-sSL','-f','-m','60',u.replace(' ','%20')],capture_output=True); ims.append(Image.open(io.BytesIO(r.stdout)).convert('RGB'))
                want=cal[k]['stages'] or 1; cut=[max(1,round(im.size[1]/(im.size[0]*.3165))) for im in ims]
                if sum(cut)!=want and len(ims)<want and max(im.size[1]/im.size[0] for im in ims)>.4: H0=sum(im.size[1]/im.size[0] for im in ims); cut=[max(1,round(want*im.size[1]/im.size[0]/H0)) for im in ims]      # ældre billeder har smallere striber
                for im,c in zip(ims,cut):
                    w,h=im.size
                    for j in range(c):
                        i+=1; os.makedirs(f'site/profiles/{y}',exist_ok=True); im.crop((0,round(j*h/c),w,round((j+1)*h/c))).save(f'site/profiles/{y}/{k}-{i}.webp',quality=72,method=6)
            except Exception as e: log('FEJL profil',y,n,repr(e)[:120]); continue
            want=cal[k]['stages'] or (1 if i==1 else i)
            if i!=want: log('OBS profil',y,n,':',i,'billeder,',want,'etaper i kalenderen')
            km=load(f'{REF}/lengths.json',{}); save(f'{REF}/lengths.json',{q:v for q,v in km.items() if not re.fullmatch(re.escape(f'{y}/{k}-')+r'\d+',q)})      # nye billeder læses igen
            P[k]={'n':i,'src':U,'tid':t}; save(f'{REF}/profiles-{y}.json',P)
        row+=20
    miss=[cal[k]['name'] for k in cal if k not in P]; log('profiler',y,':',len(P),'løb',('mangler '+', '.join(miss[:8])) if miss else '')
if __name__=='__main__':
    a=argparse.ArgumentParser(); a.add_argument('--season',type=int); a.add_argument('--deep',action='store_true'); a.add_argument('--force',action='store_true'); a=a.parse_args(); FORCE=a.force
    discover(a.deep)
    if a.season: Y=[a.season]
    else:
        cur=max(int(p[-9:-5]) for p in glob.glob(f'{REF}/2*.json')); Y=[y for y in map(int,S['threads']) if y>=cur]
    for y in sorted(Y):
        season(y); ran={slug(json.load(open(p,encoding='utf-8'))['name']) for p in glob.glob(f'data/results/{y}/*.json')}
        nxt=[slug(r['name']) for r in load(f'{REF}/calendar-{y}.json',[]) if slug(r['name']) not in ran][:3]
        profiles(y,recheck=nxt)
    save(f'{REF}/sources.json',S)
