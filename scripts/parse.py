"""Tolker en resultattråd til tal. Ingen AI: kun faste regler, og alt tvivlsomt giver en advarsel."""
import collections as C,html,json,re,unicodedata
KINDS=[('youth',r'young|youth|u25|u23|\bwhite'),('points',r'point|sprint|^p\b\W*$|\bgreen'),('kom',r'mountain|kom|climb|polka'),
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
    t=re.sub(r'\s*-\s*(finished|done|results?)$','',t,flags=re.I)
    t=re.sub(r'\b(stage) (one|two|three|four|five|six|seven|eight|nine|ten)\b',lambda m:'Stage '+str('one two three four five six seven eight nine ten'.split().index(m[2].lower())+1),t,flags=re.I); t=re.sub(r'^\[\w+\]\s*','',t)
    if m:=re.match(r'(.+?)[\s:,–|-]+(?:stage|etape) ?(\d+)\b',t,re.I): return m[1].strip(),int(m[2])
    if m:=re.match(r'(.+?)\s+-\s+S(\d+)$',t): return m[1].strip(),int(m[2])
    if m:=re.match(r'(.+?)[\s:,–-]+prologue\b',t,re.I): return m[1].strip(),0
    if m:=re.match(r'(.+?)[\s:,–-]+final (?:result|standing|gc|classification)s?\b',t,re.I): return m[1].strip(),'final'
    return t,None
def secs(s):
    """'6h16'34' / '17'52' / '+ 1h06'39' / '+ 35' -> sekunder. None hvis det ikke er en tid."""
    s=re.sub(r'^\D*?(\d\d?):(\d\d):(\d\d)$',r"\1h\2'\3",s.strip()); s=re.sub(r'[/d,.;]+$','',s)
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
    if not re.search(r'[\u3400-\u9fff]',s): return s
    try: return s.encode('gb18030').decode('utf-8')
    except UnicodeError: return s
SKIP=re.compile(r'favou?rite|breakdown|^\W*$',re.I)
def blocks(body):
    """Alle tabeller med overskriften lige over. En tabel, der aldrig blev lukket i opslaget, deles ved den næste overskrift."""
    for m in TABLE.finditer(body):
        pre=body[max(0,m.start()-400):m.start()]; pre=pre[pre.find('>')+1:] if pre.find('<')>pre.find('>') or '<' not in pre else pre
        lines=[l for l in (text(x) for x in re.split(r'<br ?/?>|</?div[^>]*>|</?table[^>]*>|</?tr>|</?td>',pre)) if l]
        label=lines[-1].rstrip(': ') if lines else ''
        raw=[[unmangle(text(x)) for x in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)] for r in re.findall(r'<tr>(.*?)</tr>',m[1],re.S)]
        while cut:=next((i for i,r in enumerate(raw) if i and len(r)==1 and r[0].startswith('[table')),0):
            yield label,[r for r in raw[:cut] if len(r)>1]
            label=raw[cut+1][0].rstrip(': ') if len(raw)>cut+1 and len(raw[cut+1])==1 else ''; raw=raw[cut+1:]
            while raw and len(raw[0])==1: raw=raw[1:]
        yield label,raw
def grouped(raw):
    """Holdtidskørsel, hvor holdet står alene på en linje over sine ryttere -> almindelige rytterrækker."""
    if sum(len(r)==3 and not r[2] and r[0].isdigit() for r in raw)<5 or raw[0][-1]: return raw
    out=[]; now=None
    for r in raw:
        if len(r)==3 and r[0].isdigit() and not r[2]: now=r
        elif len(r)==3 and now: out.append([now[0],r[1],now[1],r[2]])
    return out
def parse(page):
    """-> (posted, tables, warnings). Tid: rækker er [pos, rytter, hold, sekunder efter]; point: [pos, rytter, hold, point].
    Holdlister ('teams' og holdtidskørsel 'ttt') er [pos, hold, sekunder efter]."""
    warn=[]; tables={}; cand=[]; rest=[]
    start=page.find('forum_breadcrumbs'); body=page[start:]
    # '#1' er det første rigtige indlæg; over det kan der ligge en reklame-bot med dags dato.
    m=re.search(r'#1 Posted on (\d\d)-(\d\d)-(\d{4})',text(body[:60000]))
    if not m: warn.append('ingen dato fundet')
    posted=f'{m[3]}-{m[2]}-{m[1]}' if m else None
    B=[]
    for label,raw in blocks(body):
        while raw and len(raw[0])==1 and raw[0]!=['NC']: raw=raw[1:]
        while raw and (not any(raw[0]) or not raw[0][0].isdigit() and re.search(r'\b(rank|pos|name|nat)\b',' '.join(raw[0]),re.I)): raw=raw[1:]
        raw=[[re.sub(r'^\[table[^\]]*\]\s*|^\((\d+)\)$',lambda m:m[1] or '',r[0]),*r[1:]] if r else r for r in raw]; raw=grouped(raw) if raw else raw
        # Fortsættelse af tabellen lige før, f.eks. top 20 og resten under 'Spoiler'.
        if raw and B and B[-1][1] and raw[0][0].isdigit() and B[-1][1][-1][0].isdigit() and len(raw)>=5 and int(raw[0][0])>5 and int(raw[0][0])-int(B[-1][1][-1][0]) in(0,1) and len(raw[0])==len(B[-1][1][-1]): B[-1][1].extend(raw)
        else: B.append([label,raw])
    full=any(len(r)>=40 and any(len(q)==4 and re.search("['h]",q[3]) for q in r[:3]) for _,r in B)
    squads={slug(q[2]) for _,r in B if len(r)>=40 for q in r if len(q)==4}
    for label,raw in B:
        if not raw or raw==[['NC']]: continue
        kinds=[k for k,rx in KINDS if len(label)<60 and re.search(rx,label,re.I)]
        kind=kinds[0] if kinds else None
        both=kind=='gc' and 'stage' in kinds and re.search('&|and',label)
        big=len(raw)>=40 and len(raw[0])==4 and raw[0][0].isdigit() and secs(raw[0][3]) and re.search("['h:]",raw[0][3])
        if not kind and 15<=len(raw)<=40 and all(re.search(r'\(\d+\)$',r[-1]) and len(r)==3 for r in raw): kind='teams'
        timeless=not cand and len(raw)>=20 and all(len(r)==3 and r[0].isdigit() and secs(r[2]) is None and not re.match('s.?t',r[2]) for r in raw)     # placeringer uden tider
        if timeless: cand.append(['stage',{'rows':[[int(r[0]),r[1],r[2],None] for r in raw]},['stage: ingen tider i opslaget'],0]); continue
        if SKIP.search(label) and not(big and not label): continue
        if big and kind in('points','kom','teams') and re.search("['h]",raw[0][3]): kind=None                          # tider kan ikke være point; ordet 'sprint' stod bare i teksten
        loose=not kind and big                                    # stor tabel uden brugbar overskrift
        if loose: ks={k for k,*_ in cand}; kind='stage' if 'stage' not in ks else 'gc' if 'gc' not in ks else 'youth'       # rækkefølgen er altid etape, samlet, ungdom
        width=C.Counter(len([x for x in r if x]) for r in raw).most_common(1)[0][0]
        if kind=='stage' and width==3 and raw[0][0].isdigit(): kind='ttt'
        if kind=='stage' and full and len(raw)<30 and width==4: continue            # lille tabel i teksten, f.eks. et gammelt resultat
        if kind=='teams' and width>=4 and sum(len(r)>=4 and slug(r[2]) in squads for r in raw)>.6*len(raw): kind='youth'      # byttet om med holdlisten
        if kind=='youth' and width==3 and sum(len(r)==3 and r[0].isdigit() and slug(r[1]) in squads for r in raw)>.6*len(raw): kind='teams'      # forkert overskrift
        if not kind:
            rest.append(raw)
            if len(raw)>=40: warn.append(f'ukendt tabel: {label[:50]!r}')
            continue
        if kind in('points','kom') and sum(bool(r) and r[-1].isdigit() for r in raw)<.6*len(raw): continue      # sprint for sprint midt i teksten
        said=set(); otl=[]; every=warn; warn=[]
        def note(key,m):
            if key not in said: said.add(key); warn.append(f'{kind}: {m}')
        rows=[]; lead=None; gap=0; team=kind in('teams','ttt'); n=2 if team else 3; paren=0
        shared=kind=='stage' and sum(r[0]==raw[0][0] for r in raw)>3   # holdtidskørsel: holdets placering står ved alle ryttere
        for i,r in enumerate(raw,1):
            c=list(r)
            if len(c)>1 and not c[0] and re.fullmatch(r'\d+\.?',c[1]): c=c[1:]
            if c and re.fullmatch(r'\d+\.',c[0]): c[0]=c[0][:-1]
            if kind in('points','kom') and len(c)==3 and c[0].isdigit() and c[2].isdigit(): c=[c[0],c[1],'',c[2]]
            while len(c)>n and not c[-1]: c.pop()
            if c[-2:]==['s.','t.']: c[-2:]=['s.t.']
            if c and re.fullmatch(r'OOT|OTL|DNF|DNS|DSQ|HD',c[0],re.I): otl.append(c[1:n]); continue
            if len(c)==n and c[0].isdigit() and (g:=re.fullmatch(r"(.+?)\s*(\+ ?[\dh']+(?: \(\d+\))?|s\.t\.)",c[-1])): c[-1:]=[g[1],g[2]]   # hold og tid skrevet sammen
            if len(c)==n+1 and not c[0]: c[0]=str(i)
            if len(c)==n and not c[0].isdigit() or team and len(c)>n and not c[0].isdigit() and re.search(r'\(\d+\)$',c[-1]): c.insert(0,str(i))
            if len(c)>n+1: c=[*c[:n],next((x for x in c[n:] if re.search(r'\(\d+\)',x)),c[n] if kind not in('points','kom') and re.fullmatch(r'[-+=]?\d*',c[-1]) and re.search(r"[+'h]|s.?t",c[n]) else c[-1])]       # dagens tal + samlet: brug det samlede
            if len(c)==n+1 and re.fullmatch(r'OOT|OTL|DNF|DNS|DSQ|HD',c[-1],re.I): otl.append(c[1:n]); continue
            if len(c)!=n+1 or not c[0].isdigit(): warn.append(f'{kind}: række {i} sprunget over: {c}'); continue
            pos=int(c[0]); q=re.search(r'\s*\((\d+)\)+ ?\w?$',c[-1]); v=c[-1][:q.start()] if q else c[-1]
            if q: pos=int(q[1]); paren+=1
            if kind in('points','kom'):
                if not v.isdigit(): warn.append(f'{kind}: ulæseligt pointtal {v!r}'); continue
                val=int(v)
            elif re.fullmatch(r's\.?t\.?|so',v,re.I): val=gap
            else:
                val=secs(v.replace('`',''))
                if val is None: warn.append(f'{kind}: ulæselig tid {v!r}'); continue
                if lead is None: lead,val=val,0
                elif val>=lead>3600 and (team or '+' not in v): val-=lead                          # fuld tid i stedet for afstand
                elif '+' not in v and v!='0': note('plus',f'tid uden + i række {i}: {v!r}')
                if val<gap and not shared and not q: note('fald',f'tid falder i række {i}')
                gap=val
            if pos!=i and not shared and not q: note('pos',f'placering {pos} i række {i}')
            rows.append([pos,*c[1:-1],val])
        if paren: rows.sort(key=lambda r:r[0])     # tallet i parentes er den rigtige placering, også når rækkerne er rodet sammen
        if lead is not None and rows and (low:=min(r[-1] for r in rows))<0:       # tider regnet fra en anden end den hurtigste
            lead+=low; rows=[[*r[:-1],r[-1]-low] for r in rows]
        mine,warn=warn,every
        if len(rows)<.5*(len(raw)-len(otl)): continue                          # noget helt andet end en resultattabel
        t={'lead':lead,'rows':rows} if lead is not None else {'rows':rows}
        if otl and kind=='stage': t['otl']=otl
        cand.append([kind,t,mine,1 if both or loose else 2])
        if both: cand.append(['stage',json.loads(json.dumps(t)),[],1])
    # Samme slags tabel flere gange: den største er resultatet, resten er uddrag i teksten. Ved lige store: rigtig overskrift først, dernæst den sidste.
    ks=[c[0] for c in cand]
    if ks.count('gc')>1 and not {'stage','ttt'}&set(ks) and len(cand[ks.index('gc')][1]['rows'])>=40: cand[ks.index('gc')][0]='stage'      # etapen står fejlagtigt som 'General classification'
    for k in('stage','gc','ttt','points','kom','youth','teams'):
        L=[(min(len(t['rows']),40) if k in('stage','gc') else len(t['rows']),q,i,t,m) for i,(kk,t,m,q) in enumerate(cand) if kk==k]
        if not L: continue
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
    if st and len(st['rows'])>=20 and len({r[2] for r in st['rows'][:5]})==1 and st['rows'][4][3] is not None and st['rows'][4][3]<=5: return 'TTT'      # samme hold på de fem første pladser
    if st and len(st['rows'])>=20 and st['rows'][9][3] is not None and st['rows'][9][3]<=2 and len({r[2] for r in st['rows'][:10]})==2: return 'TTT'     # to hold side om side øverst
    if not st or not st.get('lead'): return None
    r=[x[3] for x in st['rows']]; same=sum(a==b for a,b in zip(r,r[1:]))/max(1,len(r)-1)
    if st['lead']<80*60 and same<.5: return 'ITT'
