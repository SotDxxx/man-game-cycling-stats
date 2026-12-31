"""Tolker en resultattråd til tal. Ingen AI: kun faste regler, og alt tvivlsomt giver en advarsel."""
import glob,json,collections as C,html,json,re,unicodedata
KINDS=[('youth',r'young|youth|u25|u23|\bwhite|under ?-?2[35]\b|^\W*-25\b'),('points',r'point|sprint|^p\b\W*$|\bgreen'),('kom',r'mountain|kom|climb|polka'),
       ('teams',r'team'),('gc',r'\bgc\b|general|overall|\byellow|final (result|standing|class)'),('stage',r'stage|result|race|finish order')]
TABLE=re.compile(r"<table style='width:100%;'>(.*?)</table>",re.S)
def text(s): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',s))).strip()
def slug(s):
    s=s.replace('ø','o').replace('Ø','O').replace('ł','l').replace('Ł','L').replace('ß','ss').replace('æ','ae').replace('đ','d')
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower() if not s.isascii() else s.lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def title(t):
    """'Paris Nice - Stage 5' -> ('Paris Nice', 5). Endagsløb giver (navn, None); 'Final Result' giver (navn, 'final')."""
    t=re.sub(r'\s+',' ',t.replace('’',"'").replace('`',"'")).strip()
    if m:=re.match(r"(Tour de France|Giro d.Italia|Vuelta a Espa.a|Vuelta al T.chira)\W+(?:full |final )?results?$",t,re.I): return m[1].strip(),'final'
    t=re.sub(r'(\s*-\s*(finished|done|results?)|(?<!final)\s+result)$','',t,flags=re.I)
    t=re.sub(r'\b(stage) (one|two|three|four|five|six|seven|eight|nine|ten)\b',lambda m:'Stage '+str('one two three four five six seven eight nine ten'.split().index(m[2].lower())+1),t,flags=re.I); t=re.sub(r'^\[\w+\]\s*','',t)
    if m:=re.match(r'(.+?)[\s:,–|-]+(?:stage|etape) ?(\d+)\b',t,re.I): return m[1].strip(),int(m[2])
    if m:=re.match(r'(.+?)\s+-\s+S(\d+)$',t): return m[1].strip(),int(m[2])
    if m:=re.match(r'(.+?)[\s:,–-]+prologue\b',t,re.I): return m[1].strip(),0
    if m:=re.match(r'(.+?)[\s:,–-]+final (?:result|standing|gc|classification)s?\b',t,re.I): return m[1].strip(),'final'
    return t,None
def secs(s):
    """'6h16'34' / '17'52' / '+ 1h06'39' / '+ 35' -> sekunder. None hvis det ikke er en tid."""
    s=re.sub(r'^\D*?(\d\d?):(\d\d?):(\d\d?)$',r"\1h\2'\3",s.strip()); s=re.sub(r'[/d,.;]+$','',s)
    s=re.sub(r'^(\d\d?)\.(\d\d)\.(\d\d)$',r"\1h\2'\3",s)
    s=re.sub(r"^(\d)'(\d\d)'(\d\d)$",r"\1h\2'\3",s); s=re.sub(r'^(\+?\s*)(\d\d?):(\d\d)$',r"\1\2'\3",s)
    m=re.fullmatch(r"\+?\s*(-)?\s*(?:(\d+)h)?(?:(\d+)')?(\d+)(?:''|\")?",s.replace('’',"'").strip())
    return None if not m else (-1 if m[1] else 1)*(int(m[2] or 0)*3600+int(m[3] or 0)*60+int(m[4]))
def race_class(page):
    """Rapporterne er ofte mærket [HC], [C1] eller [C2]."""
    m=re.search(r'\[(PTHC|HC|C1|C2)\]',text(page[page.find('forum_breadcrumbs'):][:90000])); return m and m[1]
def unmangle(s):
    """Enkelte indlæg har utf-8 læst som kinesisk: 'H盲nninen' -> 'Hänninen'."""
    if 'Ã' in s:
        try: return s.encode('cp1252').decode('utf-8')
        except UnicodeError: pass
    if re.search('[ĂĹÄ][^ a-z]',s):                       # utf-8 læst som centraleuropæisk: 'WĂźrth' -> 'Würth'
        for c in('cp1250','iso8859_2'):
            try: return s.encode(c).decode('utf-8')
            except UnicodeError: pass
    if re.search('[A-Za-z][‰ˆ¸ŠŽ˘ﬂ][a-zA-Z]',s):            # latin-1 læst som Mac: 'H‰nninen' -> 'Hänninen'
        try: return s.encode('mac_roman').decode('cp1252')
        except UnicodeError: pass
    if not re.search(r'[\u3400-\u9fff]',s): return s
    try: return s.encode('gb18030').decode('utf-8')
    except UnicodeError: pass
    try:                                                    # ét enkelt tegn slugt: 'St黶si' -> 'Stüssi'
        if re.fullmatch(r"[\w .'-]+",t:=s.encode('gbk').decode('cp1252')): return t
    except UnicodeError: pass
    return s
NA=re.compile(r'\+?\s*#?n[/.]?a\.?',re.I)      # 'n/a': rækkefølgen gælder, men tallet kendes ikke
SKIP=re.compile(r'favou?rite|breakdown|^\W*$',re.I)
def blocks(body):
    """Alle tabeller med overskriften lige over. En tabel, der aldrig blev lukket i opslaget, deles ved den næste overskrift."""
    for m in TABLE.finditer(body):
        pre=body[max(0,m.start()-400):m.start()]; pre=pre[pre.find('>')+1:] if pre.find('<')>pre.find('>') or '<' not in pre else pre
        lines=[l for l in (text(x) for x in re.split(r'<br ?/?>|</?div[^>]*>|</?table[^>]*>|</?tr>|</?td>',pre)) if l]
        label=lines[-1].rstrip(': ') if lines else ''
        raw=[[unmangle(text(x)) for x in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)] for r in re.findall(r'<tr>(.*?)</tr>',m[1],re.S)]
        while cut:=next((i for i,r in enumerate(raw) if i and len(r)==1 and (r[0].startswith('[table') or re.fullmatch(r'(gc|general classification|points|kom|youth|teams?)\s*:?',r[0],re.I))),0):
            yield label,[r for r in raw[:cut] if len(r)>1]
            label=raw[cut][0].rstrip(': ') if raw[cut][0][0]!='[' else raw[cut+1][0].rstrip(': ') if len(raw)>cut+1 and len(raw[cut+1])==1 else ''; raw=raw[cut+1:]
            while raw and len(raw[0])==1: raw=raw[1:]
        yield label,raw
NAMES=[]
def known(n):
    """Er det et holdnavn fra en af sæsonerne?"""
    if not NAMES:
        for p in sorted(glob.glob('data/ref/2*.json')):
            d=json.load(open(p,encoding='utf-8')); NAMES.extend({t['name'] for t in d['teams']}|{x[2] for x in d['riders'] if x[2] and x[2]!='Free Agent'})
        NAMES[:]=sorted({slug(n) for n in NAMES}|{'the-controlteam','controlteam','control-team','the-control-team'}-{''},key=len,reverse=True)
    return slug(n) in NAMES
def oneline(raw):
    """Rækker, hvor alt står i én celle ('1 Thomas Ziegler Yamaha - Greenpeace 2h55'39'): holdet findes blandt de kendte holdnavne."""
    if len(raw)<6 or sum(len(r)==1 for r in raw)<.9*len(raw) or sum(bool(re.match(r'(\d+|DNF|OTL) \S',r[0])) for r in raw if r)<.8*len(raw): return raw
    known('')
    out=[]
    for r in raw:
        m=re.match(r"(\d+|DNF|OTL) (.+?)((?: (?:\+ ?[\d'\":h]+(?: ?\(\d+\))?|s\.t\.|\d+h[\d'\"]+|\d+'[\d'\"]+|\d+)){0,2})$",re.sub(' Player$','',r[0])) if r else None
        if not m: out.append(r); continue
        w=m[2].split(' '); i=next((i for i in range(2,len(w)) if slug(' '.join(w[i:])) in NAMES),None) or next((i for i in range(1,len(w)) if slug(' '.join(w[i:])) in NAMES),None)
        v=re.findall(r"\+ ?[\d'\":h]+|s\.t\.|\S+",m[3])
        out.append([m[1],' '.join(w[:i]),' '.join(w[i:]),*v[-1:]] if i else [m[1],m[2],'?',*v[-1:]])
    # et ukendt hold: brug det, der går igen efter to navneord
    return out
def grouped(raw):
    """Holdtidskørsel, hvor holdet står alene på en linje over sine ryttere -> almindelige rytterrækker."""
    if sum(len(r)==3 and not r[2] and r[0].isdigit() for r in raw)<5 or raw[0][-1]: return raw
    out=[]; now=None
    for r in raw:
        if len(r)==3 and r[0].isdigit() and not r[2]: now=r
        elif len(r)==3 and now: out.append([now[0],r[1],now[1],r[2]])
    return out
def halves(L):
    """Etape og samlet stilling i én lang tabel: deles, hvor nummereringen begynder forfra."""
    for label,raw in L:
        cut=[i for i,r in enumerate(raw) if len(r)==4 and r[0] in('1','1.') and secs(r[3]) is not None]
        if len(cut)==2 and cut[1]-cut[0]>=60 and len(raw)-cut[1]>=60: yield 'stage',raw[:cut[1]]; yield 'gc',raw[cut[1]:]
        else: yield label,raw
def parse(page,final=False):
    """Som read(). Står resultatet i en smal tabel lige under 'Stage Result', og er der ellers intet resultat, læses den også."""
    r=read(page,final)
    if not {'stage','ttt'}&set(r[1]):
        wide=re.sub(r"(Results?[^<]{0,20}(?:<[^>]*>|\s){1,6})<table style='width:[1-9]\d%;'>",r"\1<table style='width:100%;'>",page)
        if wide!=page and {'stage','ttt'}&set((q:=read(wide,final))[1]): return q
    return r
def read(page,final=False):
    """-> (posted, tables, warnings). Tid: rækker er [pos, rytter, hold, sekunder efter]; point: [pos, rytter, hold, point].
    Holdlister ('teams' og holdtidskørsel 'ttt') er [pos, hold, sekunder efter]."""
    warn=[]; tables={}; cand=[]; rest=[]; late=[]
    start=page.find('forum_breadcrumbs'); body=page[start:]
    # '#1' er det første rigtige indlæg; over det kan der ligge en reklame-bot med dags dato.
    m=re.search(r'#1 Posted on (\d\d)-(\d\d)-(\d{4})',text(body[:60000]))
    if not m: warn.append('ingen dato fundet')
    posted=f'{m[3]}-{m[2]}-{m[1]}' if m else None
    B=[]
    for label,raw in halves((l,oneline(q)) for l,q in blocks(body)):
        while raw and len(raw[0])==1 and raw[0]!=['NC']: raw=raw[1:]
        if raw and len(raw)>5 and max(map(len,raw))>4:      # tomme kolonner til højre, ikke altid lige mange
            n=max([3]+[i+1 for r in raw for i,x in enumerate(r) if x])
            raw=[r[:n] for r in raw]
            num=[r for r in raw if r and r[0][:1].isdigit()]; tom=[i for i in range(1,n) if len(num)>5 and not any(len(r)>i and r[i] for r in num)]      # tomme kolonner midt i
            if tom and n-len(tom)>2: raw=[[x for i,x in enumerate(r) if i not in tom] for r in raw]
        hdr=[]
        while raw and (not any(raw[0]) or not raw[0][0].isdigit() and re.search(r'\b(rank|pos|name|nat)\b',' '.join(raw[0]),re.I)):
            if any(raw[0]) and not any(re.search(rx,label,re.I) for _,rx in KINDS) and raw[0][-1]=='General': label='Points' if 'Points' in raw[0] else 'KoM' if 'Mountain' in raw[0] else label
            hdr=raw[0]; raw=raw[1:]
        raw=[[re.sub(r'^\[table[^\]]*\]\s*|^\((\d+)\)$',lambda m:m[1] or '',r[0]),*r[1:]] if r else r for r in raw]; raw=grouped(raw) if raw else raw
        if raw and not raw[0][0].isdigit() and 'General Time' in raw[0]: raw=raw[1:]
        if len(raw)>=20 and sum(bool(len(r)==5 and r[0].isdigit() and secs(r[4]) is not None and re.search('[A-Za-z]{3}',r[3]) and not re.search(r'\d',r[2])) for r in raw)>.8*len(raw): raw=[[r[0],r[1]+' '+r[2],*r[3:]] if len(r)==5 else r for r in raw]      # for- og efternavn i hver sin kolonne
        if len(raw)>=10 and sum(len(r)==5 and r[3].isdigit() and r[4].isdigit() and r[0].isdigit() for r in raw)>.8*len(raw): raw=[[*r[:3],r[4]] if len(r)==5 else r for r in raw]      # dagens point og point i alt
        if (len(raw)>=40 or len(raw)>=10 and len(raw[1])==4 and re.search(r"[:'hs]",raw[1][3])) and len(raw[0])==4 and raw[0][0]=='1' and re.fullmatch(r'-?|winner|00:00',raw[0][3],re.I): raw=[[*raw[0][:3],"0'00"],*raw[1:]]      # vindertiden mangler: 0 betyder ukendt
        if len(raw)>1 and re.fullmatch('[a-z]',raw[0][0]) and raw[1][0]=='2': raw[0]=['1',*raw[0][1:]]                      # tastefejl i vinderens placering
        if len(raw)>4 and hdr and hdr[0] in('Name','Team') and all(len(x)==len(hdr) and x[0] and not x[0][0].isdigit() for x in raw) and "'" in raw[0][-1] and secs(raw[0][-1]) and all(re.match(r"\+|s.?t|\d",x[-1]) for x in raw): raw=[[str(i),*x] for i,x in enumerate(raw,1)]
        if len(raw)>=8 and all(len(x)==3 and not x[0] and re.search('[^\\W\\d]{2}',x[1]) for x in raw) and "'" in raw[0][2] and secs(raw[0][2]) and all(re.match(r"\+|s.?t",x[2]) for x in raw[1:]): raw=[[str(i),*x[1:]] for i,x in enumerate(raw,1)]; label='TTT'      # holdliste med trøjebillede i stedet for placering
        if len(raw)>10 and sum(not x[0] for x in raw)>=.4*len(raw) and all(len(x)==3 and (not x[0] and not x[2] or x[0].isdigit() and (secs(x[2]) is not None or re.match('s.?t',x[2]))) for x in raw): raw=[x for x in raw if x[0]]; label='TTT'      # holdets ryttere på linjen under
        if len(raw)>4 and all(len(x)==4 and x[0].isdigit() and not x[1] and x[2] for x in raw): raw=[[x[0],*x[2:]] for x in raw]; label='Teams' if re.search('team',label,re.I) and B else 'TTT'
        if len(raw)>3 and len(raw[0])+1==len(raw[1]) and raw[0][0]=='1' and all(x[-1][:1]=='+' or re.match('s.?t',x[-1]) for x in raw[1:4]): raw[0]=[*raw[0],"0'00"]
        # Fortsættelse af tabellen lige før, f.eks. top 20 og resten under 'Spoiler'.
        if raw and B and B[-1][1] and raw[0][0].isdigit() and B[-1][1][-1][0].isdigit() and len(raw)>=5 and int(raw[0][0])>5 and int(raw[0][0])-int(B[-1][1][-1][0]) in(0,1) and len(raw[0])==len(B[-1][1][-1]): B[-1][1].extend(raw)
        else: B.append(['' if final and len(label)>24 and len(raw)>=15 and B else label,raw])
    full=any(len(r)>=40 and any(len(q)==4 and re.search("['h]",q[3]) for q in r[:3]) for _,r in B)
    squads={slug(q[2]) for _,r in B if len(r)>=40 for q in r if len(q)==4}
    for label,raw in B:
        if not raw or raw==[['NC']]: continue
        pos=lambda r:re.search(r'\((\d+)\)$',r[-1])
        if len(raw)>=5 and all(r and pos(r) and not r[0].isdigit() for r in raw) and (all(len(r)==3 and slug(r[1]) in squads for r in raw) or all(len(r)==2 and slug(r[0]) in squads for r in raw)): raw=[[pos(r)[1],*r] for r in raw]      # placeringen står kun i parentes
        kinds=[k for k,rx in KINDS if len(label)<60 and re.search(rx,label,re.I)]
        kind=kinds[0] if kinds else None
        if label=='TTT':
            L=[]
            for i,x in enumerate(raw): L.append([int(x[0]),x[1],0 if not i else L[-1][2] if re.match('s.?t',x[2]) else secs(x[2]) or 0])
            late.append(['ttt',{'lead':secs(raw[0][2]) or 0,'rows':L},[],2])
            continue
        if kind=='youth' and not cand and len(raw)>=40 and len(raw[0])==4 and "'" in raw[0][3]: kind=None; kinds=[]; label=''          # første store tabel er etapen
        if kind=='gc' and len(raw)>=10 and len(raw[0])==4 and secs(raw[0][3]) and 'stage' not in {c[0] for c in cand} and (g:=next((c for c in cand if c[0]=='gc'),None)) and secs(raw[0][3])>1.3*(g[1].get('lead') or 1e9): g[0]='stage'
        if not cand and not late and not full and (kind in(None,'stage') or raw is B[0][1]) and 10<=len(raw)<40 and all(len(x) in(2,3) and x[0].isdigit() and re.match('[^\\W\\d]{2}',x[1]) and (len(x)<3 or re.match('[^\\W\\d]',x[2]) and not re.match('s.?t',x[2])) for x in raw):
            late.append(['stage',{'rows':[[int(x[0]),x[1],x[2] if len(x)>2 else '?',None] for x in raw]},[f'stage: kun de første {len(raw)}, uden tider'],2]); continue
        both=kind=='gc' and 'stage' in kinds and re.search('&|and',label)
        if len(raw)>1 and len(raw[0]) in(3,4) and len(raw[1])==len(raw[0]) and raw[0][0]=='1' and re.fullmatch(r'-|winner|00:00',raw[0][-1],re.I) and re.match(r"\+|s.?t",raw[1][-1]): raw[0]=[*raw[0][:-1],"0'00"]
        big=len(raw)>=40 and len(raw[0])==4 and raw[0][0].isdigit() and secs(raw[0][3]) is not None and re.search("['h:]",raw[0][3])
        if not kind and 15<=len(raw)<=40 and all(re.search(r'\(\d+\)$',r[-1]) and len(r)==3 for r in raw): kind='teams'
        timeless=not cand and len(raw)>=20 and all(len(r)==3 and r[0].isdigit() and secs(r[2]) is None and not re.match('s.?t',r[2]) and not re.search(r'\(\d+\)$',r[2]) for r in raw)     # placeringer uden tider
        if timeless: cand.append(['stage',{'rows':[[int(r[0]),r[1],r[2],None] for r in raw]},['stage: ingen tider i opslaget'],0]); continue
        if kind=='youth' and big and len(raw)>=100: kind=None                                                           # 'young' stod bare i teksten
        if big and len(raw)>=60: label=re.sub(r'favou?rites?|breakdown','',label,flags=re.I) or 'result'
        leak=not kinds and re.fullmatch(r"[\d'\"h+ .:s*t]*",label)      # 'overskriften' er bare sidste celle i tabellen før
        if leak and cand and len(raw)>=10 and sum(len(r)==4 for r in raw)>.9*len(raw) and secs(raw[0][3]) and "'" in raw[0][3]:
            st=next((c[1] for c in cand if c[0]=='stage'),None)
            if not st and (g:=next((c for c in cand if c[0]=='gc'),None)) and secs(raw[0][3])>1.5*(g[1].get('lead') or 1e9): g[0]='stage'; st=g[1]
            if st and 'gc' not in {c[0] for c in cand} and secs(raw[0][3])>1.2*(st.get('lead') or 1e9): kind='gc'; kinds=['gc']
        if (not re.search(r'\w',label) or not kinds) and cand and len(raw)>=(3 if leak and label else 15) and not(big and len(raw)>=100):      # trøjelister helt uden overskrift står altid i samme rækkefølge
            ks={k for k,*_ in cand}; four=sum(len(r)==4 for r in raw)>.9*len(raw)
            if four and all(r[3].isdigit() for r in raw[:10] if len(r)==4): label='points' if 'points' not in ks else 'mountains'
            elif four and len(raw[0])>3 and re.search("['h]",raw[0][3]) and 'points' in ks: label='youth'
            elif re.search("['h]",raw[0][-1]) and 'points' in ks and sum(len(r)==3 for r in raw)>.9*len(raw) and raw[0][0]=='1': label='teams'
            kind={'points':'points','mountains':'kom','youth':'youth','teams':'teams'}.get(label,kind)
        if SKIP.search(label) and not(big and not label): continue
        if big and kind in('points','kom','teams') and re.search("['h]",raw[0][3]): kind=None                          # tider kan ikke være point; ordet 'sprint' stod bare i teksten
        loose=not kind and big                                    # stor tabel uden brugbar overskrift
        if loose: ks={k for k,*_ in cand}; kind='stage' if 'stage' not in ks else 'gc' if 'gc' not in ks else 'youth'       # rækkefølgen er altid etape, samlet, ungdom
        unk=lambda r:len(r)==4 and (not r[3] or bool(re.fullmatch(r'#VALUE!|#N/A|more time|\?+',r[3],re.I)))
        if big and sum(map(unk,raw))>2: raw=[[*r[:3],'?'] if unk(r) else r for r in raw]        # tider mangler for de bageste
        width=C.Counter(len([x for x in r if x]) for r in [r for r in raw if r and r[0][:1].isdigit()] or raw).most_common(1)[0][0]
        if kind=='stage' and width==3 and raw[0][0].isdigit(): kind='ttt'
        if kind=='gc' and len(raw)<13 and sum(len(q)>=60 for _,q in B)>1: continue            # stilling før etapen, midt i teksten
        if kind=='stage' and full and len(raw)<30 and width==4: continue            # lille tabel i teksten, f.eks. et gammelt resultat
        if kind=='teams' and width>=4 and sum(len(r)>=4 and slug(r[2]) in squads for r in raw)>.6*len(raw): kind='youth'      # byttet om med holdlisten
        who={slug(q[1]):q[2] for _,x in B if len(x)>=40 for q in x if len(q)==4}
        if kind=='teams' and width==3 and sum(len(r)==3 and slug(r[1]) in who for r in raw)>.6*len(raw):      # holdet mangler i trøjelisten
            raw=[[r[0],r[1],who.get(slug(r[1]),''),r[2]] if len(r)==3 else r for r in raw]; width=4
            if kind=='teams': kind='youth'
        if kind=='youth' and width==3 and sum(len(r)==3 and r[0].isdigit() and slug(r[1]) in squads for r in raw)>.6*len(raw): kind='teams'      # forkert overskrift
        if not kind and not cand and sum(len(q)>=40 and len(q[0])==4 and bool(re.search("['h]",q[0][3])) for _,q in B)<2 and (5 if len(raw[0])>1 and '/' in raw[0][1] else 10)<=len(raw)<40 and sum(len(r)==4 for r in raw)>.7*len(raw) and raw[0][0]=='1' and secs(raw[0][3]) is not None and raw[0][1]: kind='stage'; warn.append(f'stage: kun de første {len(raw)} står i opslaget')
        if not kind:
            rest.append(raw)
            if len(raw)>=40: warn.append(f'ukendt tabel: {label[:50]!r}')
            continue
        if kind in('points','kom') and sum(bool(r) and (r[-1].isdigit() or bool(NA.fullmatch(r[-1]))) for r in raw)<.6*len(raw): continue      # sprint for sprint midt i teksten
        said=set(); otl=[]; every=warn; warn=[]
        def note(key,m):
            if key not in said: said.add(key); warn.append(f'{kind}: {m}')
        rows=[]; lead=None; gap=0; team=kind in('teams','ttt'); n=2 if team else 3; paren=0
        shared=kind=='stage' and sum(r[0]==raw[0][0] for r in raw)>3   # holdtidskørsel: holdets placering står ved alle ryttere
        for i,r in enumerate(raw,1):
            c=list(r)
            if all(re.fullmatch(r'\W*',x) for x in c[1:3]): continue          # '...' mellem uddrag
            if len(c)>1 and not c[0] and re.fullmatch(r'\d+\.?',c[1]): c=c[1:]
            if c and re.fullmatch(r'\d+\.',c[0]): c[0]=c[0][:-1]
            if kind in('points','kom') and len(c)==3 and c[0].isdigit() and c[2].isdigit(): c=[c[0],c[1],'',c[2]]
            while len(c)>n and not c[-1]: c.pop()
            if kind in('gc','youth') and len(c)==3 and not known(c[1]) and c[0].isdigit() and re.search(r'[^\W\d]{2}\S* \S*[^\W\d]{2}',c[1]) and (re.match(r'\+ ?\d|s\.t\.',c[2]) or re.match(r'\d+h\d',c[2])): c=[c[0],c[1],'',c[2]]          # holdet mangler i tabellen og findes i etapens resultat
            if team and len(c)>n+1 and re.fullmatch(r'\d+ ?\(\d+(?: ?\+ ?\d+)+\)',c[-1]): c.pop()          # placeringssum ved tidslighed står efter tiden
            if c[-2:]==['s.','t.']: c[-2:]=['s.t.']
            if c and re.fullmatch(r'OOT|OTL|DNF|DNS|DS?Q|HD',c[0],re.I): otl.append(c[1:n]); continue
            if len(c)==n and c[0].isdigit() and (g:=re.fullmatch(r"(.+?)\s*(\+ ?[\dh']+(?: \(\d+\))?|s\.t\.)",c[-1])): c[-1:]=[g[1],g[2]]   # hold og tid skrevet sammen
            if len(c)==n+1 and not c[0]: c[0]=str(i)
            if len(c)==n and not c[0].isdigit() or team and len(c)>n and not c[0].isdigit() and re.search(r'\(\d+\)$',c[-1]): c.insert(0,str(i))
            if len(c)>n+1: c=[*c[:n],next((x for x in c[n:] if re.search(r'\(\d+\)',x)),c[n] if kind not in('points','kom') and re.fullmatch(r'[-+=]?\d*',c[-1]) and re.search(r"[+'h]|s.?t",c[n]) else c[-1])]       # dagens tal + samlet: brug det samlede
            if len(c)==n+1 and re.fullmatch(r'OOT|OTL|DNF|DNS|DS?Q|HD|withdr\w+',c[-1],re.I): otl.append(c[1:n]); continue
            if len(c)!=n+1 or not c[0].isdigit(): warn.append(f'{kind}: række {i} sprunget over: {c}'); continue
            pos=int(c[0]); q=re.search(r'\s*\((\d+)\)+ ?\w?$',c[-1]); v=c[-1][:q.start()] if q else c[-1]
            if q: pos=int(q[1]); paren+=1
            if NA.fullmatch(v): v='0' if kind in('points','kom') else '?'
            if kind in('points','kom'):
                if not v.isdigit(): warn.append(f'{kind}: ulæseligt pointtal {v!r}'); continue
                val=int(v)
            elif re.fullmatch(r's\.?t\.?|so',v,re.I): val=gap
            elif v=='?': rows.append([pos,*c[1:-1],None]); continue
            else:
                val=secs(v.replace('`',''))
                if val is None: warn.append(f'{kind}: ulæselig tid {v!r}'); continue
                if lead is None: lead,val=(0,val) if '+' in v and rows==[] and pos>1 else (val,0)          # listen begynder ved nr. 11: afstanden gælder stadig til vinderen
                elif val>=lead>3600 and (team or '+' not in v): val-=lead                          # fuld tid i stedet for afstand
                elif '+' not in v and v!='0': note('plus',f'tid uden + i række {i}: {v!r}')
                if val<gap and not shared and not q: note('fald',f'tid falder i række {i}')
                gap=val
            if pos!=i and not shared and not q: note('pos',f'placering {pos} i række {i}')
            rows.append([pos,*c[1:-1],val])
        if paren: rows.sort(key=lambda r:r[0])     # tallet i parentes er den rigtige placering, også når rækkerne er rodet sammen
        if lead is not None and rows and (low:=min(r[-1] for r in rows if r[-1] is not None))<0:       # tider regnet fra en anden end den hurtigste
            lead+=low; rows=[[*r[:-1],r[-1] if r[-1] is None else r[-1]-low] for r in rows]
        mine,warn=warn,every
        if len(rows)<.5*(len(raw)-len(otl)): continue                          # noget helt andet end en resultattabel
        t={'lead':lead,'rows':rows} if lead is not None else {'rows':rows}
        if otl and kind=='stage': t['otl']=otl
        cand.append([kind,t,mine,1 if both or loose else 2])
        if both: cand.append(['stage',json.loads(json.dumps(t)),[],1])
    # Samme slags tabel flere gange: den største er resultatet, resten er uddrag i teksten. Ved lige store: rigtig overskrift først, dernæst den sidste.
    ks=[c[0] for c in cand]
    if late and not {'stage','ttt'}&set(ks) and (late[0][0]=='stage' or sum(known(r[1]) for r in late[0][1]['rows'])>.6*len(late[0][1]['rows'])): cand.append(late[0]); ks.append(late[0][0])      # nødløsning, når intet andet er etapen
    if ks.count('gc')>1 and not {'stage','ttt'}&set(ks) and len(cand[ks.index('gc')][1]['rows'])>=40: cand[ks.index('gc')][0]='stage'      # etapen står fejlagtigt som 'General classification'
    for k in('stage','gc','ttt','points','kom','youth','teams'):
        L=[(min(len(t['rows']),40) if k in('stage','gc') else len(t['rows']),q,i,t,m) for i,(kk,t,m,q) in enumerate(cand) if kk==k]
        if not L: continue
        if k=='stage' and 'gc' not in ks and len(L)>1 and not re.search(r'(?i)<title>[^<]*(champion|stage|etape|olympic)',page):      # enkeltstart over to dage (endagsløb): resultatet er den samlede tid, ikke første afdeling
            A=sorted((x for x in L if len(x[3]['rows'])>=30 and x[3].get('lead')),key=lambda x:-x[3]['lead'])
            if len(A)>1 and A[1][3]['lead']>1800 and 1.8<A[0][3]['lead']/A[1][3]['lead']<2.3 and len(A[0][3]['rows'])>=.9*len(A[1][3]['rows']): L=A[:1]
        best=max(L,key=lambda x:(x[0],x[1],-x[2] if k=='stage' else x[2])); tables[k]=best[3]; warn+=best[4]
        if 'otl' in best[3]: tables['otl']=best[3].pop('otl')
    if tables.get('gc') and not {'points','kom'}&set(tables):         # overskrifterne er hele sætninger: brug den faste rækkefølge
        num=[r for r in rest if 8<=len(r)<=200 and all(len(q)==4 and q[0].isdigit() and q[3].isdigit() for q in r)]
        if len(num)==2:
            for k,r in zip(('points','kom'),num): tables[k]={'rows':[[int(a),b,c,int(d)] for a,b,c,d in r]}
        for k,w in(('youth',4),('teams',3)):
            L=[r for r in rest if len(r)>=5 and r[0][0]=='1' and all(len(q)==w and q[0].isdigit() and (secs(q[-1]) is not None or q[-1]=='s.t.') for q in r) and "h" in r[0][-1]]
            if L and k not in tables:
                g=0; out=[]
                for i,q in enumerate(L[-1]): g=0 if not i else g if q[-1]=='s.t.' else secs(q[-1]); out.append([int(q[0]),*q[1:-1],g])
                tables[k]={'lead':secs(L[-1][0][-1]),'rows':out}
    home={r[1]:r[2] for k in('gc','stage') for r in tables.get(k,{'rows':[]})['rows']}
    for k in('points','kom'):
        for r in tables.get(k,{'rows':[]})['rows']: r[2]=r[2] or home.get(r[1],'')
    return posted,tables,warn
def stage_type(tb):
    """Holdtidskørsel kendes på holdlisten; enkeltstart gættes ud fra kort vindertid og få i samme tid."""
    st=tb.get('stage')
    if 'ttt' in tb or st and sum(r[0]==1 for r in st['rows'])>3: return 'TTT'
    if st and len(st['rows'])>=20 and len({r[2] for r in st['rows'][:5]})==1 and st['rows'][0][2] and st['rows'][4][3] is not None and st['rows'][4][3]<=5: return 'TTT'      # samme hold på de fem første pladser
    if st and len(st['rows'])>=20 and st['rows'][9][3] is not None and st['rows'][9][3]<=2 and len({r[2] for r in st['rows'][:10]})==2 and all(r[2] for r in st['rows'][:10]): return 'TTT'     # to hold side om side øverst
    if not st or not st.get('lead'): return None
    r=[x[3] for x in st['rows']]; same=sum(a==b for a,b in zip(r,r[1:]))/max(1,len(r)-1)
    if st['lead']<80*60 and same<.5: return 'ITT'
