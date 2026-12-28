#!/usr/bin/env python3
"""Generează paginile ghidului din ghid/ghid.json. Fără dependențe.

    python scripts/build_guide.py            # paginile
    python scripts/build_guide.py --prepare  # întâi reface ghid/ghid.json din .guide-cache/all.json
"""
import datetime as dt, hashlib, html, itertools, json, math, re, shutil, sys, unicodedata, urllib.parse
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://ghidoras.ro"
# versiune în adresă, ca browserul și Cloudflare să nu țină fișiere vechi
ver = lambda f: hashlib.sha1((ROOT / "assets" / f).read_bytes()).hexdigest()[:8]
JUD = json.loads((ROOT / "ghid" / "judete.json").read_text())  # contururi, culori și poziția orașelor pe hartă
COL = ["#ff9a4d", "#ffd04a", "#4fcb95", "#93a9ff"]
CULOARE = {j[0]: COL[j[1]] for j in JUD["judete"]}
SHI = '<svg viewBox="0 0 20 20" width="17" height="17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 12V2.5M6.5 5.5 10 2l3.5 3.5M4 10v7.5h12V10"/></svg>'
PUS = '<svg class="pus" viewBox="0 0 120 120" fill="none" stroke="#fff" stroke-width="5" role="img" aria-label="Ștampilat"><circle cx="60" cy="60" r="52" fill="rgba(12,26,75,.68)"/><circle cx="60" cy="60" r="41" stroke-width="2.5"/><path d="M42 61l13 13 25-28" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></svg>'
DATA = ROOT / "ghid" / "ghid.json"
LOC = json.loads((ROOT / "ghid" / "localuri.json").read_text()) if (ROOT / "ghid" / "localuri.json").exists() else {}
ALTE = json.loads((ROOT / "ghid" / "alte.json").read_text())  # orașe cu puține obiective cu poză: listă din OpenStreetMap și Overture
CENTRU = {"toplita": [46.924, 25.349], "victoria": [45.7295, 24.7012], "rosiori-de-vede": [44.112, 24.9931]}  # centre greșite în Wikidata
GRUP = {"manca": ("Restaurante", "Unde mănânci"), "cafea": ("Cafenele", "Cafenele și cofetării"), "seara": ("Baruri și cluburi", "Baruri și cluburi")}
CATS = {"cetati": "Cetăți și palate", "muzee": "Muzee și cultură", "biserici": "Biserici și mănăstiri",
        "natura": "Parcuri și natură", "monumente": "Clădiri și monumente"}
e = lambda s: html.escape(str(s), quote=True)
de = lambda n: f"{n:,}".replace(",", ".") + (" de" if n % 100 > 19 or (n and n % 100 == 0) else "")
LINK = {}  # Q-id -> adresa scurtă a locului, cu poza lui în previzualizare


def dist(u, t):
    return f'<button type="button" class="sh" data-u="{e(u)}" data-t="{e(t)}">{SHI}Distribuie</button>'


def norm(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")


def km(a, b):
    p = math.pi / 180
    h = math.sin((b[0]-a[0])*p/2)**2 + math.cos(a[0]*p)*math.cos(b[0]*p)*math.sin((b[1]-a[1])*p/2)**2
    return 12742 * math.asin(math.sqrt(h))


def strip_par(s):
    """Scoate parantezele cu pronunții și denumiri străine din prima frază."""
    out, depth = [], 0
    head, tail = s[:600], s[600:]
    for ch in head:
        if ch in "([": depth += 1
        elif ch in ")]" and depth: depth -= 1
        elif not depth: out.append(ch)
    return ("".join(out) if not depth else head) + tail


def clean(s, limit):
    s = strip_par(re.sub(r"\[[^\]]*\]|\u200b|\ufeff", "", s or ""))
    s = s.strip()
    for _ in range(6):  # notele „Pentru alte sensuri, vedeți…” nu fac parte din text
        m = re.match(r"(Acest articol|Această pagină|Pentru |Nu confunda|Pagina „)", s)
        see = re.search(r"\bvede[țt]i\b", s[:170])
        if not m and not see: break
        cut = re.search(r"\.\s+(?=[A-ZĂÂÎȘȚ„])", s[see.end() if see and not m else 0:])
        if not cut: break
        s = s[(see.end() if see and not m else 0) + cut.end():]
    s = re.sub(r"^Portal\s+(\w+)\s+(?=\1)", "", s.strip())
    s = re.sub(r"\s+", " ", s).replace(" ,", ",").replace(" .", ".").replace(" ;", ";").strip()
    if len(s) < 40 or re.search(r"\{\{|displaystyle|Coordonate:", s): return ""
    s = re.sub(r"(?<=\.) (?:[a-z]\. ?)+,? ?„[^.]*?i\. e\.(?= )", "", s)
    if len(s) <= limit: return s
    parts = re.split(r"(?<=[a-zăâîșț0-9\"”%]{2}[.!?]) (?=[A-ZĂÂÎȘȚ„])", s)
    out = ""
    for p in parts:
        if out and len(out) + len(p) > limit: break
        out = (out + " " + p).strip()
        if len(out) > limit: return out[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return out


SKIP = re.compile(r"^(Incendi|Minister|Academia Rom|Autostrada|Eparhia|Arhivele|Tribunalul|Compania|Liceul|Colegiul|Insula Ada Kaleh|Szoborpark|Palenica|Bicaz-Stejaru|Conac, azi azil|Înalta Curte|Universitatea|Vicariatul|Sediul Comandamentului|Fostul sediu al asoc|Luminiş|Muzeul Civilizației Populare|(Primărie|Casă|Case de lemn|Biserică|Amfiteatru|Conac|Vilă|Muzeu|Clădire|Parc|Sere|Turn poartă|Turn de apă|Pavilion de Poartă|Capelă|Turn|Han|Fântână|Pod|Statuie|Monument)$)", re.I)
RO = {"Cucova monastery": "Mănăstirea Cucova", "Aiud History Museum": "Muzeul de Istorie din Aiud", "Mount Hnatasya": "Vârful Hnatasia", "Vidraru Dam": "Barajul Vidraru",
      "Oak from Cajvana": "Stejarul din Cajvana", "Galati Danube Promenade": "Faleza Dunării din Galați", "Tulcea Art Museum": "Muzeul de Artă din Tulcea", "Trumpeter's tower": "Turnul Trompeților din Mediaș",
      "Miercurea Ciuc Roman Catholic Church": "Biserica romano-catolică din Miercurea Ciuc", "Heart of Jesus": "Capela Inima lui Isus", "Lake Đerdap": "Lacul Porțile de Fier",
      "Dormition of the Theotokos Cathedral, Satu Mare": "Catedrala Adormirea Maicii Domnului din Satu Mare", "St. Joseph's Roman Catholic Church": "Biserica romano-catolică Sf. Iosif",
      "House on the Rock": "Casa de pe Stâncă", "Tailors' Tower": "Turnul Croitorilor", "Tanners' Tower": "Turnul Tăbăcarilor", "Furriers' Tower": "Turnul Cojocarilor", "Ropemakers' Tower": "Turnul Frânghierilor",
      "Shoemakers' tower in Sighișoara": "Turnul Cizmarilor", "Venetian House in Sighișoara": "Casa Venețiană", "Sighisoara Synagogue": "Sinagoga din Sighișoara", "Sighișoara, sinagoga": "Sinagoga din Sighișoara",
      "Elie Wiesel house": "Casa memorială Elie Wiesel"}
# numărul de Wikipedii e un bun indiciu de notorietate, dar umflă instituțiile
LESS = re.compile(r"bibliotec|catedrala mântuirii|ministe|banca|^palatul victoria|casa de cultură|primări", re.I)
BADCAT = re.compile(r"coats? of arms|maps of|logos|flags of|diagrams|floor plans|SVG|stemă|location maps|drawings|engravings|postcards", re.I)


def photo(ph, files):
    for f in files:
        p = ph.get(f)
        if not p or p["mime"] != "image/jpeg" or p["w"] < 640 or p["h"] < 400 or BADCAT.search(p["cats"]) or not p["lic"]: continue
        if not .45 < p["w"] / p["h"] < 4: continue
        if re.search(r"harta|stema|coat of arms|\bmap\b|josephin|plan ", f, re.I): continue
        by = re.sub(r"^No machine-readable author provided\. (.+?) assumed.*", r"\1", re.sub(r"\s+", " ", p["by"]))[:80] or "autor nemenționat"
        return {"u": (p["thumb"] or p["url"]).split("?")[0], "p": p["page"], "by": by, "l": p["lic"], "lu": p["licurl"], "w": p["w"], "h": p["h"]}


def prepare():
    raw = json.loads((ROOT / ".guide-cache" / "all.json").read_text())
    ph, intro = raw["photo"], raw["intro"]
    pois = {}
    for q, p in raw["pois"].items():
        im = photo(ph, p["imgs"])
        if not im or not p.get("name") or re.fullmatch(r"Q\d+", p["name"]): continue
        name = RO.get(p["name"], p["name"])
        if SKIP.search(name): continue
        p["name"] = name; d = p.get("desc", "")
        typ = next((t for t in p["types"] if re.search(r"[ăâîșț]", t)), None) or d or ""
        pois[q] = {"n": p["name"][0].upper() + p["name"][1:], "c": p["cat"], "at": [round(x, 5) for x in p["at"]], "im": im, "k": p["n"],
                   "d": (d[0].upper() + d[1:]) if d else (typ[:1].upper() + typ[1:]), "t": clean(intro.get(p.get("wp"), ""), 300), "wp": p.get("wp"), "s": p.get("site")}
    owner = {i: c["name"] + c["county"] for c in raw["cities"] for i in c["in"]}
    cities, seen = [], defaultdict(int)
    for c in raw["cities"]: seen[norm(c["name"])] += 1
    for c in raw["cities"]:
        s = norm(c["name"])
        if seen[s] > 1: s += "-" + norm(c["county"])
        ins, names = [], set()
        rank = lambda i: -raw["pois"][i]["n"] * (.35 if LESS.search(raw["pois"][i].get("name", "")) else 1.4 if raw["pois"][i]["cat"] in ("cetati", "muzee") else 1)
        for i in sorted(c["in"], key=rank):
            if i in pois and norm(pois[i]["n"]) not in names and pois[i]["im"]["p"] not in names:
                names |= {norm(pois[i]["n"]), pois[i]["im"]["p"]}; ins.append(i)
        im = photo(ph, c["imgs"]); src = None
        txt = intro.get(c.get("wp"), "")
        k = re.search(re.escape(c["name"]) + r"\b[^.]{0,120}? este ", txt)
        if k and txt.startswith("Istoria"): txt = txt[k.start():]
        if not im:
            alt = ins or [x for x, _ in c["near"] if x in pois]
            if alt: im, src = pois[alt[0]]["im"], alt[0]
        near, cnt = [], defaultdict(int)
        for x, k in c["near"]:  # cel mult două locuri din același oraș vecin, fără instituții
            if x not in pois or x in ins or LESS.search(pois[x]["n"]) or norm(pois[x]["n"]) in names: continue
            o = owner.get(x)
            if o and cnt[o] >= 2: continue
            cnt[o] += 1; names.add(norm(pois[x]["n"])); near.append([x, k])
        near = sorted(near[:9], key=lambda x: x[1])  # cele mai apropiate primele
        if src and src not in ins and near:  # fără poză proprie: cel mai apropiat loc care nu e în alt oraș
            src = next((x for x, _ in near if not owner.get(x)), near[0][0]); im = pois[src]["im"]
        cities.append({"n": c["name"], "s": s, "k": c["kind"], "j": c["county"], "at": [round(x, 5) for x in c["at"]], "pop": c.get("pop"), "popy": c.get("popy"),
                       "elev": c.get("elev"), "site": c.get("site"), "wp": c.get("wp"), "t": clean(txt, 620), "im": im, "imsrc": src,
                       "in": ins, "near": near})
    used = {i for c in cities for i in c["in"] + [x for x, _ in c["near"]]}
    muta = json.loads((ROOT / "ghid" / "muta.json").read_text())  # locuri aflate în limita orașului, fără oraș în Wikidata
    for c in cities:
        for q in muta.get(c["s"], []):
            if q in pois and q not in c["in"]: c["in"].append(q); c["near"] = [x for x in c["near"] if x[0] != q]
        if c["s"] in CENTRU:
            c["at"] = CENTRU[c["s"]]; c["near"] = sorted(([i, round(km(pois[i]["at"], c["at"]))] for i, _ in c["near"]), key=lambda x: x[1])
    cities.sort(key=lambda c: norm(c["n"]))
    DATA.write_text(json.dumps({"generat": dt.date.today().isoformat(), "orase": cities, "locuri": {q: p for q, p in pois.items() if q in used}}, ensure_ascii=False, separators=(",", ":")))


def w(im, size):
    return re.sub(r"/960px-", f"/{size}px-", im["u"])


def img(im, alt, sizes, eager=False):
    ss = f' srcset="{e(w(im,330))} 330w, {e(w(im,500))} 500w, {e(im["u"])} 960w" sizes="{sizes}"' if "/960px-" in im["u"] else ""
    return f'<img src="{e(w(im,500) if not eager else im["u"])}"{ss} alt="{e(alt)}" ' + ('fetchpriority="high">' if eager else 'loading="lazy" decoding="async">')


def cred(im, pre="Foto"):
    lic = f'<a href="{e(im["lu"])}" rel="license noopener">{e(im["l"])}</a>' if im["lu"] else e(im["l"])
    return f'<p class="cred">{pre}: <a href="{e(im["p"])}" rel="noopener">{e(im["by"])}</a>, {lic}</p>'


def wiki(t): return "https://ro.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_"))


def page(title, desc, path, body, im=None, ld=None, js=()):
    og = f'<meta property="og:image" content="{e(im["u"])}"><meta name="twitter:card" content="summary_large_image">' if im else ""
    ldj = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script>' if ld else ""
    doc = f'''<!DOCTYPE html>
<html lang="ro" data-theme="light">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{SITE}{path}"><meta property="og:locale" content="ro_RO">{og}
<link rel="icon" href="/assets/icon.svg">
<script>try{{var t=localStorage.getItem('ghidoras_theme');if(t)document.documentElement.dataset.theme=t;else if(matchMedia('(prefers-color-scheme:dark)').matches)document.documentElement.dataset.theme='dark'}}catch(x){{}}</script>
<link rel="stylesheet" href="/assets/ghid.css?v={ver("ghid.css")}">{ldj}
</head>
<body>
<header class="top"><div class="w"><a class="logo" href="/">Ghid Oraș</a><nav aria-label="Meniu"><a href="/#toate">Orașe</a><a href="https://localevent.ro/">Evenimente</a></nav><a class="col" href="/#colectia"><span><i>Colecția mea: </i><b>0 din 319</b></span></a><button class="tema" aria-label="Schimbă tema luminoasă sau întunecată"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18V3z"/><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/></svg></button></div></header>
{body}
<footer><div class="w"><p>Obiectivele vin din <a style="margin:0" href="https://www.wikidata.org/">Wikidata</a>, textele din Wikipedia în română (<a style="margin:0" href="https://creativecommons.org/licenses/by-sa/4.0/deed.ro">CC BY-SA 4.0</a>, scurtate), pozele din Wikimedia Commons, cu autorul și licența sub fiecare, iar localurile și cazările din <a style="margin:0" href="https://overturemaps.org/">Overture Maps</a> și <a style="margin:0" href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>. Verifică programul la fața locului sau pe site-ul oficial înainte să pleci.</p>
<a href="/#toate">Toate orașele</a><a href="https://localevent.ro/">Evenimente</a><a href="/despre.html">Despre și confidențialitate</a><a href="mailto:contact@localevent.ro">Semnalează o greșeală</a></div></footer>
<script src="/assets/ghid.js?v={ver("ghid.js")}" defer></script>{"".join(f'<script src="/assets/{f}?v={ver(f)}" defer></script>' for f in js)}
</body>
</html>
'''
    if path == "/404.html": return doc
    up = "../" * (path.count("/") - 1) or "./"  # relativ: merge și pe domeniu, și pe github.io/ghidoras.ro/
    return re.sub(r'(href|src)="/(?!/)', lambda m: f'{m[1]}="{up}', doc)


def loc(p, extra=""):
    name = p["n"]
    links = f'<a href="https://www.google.com/maps/dir/?api=1&amp;destination={p["at"][0]},{p["at"][1]}" rel="noopener">Indicații</a>'
    if p.get("s"): links += f'<a href="{e(p["s"])}" rel="noopener nofollow">Site oficial</a>'
    if p.get("wp"): links += f'<a href="{e(wiki(p["wp"]))}" rel="noopener">Wikipedia</a>'
    links += dist(LINK[p["q"]], name)
    txt = f'<p class="txt">{e(p["t"])}</p>' if p["t"] else ""
    tip = extra or p["d"]
    return (f'<article class="loc" id="{p["q"]}" data-c="{p["c"]}"><div class="foto">{img(p["im"], name, "(min-width:900px) 420px,(min-width:640px) 50vw,100vw")}</div>'
            f'<h3>{e(name)}</h3>{f'<p class="tip">{e(tip)}</p>' if tip else ""}{txt}<div class="act">{links}</div>{cred(p["im"])}</article>')


AGREG = {"booking.com": "Booking", "airbnb.": "Airbnb", "tripadvisor.": "Tripadvisor", "turistinfo.ro": "TuristInfo", "travelminit": "Travelminit", "lapensiuni.ro": "LaPensiuni", "meniudigital.ro": "Meniu", "smart-menu.ro": "Meniu", "menubox.ro": "Meniu", "ialoc.ro": "Rezervă"}


def rand(p, city, base, ids):
    q = urllib.parse.quote(", ".join(x for x in (p["n"], p["a"], city) if x))
    l = f'<a href="https://www.google.com/maps/search/?api=1&amp;query={q}" rel="noopener nofollow">Hartă și recenzii</a>'
    if p["p"]: l += f'<a href="tel:{p["p"]}">Sună</a>'
    host = urllib.parse.urlsplit(p["w"]).netloc
    if p["w"]: l += f'<a href="{e(p["w"])}" rel="noopener nofollow">{next((v for k, v in AGREG.items() if k in host), "Site")}</a>'
    elif p["f"]: l += f'<a href="{e(p["f"])}" rel="noopener nofollow">Facebook</a>'
    i = k = "l-" + (norm(p["n"]) or "local"); m = 2
    while i in ids: i = f"{k}-{m}"; m += 1
    ids.add(i); l += dist(f"{base}#{i}", f'{p["n"]}, {city}')
    return f'<li id="{i}"><h4>{e(p["n"])}</h4><p>{e(p["t"])}{", " + e(p["a"]) if p["a"] else ""}</p><div class="act">{l}</div></li>'


def liste(L, city, base, ids):
    n = len(L)
    more = f'<button class="b p mai" data-lista>Arată toate ({n})</button>' if n > 8 else ""
    return '<ul class="rand">' + "".join(rand(p, city, base, ids) for p in L) + "</ul>" + more


def alta(p, city, base):
    l = f'<a href="https://www.google.com/maps/dir/?api=1&amp;destination={p["at"][0]},{p["at"][1]}" rel="noopener">Indicații</a>'
    if p["w"]: l += f'<a href="{e(p["w"])}" rel="noopener nofollow">Site</a>'
    foto = f'<div class="foto">{img(p["im"], p["n"], "(min-width:900px) 420px,(min-width:640px) 50vw,100vw")}</div>' if p.get("im") else ""
    return f'<li id="{p["q"]}">{foto}<h4>{e(p["n"])}</h4><p>{e(p["t"])}</p><div class="act">{l}{dist(f"{base}#{p['q']}", f'{p["n"]}, {city}')}</div>{cred(p["im"]) if p.get("im") else ""}</li>'


NOTA_OSM = '<p class="cred">Locuri din <a href="https://www.openstreetmap.org/copyright" rel="noopener">OpenStreetMap</a> (© contribuitorii OpenStreetMap, ODbL) și <a href="https://overturemaps.org/" rel="noopener">Overture Maps</a>. Verifică înainte dacă se poate vizita.</p>'
NOTA = '<p class="cred">Date din <a href="https://overturemaps.org/" rel="noopener">Overture Maps</a>, decembrie 2026. Ordinea nu e un clasament. Sună înainte să mergi, pentru că programul se poate schimba.</p>'


def pe_jos(P):
    """Traseu scurt: cele mai cunoscute locuri aflate la distanță de mers unele de altele."""
    top = [p for p in P if not LESS.search(p["n"])][:14]
    best = max(([q for q in top if km(p["at"], q["at"]) <= .9][:5] for p in top[:6]), key=len, default=[])
    out = []
    for p in best:  # două puncte aproape suprapuse nu se văd pe schiță
        if all(km(p["at"], q["at"]) > .04 for q in out): out.append(p)
    if len(out) < 3: return ""
    # ordinea cu drumul total cel mai scurt
    out = min(itertools.permutations(out), key=lambda o: sum(km(a["at"], b["at"]) for a, b in zip(o, o[1:])))
    D = [km(a["at"], b["at"]) for a, b in zip(out, out[1:])]
    k = math.cos(math.radians(out[0]["at"][0])); XY = [[p["at"][1] * k, -p["at"][0]] for p in out]
    x0, y0 = min(x for x, _ in XY), min(y for _, y in XY)
    f = min(300 / max(max(x for x, _ in XY) - x0, 1e-6), 190 / max(max(y for _, y in XY) - y0, 1e-6))
    XY = [[(x - x0) * f, (y - y0) * f] for x, y in XY]
    for _ in range(80):  # depărtează numerele care s-ar atinge
        for a in range(len(XY)):
            for b in range(a):
                dx, dy = XY[a][0] - XY[b][0], XY[a][1] - XY[b][1]; d = math.hypot(dx, dy) or 1
                if d < 54:
                    t = (54 - d) / 2 / d
                    XY[a][0] += dx * t; XY[a][1] += dy * t; XY[b][0] -= dx * t; XY[b][1] -= dy * t
    x0, y0 = min(x for x, _ in XY) - 28, min(y for _, y in XY) - 28; w_, h_ = max(x for x, _ in XY) + 28 - x0, max(y for _, y in XY) + 28 - y0
    svg = f'<svg viewBox="{x0:.0f} {y0:.0f} {w_:.0f} {h_:.0f}" role="img" aria-label="Schița traseului"><path d="M' + "L".join(f"{x:.0f} {y:.0f}" for x, y in XY) + '" fill="none" stroke="var(--blue)" stroke-width="5" stroke-linecap="round" stroke-dasharray="1 12"/>'
    svg += "".join(f'<rect x="{x-20:.0f}" y="{y-20:.0f}" width="40" height="40" rx="12" fill="{"#ffd04a" if i == 0 else "#1238d6"}"/><text x="{x:.0f}" y="{y+7:.0f}" text-anchor="middle" font-size="19" font-weight="800" fill="{"#0c1a4b" if i == 0 else "#fff"}">{i+1}</text>' for i, (x, y) in enumerate(XY)) + "</svg>"
    m = lambda d: f"{max(10, round(d * 100) * 10)} m"
    c = lambda p: f'{p["at"][0]},{p["at"][1]}'
    g = f'https://www.google.com/maps/dir/?api=1&travelmode=walking&origin={c(out[0])}&destination={c(out[-1])}&waypoints=' + urllib.parse.quote("|".join(map(c, out[1:-1])))
    li = "".join(f'<li><i>{i+1}</i><div><a href="#{p["q"]}">{e(p["n"])}</a>{f"<br><span>la {m(D[i-1])}</span>" if i else ""}</div></li>' for i, p in enumerate(out))
    tot = sum(D); tot = f"{tot:.1f} km".replace(".", ",") if tot >= 1 else m(tot)
    return f'<section class="pejos"><div>{svg}</div><div><h2>De văzut pe jos</h2><p class="sub">{len(out)} opriri apropiate, cam {tot} în linie dreaptă.</p><ol>{li}</ol><a class="b" href="{e(g)}" rel="noopener">Deschide traseul în Google Maps</a></div></section>'


def city_page(c, cities, pois, loca):
    n, j = c["n"], c["j"]
    jud = "Capitala României" if n == "București" else f"județul {j}"
    G = {k: loca[k] for k in GRUP if loca.get(k)}; Z = loca.get("cazare") or []
    P = [{**pois[i], "q": i} for i in c["in"]]; N = [({**pois[i], "q": i}, d) for i, d in c["near"]]
    ORD = ["cetati", "muzee", "natura", "biserici", "monumente"]
    A = sorted(ALTE.get(c["s"], []), key=lambda p: (p["t"] in ("Parc", "Teatru"), ORD.index(p["c"])))
    B, ids = f'/orase/{c["s"]}/', set()
    sub = [jud[0].upper() + jud[1:]] + ([de(c["pop"]) + " locuitori"] if c["pop"] else [])
    b = f'<main class="w"><a class="inapoi" href="/"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M13 4l-7 7 7 7"/></svg>Înapoi la hartă</a><div class="oras"><article class="t" style="--c:{CULOARE[j]}">'
    if c["im"]:
        what = pois[c["imsrc"]]["n"] if c["imsrc"] else n
        b += f'<div class="ph">{img(c["im"], what, "(min-width:900px) 730px,92vw", True)}{PUS}</div>'
    b += f'<h1>{e(n)}</h1><p>{e(", ".join(sub))}</p><div class="sir"><button type="button" class="st" data-s="{c["s"]}" aria-pressed="false">Am fost aici</button><button type="button" class="b p" data-u="{B}" data-t="{e(n)} pe Ghid Oraș">{SHI}Distribuie orașul</button></div>'
    if c["im"]: b += cred(c["im"], "Foto" if not c["imsrc"] else e(what) + ", foto")
    b += "</article>"
    txt = c["t"] or f'{n} este {c["k"]} în {jud}.'
    src = f'<p class="cred">Text scurtat din <a href="{e(wiki(c["wp"]))}" rel="noopener">Wikipedia</a>, CC BY-SA 4.0</p>' if c["t"] else ""
    F = [("Tip", c["k"].capitalize())]
    if c["pop"]: F.append(("Populație", f'{c["pop"]:,}'.replace(",", ".") + (f' ({c["popy"]})' if c["popy"] else "")))
    if c["elev"]: F.append(("Altitudine", f'{c["elev"]} m'))
    if c["site"]: F.append(("Site oficial", f'<a href="{e(c["site"])}" rel="noopener">{e(re.sub(r"^https?://(www.)?|/$", "", c["site"]))[:40]}</a>'))
    b += f'<div class="intro"><p>{e(txt)}</p>{src}<dl class="fapte">' + "".join(f"<dt>{a}</dt><dd>{v}</dd>" for a, v in F) + "</dl></div></div>"
    jump = [("#locuri", "De văzut")] * bool(P or A) + [("#localuri", "Mâncare și cafea")] * bool(G) + [("#cazare", "Cazare")] * bool(Z) + [("#pe-harta", "Hartă")] * bool(P or A or N)
    if len(jump) > 1: b += '<nav class="salt" aria-label="Pe pagina asta">' + "".join(f'<a class="b" href="{h}">{t}</a>' for h, t in jump) + "</nav>"
    b += pe_jos(P + A if len(P) < 4 else P)
    if P:
        cnt = defaultdict(int)
        for p in P: cnt[p["c"]] += 1
        b += f'<section id="locuri"><h2>Ce vizitezi în {e(n)}</h2>'
        if len(cnt) > 1 and len(P) > 5:
            b += '<div class="filtre chips"><button class="b" data-c="" aria-pressed="true">Toate</button>' + "".join(f'<button class="b" data-c="{k}" aria-pressed="false">{v} ({cnt[k]})</button>' for k, v in CATS.items() if cnt[k]) + "</div>"
        b += '<div class="locuri">' + "".join(map(loc, P)) + "</div>" + ('<button class="b p mai" hidden></button>' if len(P) > 12 else "") + "</section>"
    if A:
        b += f'<section id="{"alte" if P else "locuri"}"><h2>{"Alte locuri de văzut" if P else "Ce vizitezi"} în {e(n)}</h2><ul class="rand">' + "".join(alta(p, n, B) for p in A) + f"</ul>{NOTA_OSM}</section>"
    if G:
        b += f'<section id="localuri"><h2>Unde mănânci și ieși în {e(n)}</h2>'
        if len(G) > 1: b += '<div class="filtre taburi chips">' + "".join(f'<button class="b" data-g="{k}" aria-pressed="{"true" if i == 0 else "false"}">{GRUP[k][0]} ({len(v)})</button>' for i, (k, v) in enumerate(G.items())) + "</div>"
        b += "".join(f'<div class="grup" data-g="{k}"><h3>{GRUP[k][1]}</h3>{liste(v, n, B, ids)}</div>' for k, v in G.items()) + NOTA + "</section>"
    if Z:
        b += f'<section id="cazare"><h2>Cazare în {e(n)}</h2>{liste(Z, n, B, ids)}{NOTA}</section>'
    for key, anchor, what in (("manca", "localuri", "restaurante"), ("cazare", "cazare", "cazare")):
        if not loca.get(key):
            alt = min((o for o in cities if len(LOC.get(o["s"], {}).get(key, [])) > 2 and o is not c), key=lambda o: km(c["at"], o["at"]))
            b += f'<section><h2>{what.capitalize()}</h2><p class="sub">Nu am găsit {what} cu date sigure în {e(n)}. Cel mai apropiat oraș cu opțiuni este <a href="/orase/{alt["s"]}/#{anchor}">{e(alt["n"])}</a>, la {max(round(km(c["at"], alt["at"])), 1)} km.</p></section>'
    if P or A or N:
        pts = [[p["n"], *p["at"], p["q"]] for p in P + A + [x for x, _ in N]]
        b += f'<section id="pe-harta"><h2>Obiectivele pe hartă</h2><div id="harta" role="region" aria-label="Harta obiectivelor"></div><script type="application/json" id="puncte">{json.dumps(pts, ensure_ascii=False).replace("</", "<\\/")}</script></section>'
    if N:
        b += f'<section><h2>În împrejurimi</h2><p class="sub">Distanțele sunt în linie dreaptă din centru.</p><div class="locuri">' + "".join(loc(p, f'La {max(d,1)} km. {p["d"]}'.strip()) for p, d in N) + "</div>"
        big = sorted((o for o in cities if o is not c and len(o["in"]) >= 10 and km(c["at"], o["at"]) <= 35), key=lambda o: km(c["at"], o["at"]))[:2]
        for o in big: b += f'<p><a href="/orase/{o["s"]}/#locuri"><b>Vezi și ghidul {e(o["n"])}</b></a>, cu {len(o["in"])}{" de" if len(o["in"]) > 19 else ""} locuri, la {max(round(km(c["at"], o["at"])), 1)} km</p>'
        b += "</section>"
    ne = sorted((o for o in cities if o is not c), key=lambda o: km(c["at"], o["at"]))[:6]
    b += '<section><h2>Mergi mai departe</h2><nav class="gr" aria-label="Orașe apropiate">' + "".join(mic(o, f'la {max(round(km(c["at"], o["at"])), 1)} km') for o in ne) + "</nav></section></main>"
    ld = {"@context": "https://schema.org", "@type": "TouristDestination", "name": n, "url": f"{SITE}/orase/{c['s']}/", "geo": {"@type": "GeoCoordinates", "latitude": c["at"][0], "longitude": c["at"][1]},
          "includesAttraction": [{"@type": "TouristAttraction", "name": p["n"], "geo": {"@type": "GeoCoordinates", "latitude": p["at"][0], "longitude": p["at"][1]}} for p in (P + A)[:20]]}
    top = ", ".join(p["n"] for p in (P + A)[:3])
    desc = f"Ghid turistic {n}, {jud}: " + (f"{top} și alte locuri de văzut, plus restaurante, cafenele, baruri și cazare." if top else "locuri de văzut în oraș și în împrejurimi, cu poze și hartă.")
    return page(f"{n}: ce vizitezi, restaurante și cazare | Ghid Oraș", desc, f"/orase/{c['s']}/", b, c["im"], ld)


def mic(c, sub, col=True):
    return f'<a class="mic t" href="/orase/{c["s"]}/"{f' style="--c:{CULOARE[c["j"]]}"' if col else ""}><span class="ph">{img(c["im"], "", "(min-width:900px) 200px,45vw") if c["im"] else ""}</span><b>{e(c["n"])}</b><small>{sub}</small></a>'


def locuri(n): return "1 loc" if n == 1 else de(n) + " locuri"


def harta_date(cities, pois, top):
    """Datele hărții de pe prima pagină, ca fișier separat, ținut minte de browser."""
    f = ROOT / "ghid" / "coduri.json"; cod = json.loads(f.read_text())
    for c in cities: cod.setdefault(c["s"], max(cod.values()) + 1)  # codurile vechi nu se schimbă: sunt în linkurile oamenilor
    f.write_text(json.dumps(cod, separators=(",", ":")))
    jd = {j[0]: i for i, j in enumerate(JUD["judete"])}; C = []
    for c in cities:
        L = LOC.get(c["s"], {}); im = c["im"]
        C.append([c["n"], *JUD["xy"][c["s"]], jd[c["j"]], [sum(pois[i]["c"] == k for i in c["in"]) + sum(p["c"] == k for p in ALTE.get(c["s"], [])) for k in CATS], len(L.get("manca") or []), len(L.get("cazare") or []), round((c["pop"] or 0) / 1000), c["s"],
                  im["u"] if im else "", pois[c["imsrc"]]["n"] if c["imsrc"] else "", [round(x, 3) for x in c["at"]], cod[c["s"]]])
    (ROOT / "assets" / "harta-date.js").write_text("window.HARTA=" + json.dumps({"j": JUD["judete"], "c": C, "top": [c["s"] for c in top], "pus": PUS}, ensure_ascii=False, separators=(",", ":")) + ";\n")


def home(cities, pois, nl):
    score = lambda c: sum(pois[i]["k"] for i in c["in"])
    top = sorted((c for c in cities if c["im"] and not c["imsrc"]), key=lambda c: -score(c))[:24]
    harta_date(cities, pois, top)
    chips = "".join(f'<button type="button" class="b" data-k="{k}" aria-pressed="{"true" if k < 0 else "false"}">{n}</button>' for k, n in [(-1, "Toate"), (0, "Cetăți"), (1, "Muzee"), (2, "Biserici"), (3, "Natură"), (4, "Clădiri")])
    opt = "".join(f'<option value="{i}">{e(n)}</option>' for n, i in sorted(((j[0], i) for i, j in enumerate(JUD["judete"])), key=lambda x: norm(x[0])))
    b = f'''<main class="w"><div class="primit" role="status" hidden><p></p><div class="sir"><button type="button" class="b p" id="ia"></button><button type="button" class="b" id="nu"></button></div></div>
<div class="acasa"><div class="cauta-h"><h1>Colorează România, oraș cu oraș</h1><div class="cauta"><label for="q" class="asc">Caută un oraș sau un județ</label><input id="q" type="search" placeholder="Caută un oraș sau un județ" autocomplete="off"><div class="rez"></div></div><button type="button" class="geo">Găsește orașul cel mai apropiat de mine</button></div>
<div class="chips" role="group" aria-label="Ce arată punctele">{chips}</div>
<div class="harta"><svg viewBox="-8 0 1006 700" role="img" aria-label="Harta României pe județe, cu {len(cities)} de orașe"></svg><button type="button" class="b" id="tara" hidden>Toată țara</button></div>
<div class="ctrl"><label for="jud" class="asc">Alege județul</label><select id="jud"><option value="-1">Toată țara</option>{opt}</select><button type="button" class="b" id="mic" aria-label="Micșorează harta">−</button><button type="button" class="b" id="mare" aria-label="Mărește harta">+</button></div>
<article class="fisa t"><div class="ph"><img alt="">{PUS}</div><h2></h2><p class="l1" style="font-weight:600"></p><p class="l2" style="margin-top:2px"></p><div class="sir"><button type="button" class="st">Am fost aici</button><a class="b p" href="/#toate">Vezi ghidul</a></div>{dist("/", "Ghid Oraș")}</article>
<div class="prog"><div><span class="n"></span><span class="nj"></span></div><p><i></i></p></div></div>
<section id="colectia"><div class="cap"><div><h2>Colecția mea</h2><p class="sub h"></p></div><div class="salv" hidden><button type="button" class="b p" id="link">{SHI}Salvează sau trimite colecția</button></div></div><div class="gr"></div></section>
<section><h2>Orașe cu cele mai multe de văzut</h2><p class="sub">{de(len(pois) + sum(map(len, ALTE.values())))} locuri de văzut și {de(nl)} restaurante, cafenele, baruri și cazări în {len(cities)} orașe.</p><div class="gr">'''
    b += "".join(mic(c, locuri(len(c["in"])), False) for c in top)
    b += '</div><p class="cred">Autorul și licența fiecărei poze sunt pe pagina orașului.</p></section><section id="toate"><h2>Toate orașele, pe județe</h2><div class="judete">'
    by = defaultdict(list)
    for c in cities: by[c["j"]].append(c)
    for j in sorted(by, key=norm):
        b += f'<details><summary>{e(j)} <span>{len(by[j])} {"oraș" if len(by[j]) == 1 else "orașe"}</span></summary><ul>' + "".join(f'<li><a href="/orase/{c["s"]}/">{e(c["n"])}</a></li>' for c in by[j]) + "</ul></details>"
    b += "</div></section></main>"
    return page("Ghid Oraș: ce vizitezi în toate orașele din România", f"Harta celor {len(cities)} orașe din România: ce vizitezi, unde mănânci și unde dormi. Bifează orașele în care ai fost și colorează județele.", "/", b, top[0]["im"],
                {"@context": "https://schema.org", "@type": "WebSite", "name": "Ghid Oraș", "url": SITE + "/"}, ("harta-date.js", "harta.js"))


def scurte(cities, pois):
    """Fiecare loc are o adresă scurtă, ca linkul trimis pe WhatsApp să aibă numele și poza lui. Pagina duce apoi în ghidul orașului."""
    home_of, used = {}, set()
    for k in ("in", "near"):
        for c in cities:
            for x in c[k]: home_of.setdefault(x if k == "in" else x[0], c)
    for q, c in home_of.items():
        s = norm(pois[q]["n"]); s = s if c["s"] in s else f'{s}-{c["s"]}'
        if s in used: s += "-" + q.lower()
        used.add(s); LINK[q] = f"/loc/{s}/"
    return home_of


def scurta(q, p, c):
    to, u = f'/orase/{c["s"]}/#{q}', SITE + LINK[q]
    t, d = f'{p["n"]}, {c["n"]}' if c["n"] not in p["n"] else p["n"], p["t"] or p["d"] or f'De văzut în {c["n"]}'
    d = d if len(d) < 200 else d[:197].rsplit(" ", 1)[0] + "…"
    return f'''<!DOCTYPE html>
<html lang="ro"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(t)} | Ghid Oraș</title><meta name="robots" content="noindex,follow"><meta name="description" content="{e(d)}">
<meta property="og:title" content="{e(t)}"><meta property="og:description" content="{e(d)}"><meta property="og:image" content="{e(p["im"]["u"])}"><meta property="og:url" content="{u}"><meta property="og:site_name" content="Ghid Oraș"><meta property="og:locale" content="ro_RO"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="../../assets/icon.svg"><script>location.replace("../..{to}")</script></head>
<body style="font:18px/1.5 system-ui,sans-serif;padding:24px"><p><a href="../..{to}">{e(t)}: deschide în Ghid Oraș</a></p></body></html>
'''


ABOUT = """<main class="w"><section style="max-width:68ch"><h1>Despre Ghid Oraș</h1>
<p>Ghid Oraș adună {p} de locuri de văzut din cele {n} de orașe ale României: cetăți, muzee, biserici, parcuri și clădiri.</p>
<h2>De unde vin informațiile</h2>
<p>Lista de locuri și coordonatele vin din Wikidata (CC0). Textele sunt introduceri scurtate din Wikipedia în limba română, sub licența CC BY-SA 4.0. Fotografiile vin din Wikimedia Commons, iar autorul și licența sunt sub fiecare.</p>
<p>Restaurantele, cafenelele, barurile și cazările vin din <a href="https://overturemaps.org/">Overture Maps</a> (Meta, Microsoft, Foursquare și AllThePlaces, licențe CDLA Permissive 2.0, Apache 2.0 și CC0). Am scos localurile marcate ca închise și intrările nesigure. Ordinea nu e un clasament și nimeni nu plătește ca să apară.</p>
<p>Ai un local și vrei să corectezi sau să scoți datele lui? Scrie-ne la adresa de mai jos.</p>
<p>În orașele mici, unde Wikidata nu are obiective cu fotografie liberă, locurile vin din <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> (© contribuitorii OpenStreetMap, licența ODbL) și Overture Maps. Lista lor e în fișierul public <a href="https://github.com/garconai93/ghidoras.ro/blob/main/ghid/alte.json">alte.json</a>, tot sub ODbL.</p>
<p>Unele obiective pot lipsi. Programul și prețurile nu sunt în ghid; verifică-le înainte să pleci.</p>
<h2>Confidențialitate</h2>
<p>Site-ul nu are conturi, cookie-uri sau reclame. Tema aleasă și orașele bifate cu „Am fost aici” se păstrează doar în browserul tău. Dacă îți faci un link al colecției, orașele sunt scrise chiar în link, iar oricine îl are le poate vedea. Dacă apeși „Găsește orașul cel mai apropiat de mine”, locația se folosește doar pe dispozitivul tău.</p>
<p>Butonul „Distribuie” deschide meniul telefonului sau un link către WhatsApp, Facebook ori e-mail. Nu încărcăm nimic de la ele până nu apeși.</p>
<p>Pozele se încarcă de la Wikimedia, iar harta de la OpenStreetMap. Site-ul este găzduit pe GitHub Pages, cu trafic prin Cloudflare. Aceste servicii primesc date tehnice obișnuite, precum adresa IP.</p>
<p>Ai găsit o greșeală? Scrie la <a href="mailto:contact@localevent.ro">contact@localevent.ro</a>.</p></section></main>"""


def main():
    if "--prepare" in sys.argv: prepare()
    d = json.loads(DATA.read_text()); cities, pois = d["orase"], d["locuri"]
    assert len({c["s"] for c in cities}) == len(cities), "adrese duplicate"
    own = scurte(cities, pois); shutil.rmtree(ROOT / "loc", ignore_errors=True)
    for q, c in own.items():
        o = ROOT / LINK[q].strip("/"); o.mkdir(parents=True); (o / "index.html").write_text(scurta(q, pois[q], c))
    f = ROOT / "ghid" / "linkuri.json"; vechi = json.loads(f.read_text())  # adresele trimise deja de oameni rămân bune
    for q in own: vechi[LINK[q].split("/")[2]] = q
    for s, q in vechi.items():
        o = ROOT / "loc" / s
        if q in own and not o.exists(): o.mkdir(); (o / "index.html").write_text(scurta(q, pois[q], own[q]))
    f.write_text(json.dumps(vechi, separators=(",", ":"), indent=0))
    for c in cities:
        o = ROOT / "orase" / c["s"]; o.mkdir(parents=True, exist_ok=True)
        (o / "index.html").write_text(city_page(c, cities, pois, LOC.get(c["s"], {})))
    (ROOT / "index.html").write_text(home(cities, pois, sum(len(v) for x in LOC.values() for v in x.values())))
    urls = ["/", "/despre.html"] + [f"/orase/{c['s']}/" for c in cities]
    (ROOT / "despre.html").write_text(page("Despre Ghid Oraș", "De unde vin locurile, textele și pozele din Ghid Oraș și ce date se încarcă din alte părți.", "/despre.html", ABOUT.format(n=len(cities), p=f"{len(pois) + sum(map(len, ALTE.values())):,}".replace(",", "."))))
    (ROOT / "404.html").write_text(page("Pagina nu există | Ghid Oraș", "Pagina nu există.", "/404.html", '<main class="w"><section><h1>Pagina nu există</h1><p class="sub">Caută orașul în <a href="https://ghidoras.ro/">lista tuturor orașelor</a>.</p></section></main>'))
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    none = [c["n"] for c in cities if not c["in"]]
    print(len(cities), "orașe,", len(pois), "locuri; fără obiective în oraș:", len(none), "; fără nimic:", [c["n"] for c in cities if not c["in"] and not c["near"]], "; fără poză:", [c["n"] for c in cities if not c["im"]])


if __name__ == "__main__":
    main()
