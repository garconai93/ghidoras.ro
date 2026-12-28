(function(){
var d=document,BASE=d.currentScript.src.replace(/assets\/ghid\.js.*$/,''),$=function(s){return d.querySelector(s)},all=function(s){return [].slice.call(d.querySelectorAll(s))};
function norm(s){return s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()}
var t=$('.tema');if(t)t.onclick=function(){var n=d.documentElement.dataset.theme==='dark'?'light':'dark';d.documentElement.dataset.theme=n;try{localStorage.setItem('ghidoras_theme',n)}catch(e){}};

// pozele vin de la Wikimedia: dacă una pică temporar, mai încercăm de două ori
function again(i){var n=+(i.dataset.r||0);if(n>1){i.style.visibility='hidden';return}i.dataset.r=n+1;setTimeout(function(){var u=i.currentSrc||i.src;i.removeAttribute('srcset');i.src=u.split('?')[0]+'?r='+(n+1)},1500*(n+1))}
d.addEventListener('error',function(e){if(e.target.tagName==='IMG')again(e.target)},true);
all('img').forEach(function(i){if(i.complete&&i.currentSrc&&!i.naturalWidth)again(i)});

// căutare
var q=$('#q');
if(q){
  var O=JSON.parse($('#orase').textContent),rez=$('.rez');
  function row(o,extra){var a=d.createElement('a'),s=d.createElement('span');a.href=BASE+'orase/'+o[1]+'/';a.textContent=o[0];s.textContent=extra||o[2];a.appendChild(s);return a}
  q.oninput=function(){
    var v=norm(q.value.trim());rez.textContent='';if(!v)return;
    var m=O.filter(function(o){return norm(o[0]).indexOf(v)>=0||norm(o[2]).indexOf(v)===0});
    m.sort(function(a,b){return (norm(b[0]).indexOf(v)===0)-(norm(a[0]).indexOf(v)===0)||b[5]-a[5]});
    m.slice(0,8).forEach(function(o){rez.appendChild(row(o))});
    if(!m.length){var p=d.createElement('p');p.textContent='Niciun oraș cu numele ăsta. Satele și comunele nu sunt încă în ghid.';rez.appendChild(p)}
  };
  q.onkeydown=function(e){if(e.key==='Enter'){var a=rez.querySelector('a');if(a)location.href=a.href}if(e.key==='Escape'){q.value='';rez.textContent=''}};
  $('.geo').onclick=function(){var b=this;if(!navigator.geolocation){b.textContent='Browserul nu oferă locația. Caută orașul după nume.';return}
    b.textContent='Caut orașul cel mai apropiat';
    navigator.geolocation.getCurrentPosition(function(p){
      var la=p.coords.latitude,lo=p.coords.longitude,k=Math.cos(la*Math.PI/180);
      var o=O.slice().sort(function(a,b){return Math.hypot(a[3]-la,(a[4]-lo)*k)-Math.hypot(b[3]-la,(b[4]-lo)*k)})[0];
      location.href=BASE+'orase/'+o[1]+'/';
    },function(){b.textContent='Nu am primit acces la locație. Caută orașul după nume.'},{timeout:10000})};
  var svg=$('.harta-ro svg'),ales=$('.ales');
  // pe telefon punctele sunt mici: alegem orașul cel mai apropiat de atingere
  svg.addEventListener('click',function(e){
    var r=svg.getBoundingClientRect(),best,bd=1e9;
    all('.harta-ro circle').forEach(function(c){var b=c.getBoundingClientRect(),x=Math.hypot(b.left+b.width/2-e.clientX,b.top+b.height/2-e.clientY);c.classList.remove('on');if(x<bd){bd=x;best=c}});
    if(bd>r.width*.06)return;best.classList.add('on');
    var o=O[+best.dataset.i];ales.textContent='';var a=d.createElement('a');a.href=BASE+'orase/'+o[1]+'/';a.textContent='Deschide ghidul: '+o[0]+', '+o[2];ales.appendChild(a);
  });
}

// filtre + „arată toate"
var L=all('#locuri .loc'),mai=$('#locuri .mai'),cat='',LIM=12,open=false;
function show(){var n=0;L.forEach(function(x){var ok=!cat||x.dataset.c===cat;if(ok)n++;x.hidden=!ok||(!open&&n>LIM)});if(mai){mai.hidden=open||n<=LIM;mai.textContent='Arată toate cele '+n+' de locuri'}}
all('#locuri .filtre button').forEach(function(b){b.onclick=function(){cat=b.dataset.c;open=false;all('#locuri .filtre button').forEach(function(x){x.setAttribute('aria-pressed',x===b)});show()}});
if(mai)mai.onclick=function(){open=true;show()};
if(L.length)show();

// liste de localuri: primele 8, apoi toate
all('.mai[data-lista]').forEach(function(b){var li=[].slice.call(b.previousElementSibling.children);li.forEach(function(x,i){x.hidden=i>7});b.onclick=function(){li.forEach(function(x){x.hidden=false});b.remove();li[8].querySelector('a').focus({preventScroll:true})}});
var tb=all('.taburi button'),gr=all('.grup');
function tab(g){gr.forEach(function(x){x.hidden=x.dataset.g!==g});tb.forEach(function(x){x.setAttribute('aria-pressed',x.dataset.g===g)})}
if(tb.length){tb.forEach(function(b){b.onclick=function(){tab(b.dataset.g)}});tab(tb[0].dataset.g)}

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
