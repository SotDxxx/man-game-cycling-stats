"""Forsidens tre seneste resultater med top 3 og en kort nyhed om hvert løb.
Alt regnes ud fra sidens egne resultater. [[r|nøgle|navn]] = rytter, [[l|adresse|tekst]] = link; app.js laver dem til links."""
import json
ORD=['','first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth']
o=lambda n:ORD[n] if n<len(ORD) else f"{n}{'th' if 10<n%100<14 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
num=lambda n:['no','one','two','three','four','five','six','seven','eight','nine','ten'][n] if n<11 else str(n)
gap=lambda g:f"{g} second{'s'*(g!=1)}" if g<60 else f'{g//3600}:{g//60%60:02}:{g%60:02}' if g>=3600 else f'{g//60}:{g%60:02}'
ser=lambda L:', '.join(L[:-1])+' and '+L[-1] if len(L)>1 else L[0]
the=lambda c:('the ' if c.startswith(('Netherlands','Philippines','United','Czech','Dominican','Bahamas','Maldives')) else '')+c
iswin=lambda q:q[3]==1 and q[7]!='TTT' and (q[1] in('day','gc') or isinstance(q[1],int))
DIVS={'PT':'Pro Tour','PCT':'Pro Continental Tour','CT':'Continental Tour'}
def make(items,races,riders,ex,FL,load,nat,extra=(),teams={},mark={}):
    import collections as C
    now=max(r['season'] for r in races); NATW=C.defaultdict(C.Counter); SW=C.Counter(); TW=C.Counter(); SP=C.defaultdict(C.Counter); usedf=C.Counter(); SEAS={r['id']:r['season'] for r in races}
    for k,r in riders.items():
        for q in r['res']:
            if iswin(q):
                if c:=nat(k): NATW[c][k]+=1
                if SEAS.get(q[0])==now: TW[q[6]]+=1
                if int(q[0][:4])==now: SW[k]+=1
        t=r['teams'].get(str(now)); d=next((v.get('div') for v in teams.values() if t and v['season']==now and v['name']==t[0]),None) if r['pts'].get(str(now)) else None
        if d in DIVS: SP[d][k]=r['pts'][str(now)]
    RI={r['id']:r for r in [*races,*extra]}; BY={}
    for r in races: BY.setdefault(r['line'],[]).append(r)
    def one(f,used):
        rid,n=f[0],f[5]; m=RI[rid]; D=load(rid); S=D['stages']; i=next(i for i,s in enumerate(S) if s['n']==n); s=S[i]; T=s['t']; ttt=s['type']=='TTT' or (not T.get('stage') and bool(T.get('ttt'))) or 'TTT' in m['name']; t=(T.get('ttt') if ttt else None) or T.get('stage') or T.get('ttt') or {'rows':[]}; byteam=ttt and bool(T.get('ttt'))
        P=lambda a:[*D['riders'][a[1]],*D['teamlist'][a[2]][:2]]
        if byteam: top=[[a[0],None,None,None,*D['teamlist'][a[1]][:3],a[2]] for a in t['rows'][:3]]
        elif ttt:                                        # kun rytterne er opgivet: første mand på hvert hold
            top=[]
            for a in t['rows']:
                if len(top)<3 and all(D['teamlist'][a[2]][0]!=q[4] for q in top): top.append([len(top)+1,None,None,None,*D['teamlist'][a[2]][:3],a[3]])
        else: top=[[a[0],*D['riders'][a[1]],*D['teamlist'][a[2]][:3],a[3]] for a in t['rows'][:3]]
        last=m['done'] and not m['oneday'] and not any(q['n']!='final' for q in S[i+1:]); G=next((q['t']['gc']['rows'] for q in (reversed(S) if last else [s]) if q['t'].get('gc',{}).get('rows')),[]) if not m['oneday'] else []
        gl=next((q['t']['gc'].get('lead') for q in (reversed(S) if last else [s]) if q['t'].get('gc',{}).get('rows')),None) if not m['oneday'] else None
        gc=[[a[0],*D['riders'][a[1]],a[3],*D['teamlist'][a[2]][:2]] for a in G[:3]]
        out={'id':rid,'name':m['name'],'nat':m['nat'],'cat':m['cat'],'season':m['season'],'n':None if m['oneday'] else n,'date':s['date'],'i':i+1,'type':s['type'],'lead':t.get('lead'),'top':top,'gc':gc,'gl':gl,'last':last}
        F=[]; add=lambda sc,kind,h,b='':F.append((sc-(35 if kind in used else 0),kind,h,b)); race=f"[[l|race--{rid}|{m['name']}]]"
        if not top or top[0][0]!=1: return {**out,'news':None}
        if ttt: return {**out,'news':[f"{top[0][5]} wins {'the team time trial in ' if not m['oneday'] else ''}{race}",(f"[[r|{gc[0][1]}|{gc[0][2]}]] is the overall leader." if gc and not last else f"It is victory number {TW[top[0][4]]} of the season for the team." if TW[top[0][4]]>1 and m['season']==now else '')]}
        w,wn,wc=top[0][1:4]; team=top[0][5]; W=f'[[r|{w}|{wn}]]'; sec=f'[[r|{top[1][1]}|{top[1][2]}]]' if len(top)>1 else ''; g=top[1][7] if len(top)>1 else 0; pos={D['riders'][a[1]][0]:a[0] for a in t['rows']}
        when=lambda q:(RI[q[0]]['season'],q[2] or ''); here=(m['season'],s['date'] or '9'); R=[q for q in riders[w]['res'] if q[0] in RI and (when(q)<=here if q[0] not in ex else iswin(q) and (RI[q[0]]['season']<m['season'] or RI[q[0]]['season']==m['season'] and (q[2] or '9')<=(f[12] or ''))) and not(q[0]==rid and q[1]=='gc')]; wins=[q for q in R if iswin(q)]; me=lambda q:q[0]==rid and q[1]==('day' if m['oneday'] else n)
        prev=[q for q in wins if not me(q)]; old=sorted([r for r in BY[m['line']] if r['season']<m['season'] and r.get('gc') and r['gc'][0]],key=lambda r:-r['season']); ly=next((r for r in old if r['season']==m['season']-1),None); teamres=[q for q in S and t['rows'][:3]]; same=len(teamres)>2 and len({a[2] for a in teamres})==1
        beat=''                                          # sidste års vinder
        if ly and m['oneday'] and ly['gc'][0]!=w and ly['gc'][0] in pos:
            L=f"[[r|{ly['gc'][0]}|{ly['gc'][1]}]]"; p=pos[ly['gc'][0]]; beat=f"ahead of last year's winner {L}" if p==2 else f"with last year's winner {L} in {o(p)} place" if p<=10 else f", while last year's winner {L} finishes {o(p)}"
        elif ly and ly['gc'][0]==w and m['oneday']: beat='and he won last year too'
        season=[q for q in wins if RI[q[0]]['season']==m['season']]; first=not prev
        pg=next((q['t']['gc']['rows'] for q in reversed(S[:i]) if q['t'].get('gc',{}).get('rows')),[]) if not m['oneday'] else []; eff=''
        if G and not last:                               # hvad etapen betyder for den samlede stilling
            L=lambda a:f"[[r|{D['riders'][a[1]][0]}|{D['riders'][a[1]][1]}]]"; a=next((a for a in G if D['riders'][a[1]][0]==w),None); b=next((a for a in pg if D['riders'][a[1]][0]==w),None)
            if a and a[0]==1 and a is G[0] and len(G)>1:
                lead=G[1][3] or 0; was=(pg[1][3] or 0) if len(pg)>1 and pg[0][1]==a[1] else None
                eff=f"He extends his overall lead from {gap(was)} to {gap(lead)}, with {L(G[1])} in second place" if was is not None and lead>was+2 else f"He keeps the overall lead, {gap(lead)} ahead of {L(G[1])}" if was is not None and lead else f"He now leads {L(G[1])} by {gap(lead)} overall" if lead else f"He is also the overall leader, on the same time as {L(G[1])}"
            elif a and a[0]<=10 and a[3] is not None: eff=(f"He moves up from {o(b[0])} to {o(a[0])} place overall" if b and b[0]>a[0] else f"He is {o(a[0])} overall")+(f", {gap(a[3])} behind {L(G[0])}" if a[3] else f", on the same time as {L(G[0])}")
        ST=[]; c0=wc; nn=NATW[c0][w] if c0 else 0; nr=1+sum(v>nn for v in NATW[c0].values()) if c0 else 0; nt=sum(v==nn for v in NATW[c0].values())-1 if c0 else 0; land=the(FL[c0][1]) if c0 else ''; NL=f'[[l|nation--{c0}|{land}]]'
        if m['season']==now:
            if nn>=5 and nr<=5: ST.append((9-nr,'nat',f"With {nn} victories he {'is the most winning rider' if nr==1 and not nt else ('shares ' if nt else 'is in ')+o(nr)+' place among the most winning riders'} from {NL} since 2007"))
            k=SW[w]; r1=1+sum(v>k for v in SW.values())
            if k>=3 and r1<=8: ST.append((7.5,'sw',f"It is his {o(k)} victory of the season, and "+('nobody has won more' if r1==1 else f"only {num(r1-1)} rider{'s have' if r1>2 else ' has'} won more")))
            d=next((d for d in SP if w in SP[d]),None)
            if d and (r1:=1+sum(v>SP[d][w] for v in SP[d].values()))<=30: ST.append((8.2-r1/12,'pts',f"He is number {r1} in the [[l|rankings--{d}--{now}--riders|{DIVS[d]} ranking]] this season with {SP[d][w]:,} MG Points"))
            k=TW[top[0][4]]
            if k>=2: ST.append((5+min(k,15)/10,'team',f"It is victory number {k} of the season for [[l|team--{top[0][4]}|{team}]]"))
        if prev:
            q=max(prev,key=lambda q:when(q)); z=RI[q[0]]; ST.append((5.5 if z['season']<m['season'] else 4,'prev',f"His previous victory came in [[l|race--{q[0]}|{z['name']}{' '+str(z['season']) if z['season']!=m['season'] else ''}]]"))
            if len(wins)>=5: ST.append((4.5+len(wins)/40,'career',f"He has now won {len(wins)} races in his career"))
        elif len([q for q in R if q[3]!='DNF' and q[3]<=10])>1: ST.append((6,'near',f"He had finished in the top ten {num(len([q for q in R if q[3]!='DNF' and q[3]<=10 and not me(q)]))} times before without winning"))
        how='§'                                          # pladsholder: udfyldes, når overskriften er valgt, så de to ikke siger det samme
        ctry=FL.get(wc,['',''])[1] if wc else ''; ctry='the '+ctry if ctry.startswith(('Netherlands','Philippines','United','Czech','Dominican','Bahamas','Maldives')) else ctry
        if m['oneday']:
            mine=sorted(r['season'] for r in old if r['gc'][0]==w); k=len(mine)+1; cnt={}
            for r in old: cnt[r['gc'][0]]=cnt.get(r['gc'][0],0)+1
            best=max(cnt.values(),default=0); names={r['gc'][0]:r['gc'][1] for r in old}; ED=len(old)+1
            if k>1:
                b='He defends his title from last year' if ly and ly['gc'][0]==w and len(mine)==1 else f"He also won in {ser([str(y) for y in mine])}"
                if k>best: b+=', and nobody has won it more often'
                elif k==best and (h:=[x for x in cnt if cnt[x]==best and x!=w]): b+=f", and only {ser([f'[[r|{x}|{names[x]}]]' for x in h[:2]])} {'has' if len(h)==1 else 'have'} won it as many times" if len(h)<3 else ''
                add(70+k*8,'nth',f"{W} wins {race} for the {o(k)} time{', '+beat.lstrip(', ') if beat and 'last year too' not in beat else ''}",b+'.')
            if ctry and ED>=8 and not any(r['gc'][3]==wc for r in old if len(r['gc'])>3): add(62 if not first else 45,'country',f"{W} is the first winner of {race} from {ctry}",f"{ED} editions have been ridden since {old[-1]['season']}."+(f" {how}." if how else ''))
            if beat and k==1: add(48 if 'finishes' in beat else 58,'beat',f"{W} wins {race} {beat}".replace(' ,',','),(how+'.' if how else ''))
        else:
            sw=[q for q in wins if isinstance(q[1],int) and RI[q[0]]['line']==m['line']]; se=[q for q in sw if q[0]==rid]
            if last and G and G[0][0]==1:
                # løbet er slut: egen nyhed med top 3
                a=G[0]; x=D['riders'][a[1]]; X=f'[[r|{x[0]}|{x[1]}]]'; mine=sorted(r['season'] for r in old if r['gc'][0]==x[0]); B=[]; LD=[q['t']['gc']['rows'][0][1] for q in S[:i+1] if q['t'].get('gc',{}).get('rows')]; cnt={}
                for r in old: cnt[r['gc'][0]]=cnt.get(r['gc'][0],0)+1
                if mine: B.append(f"He also won in {ser([str(y) for y in mine])}"+(', and nobody has won it more often' if len(mine)+1>max(cnt.values()) else ''))
                elif ly and ly['gc'][0] in (pp:={D['riders'][q[1]][0]:q[0] for q in G}): p=pp[ly['gc'][0]]; B.append(f"Last year's winner [[r|{ly['gc'][0]}|{ly['gc'][1]}]] finishes {o(p)}")
                ow=[q for q in riders[x[0]]['res'] if q[1]=='gc' and q[3]==1 and q[0] in RI and q[0] not in ex and (RI[q[0]]['season'],q[2] or '')<=(m['season'],s['date'] or '9')]; kk=len(ow); xs=[q for q in riders[x[0]]['res'] if q[0]==rid and isinstance(q[1],int) and iswin(q)]
                if kk==1: B.append('It is the first stage race he has won')
                elif kk>1 and not mine: B.append(f"It is the {o(kk)} stage race he has won")
                if len(LD)>2 and len(set(LD))==1: B.append('He led the race from the first stage to the last')
                elif len(LD)>2 and LD[-2]!=LD[-1]: z=D['riders'][LD[-2]]; B.append(f"He took the lead from [[r|{z[0]}|{z[1]}]] on the last stage")
                elif len(LD)>3: k=next(k for k in range(len(LD),0,-1) if k==1 or LD[k-2]!=LD[-1]); B.append(f"He took the lead on stage {[q['n'] for q in S[:i+1] if q['t'].get('gc',{}).get('rows')][k-1]} and kept it to the finish")
                if xs: B.append(f"He also won {num(len(xs))} stage{'s' if len(xs)>1 else ''}" if len(xs)>1 else 'He also won a stage')
                elif len(B)<3: B.append('He won without taking a stage')
                out['over']=[f"{X} wins {race} overall"+(f" for the {o(len(mine)+1)} time" if mine else ''),'. '.join(B[:3])+'.']
            pv=next((q['t']['gc']['rows'][0] for q in reversed(S[:i]) if q['t'].get('gc',{}).get('rows')),None)
            if G and pv and not last and G[0][1]!=pv[1]:
                a,b=D['riders'][G[0][1]],D['riders'][pv[1]]; add(66,'lead',f"[[r|{a[0]}|{a[1]}]] takes the lead in {race}",f"He wins stage {n} and moves past [[r|{b[0]}|{b[1]}]]."+(f" His lead is {gap(G[1][3])} to [[r|{D['riders'][G[1][1]][0]}|{D['riders'][G[1][1]][1]}]]." if len(G)>1 and G[1][3] else '') if a[0]==w else f"He replaces [[r|{b[0]}|{b[1]}]] after stage {n}, won by {W}.")
            if len(se)>1: add(55+len(se)*7,'stages',f"{W} takes his {o(len(se))} stage win in this year's {race}",(f"All in all he has won {num(len(sw))} stages in the race. " if len(sw)>len(se) else '')+(how+'.' if how else ''))
            elif len(sw)>1: add(46+min(len(sw),10)*2,'stages',f"{W} wins his {o(len(sw))} stage in {race}",f"The first came in {min(RI[q[0]]['season'] for q in sw)}."+(f" {how}." if how else ''))
        ev='stage '+str(n)+' of ' if not m['oneday'] else ''
        pro=[q for q in prev if RI[q[0]]['cat'] in('GT','MON','PT','PTHC')]; mon=[q for q in prev if RI[q[0]]['cat']=='MON']; yrs=sorted({RI[q[0]]['season'] for q in R})
        if first: add(64+(12 if len(yrs)>=5 else 0),'first',f"{W} takes the first victory of his career in {ev}{race}",(f"It comes in his {o(len(yrs))} season. " if len(yrs)>1 else '')+(how+'.' if how else ''))
        elif m['cat']=='MON' and not mon and m['oneday']: add(72,'mon',f"{W} wins his first Monument in {race}",f"He had {num(len(prev))} other victor{'y' if len(prev)==1 else 'ies'} before today."+(f" {how}." if how else ''))
        elif m['cat'] in('GT','MON','PT','PTHC') and not pro: add(60,'pt',f"{W} gets his first win at ProTour level in {ev}{race}",f"His {num(len(prev))} earlier victor{'y' if len(prev)==1 else 'ies'} came at a lower level."+(f" {how}." if how else ''))
        elif len(wins) in(10,25,50,75,100,125,150,200): add(68,'round',f"Victory number {len(wins)} for {W} in {ev}{race}",(how+'.' if how else ''))
        elif prev and (z:=max(RI[q[0]]['season'] for q in prev))<=m['season']-2: add(57,'back',f"{W} is back on top in {ev}{race}",f"It is his first victory since {z}."+(f" {how}." if how else ''))
        if same: add(74,'sweep',f"{team} takes all three podium places in {ev}{race}",f"{W} wins ahead of team-mates {sec} and [[r|{top[2][1]}|{top[2][2]}]].")
        elif sec and top[0][4]==top[1][4]: add(56,'duo',f"One and two for {team} in {ev}{race}",f"{W} wins ahead of his team-mate {sec}.")
        if len(season)>=3: add(44+min(len(season),12)*2,'season',f"{W} wins again: {ev}{race} is his {o(len(season))} victory of the season",(how+'.' if how else ''))
        add(20,'plain',f"{W} wins {ev}{race}",how+'.')
        x=max(F,key=lambda x:x[0]); used.add(x[1]); no={'season':('sw',),'plain':('career',)*0,'back':('prev',),'round':('career',),'first':('prev','career'),'country':('nat',),'pt':('prev',),'mon':('prev',)}.get(x[1],())+(('nat',) if mark.get(f"{rid}|{f[5]}",[''])[0].startswith('National') else ())
        if '§' in x[3]:
            if eff: fact=eff
            elif L2:=[z for z in ST if z[1] not in no]: z=max(L2,key=lambda z:z[0]-3*usedf[z[1]]); fact=z[2]; usedf[z[1]]+=1
            else: fact=''
            x=(*x[:3],x[3].replace('§',fact))
        return {**out,'news':[x[2],x[3].replace('. .','.').replace('..','.').strip(' .')+'.' if x[3].strip(' .') else ''],'why':x[1]}
    used=set(); return [one(f,used) for f in items]


def marks(season,races,riders,teams,line,ex,FL,nat,extra=()):
    """Rekorder og milepæle: typisk hver anden til fjerde dag, altid knyttet til det løb eller den etape, der udløser dem.
    Resultaterne gennemgås i den rækkefølge, de er lagt op, så en nyhed bliver stående, når den først er kommet."""
    import collections as C,datetime as DT
    RI={r['id']:r for r in races}; L=C.defaultdict(C.Counter); NAME={}; seen=set(); slug=lambda s:__import__('parse').slug(s)
    iswin=lambda q:q[3]==1 and q[7]!='TTT' and (q[1] in('day','gc') or isinstance(q[1],int))
    the=lambda c:('the ' if c.startswith(('Netherlands','Philippines','United','Czech','Dominican','Bahamas','Maldives')) else '')+c
    item=C.defaultdict(list)
    def lists(k,q):
        """de lister, ét resultat tæller i: (liste, nøgle, antal)"""
        m=RI[q[0]]; t=teams.get(q[6]); mg=' & '.join(t.get('managers',[])) if t else ''; c=nat(k); NAME['r',k]=f"[[r|{k}|{riders[k]['name']}]]"; out=[]
        if t: NAME['t',line[q[6]]]=f"[[l|team--{q[6]}|{t['name']}]]"
        if mg: NAME['m',mg]=f"[[l|manager--{slug(mg)}|{mg}]]"
        if c: NAME['c',c]=f"[[l|nation--{c}|{FL[c][1]}]]"
        if iswin(q):
            out+=[('win',('r',k),1),('year',('r',(k,m['season'])),1)]; NAME['r',(k,m['season'])]=NAME['r',k]
            if c: out+=[('cwin',('c',c),1),(('nat',c),('r',k),1)]
            if mg: out.append(('mwin',('m',mg),1))
            if t and (mg or t.get('div')): out.append(('twin',('t',line[q[6]]),1))
            if t and t.get('div') in DIVS: out.append((('dw',t['div']),('r',k),1))
            if q[1]=='gc': out.append(('tour',('r',k),1))
            if m['cat']=='GT': out.append(('gt' if q[1]=='gc' else 'gts',('r',k),1))
            if m['cat']=='MON': out.append(('mon',('r',k),1))
        return out
    for k,r in riders.items():
        for q in r['res']:
            if q[0] in ex and iswin(q) and int(q[0][:4])<=season:      # mesterskaber tæller med i rytterens sejre
                NAME['r',k]=f"[[r|{k}|{riders[k]['name']}]]"; NAME['r',(k,int(q[0][:4]))]=NAME['r',k]; L['win']['r',k]+=1; L['year']['r',(k,int(q[0][:4]))]+=1
                if c:=nat(k): L['cwin']['c',c]+=1; L['nat',c]['r',k]+=1; NAME['c',c]=f"[[l|nation--{c}|{FL[c][1]}]]"
            if q[0] in ex or q[0] not in RI or q[3]=='DNF': continue
            m=RI[q[0]]
            if m['season']<season:
                for a,b,n in lists(k,q): L[a][b]+=n
            elif m['season']==season and m['log']:
                n=q[1] if isinstance(q[1],int) else m['log'][-1][0]; item[q[0],n].append((k,q))
        for y,v in r['pts'].items():
            if int(y)<season:
                L['pts']['r',k]+=v
                if v and nat(k): L['npts',nat(k)]['r',k]+=v; NAME.setdefault(('r',k),f"[[r|{k}|{riders[k]['name']}]]")
    for i,t in teams.items():
        if t['season']<season and t.get('managers'): L['mpts']['m',' & '.join(t['managers'])]+=t['pts']
    # liste: [betegnelse, hvem, point for: ny nr. 1, op i top 3, op i top 5, ind i top 10, runde tal, vægt af runde tal, mindste antal]
    DEF={'win':('victories','rider',100,88,78,80,(25,50,75,100,125,150),82,0),'gt':('Grand Tour victories','rider',100,92,86,84,(),0,2),'gts':('Grand Tour stage wins','rider',98,86,76,76,(10,20,25,30,40),66,8),'mon':('Monument victories','rider',98,88,84,82,(),0,3),'tour':('overall victories in stage races','rider',96,84,74,76,(10,20,25,30),64,8),
     'mwin':('victories','manager',98,82,72,74,(25,50,100,150,200,250,300,400,500),78,0),'twin':('victories','team',98,80,70,72,(25,50,100,150,200,250,300),74,0),'cwin':('victories','nation',98,80,66,68,tuple(range(100,5000,100)),68,0),'pts':('MG Points','rider',98,82,72,70,(10000,15000,20000,25000),63,0),'mpts':('MG Points','manager',98,82,70,70,(),0,0)}
    def ser2(x): return ser(x) if len(x)<3 else f'{num(len(x))} others'
    def judge(a,b,old,new):
        R=[]; c=L[a]; N=NAME[b]; more=sum(v>new for v in c.values()); r1=1+more; r0=1+sum(v>old for q,v in c.items() if q!=b); tie=[NAME[q] for q,v in c.items() if v==new and q!=b]; top=r1+len(tie)<=10
        def once(key,*x):
            if key not in seen: R.append((key,*x))
        if a in DEF:
            lab,who,s1,s3,s5,s10,rnd,sr,lo=DEF[a]; f=f'{new:,}'; pts=lab=='MG Points'; al=f'most {lab}'
            if new>=lo and r1<r0:
                if r1==1 and not tie: once((a,b,1),s1,'Record',f"{N} now has {f} {lab}, more than any other {who} since 2007")
                elif r1==1: once((a,b,'1t'),s1-4,'Record',f"With {f} {lab}, {N} now shares the record since 2007 with {ser2(tie)}")
                elif r1<=3: once((a,b,r1),s3-4*bool(tie),'All-time list',f"{N} moves up to {'a share of ' if tie else ''}{o(r1)} place on the all-time list of {who}s with {al}, with {f}")
                elif r0>10 and top: once((a,b,10),s10,'All-time list',f"{N} enters the all-time top 10 of {who}s with {al}, with {f}")
                elif r1<=5: once((a,b,r1),s5-6*bool(tie),'All-time list',f"{N} moves up to {'a share of ' if tie else ''}{o(r1)} place on the all-time list of {who}s with {al}, with {f}")
            if a=='gt' and new>=3 and 1<r1<=10 and not R: once((a,b,'gt',new),89,'All-time list',f"{N} has now won {num(new)} Grand Tours. Only {num(more)} rider{'s have' if more>1 else ' has'} won more since 2007")
            for z in rnd:
                if old<z<=new:
                    x=f'passes {z:,} MG Points' if pts else f"{'reach' if who=='nation' else 'reaches'} {z:,} {lab}"
                    once((a,b,'n',z),sr+(18 if z in(100,1000,200) else 0)*(a!='cwin' or z==1000)-(18 if z==25 else 0),'Milestone',f"{'Manager ' if who=='manager' else 'Riders from ' if who=='nation' else ''}{N} {x} since 2007")
        elif a=='year':
            y=b[1][1]
            if y==season and new>=10 and r1==1: once((a,b,1),97,'Record',f"{N} now has {new} victories this season"+(', the most ever in one season' if not tie else ', level with the record for one season'))
            elif y==season and r1+len(tie)<=10 and r0>10: once((a,b,10),76,'All-time list',f"{N} has now won {new} times this season. Only {num(more)} riders have won more in one season since 2007")
            S=[v for q,v in c.items() if q[1][1]==season and q!=b]
            if y==season and new>=4 and all(v<new for v in S) and any(v>=old for v in S): once((a,b,'lead'),62,'This season',f"{N} now has the most victories of the season, with {new}")
        elif a[0]=='npts':
            C2=f"[[l|nation--{a[1]}|{the(FL[a[1]][1])}]]"; lead=max((v for q,v in c.items() if q!=b),default=0)
            if r1<r0 and r1==1 and not tie and new>=1000: once((a,b,1),89,'National record',f"{N} has now scored more MG Points than any other rider from {C2}, with {new:,}")
            elif r1<r0 and r1<=3 and not tie and new>=2000: once((a,b,r1),66,'National list',f"{N} moves up to {o(r1)} place among the highest-scoring riders from {C2}, with {new:,} MG Points")
        elif a[0]=='dw':
            if r1<r0 and r1==1 and new>=10: once((a,b,1,bool(tie)),90-4*bool(tie),'Record',f"With {new} victories, {N} now {'shares the record with '+ser2(tie) if tie else 'holds the record'} for most victories for {DIVS[a[1]]} teams since 2007")
        elif a[0]=='nat':
            z=the(FL[a[1]][1]); C2=f'[[l|nation--{a[1]}|{z}]]'; tenth=sorted(c.values(),reverse=True)[9] if len(c)>9 else 0
            if r1<r0 and r1==1 and not tie and new>=5: once((a,b,1),83,'National record',f"{N} is now the most winning rider from {C2} since 2007, with {new} victories")
            elif r1<r0 and r1<=3 and not tie and new>=8 and len(c)>5: once((a,b,r1),71-3*bool(tie),'National list',f"{N} moves up to {o(r1)} place among the most winning riders from {C2} since 2007, with {new} victories")
            elif r1<r0 and r1<=3 and tie and new>=5 and len(c)>5: once((a,b,'s',r1),64,'National list',f"{N} now shares {o(r1)} place with {ser2(tie)} among the most winning riders from {C2} since 2007, with {new} victories")
            elif r1<r0 and r1<=9 and not tie and new>=8 and tenth>=5: once((a,b,'u',r1),61,'National list',f"{N} is now number {r1} among the most winning riders from {C2} since 2007, with {new} victories")
            elif r0>10 and top and tenth>=5: once((a,b,10),69,'National list',f"{N} is now among the ten most winning riders from {C2} since 2007, with {new} victories")
        return R
    out={}; last=None; IT=sorted(((l[-1] or 0,l[0],l[-2],r['id']) for r in races if r['season']==season for l in r['log']),key=lambda x:x[0])
    for tid,n,posted,rid in IT:
        bef={}; add=C.Counter()
        for k,q in item.get((rid,n),[]):
            for a,b,v in lists(k,q): add[a,b]+=v
            v=q[8] or 0
            if v and q[6] not in RI[rid]['wild']:
                add['pts',('r',k)]+=v; c=nat(k); t=teams.get(q[6])
                if t and t.get('managers'): add['mpts',('m',' & '.join(t['managers']))]+=v
        for (a,b),v in [(x,v) for x,v in add.items() if x[0]=='pts' and nat(x[1][1])]: add[('npts',nat(b[1])),b]+=v
        for (a,b),v in add.items(): bef[a,b]=L[a][b]; L[a][b]+=v
        for x in [('r',k) for k,_ in item.get((rid,n),[])]: NAME.setdefault(x,f"[[r|{x[1]}|{riders[x[1]]['name']}]]")
        E=[e for (a,b),old in bef.items() for e in judge(a,b,old,L[a][b])]
        if not E or not posted: continue
        seen|={e[0] for e in E if e[1]<98}; e=max(E,key=lambda e:(e[1],str(e[0]))); d=DT.date.fromisoformat(posted); w=(d-last).days if last else 99
        if e[1]>=(98 if w<1 else 82 if w<2 else 62 if w<4 else 58): out[f'{rid}|{n}']=[e[2],e[3]+'.',posted]; last=d; seen.add(e[0])
    return out

def watch(races,riders,teams,line,ex,FL,nat,today,n=3):
    """Tal at holde øje med: tætte kampe og mærker, der snart kan falde. Alle mulige nyheder findes og vægtes, og forsiden skifter mellem dem dag for dag."""
    import collections as C,datetime as DT
    RI={r['id']:r for r in races}; now=max(r['season'] for r in races); slug=lambda s:__import__('parse').slug(s)
    cnt=C.defaultdict(C.Counter); year=C.Counter(); ypts=C.Counter(); act=set(); lastwin={}; lastrace={}
    for k,r in riders.items():
        for q in r['res']:
            y=int(q[0][:4]); win=iswin(q); c=nat(k)
            if win: cnt['win'][k]+=1; cnt['nwin',c][k]+=1; cnt['land'][c]+=1; year[k,y]+=1
            if q[0] in ex or q[0] not in RI: continue
            m=RI[q[0]]; t=teams.get(q[6]) or {}; lastrace[k]=max(lastrace.get(k,0),y)
            if y==now: act.add(k); lastwin[k]=max(lastwin.get(k,''),m['posted'] or '')
            if not win: continue
            if t.get('div') in DIVS:
                cnt['div',t['div']][k]+=1
                if y==now: cnt['sdiv',t['div']][k]+=1; cnt['steam',t['div']][q[6]]+=1
            cnt['cat',m['cat']][k]+=1
            if q[1]=='gc': cnt['gcw'][k]+=1
            if isinstance(q[1],int): cnt['stg'][k]+=1
            if t: cnt['twin'][line[q[6]]]+=1
            if g:=' & '.join(t.get('managers') or []): cnt['mwin'][g]+=1
            if y==now: cnt['swin'][k]+=1
        for y,v in r['pts'].items():
            if v: cnt['pts'][k]+=v; cnt['npts',nat(k)][k]+=v; ypts[k,int(y)]+=v
    rn=lambda k:f"[[r|{k}|{riders[k]['name']}]]"; cur={line[k]:k for k,t in sorted(teams.items(),key=lambda x:x[1]['season'])}; tn=lambda k:f"[[l|team--{k}|{teams[k]['name']}]]"; f=lambda v:f'{v:,}'
    land=lambda c:f"[[l|nation--{c}|{the(FL[c][1])}]]"; Z=[]; fresh=max((v for v in lastwin.values()),default='')
    def add(kind,who,sc,h,b): Z.append((sc,kind,frozenset(who),h,b))
    hot=lambda L:12 if any(lastwin.get(k,'')>=str(DT.date.fromisoformat(fresh)-DT.timedelta(14)) for k in L) else 0
    def old(L):
        x=[k for k in L if k not in act]; y=[k for k in L if k in act]
        return (f"{ser([rn(k) for k in y])} {'is' if len(y)==1 else 'are'} still racing" if x and y else 'All of them are still racing' if len(y)>2 else 'Both are still racing' if len(y)==2 else '')
    def duel(kind,c,desc,lim,sc,lo,unit='victories',one='victory'):
        """førstepladsen på en liste: deles den, eller er en aktiv rytter tæt på?"""
        L=c.most_common(4)
        if len(L)<3 or L[0][1]<lo: return
        v=L[0][1]; top=[k for k,x in c.items() if x==v]
        if len(top)>1:
            if len(top)<4 and any(k in act for k in top):
                nx=[k for k,x in L if x<v][:1]; add(kind,top,sc+6+hot([k for k in top if k in act]),f"{ser([rn(k) for k in top])} share the record for most {desc}",f"They have {f(v)} {unit} each. {old(top)}."+(f" {rn(nx[0])} is next with {f(c[nx[0]])}." if nx else ''))
            return
        for k,x in sorted(c.items(),key=lambda q:-q[1])[1:6]:
            g=v-x
            if k in act and 0<g<=lim: add(kind,(k,top[0]),sc-10*g/lim+hot([k]),f"{rn(k)} is only {num(g)} {one if g==1 else unit} from the record for most {desc}",f"{rn(top[0])} leads with {f(v)}, and {rn(k)} has {f(x)}. {rn(top[0])+' is also still racing' if top[0] in act else rn(top[0])+f' last raced in {lastrace.get(top[0])}'}."); return
    for c in {nat(k) for k in act if nat(k)}:
        P=cnt['npts',c]; L=P.most_common(6)
        if len(L)>2 and L[0][1]>=1000:
            a=L[0][0]
            for k,x in L[1:3]:
                g=L[0][1]-x
                if k in act and 0<g<=max(60,min(400,.07*L[0][1])): add('npts',(k,a),90-12*g/max(60,min(400,.07*L[0][1]))+hot([k])+min(8,L[0][1]/2500),f"{rn(k)} is only {f(g)} MG Points from being the highest-scoring rider from {land(c)}",f"{rn(a)} leads with {f(L[0][1])} MG Points, and {rn(k)} has {f(x)}. {rn(a)+' is still racing too' if a in act else rn(a)+f' last raced in {lastrace.get(a)}'}."); break
        duel('nwin',cnt['nwin',c],f"victories by a rider from {land(c)}",1,72+min(8,cnt['nwin',c].most_common(1)[0][1]/6) if cnt['nwin',c] else 0,8)
    for d,t in DIVS.items():
        duel('div',cnt['div',d],f"victories for {t} teams since 2007",2,92,10)
        for tab,who in((cnt['sdiv',d],'riders'),):
            v=max(tab.values(),default=0); top=[k for k,x in tab.items() if x==v]; nx=sorted({x for x in tab.values()},reverse=True)[1:2]
            if v>=3 and len(top)<4: add('sdiv',top,76+v+hot(top),f"{ser([rn(k) for k in top])} {'has' if len(top)==1 else 'share the lead for'} the most victories in the {t} this season",f"{'He has' if len(top)==1 else 'They have'} won {num(v)} races{' each' if len(top)>1 else ''}. "+(f"{num(sum(x==nx[0] for x in tab.values())).capitalize()} rider{'s have' if sum(x==nx[0] for x in tab.values())>1 else ' has'} won {num(nx[0])}." if nx and nx[0]>1 else 'Nobody else has won more than once.'))
        R=sorted(((t2['pts'],k) for k,t2 in teams.items() if t2['season']==now and t2.get('div')==d),reverse=True)[:3]
        if len(R)==3 and R[1][0] and R[0][0]-R[1][0]<=.05*R[0][0]: add('rank',(R[0][1],R[1][1]),86-200*(R[0][0]-R[1][0])/R[0][0],f"{tn(R[0][1])} leads the {t} by only {f(R[0][0]-R[1][0])} MG Points",f"{tn(R[1][1])} is second with {f(R[1][0])} points, and {tn(R[2][1])} is third with {f(R[2][0])}.")
        S=sorted(((v,k) for (k,y),v in ypts.items() if y==now and (next((teams[q[6]].get('div') for q in riders[k]['res'] if q[0] in RI and int(q[0][:4])==now and q[6] in teams),None)==d)),reverse=True)[:3]
        if len(S)==3 and S[0][0]-S[1][0]<=.06*S[0][0]: add('rank',(S[0][1],S[1][1]),80-150*(S[0][0]-S[1][0])/S[0][0],f"{rn(S[0][1])} leads the {t} riders by only {f(S[0][0]-S[1][0])} MG Points",f"{rn(S[1][1])} is second with {f(S[1][0])} points, and {rn(S[2][1])} is third with {f(S[2][0])}.")
    for c,t in(('GT','Grand Tour victories, stages included'),('MON','Monument victories'),('PTHC','victories in PTHC races'),('HC','victories in HC races'),('C1','victories in C1 races'),('C2HC','victories in C2HC races'),('C2','victories in C2 races')): duel('cat',cnt['cat',c],t+' since 2007',2,84,5)
    duel('all',cnt['win'],'victories since 2007',5,96,20); duel('all',cnt['gcw'],'stage races won since 2007',2,90,5); duel('all',cnt['stg'],'stage victories since 2007',4,90,10)
    # runde tal og placeringer inden for rækkevidde
    for k,v in cnt['win'].items():
        for z in(25,50,75,100,125,150,200):
            if k in act and 0<z-v<=(1 if z<50 else 2): add('mile',(k,),(64 if z<50 else 84)+hot([k])-4*(z-v),f"{rn(k)} is {num(z-v)} {'victory' if z-v==1 else 'victories'} from number {z}",f"He has won {v} races since {min(int(q[0][:4]) for q in riders[k]['res'] if iswin(q))}. {('Only ' if sum(x>=z for x in cnt['win'].values())<50 else '')+num(sum(x>=z for x in cnt['win'].values()))} rider{'s have' if sum(x>=z for x in cnt['win'].values())!=1 else ' has'} reached {z}.")
    for k,v in cnt['pts'].items():
        for z in(5000,10000,15000,20000):
            r=sum(x>=z for x in cnt['pts'].values())
            if k in act and 0<z-v<=150: add('mile',(k,),(62 if z==5000 else 86)+hot([k])-8*(z-v)/150,f"{rn(k)} needs {f(z-v)} MG Points to reach {f(z)}",f"{'Only '+num(r) if r<50 else r} riders have scored that many since 2007." if r>1 else 'It has hardly ever been done before.')
    T=sorted(cnt['twin'].items(),key=lambda x:-x[1]); M=sorted(cnt['mwin'].items(),key=lambda x:-x[1]); mnow={' & '.join(t.get('managers') or []) for t in teams.values() if t['season']==now}; mn=lambda g:f'[[l|manager--{slug(g)}|{g}]]'
    for what,L,ok,nm in(('teams',T,lambda k:teams[cur[k]]['season']==now,lambda k:tn(cur[k])),('managers',M,lambda k:k in mnow,mn)):
        for i,(k,v) in enumerate(L[1:10],1):
            b,w=L[i-1]
            if v>=40 and ok(k) and w-v<=2:
                add('climb',(k,b),80-2*i-(w-v),f"{nm(k)} and {nm(b)} are level with {f(v)} victories" if w==v else f"{nm(k)} is {num(w-v)} {'victory' if w-v==1 else 'victories'} behind {nm(b)} on the all-time list",(f"They share {o(1+sum(x>v for _,x in L))} place among the most winning {what} since 2007." if w==v else f"The all-time list of {what} has {nm(b)} in {o(1+sum(x>w for _,x in L))} place with {f(w)} victories since 2007."))
        for k,v in L[:40]:
            z=(v//50+1)*50
            if ok(k) and z-v<=2: add('mile',(k,),72-3*(z-v)+(z>=200)*6,f"{nm(k)} is {num(z-v)} {'victory' if z-v==1 else 'victories'} from number {z}",f"Only {num(sum(x>=z for _,x in L))} {what} have reached {z} since 2007." if sum(x>=z for _,x in L)>1 else f"The {what[:-1]} has won {v} times since 2007.")
    for c,v in cnt['land'].items():
        z=(v//100+1)*100
        if c and z-v<=3: add('mile',(c,),70-3*(z-v)+(z%500==0)*12,f"Riders from {land(c)} are {num(z-v)} {'victory' if z-v==1 else 'victories'} from number {f(z)}",f"Only {num(sum(x>=z for x in cnt['land'].values()))} nations have won that many since 2007." if sum(x>=z for x in cnt['land'].values())>1 else f"They have won {f(v)} times since 2007.")
    # bedste sæson nogensinde
    rec=max(((v,k,y) for (k,y),v in ypts.items() if y<now),default=None); ld=max(((v,k) for (k,y),v in ypts.items() if y==now),default=None)
    if rec and ld and ld[0]>=.6*rec[0]: add('rec',(ld[1],),88,f"{rn(ld[1])} has {f(ld[0])} MG Points this season",(f"The record for one season is {f(rec[0])}, set by {rn(rec[1])} in {rec[2]}." if ld[0]<rec[0] else f"That is a new record for one season. {rn(rec[1])} held it with {f(rec[0])} from {rec[2]}."))
    # rækkefølge: bedste først, men skiftende emner; én gang pr. person
    Z.sort(key=lambda z:(-z[0],z[3])); POOL=[]; had=C.Counter(); who=C.Counter(); left=Z[:]
    while left and len(POOL)<30:
        z=max(left,key=lambda z:z[0]-9*had[z[1]]-25*sum(who[w] for w in z[2])); left.remove(z); POOL.append(z); had[z[1]]+=1
        for w in z[2]: who[w]+=1
    if not POOL: return [],[]
    d=(today-DT.date(2027,1,2)).days*n; i=d%len(POOL); return [[z[3],z[4]] for z in (POOL*2)[i:i+min(n,len(POOL))]],POOL
