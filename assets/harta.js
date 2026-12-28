// Harta de pe prima pagină: județe, orașe, timbre și colecția ta
(function(){
var d=document,$=function(s){return d.querySelector(s)},H=window.HARTA,G=window.Ghid;if(!H||!G)return;
var T=G.T,EN=G.EN,CAP='București',DIR=EN?'en/cities/':'orase/',PG=EN?'/en/cities/':'/orase/';
if(EN){CAP='Bucharest';H.pus=H.pus.replace('Ștampilat','Stamped');H.j.forEach(function(j){if(j[0]==='București')j[0]=CAP});H.c.forEach(function(c){if(c[8]==='bucuresti')c[0]=CAP;c[10]=''})}
var J=H.j,C=H.c,F=['#ff9a4d','#ffd04a','#4fcb95','#93a9ff'],NS='http://www.w3.org/2000/svg',idx={},cod={};
C.forEach(function(c,i){idx[c[8]]=i;cod[c[12]]=i});
var map=$('.harta'),svg=map.querySelector('svg'),W,A,full,v,j=-1,cur,cat=-1,still=true,moved=false,raf,paths,dots,acs={},tags=[],primit=null;
var BIG={'București':1,'Bucharest':1,'Cluj-Napoca':1,'Timișoara':1,'Iași':1,'Oradea':1,'Craiova':1,'Suceava':1,'Galați':1,'Arad':1,'Baia Mare':1,'Brașov':1,'Sibiu':1,'Constanța':1};
function el(n,c,p){var x=d.createElement(n);if(c)x.className=c;if(p)p.appendChild(x);return x}
function de(n){return n+(!EN&&(n%100>19||(n&&n%100===0))?' de':'')}
function num(c){return cat<0?c[4].reduce(function(a,b){return a+b},0):c[4][cat]}
function src(c,w){return c[9].replace('/960px-','/'+w+'px-')}
function lista(){return (primit||G.get()).map(function(s){return idx[s]}).filter(function(i){return i>=0})}
function jn(n){return n===CAP?T('Capitala','the capital'):T('județul '+n,n+' County')}

// --- linkul colecției: un bit pentru fiecare oraș, după codul lui fix
function pack(ids){var b=[];ids.forEach(function(i){var k=C[i][12];b[k>>3]=(b[k>>3]||0)|1<<(k&7)});var s='';for(var i=0;i<b.length;i++)s+=String.fromCharCode(b[i]||0);return btoa(s).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')}
function unpack(t){try{var s=atob(t.replace(/-/g,'+').replace(/_/g,'/')),r=[];for(var i=0;i<s.length;i++)for(var k=0;k<8;k++)if(s.charCodeAt(i)>>k&1&&cod[i*8+k]!=null)r.push(cod[i*8+k]);return r}catch(e){return []}}

// --- desen
J.forEach(function(x,k){var p=d.createElementNS(NS,'path'),t=d.createElementNS(NS,'title');p.setAttribute('d',x[2]);p.setAttribute('vector-effect','non-scaling-stroke');p.style.setProperty('--f',F[x[1]]);t.textContent=x[0];p.appendChild(t);p.onclick=function(){if(!moved)county(k)};svg.appendChild(p)});
C.forEach(function(c,i){var p=d.createElementNS(NS,'circle');p.setAttribute('cx',c[1]);p.setAttribute('cy',c[2]);p.onclick=function(){if(!moved)city(i)};svg.appendChild(p)});
paths=[].slice.call(svg.querySelectorAll('path'));dots=[].slice.call(svg.querySelectorAll('circle'));
function zoomed(){return v.w<700}
function fit(k){var b=J[k][3],bw=b[2]-b[0],bh=b[3]-b[1],w=Math.min(1006,Math.max(bw,bh/A)*1.34);return {x:(b[0]+b[2])/2-w/2,y:(b[1]+b[3])/2-w*A*.54,w:w}}
function size(){W=map.clientWidth;A=map.clientHeight/W;full={x:-8,y:350-1006*A/2,w:1006}}
function draw(){
  var h=v.w*A,px=v.w/W,z=zoomed(),small=W<500;
  svg.setAttribute('viewBox',v.x+' '+v.y+' '+v.w+' '+h);
  map.classList.toggle('z',z);map.classList.toggle('fara',j<0);
  dots.forEach(function(p,i){var n=num(C[i]),m=z&&(j<0||C[i][3]===j);p.setAttribute('r',(n||cat<0?(m?5+Math.min(5,n/4):(2.2+Math.min(5,n/7))*(small&&!z?.62:1)):0)*px);p.classList.toggle('m',m)});
  Object.keys(acs).forEach(function(i){var c=C[i],a=acs[i];a.style.left=(c[1]-v.x)/v.w*100+'%';a.style.top=(c[2]-v.y)/h*100+'%'});
  names()}
function names(){
  tags.forEach(function(t){t.remove()});tags=[];if(!still)return;
  var h=v.w*A,z=zoomed(),X=function(c){return (c[1]-v.x)/v.w*W},Y=function(c){return (c[2]-v.y)/h*W*A},ids=Object.keys(acs).map(Number);
  var used=ids.map(function(i){var a=acs[i],w=a.offsetWidth,q=a.offsetHeight;return [X(C[i])-w/2,Y(C[i])-q,w,q]});
  var hot={};lista().forEach(function(i){hot[C[i][3]]=1});
  C.map(function(c,i){return i}).filter(function(i){var c=C[i];return ids.indexOf(i)<0&&(z?j<0||c[3]===j:W>=600&&BIG[c[0]])&&(cat<0||num(c))}).sort(function(a,b){return num(C[b])-num(C[a])||C[b][7]-C[a][7]}).forEach(function(i){
    var c=C[i],x=X(c),y=Y(c),w=c[0].length*(z?15:13)*.56+14;if(x<4||x>W-4||y<12||y>W*A-12)return;
    [1,-1].some(function(s){var b=[s>0?x+9:x-9-w,y-11,w,22];if(b[0]<2||b[0]+w>W-2)return false;
      if(!used.every(function(u){return b[0]+b[2]<u[0]||u[0]+u[2]<b[0]||b[1]+b[3]<u[1]||u[1]+u[3]<b[1]}))return false;
      used.push(b);var t=el('button','tag'+(hot[c[3]]?' pe':''),map);t.type='button';t.textContent=c[0];t.style.left=b[0]/W*100+'%';t.style.top=y/(W*A)*100+'%';t.onclick=function(){if(!moved)city(i)};tags.push(t);return true})})}
function stamps(){ // timbrele de pe hartă: orașele bifate și cel ales
  var ids=lista(),on={},hot={},keep={};ids.forEach(function(i){on[i]=1;hot[C[i][3]]=1;keep[i]=1});if(cur>=0)keep[cur]=1;
  if(ids.length>60&&W<600)Object.keys(keep).forEach(function(i){if(+i!==cur&&!(j>=0&&C[i][3]===j))delete keep[i]});
  Object.keys(acs).forEach(function(i){if(!keep[i]){acs[i].remove();delete acs[i]}});
  Object.keys(keep).forEach(function(i){i=+i;var a=acs[i],c=C[i];
    if(!a){a=acs[i]=el('button','',map);a.type='button';a.setAttribute('aria-label',c[0]);var t=el('span','t',a),p=el('span','ph',t),m=el('img','',p);m.alt='';m.src=src(c,330);el('b','',t).textContent=c[0];a.onclick=function(){if(!moved)city(i)}}
    a.className='ac'+(i===cur?' x':'');a.firstChild.style.setProperty('--c',i===cur?'#fff':F[J[c[3]][1]])});
  paths.forEach(function(p,k){p.classList.toggle('are',!!hot[k]);p.classList.toggle('on',k===j)});
  dots.forEach(function(p,i){p.classList.toggle('are',!!on[i]);p.classList.toggle('x',i===cur)});
  return ids}
function mic(i,on){var c=C[i],k=num(c),b=el('button','mic t'+(on?' are':''));b.type='button';if(on)b.style.setProperty('--c',F[J[c[3]][1]]);
  b.innerHTML='<span class="ph"><img alt="" loading="lazy" src="'+src(c,330)+'">'+H.pus+'</span><b></b><small></small>';b.querySelector('b').textContent=c[0];b.querySelector('small').textContent=k?de(k)+(k===1?T(' loc',' place'):T(' locuri',' places')):T('Vezi ce e aproape','See what’s nearby');
  b.onclick=function(){city(i);$('.fisa').scrollIntoView({block:'nearest'})};return b}
function side(){
  var ids=stamps(),on={};ids.forEach(function(i){on[i]=1});
  var c=C[cur],f=$('.fisa'),n=c[4].reduce(function(a,b){return a+b},0),im=f.querySelector('.ph img'),u=src(c,500);
  f.style.setProperty('--c',F[J[c[3]][1]]);f.classList.toggle('are',!!on[cur]);
  if(im.getAttribute('src')!==u){im.src=u;im.alt=c[10]||c[0]}
  f.querySelector('h2').textContent=c[0];
  f.querySelector('.l1').textContent=n?de(n)+(n===1?T(' loc de văzut',' place to see'):T(' locuri de văzut',' places to see')):T('Obiective în împrejurimi','Places to see nearby');
  f.querySelector('.l2').textContent=[J[c[3]][0]===c[0]?'':jn(J[c[3]][0]),c[5]?de(c[5])+(c[5]===1?' restaurant':T(' restaurante',' restaurants')):'',c[6]?de(c[6])+(c[6]===1?T(' cazare',' place to stay'):T(' cazări',' places to stay')):''].filter(Boolean).join(', ');
  var s=f.querySelector('.st');s.textContent=on[cur]?T('Scoate ștampila','Remove the stamp'):T('Am fost aici','I’ve been here');s.setAttribute('aria-pressed',!!on[cur]);s.hidden=!!primit;
  f.querySelector('.b.p').href=G.BASE+DIR+c[8]+'/';var q=f.querySelector('.sh');q.dataset.u=PG+c[8]+'/';q.dataset.t=c[0]+T(' pe',' on')+' Ghid Oraș';
  // progres
  var hot={};ids.forEach(function(i){hot[C[i][3]]=1});var nj=Object.keys(hot).length,pr=$('.prog');
  pr.querySelector('.n').textContent=ids.length+T(' din ',' of ')+C.length+T(' orașe',' cities');pr.querySelector('.nj').textContent=nj===1?T('1 județ colorat','1 county coloured in'):de(nj)+T(' județe colorate',' counties coloured in');pr.querySelector('i').style.width=(ids.length?Math.max(1,ids.length/C.length*100):0)+'%';
  // lista de sub hartă
  var S=$('#colectia'),l=j>=0?C.map(function(x,i){return i}).filter(function(i){return C[i][3]===j}).sort(function(a,b){return num(C[b])-num(C[a])||C[b][7]-C[a][7]}):ids;
  S.querySelector('h2').textContent=j>=0?(J[j][0]===CAP?CAP:T('Orașele din județul '+J[j][0],'Cities in '+J[j][0]+' County')):primit?T('Colecția primită','Shared collection'):T('Colecția mea','My collection');
  S.querySelector('.h').textContent=j>=0?T('Alege un oraș sau atinge alt județ pe hartă.','Pick a city, or tap another county on the map.'):ids.length?(primit?T('Acestea sunt orașele din linkul primit.','These are the cities from the link you opened.'):T('Se păstrează doar în browserul ăsta. Salvează linkul ca s-o ai și pe alt telefon sau dacă ștergi datele.','It is kept only in this browser. Save the link to have it on another phone, or in case you clear your data.')):T('Alege un oraș pe hartă și apasă „Am fost aici”. Județul lui se colorează, iar timbrul apare aici.','Pick a city on the map and press “I’ve been here”. Its county gets coloured in and the stamp appears here.');
  S.querySelector('.salv').hidden=j>=0||!ids.length||!!primit;
  var g=S.querySelector('.gr');g.textContent='';l.forEach(function(i){g.appendChild(mic(i,on[i]))});
  $('.ctrl select').value=j;$('#tara').hidden=j<0&&!zoomed()}
function all(){stamps();draw();side()}
function fly(to){
  cancelAnimationFrame(raf);if(matchMedia('(prefers-reduced-motion:reduce)').matches){v=to;still=true;draw();return}
  var a=v,t0=performance.now();still=false;
  (function step(t){var k=Math.min(1,Math.max(0,(t-t0)/520)),e=1-Math.pow(1-k,3);v={x:a.x+(to.x-a.x)*e,y:a.y+(to.y-a.y)*e,w:a.w+(to.w-a.w)*e};if(k>=1){v=to;still=true}draw();if(k<1)raf=requestAnimationFrame(step)})(t0)}
function county(k){var l=C.map(function(c,i){return i}).filter(function(i){return C[i][3]===k}).sort(function(a,b){return num(C[b])-num(C[a])||C[b][7]-C[a][7]});j=k;cur=l[0];side();fly(fit(k))}
function city(i){var k=C[i][3],n=k!==j;cur=i;j=k;side();if(n)fly(fit(k));else draw()}
function home(){j=-1;side();fly(full)}
function zoom(f){var w=Math.max(60,Math.min(1006,v.w*f));if(w>=1000){home();return}fly({x:v.x+(v.w-w)/2,y:v.y+(v.w-w)*A/2,w:w});$('#tara').hidden=false}

// --- tras și ciupit
var P={},g0;
function start(){var k=Object.keys(P),r=map.getBoundingClientRect(),a=P[k[0]],b=P[k[1]];g0=k.length?{v:v,r:r,x:b?(a.x+b.x)/2:a.x,y:b?(a.y+b.y)/2:a.y,s:b?Math.hypot(a.x-b.x,a.y-b.y):0}:null}
map.addEventListener('pointerdown',function(e){if(e.button)return;if(!Object.keys(P).length)moved=false;P[e.pointerId]={x:e.clientX,y:e.clientY};cancelAnimationFrame(raf);if(!still){still=true;draw()}start()});
window.addEventListener('pointermove',function(e){
  if(!P[e.pointerId]||!g0)return;P[e.pointerId]={x:e.clientX,y:e.clientY};
  var k=Object.keys(P),a=P[k[0]],b=P[k[1]],x=b?(a.x+b.x)/2:a.x,y=b?(a.y+b.y)/2:a.y;
  if(!b&&!(g0.v.w<700))return;if(!moved&&!b&&Math.abs(x-g0.x)+Math.abs(y-g0.y)<7)return;
  moved=true;still=false;var o=g0.v,w=b?Math.max(60,Math.min(1006,o.w*g0.s/Math.max(20,Math.hypot(a.x-b.x,a.y-b.y)))):o.w,r=g0.r;
  var cx=o.x+(g0.x-r.left)/r.width*o.w,cy=o.y+(g0.y-r.top)/r.width*o.w;
  v={x:Math.max(-w*.6,Math.min(1000-w*.4,cx-(x-r.left)/r.width*w)),y:Math.max(-w*A*.6,Math.min(700-w*A*.4,cy-(y-r.top)/r.width*w)),w:w};draw()});
function up(e){if(!P[e.pointerId])return;delete P[e.pointerId];start();if(moved&&!Object.keys(P).length){still=true;if(v.w>=930)home();else{draw();$('#tara').hidden=false}setTimeout(function(){moved=false},60)}}
window.addEventListener('pointerup',up);window.addEventListener('pointercancel',up);
svg.addEventListener('dragstart',function(e){e.preventDefault()});

// --- comenzi
d.querySelectorAll('.chips .b').forEach(function(b){b.onclick=function(){cat=+b.dataset.k;d.querySelectorAll('.chips .b').forEach(function(x){x.setAttribute('aria-pressed',x===b)});draw();side()}});
$('.ctrl select').onchange=function(){var k=+this.value;if(k<0)home();else county(k)};
$('#mic').onclick=function(){zoom(1.7)};$('#mare').onclick=function(){zoom(.6)};$('#tara').onclick=home;
$('.fisa .st').onclick=function(){var x=G.flip(C[cur][8]);$('.fisa').classList.toggle('nou',x);all();
  if(x&&G.get().length===1)G.toast(T('Prima ștampilă! Colecția ta e sub hartă.','Your first stamp! Your collection is below the map.'))};
function cod2url(){return 'https://ghidoras.ro/'+T('','en/')+'#c='+pack(lista())}
$('#link').onclick=function(){var n=lista().length;G.share(cod2url(),T('Am fost în '+de(n)+(n===1?' oraș':' orașe')+' din România','I’ve been to '+n+(n===1?' city':' cities')+' in Romania'),T('Trimite-ți linkul pe WhatsApp sau pe e-mail. Când îl deschizi pe alt telefon ori calculator, colecția revine. Dacă mai bifezi orașe, fă un link nou.','Send yourself the link on WhatsApp or by e-mail. Open it on another phone or computer and your collection comes back. If you tick more cities, make a new link.'))};
// căutare
var q=$('#q'),rez=$('.rez');
q.oninput=function(){var t=G.norm(q.value.trim());rez.textContent='';if(!t)return;
  var m=C.map(function(c,i){return i}).filter(function(i){return G.norm(C[i][0]).indexOf(t)>=0||EN&&C[i][8].indexOf(t)===0||G.norm(J[C[i][3]][0]).indexOf(t)===0}).sort(function(a,b){return (G.norm(C[b][0]).indexOf(t)===0)-(G.norm(C[a][0]).indexOf(t)===0)||C[b][7]-C[a][7]}).slice(0,6);
  m.forEach(function(i){var b=el('button','',rez);b.type='button';b.textContent=C[i][0];el('span','',b).textContent=J[C[i][3]][0];b.onclick=function(){pick(i)}});
  if(!m.length)el('p','',rez).textContent=T('Niciun oraș cu numele ăsta. Satele și comunele nu sunt încă în ghid.','No city by that name. Villages are not in the guide yet.')};
function pick(i){q.value='';rez.textContent='';q.blur();city(i);if(W<900)$('.fisa').scrollIntoView({block:'center'})}
q.onkeydown=function(e){if(e.key==='Enter'){var b=rez.querySelector('button');if(b)b.click()}if(e.key==='Escape'){q.value='';rez.textContent=''}};
d.addEventListener('click',function(e){if(!e.target.closest('.cauta'))rez.textContent=''});
$('.geo').onclick=function(){var b=this;if(!navigator.geolocation){b.textContent=T('Browserul nu oferă locația. Caută orașul după nume.','Your browser doesn’t share location. Search for the city by name.');return}b.textContent=T('Caut orașul cel mai apropiat','Looking for the nearest city');
  navigator.geolocation.getCurrentPosition(function(p){var la=p.coords.latitude,lo=p.coords.longitude,k=Math.cos(la*Math.PI/180),best=0,bd=1e9;C.forEach(function(c,i){var x=Math.hypot(c[11][0]-la,(c[11][1]-lo)*k);if(x<bd){bd=x;best=i}});b.textContent=T('Cel mai aproape de tine: ','Nearest to you: ')+C[best][0];pick(best)},function(){b.textContent=T('Nu am primit acces la locație. Caută orașul după nume.','No access to your location. Search for the city by name.')},{timeout:10000})};

// --- colecție primită prin link
function link(){
  var m=/^#c=([\w-]+)$/.exec(location.hash),box=$('.primit');if(!m)return;
  var ids=unpack(m[1]);if(!ids.length){G.toast(T('Linkul colecției nu e întreg. Cere-l din nou.','The collection link is incomplete. Ask for it again.'));return}
  primit=ids.map(function(i){return C[i][8]});var own=G.get(),noi=primit.filter(function(s){return own.indexOf(s)<0});
  function gata(){primit=null;box.hidden=true;history.replaceState(null,'',location.pathname);Object.keys(acs).forEach(function(i){acs[i].remove()});acs={};all()}
  if(!noi.length&&own.length===primit.length){gata();G.toast(T('Colecția din link e deja aici.','The collection in this link is already here.'));return}
  box.hidden=false;box.querySelector('p').textContent=EN?'You’ve opened a collection of '+ids.length+(ids.length===1?' city':' cities')+'. It’s on the map now.'+(own.length&&noi.length?' '+noi.length+(noi.length===1?' is':' are')+' not in your collection.':''):'Ai deschis o colecție cu '+de(ids.length)+(ids.length===1?' oraș':' orașe')+'. O vezi acum pe hartă.'+(own.length&&noi.length?' '+(noi.length===1?'Un oraș nu e':de(noi.length)+' orașe nu sunt')+' în colecția ta.':'');
  $('#ia').textContent=own.length?T('Adaugă la colecția mea','Add to my collection'):T('E a mea, păstreaz-o aici','It’s mine, keep it here');$('#ia').hidden=!noi.length;
  $('#ia').onclick=function(){if(G.set(own.concat(noi)))G.toast(T('Colecția e salvată în browserul ăsta.','The collection is saved in this browser.'));G.num();gata()};
  $('#nu').textContent=own.length?T('Înapoi la harta mea','Back to my map'):T('Vreau harta mea goală','Start with an empty map');$('#nu').onclick=gata;j=-1;v=full;cur=ids[0];all()}
window.addEventListener('hashchange',link);
window.addEventListener('storage',function(){if(!primit)all()});
window.addEventListener('pageshow',function(e){if(e.persisted){G.num();all()}});
var rt;window.addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){if(map.clientWidth===W)return;size();v=j>=0?fit(j):full;all()},120)});
if(d.fonts)d.fonts.ready.then(function(){names()});

size();v=full;var top=H.top,mine=lista();cur=mine.length?mine[mine.length-1]:idx[top[Math.floor(Date.now()/864e5)%top.length]];all();link();
})();
