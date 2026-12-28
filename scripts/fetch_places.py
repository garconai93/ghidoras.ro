#!/usr/bin/env python3
"""Restaurante, cafenele, baruri și cazări pentru fiecare oraș, din Overture Maps (set deschis).

    pip install pyarrow shapely && python scripts/fetch_places.py
Scrie ghid/localuri.json. Un local intră doar dacă e în limita administrativă a orașului, nu e marcat
închis și are un scor de încredere bun. Sursa nu are note sau recenzii, deci ordinea NU e un clasament.
"""
import collections, json, math, re, sys, unicodedata, urllib.parse, urllib.request
from pathlib import Path

import pyarrow.compute as pc, pyarrow.dataset as ds, pyarrow.fs as fs, pyarrow.parquet as pq
import shapely
from shapely import STRtree

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".guide-cache"; CACHE.mkdir(exist_ok=True)
B = "overturemaps-us-west-2"
CAP = {"manca": 30, "cafea": 20, "seara": 20, "cazare": 30}

TIP = {  # tip din Overture -> (secțiune, etichetă)
    "restaurant": "manca|Restaurant", "pizza_restaurant": "manca|Pizzerie", "italian_restaurant": "manca|Restaurant italian", "romanian_restaurant": "manca|Restaurant românesc",
    "bar_and_grill_restaurant": "manca|Bar și grill", "burger_restaurant": "manca|Burgeri", "barbecue_restaurant": "manca|Grătar", "seafood_restaurant": "manca|Pește și fructe de mare",
    "turkish_restaurant": "manca|Restaurant turcesc", "breakfast_and_brunch_restaurant": "manca|Mic dejun și brunch", "chinese_restaurant": "manca|Restaurant chinezesc", "greek_restaurant": "manca|Restaurant grecesc",
    "gastropub": "manca|Gastropub", "eastern_european_restaurant": "manca|Restaurant est-european", "steakhouse": "manca|Steakhouse", "sushi_restaurant": "manca|Sushi", "doner_kebab_restaurant": "manca|Kebab",
    "middle_eastern_restaurant": "manca|Restaurant oriental", "comfort_food_restaurant": "manca|Restaurant", "buffet_restaurant": "manca|Bufet", "american_restaurant": "manca|Restaurant american",
    "japanese_restaurant": "manca|Restaurant japonez", "european_restaurant": "manca|Restaurant european", "lebanese_restaurant": "manca|Restaurant libanez", "asian_restaurant": "manca|Restaurant asiatic",
    "mediterranean_restaurant": "manca|Restaurant mediteranean", "chicken_restaurant": "manca|Specialități de pui", "vegetarian_restaurant": "manca|Restaurant vegetarian", "vegan_restaurant": "manca|Restaurant vegan",
    "mexican_restaurant": "manca|Restaurant mexican", "french_restaurant": "manca|Restaurant francez", "indian_restaurant": "manca|Restaurant indian", "thai_restaurant": "manca|Restaurant thailandez",
    "hungarian_restaurant": "manca|Restaurant unguresc", "soup_restaurant": "manca|Ciorbe și supe", "pancake_house": "manca|Clătite", "tapas_bar": "manca|Tapas", "fast_food_restaurant": "manca|Fast-food", "diner": "manca|Bistro", "bistro": "manca|Bistro",
    "coffee_shop": "cafea|Cafenea", "cafe": "cafea|Cafenea", "tea_room": "cafea|Ceainărie", "coffee_roastery": "cafea|Prăjitorie de cafea", "dessert_shop": "cafea|Cofetărie", "ice_cream_shop": "cafea|Înghețată", "gelato_shop": "cafea|Gelaterie", "patisserie_cake_shop": "cafea|Cofetărie",
    "bar": "seara|Bar", "pub": "seara|Pub", "lounge": "seara|Lounge", "cocktail_bar": "seara|Cocktail bar", "wine_bar": "seara|Wine bar", "beer_garden": "seara|Grădină de bere", "beer_bar": "seara|Berărie", "brewery": "seara|Berărie",
    "sports_bar": "seara|Sports bar", "irish_pub": "seara|Pub irlandez", "dance_club": "seara|Club", "karaoke_venue": "seara|Karaoke", "jazz_and_blues_venue": "seara|Club de jazz",
    "hotel": "cazare|Cazare", "bed_and_breakfast": "cazare|Pensiune", "lodge": "cazare|Cazare", "lodging": "cazare|Cazare", "hostel": "cazare|Hostel", "resort": "cazare|Resort", "motel": "cazare|Motel", "cabin": "cazare|Cabană",
    "campground": "cazare|Camping", "holiday_rental_home": "cazare|Casă de vacanță", "service_apartment": "cazare|Apartament", "inn": "cazare|Han", "cottage": "cazare|Căsuță"}
PRIVAT = {"holiday_rental_home", "service_apartment", "cottage"}  # pot fi persoane fizice: fără telefon în ghid
NU = re.compile(r"strip|erotic|gentlem|masaj|massage|videochat|escort|swing|adult|sex|catering|cantin|eveniment|events?\b|organiz|nun[țt]i|\bdj\b|foto|photo|[șs]coal|school|academ|gr[ăa]dini[țt]a|dans\b|dance (stud|sch|cen)|studio de|balet|fitness|\bgym|sport ?club|clubul? sportiv|\bc\.?s\.?\b|karate|fotbal|f\.?c\.? |asocia|funda[țt]i|\bs\.?r\.?l\.?|\bsrl\b|vending|consult|imobil|de v[âa]nzare|vanzare|[îi]nchiri|inchiri|rent a|car wash|sp[ăa]l[ăa]tor|service auto|casino|pariuri|cramă de|angaj|livrare la|firma|distribu|echipament|mobil[ăa]|echip[ăa]m|sal[ăa] de|loc de joac|playground|fost|closed|[îi]nchis\b|permanent|test\b|primări|spital|clinic|farmac|cabinet|penthouse|garsonier|regim hotelier|ballroom|pesticid|[îi]ngr[ăa][șs][ăa]m|ferm[ăa]\b|microferm|porci\b|tool\b|gaming|depozit|\d{9}", re.I)


# doar la localuri: magazine și servicii încadrate greșit
NU2 = re.compile(r"\bauto\b|dealer|\bgsm\b|\bgames?\b|\bbet\b|vegas|\bslots?\b|pacanele|bingo|travel|\bsales\b|hervis|fun ?park|real estate|magazin|supermarket|benzin|petrom|\bomv\b|rompetrol|\bmol\b|lukoil|socar|biseric|aqua ?park|barber|coafor|beauty|tattoo|bijuter|flor[ăa]rie|construc|transport|\btaxi\b|curier|avocat|notar|dentar|veterinar|pet ?shop|\bvape|tutun|\bjobs?\b", re.I)


def norm(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()).strip("-")


def km(a, b):
    p = math.pi / 180
    h = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 12742 * math.asin(math.sqrt(h))


def load():
    a, b = CACHE / "overture.parquet", CACHE / "div.parquet"
    if not (a.exists() and b.exists()):
        page = urllib.request.urlopen(f"https://{B}.s3.amazonaws.com/?prefix=release/&delimiter=/").read().decode()
        rel = sorted(re.findall(r"<Prefix>release/([^/<]+)/", page))[-1]
        s3 = fs.S3FileSystem(anonymous=True, region="us-west-2"); F = pc.field
        d = ds.dataset(f"{B}/release/{rel}/theme=places/type=place/", filesystem=s3, format="parquet")
        pq.write_table(d.to_table(columns=["id", "names", "taxonomy", "basic_category", "confidence", "websites", "socials", "phones", "addresses", "bbox", "sources", "operating_status", "brand"],
                                  filter=(F("bbox", "xmin") > 20.2) & (F("bbox", "xmax") < 29.8) & (F("bbox", "ymin") > 43.6) & (F("bbox", "ymax") < 48.3)), a)
        d = ds.dataset(f"{B}/release/{rel}/theme=divisions/type=division_area/", filesystem=s3, format="parquet")
        pq.write_table(d.to_table(columns=["id", "names", "subtype", "class", "region", "geometry"], filter=F("country") == "RO"), b)
    return pq.read_table(a), pq.read_table(b)


def nume(s):
    s = re.sub(r"[\u200b-\u200f\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F]", "", re.sub(r"\s+", " ", s or "")).strip(" -|,.")
    if len(s) > 42: s = re.split(r"\s+[-–|]\s+|,\s|\s*\(", s)[0].strip()
    return s


def eticheta(t, n, lab):
    if not lab.startswith(("Cazare", "Pensiune")): return lab
    for rx, l in [(r"\bhotel|mercure|hilton|marriott|ramada|best western|continental|\bibis\b|novotel|moxy|radisson|golden tulip|courtyard|sheraton|intercontinental|\bnh\b|unirea|unirii square|marmorosch|doubletree|hampton|park inn|wyndham|crowne plaza|holiday inn|athenee palace", "Hotel"), (r"pensiune|panzi|guest ?house", "Pensiune"), (r"hostel", "Hostel"), (r"motel", "Motel"), (r"caban", "Cabană"), (r"\bvil[ăa]|\bvilla", "Vilă"), (r"camping|glamping", "Camping"), (r"apart|studio|residence|rezid", "Apartamente"), (r"\bhan(ul)?\b", "Han")]:
        if re.search(rx, n, re.I): return l
    return lab


def main():
    places, div = load()
    cities = json.loads((ROOT / "ghid" / "ghid.json").read_text())["orase"]
    # limita fiecărui oraș: poligonul UAT care conține centrul și are același nume
    D = [r for r in div.to_pylist() if r["class"] == "land" and r["subtype"] in ("county", "region", "locality")]
    G = [shapely.from_wkb(r["geometry"]) for r in D]; tree = STRtree(G); area, miss = {}, []
    clean = lambda s: re.sub(r"^(municipiul|orasul|oras)-", "", norm(s))
    for c in cities:
        same = lambda i: clean(D[i]["names"]["primary"]) in (norm(c["n"]), {"rosiori-de-vede": "rosiorii-de-vede", "sfantu-gheorghe": "sepsiszentgyorgy"}.get(norm(c["n"])))
        hit = [i for i in tree.query(shapely.Point(c["at"][1], c["at"][0]), predicate="within")]
        best = [i for st in ("county", "region", "locality") for i in hit if D[i]["subtype"] == st and same(i)]
        if not best:  # centrul poate cădea puțin în afară
            near = [i for i in range(len(D)) if D[i]["subtype"] == "county" and same(i) and G[i].distance(shapely.Point(c["at"][1], c["at"][0])) < .1]
            best = near
        if not best and hit: print(c["n"], "->", [(D[i]["subtype"], D[i]["names"]["primary"]) for i in hit])
        if best: area[c["s"]] = G[best[0]]
        else: miss.append(c["n"])
    print("orașe cu limită:", len(area), "fără:", miss)
    uat = {clean(r["names"]["primary"]) for r in D if r["subtype"] == "county"}
    slugs = list(area); T = STRtree([area[s] for s in slugs]); C = {c["s"]: c for c in cities}
    stat, got = collections.Counter(), collections.defaultdict(lambda: collections.defaultdict(list))
    for r in places.to_pylist():
        t = (r["taxonomy"] or {}).get("primary")
        if t not in TIP: continue
        ad = (r["addresses"] or [{}])[0]
        if ad.get("country") != "RO": continue
        stat["candidat"] += 1
        if r["operating_status"] in ("permanently_closed", "temporarily_closed"): stat["închis"] += 1; continue
        if r["confidence"] < .6: stat["nesigur"] += 1; continue
        n = nume(r["names"]["primary"])
        if len(n) < 3 or NU.search(r["names"]["primary"]) or not re.search(r"[A-Za-zĂÂÎȘȚăâîșț]{2}", n): stat["nume nepotrivit"] += 1; continue
        if len(n) > 60 or norm(n) in ("bistro", "restaurant", "bar", "cafe", "cafenea", "hotel", "pensiune", "club", "pub", "terasa", "pizzerie", "pizzeria", "cofetarie", "cofetaria", "cazare", "fast-food", "lounge"): stat["nume nepotrivit"] += 1; continue
        if re.search(r"[\u0370-\u05ff\u0600-\u1cff\u1e00-\u1eff\u3000-\u9fff]", n): stat["nume nepotrivit"] += 1; continue
        if not TIP[t].startswith("cazare") and NU2.search(r["names"]["primary"]): stat["nume nepotrivit"] += 1; continue
        at = (r["bbox"]["ymin"], r["bbox"]["xmin"])
        idx = T.query(shapely.Point(at[1], at[0]), predicate="within")
        if not len(idx): stat["în afara orașelor"] += 1; continue
        s = min((slugs[i] for i in idx), key=lambda x: area[x].area); c = C[s]
        l = norm(ad.get("locality"))
        if l and l != norm(c["n"]) and l in uat and l not in ("bucharest",): stat["adresă în altă localitate"] += 1; continue
        sec, lab = TIP[t].split("|"); lab = eticheta(t, n, lab)
        if sec == "cazare" and re.match(r"(cofet[ăa]ri|restaurant|pizz|bistro|cafe)", n, re.I) and not re.search(r"hotel|pensiun|cazare|vil[ăa]", n, re.I): stat["nume nepotrivit"] += 1; continue
        if sec in ("seara", "cafea"):
            m = re.search(r"kebab|shaorma|[șs]aorma|doner|pizz|^restaurant", n, re.I)
            if m: sec, lab = "manca", {"p": "Pizzerie", "r": "Restaurant"}.get(m[0][0].lower(), "Fast-food")
        if km(at, c["at"]) > 22: stat["prea departe"] += 1; continue
        str_ = re.sub(r"\s+", " ", ad.get("freeform") or "").strip(" ,")
        str_ = re.sub(r",?\s*(Rom[âa]nia|Romania)$", "", str_, flags=re.I)
        str_ = re.sub(r"[\s,]*\([^)]*$", "", re.sub(r"[\u200b-\u200f]", "", str_)).strip(" ,")
        if len(str_) > 60 or norm(str_) == norm(c["n"]) or len(str_) < 4: str_ = ""
        tel = (r["phones"] or [""])[0] or ""; tel = tel if re.fullmatch(r"\+40[2-7]\d{8}", tel) and t not in PRIVAT else ""
        web = next((w for w in r["websites"] or [] if w and re.match(r"https?://[^/\s]+\.[a-z]{2,}", w)), "")
        host = urllib.parse.urlsplit(web).netloc.lower().removeprefix("www.")
        fb = next((w for w in r["socials"] or [] if w), "")
        if re.search(r"facebook|instagram|fb\.|tiktok|linktr|goo\.gl|google|bit\.ly|wa\.me|whatsapp|iabilet|glovo|tazz|bolt|foodpanda|omv|t\.me|youtu\.?be|tinyurl|g\.co$|g\.page|jotform|wikipedia|profi\.ro|wolt|foodbooking|livetickets|unicomgroup|linkedin|twitter|^x\.com|blogspot|business\.site", host): web = ""
        web = re.sub(r"[?#].*$", "", web)
        chain = bool(r["brand"]) or any(x["dataset"] in ("AllThePlaces", "Uberall", "PinMeTo") for x in r["sources"])
        d = km(at, c["at"])
        sc = r["confidence"] + .06*bool(web) + .05*bool(str_) + .03*bool(tel) + .02*bool(fb) - .3*(chain and sec != "cazare") - .12*(t in ("fast_food_restaurant", "doner_kebab_restaurant")) - .15*(t in PRIVAT) - min(d, 12)*.012
        got[s][sec].append((sc, {"n": n, "t": lab, "a": str_, "p": tel, "w": web, "f": fb if re.match(r"https?://(www\.)?facebook\.com/", fb) else "", "at": [round(at[0], 5), round(at[1], 5)]}, r["confidence"]))
    out = {}
    for s, secs in got.items():
        out[s] = {}
        for sec, L in secs.items():
            L.sort(key=lambda x: -x[0]); keep, seen = [], set()
            strong = sum(x[2] >= .8 for x in L)
            for sc, p, conf in L:
                if conf < (.8 if strong >= 8 else .6): continue
                core = re.sub(r"\b(restaurant|pensiunea?|hotel|cafe|cafenea|bar|pub|pizzeria|pizzerie|club|vila|casa|the|la)\b", "", norm(p["n"]).replace("-", " ")).replace(" ", "") or norm(p["n"])
                keys = {("n", core)} | ({("p", p["p"])} if p["p"] else set())
                if keys & seen: stat["dublură"] += 1; continue
                seen |= keys; keep.append(p)
                if len(keep) >= CAP[sec] * (1 + (s == "bucuresti")): break
            out[s][sec] = keep
    (ROOT / "ghid" / "localuri.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(dict(stat)); tot = collections.Counter({k: sum(len(v.get(k, [])) for v in out.values()) for k in CAP}); print(tot, sum(tot.values()))
    for k in CAP: print(k, "orașe fără:", len([c for c in cities if not out.get(c["s"], {}).get(k)]))
    print("fără nimic:", [c["n"] for c in cities if not any(out.get(c["s"], {}).values())])


if __name__ == "__main__":
    main()
