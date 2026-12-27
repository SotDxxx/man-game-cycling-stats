"""Point efter spillets officielle skala (data/ref/points-<sæson>.json).
Etapeløb: slutstilling + etaper + dagsbonus til førende (ikke på sidste etape) + point/bjerg/ungdom + holdkonkurrence (holdets 5 bedste i GC)."""
import json,math,os
SCALE={}
def scale(y):
    p=f'data/ref/points-{y}.json'
    if y not in SCALE:
        SCALE[y]=s=json.load(open(p,encoding='utf-8')) if os.path.exists(p) else None
        if s and 'Monterrey TTT' in s['ttt']:                    # til og med 2021: én fælles kolonne for de mindre endagsholdtidskørsler
            for c in('C1 TTT','C2 TTT'): s['ttt'].setdefault(c,s['ttt']['Monterrey TTT'])
    return SCALE[y]
MONUMENTS={'milano-san-remo','ronde-van-vlaanderen','paris-roubaix','liege-bastogne-liege','giro-di-lombardia'}
def columns(sl,level):
    """(kolonne i etapeløb, kolonne i endagsløb, kolonne i holdtidskørsel som endagsløb)"""
    base={'C2HC':'C2HC','PT':'Other ProTour','PTHC':'PTHC','HC':'Continental HC','C1':'Continental C1','C2':'Continental C2'}.get(level)
    tour={'tour-de-france':'Tour de France','giro-d-italia':'Giro / Vuelta','vuelta-a-espana':'Giro / Vuelta'}.get(sl,base)
    return tour,'ProTour Monuments' if sl in MONUMENTS and level=='PT' else base,{'PT':'Copenhagen - Malmo','PTHC':'Copenhagen - Malmo','C1':'C1 TTT','HC':'C1 TTT','C2':'C2 TTT','C2HC':'C2 TTT'}.get(level)
def at(T,pos,part='pos'):
    # Spillet bruger aldrig halve point: hver tildeling rundes op.
    if part=='pos' and pos>len(T['pos']): return math.ceil(next((v for lim,v in T['over'] if pos<=lim),0))
    L=T[part]; return math.ceil(L[pos-1]) if 0<pos<=len(L) else 0
def ttt(T,order,teampos):
    """order: [(rytter, hold)] i målrækkefølge; de fem første på hvert hold får point."""
    n={}; out={}
    for r,t in order:
        n[t]=n.get(t,0)+1
        if n[t]<=5 and t in teampos and (v:=at(T,teampos[t])): out[r]=v
    return out
