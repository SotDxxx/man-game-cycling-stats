"""Henter tråde fra KUN de tilladte delfora på pcmdaily.com.
Alle tråde gemmes lokalt, så samme side ikke hentes to gange, og der er en pause for hver femte side."""
import codecs,html,os,re,subprocess,time
BASE='https://pcmdaily.com/forum/'
FORUMS={28:'PT/PTHC',37:'HC/C1',124:'C2HC/C2'}
ALLOWED={**FORUMS,45:'Other'}      # 45: mesterskaber og Tour de l'Avenir (hentes af champs.py)
DELAY=float(os.environ.get('MGCS_DELAY','1')); BURST=5; _n=0      # fem kald i træk, så et sekunds pause
CACHE=os.environ.get('MGCS_CACHE','cache')
# Forummet blander utf-8 og windows-1252 på samme side: læs utf-8, og fald tilbage tegn for tegn.
def _fb(e): return e.object[e.start:e.end].decode('cp1252','replace'),e.end
codecs.register_error('cp1252fb',_fb)
def decode(b): return b.decode('utf-8','cp1252fb')
def _get(u):
    global _n
    if _n and _n%BURST==0: time.sleep(DELAY)
    _n+=1
    r=subprocess.run(['curl','-sS','-f','-m','40','--retry','2','--retry-delay','10','-A','ManGameCyclingStats/0.1',u],capture_output=True)
    if r.returncode: raise IOError(u+' '+r.stderr.decode())
    return r.stdout
def listing(forum,row=0):
    """[(tråd-id, titel)] for én side af et delforum."""
    if forum not in ALLOWED: raise ValueError('ikke tilladt delforum')
    x=decode(_get(f'{BASE}viewforum.php?forum_id={forum}&rowstart={row}'))
    return [(int(a),html.unescape(b).strip()) for a,b in re.findall(r"viewthread\.php\?thread_id=(\d+)'[^>]*>([^<]+)",x)]
def forum_of(page):
    m=re.search(r"forum_breadcrumbs.*?viewforum\.php\?forum_id=(\d+)",page,re.S)
    return int(m[1]) if m else None
def thread(tid,force=False):
    """Side 1 af en tråd. Afvises hvis brødkrummen ikke peger på et tilladt delforum."""
    p=f'{CACHE}/{tid}.html'
    if force or not os.path.exists(p):
        b=_get(f'{BASE}viewthread.php?thread_id={tid}')
        if forum_of(decode(b)) not in ALLOWED: raise ValueError(f'tråd {tid} ligger uden for de tilladte delfora')
        os.makedirs(CACHE,exist_ok=True); open(p,'wb').write(b)
    return decode(open(p,'rb').read())
def rest(tid,html,force=False):
    """Side 2 og frem, når resultatet først står dér."""
    m=re.search(r'Page\s+\d+\s+of\s+(\d+)',re.sub('<[^>]+>|&nbsp;',' ',html)); out=''
    for n in range(1,min(int(m[1]),4) if m else 1):
        p=f'{CACHE}/{tid}-{n+1}.html'
        if force or not os.path.exists(p): open(p,'wb').write(_get(f'{BASE}viewthread.php?thread_id={tid}&rowstart={20*n}'))
        x=decode(open(p,'rb').read()); out+=x[x.find('forum_breadcrumbs'):]
    return out
