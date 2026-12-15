#!/usr/bin/env python3
"""Controlla plan.json prima di costruire l'Excel.

Uso:
  python validate_plan.py --plan plan.json [--sitemap WORKDIR/sitemap_slugs.txt]

Controlla per ogni ad group: 15 titoli <= 30 caratteri, 4 descrizioni <= 90, niente "!" nei titoli,
niente titoli doppi, percorsi <= 15, keyword doppie, URL presenti nella sitemap (slug delle collection),
frasi vietate (plan.banned_phrases, es. promesse non verificate sul sito).
Esce con codice 1 se trova errori.
"""
import argparse, json, re, sys

H_N, D_N, H_MAX, D_MAX, P_MAX = 15, 4, 30, 90, 15


def url_of(domain, slug):
    domain = domain.rstrip("/")
    if slug.startswith("http"):
        return slug
    if slug == "":
        return domain + "/"
    if "/" in slug:
        return f"{domain}/{slug.lstrip('/')}"
    return f"{domain}/collections/{slug}"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", required=True); ap.add_argument("--sitemap")
    a = ap.parse_args()
    plan = json.load(open(a.plan)); err, warn = [], []
    slugs = None
    if a.sitemap:
        slugs = set()
        for line in open(a.sitemap):
            line = line.strip().rstrip("/")
            if line:
                slugs.add(line.split("/collections/")[-1] if "/collections/" in line else line.split("/")[-1] if line.startswith("http") else line)
    banned = [re.compile(b, re.I) for b in plan.get("banned_phrases", [])]
    for kind in ["brand_groups", "category_groups"]:
        kw_seen = {}
        for g in plan.get(kind, []):
            n = g["name"]; H = [h[0] for h in g.get("headlines", [])]; D = [d[0] for d in g.get("descriptions", [])]
            if len(H) != H_N: err.append(f"{n}: {len(H)} titoli invece di {H_N}")
            if len(D) != D_N: err.append(f"{n}: {len(D)} descrizioni invece di {D_N}")
            for h in H:
                if len(h) > H_MAX: err.append(f"{n}: titolo di {len(h)} caratteri: '{h}'")
                if "!" in h: err.append(f"{n}: '!' non ammesso nei titoli: '{h}'")
            for d in D:
                if len(d) > D_MAX: err.append(f"{n}: descrizione di {len(d)} caratteri: '{d}'")
                if d.count("!") > 1: err.append(f"{n}: piu' di un '!' nella descrizione")
            if len({h.lower() for h in H}) != len(H): err.append(f"{n}: titoli duplicati")
            for t in H + D:
                for b in banned:
                    if b.search(t): err.append(f"{n}: frase vietata '{b.pattern}' in '{t}'")
                if re.search(r"[★☆✓✔→•©®™]", t): err.append(f"{n}: simbolo non ammesso in '{t}'")
            for p in ("path1", "path2"):
                if len(g.get(p, "")) > P_MAX: err.append(f"{n}: {p} oltre {P_MAX} caratteri")
            if not g.get("keywords"): err.append(f"{n}: nessuna keyword")
            for k, s in g.get("keywords", []):
                if k in kw_seen: warn.append(f"keyword '{k}' in due ad group: {kw_seen[k]} e {n}")
                kw_seen[k] = n
                if slugs is not None and s and "/" not in s and not s.startswith("http") and s not in slugs:
                    err.append(f"{n}: slug '{s}' (keyword '{k}') non trovato nella sitemap")
            s = g.get("slug", "")
            if slugs is not None and s and "/" not in s and not s.startswith("http") and s not in slugs:
                err.append(f"{n}: slug annuncio '{s}' non trovato nella sitemap")
            seas = sum(1 for h in g.get("headlines", []) if len(h) > 1 and h[1])
            if seas > 3: warn.append(f"{n}: {seas} titoli stagionali, rischi un annuncio vuoto quando li togli")
    for w in warn: print("ATTENZIONE:", w)
    for e in err: print("ERRORE:", e)
    n_groups = len(plan.get("brand_groups", [])) + len(plan.get("category_groups", []))
    print(f"\n{n_groups} ad group controllati, {len(err)} errori, {len(warn)} avvisi.")
    sys.exit(1 if err else 0)


if __name__ == "__main__":
    main()
