#!/usr/bin/env python3
"""Construiește ghid/ghid.json: orașele României, obiective reale și poze cu licență liberă.

Surse: Wikidata (CC0), Wikipedia RO (texte, CC BY-SA 4.0), Wikimedia Commons (poze,
fiecare cu licența și autorul ei). Rulează manual, când vrei date mai noi:
    python scripts/fetch_guide.py
Răspunsurile sunt păstrate în .guide-cache/ ca să poată fi reluat după o întrerupere.
"""
import hashlib, html, json, math, re, time, unicodedata, urllib.error, urllib.parse, urllib.request
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".guide-cache"; CACHE.mkdir(exist_ok=True)
UA = "GhidOras/1.0 (https://ghidoras.ro)"
MAX_IN, MAX_IN_BIG, MAX_NEAR, NEAR_KM, PER_ORAS = 24, 48, 9, 35, 5  # build_guide.py păstrează apoi cel mult 2 pe oraș


def get(url, data=None, tries=200):
    key = CACHE / (hashlib.sha1((url + str(data)).encode()).hexdigest() + ".json")
    if key.exists():
        return json.loads(key.read_text())
    body = urllib.parse.urlencode(data).encode() if data else None
    for n in range(tries):
        try:
            req = urllib.request.Request(url, data=body, headers={"User-Agent": UA, "Accept": "application/json"})
            out = json.load(urllib.request.urlopen(req, timeout=120))
            if "error" in out:
                raise OSError(out["error"])
            key.write_text(json.dumps(out)); time.sleep(1)
            return out
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get("retry-after") or 0)
            time.sleep(max(wait + 1, 3))
        except OSError:
            time.sleep(min(5 + n * 3, 40))
    raise SystemExit("Nu pot citi " + url)


def sparql(q):
    d = get("https://query.wikidata.org/sparql", {"query": q, "format": "json"})
    return [{k: v["value"].replace("http://www.wikidata.org/entity/", "") for k, v in b.items()}
            for b in d["results"]["bindings"]]


def point(s):
    lon, lat = re.findall(r"-?\d+\.?\d*", s)[:2]
    return float(lat), float(lon)


def km(a, b):
    p = math.pi / 180
    h = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 12742 * math.asin(math.sqrt(h))


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def fname(u):
    return urllib.parse.unquote(u.split("Special:FilePath/")[-1]).replace("_", " ")


SETTLE = re.compile(r"^(sat|comună|oraș|municip|localitate|reședință|așezare|cartier|județ|sector|regiune|stațiune|oraș .*|destinație|frontier|zonă de)", re.I)
BAN = re.compile(r"gară|stație|metrou|tramvai|stadion|arenă|școal|liceu|gimnaziu|universit|facultate|spital|închisoare|militar|aerodrom|aeroport|bază aer|termocentral|centrală|fabric|bătăli|râu$|pârâu|natura 2000|ramsar|editor|companie|organiza|afacere|limbă|sală poliv|mină|canal|port|poștal|cercetare|șosea|tunel|penitenciar|cazarmă|cimitir|mormânt|partid|festival|ediți|eveniment|club|trupă|post de|televiz|radio|concentrare|lagăr|masacr|accident|dezastru|casă parohială|avenue|centru comercial|lanț|instituț", re.I)
CATS = [
    ("muzee", re.compile(r"muze|museum|teatru|operă|filarmon|casă memorial|galerie|casă natal|casă de cultură|bibliotec|cinematograf|planetari|gallery|theat", re.I)),
    ("cetati", re.compile(r"cetate|castel|château|conac|palat|culă|castru|citadel|bastion|ruin|arheolog|davă|antic|roman|amfiteatr|fort|curte domn|castle|palace|manor|mansion", re.I)),
    ("biserici", re.compile(r"biseric|mănăstir|catedral|sinagog|moschee|templu|capel|schit|religio|church|cathedral|abbey|monast|synagog|clopotni", re.I)),
    ("natura", re.compile(r"parc|grădin|rezerva|lac|munte|munți|masiv|peșter|cascad|vârf|canion|arie protej|trecătoare|baraj|pădur|plaj|deal|platou|insul|arbore|chei|defileu|vulcan|geolog|monument al naturii|zoo|izvor|saline|salin", re.I)),
    ("monumente", re.compile(r"monument|statui|sculptur|piață|pod|casă|clădir|fântân|primări|cazino|turn|centru istoric|strad|far|obelisc|bust|mausole|memorial|rathaus|esplanad|bulevard|vil[ăa]|ansamblu|hotel|han|istoric|cruce|bain|băi|justiție|building|house|tower|square", re.I)),
]


# Obiective pe care tipul din Wikidata le-ar exclude greșit
FORCE = {**dict.fromkeys("Q1855800 Q3623938 Q797624 Q184429 Q207376 Q2349738 Q3123382".split(), "natura"),
         **dict.fromkeys("Q755457 Q638278 Q542499 Q718353 Q2642991 Q2933758 Q592204 Q714902 Q965491 Q849786 Q18549424".split(), "monumente"),
         **dict.fromkeys("Q1514860 Q3845208 Q669890 Q2914909 Q845865".split(), "biserici"),
         **dict.fromkeys("Q28649190 Q3488935".split(), "muzee")}


def main():
    CI = "VALUES ?t {wd:Q640364 wd:Q16858213} ?c wdt:P31 ?t; wdt:P17 wd:Q218."
    rows = sparql(f'''SELECT ?c ?t ?l ?coord ?pop ?img ?site ?countyL ?wp ?elev WHERE {{ {CI}
      OPTIONAL{{?c rdfs:label ?l FILTER(LANG(?l)="ro")}} OPTIONAL{{?c wdt:P625 ?coord}} OPTIONAL{{?c wdt:P1082 ?pop}}
      OPTIONAL{{?c wdt:P18 ?img}} OPTIONAL{{?c wdt:P856 ?site}} OPTIONAL{{?c wdt:P2044 ?elev}}
      OPTIONAL{{?c wdt:P131 ?county. ?county wdt:P31 wd:Q1776764; rdfs:label ?countyL FILTER(LANG(?countyL)="ro")}}
      OPTIONAL{{?wp schema:about ?c; schema:isPartOf <https://ro.wikipedia.org/>}} }}''')
    cities = {}
    for r in rows:
        c = cities.setdefault(r["c"], {"q": r["c"], "name": r.get("l", ""), "imgs": []})
        c["kind"] = "municipiu" if r["t"] == "Q640364" else "oraș"
        c["at"] = point(r["coord"]); c["county"] = re.sub(r"^Județul ", "", r.get("countyL", "București"), flags=re.I)
        if r.get("pop"): c["pop"] = max(c.get("pop", 0), int(float(r["pop"])))
        if r.get("site"): c["site"] = r["site"]
        if r.get("elev"): c["elev"] = round(float(r["elev"]))
        if r.get("wp"): c["wp"] = urllib.parse.unquote(r["wp"].split("/wiki/")[1]).replace("_", " ")
        if r.get("img") and fname(r["img"]) not in c["imgs"]: c["imgs"].append(fname(r["img"]))
    pops = {}
    for r in sparql(f"SELECT ?c ?p ?d WHERE {{ {CI} ?c p:P1082 ?s. ?s ps:P1082 ?p; pq:P585 ?d }}"):
        pops[r["c"]] = max(pops.get(r["c"], ("", 0)), (r["d"][:4], int(float(r["p"]))))
    for q, (y, n) in pops.items(): cities[q]["pop"], cities[q]["popy"] = n, y
    print(len(cities), "orașe", flush=True)

    owner = {q: q for q in cities}
    for r in sparql(f"SELECT ?c ?s WHERE {{ {CI} ?s wdt:P131 ?c. ?s wdt:P31/wdt:P279* wd:Q486972 }}"):
        if r["s"] not in cities: owner.setdefault(r["s"], r["c"])
    for r in sparql("SELECT ?s WHERE { ?s wdt:P31 wd:Q15921300 }"): owner[r["s"]] = "Q19660"
    communes = {r["s"] for r in sparql("SELECT ?s WHERE { ?s wdt:P31 wd:Q659103; wdt:P17 wd:Q218 }")}
    villages = {r["s"] for r in sparql("SELECT ?s WHERE { ?s wdt:P31 wd:Q532; wdt:P17 wd:Q218 }")}

    base = "?i wdt:P17 wd:Q218; wdt:P625 []; wdt:P18 []."
    pois = {}
    for r in sparql('SELECT ?i ?coord ?im ?sl WHERE { ?i wdt:P17 wd:Q218; wdt:P625 ?coord; wdt:P18 ?im; wikibase:sitelinks ?sl }'):
        p = pois.setdefault(r["i"], {"q": r["i"], "at": point(r["coord"]), "imgs": [], "n": int(r["sl"]), "adm": set(), "types": set()})
        if fname(r["im"]) not in p["imgs"]: p["imgs"].append(fname(r["im"]))
    for r in sparql(f"SELECT ?i ?a WHERE {{ {base} ?i wdt:P131 ?a }}"):
        if r["i"] in pois: pois[r["i"]]["adm"].add(r["a"])
    for r in sparql(f'SELECT ?i ?t ?l WHERE {{ {base} ?i wdt:P31 ?t. ?t rdfs:label ?l FILTER(LANG(?l) IN ("ro","en")) }}'):
        if r["i"] in pois: pois[r["i"]]["types"].add((r["t"], r["l"]))
    closed = {r["i"] for r in sparql(f"SELECT DISTINCT ?i WHERE {{ {base} {{?i wdt:P576 []}} UNION {{?i wdt:P5816 wd:Q56556915}} }}")}

    good = {}
    for q, p in pois.items():
        t = [l for _, l in p["types"]]
        if q in FORCE: p["cat"] = FORCE[q]; good[q] = p; continue
        if not t or q in cities or (q in closed and p["n"] < 9) or any(SETTLE.match(x) for x in t): continue
        ok = [x for x in t if not BAN.search(x)]
        cat = next((c for c, rx in CATS if any(rx.search(x) for x in ok)), None)
        cat = FORCE.get(q, cat)
        if cat: p["cat"] = cat; good[q] = p
    print(len(good), "obiective cu poză", flush=True)

    # în oraș: după unitatea administrativă; dacă lipsește, după distanță
    inside, near = defaultdict(list), defaultdict(list)
    for p in good.values():
        own = next((owner[a] for a in p["adm"] if a in owner), None)
        ds = sorted((km(p["at"], c["at"]), q) for q, c in cities.items())
        if not own and not (p["adm"] & (communes | villages)):
            d, q = ds[0]
            if d < (9 if cities[q].get("pop", 0) > 150000 else 3): own = q
        if own and km(p["at"], cities[own]["at"]) > 40: own = None
        if own: inside[own].append(p)
        for d, q in ds:
            if d > 50: break
            if q == own: continue
            p["own"] = own
            if d <= NEAR_KM or not own: near[q].append((p["n"] / (1 + d / 12), d, p))
    # un oraș mare din vecinătate nu trebuie să ocupe toată lista: cel mult PER_ORAS locuri din fiecare
    for q in near:
        cnt, keep = defaultdict(int), []
        for x in sorted(near[q], key=lambda x: -x[0]):
            o = x[2].get("own")
            if o:
                cnt[o] += 1
                if cnt[o] > PER_ORAS: continue
            keep.append(x)
        near[q] = keep
    for q, c in cities.items():
        if len(near[q]) < 4:  # zone cu puține obiective: căutăm mai departe
            have = {p["q"] for _, _, p in near[q]} | {p["q"] for p in inside[q]}
            more = sorted(((km(p["at"], c["at"]), p["q"]) for p in good.values() if p["q"] not in have))[:5]
            near[q] += [(good[i]["n"] / (1 + d / 12), d, good[i]) for d, i in more]
    chosen = {}
    for q, c in cities.items():
        cap = MAX_IN_BIG if c.get("pop", 0) > 200000 else MAX_IN
        c["in"] = [p["q"] for p in sorted(inside[q], key=lambda p: -p["n"])[:cap]]
        c["near"] = [(p["q"], round(d)) for _, d, p in sorted(near[q], key=lambda x: -x[0])[:MAX_NEAR + 14]]
        for i in c["in"] + [x for x, _ in c["near"]]: chosen[i] = good[i]
    print(len(chosen), "obiective alese", flush=True)

    ids = sorted(chosen)
    for k in range(0, len(ids), 250):
        v = " ".join("wd:" + i for i in ids[k:k+250])
        for r in sparql(f'''SELECT ?i ?l ?le ?d ?wp ?site ?y WHERE {{ VALUES ?i {{ {v} }}
          OPTIONAL{{?i rdfs:label ?l FILTER(LANG(?l)="ro")}} OPTIONAL{{?i rdfs:label ?le FILTER(LANG(?le)="en")}}
          OPTIONAL{{?i schema:description ?d FILTER(LANG(?d)="ro")}} OPTIONAL{{?i wdt:P856 ?site}} OPTIONAL{{?i wdt:P571 ?y}}
          OPTIONAL{{?wp schema:about ?i; schema:isPartOf <https://ro.wikipedia.org/>}} }}'''):
            p = chosen[r["i"]]
            p["name"] = r.get("l") or r.get("le") or ""
            if r.get("d"): p["desc"] = r["d"]
            if r.get("site"): p["site"] = r["site"]
            if r.get("wp"): p["wp"] = urllib.parse.unquote(r["wp"].split("/wiki/")[1]).replace("_", " ")

    # poze: autor, licență, dimensiuni
    files = sorted({f for x in list(cities.values()) + list(chosen.values()) for f in x["imgs"][:2]})
    old = CACHE / "all.json"
    photo = json.loads(old.read_text())["photo"] if old.exists() else {}
    files = [f for f in files if f not in photo]
    print(len(files), "poze", flush=True)
    for k in range(0, len(files), 50):
        d = get("https://commons.wikimedia.org/w/api.php", {"action": "query", "format": "json", "formatversion": 2, "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 960, "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|Categories|DateTimeOriginal",
            "titles": "|".join("File:" + f for f in files[k:k+50])})["query"]
        back = {m["to"]: m["from"] for m in d.get("normalized", [])}
        for pg in d["pages"]:
            if not pg.get("imageinfo"): continue
            i = pg["imageinfo"][0]; m = {a: b["value"] for a, b in i.get("extmetadata", {}).items()}
            photo[back.get(pg["title"], pg["title"])[5:]] = photo[pg["title"][5:]] = {
                "w": i["width"], "h": i["height"], "mime": i["mime"], "thumb": i.get("thumburl"), "url": i["url"], "page": i["descriptionurl"],
                "by": html.unescape(re.sub(r"<[^>]+>", "", m.get("Artist", ""))).strip(), "lic": m.get("LicenseShortName", ""),
                "licurl": m.get("LicenseUrl", ""), "cats": m.get("Categories", ""), "date": m.get("DateTimeOriginal", "")}
        if k % 500 == 0: print(" poze", k, flush=True)

    # texte introductive
    titles = sorted({x["wp"] for x in list(cities.values()) + list(chosen.values()) if x.get("wp")})
    intro = json.loads(old.read_text())["intro"] if old.exists() else {}
    titles = [t for t in titles if t not in intro]
    print(len(titles), "articole Wikipedia", flush=True)
    # Export oficial (mult mai rapid decât API-ul): linii [titlu, introducere, redirecționări] din
    # dumps.wikimedia.org/other/cirrus_search_index/<data>/index_name=rowiki_content/
    want = set(titles)
    for f in CACHE.glob("open*.jsonl"):
        for line in f.open():
            t, text, red = json.loads(line)
            for x in [t] + red:
                if x in want and text: intro[x] = text
    titles = [t for t in titles if t not in intro]
    print(len(intro), "texte din export", flush=True)
    for k in range(0, len(titles), 20):
        d = get("https://ro.wikipedia.org/w/api.php", {"action": "query", "format": "json", "formatversion": 2, "prop": "extracts",
            "exintro": 1, "explaintext": 1, "exlimit": 20, "redirects": 1, "titles": "|".join(titles[k:k+20])})["query"]
        back = {}
        for m in d.get("normalized", []) + d.get("redirects", []): back[m["to"]] = back.get(m["from"], m["from"])
        for pg in d["pages"]:
            if pg.get("extract"): intro[back.get(pg["title"], pg["title"])] = intro[pg["title"]] = pg["extract"]
        if k % 400 == 0: print(" text", k, flush=True)

    (CACHE / "all.json").write_text(json.dumps({"cities": list(cities.values()), "pois": {q: {**p, "adm": [], "types": [l for _, l in p["types"]]} for q, p in chosen.items()},
                                                "intro": intro, "photo": photo}, ensure_ascii=False))
    print("gata", flush=True)


if __name__ == "__main__":
    main()
