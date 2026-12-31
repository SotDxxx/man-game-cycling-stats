"""Forsidens tre seneste resultater med top 3 og en kort nyhed om hvert løb.
Alt regnes ud fra sidens egne resultater. [[r|nøgle|navn]] = rytter, [[l|adresse|tekst]] = link; app.js laver dem til links."""
import json
ORD=['','first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth']
o=lambda n:ORD[n] if n<len(ORD) else f"{n}{'th' if 10<n%100<14 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
num=lambda n:['no','one','two','three','four','five','six','seven','eight','nine','ten'][n] if n<11 else str(n)
gap=lambda g:f"{g} second{'s'*(g!=1)}" if g<60 else f'{g//3600}:{g//60%60:02}:{g%60:02}' if g>=3600 else f'{g//60}:{g%60:02}'
ser=lambda L:', '.join(L[:-1])+' and '+L[-1] if len(L)>1 else L[0]
def make(items,races,riders,ex,FL,load,nat,extra=()):
    RI={r['id']:r for r in [*races,*extra]}; BY={}
    for r in races: BY.setdefault(r['line'],[]).append(r)
    iswin=lambda q:q[3]==1 and q[7]!='TTT' and (q[1] in('day','gc') or isinstance(q[1],int))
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
        gc=[[a[0],*D['riders'][a[1]],a[3]] for a in G[:3]]
        out={'id':rid,'name':m['name'],'nat':m['nat'],'cat':m['cat'],'season':m['season'],'n':None if m['oneday'] else n,'date':s['date'],'i':i+1,'type':s['type'],'lead':t.get('lead'),'top':top,'gc':gc,'last':last}
        F=[]; add=lambda sc,kind,h,b='':F.append((sc-(35 if kind in used else 0),kind,h,b)); race=f"[[l|race--{rid}|{m['name']}]]"
        if not top or top[0][0]!=1: return {**out,'news':None}
        if ttt: return {**out,'news':[f"{top[0][5]} wins {'the team time trial in ' if not m['oneday'] else ''}{race}",f"The gap to {top[1][5]} in second place is {gap(top[1][7])}." if len(top)>1 and top[1][7] else '']}
        w,wn,wc=top[0][1:4]; team=top[0][5]; W=f'[[r|{w}|{wn}]]'; sec=f'[[r|{top[1][1]}|{top[1][2]}]]' if len(top)>1 else ''; g=top[1][7] if len(top)>1 else 0; pos={D['riders'][a[1]][0]:a[0] for a in t['rows']}
        when=lambda q:(RI[q[0]]['season'],q[2] or ''); here=(m['season'],s['date'] or '9'); R=[q for q in riders[w]['res'] if q[0] in RI and (when(q)<=here if q[0] not in ex else iswin(q) and (RI[q[0]]['season']<m['season'] or RI[q[0]]['season']==m['season'] and (q[2] or '9')<=(f[12] or ''))) and not(q[0]==rid and q[1]=='gc')]; wins=[q for q in R if iswin(q)]; me=lambda q:q[0]==rid and q[1]==('day' if m['oneday'] else n)
        prev=[q for q in wins if not me(q)]; old=sorted([r for r in BY[m['line']] if r['season']<m['season'] and r.get('gc') and r['gc'][0]],key=lambda r:-r['season']); ly=next((r for r in old if r['season']==m['season']-1),None); teamres=[q for q in S and t['rows'][:3]]; same=len(teamres)>2 and len({a[2] for a in teamres})==1
        beat=''                                          # sidste års vinder
        if ly and m['oneday'] and ly['gc'][0]!=w and ly['gc'][0] in pos:
            L=f"[[r|{ly['gc'][0]}|{ly['gc'][1]}]]"; p=pos[ly['gc'][0]]; beat=f"ahead of last year's winner {L}" if p==2 else f"with last year's winner {L} in {o(p)} place" if p<=10 else f", while last year's winner {L} finishes {o(p)}"
        elif ly and ly['gc'][0]==w and m['oneday']: beat='and he won last year too'
        how=f"He comes in {gap(g)} ahead of {sec}" if g else f"{sec} takes second place on the same time" if sec else ''
        season=[q for q in wins if RI[q[0]]['season']==m['season']]; first=not prev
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
            if ctry and ED>=8 and not any(r['gc'][3]==wc for r in old if len(r['gc'])>3): add(62 if not first else 45,'country',f"{W} is the first winner of {race} from {ctry}",f"{ED} editions have been ridden since {old[-1]['season']}. {how}.")
            if beat and k==1: add(48 if 'finishes' in beat else 58,'beat',f"{W} wins {race} {beat}".replace(' ,',','),how+'.')
        else:
            sw=[q for q in wins if isinstance(q[1],int) and RI[q[0]]['line']==m['line']]; se=[q for q in sw if q[0]==rid]
            if last and G and G[0][0]==1:
                a=G[0]; x=D['riders'][a[1]]; X=f'[[r|{x[0]}|{x[1]}]]'; mine=sorted(r['season'] for r in old if r['gc'][0]==x[0]); gg=G[1][3] if len(G)>1 else 0; Y=D['riders'][G[1][1]] if len(G)>1 else None
                add(90+8*len(mine)+(20 if m['cat']=='GT' else 0),'overall',f"{X} wins {race} overall"+(f" for the {o(len(mine)+1)} time" if mine else ''),(f"He finishes {gap(gg)} ahead of [[r|{Y[0]}|{Y[1]}]]. " if Y and gg else '')+(f"The last stage goes to {W}." if x[0]!=w else 'He wins the last stage as well.'))
            pv=next((q['t']['gc']['rows'][0] for q in reversed(S[:i]) if q['t'].get('gc',{}).get('rows')),None)
            if G and pv and not last and G[0][1]!=pv[1]:
                a,b=D['riders'][G[0][1]],D['riders'][pv[1]]; add(66,'lead',f"[[r|{a[0]}|{a[1]}]] takes the lead in {race}",f"He wins stage {n} and moves past [[r|{b[0]}|{b[1]}]]." if a[0]==w else f"He replaces [[r|{b[0]}|{b[1]}]] after stage {n}, won by {W}.")
            if len(se)>1: add(55+len(se)*7,'stages',f"{W} takes his {o(len(se))} stage win in this year's {race}",(f"All in all he has won {num(len(sw))} stages in the race. " if len(sw)>len(se) else '')+how+'.')
            elif len(sw)>1: add(46+min(len(sw),10)*2,'stages',f"{W} wins his {o(len(sw))} stage in {race}",f"The first came in {min(RI[q[0]]['season'] for q in sw)}. {how}.")
        ev='stage '+str(n)+' of ' if not m['oneday'] else ''
        pro=[q for q in prev if RI[q[0]]['cat'] in('GT','MON','PT','PTHC')]; mon=[q for q in prev if RI[q[0]]['cat']=='MON']; yrs=sorted({RI[q[0]]['season'] for q in R})
        if first: add(64+(12 if len(yrs)>=5 else 0),'first',f"{W} takes the first victory of his career in {ev}{race}",(f"It comes in his {o(len(yrs))} season. " if len(yrs)>1 else '')+how+'.')
        elif m['cat']=='MON' and not mon and m['oneday']: add(72,'mon',f"{W} wins his first Monument in {race}",f"He had {num(len(prev))} other victor{'y' if len(prev)==1 else 'ies'} before today. {how}.")
        elif m['cat'] in('GT','MON','PT','PTHC') and not pro: add(60,'pt',f"{W} gets his first win at ProTour level in {ev}{race}",f"His {num(len(prev))} earlier victor{'y' if len(prev)==1 else 'ies'} came at a lower level. {how}.")
        elif len(wins) in(10,25,50,75,100,125,150,200): add(68,'round',f"Victory number {len(wins)} for {W} in {ev}{race}",how+'.')
        elif prev and (z:=max(RI[q[0]]['season'] for q in prev))<=m['season']-2: add(57,'back',f"{W} is back on top in {ev}{race}",f"It is his first victory since {z}. {how}.")
        if same: add(74,'sweep',f"{team} takes all three podium places in {ev}{race}",f"{W} wins ahead of team-mates {sec} and [[r|{top[2][1]}|{top[2][2]}]].")
        elif sec and top[0][4]==top[1][4]: add(56,'duo',f"One and two for {team} in {ev}{race}",f"{W} wins ahead of his team-mate {sec}.")
        if len(season)>=3: add(44+min(len(season),12)*2,'season',f"{W} wins again: {ev}{race} is his {o(len(season))} victory of the season",how+'.')
        add(20,'plain',f"{W} wins {ev}{race}",(f"It is victory number {len(wins)} of his career. " if len(wins)>1 else '')+how+'.')
        x=max(F,key=lambda x:x[0]); used.add(x[1]); return {**out,'news':[x[2],x[3].replace('. .','.').replace('..','.').strip(' .')+'.' if x[3].strip(' .') else ''],'why':x[1]}
    used=set(); return [one(f,used) for f in items]

def marks(season,races,riders,teams,line,ex,FL,nat,extra=()):
    """Rekorder og milepæle: højst ca. én om ugen, altid knyttet til det løb eller den etape, der udløser dem.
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
            if int(y)<season: L['pts']['r',k]+=v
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
                add['pts',('r',k)]+=v; t=teams.get(q[6])
                if t and t.get('managers'): add['mpts',('m',' & '.join(t['managers']))]+=v
        for (a,b),v in add.items(): bef[a,b]=L[a][b]; L[a][b]+=v
        for x in [('r',k) for k,_ in item.get((rid,n),[])]: NAME.setdefault(x,f"[[r|{x[1]}|{riders[x[1]]['name']}]]")
        E=[e for (a,b),old in bef.items() for e in judge(a,b,old,L[a][b])]
        if not E or not posted: continue
        seen|={e[0] for e in E if e[1]<98}; e=max(E,key=lambda e:(e[1],str(e[0]))); d=DT.date.fromisoformat(posted); w=(d-last).days if last else 99
        if e[1]>=(98 if w<2 else 85 if w<6 else 62 if w<8 else 58): out[f'{rid}|{n}']=[e[2],e[3]+'.',posted]; last=d; seen.add(e[0])
    return out
