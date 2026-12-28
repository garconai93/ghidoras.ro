# Ghid Oraș

Ghid turistic pentru toate cele 319 orașe din România: https://ghidoras.ro. Site static pe GitHub Pages, fără server.

| Ce | Unde |
|---|---|
| Acasă, paginile orașelor, despre, 404, sitemap | generate de `scripts/build_guide.py` |
| Datele (orașe, locuri, texte, credite foto) | `ghid/ghid.json` |
| Restaurante, cafenele, baruri, cazări (Overture Maps) | `ghid/localuri.json`, generat de `scripts/fetch_places.py` |
| Stil, script, fonturi, Leaflet | `assets/` |

Nu edita direct paginile generate: schimbă `ghid/ghid.json` sau scriptul, apoi rulează `python scripts/build_guide.py`.

Date mai noi din Wikidata, Wikipedia și Commons: `python scripts/fetch_guide.py && python scripts/build_guide.py --prepare`.

Licențe: Wikidata CC0, texte Wikipedia CC BY-SA 4.0, localuri Overture Maps (CDLA Permissive 2.0, Apache 2.0, CC0), poze cu licența afișată sub fiecare, hartă © OpenStreetMap.
