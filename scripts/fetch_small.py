"""Locuri de văzut pentru orașele fără obiective cu poză în Wikidata: OpenStreetMap (prin Overture, ODbL) și Overture Places.

    python scripts/fetch_small.py   # din rădăcina proiectului, după fetch_places.py
Pași: descarcă elementele cu nume, le potrivește pe limita orașului, le filtrează, corectează numele, scrie ghid/alte.json.
"""
import os
if not os.path.exists(".guide-cache/building.parquet"):
    import pyarrow.compute as pc,pyarrow.dataset as ds,pyarrow.fs as fs,pyarrow.parquet as pq,time,collections
    s3=fs.S3FileSystem(anonymous=True,region="us-west-2");F=pc.field;R="overturemaps-us-west-2/release/2026-12-16.0"
    bb=(F("bbox","xmin")>20.2)&(F("bbox","xmax")<29.8)&(F("bbox","ymin")>43.6)&(F("bbox","ymax")<48.3)&F("names").is_valid()
    for th,ty in [("base","infrastructure"),("base","land_use"),("base","land"),("base","water"),("buildings","building")]:
        t0=time.time();d=ds.dataset(f"{R}/theme={th}/type={ty}/",filesystem=s3,format="parquet")
        cols=[c for c in["id","names","subtype","class","bbox","sources","source_tags","wikidata"] if c in d.schema.names]
        t=d.to_table(columns=cols,filter=bb);pq.write_table(t,f".guide-cache/{ty}.parquet");print(ty,len(t),round(time.time()-t0),collections.Counter(zip(t['subtype'].to_pylist(),t['class'].to_pylist())).most_common(45),flush=True)

# 1. potrivire pe orașe
import sys,json,re,collections;sys.path.insert(0,'scripts')
import fetch_places as P,shapely,pyarrow.parquet as pq
from shapely import STRtree
CA='.guide-cache/'
VECHI=json.load(open('ghid/alte.json')) if os.path.exists('ghid/alte.json') else {}
cities=[c for c in json.load(open('ghid/ghid.json'))['orase'] if len(c['in'])<=3 or c['s'] in VECHI]
div=pq.read_table(CA+'div.parquet');D=[r for r in div.to_pylist() if r['class']=='land' and r['subtype'] in('county','region','locality')];G=[shapely.from_wkb(r['geometry']) for r in D];tr=STRtree(G);area={}
clean=lambda s:re.sub(r'^(municipiul|orasul|oras)-','',P.norm(s))
for c in cities:
    pt=shapely.Point(c['at'][1],c['at'][0]);ok=lambda i:clean(D[i]['names']['primary']) in(P.norm(c['n']),{'rosiori-de-vede':'rosiorii-de-vede'}.get(P.norm(c['n'])))
    hit=[i for i in tr.query(pt,predicate='within')];b=[i for st in('county','region','locality') for i in hit if D[i]['subtype']==st and ok(i)] or [i for i in range(len(D)) if D[i]['subtype']=='county' and ok(i) and G[i].distance(pt)<.1]
    if b:area[c['s']]=G[b[0]]
    else:print('fara limita',c['n'])
S=list(area);T=STRtree([area[s] for s in S])
def where(b):
    p=shapely.Point((b['xmin']+b['xmax'])/2,(b['ymin']+b['ymax'])/2);i=T.query(p,predicate='within');return (S[i[0]],[round(p.y,5),round(p.x,5)]) if len(i) else (None,None)
out=collections.defaultdict(list)
for f in('building','infrastructure','land_use','land','water'):
    for r in pq.read_table(CA+f+'.parquet').to_pylist():
        s,at=where(r['bbox'])
        if not s:continue
        tg=dict(r.get('source_tags') or []);n=r['names']['primary'];cm=dict(r['names'].get('common') or [])
        out[s].append({'n':cm.get('ro') or n,'src':f,'k':f"{r['subtype']}/{r['class']}",'tg':{k:v for k,v in tg.items() if k in('historic','tourism','amenity','leisure','heritage','religion','denomination','man_made','wikipedia','ref:RO:lmi','natural')},'wd':r.get('wikidata'),'at':at})
KEEP={'historic_site','christian_place_of_worship','park','museum','lake','art_gallery','beach','cultural_center','theatre_venue','monument','national_park','nature_reserve','zoo','castle','garden','jewish_place_of_worship','muslim_place_of_worship','place_of_worship','animal_attraction','religious_landmark','amusement_park','swimming_pool'}
for r in pq.read_table(CA+'overture.parquet').to_pylist():
    if r['basic_category'] not in KEEP:continue
    s,at=where(r['bbox'])
    if s:out[s].append({'n':r['names']['primary'],'src':'place','k':r['basic_category']+'/'+((r['taxonomy'] or {}).get('primary') or ''),'cf':round(r['confidence'],2),'st':r['operating_status'],'web':(r['websites'] or [''])[0],'ds':r['sources'][0]['dataset'],'at':at})
json.dump(out,open('.guide-cache/cand.json','w'),ensure_ascii=False)

# 2. selecție
import json,re,collections,sys;sys.path.insert(0,'scripts')
from fetch_places import norm,km
cand=json.load(open('.guide-cache/cand.json'));G=json.load(open('ghid/ghid.json'));C={c['s']:c for c in G['orase'] if len(c['in'])<=3 or c['s'] in VECHI}
CULT=re.compile(r'adventi|baptis|penticost|martor|iehova|regatului|evanghelie|harisma|nazar|elim\b|betel|betania|church of|assembl|maranat|filadelf|emanuel|speran|rug[ăa]ciune|mesianic|azsm|isus|ministr|harului|familiei|international|bethel|calvary|mormon|creștin[ăa] (dup|liber|sf|bapt)|crestina',re.I)
NU=re.compile(r'\bsrl\b|s\.r\.l|s\.c\.|\bpfa\b|parohia(l[ăa])?\b|parcare|parchet|parc (auto|industr|fotov|eolian|logistic)|industrial|chilii|cimitir|capel[ăa] (mortuar|cimitir)|mortuar|restaurant|hotel|pensiun|motel|cazare|lidl|penny|market|magazin|cabinet|șantier|dent|auto\b|gazebo|foi[șs]or|spațiu verde|spatiu verde|loc de joac|teren|sal[ăa]\b|evenim|nun[țt]i|ballroom|copiilor? (loc)|dog|c[âa]ini|skate|fost[aă]? |bloc|tractor|agro|service|lounge|\bclub|event|birou|școal|scoal|gr[ăa]dini[țt]a|liceu|coleg|stadion|bran castle|peles|parcul de distrac|c[ăa]min|chalet|\blot\b|imobil',re.I)
GEN={'biserica','biserica-ortodoxa','biserica-catolica','biserica-romano-catolica','biserica-greco-catolica','parc','parcul','parcul-copiilor','parc-copii','parculet','lac','lacul','balta','monument','muzeu','muzeul','manastire','manastirea','cascada','pestera','capela','biserica-noua','biserica-veche','crestin-ortodoxa','biserica-crestin-ortodoxa','biserica-orthodoxa','cruce','bust','statuie','fantana','izvor','castel','conac','ruine','cetate','biserica-din-deal','monumentul'}
R=[('muzee',r'\bmuze(u|e)|casa memorial|cas[ăa] memorial|casa natal|punct muzeal|colec[țt]i[ae] (muz|etn|sătea)|teatru|\bgaleri(a|ile) de art'),
('cetati',r'castel|\bconac|\bpalat|\bcul[ăa]\b|cetate|cetă[țt]u|castr(u|ul|a)\b|castellum|\bruin|domeniul|villa rust|situl? arheo|sit arheo|davă|dava\b'),
('biserici',r'biseric|m[ăa]n[ăa]stir|\bschit|catedral|sinagog|moschee|geami|\btemplu'),
('natura',r'^parc|\bparcul|gr[ăa]din(a|ă) (publ|bot|zoo|central)|rezerva|cascad|pe[șs]ter|cheile|^lac|\blacul|b[ăa]ile |plaj|izvor|gheizer|stejar|fagul|gondol|telesc|p[âa]rti[ae]|[șs]trand|baraj|aqua ?park|faleza|pădurea|padurea|stâncă|stânca|vulcan|geologic'),
('monumente',r'monument|statui|bust|mausole|obelisc|\bturn|\bcrucea|cas[ăa] de cultur|cazino|\bpod(ul)?\b|f[âa]nt[âa]na |centrul istoric|troi[țt]|memorial|\bcinema|\bvila |piața |parcul memorial')]
LAB={'park':'Parc'}
# ce are deja orașul, cu poză: nu repetăm
ARE={s:[G['locuri'][i] for i in c['in']]+[G['locuri'][i] for i,k in c['near'] if k<15] for s,c in C.items()}
GEN2={'biserica','ortodoxa','de','lemn','din','sf','sfantul','sfanta','sfintii','si','muzeul','muzeu','castelul','manastirea','parcul','conacul','cetatea','casa','lui','la','a','al'}
def dubla(n,at,p):
    d=km(at,p['at']);w=lambda t:set(norm(t).split('-'))-GEN2
    a,b=w(n),w(p['n']);return d<.12 or bool(a) and a==b and (d<6 and not norm(n).startswith('biserica')) or d<1.5 and bool(a&b) and len(a&b)>=.5*min(len(a),len(b))
out={}
for s,c in C.items():
    L=[]
    for x in cand.get(s,[]):
        n=re.sub(r'\s+',' ',x['n']).strip(' ,.-');n=n.replace('ş','ș').replace('ţ','ț').replace('Ş','Ș').replace('Ţ','Ț');k=x['k'];t=x.get('tg',{});osm=x['src']!='place'
        art=osm and(t.get('tourism')=='artwork' or t.get('historic') in('memorial','monument'))
        view=t.get('tourism')=='viewpoint'
        if NU.search(n) or CULT.search(n) or len(n)<4 or len(n)>75:continue
        if not osm and (x['cf']<.55 or x['st'] in('permanently_closed','temporarily_closed')):continue
        if re.search(r'residential|commercial|industrial|school|transit|atm|cemetery|bridge/(?!)|power|camp_site',k) :continue
        cat=next((a for a,rx in R if re.search(rx,n,re.I)),None)
        if art and cat not in('cetati','muzee','biserici'):cat='monumente'
        if view:cat='natura'
        if x['src']=='building' and not k.startswith('religious') and cat=='natura' and not re.search('gondol|telesc',n,re.I):cat=None
        if k.startswith('park/') and cat in(None,'monumente') and re.match('(parc|gr[ăa]din|scuar)',n,re.I):cat='natura'
        if t.get('leisure')=='nature_reserve' or 'natural_monument' in k:cat=cat or 'natura'
        if x['src']=='infrastructure' and k.startswith(('bridge','water/drink','aerialway/drag','aerialway/gondola','aerialway/chair')) :cat=None
        if x['src']=='water' and not re.search('waterfall|lake|reservoir|spring',k) :cat=None
        if x['src']=='land' and re.search('ridge|valley|saddle|forest|grass|cliff',k):cat=None
        if x['src']=='land' and 'peak' in k:cat=None
        if not cat:continue
        if norm(n) in GEN and not(norm(n) in('muzeu','muzeul')):continue
        d=km(x['at'],c['at'])
        if d>14:continue
        if any(dubla(n,x['at'],p) for p in ARE[s]):continue
        sc={'muzee':5,'cetati':5,'monumente':2.5,'natura':2.6,'biserici':3}[cat]+(1 if osm else 0)+(1.5 if x.get('wd') or t.get('wikipedia') or t.get('heritage') else 0)+(1.2 if re.search('m[ăa]n[ăa]stir|lemn|sinagog|cascad|pe[șs]ter|rezerva',n,re.I) else 0)-d*.12
        L.append((sc,cat,n,x,d))
    L.sort(key=lambda z:-z[0]);keep=[];cnt=collections.Counter();cap={'muzee':6,'cetati':6,'biserici':6,'natura':6,'monumente':6}
    core=lambda n:re.sub(r'\b(biserica|ortodoxa|parcul|parc|sf|sfantul|sfanta|sfintii|sfintilor|muzeul|muzeu|manastirea|monumentul|de|din|lemn|lacul|lac|orasenesc|si|%s)\b'%norm(c['n']).replace('-','|'),'',norm(n).replace('-',' ')).replace(' ','')
    for z in L:
        dup=any(z[1]==y[1] and (norm(z[2])==norm(y[2]) and km(z[3]['at'],y[3]['at'])<3 or core(z[2])==core(y[2]) and km(z[3]['at'],y[3]['at'])<1.2 or km(z[3]['at'],y[3]['at'])<(.12 if z[1]!='monumente' else .015)) for y in keep)
        if dup or cnt[z[1]]>=cap[z[1]]:continue
        cnt[z[1]]+=1;keep.append(z)
    out[s]=[{'n':z[2],'c':z[1],'at':z[3]['at'],'src':z[3]['src'],'k':z[3]['k'],'tg':z[3].get('tg'),'wd':z[3].get('wd'),'web':z[3].get('web',''),'cf':z[3].get('cf'),'d':round(z[4],1)} for z in keep]
json.dump(out,open('.guide-cache/sel.json','w'),ensure_ascii=False)

# 3. curățare și nume
import json,re,collections,sys;sys.path.insert(0,'scripts')
from fetch_places import norm
S=json.load(open('.guide-cache/sel.json'));N={c['s']:c['n'] for c in json.load(open('ghid/ghid.json'))['orase']}
DROP0=(r"^sauter|pentecost|exodus|exodul|evanghelică rom|apostolica raul|bunul samar|biserica gloria|^urzici|leona|telefonie|turn apa|bifurca|^spre |^sub telesc|^[îi]n fa[țt]a|intersec|cu harpă0|atelier olărie|^lac bal|lac vegetatie|villas|a\.n\.l|cu scenă|stomatolog|^parc ias|cngc|de la colt|parcul bisericii|parcul de la gar|arena sportiv|parc osoiu|efosplatr|cetatea halmyris|achim|casute|sept rom|^romsilva|colibita|surpatele|curtisoara|bogdana|putna|cudalbi|crucea de sus|euclid|^viewpoint|dealul sânpetru|^panoram|la conac$|^monument (atelier|bodosi|pictur|showroom|székelykapu)|tabara nat|muzeul crucilor0|șaua fundu|izvorul-n|harta general|^troița|poienița|mălăiești|malaiești|cetatea regala|arsenie boca|^muzeul satului hateg|^muzeul \(|castra of|castrul roman~|bumbesti-jiu|lacul gales|vf\.|varful|^la zaplaz|laceul|^lac insul|^dig |nudiști|^centrul de (viz|cerc)|castanilor|pârâul rece|lac ciuperca|^sfântul gheorghe - |2,cioc|^băile tusnad|natural apuseni|^ștrand$|^fântâna de leac0|casa lacul|lacul pasarea|pestisor|^biserică ort|stavropol0|^acropola|^piatra albă$|^cariera|țeghea|^(parc )?gara$|")
DROP=re.compile(DROP0+r"cas[ăa] de cultur|^pia[țt]a|^vila |cinema|azs|apostolic[ăa] intern|închin|vertical|eben ez|tabor|rugul|obiecte|pangar|creștin[ăa] prel|flamand|funerar|midia|intrare|^vf|baraj priz|domus|terra vila|vila de|mogo[șs]oaia|bibabo|amfiteatru|jabenita|perlea|[șs]ugag|petru voda|nechit|bixad|mircea vod|nic[ăa]ieri|singdava|singidava|cugir~|piticilor|r[ăa]d[ăa]cinilor|copii|^parc (e14|anl|zona|vânători|pepinier|poli[țt]ie|azur|grand|place)|teleschi|^telegondola$|ruined|plecare|locomobil|replic|croazier|dochia men|klippele|grigdan|hyperion|^izvorul (tiganu|trestia)|la catedral|^biserica sf ni$|adelin|parcul hoșteze|lac pescuit|kis-bagoly|crucea zilei|mihai eminescu și ver|cascada co[șs]can|parc centralplopeni|^b[ăa]ile govora, |place m9|spitalului|primăriei|prim[ăa]rie$|pensionarilor|cu leagăne|gr[ăa]dini[țt]ei|complex de agrement|aventura ranca|libert[ăa][țt]ii$(?<!parcul libertății)|catolică motru0|bujanovics park|octogon|osana|^bustul lui sas|máté|hazav|orione|domeniul|ordoreanu|^biserica (bals|sf cuv)",re.I)
FIX=[(r'Împărații Constantin','Împărați Constantin'),(r'\bMan[aă]stirea\b','Mănăstirea'),(r'\bSf[aâ]nt','Sfânt'),(r'\bSfintii\b','Sfinții'),(r'\bImparati\b','Împărați'),(r'\bsi\b','și'),(r'\bTamaduirii\b','Tămăduirii'),(r'\bNasterea\b','Nașterea'),(r'\bOrtodoxa\b','Ortodoxă'),(r'\bCatolica\b','Catolică'),(r'\bReformata\b','Reformată'),(r'\bArta Religioasa\b','Artă Religioasă'),(r'\bArta Comparata\b','Artă Comparată'),(r'Singeorz-Bai|Sangeorz-Bai','Sângeorz-Băi'),(r'\bCampiei\b','Câmpiei'),(r'Spatiu si Lumina|Spatiu și Lumina','Spațiu și Lumină'),(r'\bTraditiei Romanesti\b','Tradiției Românești'),(r'\bAeronautica\b','Aeronautică'),(r'\bGaleria de Arta\b','Galeria de Artă'),(r'\bCimpeni\b','Câmpeni'),(r'\bStrand(ul)?\b',r'Ștrand\1'),(r'\bBaile\b','Băile'),(r'\bParcu\b','Parcul'),(r'Memoriala Nicolae Ceausescu','Memorială Nicolae Ceaușescu'),(r'\bNiculae Azuga','Nicolae Azuga'),(r'Cattolica','Catolică'),(r'Inaltarea','Înălțarea'),(r'\bTandarei\b','Țăndărei'),(r'\bCASCADA LUI DANILA\b','Cascada lui Dănilă'),(r'^cascada\b','Cascada'),(r'\bursului$','Ursului'),(r'\bvalea ungurului','Valea Ungurului'),(r'\bBaia de Aries','Baia de Arieș'),(r'Împaratului','Împăratului'),(r'Partia de schi Valcan.*','Pârtia de schi Vâlcan'),(r'Partia Luna Ses','Pârtia Luna Șes'),(r'\bCurative?i\b','Curaturi'),(r'Lac Trei','Lacul Trei'),(r'\s*\((Zsinag|Reform)[^)]*\)',''),(r' - Szent István király',''),(r'Izvorul Petőfi - Izvorul nr\.11','Izvorul Petőfi (nr. 11)'),(r'Izvorul Lázár - Izvorul nr\.6','Izvorul Lázár (nr. 6)'),(r'^Monument Paralela 45','Monumentul Paralela 45'),(r'\bFaurei\b','Făurei'),(r'\bDabuleni\b','Dăbuleni'),(r'\bInsuratei\b','Însurăței'),(r'\bOltenita\b','Oltenița'),(r'\bRosiuta\b','Roșiuța'),(r'\bBazos\b','Bazoș'),(r'\bPlostina\b','Ploștina'),(r'Székelyföld közepe kilátóhely','Belvedere „Mijlocul Ținutului Secuiesc”'),(r'^Bucharest','București'),(r', Pucioasa$| Pucioasa$(?<!Parcul Pucioasa)(?<!Lacul de acumulare Pucioasa)',''),(r',, ?','„'),(r'(^| )["“”\'] ?(?=[A-ZĂÂÎȘȚ])',r'\1„'),(r'(?<=[\w.])\s?["“\'](?=$|[ ,])','”'),(r', jud\..*$',''),(r'\bSf (?=[A-Z])','Sf. '),(r'^Izvor / Water spring$','')]
def fix(n):
    for a,b in FIX:n=re.sub(a,b,n)
    n=re.sub(r'\s+',' ',n).strip(' ,„' if n.count('„')>n.count('”')+1 else ' ,')
    if n.count('„')!=n.count('”'):n=n.replace('„',' „').replace('  ',' ') if '„' in n and '”' in n else re.sub('[„”]','',n)
    return n[:1].upper()+n[1:]
def lab(x):
    n=x['n'];t=x.get('tg') or {};q=lambda r:re.search(r,n,re.I)
    for r,l in [('^grot','Grotă'),('casa memorial|casă memorial','Casă memorială'),('muze','Muzeu'),('galeri','Galerie de artă'),('teatr','Teatru'),('castel(?!l)','Castel'),('conac','Conac'),('palat','Palat'),(r'\bcul[ăa]\b','Culă'),('castr|castellum','Vestigii romane'),('cetate','Cetate'),('ruin','Ruine'),('sinagog','Sinagogă'),('mănăstir','Mănăstire'),('schit','Schit'),('catedral','Catedrală'),('lemn','Biserică de lemn'),('fortificat','Biserică fortificată'),('biseric','Biserică'),('cascad','Cascadă'),('peșter|grot','Peșteră'),('chei','Chei'),('barajul','Baraj'),('lac(ul)?\\b','Lac'),('rezerva','Rezervație naturală'),('parcul național','Parc național'),('p[âa]rti','Pârtie de schi'),('gondol|telesc','Transport pe cablu'),('ștrand|aqua','Ștrand'),('băile','Băi'),('plaj','Plajă'),('^izvor','Izvor'),('stejar|fagul','Arbore ocrotit' if 0 else 'Copac bătrân'),('pădure','Pădure'),('^parc|grădin|parcul','Parc'),('belvedere|vedere','Punct de belvedere'),('turn','Turn de apă' if q('ap[ăa]') else 'Turn'),('fântân','Fântână'),('statui','Statuie'),('bust','Bust')]:
        if q(r):return l
    if t.get('tourism')=='viewpoint':return 'Punct de belvedere'
    return {'monumente':'Monument','natura':'Natură','cetati':'Monument istoric'}.get(x['c'],'')
FIX+=[('Hirtibaciului', 'Hârtibaciului'), ('Alesd', 'Aleșd'), ('Garii', 'Gării'), ('adjudu vechi', 'Adjudu Vechi'), ('Orasului', 'Orașului'), ('Pestera', 'Peștera'), ('Memoriala', 'Memorială'), ('Balasan', 'Bălăsan'), ('Prodromita', 'Prodromița'), ('Musulmana', 'musulmană'), ('Hategului', 'Hațegului'), ('Brancoveanu', 'Brâncoveanu'), ('Coborarea', 'Coborârea'), ('Cipau', 'Cipău'), ('Gradina Castelului', 'Grădina Castelului'), ('Stefan', 'Ștefan'), ('Grozavescu', 'Grozăvescu'), ('Plastica', 'Plastică'), ('Mihailesti', 'Mihăilești'), ('Graniceresc', 'Grăniceresc'), ('Nasau Dean', 'Năsăudean'), ('Nasaud', 'Năsăud'), ('Partia', 'Pârtia'), ('Graitoare', 'Grăitoare'), ('Onesti', 'Onești'), ('Morisena \\(castra\\)', 'Castrul roman Morisena'), ('Pentru0', 'Pentru'), ('Rezervatia Botanica', 'Rezervația botanică'), ('Dunarii', 'Dunării'), ('Turnu Magurele', 'Turnu Măgurele'), ('Sincai', 'Șincai'), ('Techirgiol', 'Techirghiol'), ('Nemteasca', 'Nemțească'), ('Cercetasului', 'Cercetașului'), ('Cazuti in al Doilea Razboi', 'Căzuți în al Doilea Război'), ('Fenesului', 'Feneșului'), ('Apostolica', 'Apostolică'), ('Neprihanita Zamislire', 'Neprihănita Zămislire'), ('Bucsoaia', 'Bucșoaia'), ('Ianculesti', 'Ianculești'), ('Noroiosi de la Filias', 'Noroioși de la Filiaș'), ('Fortificata', 'Fortificată'), ('Cisnadioara', 'Cisnădioara'), ('Cisnădiodara', 'Cisnădioara'), ('Ecumenica', 'Ecumenică'), ('la Fata\\b', 'la Față'), ('Sfintiilor', 'Sfinților'), ('Acoperamntul', 'Acoperământul'), ('Conacul Castanilor', 'Conacul Castanilor'), ('Muzeul Dunarii', 'Muzeul Dunării'), ('Sectia', 'Secția'), ('Mihaescu', 'Mihăescu'), ('Constantin Brancoveanu', 'Constantin Brâncoveanu'), ('Posta\\b', 'Poșta'), ('Maramures Prislop', ''), ('Poarta Alba', 'Poarta Albă'), ('Ortotoxă', 'Ortodoxă'), ('Sacuieni Bihor', 'Săcueni'), ('Ortodoxă Romana', 'Ortodoxă Română'), ('Harsova', 'Hârșova'), ('\\(Exurgență\\)', '(exurgență)'), ('Biserica sfantul nicolae', 'Biserica Sfântul Nicolae'), ("''Sf\\.Treime", 'Sf. Treime'), ('Sf\\.Treime', 'Sf. Treime'), ('SFÂNTA TREIME JIBOU', 'Sfânta Treime'), ('Cvartal0', 'Cvartal'), (' mellszobra', ''), (' festőművész.*', ''), ('^Castellumul$', 'Castrul roman'), ('^Castru(l)?( 4)?$', 'Castrul roman'), ('^Argedava$', 'Cetatea Argedava'), ('^\\(Turnul Sfatului\\)$', 'Turnul Sfatului'), ('ALEXANDRU IOAN CUZA', 'Alexandru Ioan Cuza'), ('^Telescaun$', 'Telescaunul'), ('^Monument Măicii', 'Monumentul Maicii'), ('Lingura de lemn uriașă', 'Lingura de lemn uriașă'), ('Arta Plastic', 'Artă Plastic'), ('Szent Anna Tó - Lacul Sfânta Ana', 'Lacul Sfânta Ana'), ('Bükkfej - Szép kilátás', 'Belvedere Bükkfej'), ("Doll's art Gallery", ''), ('  +', ' '), ('Tonitza[„”"]+', 'Tonitza'), ('„ „', '„'), ('^Băile Tusnad', 'Băile Tușnad'), ('^Belvedere$', 'Belvedere'), ('Sg de Padure', 'Sângeorgiu de Pădure'), ('Sf\\. M Mc', 'Sf. M. Mc.'), ('\\bCimp$', 'Câmp'), ('Tășnand', 'Tășnad'), ('Buzias', 'Buziaș'), ('Jager', 'Jäger'), ('Rezervația de Urși LiBEARty.*', 'Rezervația de urși Libearty'), ('^Arubbium|Cetatea Arubbium', 'Cetatea Arrubium'), (' Prodromița - Hârșova', ' Prodromița'), (' din Techirghiol Sf\\. Konrad Parzham', ' Sf. Konrad Parzham'), ('barbati', 'bărbați')]
MAN={'deta':('Ștrand Termal Deta',),'toplita':('Manastirea Sfantu Ilie Toplita',),'rovinari':('Catedrala ,,Sf. Împărați Constantin și Elena” Rovinari',),'turceni':('Biserica Stramba Jiu',),'pucioasa':('Muzeul Aviatic Pucioasa',),'navodari':('Manastirea Navodari (Acoperamantul Maicii Domnului)',),'bals':('Parc Monument',),'motru':('Biserica Ortodoxa Motru I Plostina',)}
for k,v in {'alesd': ['Schitul Poiana Florilor~'], 'ardud': ['Cetatea Orasului Ardud', 'Cetatea Ardud'], 'bumbesti-jiu': ['Castrul Roman', 'Castrul Roman Bumbesti-Jiu'], 'calarasi': ['Muzeul Dunarii de Jos - Sectia de Arheologie și Tezaur', 'Muzeul Dunarii de Jos - Sectia de Arheologie si Tezaur', 'Muzeul Municipal Călărași'], 'hunedoara': ['Castelul Huniazilor', 'Cetatea Sânpetru'], 'mihailesti': ['Argedava'], 'iernut': ['Lac Cipau'], 'mangalia': ['Ruinele Cetății Callatis'], 'techirghiol': ['Plaja Debarcader'], 'ocna-mures': ['Castelul Teleki'], 'oravita': ['Punct de belvedere'], 'orsova': ['Punct de belvedere'], 'zlatna': ['Cheile Caprei - Fenesului'], 'slanic': ['Izvor amenajat', 'Belvedere'], 'baraolt': ['Izvor apă minerală'], 'eforie': ['Parcul Teatrului de Vară'], 'babadag': ['Lacul Razim'], 'borsa': ['Cascada Cailor~'], 'nucet': ['Telescaun']}.items():MAN[k]=tuple(MAN.get(k,()))+tuple(v)
REN={'Mina (Muzeu) Aninoasa':'Mina-muzeu Aninoasa','Monument I.C.Brătianu':'Monument I. C. Brătianu','Biserica Sf. Ioan Botezatorul Govora Bai':'Biserica Sf. Ioan Botezătorul','Biserica Curaturi Govora':'Biserica Curături','Muzeul Bechet Dolj':'Muzeul Bechet','Teatrul de Vara':'Teatrul de Vară','Turnul de Apa':'Turnul de Apă','Cetatea Romano-Bizantina Sucidava':'Cetatea romano-bizantină Sucidava','Biserica ortodoxa Pecica II':'Biserica ortodoxă Pecica II','Muzeul de Istorie ale Țării Oașului':'Muzeul de Istorie al Țării Oașului','Biserica Greco-Catolică Dragomiresti':'Biserica Greco-Catolică Dragomirești','Biserica Ortodoxă Din Chisineu Cris':'Biserica Ortodoxă din Chișineu-Criș','Mănăstirea Cebza Cu Hramul Sfintei Cruci':'Mănăstirea Cebza','Cârja Conac':'Conacul Cârja','Biserica Ortodoxă Comlaus':'Biserica Ortodoxă Comlăuș','Rosiorii de Vede - Parcul Mare':'Parcul Mare','Parcul Filiasi':'Parcul Filiași','Muzeul De Aeronautică':'Muzeul de Aeronautică','Parc Orășănesc Titu':'Parcul Orășenesc Titu','Biserica Mama Din Țăndărei Mama Bisericilor':'','Ștrand Talmaciu':'Ștrand Tălmaciu','Biserica Fostul Schit din Vii':'Schitul din Vii','Ruine Biserica Unitariană':'Ruinele Bisericii Unitariene','Muzeul Constantin Lucaci Spațiu și Lumină':'Muzeul Constantin Lucaci „Spațiu și Lumină”','Biserica Sfântul Apostoli':'Biserica Sfinții Apostoli','Fântâna Căprioara':'Fântâna Căprioara','Sinagogă':'Sinagoga','Turn de apă':'Turnul de apă','Biserică „Buna Vestire”':'Biserica „Buna Vestire”','Biserică „Sfântul Ierarh Nicolae”':'Biserica „Sfântul Ierarh Nicolae”','Teatru de Vară':'Teatrul de Vară','Schitul Luna Seș':'Schitul Luna Șes','Vedere la fluviul Dunărea':'Belvedere la Dunăre','Biserica Romano-Catolică':'Biserica Romano-Catolică','Mănăstirea „Sfântul Ilie”, Toplița':'Mănăstirea „Sfântul Ilie”','Cetatea Geto Dacică':'Cetatea geto-dacică','Biserica Sfinții Arhangheli Mihail Și Gavril':'Biserica Sfinții Arhangheli Mihail și Gavril','Parcul Valea Ungurui':'Parcul Valea Ungurului'}
out={}
for s,L in S.items():
    osmb=sum(x['c']=='biserici' and x['src']!='place' for x in L);osmp=sum(bool(re.match('parc|gr[ăa]din',x['n'],re.I)) and x['src']!='place' for x in L);K=[];cnt=collections.Counter()
    for x in L:
        n=x['n']
        if DROP.search(n) or n in MAN.get(s,()) or 'Creștina' in n:continue
        if x['src']=='place' and x['c']=='biserici' and osmb>=3 and not re.search('m[ăa]n[ăa]st|schit|fortif',n,re.I):continue
        P=bool(re.match('parc',n,re.I))
        if x['src']=='place' and P and osmp:continue
        x['n']=fix(n);x['n']=REN.get(x['n'],x['n'])
        if not x['n'] or s=='voluntari' and x['c'] in('cetati','muzee') or s=='otopeni' and n=='Muzeul Satului' or s=='cugir' and x['src']=='place' and x['c']=='cetati' or s=='corabia' and n in('Amfiteatrul',):continue
        if x['c']=='monumente' and (x.get('tg') or {}).get('tourism')=='artwork' and not re.search('statui|bust|monument|obelisc|crucea',n,re.I):x['n']=('Statuia ' if 'Nepomuk' in n else 'Monument ')+x['n']
        g='parc' if P else x['c'];cnt[g]+=1
        if cnt[g]>{'parc':3,'biserici':5,'monumente':4}.get(g,6):continue
        if any(norm(x['n'])==norm(y['n']) for y in K) and x['d']-0<1e9 and any(norm(x['n'])==norm(y['n']) and abs(x['at'][0]-y['at'][0])+abs(x['at'][1]-y['at'][1])<.02 for y in K):continue
        x['t']=lab(x);K.append(x)
    out[s]=K
json.dump(out,open('.guide-cache/final.json','w'),ensure_ascii=False)

# 4. fișierul site-ului
A={}
# corecturi după citirea listei; „~” = doar intrarea din Overture Places
SCOATE={'alesd':['Schitul Poiana Florilor~'],'baile-tusnad':['Băile Tușnad Biserica Ortodoxă~'],'baraolt':['Izvor apă minerală','Monument Bodosi Dániel'],'borsa':['Cascada Cailor~'],
 'bumbesti-jiu':['Parcul National Defileul Jiului - Defileul Jiului National Park~','Parcul Național Defileul Jiului~','Parcul Natural Defileul Jiului~'],'cernavoda':['Castrul 4','Barajul Stăvilar Mobil km 4+337','Parc Trust Semafoare~'],
 'gataia':[],'hateg':['Mănăstirea Prislop Hateg Hunedoara~','Pădurea Slivuț~'],'husi':['Muzeul Municipal (temporar închis)'],'macin':['Parcul Monument'],'miercurea-nirajului':['Monument Székelykapu'],'onesti':['Monument Pictură murală Nadia Comăneci - „Primul 10”'],
 'oravita':['Mănăstirea Calugara~','Mănăstirea Călugăra'],'pantelimon':['Biserica „Sfântul Nicolae”'],'slanic':['Belvedere'],'targu-secuiesc':['Monument Figură culcată'],'viseu-de-sus':['Parcul Natural Muntii Maramuresului~'],'zlatna':['Izvor amenajat'],
 'targu-neamt':[],'mioveni':['Biserica Sfinții Apostoli Petru și Pavel'],'solca':['Baraj Solca'],'anina':['Peștera Buhui (exurgență)'],'cugir':['Parcul Micro 7'],'popesti-leordeni':['Parc Drumul Fermei']}
SCHIMBA={'Teatrul de Vara Neptun':'Teatrul de Vară Neptun','Biserica Sf Îngeri':'Biserica Sf. Îngeri','Castrul':'Castrul roman','Monument Măicii Domnului':'Monumentul Maicii Domnului','Biserica „ „Sfinții Voievozi” - Câța':'Biserica „Sfinții Voievozi” - Câța','Biserica Ortodoxă "pogorârea Duhului Sfânt Salonta II':'Biserica Ortodoxă Pogorârea Duhului Sfânt',
 'Biserica ortodoxa Sf. Ion':'Biserica ortodoxă Sf. Ion','Parcul Central Urlati':'Parcul Central','Biserica Sf.40 Mucenici':'Biserica Sf. 40 de Mucenici','Schit „Cioclovina De Sus”':'Schitul Cioclovina de Sus','Peștera din valea seacă':'Peștera din Valea Seacă','Lac de Acumulare Sadu':'Lacul de acumulare Sadu','Biserica Părăsită De pe lacul Cinciș':'Biserica părăsită de pe Lacul Cinciș',
 'Muzeul De Istorie Și Etnografie Brad':'Muzeul de Istorie și Etnografie Brad','Muzeul Lingurilor De Lemn „Ioan Țugui”':'Muzeul Lingurilor de Lemn „Ioan Țugui”','Peștera Din Piatra Rea':'Peștera din Piatra Rea','Biserica Rusu De Jos':'Biserica din Rusu de Jos','Plaja Briza Dunării Turnu Măgurele':'Plaja Briza Dunării','Biserica „Sfinții Apostoli Petru și Paul”':'Biserica „Sfinții Apostoli Petru și Pavel”',
 'Monument Mural Socialist-Realist':'Mural socialist-realist','Monument Petőfi Sándor és Szendrey Júlia':'Monument Petőfi Sándor și Szendrey Júlia','Pârtia Olimpica Borșa':'Pârtia Olimpică Borșa','Biserica Sfânta Cuvioasa Paraschiva':'Biserica Sfânta Cuvioasă Paraschiva','Catedrala Ortodoxă Sfânta Cuvioasa Paraschiva Moreni':'Catedrala Ortodoxă Sfânta Cuvioasă Paraschiva',
 'Mănăstirea Buna Vestire Bolintin Vale':'Mănăstirea Buna Vestire','Biserica Sfinții împărați Constantin și Elena':'Biserica Sfinții Împărați Constantin și Elena','Biserica Sfântul Ilie Din Roșiori De Vede':'Biserica Sfântul Ilie','Biserica Greco Catolică Simeria':'Biserica Greco-Catolică Simeria'}
for s in out:
    K=[]
    for x in out[s]:
        rau=SCOATE.get(s,[])
        if x['n'] in rau or x['src']=='place' and x['n']+'~' in rau:continue
        x['n']=SCHIMBA.get(x['n'],x['n'])
        if any(x['n']==y['n'] and x['src']==y['src']=='place' for y in K):continue
        K.append(x)
    out[s]=K
for s,L in out.items():
    ids=set();R=[]
    for x in L:
        i=k='p-'+norm(x['n']);m=2
        while i in ids:i=f'{k}-{m}';m+=1
        ids.add(i);w=re.sub(r'[?#].*','',x.get('web') or '').strip()
        if not w.startswith('http') or re.search(r'facebook|instagram|google|wikipedia|primaria|crestinortodox|orasulbocsa|agerpres|onlinearts|biserici\.org|viromet|tautiima|protopop|youtube|adobe|biocenter|urlati-ph|24fun|muzeeromania|blogspot|trei\.ro|valeauzului|mestecanis',w,re.I):w=''
        R.append({'q':i,'n':x['n'],'c':x['c'],'t':x['t'],'at':x['at'],'w':w,'o':x['src']!='place'})
    if R:A[s]=R
json.dump(A,open('ghid/alte.json','w'),ensure_ascii=False,indent=0,separators=(',',':'))
