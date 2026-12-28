"""Holdarkivet på forummet (tråd 15666): hold, manager, division, slutplacering og trup med flag for alle sæsoner fra 2007."""
import re,html,json,sys,collections as C
def read(B):
    B=re.sub(r"<img[^>]*?flags/(\w\w)\.png[^>]*>",r"\n¤\1 ",B,flags=re.I); B=re.sub(r'<[^>]+>','',re.sub(r'<br ?/?>|</t[dr]>|</div>|</p>','\n',B))
    L=[re.sub(r'\s+',' ',x).strip() for x in html.unescape(B).split('\n')]; L=[x for x in L if x]; out=[]; now=None; mode=None
    for i,x in enumerate(L):
        if re.match(r'^20[012]\d\b',x) and len(x)<40 and i>1 and not L[i-1].startswith('¤') and not L[i-2].startswith('¤'):
            rest=x[4:]+' '+L[i+1]; m=re.search(r'\b(PT|PCT|CT|DEV)\b',rest); r=re.search(r'\b(\d+)(?:st|nd|rd|th)\b',rest)
            now={'name':L[i-2],'manager':L[i-1],'season':int(x[:4]),'div':m and m[1],'rank':r and int(r[1]),'riders':[]}; out.append(now); mode='head'; continue
        if now is None: continue
        if m:=re.match(r'^(.*?)\s*[\[(](\d+) riders?[\])]',x,re.I):
            mode='team' if re.match('team',m[1],re.I) else 'out' if 'loan' in m[1].lower() else 'extra'
            if mode=='team': now['n']=int(m[2])
            continue
        if x.startswith('¤') and mode in('team','extra','out'):
            n=x[3:].strip()
            if not n and i+1<len(L) and not L[i+1].startswith('¤'): n=L[i+1]
            tag=re.search(r'[\[({]\s*(loan|sta\w+)',n,re.I); n=re.sub(r'\s*[\[({].*$','',n)
            if n and mode!='out': now['riders'].append([n,x[1:3].lower(),(tag[1].lower()[:4] if tag else '')])
    return [t for t in out if t['riders']]
if __name__=='__main__':
    A=read(open(sys.argv[1],encoding='utf-8').read()); json.dump(A,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
    print(len(A),sorted(C.Counter(t['season'] for t in A).items()))
