#!/usr/bin/env python3
"""Generează paginile ghidului din ghid/ghid.json. Fără dependențe.

    python scripts/build_guide.py            # paginile
    python scripts/build_guide.py --prepare  # întâi reface ghid/ghid.json din .guide-cache/all.json
"""
import datetime as dt, hashlib, html, json, math, re, sys, unicodedata, urllib.parse
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://ghidoras.ro"
# versiune în adresă, ca browserul și Cloudflare să nu țină fișiere vechi
V = {f: hashlib.sha1((ROOT / "assets" / f).read_bytes()).hexdigest()[:8] for f in ("ghid.css", "ghid.js")}
DATA = ROOT / "ghid" / "ghid.json"
LOC = json.loads((ROOT / "ghid" / "localuri.json").read_text()) if (ROOT / "ghid" / "localuri.json").exists() else {}
GRUP = {"manca": ("Restaurante", "Unde mănânci"), "cafea": ("Cafenele", "Cafenele și cofetării"), "seara": ("Baruri și cluburi", "Baruri și cluburi")}
CATS = {"cetati": "Cetăți și palate", "muzee": "Muzee și cultură", "biserici": "Biserici și mănăstiri",
        "natura": "Parcuri și natură", "monumente": "Clădiri și monumente"}
e = lambda s: html.escape(str(s), quote=True)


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


def page(title, desc, path, body, im=None, ld=None):
    og = f'<meta property="og:image" content="{e(im["u"])}">' if im else ""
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
<link rel="stylesheet" href="/assets/ghid.css?v={V["ghid.css"]}">{ldj}
</head>
<body>
<header class="top"><div class="w"><a class="logo" href="/">Ghid Oraș</a><a href="/#toate">Orașe</a><a href="https://localevent.ro/">Evenimente</a><button class="tema" aria-label="Schimbă tema luminoasă sau întunecată"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 3a9 9 0 1 0 0 18V3z"/><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2"/></svg></button></div></header>
{body}
<footer><div class="w"><p>Obiectivele vin din <a style="margin:0" href="https://www.wikidata.org/">Wikidata</a>, textele din Wikipedia în română (<a style="margin:0" href="https://creativecommons.org/licenses/by-sa/4.0/deed.ro">CC BY-SA 4.0</a>, scurtate), pozele din Wikimedia Commons, cu autorul și licența sub fiecare, iar localurile și cazările din <a style="margin:0" href="https://overturemaps.org/">Overture Maps</a>. Verifică programul la fața locului sau pe site-ul oficial înainte să pleci.</p>
<a href="/despre.html">Despre și confidențialitate</a><a href="mailto:contact@localevent.ro">Semnalează o greșeală</a></div></footer>
<script src="/assets/ghid.js?v={V["ghid.js"]}" defer></script>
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
    txt = f'<p class="txt">{e(p["t"])}</p>' if p["t"] else ""
    tip = extra or p["d"]
    return (f'<article class="loc" id="{p["q"]}" data-c="{p["c"]}"><div class="foto">{img(p["im"], name, "(min-width:960px) 350px,(min-width:640px) 50vw,100vw")}</div>'
            f'<h3>{e(name)}</h3>{f'<p class="tip">{e(tip)}</p>' if tip else ""}{txt}<div class="act">{links}</div>{cred(p["im"])}</article>')


AGREG = {"booking.com": "Booking", "airbnb.": "Airbnb", "tripadvisor.": "Tripadvisor", "turistinfo.ro": "TuristInfo", "travelminit": "Travelminit", "lapensiuni.ro": "LaPensiuni", "meniudigital.ro": "Meniu", "smart-menu.ro": "Meniu", "menubox.ro": "Meniu", "ialoc.ro": "Rezervă"}


def rand(p, city):
    q = urllib.parse.quote(", ".join(x for x in (p["n"], p["a"], city) if x))
    l = f'<a href="https://www.google.com/maps/search/?api=1&amp;query={q}" rel="noopener nofollow">Hartă și recenzii</a>'
    if p["p"]: l += f'<a href="tel:{p["p"]}">Sună</a>'
    host = urllib.parse.urlsplit(p["w"]).netloc
    if p["w"]: l += f'<a href="{e(p["w"])}" rel="noopener nofollow">{next((v for k, v in AGREG.items() if k in host), "Site")}</a>'
    elif p["f"]: l += f'<a href="{e(p["f"])}" rel="noopener nofollow">Facebook</a>'
    return f'<li><h4>{e(p["n"])}</h4><p>{e(p["t"])}{", " + e(p["a"]) if p["a"] else ""}</p><div class="act">{l}</div></li>'


def liste(L, city):
    n = len(L)
    more = f'<button class="mai" data-lista>Arată toate ({n})</button>' if n > 8 else ""
    return '<ul class="rand">' + "".join(rand(p, city) for p in L) + "</ul>" + more


NOTA = '<p class="cred">Date din <a href="https://overturemaps.org/" rel="noopener">Overture Maps</a>, decembrie 2026. Ordinea nu e un clasament. Sună înainte să mergi, pentru că programul se poate schimba.</p>'


def city_page(c, cities, pois, loca):
    n, j = c["n"], c["j"]
    jud = "Capitala României" if n == "București" else f"județul {j}"
    G = {k: loca[k] for k in GRUP if loca.get(k)}; Z = loca.get("cazare") or []
    P = [{**pois[i], "q": i} for i in c["in"]]; N = [({**pois[i], "q": i}, d) for i, d in c["near"]]
    b = ""
    if c["im"]:
        what = pois[c["imsrc"]]["n"] if c["imsrc"] else n
        b += f'<div class="erou">{img(c["im"], what, "100vw", True)}<div class="w"><div class="tabla"><h1>{e(n)}</h1><p>{e(jud)}</p></div>{cred(c["im"], "Foto" if not c["imsrc"] else e(what) + ", foto")}</div></div>'
    else:
        b += f'<div class="erou fara"><div class="w"><div class="tabla"><h1>{e(n)}</h1><p>{e(jud)}</p></div></div></div>'
    b += '<main class="w">'
    txt = c["t"] or f'{n} este {c["k"]} în {jud}.'
    src = f'<p class="cred">Text scurtat din <a href="{e(wiki(c["wp"]))}" rel="noopener">Wikipedia</a>, CC BY-SA 4.0</p>' if c["t"] else ""
    F = [("Tip", c["k"].capitalize())]
    if c["pop"]: F.append(("Populație", f'{c["pop"]:,}'.replace(",", ".") + (f' ({c["popy"]})' if c["popy"] else "")))
    if c["elev"]: F.append(("Altitudine", f'{c["elev"]} m'))
    if c["site"]: F.append(("Site oficial", f'<a href="{e(c["site"])}" rel="noopener">{e(re.sub(r"^https?://(www.)?|/$", "", c["site"]))[:40]}</a>'))
    b += f'<div class="intro"><div><p>{e(txt)}</p>{src}</div><dl class="fapte">' + "".join(f"<dt>{a}</dt><dd>{v}</dd>" for a, v in F) + "</dl></div>"
    jump = [("#locuri", "De văzut")] * bool(P) + [("#localuri", "Mâncare și cafea")] * bool(G) + [("#cazare", "Cazare")] * bool(Z) + [("#pe-harta", "Hartă")] * bool(P or N)
    if len(jump) > 1: b += '<nav class="salt" aria-label="Pe pagina asta">' + "".join(f'<a href="{h}">{t}</a>' for h, t in jump) + "</nav>"
    if P:
        cnt = defaultdict(int)
        for p in P: cnt[p["c"]] += 1
        b += f'<section id="locuri"><h2>Ce vizitezi în {e(n)}</h2>'
        if len(cnt) > 1 and len(P) > 5:
            b += '<div class="filtre"><button data-c="" aria-pressed="true">Toate</button>' + "".join(f'<button data-c="{k}" aria-pressed="false">{v} ({cnt[k]})</button>' for k, v in CATS.items() if cnt[k]) + "</div>"
        b += '<div class="locuri">' + "".join(map(loc, P)) + "</div>" + ('<button class="mai" hidden></button>' if len(P) > 12 else "") + "</section>"
    if G:
        b += f'<section id="localuri"><h2>Unde mănânci și ieși în {e(n)}</h2>'
        if len(G) > 1: b += '<div class="filtre taburi">' + "".join(f'<button data-g="{k}" aria-pressed="{"true" if i == 0 else "false"}">{GRUP[k][0]} ({len(v)})</button>' for i, (k, v) in enumerate(G.items())) + "</div>"
        b += "".join(f'<div class="grup" data-g="{k}"><h3>{GRUP[k][1]}</h3>{liste(v, n)}</div>' for k, v in G.items()) + NOTA + "</section>"
    if Z:
        b += f'<section id="cazare"><h2>Cazare în {e(n)}</h2>{liste(Z, n)}{NOTA}</section>'
    for key, anchor, what in (("manca", "localuri", "restaurante"), ("cazare", "cazare", "cazare")):
        if not loca.get(key):
            alt = min((o for o in cities if len(LOC.get(o["s"], {}).get(key, [])) > 2 and o is not c), key=lambda o: km(c["at"], o["at"]))
            b += f'<section><h2>{what.capitalize()}</h2><p class="sub">Nu am găsit {what} cu date sigure în {e(n)}. Cel mai apropiat oraș cu opțiuni este <a href="/orase/{alt["s"]}/#{anchor}">{e(alt["n"])}</a>, la {max(round(km(c["at"], alt["at"])), 1)} km.</p></section>'
    if P or N:
        pts = [[p["n"], *p["at"], p["q"]] for p in P + [x for x, _ in N]]
        b += f'<section id="pe-harta"><h2>Obiectivele pe hartă</h2><div id="harta" role="region" aria-label="Harta obiectivelor"></div><script type="application/json" id="puncte">{json.dumps(pts, ensure_ascii=False).replace("</", "<\\/")}</script></section>'
    if N:
        b += f'<section><h2>În împrejurimi</h2><p class="sub">Distanțele sunt în linie dreaptă din centru.</p><div class="locuri">' + "".join(loc(p, f'La {max(d,1)} km. {p["d"]}'.strip()) for p, d in N) + "</div>"
        big = sorted((o for o in cities if o is not c and len(o["in"]) >= 10 and km(c["at"], o["at"]) <= 35), key=lambda o: km(c["at"], o["at"]))[:2]
        for o in big: b += f'<p><a href="/orase/{o["s"]}/#locuri"><b>Vezi și ghidul {e(o["n"])}</b></a>, cu {len(o["in"])}{" de" if len(o["in"]) > 19 else ""} locuri, la {max(round(km(c["at"], o["at"])), 1)} km</p>'
        b += "</section>"
    ne = sorted(((km(c["at"], o["at"]), o["s"], o["n"]) for o in cities if o is not c))[:5]
    b += '<section><h2>Mergi mai departe</h2><nav class="panou" aria-label="Orașe apropiate"><ul>' + "".join(f'<li><a href="/orase/{s}/"><span>{e(nm)}</span><span>{max(round(d),1)} km</span></a></li>' for d, s, nm in ne) + "</ul></nav></section></main>"
    ld = {"@context": "https://schema.org", "@type": "TouristDestination", "name": n, "url": f"{SITE}/orase/{c['s']}/", "geo": {"@type": "GeoCoordinates", "latitude": c["at"][0], "longitude": c["at"][1]},
          "includesAttraction": [{"@type": "TouristAttraction", "name": p["n"], "geo": {"@type": "GeoCoordinates", "latitude": p["at"][0], "longitude": p["at"][1]}} for p in P[:20]]}
    top = ", ".join(p["n"] for p in P[:3])
    desc = f"Ghid turistic {n}, {jud}: " + (f"{top} și alte alte locuri de văzut, plus restaurante, cafenele, baruri și cazare." if top else "locuri de văzut în oraș și în împrejurimi, cu poze și hartă.")
    return page(f"{n}: ce vizitezi, restaurante și cazare | Ghid Oraș", desc, f"/orase/{c['s']}/", b, c["im"], ld)


def home(cities, pois, nl):
    score = lambda c: sum(pois[i]["k"] for i in c["in"])
    X = lambda lon: round((lon - 20.1) * 100); Y = lambda lat: round((48.35 - lat) * 142)
    rank = sorted(cities, key=lambda c: -(c["pop"] or 0))
    big = {"București", "Cluj-Napoca", "Timișoara", "Iași", "Constanța", "Craiova", "Brașov", "Sibiu", "Oradea", "Suceava", "Tulcea"}
    dots = "".join(f'<circle cx="{X(c["at"][1])}" cy="{Y(c["at"][0])}" r="{max(4.5, min(15, (c["pop"] or 5000)**.5/45)):.1f}" data-i="{i}"><title>{e(c["n"])}</title></circle>' for i, c in enumerate(cities))
    lab = "".join(f'<text x="{X(c["at"][1])+(-16 if c["n"] in ("Constanța","Tulcea") else 16)}" y="{Y(c["at"][0])+6}"{" text-anchor=\'end\'" if c["n"] in ("Constanța","Tulcea") else ""}>{e(c["n"])}</text>' for c in cities if c["n"] in big)
    lst = [[c["n"], c["s"], c["j"] if c["j"] != c["n"] else ("județul " + c["j"] if c["n"] != "București" else "Capitala"), *c["at"], c["pop"] or 0] for c in cities]
    pop = sorted((c for c in cities if c["im"] and not c["imsrc"]), key=lambda c: -score(c))[:24]
    b = f'''<main class="w"><div class="start"><div><h1>Ghidul celor {len(cities)} de orașe din România</h1><p class="sub" style="font-size:19px">{len(pois):,} de cetăți, muzee, biserici, parcuri și clădiri, cu poze reale. Plus {f"{nl:,}".replace(",", ".")} restaurante, cafenele, baruri și cazări.</p>
<div class="cauta"><label for="q" style="position:absolute;clip-path:inset(50%)">Caută un oraș sau un județ</label><input id="q" type="search" placeholder="Caută un oraș sau un județ" autocomplete="off"><div class="rez"></div></div><button class="geo">Găsește orașul cel mai apropiat de mine</button></div>
<div class="harta-ro"><svg viewBox="0 0 985 690" role="img" aria-label="Harta orașelor din România">{dots}{lab}</svg><p class="ales">Atinge un punct de pe hartă.</p></div></div>
<section><h2>Orașe cu cele mai multe de văzut</h2><div class="orase">'''.replace(f"{len(pois):,}", f"{len(pois):,}".replace(",", "."))
    b += "".join(f'<a class="o" href="/orase/{c["s"]}/">{img(c["im"], "", "(min-width:960px) 270px,50vw")}<span class="tabla">{e(c["n"])}</span></a>' for c in pop)
    b += '</div><p class="cred">Autorul și licența fiecărei poze sunt pe pagina orașului.</p></section><section id="toate"><h2>Toate orașele, pe județe</h2><div class="judete">'
    by = defaultdict(list)
    for c in cities: by[c["j"]].append(c)
    for j in sorted(by, key=norm):
        b += f'<details><summary>{e(j)} <span>{len(by[j])} {"oraș" if len(by[j]) == 1 else "orașe"}</span></summary><ul>' + "".join(f'<li><a href="/orase/{c["s"]}/">{e(c["n"])}</a></li>' for c in by[j]) + "</ul></details>"
    b += f'</div></section></main><script type="application/json" id="orase">{json.dumps(lst, ensure_ascii=False, separators=(",", ":"))}</script>'
    return page("Ghid Oraș: ce vizitezi în toate orașele din România", f"Ce vizitezi în fiecare dintre cele {len(cities)} de orașe din România: obiective reale, poze, hartă și distanțe.", "/", b, pop[0]["im"] if pop else None,
                {"@context": "https://schema.org", "@type": "WebSite", "name": "Ghid Oraș", "url": SITE + "/"})


ABOUT = """<main class="w"><section style="max-width:68ch"><h1>Despre Ghid Oraș</h1>
<p>Ghid Oraș adună {p} de locuri de văzut din cele {n} de orașe ale României: cetăți, muzee, biserici, parcuri și clădiri.</p>
<h2>De unde vin informațiile</h2>
<p>Lista de locuri și coordonatele vin din Wikidata (CC0). Textele sunt introduceri scurtate din Wikipedia în limba română, sub licența CC BY-SA 4.0. Fotografiile vin din Wikimedia Commons, iar autorul și licența sunt sub fiecare.</p>
<p>Restaurantele, cafenelele, barurile și cazările vin din <a href="https://overturemaps.org/">Overture Maps</a> (Meta, Microsoft, Foursquare și AllThePlaces, licențe CDLA Permissive 2.0, Apache 2.0 și CC0). Am scos localurile marcate ca închise și intrările nesigure. Ordinea nu e un clasament și nimeni nu plătește ca să apară.</p>
<p>Ai un local și vrei să corectezi sau să scoți datele lui? Scrie-ne la adresa de mai jos.</p>
<p>Un obiectiv apare numai dacă are coordonate și o fotografie liberă, așa că unele obiective lipsesc, mai ales în orașele mici. Programul și prețurile nu sunt în ghid; verifică-le înainte să pleci.</p>
<h2>Confidențialitate</h2>
<p>Site-ul nu are conturi, cookie-uri sau reclame. Tema aleasă, luminoasă sau întunecată, se păstrează doar în browserul tău. Dacă apeși „Găsește orașul cel mai apropiat de mine”, locația se folosește doar pe dispozitivul tău.</p>
<p>Pozele se încarcă de la Wikimedia, iar harta de la OpenStreetMap. Site-ul este găzduit pe GitHub Pages, cu trafic prin Cloudflare. Aceste servicii primesc date tehnice obișnuite, precum adresa IP.</p>
<p>Ai găsit o greșeală? Scrie la <a href="mailto:contact@localevent.ro">contact@localevent.ro</a>.</p></section></main>"""


def main():
    if "--prepare" in sys.argv: prepare()
    d = json.loads(DATA.read_text()); cities, pois = d["orase"], d["locuri"]
    assert len({c["s"] for c in cities}) == len(cities), "adrese duplicate"
    for c in cities:
        o = ROOT / "orase" / c["s"]; o.mkdir(parents=True, exist_ok=True)
        (o / "index.html").write_text(city_page(c, cities, pois, LOC.get(c["s"], {})))
    (ROOT / "index.html").write_text(home(cities, pois, sum(len(v) for x in LOC.values() for v in x.values())))
    urls = ["/", "/despre.html"] + [f"/orase/{c['s']}/" for c in cities]
    (ROOT / "despre.html").write_text(page("Despre Ghid Oraș", "De unde vin locurile, textele și pozele din Ghid Oraș și ce date se încarcă din alte părți.", "/despre.html", ABOUT.format(n=len(cities), p=f"{len(pois):,}".replace(",", "."))))
    (ROOT / "404.html").write_text(page("Pagina nu există | Ghid Oraș", "Pagina nu există.", "/404.html", '<main class="w"><section><h1>Pagina nu există</h1><p class="sub">Caută orașul în <a href="https://ghidoras.ro/">lista tuturor orașelor</a>.</p></section></main>'))
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{SITE}{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")
    none = [c["n"] for c in cities if not c["in"]]
    print(len(cities), "orașe,", len(pois), "locuri; fără obiective în oraș:", len(none), "; fără nimic:", [c["n"] for c in cities if not c["in"] and not c["near"]], "; fără poză:", [c["n"] for c in cities if not c["im"]])


if __name__ == "__main__":
    main()
