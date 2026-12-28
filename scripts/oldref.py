"""Grunddata for 2007-2013, hvor forummet ikke har databasefiler: ryttere fra DB_Archive (2009-) eller holdarkivet (tråd 15666),
hold og managers fra holdarkivet og sejrslisten, og for 2013 pointskala (26177) og kalendere (25828, 25809, 25841, 25849) fra forummets opslag."""
import json,re,html,sys,collections as C,difflib
sys.path.insert(0,'scripts'); from parse import slug; from fetch import decode; from sources import nation
save=lambda p,o:json.dump(o,open(p,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
def lines(t):
    b=decode(open(f'/tmp/ref/{t}.html','rb').read()); b=b[b.find('forum_breadcrumbs'):]; b=b[:b.find('#2')]
    b=re.sub(r"<img[^>]*?flags/(\w\w)\.(png|gif)[^>]*>",r' ¤\1 ',b,flags=re.I); b=re.sub(r'</t[dh]>','|',b); b=re.sub(r'<br ?/?>|</tr>|</div>|</p>','\n',b)
    return [re.sub(r'\s+',' ',x).strip() for x in html.unescape(re.sub('<[^>]+>','',b)).split('\n')]
if 'scale' in sys.argv:
    S={}; sec=None; cols=None
    for x in lines(26177):
        k=next((v for a,v in (('Stage Race GC','gc'),('Stage Race Stages','stage'),('One Day Races','day'),('KoM and Points','jersey'),('Young Rider','youth'),('Teams Classification','teams'),('TTTs','ttt')) if x==a),None)
        if k: sec=k; continue
        c=[q.strip() for q in x.split('|')]
        while c and not c[-1]: c.pop()
        if c and c[0]=='Position': cols=c[1:]; S[sec]={n:{'pos':[],'lead':[],'over':[]} for n in cols}; continue
        if not sec or not cols or len(c)<2: continue
        for n,v in zip(cols,(c[1:]+['']*9)[:len(cols)]):
            v=float(v) if re.fullmatch(r'[\d.]+',v) else 0; v=int(v)
            T=S[sec][n]
            if re.search('leader|2nd|3rd|4th|5th',c[0],re.I): T['lead'].append(v)
            elif c[0].isdigit(): T['pos'].append(v)
            elif m:=re.search(r'(\d+)$',c[0]): T['over'].append([9999 if c[0][0]=='>' else int(m[1]),v])
    O=json.load(open('data/ref/points-2015.json')); print({k:list(v) for k,v in S.items()})
    for k in S:
        for n in S[k]:
            a,b=S[k][n],O[k].get(n)
            if b and (a['pos'],a['lead'],a['over'])!=(b['pos'],b['lead'],b['over']):
                z=lambda L:[q for q in L if q]; 
                if any(z(a[q])!=z(b[q]) for q in('pos','lead')): print('forskel fra 2015',k,n,a['pos'][:12],b['pos'][:12],a['lead'],b['lead'])
                elif [q for q in a['over'] if q[1]]!=[q for q in b['over'] if q[1]]: print('over',k,n,a['over'],b['over'])
    save('data/ref/points-2013.json',S)
if 'cal' in sys.argv:
    M={m:i for i,m in enumerate('january february march april may june july august september october november december'.split(),1)}; R=[]
    for t,cls in((25828,'PT'),(25809,'HC'),(25841,'C1'),(25849,'C2')):
        n=0
        for x in lines(t):
            c=[q.strip() for q in x.split('|')]; date=st=None
            if cls in('PT','HC'):
                m=re.match(r'(\d+)\w\w(?: (\w+))? - (\d+)\w\w (\w+)$|(\d+)\w\w (\w+)$',c[0])
                if not m or len(c)<3: continue
                fl,name=c[1],c[2]
                if m[5]: date=[M[m[6].lower()],int(m[5])]; st=1
                else:
                    import datetime as D
                    a=D.date(2013,M[(m[2] or m[4]).lower()],int(m[1])); b=D.date(2013,M[m[4].lower()],int(m[3])); date=[a.month,a.day]; st=(b-a).days+1
            else:
                if not(len(c)>=2 and (c[0].startswith('¤') or 'Duo Time Trial' in c[1])): continue
                fl,name=c[0],c[1]
            g=re.search('Tour de France|Giro d.Italia|Vuelta a Esp',name); mon=re.search('San Remo|Ronde van Vl|Paris - Roub|Liege|Lombardia',name) and cls=='PT'
            nat=(re.findall(r'¤(\w\w)',fl) or [None])[0]; R.append({'name':name,'cls':'GT' if g else 'Monument' if mon else cls,'land':None,'nat':nat and nat.lower(),'n':21 if g else st or 2,**({'date':date} if date else {}),'stages':21 if g else st if st and st>1 else None}); n+=1
        print(t,cls,n)
    # Løb, der blev udskiftet eller fik et andet navn efter kalenderen kom: samme forum, samme kategori, én til én
    NEW={'Seine - Marne - Seine':('Great Ocean Road Classic','au'),'Giro del Piemonte':('Strade Bianche','it'),'Husqvarna Classic':('Scandinavia Open Road Race','se'),'Morocco Hill Race':('Challenge Phosphatier','ma'),
         'Ljublana - Zagreb':('Zagreb - Ljubljana','hr'),'Nespruit Classic':('Nelspruit Classic','za'),'Isle of Man TT':('Isle of Man ITT','im'),'Grand Prix Sudkarnten':('GP Sudkarnten','at'),'Duo Time Trial (Location to be determined)':('Duo Differdange','lu')}
    for r in R:
        if r['name'] in NEW: r['name'],r['nat']=NEW[r['name']]
    save('data/ref/calendar-2013.json',sorted(R,key=lambda r:r.get('date',[99,0])))
if 'teams' in sys.argv:
    A=json.load(open('/tmp/archive.json')); W=json.load(open('/tmp/wlteams.json')); I2={v:k for k,v in json.load(open('data/ref/countries.json'))['ioc'].items()}
    db={y:json.load(open(f'/tmp/dba/{y}.json')) for y in range(2009,2025)}; by={}
    for y in range(2024,2008,-1):
        for r in db[y]: by[slug(r[1])]=r
    ids={r[0]:r for y in range(2010,2025) for r in db[y]}
    B=lambda d:'%04d-%02d-%02d'%(d[2],d[1],d[0]) if d and all(isinstance(q,int) for q in d) and d[2]>1900 else None
    for y in range(2007,2014):
        arc=[t for t in A if t['season']==y]; T=[]
        for w in W:
            if w[0]!=y: continue
            n=str(w[3]).replace('&#39;',"'"); d={'PT':'PT','PCT':'PCT','CT':'CT','CTD2':'CT','CTD3':'CT','Mini':'DEV'}[w[1]]
            T.append({'name':n,'div':d,'managers':[m for m in re.split(r' & |/',str(w[5] or '')) if m and m!='None'],'nat':[],'since':None})
        R={}
        for r in db.get(y,[]):
            c=r[4] or (ids.get(r[0]) or by.get(slug(r[1])) or [0]*5)[4]; R[slug(r[1])]=[r[0],r[1],r[2] if y>2009 else 'Free Agent',c or None,B(r[5]),None,None]
        for t in arc:
            for n,fl,tag in t['riders']:
                k=slug(n); e=by.get(k); x=R.get(k)
                if x is None: R[k]=x=[e[0] if e else None,n,t['name'],None,B(e[5]) if e else None,None,None]
                elif y<2010 or x[2] in('Free Agent',None): x[2]=t['name']
                x[3]=x[3] or I2.get(fl.lower()) or (e and e[4])
        names={slug(t['name']) for t in T}; print(y,len(T),'hold',len(R),'ryttere, uden land',sum(not r[3] for r in R.values()),'arkivhold ikke på listen',[t['name'] for t in arc if slug(t['name']) not in names][:40])
        save(f'data/ref/{y}.json',{'riders':list(R.values()),'teams':T})
