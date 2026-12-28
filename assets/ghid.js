(function(){
var d=document,BASE=d.currentScript.src.replace(/assets\/ghid\.js.*$/,''),$=function(s){return d.querySelector(s)},all=function(s){return [].slice.call(d.querySelectorAll(s))};
var EN=d.documentElement.lang==='en';function T(ro,en){return EN?en:ro}
// limba aleasă se ține minte; ancora din pagină se păstrează când schimbi limba
function lim(l){try{localStorage.setItem('ghidoras_lang',l)}catch(e){}}
all('.lng a').forEach(function(a){a.addEventListener('click',function(){lim(a.dataset.l);a.href=a.href.split('#')[0]+location.hash})});
function norm(s){return s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()}
var t=$('.tema');if(t)t.onclick=function(){var n=d.documentElement.dataset.theme==='dark'?'light':'dark';d.documentElement.dataset.theme=n;try{localStorage.setItem('ghidoras_theme',n)}catch(e){}};

// pozele vin de la Wikimedia: dacă una pică temporar, mai încercăm de două ori
function again(i){var n=+(i.dataset.r||0);if(n>1){i.style.visibility='hidden';return}i.dataset.r=n+1;setTimeout(function(){var u=i.currentSrc||i.src;i.removeAttribute('srcset');i.src=u.split('?')[0]+'?r='+(n+1)},1500*(n+1))}
d.addEventListener('error',function(e){if(e.target.tagName==='IMG')again(e.target)},true);
all('img').forEach(function(i){if(i.complete&&i.currentSrc&&!i.naturalWidth)again(i)});

// colecția: orașele în care ai fost, ținute doar în browserul ăsta
var K='ghidoras_colectie',NR=319;
function get(){try{return JSON.parse(localStorage.getItem(K)||'[]')}catch(e){return []}}
function set(a){try{localStorage.setItem(K,JSON.stringify(a));return true}catch(e){toast(T('Browserul nu lasă site-ul să salveze. Folosește linkul colecției.','Your browser won’t let the site save this. Use the collection link instead.'));return false}}
function has(s){return get().indexOf(s)>=0}
function flip(s){var a=get(),i=a.indexOf(s);if(i<0)a.push(s);else a.splice(i,1);set(a);num();return i<0}
function num(){var n=get().length;all('.col b').forEach(function(x){x.textContent=n+T(' din ',' of ')+NR})}
window.addEventListener('storage',function(e){if(e.key===K)num()});
function toast(m){var o=$('.toast');if(o)o.remove();o=d.createElement('div');o.className='toast';o.setAttribute('role','status');o.textContent=m;d.body.appendChild(o);setTimeout(function(){o.remove()},3500)}

// distribuire: meniul telefonului sau fereastra noastră
function copy(u,box){
  function no(){var i=box.querySelector('input');i.hidden=false;i.value=u;i.focus();i.select();toast(T('Copiază linkul din căsuță','Copy the link from the box'))}
  if(navigator.clipboard)navigator.clipboard.writeText(u).then(function(){box.close();toast(T('Link copiat','Link copied'))},no);else no()}
function share(u,t,sub){
  if(navigator.share&&matchMedia('(pointer:coarse)').matches){navigator.share({title:t,text:t,url:u}).catch(function(e){if(e.name!=='AbortError')sheet(u,t,sub)});return}
  sheet(u,t,sub)}
function sheet(u,t,sub){
  var g=$('#dist');if(g)g.remove();g=d.createElement('dialog');g.id='dist';g.setAttribute('aria-labelledby','dist-t');
  g.innerHTML='<h2 id="dist-t"></h2><p></p><input hidden readonly aria-label="'+T('Linkul de distribuit','Link to share')+'"><div class="sir"><button class="b p">'+T('Copiază linkul','Copy link')+'</button><a class="b" target="_blank" rel="noopener">WhatsApp</a><a class="b" target="_blank" rel="noopener">Facebook</a><a class="b">E-mail</a></div><button class="sh">'+T('Închide','Close')+'</button>';
  g.querySelector('h2').textContent=t;g.querySelector('p').textContent=sub||T('Trimite linkul cui vrei.','Send the link to anyone you like.');
  var a=g.querySelectorAll('a'),x=encodeURIComponent;
  a[0].href='https://wa.me/?text='+x(t+' '+u);a[1].href='https://www.facebook.com/sharer/sharer.php?u='+x(u);a[2].href='mailto:?subject='+x(t)+'&body='+x(u);
  g.querySelector('.b.p').onclick=function(){copy(u,g)};g.querySelector('.sh').onclick=function(){g.close()};
  g.onclick=function(e){if(e.target===g)g.close()};d.body.appendChild(g);g.showModal()}
d.addEventListener('click',function(e){var b=e.target.closest&&e.target.closest('[data-u]');if(b)share('https://ghidoras.ro'+b.dataset.u,b.dataset.t)});
window.Ghid={EN:EN,T:T,BASE:BASE,norm:norm,get:get,set:set,has:has,flip:flip,num:num,toast:toast,share:share};
num();

// cine are browserul în altă limbă vede o dată propunerea; alegerea se ține minte
(function(){var l;try{l=localStorage.getItem('ghidoras_lang')}catch(e){return}var a=$('.lng a[data-l=en]');
  if(EN||l||!a||/^(ro|mo)/i.test(navigator.language||'ro'))return;
  var b=d.createElement('div');b.className='alege';b.lang='en';b.innerHTML='<div class="w"><p>This guide is also available in English.</p><div class="sir"><a class="b p">Read in English</a><button type="button" class="b" lang="ro">Rămân în română</button></div></div>';
  b.querySelector('a').href=a.href+location.hash;b.querySelector('a').onclick=function(){lim('en')};b.querySelector('button').onclick=function(){lim('ro');b.remove()};d.body.insertBefore(b,d.body.firstChild)})();

// ștampila de pe pagina orașului
var st=$('.oras .st');
if(st){var tm=$('.oras .t'),slug=st.dataset.s,pic=function(){var h=has(slug);tm.classList.toggle('are',h);st.setAttribute('aria-pressed',h);st.textContent=h?T('Scoate ștampila','Remove the stamp'):T('Am fost aici','I’ve been here')};
  st.onclick=function(){flip(slug);pic();tm.classList.add('nou')};pic();window.addEventListener('storage',pic)}

// filtre + „arată toate"
var L=all('#locuri .loc'),mai=$('#locuri .mai'),cat='',LIM=12,open=false;
function show(){var n=0;L.forEach(function(x){var ok=!cat||x.dataset.c===cat;if(ok)n++;x.hidden=!ok||(!open&&n>LIM)});if(mai){mai.hidden=open||n<=LIM;mai.textContent=T('Arată toate cele '+n+' de locuri','Show all '+n+' places')}}
all('#locuri .filtre button').forEach(function(b){b.onclick=function(){cat=b.dataset.c;open=false;all('#locuri .filtre button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});show()}});
if(mai)mai.onclick=function(){open=true;show()};
if(L.length)show();

// liste de localuri: primele 8, apoi toate
all('.mai[data-lista]').forEach(function(b){var li=[].slice.call(b.previousElementSibling.children);li.forEach(function(x,i){x.hidden=i>7});b.onclick=function(){li.forEach(function(x){x.hidden=false});b.remove();li[8].querySelector('a').focus({preventScroll:true})}});
var tb=all('.taburi button'),gr=all('.grup');
function tab(g){gr.forEach(function(x){x.hidden=x.dataset.g!==g});tb.forEach(function(x){x.setAttribute('aria-pressed',x.dataset.g===g)})}
if(tb.length){tb.forEach(function(b){b.onclick=function(){tab(b.dataset.g)}});tab(tb[0].dataset.g)}

// un link trimis de cineva poate duce la un loc ascuns de „arată toate”
function catre(){
  var x=location.hash.length>1&&d.getElementById(decodeURIComponent(location.hash.slice(1)));
  if(!x)return;if(!/^(ARTICLE|LI)$/.test(x.tagName)){x.scrollIntoView({behavior:'instant',block:'start'});return}
  if(x.classList.contains('loc')){if(x.hidden){cat='';open=true;all('#locuri .filtre button').forEach(function(b,i){b.setAttribute('aria-pressed',i===0)});show()}}
  else{var g=x.closest('.grup');if(g&&g.hidden)tab(g.dataset.g);if(x.hidden){var m=x.parentNode.nextElementSibling;[].forEach.call(x.parentNode.children,function(y){y.hidden=false});if(m&&m.matches('[data-lista]'))m.remove()}}
  x.scrollIntoView({behavior:'instant',block:'start'});x.classList.remove('tinta');void x.offsetWidth;x.classList.add('tinta')}
window.addEventListener('hashchange',catre);catre();if(location.hash&&d.fonts)d.fonts.ready.then(catre);

// harta se încarcă abia când ajungi la ea
var h=$('#harta');
if(h){
  var go=function(){
    var c=d.createElement('link');c.rel='stylesheet';c.href=BASE+'assets/leaflet/leaflet.css?v=1';d.head.appendChild(c);
    var s=d.createElement('script');s.src=BASE+'assets/leaflet/leaflet.js?v=1';s.onload=function(){
      var P=JSON.parse($('#puncte').textContent),m=L_.map(h,{scrollWheelZoom:false});
      L_.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(m);
      var g=P.map(function(p){var a=d.createElement('a');a.href='#'+p[3];a.textContent=p[0];a.onclick=function(){cat='';open=true;show()};
        return L_.marker([p[1],p[2]],{title:p[0],icon:L_.divIcon({className:'pin',iconSize:[18,18]})}).bindPopup(a).addTo(m)});
      m.fitBounds(L_.featureGroup(g).getBounds().pad(.15),{maxZoom:15});
    };d.head.appendChild(s)};
  Object.defineProperty(window,'L_',{get:function(){return window.L}});
  if('IntersectionObserver'in window){var io=new IntersectionObserver(function(e){if(e[0].isIntersecting){io.disconnect();go()}},{rootMargin:'300px'});io.observe(h)}else go();
}
})();
