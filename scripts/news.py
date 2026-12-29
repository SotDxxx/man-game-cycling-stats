"""Forsidens tre seneste resultater med top 3 og en kort nyhed om hvert løb.
Alt regnes ud fra sidens egne resultater. [[r|nøgle|navn]] = rytter, [[l|adresse|tekst]] = link; app.js laver dem til links."""
import json
ORD=['','first','second','third','fourth','fifth','sixth','seventh','eighth','ninth','tenth']
o=lambda n:ORD[n] if n<len(ORD) else f"{n}{'th' if 10<n%100<14 else {1:'st',2:'nd',3:'rd'}.get(n%10,'th')}"
num=lambda n:['no','one','two','three','four','five','six','seven','eight','nine','ten'][n] if n<11 else str(n)
gap=lambda g:f"{g} second{'s'*(g!=1)}" if g<60 else f'{g//3600}:{g//60%60:02}:{g%60:02}' if g>=3600 else f'{g//60}:{g%60:02}'
ser=lambda L:', '.join(L[:-1])+' and '+L[-1] if len(L)>1 else L[0]
def make(items,races,riders,ex,FL,load,nat):
    RI={r['id']:r for r in races}; BY={}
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
        when=lambda q:(RI[q[0]]['season'],q[2] or ''); here=(m['season'],s['date'] or '9'); R=[q for q in riders[w]['res'] if q[0] not in ex and q[0] in RI and when(q)<=here and not(q[0]==rid and q[1]=='gc')]; wins=[q for q in R if iswin(q)]; me=lambda q:q[0]==rid and q[1]==('day' if m['oneday'] else n)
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
