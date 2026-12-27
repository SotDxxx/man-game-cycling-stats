{
const $=s=>document.querySelector(s),main=$('#main'),cache={};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
let ver='',fresh=false;const wipe=()=>{for(const k in cache)delete cache[k];ver=''}; // oversigten hentes altid frisk; resten mærkes med dens version, så gammelt og nyt aldrig blandes
const get=p=>cache[p]??=(p=='index.json'?fetch('data/'+p,{cache:'no-cache'}):fetch(`data/${p}?v=${ver}`)).then(r=>{if(!r.ok)throw Error(p);return r.json()}).catch(e=>{delete cache[p];throw e});
const slug=s=>s.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/ø/gi,'o').replace(/ł/gi,'l').replace(/æ/gi,'ae').replace(/đ/gi,'d').toLowerCase().replace(/[^a-z0-9]+/g,'-');
const crc=s=>{let c=-1;for(const b of new TextEncoder().encode(s)){c^=b;for(let i=0;i<8;i++)c=c>>>1^(c&1?0xEDB88320:0)}return(c^-1)>>>0};
const two=n=>String(n).padStart(2,'0');
const time=s=>s>=3600?`${s/3600|0}:${two((s%3600)/60|0)}:${two(s%60)}`:`${s/60|0}:${two(s%60)}`;
const gap=s=>'+'+time(s);
let FL={};
const F=c=>{const f=FL[c];return f?`<i class="f" role="img" aria-label="${esc(f[1])}" title="${esc(f[1])}" style="background-position:-${f[0]%16*20}px -${(f[0]/16|0)*15}px"></i>`:''};
const day=d=>{const[y,m,a]=d.split('-');return`${+a} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[m-1]} ${y}`};
const R=(k,n,c)=>F(c)+`<a href="#rider--${esc(k)}">${esc(n)}</a>`,T=(k,n,c,w)=>F(c)+`<a href="#team--${esc(k)}">${esc(n)}</a>`+(w?WC:'');
const TIP='data-tip="Wildcard: MG Points not calculated in rankings"',WC=` <span class="wc" ${TIP}>WC</span>`;
const tk=(t,y)=>slug(t).replace(/^-|-$/g,'')+'-'+y;
const Y0=['#fff','#7d8a88'],TM=['#9aa7b0','#5c6870'],JERSEY={ // [farve, kant, prikker]
  tour:{gc:['#ffd900','#a88a00'],points:['#1fa34a','#126a2f'],kom:['#fff','#b5423b','#e0251b'],youth:Y0,teams:TM},
  giro:{gc:['#f58ab5','#b8447a'],points:['#8e2a8b','#5b1759'],kom:['#1f6fd0','#134a8d'],youth:Y0,teams:TM},
  vuelta:{gc:['#d81e27','#8f0f16'],points:['#1fa34a','#126a2f'],kom:['#fff','#3a63a8','#1f5fc4'],youth:Y0,teams:TM}};
const NAME={stage:'Stage',gc:'GC',points:'Points',kom:'KOM',youth:'Youth',teams:'Teams'},LONG={gc:'General classification',points:'Points classification',kom:'Mountains classification',youth:'Youth classification',teams:'Team classification'};
const J=(k,id='')=>{const c=JERSEY[/giro-d-italia/.test(id)?'giro':/vuelta-a-espana/.test(id)?'vuelta':'tour'][k];return`<svg class="j" viewBox="0 0 18 16" aria-hidden="true"><path d="M6 1 1 3.500 2.500 8 5 7v8h8V7l2.500 1L17 3.500 12 1Q9 4 6 1Z" fill="${c[0]}" stroke="${c[1]}"/>${c[2]?[[4,4.500],[7,5.500],[11,5.500],[14,4.500],[9,8.300],[7,11],[11,11],[9,13.300]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="1.15" fill="${c[2]}"/>`).join(''):''}</svg>`};
const winner=(l,y)=>l[2]?R(l[2],l[3],l[5]):l[4]?T(tk(l[4],y),l[4],l[5]):'';
const tbl=(h,rows)=>`<table><thead><tr>${h.map(([t,c])=>`<th class="${c||''}">${t}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map((c,i)=>`<td class="${h[i][1]||''}${i==0&&c===1?' w':''}">${c??''}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
const ds=d=>day(d).replace(/ \d+$/,'');
const dm=d=>d.slice(8)+'.'+d.slice(5,7);
const page=(t,sub,body,band='',crumb='')=>{main.dataset.band=band;document.title=(t=='Man-Game Cycling Stats'?'':t+' | ')+'Man-Game Cycling Stats';main.innerHTML=`<div class="title"><div class="wrap"><h1>${esc(t)}${crumb}</h1>${sub?`<p>${sub}</p>`:''}</div></div><div class="wrap">${body}</div>`};
const stg=(r,n)=>n=='day'?'Result':n=='final'?'Final result':n==0?'Prologue':typeof n=='number'?'Stage '+n:LONG[n];
const link=(id,n)=>`#race--${id}`+(n=='day'?'--stage-1':typeof n=='number'?`--stage-${n}`:n=='final'?'':`--end--${n}`);
const num=v=>v?v.toLocaleString('en-GB'):'',wcp=v=>v?`<span class="wp" ${TIP}>${num(v)}</span>`:'';
const DIV={PT:'Pro Tour',PCT:'Pro Continental Tour',CT:'Continental Tour',DEV:'Development teams'};
const MG=m=>String(m||'').split(' & ').filter(Boolean).map(n=>`<a href="#manager--${esc(mk(n))}">${esc(n)}</a>`).join(' & '),mk=n=>slug(n).replace(/^-|-$/g,'')||encodeURIComponent(n);
const boss=(t,k)=>String(t[8]||'').split(' & ').some(n=>n&&mk(n)==k);
const rname=(I,id)=>I.races.find(r=>r.id==id)?.name||id;
const best=(I,y,i)=>I.riders.map(r=>[r,r[2].find(s=>s[0]==y)]).filter(x=>x[1]&&x[1][i]).sort((a,b)=>b[1][i]-a[1][i]||b[1][3]-a[1][3]||b[1][4]-a[1][4]);

const rank=(I,y,d)=>I.teams.filter(t=>t[2]==y&&t[7]==d).sort((a,b)=>b[10]-a[10]);
const cd=d=>`${d[1]} ${'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[d[0]-1]}`;
const pimg=(y,k,i,t)=>`<img class="prof" loading="lazy" width="982" height="311" src="profiles/${+y}/${esc(k)}-${i}.webp" alt="${esc(t)}">`;
const seasons=I=>[...new Set(I.races.map(r=>r.season))].sort((a,b)=>b-a),pick=(I,y)=>seasons(I).includes(+y)?+y:seasons(I)[0];
const ybar=(I,y,f)=>`<nav class="years" aria-label="Season" style="margin-bottom:12px">${seasons(I).map(s=>`<a href="#${f(s)}"${s==y?' aria-current="page"':''}>${s}</a>`).join('')}</nav>`;
const V={
preview(I,y,k){const c=I.cal[y]?.find(x=>x[5]==k);if(!c)return V.none();if(c[7]){location.replace('#race--'+c[7]);return}const n=[...c.slice(0,5),y,k,c[6]];
  page(`${n[0]} ${n[5]}`,`${n[2]}${n[4]?` &nbsp; ${n[4]} stages`:''}${n[3]?` &nbsp; ${cd(n[3])}`:''}`,`<p>This race has not been ridden yet. Results appear here automatically.</p><section><h2>${n[7]>1?'Stage profiles':'Race profile'}</h2><div class="profs">${Array.from({length:n[7]},(_,i)=>`<figure>${pimg(y,k,i+1,`Profile${n[7]>1?', stage '+(i+1):''}`)}${n[7]>1?`<figcaption>Stage ${i+1}</figcaption>`:''}</figure>`).join('')}</div></section>`);main.querySelector('h1').insertAdjacentHTML('afterbegin',F(n[1]))},
rankings(I,d='PT',yy){const all=d=='ALL';if(!all&&!DIV[d])return V.none();const y=pick(I,yy),st=I.rk??={by:'p',p:'',team:'',nat:''};
  const TT=I.teams.filter(t=>t[2]==y&&t[7]&&(all||t[7]==d)),RR=I.riders.map(r=>[r,r[2].find(s=>s[0]==y)]).filter(x=>x[1]?.[9]&&(all||x[1][9]==d)&&x[1][7]).sort((a,b)=>b[1][7]-a[1][7]||a[0][1].localeCompare(b[0][1])).map((x,i,A)=>[...x,i&&A[i-1][1][7]==x[1][7]?0:i+1]);
  let last=0;for(const x of RR)x[2]=last=x[2]||last;
  const names=[...new Set(RR.map(x=>x[1][5]))].sort((a,b)=>a.localeCompare(b)),nats=[...new Set(RR.map(x=>x[0][3]).filter(Boolean))].sort((a,b)=>FL[a][1].localeCompare(FL[b][1]));
  if(!names.includes(st.team))st.team='';if(!nats.includes(st.nat))st.nat='';
  const opt=(L,v)=>L.map(([a,t])=>`<option value="${esc(a)}"${a==v?' selected':''}>${esc(t)}</option>`).join('');
  page('Rankings',`Season ${y}, calculated from the official MG Points scales. Test version: please report differences.`,`${ybar(I,y,s=>`rankings--${d}--${s}`)}<nav class="tabs" aria-label="Division">${[...Object.entries(DIV),['ALL','Combined']].map(([k,t])=>`<a href="#rankings--${k}--${y}"${k==d?' aria-current="page"':''}>${t}</a>`).join('')}</nav><div class="half rk"><section><h2>Teams</h2><div class="flt two" id="rt"><fieldset><legend>Rank by</legend>${[['p','MG Points'],['w','Wins']].map(([v,t])=>`<input type="radio" name="rby" id="rby-${v}" value="${v}"${st.by==v?' checked':''}><label for="rby-${v}">${t}</label>`).join('')}</fieldset></div><div id="tl"></div></section>
  <section><h2>Riders</h2><form class="flt two" id="rr"><label>Team<select id="r-team"><option value="">All teams</option>${opt(names.map(n=>[n,n]),st.team)}</select></label><label>Nationality<select id="r-nat"><option value="">All nations</option>${opt(nats.map(n=>[n,FL[n][1]]),st.nat)}</select></label><label>Min. MG Points<input id="r-p" type="number" inputmode="numeric" min="0" placeholder="Any" value="${esc(st.p)}"></label></form><div id="rl"></div></section></div><p class="note">MG Points earned as a wildcard are not counted. The final classification points of a stage race are added when the race is finished.</p>`);
  const D=all?[['Div.','dv']]:[];
  const dt=()=>{const i=st.by=='w'?4:10,j=st.by=='w'?10:4;$('#tl').innerHTML=tbl([['#','p'],['Team'],['Manager','hide'],...D,['Wins','n'],['MG Points','n']],[...TT].sort((a,b)=>b[i]-a[i]||b[j]-a[j]||a[1].localeCompare(b[1])).map((t,n)=>[n+1,T(t[0],t[1],t[9])+`<small>${esc(t[8])}</small>`,esc(t[8]),...(all?[t[7]]:[]),t[4]||0,num(t[10])||0]))};
  const dr=()=>{const M=RR.filter(([r,s])=>(!st.team||s[5]==st.team)&&(!st.nat||r[3]==st.nat)&&s[7]>=(+st.p||0));$('#rl').innerHTML=tbl([['#','p'],['Rider'],['Team','hide'],...D,['MG Points','n']],M.slice(0,100).map(([r,s,n])=>[n,R(r[0],r[1],r[3])+`<small>${esc(s[5])}</small>`,T(s[6],s[5]),...(all?[s[9]]:[]),num(s[7])]))+`<p class="note">${M.length} riders${M.length>100?', showing the first 100':''}. # is the position in the full ranking.</p>`};
  $('#rt').onchange=e=>{st.by=e.target.value;dt()};$('#rr').oninput=e=>{st[e.target.id.slice(2)]=e.target.value;dr()};$('#rr').onsubmit=e=>e.preventDefault();dt();dr()},
async home(I){
  const y=I.races[0].season,f=I.races.find(r=>!r.oneday)||I.races[0],next=Object.keys(I.cal).map(Number).filter(q=>q>=y).sort().map(q=>I.cal[q].filter(n=>!n[7]).map(n=>[q,n])).find(l=>l.length)?.slice(0,5)||[];
  page('Man-Game Cycling Stats',`Season ${y}: results, standings and statistics from the PCM.daily Man-Game`,`<div class="cols"><div><section><h2>Latest results</h2>${tbl([['Date','s'],['Race'],['Winner'],['Team','hide'],['Posted','s n hide']],I.feed.map(([id,nm,s,nat,one,n,d,rk,rn,tn,fl,ty,po])=>[ds(d),F(nat)+`<a href="${link(id,one?'day':n)}">${esc(nm)}${one?'':' '+stg(0,n).toLowerCase()}</a>${ty?' ('+ty+')':''}`,winner([0,0,rk,rn,tn,fl],s)+(rk?`<small>${esc(tn)}</small>`:''),rk?T(tk(tn,s),tn):'',day(po)]))}<p><a href="#races">All races</a></p></section>
  ${next.length?`<section><h2>Upcoming races ${next[0][0]}</h2>${tbl([['Date','s'],['Race'],['Class'],['Stages','n']],next.map(([q,n])=>[n[3]?cd(n[3]):'',F(n[1])+`<a href="#preview--${q}--${n[5]}">${esc(n[0])}</a>`,n[2],n[4]||'']))}</section>`:''}</div>
  <aside><section><h2>${esc(f.name)} ${f.season}</h2>${leaders(f)}<p><a href="#race--${f.id}">Race overview</a></p></section>
  <section><h2>Pro Tour ranking ${y}</h2>${tbl([['#','p'],['Team'],['MG Points','n']],rank(I,y,'PT').slice(0,10).map((t,i)=>[i+1,T(t[0],t[1],t[9]),num(t[10])]))}<p><a href="#rankings">All rankings</a></p></section>
  <section><h2>Most wins in ${y}</h2>${tbl([['#','p'],['Rider'],['Wins','n']],I.top.map((r,i)=>[i+1,R(r[0],r[1],r[2]),r[3]]))}<p><a href="#stats">All statistics</a></p></section></aside></div>`)},
races(I,yy,cl=''){const y=pick(I,yy),own=new Set((I.cal[y]||[]).map(c=>c[7])),R1=id=>I.races.find(r=>r.id==id);
  const L=[...(I.cal[y]||[]),...I.races.filter(r=>r.season==y&&!own.has(r.id)).map(r=>[r.name,r.nat,r.cat,r.cal,null,r.key,0,r.id])],C=[...new Set(L.map(n=>n[2]))],ord=['GT','Monument','PT','PTHC','PCT GTM','HC','C1','CT GTM','C2HC','C2'];
  cl=C.find(c=>c.replace(' ','-')==cl)||'';const M=L.filter(n=>!cl||n[2]==cl),done=M.filter(n=>n[7]).length;
  page('Races',`${done} of ${M.length} races ridden`,`${ybar(I,y,s=>'races--'+s)}<nav class="chips" aria-label="Class">${['',...C.sort((a,b)=>ord.indexOf(a)-ord.indexOf(b))].map(c=>`<a href="#races--${y}${c?'--'+c.replace(' ','-'):''}"${c==cl?' aria-current="page"':''}>${c||'All'}</a>`).join('')}</nav>
  <table class="cal"><thead><tr><th>Date</th><th>Race</th><th class="hide">Class</th><th class="n hide">Stages</th><th>Winner</th><th class="hide">Team</th><th class="s n hide">Posted</th></tr></thead><tbody>${M.map(n=>{const r=n[7]&&R1(n[7]),g=r?.gc;return`<tr class="${r?'':'todo'}"><td class="s">${n[3]?cd(n[3]):'–'}</td><td>${F(n[1])}<a href="${r?'#race--'+r.id:`#preview--${y}--${n[5]}`}">${esc(r?r.name:n[0])}</a>${r&&!r.done?' <span class="s">(in progress)</span>':''}<small>${n[2]}${n[4]?', '+n[4]+' stages':''}</small></td><td class="hide">${n[2]}</td><td class="n hide">${n[4]||''}</td><td>${g?r.done?winner([0,0,...g.slice(0,3),g[3]],y):'<span class="s">Leader:</span> '+winner([0,0,...g.slice(0,3),g[3]],y):''}</td><td class="hide">${g?.[0]?T(tk(g[2],y),g[2]):''}</td><td class="s n hide">${r?day(r.posted):''}</td></tr>`}).join('')}</tbody></table>`)},
riders(I){const y=I.races[0].season,st=I.flt??={q:'',team:'',nat:'',w:'',d:'',p:'',all:'0',by:'p',dir:-1};
  const L=I.riders.map(r=>{const c=r[2].find(s=>s[0]==y),sum=i=>r[2].reduce((a,s)=>a+s[i],0),t=c||r[2][0]||[];return{k:r[0],name:r[1],nat:r[3],team:t[5]||'',tid:t[6],key:slug(r[1]),s:{d:c?.[1]||0,w:c?.[2]||0,p:c?.[7]||0},a:{d:sum(1),w:sum(2),p:sum(7)},now:!!c}});
  const uniq=f=>[...new Set(L.map(f).filter(Boolean))],teams=uniq(r=>r.team).sort((a,b)=>a.localeCompare(b)),nats=uniq(r=>r.nat).sort((a,b)=>FL[a][1].localeCompare(FL[b][1]));
  const opt=(L,v)=>L.map(([a,t])=>`<option value="${esc(a)}"${a==v?' selected':''}>${esc(t)}</option>`).join(''),nr=(id,t)=>`<label>${t}<input id="f-${id}" type="number" inputmode="numeric" min="0" placeholder="Any" value="${esc(st[id])}"></label>`;
  page('Riders','',`<form class="flt" id="flt"><label class="wide">Name<input id="f-q" type="search" placeholder="Rider name" autocomplete="off" value="${esc(st.q)}"></label><label class="wide">Team<select id="f-team"><option value="">All teams</option>${opt(teams.map(t=>[t,t]),st.team)}</select></label><label class="wide">Nationality<select id="f-nat"><option value="">All nations</option>${opt(nats.map(n=>[n,FL[n][1]]),st.nat)}</select></label>${nr('w','Min. wins')}${nr('d','Min. race days')}${nr('p','Min. MG Points')}
  <fieldset><legend>Wins, race days and MG Points</legend>${[['0','This season'],['1','All time']].map(([v,t])=>`<input type="radio" name="all" id="f-all${v}" value="${v}"${st.all==v?' checked':''}><label for="f-all${v}">${t}</label>`).join('')}</fieldset><button type="button" id="f-reset">Reset</button></form><p class="note" id="cnt" aria-live="polite"></p><div id="list"></div>`,'plain');
  const C=[['name','Rider',''],['team','Team','hide'],['d','Race days','n'],['w','Wins','n'],['p','MG Points','n']];
  const draw=()=>{const g=st.all=='1'?'a':'s',q=slug(st.q).replace(/^-|-$/g,''),val=r=>st.by in r.s?r[g][st.by]:st.by=='name'?r.name:r.team;
    const M=L.filter(r=>(g=='a'||r.now)&&r.key.includes(q)&&(!st.team||r.team==st.team)&&(!st.nat||r.nat==st.nat)&&['w','d','p'].every(i=>r[g][i]>=(+st[i]||0))).sort((a,b)=>{const x=val(a),z=val(b);return(typeof x=='string'?x.localeCompare(z):x-z)*st.dir||a.name.localeCompare(b.name)});
    $('#cnt').textContent=`${M.length} of ${L.length} riders${M.length>200?', showing the first 200':''}`;
    $('#list').innerHTML=`<table><thead><tr><th class="p">#</th>${C.map(([i,t,c])=>`<th class="${c}"${st.by==i?` aria-sort="${st.dir<0?'descending':'ascending'}"`:''}><button type="button" data-by="${i}">${t}${st.by==i?st.dir<0?' ▼':' ▲':''}</button></th>`).join('')}</tr></thead><tbody>${M.slice(0,200).map((r,i)=>`<tr><td class="p s">${i+1}</td><td>${R(r.k,r.name,r.nat)}<small>${esc(r.team)}</small></td><td class="hide">${r.tid?T(r.tid,r.team):''}</td><td class="n">${r[g].d}</td><td class="n">${r[g].w||''}</td><td class="n">${num(r[g].p)}</td></tr>`).join('')}</tbody></table>${M.length?'':'<p>No riders match. Loosen or reset the filters.</p>'}`};
  $('#flt').oninput=e=>{const t=e.target;st[t.name||t.id.slice(2)]=t.value;draw()};$('#flt').onsubmit=e=>e.preventDefault();
  $('#f-reset').onclick=()=>{I.flt=null;V.riders(I)};
  $('#list').onclick=e=>{const b=e.target.closest('[data-by]');if(!b)return;const i=b.dataset.by;st.dir=st.by==i?-st.dir:i=='name'||i=='team'?1:-1;st.by=i;draw();main.querySelector(`[data-by=${i}]`).focus()};
  draw()},
teams(I,yy){const y=pick(I,yy),st=I.tflt??={q:'',m:'',div:'',nat:'',w:'',p:'',by:'p',dir:-1};
  const L=I.teams.filter(t=>t[2]==y).map(t=>({k:t[0],name:t[1],r:t[3],w:t[4],t10:t[6],div:t[7]||'',man:t[8],nat:t[9],p:t[10],key:slug(t[1]),mk:slug(t[8])}));
  const nats=[...new Set(L.map(t=>t.nat).filter(Boolean))].sort((a,b)=>FL[a][1].localeCompare(FL[b][1])),opt=(L,v)=>L.map(([a,t])=>`<option value="${esc(a)}"${a==v?' selected':''}>${esc(t)}</option>`).join('');
  const txt=(id,t,h)=>`<label class="wide">${t}<input id="t-${id}" type="search" placeholder="${h}" autocomplete="off" value="${esc(st[id])}"></label>`,nr=(id,t)=>`<label class="mid">${t}<input id="t-${id}" type="number" inputmode="numeric" min="0" placeholder="Any" value="${esc(st[id])}"></label>`;
  page('Teams','',`${ybar(I,y,s=>'teams--'+s)}<form class="flt" id="tflt">${txt('q','Team','Team name')}${txt('m','Manager','Manager name')}<label class="wide">Division<select id="t-div"><option value="">All divisions</option>${opt(Object.entries(DIV),st.div)}</select></label><label class="wide">Nationality<select id="t-nat"><option value="">All nations</option>${opt(nats.map(n=>[n,FL[n][1]]),st.nat)}</select></label>${nr('w','Min. wins')}${nr('p','Min. MG Points')}<button type="button" id="t-reset" class="end">Reset</button></form><p class="note" id="cnt" aria-live="polite"></p><div id="list"></div>`,'plain');
  const C=[['name','Team','tn'],['man','Manager','hide tm'],['div','Division','td'],['r','Riders','n hide tc'],['w','Wins','n tc'],['t10','Top 10','n hide tc'],['p','MG Points','n tc']],O=Object.keys(DIV);
  const draw=()=>{const cl=v=>slug(v).replace(/^-|-$/g,''),v=t=>st.by=='div'?O.indexOf(t.div):t[st.by];
    const M=L.filter(t=>t.key.includes(cl(st.q))&&t.mk.includes(cl(st.m))&&(!st.div||t.div==st.div)&&(!st.nat||t.nat==st.nat)&&t.w>=(+st.w||0)&&t.p>=(+st.p||0)).sort((a,b)=>(typeof v(a)=='string'?v(a).localeCompare(v(b)):v(a)-v(b))*st.dir||b.p-a.p||a.name.localeCompare(b.name));
    $('#cnt').textContent=`${M.length} of ${L.length} teams, season ${y}`;
    $('#list').innerHTML=`<table class="fix"><thead><tr><th class="p">#</th>${C.map(([i,t,c])=>`<th class="${c}"${st.by==i?` aria-sort="${st.dir<0?'descending':'ascending'}"`:''}><button type="button" data-by="${i}">${t}${st.by==i?st.dir<0?' ▼':' ▲':''}</button></th>`).join('')}</tr></thead><tbody>${M.map((t,i)=>`<tr><td class="p s">${i+1}</td><td>${T(t.k,t.name,t.nat)}<small>${esc(t.man)}</small></td><td class="hide">${MG(t.man)}</td><td>${t.div}</td><td class="n hide">${t.r}</td><td class="n">${t.w||''}</td><td class="n hide">${t.t10||''}</td><td class="n">${num(t.p)||0}</td></tr>`).join('')}</tbody></table>${M.length?'':'<p>No teams match. Loosen or reset the filters.</p>'}`};
  $('#tflt').oninput=e=>{st[e.target.id.slice(2)]=e.target.value;draw()};$('#tflt').onsubmit=e=>e.preventDefault();$('#t-reset').onclick=()=>{I.tflt=null;V.teams(I,y)};
  $('#list').onclick=e=>{const b=e.target.closest('[data-by]');if(!b)return;const i=b.dataset.by;st.dir=st.by==i?-st.dir:['name','man','div'].includes(i)?1:-1;st.by=i;draw();main.querySelector(`[data-by=${i}]`).focus()};
  draw()},
stats(I,yy){const y=pick(I,yy),B=(t,i)=>`<section><h2>${t}</h2>${tbl([['#','p'],['Rider'],['Team','hide'],['','n']],best(I,y,i).slice(0,20).map(([r,s],k)=>[k+1,R(r[0],r[1],r[3])+`<small>${esc(s[5])}</small>`,T(s[6],s[5]),s[i]]))}</section>`;
  page('Statistics',`Season ${y}. Stage results and final general classifications both count.`,`${ybar(I,y,s=>'stats--'+s)}<div class="half">${B('Most wins',2)}${B('Most top-3 places',3)}${B('Most top-10 places',4)}<section><h2>Teams by wins</h2>${tbl([['#','p'],['Team'],['Wins','n'],['Top 10','n']],I.teams.filter(t=>t[2]==y).sort((a,b)=>b[4]-a[4]||b[6]-a[6]).slice(0,20).map((t,i)=>[i+1,T(t[0],t[1],t[9]),t[4],t[6]]))}</section></div>`)},
managers(I){const st=I.mflt??={q:'',by:'p',dir:-1},M={};
  for(const t of I.teams)for(const n of String(t[8]||'').split(' & ').filter(Boolean)){const m=M[mk(n)]??={k:mk(n),name:n,T:[],p:0,w:0,t10:0};m.T.push(t);m.p+=t[10];m.w+=t[4];m.t10+=t[6]}
  const L=Object.values(M);for(const m of L){m.T.sort((a,b)=>b[2]-a[2]);m.team=m.T[0][1];m.s=new Set(m.T.map(t=>t[2])).size}
  page('Managers','All seasons on this site together. Co-managed teams count for each manager.',`<form class="flt" id="mf"><label class="wide">Manager or team<input id="m-q" type="search" placeholder="Name" autocomplete="off" value="${esc(st.q)}"></label></form><p class="note" id="cnt" aria-live="polite"></p><div id="list"></div>`,'plain');
  const C=[['name','Manager',''],['team','Latest team','hide'],['s','Seasons','n hide'],['w','Wins','n'],['t10','Top 10','n hide'],['p','MG Points','n']];
  const draw=()=>{const q=mk(st.q||' ').replace('%20',''),X=L.filter(m=>!st.q||m.k.includes(q)||m.T.some(t=>slug(t[1]).includes(q))).sort((a,b)=>(typeof a[st.by]=='string'?a[st.by].localeCompare(b[st.by]):a[st.by]-b[st.by])*st.dir||b.p-a.p);
    $('#cnt').textContent=`${X.length} of ${L.length} managers`;
    $('#list').innerHTML=`<table><thead><tr><th class="p">#</th>${C.map(([i,t,c])=>`<th class="${c}"${st.by==i?` aria-sort="${st.dir<0?'descending':'ascending'}"`:''}><button type="button" data-by="${i}">${t}${st.by==i?st.dir<0?' ▼':' ▲':''}</button></th>`).join('')}</tr></thead><tbody>${X.map((m,i)=>`<tr><td class="p s">${i+1}</td><td>${MG(m.name)}<small>${esc(m.team)}</small></td><td class="hide">${T(m.T[0][0],m.team,m.T[0][9])}</td><td class="n hide">${m.s}</td><td class="n">${m.w||''}</td><td class="n hide">${m.t10||''}</td><td class="n">${num(m.p)||0}</td></tr>`).join('')}</tbody></table>${X.length?'':'<p>No managers match.</p>'}`};
  $('#mf').oninput=e=>{st.q=e.target.value;draw()};$('#mf').onsubmit=e=>e.preventDefault();
  $('#list').onclick=e=>{const b=e.target.closest('[data-by]');if(!b)return;const i=b.dataset.by;st.dir=st.by==i?-st.dir:i=='name'||i=='team'?1:-1;st.by=i;draw();main.querySelector(`[data-by=${i}]`).focus()};
  draw()},
async manager(I,k){const L=I.teams.filter(t=>boss(t,k)).sort((a,b)=>b[2]-a[2]);if(!L.length)return V.none();
  const name=String(L[0][8]).split(' & ').find(n=>mk(n)==k),D=await Promise.all(L.map(async t=>(await get(`teams/${crc(t[0])%I.tb}.json`))[t[0]])),race=id=>I.races.find(r=>r.id==id),sum=i=>L.reduce((a,t)=>a+t[i],0);
  const pos=t=>t[7]?rank(I,t[2],t[7]).findIndex(x=>x[0]==t[0])+1:0,Q={};
  D.forEach((t,i)=>t.riders.forEach(r=>{const q=Q[r[0]]??={r,d:0,w:0,p:0,y:[]};q.d+=r[2];q.w+=r[3];q.p+=r[7];q.y.push(L[i][2])}));
  const O=['GT','Monument','PT','PTHC','PCT GTM','HC','C1','CT GTM','C2HC','C2'],cls=id=>{const m=race(id);return I.cal[m.season]?.find(c=>c[7]==id)?.[2]||m.cat},kd=x=>x[1]=='gc'||x[1]=='day'?0:typeof x[1]=='number'?1:2;
  const W=D.flatMap((t,i)=>t.res.filter(x=>x[3]==1&&kd(x)<2).map(x=>({x,t:L[i],r:t.riders.find(q=>q[0]==x[4]),c:cls(x[0])}))).sort((a,b)=>kd(a.x)-kd(b.x)||O.indexOf(a.c)-O.indexOf(b.c)||(a.x[2]<b.x[2]?1:-1));
  page(name,`<span class="now">Manager</span> &nbsp; ${T(L[0][0],L[0][1],L[0][9])}`,`<div class="key" style="margin-top:14px">${[['MG Points',num(sum(10))||0],['Wins',sum(4)],['Top 3',sum(5)],['Top 10',sum(6)],['Seasons',new Set(L.map(t=>t[2])).size]].map(([a,b])=>`<div><b>${b}</b><span>${a}</span></div>`).join('')}</div>
  <section><h2>Teams</h2>${tbl([['Season'],['Team'],['Division','hide'],['Rank','n'],['MG Points','n'],['Wins','n'],['Top 10','n hide']],L.map(t=>[t[2],T(t[0],t[1],t[9])+(String(t[8]).includes(' & ')?`<br><span class="s">with ${MG(String(t[8]).split(' & ').filter(n=>mk(n)!=k).join(' & '))}</span>`:''),t[7]||'–',pos(t)?`${pos(t)} <span class="s">${t[7]}</span>`:'–',num(t[10])||0,t[4]||0,t[6]||0]))}</section>
  <div class="half"><section><h2>Best riders</h2>${tbl([['#','p'],['Rider'],['Seasons','hide'],['Wins','n'],['MG Points','n']],Object.values(Q).sort((a,b)=>b.p-a.p||b.w-a.w).slice(0,20).map((q,i)=>[i+1,R(q.r[0],q.r[1],q.r[6]),[...q.y].reverse().join(', '),q.w||'',num(q.p)||0]))}</section>
  <section><h2>Biggest wins</h2>${W.length?tbl([['Season'],['Race'],['Rider']],W.slice(0,20).map(({x,t,r,c})=>[t[2],`<a href="${link(x[0],x[1])}">${esc(rname(I,x[0]))}${x[1]=='day'?'':x[1]=='gc'?' GC':', '+stg(0,x[1]).toLowerCase()}</a> <span class="s">(${c})</span>`,x[4]?R(x[4],x[5],r?.[6]):'Team time trial'])):'<p class="s">No wins yet.</p>'}</section></div>`,'plain')},
async notes(I,yy){const y=pick(I,yy),N=(await get('notes.json')).filter(n=>n[1]==y),by=new Map();for(const n of N)by.has(n[0])?by.get(n[0]).push(n):by.set(n[0],[n]);
  const G=[...by].map(([id,L])=>[I.races.find(r=>r.id==id),L]).filter(x=>x[0]).sort((a,b)=>a[0].from<b[0].from?1:-1);
  page('Data notes','Where the results posted on the forum are incomplete or do not add up',`${ybar(I,y,s=>'notes--'+s)}<p class="note">Every new post is checked automatically. Nothing is corrected by hand: the results are shown as posted unless a note says otherwise.</p>
  ${G.length?`<table><thead><tr><th style="min-width:92px">Race</th><th class="hide">Type</th><th>What we found</th><th class="n">Post</th></tr></thead><tbody>${G.map(([m,L])=>L.sort((a,b)=>a[2]-b[2]).map((n,i)=>`<tr><td>${i?'':F(m.nat)+`<a href="#race--${m.id}">${esc(m.name)}</a>`}${n[2]!=null&&!m.oneday?`${i?'':'<br>'}<a href="#race--${m.id}--stage-${n[2]}" class="s">${stg(0,+n[2])}</a>`:''}</td><td class="hide s">${n[4]}</td><td>${esc(n[5])}</td><td class="n">${n[3]?`<a href="https://pcmdaily.com/forum/viewthread.php?thread_id=${n[3]}">Forum</a>`:''}</td></tr>`).join('')).join('')}</tbody></table>`:'<p>No notes for this season.</p>'}`,'plain')},
async rider(I,k,view='overview',year){const r=(await get(`riders/${crc(k)%I.rb}.json`))[k];if(!r)return V.none();
  const entry=I.riders.find(x=>x[0]==k),me=entry[2],sum=i=>me.reduce((a,s)=>a+s[i],0),R0=r.res,Y=[...new Set(R0.map(x=>x[0].slice(0,4)))].sort().reverse();
  const race=id=>I.races.find(q=>q.id==id),wild=x=>race(x[0]).wild.includes(x[6]),P=x=>wild(x)?wcp(x[8]):num(x[8]),tot=L=>L.reduce((a,x)=>a+(x[8]||0),0);
  const age=r.born?(n=>{const[y,m,d]=r.born.split('-').map(Number);return n.getFullYear()-y-(n.getMonth()+1<m||n.getMonth()+1==m&&n.getDate()<d)})(new Date()):0;
  const ord=n=>n+(n%100>10&&n%100<14?'th':['th','st','nd','rd'][n%10]||'th'),SH={gc:'GC',points:'Points class.',kom:'KOM class.',youth:'Youth class.'};
  const kindOf=x=>x[1]=='day'?'':LONG[x[1]]?SH[x[1]]:x[7]=='ITT'?'Stage (ITT)':'Stage';
  const what=x=>LONG[x[1]]||(x[1]=='day'?'':stg(0,x[1]))+(x[7]?` (${x[7]})`:'');
  if(!['overview','wins','statistics'].includes(view))return V.none();
  const tabs=`<nav class="sub" aria-label="Rider pages">${[['overview','Overview'],['wins','Wins'],['statistics','Statistics']].map(([v,t])=>`<a href="#rider--${k}${v=='overview'?'':'--'+v}"${v==view?' aria-current="page"':''}>${t}</a>`).join('')}</nav>`;
  const crumb=` <span class="now">» ${T(r.teams[Y[0]][1],r.teams[Y[0]][0])}</span>`,head=b=>page(r.name,tabs,b,'plain',crumb),flag=()=>main.querySelector('h1').insertAdjacentHTML('afterbegin',F(r.nat));
  const wins=R0.filter(x=>x[3]==1&&x[7]!='TTT'&&(typeof x[1]=='number'||x[1]=='day'||x[1]=='gc'));
  if(view=='wins'){head(`<section><h2>Wins (${wins.length})</h2>${wins.length?tbl([['#','p'],['Date'],['Race'],['Class'],['MG Points','n']],wins.map((x,i)=>[wins.length-i,day(x[2]),`<a href="${link(x[0],x[1])}">${esc(race(x[0]).name)}${what(x)?' | '+what(x):''}</a>`,race(x[0]).cat,P(x)])):'<p class="s">No wins yet.</p>'}</section>`);return flag()}
  if(view=='statistics'){const C=[...new Set(R0.map(x=>race(x[0]).cat))];const line=(n,L)=>{const D=L.filter(x=>x[3]!='DNF'&&x[7]!='TTT'&&(typeof x[1]=='number'||x[1]=='day'||x[1]=='gc'));return[n,L.filter(x=>x[3]!='DNF'&&(typeof x[1]=='number'||x[1]=='day')).length,D.filter(x=>x[3]==1).length,D.filter(x=>x[3]<=3).length,D.filter(x=>x[3]<=10).length,num(tot(L.filter(x=>!wild(x))))||0]};
    const H=[['Days','n'],['Wins','n'],['Top 3','n'],['Top 10','n'],['MG Points','n']];
    head(`<div class="half"><section><h2>Per season</h2>${tbl([['Season'],...H],Y.map(y=>line(y,R0.filter(x=>x[0].startsWith(y)))))}</section><section><h2>Per race class</h2>${tbl([['Class'],...H],C.map(c=>line(c,R0.filter(x=>race(x[0]).cat==c))))}</section></div>`);return flag()}
  const G=new Map();for(const x of R0)if(x[3]<=20&&x[7]!='TTT'&&x[1]!='teams'){const m=race(x[0]),g=[x[3],m.name,kindOf(x)].join('|');G.has(g)?G.get(g).n++:G.set(g,{x,m,n:1,Y:new Set,kd:kindOf(x),w:x[8]||0});const q=G.get(g);q.Y.add("'"+x[0].slice(2,4));q.w=Math.max(q.w,x[8]||0)}
  const top=[...G.values()].sort((a,b)=>b.w-a.w||a.x[3]-b.x[3]).slice(0,10);
  const paid=R0.filter(x=>!wild(x)&&x[8]),SP=[['One-day races',x=>x[1]=='day'&&!x[7]],['GC and jerseys',x=>['gc','teams','points','kom','youth'].includes(x[1])],['Stages',x=>typeof x[1]=='number'&&!x[7]],['Time trials',x=>x[7]]].map(([n,f])=>[n,tot(paid.filter(f))]),mx=Math.max(...SP.map(x=>x[1]),1);
  const place=(y,d)=>I.riders.filter(q=>{const e=q[2].find(s=>s[0]==y);return e&&e[9]==d&&e[7]>me.find(s=>s[0]==y)[7]}).length+1;
  const yr=Y.includes(year)?year:Y[0],E=R0.filter(x=>x[0].startsWith(yr)),ids=[...new Set(E.map(x=>x[0]))],now=me.find(s=>s[0]==yr);
  const srt=(a,b)=>(typeof a[1]=='number')-(typeof b[1]=='number')||(typeof a[1]=='number'?b[1]-a[1]:0);
  const cells=(x,name,date)=>`<td class="d">${date}</td><td class="r">${x[3]==1&&x[7]!='TTT'?'<b>1</b>':x[3]}</td><td class="g">${x[4]??''}</td><td>${name}</td><td class="n hide s">${x[3]=='DNF'||x[3]==1||x[5]==null||x[1]=='points'||x[1]=='kom'?'':gap(x[5])}</td><td class="n">${P(x)}</td>`;
  const byDate=()=>ids.map(id=>{const m=race(id),L=E.filter(x=>x[0]==id).sort(srt);if(m.oneday)return`<tr class="race one">${cells(L[0],F(m.nat)+`<a href="#race--${id}--stage-1">${esc(m.name)}</a> <span class="s">(${m.cat})</span>${L[0][7]?' <span class="s">TTT</span>':''}`,dm(L[0][2]))}</tr>`;
    return`<tr class="race"><td class="d">${dm(m.from)} › ${dm(m.to)}</td><td></td><td></td><td>${F(m.nat)}<a href="#race--${id}">${esc(m.name)}</a> <span class="s">(${m.cat})</span></td><td class="hide"></td><td class="n">${wild(L[0])?wcp(tot(L)):num(tot(L))}</td></tr>`+L.map(x=>`<tr class="${x[3]=='DNF'?'out':''}">${cells(x,`${LONG[x[1]]?J(x[1],id):''}<a href="${link(id,x[1])}">${what(x)}</a>`,typeof x[1]=='number'?dm(x[2]):'')}</tr>`).join('')}).join('');
  const flat=f=>()=>[...E].filter(x=>x[3]!='DNF'&&x[1]!='teams').sort(f).map(x=>`<tr>${cells(x,`${LONG[x[1]]?J(x[1],x[0]):''}<a href="${link(x[0],x[1])}">${esc(race(x[0]).name)}${what(x)?' | '+what(x):''}</a> <span class="s">(${race(x[0]).cat})</span>`,dm(x[2]))}</tr>`).join('');
  const SORT={date:['Date',byDate],result:['Result',flat((a,b)=>a[3]-b[3]||(b[8]||0)-(a[8]||0))],points:['MG Points',flat((a,b)=>(b[8]||0)-(a[8]||0)||a[3]-b[3])]};
  head(`<div class="rp"><div class="main"><div class="lead"><div><section><h2>Info</h2><ul class="info"><li><b>Date of birth:</b> ${r.born?`${day(r.born)} (${age})`:'–'}</li><li><b>Nationality:</b> ${r.nat?F(r.nat)+esc(FL[r.nat][1]):'–'}</li><li><b>Weight:</b> ${r.weight?r.weight+' kg':'–'} &nbsp; <b>Height:</b> ${r.height?(r.height/100).toFixed(2)+' m':'–'}</li></ul></section><section><h2>MG Points per specialty</h2><ul class="spec">${SP.map(([n,v],i)=>`<li><span class="bar2"><i style="width:${v/mx*100}%;background:var(--s${i+1})"></i></span><b>${num(v)||0}</b> ${n}</li>`).join('')}</ul></section></div><section><h2>Top results</h2>${top.length?`<ol class="tops">${top.map(g=>`<li><b>${g.n>1?g.n+'x ':''}${ord(g.x[3])}</b> <span>${LONG[g.x[1]]?J(g.x[1],g.x[0]):''}${g.kd?g.kd+' ':''}<a href="${g.n>1?'#race--'+g.x[0]:link(g.x[0],g.x[1])}">${esc(g.m.name)}</a> <span class="s">(${[...g.Y].join(', ')})</span></span></li>`).join('')}</ol>`:'<p class="s">No top-20 results yet.</p>'}</section></div>
  <nav class="years" aria-label="Season">${Y.map(y=>`<a href="#rider--${k}--overview--${y}"${y==yr?' aria-current="page"':''}>${y}</a>`).join('')}<span class="sort">Sort by ${Object.entries(SORT).map(([v,[t]])=>`<button type="button" data-s="${v}"${v=='date'?' aria-pressed="true"':''}>${t}</button>`).join('')}</span></nav>
  <table class="log"><thead><tr><th class="d">Date</th><th class="r">Result</th><th class="g"></th><th>Race</th><th class="n hide">Gap</th><th class="n">MG Points</th></tr></thead><tbody id="log">${byDate()}</tbody></table>
  <p class="sumline"><b>${now?.[1]||0}</b> race days &nbsp;|&nbsp; <b>${now?.[2]||0}</b> wins &nbsp;|&nbsp; <b>${num(now?.[7])||0}</b> MG Points${now?.[8]?` &nbsp;|&nbsp; ${wcp(now[8])} as wildcard, not counted`:''}</p></div>
  <aside>
  
  
  <section><h2>Teams</h2><ul class="info">${Object.entries(r.teams).reverse().map(([y,t])=>`<li><b>${y}</b> &nbsp; ${T(t[1],t[0])} <span class="s">(${me.find(s=>s[0]==y)?.[9]||'–'})</span></li>`).join('')}</ul></section>
  <section><h2>Ranking per season</h2>${tbl([['Season'],['MG Points','n'],['#','n']],me.map(s=>[s[0],(num(s[7])||0)+(s[8]?' '+wcp(s[8]):''),s[7]&&s[9]?place(s[0],s[9])+` <span class="s">${s[9]}</span>`:'–']))}</section>
  <section><h2>Key statistics</h2><dl>${[['Race days',sum(1)],['Wins',sum(2)],['Top 3',sum(3)],['Top 10',sum(4)],['Grand Tour starts',new Set(R0.filter(x=>/giro-d-italia|tour-de-france|vuelta-a-espana/.test(x[0])).map(x=>x[0])).size],['Races not finished',new Set(R0.filter(x=>x[3]=='DNF').map(x=>x[0])).size]].map(([a,b])=>`<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl></section></aside></div>`);flag();
  main.querySelector('.sort').onclick=e=>{const b=e.target.closest('button');if(!b)return;main.querySelectorAll('.sort button').forEach(q=>q.toggleAttribute('aria-pressed',q==b));b.setAttribute('aria-pressed','true');$('#log').innerHTML=SORT[b.dataset.s][1]()}},
async team(I,k){const me=I.teams.find(t=>t[0]==k);if(!me)return V.none();const t=(await get(`teams/${crc(k)%I.tb}.json`))[k];
  const M=t.managers?.length?`Manager: <b>${MG(t.managers.join(' & '))}</b>${t.since?`, since ${+t.since}`:''}`:'';
  const race=id=>I.races.find(r=>r.id==id),wild=id=>race(id).wild.includes(k),pl=rank(I,t.season,t.div).findIndex(x=>x[0]==k)+1;
  const hist=I.teams.filter(x=>x[0]==k||t.managers?.some(n=>boss(x,mk(n)))).sort((a,b)=>b[2]-a[2]); // historikken følger manageren
  const H=['GC / one-day','Stages','Leader days','Points + KOM','Youth','Team class.'],sum=L=>H.map((_,i)=>L.reduce((a,r)=>a+r[4+i],0)),all=v=>v.reduce((a,b)=>a+b,0);
  const nums=(v,w)=>[...v,all(v)].map((x,i)=>`<td class="n${i==H.length?' sum':''}">${w?wcp(x):num(x)||(i==H.length?0:'')}</td>`).join('');
  const T0=sum(t.races.filter(r=>!wild(r[0])).flatMap(r=>r[1])),W0=sum(t.races.filter(r=>wild(r[0])).flatMap(r=>r[1]));
  const rows=t.races.map(([id,L],i)=>{const m=race(id),w=wild(id);return`<tbody><tr class="rw"><td class="s hide">${m.from==m.to?dm(m.to):dm(m.from)+' › '+dm(m.to)}</td><td><button type="button" aria-expanded="false" aria-label="Show riders in ${esc(m.name)}">+</button>${F(m.nat)}<a href="#race--${id}">${esc(m.name)}</a> <span class="s">(${m.cat})</span>${w?WC:''}${m.done?'':' <span class="s">in progress</span>'}</td>${nums(sum(L),w)}</tr>${L.map(r=>`<tr class="rr" hidden><td class="hide"></td><td><span class="pos">${r[3]??'–'}</span>${R(r[0],r[1],r[2])}</td>${nums(r.slice(4),w)}</tr>`).join('')}</tbody>`}).join('');
  page(t.name,`<span class="now">${esc(t.div||'')} ${t.season}</span> &nbsp; ${M}`,`<nav class="years" aria-label="Season">${hist.map(x=>`<a href="#team--${x[0]}"${x[0]==k?' aria-current="page"':''}>${x[2]}${x[1]==t.name?'':' '+esc(x[1])}</a>`).join('')}</nav>
  <div class="key" style="margin-top:14px">${pl?`<div><b>${pl}</b><span>${esc(t.div)} ranking</span></div>`:''}<div><b>${num(t.pts)||0}</b><span>MG Points</span>${t.wc?`<em class="wp" ${TIP}>${num(t.wc)} as wildcard</em>`:''}</div>${[['Wins',t.tot[0]],['Top 3',t.tot[1]],['Top 10',t.tot[2]],['Races',t.races.length],['Riders used',t.riders.length]].map(([a,b])=>`<div><b>${b}</b><span>${a}</span></div>`).join('')}</div>
  <div class="half"><section><h2>Riders</h2>${tbl([['Rider'],['Days','n'],['Wins','n'],['Top 10','n'],['MG Points','n']],t.riders.map(r=>[R(r[0],r[1],r[6]),r[2],r[3]||'',r[5]||'',(num(r[7])||(r[8]?'':0))+(r[8]?`<br>${wcp(r[8])}`:'')]))}</section>
  <section><h2>Best results</h2>${t.res.length?tbl([['#','p'],['Rider'],['Race']],t.res.slice(0,30).map(x=>[x[3],x[4]?R(x[4],x[5],t.riders.find(q=>q[0]==x[4])?.[6]):F(t.nat)+'Team time trial',`<a href="${link(x[0],x[1])}">${esc(rname(I,x[0]))}${x[1]=='day'?'':', '+stg(0,x[1]).toLowerCase()}</a>${wild(x[0])?WC:''}`])):'<p class="s">No top-10 results yet.</p>'}</section></div>
  <section><h2>Races and MG Points ${t.season}</h2><p class="note" style="margin:0 0 6px">Press + to see which riders scored. The number before a rider is the final position. <button type="button" id="xall" class="lnk">Open all</button></p><div class="scroll"><table class="pt"><thead><tr><th class="hide">Date</th><th>Race</th>${[...H,'Total'].map(h=>`<th class="n">${h}</th>`).join('')}</tr></thead>${rows}<tfoot><tr><td class="hide"></td><td>Counted in the ranking</td>${nums(T0)}</tr>${t.wc?`<tr><td class="hide"></td><td>As wildcard</td>${nums(W0,1)}</tr>`:''}</tfoot></table></div></section>`);
  main.querySelector('h1').insertAdjacentHTML('afterbegin',F(t.nat));
  const open=(b,o)=>{b.setAttribute('aria-expanded',o);b.textContent=o?'–':'+';b.closest('tbody').querySelectorAll('.rr').forEach(r=>r.hidden=!o)},B=[...main.querySelectorAll('.rw button')];
  main.querySelector('.pt').onclick=e=>{const b=e.target.closest('.rw button');if(b)open(b,b.textContent=='+')};
  $('#xall').onclick=e=>{const o=B.some(b=>b.textContent=='+');B.forEach(b=>open(b,o));e.target.textContent=o?'Close all':'Open all'}},
async race(I,id,st,kind){
  const m=I.races.find(r=>r.id==id);if(!m)return V.none();const D=await get(`races/${id}.json`),S=D.stages;
  if(m.oneday&&!st)st='stage-1';
  const i=st=='end'?S.length-1:st?S.findIndex(s=>'stage-'+s.n==st):-1;if(st&&i<0)return V.none();
  const opt=`<select id="pick" aria-label="Choose stage"><option value="#race--${id}">Overview</option>${S.map((s,j)=>`<option value="#race--${id}--stage-${s.n}"${j==i?' selected':''}>${stg(0,s.n)}${s.type?' ('+s.type+')':''}: ${esc((l=>l?.[3]||l?.[4]||'')(D.log[j]))}</option>`).join('')}</select>`;
  const nav=(j,t)=>`<a class="${S[j]?'':'off'}" aria-label="${t.includes('Next')?'Next':'Previous'} stage" href="${S[j]?`#race--${id}--stage-${S[j].n}${kind&&kind!='stage'?'--'+kind:''}`:'#'}">${t}</a>`;
  const bar=m.oneday?'':`<div class="bar">${st?nav(i-1,'‹<span class="t">&nbsp;Previous</span>'):''}${opt}${st?nav(i+1,'<span class="t">Next&nbsp;</span>›'):''}</div>`;
  const state=m.oneday?'One-day race':m.done?`Final results, ${S.length} stages`:`After ${S.length}${m.of?' of '+m.of:''} stages`;
  if(!st){
    page(`${m.name} ${m.season}`,`<span class="now">${m.cat}</span> &nbsp; ${state}`,`${bar}<section><h2>Gap to the race leader, final top five</h2><div class="chart" id="ch"></div><p class="note">Minutes behind the leader after each stage. The line at the top is the leader's jersey.</p></section>
    <div class="cols"><section><h2>Stages</h2>${tbl([['#','p'],['Date','s hide'],['Winner'],['Team','hide'],['GC leader'],['Posted','s n hide']],S.map(s=>{const w=D.log[S.indexOf(s)]||[],g=s.t.gc?.rows[0];return[`<a href="#race--${id}--stage-${s.n}">${s.n}</a>`,ds(s.date),winner(w,m.season)+(s.type?` <span class="s">(${s.type})</span>`:'')+(w[2]?`<small>${esc(w[4])}</small>`:''),w[2]?T(tk(w[4],m.season),w[4]):'',g?R(...D.riders[g[1]]):'',day(s.posted)]}))}</section>
    <aside><section><h2>${m.done?'Winners':'Leaders'}</h2>${leaders(m)}</section>${editions(I,m)}<section><h2>General classification</h2>${tbl([['#','p'],['Rider'],['Time','n']],S.at(-1).t.gc.rows.slice(0,10).map(r=>[r[0],R(...D.riders[r[1]]),r[0]==1?time(S.at(-1).t.gc.lead):gap(r[3])]))}<p><a href="#race--${id}--stage-${S.at(-1).n}--gc">Full classification</a></p></section></aside></div>${m.prof?`<section><h2>Stage profiles</h2><div class="profs">${S.slice(0,m.prof[1]).map((s,i)=>`<figure><a href="#race--${id}--stage-${s.n}">${pimg(m.season,m.prof[0],i+1,'Profile of '+stg(0,s.n).toLowerCase())}</a><figcaption><a href="#race--${id}--stage-${s.n}">${stg(0,s.n)}</a>${s.type?' ('+s.type+')':''}</figcaption></figure>`).join('')}</div></section>`:''}${teamsBlock(D)}`,/giro-d-italia/.test(id)?'giro':'');
    chart(D)
  }else{
    const s=S[i],p=S[i-1];if(!s.t[kind])kind=s.t.stage||s.t.ttt?'stage':Object.keys(s.t)[0];
    const five=r=>{if(!r[3])return'';const w=m.wild.includes(D.teamlist[r[1]][0]);return`<span class="s">${r[4]} × ${r[3]} =</span> `+(w?wcp(r[3]*r[4]):num(r[3]*r[4]))};
    const only=kind=='stage'&&!s.t.stage,tts=s.t.ttt&&kind=='stage'?`<h2>Team time trial</h2>${tbl([['#','p'],['Team'],['Time','n'],['MG Points','n']],s.t.ttt.rows.map((r,j,A)=>[r[0],T(...D.teamlist[r[1]]),j?r[2]==A[j-1][2]?'<span class="s">s.t.</span>':gap(r[2]):time(s.t.ttt.lead),five(r)]))}<br>`:'';
    const t=s.t[kind]||{rows:[]},old=new Map((p?.t[kind]?.rows||[]).map(r=>[r[1],r])),g=new Map((s.t.gc?.rows||[]).map(r=>[r[1],r]));
    const rd=r=>R(...D.riders[r[1]])+`<small>${esc(D.teamlist[r[2]][1])}</small>`,tt=i=>T(D.teamlist[i][0],D.teamlist[i][1],D.teamlist[i][2],D.teamlist[i][3]),tm=r=>T(D.teamlist[r[2]][0],D.teamlist[r[2]][1],null,D.teamlist[r[2]][3]);
    const mv=r=>{const o=old.get(r[1]);if(!o)return'';const d=o[0]-r[0];return d>0?`<span class="up">▲${d}</span>`:d<0?`<span class="down">▼${-d}</span>`:'<span class="s">–</span>'};
    const tv=(r,j,q)=>j==0?time(t.lead):q==t.rows[j-1][kind=='teams'?2:3]?'<span class="s">s.t.</span>':gap(q);
    const PC=['MG Points','n'],pp=r=>m.wild.includes(D.teamlist[r[2]][0])?wcp(r[4]):num(r[4]);
    const H={gc:[['#','p'],['+/–','p'],['Rider'],['Team','hide'],['Time','n'],PC],stage:m.oneday?[['#','p'],['Rider'],['Team','hide'],['Time','n'],PC]:[['#','p'],['GC','p'],['GC gap','n hide'],['Rider'],['Team','hide'],['Time','n'],PC],
      points:[['#','p'],['+/–','p'],['Rider'],['Team','hide'],['Points','n'],['Today','n'],PC],youth:[['#','p'],['+/–','p'],['Rider'],['Team','hide'],['Time','n'],PC],teams:[['#','p'],['+/–','p'],['Team'],['Time','n'],PC]};
    const rows=t.rows.map((r,j)=>kind=='stage'?(m.oneday?[r[0],rd(r),tm(r),tv(r,j,r[3]),pp(r)]:[r[0],g.get(r[1])?.[0],g.get(r[1])?gap(g.get(r[1])[3]):'',rd(r),tm(r),tv(r,j,r[3]),pp(r)]):
      kind=='teams'?[r[0],mv(r),tt(r[1]),tv(r,j,r[2]),five(r)]:kind=='points'||kind=='kom'?[r[0],mv(r),rd(r),tm(r),r[3],(d=>d?`<span class="${d>0?'up':'down'}">${d>0?'+':''}${d}</span>`:'')(r[3]-(old.get(r[1])?.[3]||0)),pp(r)]:[r[0],mv(r),rd(r),tm(r),tv(r,j,r[3]),pp(r)]);
    if(kind=='stage'||kind=='gc')for(const[a,b]of s.dnf||[]){const r=[0,a,b];rows.push(m.oneday?['DNF',rd(r),tm(r),'','']:kind=='gc'?['DNF','',rd(r),tm(r),'','']:['DNF','','',rd(r),tm(r),'',''])}
    const fin=m.done&&i==S.length-1,wait='MG Points here are the daily bonus for the leaders. The final classification is paid '+(m.done?'on the last stage.':'when the race is finished.');
    const mgp=kind=='stage'?(s.type=='TTT'?'MG Points go to the first five finishers of each team.':'MG Points for the result.'):kind=='teams'?(fin?'MG Points go to the five best placed riders of each team in the GC (riders × points each).':'MG Points for this classification are given after the last stage.'):fin?'MG Points for the final classification.':wait;
    const lead=['gc','points','kom','youth','teams'].filter(k=>s.t[k]);
    page(`${m.name} ${m.season}`,`${day(s.date)} &nbsp; ${m.cat}${m.oneday?'':` &nbsp; <a href="#race--${id}">Race overview</a>`}`,`${bar}
    <nav class="tabs" aria-label="Classification">${Object.keys(NAME).filter(k=>s.t[k]||k=='stage'&&s.t.ttt).map(k=>`<a href="#race--${id}--stage-${s.n}${k=='stage'?'':'--'+k}"${k==kind?' aria-current="page"':''}>${NAME[k]}</a>`).join('')}</nav>
    <div class="cols"><section>${kind=='stage'&&m.prof&&i<m.prof[1]?pimg(m.season,m.prof[0],i+1,`Profile of ${m.name}${m.oneday?'':', '+stg(0,s.n).toLowerCase()}`):''}<p class="note" style="margin:0 0 6px">${mgp}</p>${tts}${only?'':tbl(H[kind=='kom'?'points':kind]||[['#','p'],['+/–','p'],['Rider'],['Team','hide'],['Time','n']],rows)}</section>
    <aside><section><h2>Race information</h2><dl>${[['Date',day(s.date)],['Class',m.cat],m.scale&&['MG Points scale',esc(m.scale)],s.t.stage&&['Winning time',time(s.t.stage.lead)],s.t.stage&&['Finishers',s.t.stage.rows.length],s.dnf&&['Abandoned',s.dnf.length],['Posted',day(s.posted)],['Source',`<a href="https://pcmdaily.com/forum/viewthread.php?thread_id=${+s.tid}">Race report on PCM.daily</a>`]].filter(Boolean).map(([a,b])=>`<dt>${a}</dt><dd>${b}</dd>`).join('')}</dl></section>
    ${m.oneday?editions(I,m):''}${lead.length?`<section><h2>Leaders after this stage</h2><table><tbody>${lead.map(k=>{const r=s.t[k].rows[0];return`<tr><td>${J(k,id)}${NAME[k]}</td><td>${k=='teams'?T(...D.teamlist[r[1]].slice(0,3)):R(...D.riders[r[1]])}</td></tr>`}).join('')}</tbody></table></section>`:''}
</aside></div>`,/giro-d-italia/.test(id)?'giro':'',m.oneday?'':` <span class="now">» ${stg(0,s.n)}${s.type?` (${s.type})`:''}</span>`)
  }
  main.querySelector('h1').insertAdjacentHTML('afterbegin',F(m.nat));
  if($('#pick'))$('#pick').onchange=e=>location.hash=e.target.value},
none(){if(!fresh)throw Error('maybe outdated');page('Page not found','','<p>There is nothing at this address. <a href="#races">See all races</a> or use the search.</p>')}
};
const leaders=f=>`<table><tbody>${['gc','points','kom','youth','teams'].filter(k=>f[k]).map(k=>`<tr><td>${J(k,f.id)}${NAME[k]}</td><td>${k=='teams'?T(tk(f.teams[0],f.season),...f.teams):f[k][0]?R(f[k][0],f[k][1],f[k][3]):T(tk(f[k][2],f.season),f[k][2],f[k][3])}</td></tr>`).join('')}</tbody></table>`;
const editions=(I,m)=>{const E=I.races.filter(r=>r.key==m.key).sort((a,b)=>b.season-a.season);return E.length>1?`<section><h2>Editions</h2>${tbl([['Season'],['Winner']],E.map(r=>[`<a href="#race--${r.id}">${r.season}</a>`,r.gc?winner([0,0,...r.gc.slice(0,3),r.gc[3]],r.season):'']))}</section>`:''};
const teamsBlock=D=>`<section><h2>Teams (${D.teamlist.length})</h2><ul class="teams">${[...D.teamlist].sort((a,b)=>a[3]-b[3]||a[1].localeCompare(b[1])).map(t=>`<li>${T(...t)}</li>`).join('')}</ul>${D.wild.length?`<p class="note">${WC} Wildcard: a guest team from a lower division. Its MG Points, shown in yellow, are not counted.</p>`:''}</section>`;
let ro;
function chart(D){
  const S=D.stages.filter(s=>s.t.gc),box=$('#ch');if(S.length<3){box.closest('section').remove();return}
  const top=S.at(-1).t.gc.rows.slice(0,5).map((r,i)=>({name:D.riders[r[1]][1],c:`var(--s${i+1})`,v:S.map(s=>s.t.gc.rows.find(q=>q[1]==r[1])?.[3]??null)}));
  const max=Math.ceil(Math.max(...top.flatMap(t=>t.v))/60),step=[1,2,5,10,15,30,60].find(x=>max/x<=5)||120;
  const draw=()=>{const W=box.clientWidth,H=300,sm=W<560,L=34,B=26,Tp=10,Rr=sm?98:176,x=i=>L+i*(W-L-Rr)/(S.length-1),y=v=>Tp+v/60/max*(H-Tp-B);
    const last=top.map(t=>({t,y:y(t.v.at(-1))})).sort((a,b)=>a.y-b.y);last.forEach((l,i)=>{if(i)l.y=Math.max(l.y,last[i-1].y+17)});
    let over=last.at(-1).y-(H-B);if(over>0)for(let i=last.length-1;i>=0&&over>0;i--){last[i].y=Math.min(last[i].y,H-B-(last.length-1-i)*17)}
    let g='';for(let v=0;v<=max;v+=step)g+=`<line x1="${L}" x2="${W-Rr}" y1="${y(v*60)}" y2="${y(v*60)}" stroke="var(--line)"/><text x="${L-6}" y="${y(v*60)+5}" text-anchor="end">${v}'</text>`;
    S.forEach((s,i)=>{if(!sm||i%4==0)g+=`<text x="${x(i)}" y="${H-6}" text-anchor="middle">${s.n}</text>`});
    box.innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Gap to the race leader after each stage for the final top five">${g}<line id="cx" y1="${Tp}" y2="${H-B}" stroke="var(--soft)" visibility="hidden"/>${top.map(t=>`<polyline fill="none" stroke="${t.c}" stroke-width="2" stroke-linejoin="round" points="${t.v.map((v,i)=>v==null?'':`${x(i)},${y(v)}`).join(' ')}"/><circle cx="${x(S.length-1)}" cy="${y(t.v.at(-1))}" r="4" fill="${t.c}" stroke="var(--bg)" stroke-width="2"/>`).join('')}${last.map(l=>`<rect x="${W-Rr+10}" y="${l.y-2}" width="10" height="4" fill="${l.t.c}"/><text class="l" x="${W-Rr+25}" y="${l.y+5}">${esc(sm?l.t.name.split(' ').at(-1):l.t.name)}</text>`).join('')}</svg><div class="tip" hidden></div>`;
    const tip=box.querySelector('.tip'),cx=box.querySelector('#cx');
    box.onpointermove=e=>{const i=Math.max(0,Math.min(S.length-1,Math.round((e.clientX-box.getBoundingClientRect().left-L)/(x(1)-x(0)))));cx.setAttribute('x1',x(i));cx.setAttribute('x2',x(i));cx.setAttribute('visibility','visible');
      tip.innerHTML=`<b>After stage ${esc(S[i].n)}</b><br>`+[...top].sort((a,b)=>a.v[i]-b.v[i]).map(t=>`<i style="background:${t.c}"></i>${esc(t.name)} ${t.v[i]?gap(t.v[i]):'leader'}`).join('<br>');tip.hidden=false;
      tip.style.left=Math.max(0,x(i)+12+tip.offsetWidth>W?x(i)-12-tip.offsetWidth:x(i)+12)+'px';tip.style.top='40px'};
    box.onpointerleave=()=>{tip.hidden=true;cx.setAttribute('visibility','hidden')}};
  ro=new ResizeObserver(draw);ro.observe(box)
}
let turn=0;
async function go(again){fresh=!!again;
  const me=++turn,[v,...a]=(decodeURIComponent(location.hash.slice(1))||'home').split('--');ro?.disconnect();$('#hits').hidden=true;
  document.querySelectorAll('header nav a').forEach(l=>l.toggleAttribute('aria-current',l.hash.slice(1).startsWith(v.replace(/s$/,''))));
  try{const I=await get('index.json');if(me!=turn)return;ver=encodeURIComponent(I.built);FL=I.flags;$('#built').textContent='Updated '+day(I.built.slice(0,10));if(['riders','rankings','stats','rider'].includes(v))I.riders??=await get('riders.json');if(me!=turn)return;await(Object.hasOwn(V,v)?V[v]:V.none)(I,...a)}
  catch(e){if(me!=turn)return;if(!again){wipe();return go(true)}console.error(e);main.innerHTML='<p class="wrap" style="padding-top:24px">The results could not be loaded. Reload the page to try again.</p>'}
}
let prev='';
addEventListener('hashchange',()=>{const r=location.hash.split('--').slice(0,2).join();go().then(()=>{if(r!=prev||!r.startsWith('#race'))scrollTo(0,0);prev=r})});
const find=$('#find'),hits=$('#hits');let sel=-1;
find.oninput=async()=>{const q=slug(find.value).replace(/^-|-$/g,''),I=await get('index.json');I.riders??=await get('riders.json');sel=-1;if(q.length<2){hits.hidden=true;return}
  const H=[...I.races.filter(r=>r.id.includes(q)).slice(0,4).map(r=>['race--'+r.id,r.name+' '+r.season,'Race']),...I.teams.filter(t=>t[0].includes(q)).slice(0,4).map(t=>['team--'+t[0],t[1]+' '+t[2],'Team']),...[...new Map(I.teams.flatMap(t=>String(t[8]||'').split(' & ').filter(n=>n&&mk(n).includes(q)).map(n=>[mk(n),n]))).entries()].slice(0,3).map(([k,n])=>['manager--'+k,n,'Manager']),...I.riders.filter(r=>r[0].includes(q)).slice(0,8).map(r=>['rider--'+r[0],r[1],'Rider'])].slice(0,10);
  hits.innerHTML=H.map(h=>`<li><a href="#${esc(h[0])}">${esc(h[1])}<small>${h[2]}</small></a></li>`).join('')||'<li style="padding:9px">No matches</li>';hits.hidden=false};
find.onkeydown=e=>{const A=[...hits.querySelectorAll('a')];if(e.key=='Escape')hits.hidden=true;if(e.key=='Enter'&&A.length){location.hash=A[Math.max(0,sel)].hash;find.value='';hits.hidden=true}
  if(/^Arrow(Up|Down)$/.test(e.key)&&A.length){e.preventDefault();sel=(sel+(e.key=='ArrowDown'?1:-1)+A.length)%A.length;A.forEach((a,i)=>a.classList.toggle('on',i==sel))}};
hits.onclick=()=>{find.value='';hits.hidden=true};document.addEventListener('click',e=>{if(!e.target.closest('.find'))hits.hidden=true});
go()
}
