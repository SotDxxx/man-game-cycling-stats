"""Statistik pr. kategori (Races > Categories > Statistics). Hver kategori får én fil med et kort referat af hvert løb:
vinder og top 3, etapevindere og hvem der bar trøjerne efter hver etape. Selve listerne regnes ud på siden."""
import json
def dump(races,riders,teams,line,iso,out):
    G={}
    for r in races: G.setdefault(r['cat'],[]).append(r)
    for c,L in G.items():
        RX,TX={},{}; E=[]
        for r in sorted(L,key=lambda r:(-r['season'],r['name'])):
            d=json.load(open(f"site/data/races/{r['id']}.json",encoding='utf-8'))
            if not d['stages'] or not d['riders']: continue
            R=lambda i:RX.setdefault(d['riders'][i][0],len(RX)); T=lambda i:TX.setdefault(d['teamlist'][i][0],len(TX)); one=bool(r['oneday']); S=[s for s in d['stages'] if s['n']!='final']
            def first(q): return q['rows'][0] if q and q.get('rows') and q['rows'][0][0]==1 else None
            e={'id':r['id'],'l':r['line'],'n':r['name'],'y':r['season'],'f':r['nat'],'o':int(one)}
            if one:
                s=d['stages'][0]; q=s['t'].get('stage')
                if s['type']=='TTT':
                    if x:=first(s['t'].get('ttt')): e['tt']=[T(x[1])]
                    elif x:=first(q): e['tt']=[T(x[2])]
                    q=None
            else:
                e['s']=[]; e['w']={k:[] for k in('gc','points','kom','youth')}; e['tt']=[]
                for s in S:
                    x=first(s['t'].get('stage'))
                    if s['type']=='TTT':
                        z=first(s['t'].get('ttt'))
                        if z or x: e['tt'].append(T(z[1] if z else x[2]))
                    elif x: e['s'].append([R(x[1]),T(x[2]),s['n'],int(s['type']=='ITT')])
                    for k in e['w']:
                        if x:=first(s['t'].get(k)): e['w'][k].append(R(x[1]))
                q=None
                if r['done']:
                    last=d['stages'][-1]['t']; q=last.get('gc'); e['j']={k:R(x[1]) for k in('points','kom','youth') if (x:=first(last.get(k)))}
                    if x:=first(last.get('teams')): e['j']['teams']=T(x[1])
            if first(q): e['p']=[[R(x[1]),T(x[2]),x[3]] for x in q['rows'][:3]]
            E.append(e)
        out(f"cat/{c.replace(' ','-').replace('/','_')}.json",{'r':[[k,riders[k]['name'],iso(k),int(riders[k]['born'][:4]) if riders[k].get('born') else None] for k in RX],'t':[[k,teams[k]['name'],teams[k].get('nat'),line[k]] for k in TX],'e':E})
