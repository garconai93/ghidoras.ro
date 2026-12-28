#!/usr/bin/env python3
"""Verifică toate linkurile externe ale localurilor și locurilor. Scrie ghid/linkuri-moarte.json; build_guide.py nu le mai afișează.

    python scripts/check_links.py
Mort = domeniul nu există (două servere DNS sunt de acord), pagina dă 404/410 de două ori sau domeniul e parcat ori de vânzare.
"""
import json, re, ssl, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent / "ghid"
UA = {"User-Agent": "Mozilla/5.0 (compatible; GhidOrasLinkCheck/1.0; +https://ghidoras.ro)", "Accept": "text/html,*/*", "Accept-Language": "ro,en"}
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE  # aici contează doar dacă pagina mai există
PARK = re.compile(r"domain (name )?(is|may be) for sale|buy this domain|domeniu(l)? (este )?(de vanzare|de vânzare|expirat|parcat)|parked (free|domain)|sedoparking|hugedomains|this domain has expired|domain has expired|afternic|dan\.com/buy|parkingcrew|bodis\.com", re.I)
SOC = re.compile(r"(^|\.)(facebook|instagram|booking|airbnb|tripadvisor|google|wikipedia|tiktok|youtube)\.", re.I)  # răspund altfel roboților

MANUAL = ["http://brasov.24fun.ro/locatii/arhive_ultra_lounge-7228.html", "https://hygge.com.ro/rezervari/", "http://mugshot.ro/"]  # confirmate de o verificare separată


def urls():
    S = set()
    for v in json.loads((R / "localuri.json").read_text()).values():
        for L in v.values(): S |= {p["w"] for p in L if p["w"]}
    for L in json.loads((R / "alte.json").read_text()).values(): S |= {p["w"] for p in L if p["w"]}
    g = json.loads((R / "ghid.json").read_text())
    return S | {p["s"] for p in g["locuri"].values() if p.get("s")} | {c["site"] for c in g["orase"] if c["site"]}


def host(u):
    try: return (urllib.parse.urlsplit(u).hostname or "").encode("idna").decode()
    except (UnicodeError, ValueError): return ""


def dns(h):
    st = []
    for u in ("https://dns.google/resolve?type=A&name=", "https://cloudflare-dns.com/dns-query?type=A&name="):
        for k in range(4):
            try:
                d = json.load(urllib.request.urlopen(urllib.request.Request(u + h, headers={"Accept": "application/dns-json"}), timeout=15))
                if d["Status"] == 2 and k < 2: time.sleep(4); continue  # serverul domeniului nu răspunde: mai întrebăm
                st.append((d["Status"], any(a["type"] == 1 for a in d.get("Answer", [])))); break
            except Exception: time.sleep(1.5 * (k + 1))
    return h, len(st) == 2 and all(s in (2, 3) or (s == 0 and not a) for s, a in st), st


def http(u):
    r = None
    for k in range(2):
        try:
            x = urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?#[]@!$&'()*+,;=%~"), headers=UA), timeout=20, context=ctx); b = x.read(60000).decode("utf-8", "ignore")
            return u, "parcat" if PARK.search(b) and len(b) < 40000 else "ok"
        except urllib.error.HTTPError as e: r = str(e.code)
        except Exception as e: r = type(e).__name__ + " " + str(e)[:90]
        time.sleep(2)
    return u, r


if __name__ == "__main__":
    U = sorted(urls()); H = host
    with ThreadPoolExecutor(12) as ex: D = {h: (m, s) for h, m, s in ex.map(dns, sorted({H(u) for u in U}))}
    print(len(U), "linkuri,", len(D), "domenii, inexistente:", sum(m for m, _ in D.values()), flush=True)
    M = {u: "domeniu inexistent" for u in U if D[H(u)][0]}
    with ThreadPoolExecutor(24) as ex: X = dict(ex.map(http, [u for u in U if u not in M and not SOC.search("." + H(u))]))
    M |= {u: r for u, r in X.items() if r in ("404", "410", "parcat")}
    M |= {u: "semnalat manual" for u in MANUAL if u in U}
    (R / "linkuri-moarte.json").write_text(json.dumps(M, ensure_ascii=False, indent=0, sort_keys=True))
    Path("/tmp/linkuri-rest.json").write_text(json.dumps({u: r for u, r in X.items() if u not in M and r != "ok"}, ensure_ascii=False, indent=0))
    print("moarte:", len(M), flush=True)
