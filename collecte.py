#!/usr/bin/env python3
"""Lit les sites carrières listés dans companies.csv et écrit docs/offers.json (lancé toutes les 2 h par GitHub Actions)."""
import csv, hashlib, html, json, os, re, time, datetime as dt
from concurrent.futures import ThreadPoolExecutor
from urllib import robotparser
from urllib.parse import urljoin, urlparse
import requests

UA = {"User-Agent": "Mozilla/5.0 (suivi-stage personnel)"}
STAGE = re.compile(r"\b(stage|stagiaire|intern|internship|pfe)\b", re.I)
EXCLU = re.compile(r"alternan|apprenti", re.I)
CATS = {"supply": r"supply|approvisionnement|planification|flux", "log": r"logisti|transport",
        "ach": r"achat|sourcing|procurement", "mai": r"maintenance|fiabilit",
        "qual": r"qualit|hse|sécurité|environnement", "rh": r"ressources humaines|\brh\b|recrutement|talent",
        "chi": r"chimi|procédé|process", "ci": r"amélioration continue|lean|méthodes",
        "data": r"data|\bbi\b|donn", "prod": r"production|industriel|usine"}
offres = {}


def classer(texte, defaut="autre"):
    for cat, motif in CATS.items():
        if re.search(motif, texte, re.I):
            return cat
    return defaut


def ajouter(titre, url, lieu, entreprise, cat):
    if not url.startswith("http") or not STAGE.search(titre) or EXCLU.search(titre):
        return
    oid = "o" + hashlib.sha1(url.encode()).hexdigest()[:10]
    offres.setdefault(oid, {"id": oid, "title": titre, "company": entreprise, "loc": lieu, "url": url, "cat": cat})


def get_json(url, **kw):
    r = requests.get(url, headers=UA, timeout=30, **kw)
    r.raise_for_status()
    return r.json()


def workday(h, site):
    tenant, out = h.split(".")[0], []
    for off in range(0, 100, 20):
        r = requests.post(f"https://{h}/wday/cxs/{tenant}/{site}/jobs", headers=UA, timeout=30,
                          json={"appliedFacets": {}, "limit": 20, "offset": off, "searchText": "stage"})
        r.raise_for_status()
        jobs = r.json().get("jobPostings", [])
        out += [(j["title"], f"https://{h}/{site}{j['externalPath']}", j.get("locationsText", "")) for j in jobs]
        if len(jobs) < 20:
            break
        time.sleep(0.5)
    return out


def lire_page(url, nom):
    """Lecture générique : données JobPosting de la page, sinon liens contenant « stage »."""
    p = urlparse(url)
    rp = robotparser.RobotFileParser(f"{p.scheme}://{p.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        pass
    else:
        if not rp.can_fetch(UA["User-Agent"], url):
            print(f"{nom} : robots.txt interdit la lecture, ignoré")
            return []
    page = requests.get(url, headers=UA, timeout=30).text
    out = []
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', page, re.S):
        try:
            d = json.loads(m.group(1))
        except ValueError:
            continue
        for j in (d if isinstance(d, list) else d.get("@graph", [d])):
            if isinstance(j, dict) and j.get("@type") == "JobPosting":
                loc = j.get("jobLocation")
                loc = loc[0] if isinstance(loc, list) and loc else loc
                ville = ((loc.get("address") or {}).get("addressLocality", "")) if isinstance(loc, dict) else ""
                out.append((j.get("title", ""), j.get("url") or "", ville))
    for href, txt in re.findall(r'<a[^>]+href="([^"#]+)"[^>]*>(.*?)</a>', page, re.S | re.I):
        t = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", txt)).split())
        if 8 < len(t) < 150:
            out.append((t, urljoin(url, html.unescape(href)), ""))
    return out


def lire(c):
    url = c["url_carrieres"].strip()
    u = urlparse(url)
    h, raw = u.netloc.lower(), [x for x in u.path.split("/") if x]
    if "greenhouse.io" in h and raw:
        d = get_json(f"https://boards-api.greenhouse.io/v1/boards/{raw[0]}/jobs")
        return [(j["title"], j["absolute_url"], (j.get("location") or {}).get("name", "")) for j in d.get("jobs", [])]
    if "lever.co" in h and raw:
        api = "api.eu.lever.co" if ".eu." in h else "api.lever.co"
        d = get_json(f"https://{api}/v0/postings/{raw[0]}", params={"mode": "json"})
        return [(j["text"], j["hostedUrl"], (j.get("categories") or {}).get("location", "")) for j in d]
    if "smartrecruiters.com" in h and raw:
        d = get_json(f"https://api.smartrecruiters.com/v1/companies/{raw[0]}/postings", params={"q": "stage", "limit": 100})
        return [(j["name"], f"https://jobs.smartrecruiters.com/{raw[0]}/{j['id']}", (j.get("location") or {}).get("city", ""))
                for j in d.get("content", [])]
    if h.endswith("myworkdayjobs.com"):
        site = [x for x in raw if not re.fullmatch(r"[a-z]{2}-[A-Za-z]{2}", x)]
        return workday(h, site[0]) if site else []
    if h.endswith("recruitee.com"):
        d = get_json(f"https://{h}/api/offers/")
        return [(o["title"], o["careers_url"], o.get("location", "")) for o in d.get("offers", [])]
    return lire_page(url, c["nom"])


def entreprises():
    with open("companies.csv", encoding="utf-8") as f:
        for c in csv.DictReader(f):
            if not (c.get("url_carrieres") or "").strip():
                continue
            avant = len(offres)
            try:
                for titre, url, lieu in lire(c):
                    ajouter(titre, url, lieu, c["nom"], classer(titre, c.get("activite") or "autre"))
            except Exception as e:  # une entreprise en échec ne bloque pas les autres
                print(f"{c['nom']} : erreur {e}")
                continue
            n = len(offres) - avant
            print(f"{c['nom']} : {n} offre(s) de stage" + ("  (0 : site dynamique ou mauvaise adresse ?)" if n == 0 else ""))
            time.sleep(1)


def lien_vivant(o):
    try:
        r = requests.get(o["url"], headers=UA, timeout=20, stream=True, allow_redirects=True)
        r.close()
        return r.status_code not in (404, 410)
    except requests.RequestException:
        return False


def main():
    entreprises()
    liste = list(offres.values())
    with ThreadPoolExecutor(8) as ex:
        vivants = list(ex.map(lien_vivant, liste))
    maintenant = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    gardees = [dict(o, checked=maintenant) for o, ok in zip(liste, vivants) if ok]
    os.makedirs("docs", exist_ok=True)
    with open("docs/offers.json", "w", encoding="utf-8") as f:
        json.dump({"updated": maintenant, "offers": gardees}, f, ensure_ascii=False, indent=1)
    print(f"{len(liste)} offres trouvées, {len(gardees)} avec un lien valide")


if __name__ == "__main__":
    main()
