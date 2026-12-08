#!/usr/bin/env python3
"""Cherche le site carrières lisible (Workday, Greenhouse, Lever, SmartRecruiters, Recruitee)
des entreprises de companies.csv qui n'ont pas encore d'adresse, et remplit la colonne url_carrieres."""
import csv, re, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
import requests

UA = {"User-Agent": "Mozilla/5.0 (suivi-stage personnel)"}
# Adresses probables, écrites de mémoire : elles sont testées comme les autres et écartées si elles échouent.
INDICES = {
    "L'Oréal": "https://loreal.wd3.myworkdayjobs.com/loreal",
    "Airbus": "https://ag.wd3.myworkdayjobs.com/Airbus",
    "Nestlé France": "https://nestle.wd3.myworkdayjobs.com/nestlecareers",
    "Dassault Systèmes": "https://3ds.wd3.myworkdayjobs.com/EXTERNALCAREERSITE",
    "TotalEnergies": "https://totalenergies.wd3.myworkdayjobs.com/TotalEnergies_careers",
    "Mondelez France": "https://mdlz.wd3.myworkdayjobs.com/External",
}
SITES = ["Careers", "External", "ExternalCareerSite", "{C}Careers", "{C}_Careers", "{C}", "{s}"]


def slugs(nom):
    s = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode().lower()
    mots = re.sub(r"[^a-z0-9 ]", "", s).split()
    sans = [m for m in mots if m not in ("france", "group", "groupe")] or mots
    out = ["".join(sans), "".join(mots), sans[0] if sans and len(sans[0]) >= 4 else ""]
    return [x for x in dict.fromkeys(out) if x]


def workday_ok(host, site):
    try:
        r = requests.post(f"https://{host}/wday/cxs/{host.split('.')[0]}/{site}/jobs", headers=UA, timeout=12,
                          json={"appliedFacets": {}, "limit": 1, "offset": 0, "searchText": ""})
        return r.status_code == 200 and "total" in r.json()
    except Exception:
        return False


def json_ok(url, test):
    try:
        r = requests.get(url, headers=UA, timeout=12)
        return r.status_code == 200 and test(r.json())
    except Exception:
        return False


def chercher(nom):
    if nom in INDICES:
        u = INDICES[nom].split("/")
        if workday_ok(u[2], u[3]):
            return INDICES[nom]
    for s in slugs(nom):
        for ats, url, test, adresse in [
            ("greenhouse", f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs", lambda d: bool(d.get("jobs")), f"https://boards.greenhouse.io/{s}"),
            ("lever", f"https://api.lever.co/v0/postings/{s}?mode=json", lambda d: isinstance(d, list) and len(d) > 0, f"https://jobs.lever.co/{s}"),
            ("smartrecruiters", f"https://api.smartrecruiters.com/v1/companies/{s}/postings?limit=1", lambda d: d.get("totalFound", 0) > 0, f"https://jobs.smartrecruiters.com/{s}"),
            ("recruitee", f"https://{s}.recruitee.com/api/offers/", lambda d: bool(d.get("offers")), f"https://{s}.recruitee.com"),
        ]:
            time.sleep(0.1)
            if json_ok(url, test):
                return adresse
        for wd in ("wd3", "wd1", "wd5"):
            for site in SITES:
                time.sleep(0.1)
                nom_site = site.format(C=s.capitalize(), s=s)
                if workday_ok(f"{s}.{wd}.myworkdayjobs.com", nom_site):
                    return f"https://{s}.{wd}.myworkdayjobs.com/{nom_site}"
    return ""


def main():
    with open("companies.csv", encoding="utf-8") as f:
        lignes = list(csv.DictReader(f))
    a_faire = [c for c in lignes if not (c.get("url_carrieres") or "").strip()]
    print(f"{len(a_faire)} entreprises sans adresse, recherche en cours (10 à 30 minutes)…")
    with ThreadPoolExecutor(4) as ex:
        for c, url in zip(a_faire, ex.map(lambda c: chercher(c["nom"]), a_faire)):
            if url:
                c["url_carrieres"] = url
                print(f"TROUVÉ  {c['nom']} : {url}   (à vérifier : un nom proche d'une autre entreprise est possible)")
    with open("companies.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["nom", "activite", "taille", "url_carrieres"], lineterminator="\n")
        w.writeheader()
        w.writerows(lignes)
    n = sum(1 for c in lignes if (c.get("url_carrieres") or "").strip())
    print(f"Terminé : {n} entreprises ont maintenant une adresse.")


if __name__ == "__main__":
    main()
