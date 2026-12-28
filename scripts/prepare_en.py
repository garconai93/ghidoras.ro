#!/usr/bin/env python3
"""Textele în engleză ale ghidului → ghid/en.json.

Sursa: Wikidata + Wikipedia în engleză (/tmp/w/enall.json). Unde nu există articol în engleză: text scris de mână (MANUAL)
sau câteva fapte sigure scoase din textul românesc (an, secol, stil, statut). Nu folosim traducere automată.
"""
import json, re, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
E = json.load(open(sys.argv[1])); G = json.loads((R / "ghid" / "ghid.json").read_text()); L = G["locuri"]
own = {q: c for c in G["orase"] for q in c["in"]}

NAME = {"Q732261": "Blacksmiths' Bastion", "Q1316258": "Weavers' Bastion", "Q1125661": "Ropemakers' Bastion", "Q1239804": "Drapers' Bastion", "Q222415": "Graft Bastion", "Q12741353": "Johannes Honterus Statue",
        "Q25491867": "Great Synagogue of Bacău", "Q4272307": "Lutheran Church, Bistrița", "Q2713773": "House with the Padlock", "Q18545112": "Brukenthal Palace", "Q12741331": "Equestrian Statue of Michael the Brave", "Q20429567": "Former Royal Villa in Mamaia",
        "Q1728605": "Chapter House, Sibiu", "Q12723089": "Bust of Emperor Francis I", "Q1419867": "Fountain with Fish", "Q12728685": "Făget Forest, Cluj", "Q1302159": "Székely National Museum", "Q1461876": "Olosig Roman Catholic Church", "Q876011": "Franciscan Monastery, Șumuleu Ciuc",
        "Q12723523": "Deutsch House", "Q12726472": "Cetății Hill – Lempeș", "Q339439": "Reformed Church on Wolves' Street (Farkas Street)", "Q42522749": "Church of St Nicholas and the Nativity, Zlatna", "Q1175336": "Bear Lake (Lacul Ursu)", "Q439345": "Council House (Casa Sfatului)", "Q1749810": "Țara Crișurilor Museum", "Q12723860": "Aiud Citadel"}
MANUAL = dict(l.split("|", 1) for l in """Q2628659|Constantin Brâncuși's best-known sculpture, part of the monumental ensemble in Târgu Jiu together with the Gate of the Kiss and the Table of Silence.
Q3364425|A national park covering the Piatra Craiului massif, on the border between Argeș and Brașov counties.
Q1226249|Built in 1924 in Moorish style, on Castelului Street. Brașov also has a Neolog synagogue, built in 1899–1901.
Q604113|Jewish place of worship on Constituției Street, built in 1898–1899 in eclectic style.
Q3320345|The oldest monastic settlement in Wallachia, about 36 km from Târgu Jiu.
Q12740901|Jewish place of worship on Someșului Street, built in 1885. Listed historic monument.
Q439345|The former town hall in Council Square, the most important secular monument in Brașov.
Q3093473|Remains of a Roman fort at Poiana Bivolari, close to Călimănești.
Q2900798|Jewish place of worship in the centre of Rădăuți, built in 1883.
Q7186049|Neolog synagogue built in 1827–1834.
Q733678|A fortification built outside the walls of Brașov to keep attackers off the surrounding heights.
Q259480|The oldest church and the oldest building in Brașov, dating from the 13th century.
Q339439|One of the finest Gothic buildings in Transylvania, raised between 1486 and 1516 near the Tailors' Bastion.
Q876011|A group of historic monuments in Șumuleu Ciuc, within the city of Miercurea Ciuc.
Q18545112|A palace built in 1778–1788 by Baron Samuel von Brukenthal, governor of the Grand Principality of Transylvania.
Q1804862|Built in 1911–1913 to plans by local architect Lajos Szantay, mixing several styles, among them Neoclassical and Italian Renaissance.
Q1413417|Unveiled in 1890 in memory of the 13 Martyrs of Arad, the executed anti-Habsburg military commanders.
Q12242793|A 17th-century mosque in the centre of Babadag, listed as a historic monument.
Q18542207|The ethnography and folk art museum of Maramureș County, on Dealul Florilor Street.
Q12355172|Jewish place of worship on General Grigore Bălan Street, built in 1856.
Q660480|A Lutheran church and one of the oldest monuments in Brașov. It was originally Roman Catholic, dedicated to St Martin of Tours.
Q849049|A Roman Catholic church on Mureșenilor Street, built on the site of the former Dominican monastery.
Q1212213|A plague column made in 1744 by the Austrian sculptor Anton Schuchbauer.
Q1959460|A small mountain group in the Curvature Carpathians. Its highest peak reaches 1,294 m.
Q21852990|An Armenian Catholic church listed as a historic monument.
Q12731850|One of Romania's largest lakes, in the south of Moldavia, where the Prut meets the Danube.
Q13534354|The oldest building in Medgidia, built in 1859–1865 by the Ottoman government on the orders of Sultan Abdulmejid.
Q1749810|A museum of art and science in Oradea.
Q12351523|The Sion Neolog synagogue on Independenței Street, built in 1877–1878 in Neo-Moorish style.
Q18542342|An Orthodox monastery in Orșova, Mehedinți County.
Q1302159|Founded in 1875 to research and present the community and regional heritage of Székely Land.
Q12742702|A 16th-century tower that was part of Sibiu's fortifications, on Cetății Street.
Q12736100|Opened in 1981, it brings together traditional houses from the Maramureș region.
Q20432547|A historic church first used by all the Greek Catholics of Sighet.
Q1175336|A nationally protected natural area in eastern Transylvania, in Mureș County.
Q2443657|A stone sculpture by Constantin Brâncuși, part of the monumental ensemble in Târgu Jiu.
Q9031865|One of the three works by Constantin Brâncuși in the monumental ensemble of Târgu Jiu.
Q12723882|A 15th-century citadel in the centre of the city, covering 4.3 hectares, with seven bastions joined by walls.
Q12742035|Jewish place of worship on Mihai Eminescu Street, at the foot of Runc Hill, built in 1898–1902.
Q18548343|A Reformed church built in the 13th century.
Q12741331|A bronze statue by Oscar Han in front of the princely palace in Alba Carolina Citadel. It stands 8.46 m tall, including the base.
Q2693495|The "Red Church" is a Lutheran church with services in Hungarian. Its name comes from the finish of its exterior.
Q2713773|Built in 1815 by the Viennese merchant Iosif Winkler and renovated in 1851. The upper floor was added in 1930.
Q1937504|A Roman Catholic church built in 1902–1904 by the Arad architect Milan Tabacovici.
Q18548114|Unveiled in 1729 and moved to its present place in 1870. It was carved by an unknown Viennese artist.
Q18547579|Fortress ruins. The poet Sándor Petőfi married Júlia Szendrey in the castle chapel on 8 September 1847.
Q12722671|A Lutheran fortified church built in the 14th century, with its defensive enclosure.
Q25491867|Also known as the Grain Merchants' Synagogue.
Q18538483|A historic bathhouse in the spa town of Băile Herculane.
Q4272307|A landmark of the transition from Gothic to Renaissance architecture in Transylvania, in the centre of Bistrița.
Q18537979|A fortified church on the site of an early 15th-century Gothic church. The medieval defensive wall has been preserved.
Q222415|Also called the Gate Bastion because of its shape. Built between 1515 and 1521 and maintained by the saddlers' guild.
Q732261|Part of the south-western defensive wall of the Brașov citadel.
Q1316258|In the southern corner of the citadel, covering 1,616 m². Its walls are up to 4 m thick at the base.
Q1125661|The first bastion mentioned in documents, in 1416. It stood on the south-eastern side of the fortifications.
Q1239804|In the north-eastern corner of the citadel, built and defended by the goldsmiths' guild between 1450 and 1455.
Q849071|A Hungarian Lutheran church in the Blumăna district, on Iuliu Maniu Street. Listed historic monument.
Q997089|A watchtower and defensive tower from the second half of the 15th century, part of the Brașov fortifications.
Q12726472|A nationally protected natural area on the land of Sânpetru and Hărman.
Q12741353|A work by the Berlin sculptor Harro Magnussen, unveiled in 1898 in the courtyard of the Black Church.
Q26215729|Dedicated to St James and built in the 13th century, it is the oldest place of worship of the Roman Catholic Archdiocese of Bucharest.
Q3848061|The "Beit El" Neolog synagogue, built in 1893–1894.
Q263573|A historic building in Unirii Square, named after the family that bought it in the early 18th century.
Q1415004|One of the oldest buildings in Cluj-Napoca, dating from the 16th century. It houses the Ethnographic Museum of Transylvania.
Q1415019|Built in 1880 in Avram Iancu Square to plans by the architect Friedrich Mätz.
Q3361269|A historic building at 2 Horea Street.
Q3361270|Built in 1910 to plans by the architect Géza Kappeter, one of the city's notable Vienna Secession buildings.
Q1625607|A wooden church built in 1773 and moved in 1968 to the Romulus Vuia Ethnographic Park in Cluj.
Q3361267|A historic building typical of the city's Belle Époque architecture.
Q12728685|A nationally protected natural area within the municipality of Cluj-Napoca.
Q20429567|A historic royal villa in Mamaia, on the edge of Constanța.
Q20432058|A historic palace of culture in Drobeta-Turnu Severin.
Q18547921|First built of wood in 1795 and rebuilt in stone and brick in 1852, on Ana Ipătescu Street.
Q1162675|A historic church in the old village of Bicălatu, now part of Huedin.
Q18544078|A 13th-century church, originally Roman Catholic. Listed historic monument.
Q1119167|A castle by the architect Agostino da Serena that combines late Gothic and Renaissance elements.
Q12722683|A Lutheran fortified church built in the 14th century.
Q506468|A museum in Traian Park, Oradea.
Q11951083|Home to two theatres: Regina Maria and Szigligeti.
Q1461876|A Roman Catholic church dedicated to the Holy Spirit, at 1 Dunărea Street. Listed historic monument.
Q8532669|A row of 57 Baroque arcades forming a corridor of more than 250 metres that links 10 buildings.
Q12723523|Built between 1906 and 1910 to plans by Ferenc Sztarill. Its whole façade is decorated with floral folk motifs.
Q12353505|The Hevra Sas Orthodox synagogue on Mihai Viteazu Street, built in 1890 in eclectic style.
Q18538885|A compact ensemble of historic monuments, closer to a fortified church than to a town citadel.
Q12736109|Opened in 1972 as a tribute to Sibiu's long history of pharmacy.
Q1728605|A 14th-century building that first housed the chapter of the Sibiu provostry.
Q6675665|A Reformed church on Mitropoliei Street, close to the Orthodox Cathedral, built in 1786.
Q12723089|A lead monument to Emperor Francis I of Austria, placed in 1828 in a niche of the Sibiu citadel wall.
Q18544222|A bronze monument by the German sculptor Adolf von Donndorf to the Saxon historian, politician and Lutheran bishop Georg Daniel Teutsch.
Q18538722|A palace on the former Peleș estate. It began as a hunting lodge used by King Carol I and Queen Elisabeth.
Q12726110|A princely court built between the 14th and 17th centuries, in the centre of Suceava.
Q9187712|An Orthodox church dedicated to St George, built in the 14th century and rebuilt in the 17th century.
Q12721926|An Armenian church dating from 1521, at the foot of Armenească Street.
Q42894108|The largest church in Târgoviște, built in 1892–1895 on the site of the old Metropolitan seat of Wallachia.
Q1110987|A Greek Catholic church known locally as the Small Cathedral, built in 1926–1936 on the model of St Peter's Basilica in Rome.
Q993627|A Lutheran church in the old town, created by converting a Neoclassical town house.
Q1419867|A fountain in Victory Square. It is not a listed monument, but it has become one of the symbols of Timișoara.
Q12354033|Built in 1475–1504 on the site of an older, smaller church first documented in 1342.
Q18548741|Built in 1500–1504 on the site of an older church from 1311–1340.
Q18543764|A rare example of an old Romanian church built in Gothic style.
Q42522749|A historic church in Zlatna.""".splitlines())

STYLE = [("neogotic", "Gothic Revival"), ("gotic", "Gothic"), ("neomaur|maur", "Moorish"), ("neobaroc", "Baroque Revival"), ("baroc", "Baroque"), ("neoclasic", "Neoclassical"), ("neoromânesc", "Romanian Revival"), ("eclectic", "eclectic"), ("secession|art nouveau", "Art Nouveau"), ("renascentist", "Renaissance"), ("romanic", "Romanesque"), ("brâncovenesc", "Brâncovenesc")]
ROM = {r: i + 1 for i, r in enumerate("I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII XVIII XIX XX XXI".split())}
ord_ = lambda n: f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def facts(t, name):
    """Doar fapte pe care le găsim scrise clar; altfel nimic."""
    if not t: return ""
    o = []
    for s in re.split(r"(?<=[a-zăâîșț0-9”\"]{2}[.;]) ", t):
        s0 = s.lower()
        m = re.search(r"\b(construit|ridicat|edificat|zidit|înălțat|clădit)[ăe]?\b(.{0,45}?)\b(în|din|între|de prin|prin)\s+(anii|anul|perioada|intervalul)?\s*(\d{4})(?:\s*(?:-|–|—|și|si)\s*(\d{4}))?(?!\d)", s0)
        if m and not re.search(r"\b(loc|înlocu|vech|incend|distrus|dărâm|mutat|strămut|renov|restaur|refăc|turn|clopotni)", m[2] + s0[:m.start()][-40:]):
            a, b = m[5], m[6]; st = next((v for k, v in STYLE if re.search(r"\b(?:%s)" % k, s0[m.end():m.end() + 40]) and "stil" in s0[m.end():m.end() + 25]), None)
            if not b or int(b) > int(a): o.append(f"Built in {a}{'–' + b if b else ''}{f' in {st} style' if st else ''}."); break
        m = re.search(r"\b(construit|ridicat|edificat|zidit|dat(?:ează|ând|ată|at))[ăe]?\b.{0,25}?\b(?:în|din)\s+(?:a (doua|prima) jumătate a )?secolul(?:ui)?\s+(?:al\s+)?([IVX]+)(?:-?lea)?(?![\w–-]*[IVX])", s, re.I)
        if m and m[3] in ROM and not re.search(r"\b(loc|vech|incend|distrus|mutat|turn|clopotni)", s0[:m.start()][-40:]):
            o.append(f"Dates from the {ord_(ROM[m[3]])} century."); break
        m = re.match(r".{0,90}?\bdatează din (?:anul )?(\d{4})(?!\d)", s0)
        if m: o.append(f"Dates from {m[1]}."); break
        m = re.search(r"(înființat|inaugurat|deschis|fondat)[ăe]?\b.{0,25}?\bîn\s+(?:anul\s+)?(\d{4})(?!\d)", s0)
        if m and re.search(r"muze|parc|grădin|teatr|bibliotec|oper|filarmon|galeri", name, re.I): o.append(f"Opened in {m[2]}."); break
    if re.search(r"arie protejată de interes național|rezervați[ea]", t): o.append("Nationally protected natural area.")
    elif re.search(r"sit arheologic", t): o.append("Archaeological site.")
    elif re.search(r"monument(e|ul|ului|elor)? istoric|LMI", t): o.append("Listed historic monument.")
    return " ".join(o)


TYPE = [("bastion", "Bastion"), ("casa memorial|casă memorial", "Memorial house"), ("biserica de lemn|biserică de lemn", "Wooden church"), ("fortificat", "Fortified church"), ("romano-catolic", "Roman Catholic church"), ("greco-catolic", "Greek Catholic church"), ("reformat", "Reformed church"), ("evanghelic", "Lutheran church"), ("unitarian", "Unitarian church"), ("armean", "Armenian church"),
        ("sinagog|templul", "Synagogue"), ("geami|moschee", "Mosque"), ("catedral", "Cathedral"), ("mănăstir", "Monastery"), ("schit", "Hermitage"), ("biseric|capel|paraclis", "Church"), ("muze", "Museum"), ("teatr", "Theatre"), ("castr|roman ", "Roman site"), ("castel", "Castle"), ("conac", "Manor house"), (r"\bcul[ăa]", "Fortified house (culă)"), ("palat", "Palace"), ("cetat|cetăț|dav[ăa]", "Fortress"), ("statui|bust", "Statue"), ("mausole", "Mausoleum"), ("monument|cruce|obelisc", "Monument"),
        ("peșter", "Cave"), ("cascad", "Waterfall"), ("lac", "Lake"), ("parcul național", "National park"), ("parcul natural", "Nature park"), ("grădin", "Garden"), ("parc", "Park"), ("rezerva|pădure|făget|stejar", "Nature reserve"), ("vârf|munt|masiv|dealul", "Mountain area"), ("chei", "Gorge"), ("turn", "Tower"), ("pod(ul)?\\b", "Bridge"), ("piața", "Square"), ("primări", "Town hall"), ("gara", "Railway station"), ("vil[aă]", "Villa"), ("casa de cultur|casă de cultur", "Cultural centre"), ("cas[aă]", "Historic house"), ("băi", "Baths"), ("hotel|han", "Historic inn"), ("fântân", "Fountain")]
GEND = re.compile(r"(ilor|ului|elor|lui|ii|ei)$")
KIND = {"reformată": "Reformed", "evanghelică": "Lutheran", "romano-catolică": "Roman Catholic", "greco-catolică": "Greek Catholic", "ortodoxă": "Orthodox", "fortificată": "Fortified", "unitariană": "Unitarian"}


def ename(q, p):
    if q in NAME: return NAME[q]
    n, l = p["n"], (E["locuri"][q]["l"] or "").strip()
    ro = re.compile(r"\b(biserica|mănăstirea|manastirea|castelul|conacul|muzeul|casa|cetatea|palatul|din|parcul|lacul|statuia|turnul|bustul|ansamblul|sinagoga|peștera|piața|gara|vila|primăria|fostul|catedrala|templul|monumentul|grădina|cula|schitul|cu|și|pentru|lui)\b", re.I)
    if l and not ro.search(l) and not re.fullmatch(r"Q\d+", l):
        l = re.sub(r",? Romania$", "", l); l = re.sub(r"\bBrasov\b", "Brașov", l); return l[0].upper() + l[1:]
    m = re.fullmatch(r"Biserica de lemn din ([^,„”\"]+?)(, [^,]+)?", n)
    if m: return f"Wooden Church in {m[1]}{m[2] or ''}"
    m = re.fullmatch(r"Biserica (?:evanghelică )?([\w-]+) din ([^,„”\"]+)", n, re.I)
    if m and m[1].lower() in KIND: return f"{KIND[m[1].lower()]} Church in {m[2]}"
    for a, f in [("Mănăstirea", "{} Monastery"), ("Castelul", "{} Castle"), ("Conacul", "{} Manor"), ("Peștera", "{} Cave"), ("Cascada", "{} Waterfall"), ("Vârful", "{} Peak"), ("Parcul Național", "{} National Park"), ("Parcul Natural", "{} Nature Park"), ("Lacul", "Lake {}"), ("Cetatea", "{} Fortress"), ("Muntele", "Mount {}")]:
        m = re.fullmatch(a + r" ((?:[A-ZĂÂÎȘȚ][\w-]+ ?){1,3})", n)
        if m and not GEND.search(m[1].strip()) and not re.search(r"\b(Mare|Mic|Mică|Veche|Vechi|Roșu|Roșie|Neagră|Negru|Alb|Albă|Domneasc|Sfânt|Sf|Verde|Albastru)", m[1]): return f.format(m[1].strip())
    m = re.fullmatch(r"Sinagoga din ([^,„]+)", n)
    return f"Synagogue in {m[1]}" if m else n


O = {"orase": E["orase"], "locuri": {}}; cnt = dict(name=0, en=0, man=0, fact=0, none=0)
for o in O["orase"].values(): o["t"] = o["t"].replace("Near Săveni, at, there", "Near Săveni there")
for q, p in L.items():
    x = E["locuri"][q]; n = ename(q, p); d = x["d"]
    n = re.sub(r"\b(church|castle|monastery|house|memorial|synagogue|fortified|museum|mansion|manor|palace|tower|bridge|statue|monument|square|street|cathedral|chapel|fortress|citadel|mosque|cave|lake|park|garden|theatre|hall|belfry|reserve|center|national|building|hermitage|ruins|wooden)\b", lambda m: m[1].capitalize(), n) if n != p["n"] else n
    typ = "Historic house" if re.match(r"Cas[aă] (?!memorial|de cult|sfat)", p["n"], re.I) else next((v for k, v in TYPE if re.search(k, p["n"], re.I)), "")
    gen = not d or re.search(r"^(heritage site|church building|building|protected area|museum|house|monument|wikimedia|human settlement|architectural|archaeological site)\b.*(Romania|România)?$|cultural property", d, re.I) or len(d) > 90
    tip = typ if gen and typ else (re.sub(r",? (in |from )?Romania$", "", d) if d else typ); tip = tip[:1].upper() + tip[1:]
    if x["t"]: t = x["t"].replace(" ()", "").replace("perceived as a capital cultural of.", "seen as the cultural capital.").replace("can be also seen","can also be seen"); cnt["en"] += 1
    elif q in MANUAL: t = MANUAL[q]; cnt["man"] += 1
    else: t = facts(p["t"], p["n"]); cnt["fact" if t else "none"] += 1
    t = re.sub(r"^((?:The )?[^,.]{3,70}), (stands|is|was|lies) ", r"\1 \2 ", t)  # virgulă rămasă după o paranteză scoasă
    tip = re.sub(r"\s*\([\d.]+\)$", "", tip); tip = re.sub(r",? in Romania$", "", tip)
    cnt["name"] += n != p["n"]
    O["locuri"][q] = {k: v for k, v in dict(n=n if n != p["n"] else "", d=tip, t=t, wp=x["wp"] if x["t"] else "").items() if v}
(R / "ghid" / "en.json").write_text(json.dumps(O, ensure_ascii=False, separators=(",", ":")))
print(cnt)
if "-v" in sys.argv:
    import random; random.seed(4); K = [q for q in L if not E["locuri"][q]["t"] and q not in MANUAL]
    for q in random.sample(K, 60): print(L[q]["n"], "=>", O["locuri"][q].get("n", "="), "|", O["locuri"][q].get("d"), "|", O["locuri"][q].get("t"), "<<", L[q]["t"][:170])
