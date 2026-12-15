#!/usr/bin/env python3
"""Rilegge i CSV come li leggerebbe Google Ads Editor e controlla che non ci siano righe ambigue, orfane o fuori limite.

Uso:
  python check_import.py FILE.csv [FILE2.csv] [--xlsx ORIGINALE.xlsx] [--riferimento EXPORT_DI_EDITOR.csv]

--xlsx         confronta keyword, negative e testi con l'Excel di partenza (nessuno perso, nessuno cambiato)
--riferimento  un export vero di Editor (Account > Esporta): confronta nomi di colonna e valori con la versione
               installata dall'utente. E' la prova piu' forte che si puo' avere senza aprire Editor.

Non condivide codice con convert.py di proposito: deve poter scoprire i suoi sbagli.
"""
import argparse, csv, re, sys, unicodedata
from collections import Counter

ENUM = ["Campaign Type", "Networks", "Budget type", "EU political ads", "Bid Strategy Type", "Targeting method", "Exclusion method",
        "AI Max", "Text customization", "Final URL expansion", "Campaign Status", "Ad Group Status", "Criterion Type", "Ad type", "Status"]
CRIT = {f"{p}{m}" for p in ("", "Negative ", "Campaign Negative ") for m in ("Broad", "Phrase", "Exact")}
w = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in re.sub(r"\{key ?word:([^}]*)\}", r"\1", s, flags=re.I))
hn = lambda s: re.sub(r"[\s_]+", "", s).lower()           # Editor ignora maiuscole e spazi nelle intestazioni


def read(path):
    raw = open(path, "rb").read()
    enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    txt = raw.decode(enc); first = txt.split("\n", 1)[0]
    rows = list(csv.reader(txt.splitlines(), delimiter="\t" if first.count("\t") >= first.count(",") else ","))
    return enc, [h.strip() for h in rows[0]], rows[1:]


def tipo(d):
    """Una riga = un solo elemento: se due firme valgono insieme, Editor non saprebbe cosa creare."""
    t = []
    if d.get("Campaign Type"): t.append("campagna")
    if d.get("Location") or d.get("ID"): t.append("localita")
    if d.get("Ad Group Status") and not d.get("Keyword"): t.append("gruppo")
    if d.get("Keyword"): t.append("negativa" if "Negative" in d.get("Criterion Type", "") else "keyword")
    if d.get("Headline 1") or d.get("Ad type"): t.append("annuncio")
    if d.get("Link Text"): t.append("sitelink")
    if d.get("Callout text"): t.append("callout")
    if d.get("Header"): t.append("snippet")
    return t


def main():
    p = argparse.ArgumentParser(); p.add_argument("csv", nargs="+"); p.add_argument("--xlsx"); p.add_argument("--riferimento")
    p.add_argument("--colonna", action="append", default=[], help="le stesse rinomine passate a convert.py")
    a = p.parse_args(); orig = {y: x for x, y in (c.split("=", 1) for c in a.colonna)}; bad, note, tot = [], [], Counter(); R = []
    for path in a.csv:
        enc, H, rows = read(path); H = [orig.get(h, h) for h in H]; n = path.rsplit("/", 1)[-1]
        if len({hn(h) for h in H}) != len(H): bad.append(f"{n}: intestazioni ripetute")
        for i, r in enumerate(rows, 2):
            if len(r) != len(H): bad.append(f"{n} riga {i}: {len(r)} celle invece di {len(H)}"); continue
            d = {h: v for h, v in zip(H, r) if v}; t = tipo(d); d["_f"], d["_i"], d["_H"] = n, i, H
            if len(t) != 1: bad.append(f"{n} riga {i}: tipo di riga ambiguo {t or 'vuoto'}"); continue
            d["_t"] = t[0]; tot[t[0]] += 1; R.append(d)
            for h, v in zip(H, r):
                if v != v.strip() or re.search(r"[\r\n\t �]", v) or v.startswith(("=", "#")): bad.append(f"{n} riga {i}, {h}: testo sporco o formula '{v[:40]}'")
        print(f"{n}: {enc}, {len(H)} colonne, {len(rows)} righe")
    conti = {d.get("Account", "") for d in R}
    if conti == {""}: note_acc = "senza colonna Account: Editor puo' rifiutare il file"
    else:
        note_acc = f"account {', '.join(sorted(conti - {''}))} su {sum('Account' in d for d in R)} righe su {len(R)}"
        for d in R:
            x = d.get("Account", "")
            if not re.fullmatch(r"\d{3}-\d{3}-\d{4}", x): bad.append(f"{d['_f']} riga {d['_i']}: ID account '{x}', serve 123-456-7890")
            if d["_H"][0] != "Account": bad.append(f"{d['_f']}: la colonna Account non e' la prima"); break
        if len(conti - {""}) > 1: bad.append(f"Account diversi nei file: {sorted(conti)}")
    print(f"Colonna Account: {note_acc}")
    by = lambda t: [d for d in R if d["_t"] == t]; L = lambda d: f"{d['_f']} riga {d['_i']}"
    camp = {d["Campaign"] for d in by("campagna")}; gr = {(d["Campaign"], d["Ad Group"]) for d in by("gruppo")}
    for d in by("campagna"):
        if not re.fullmatch(r"\d+(\.\d{2})?", d.get("Budget", "")) or float(d["Budget"]) <= 0: bad.append(f"{L(d)}: budget '{d.get('Budget')}'")
        for k in ("EU political ads", "Bid Strategy Type", "Networks", "AI Max", "Text customization", "Final URL expansion"):
            if not d.get(k): bad.append(f"{L(d)}: manca {k}, Editor metterebbe il suo valore predefinito")
        if d["Campaign"] not in {x["Campaign"] for x in by("localita")}: bad.append(f"{L(d)}: campagna senza localita'")
    OFF = ("Max CPC", "Max CPM", "Target CPA", "Max CPV", "Target CPV", "Target CPM"); con = [d for d in by("gruppo") if any(d.get(k) for k in OFF)]
    for d in R:
        if d["_t"] != "gruppo" and any(d.get(k) for k in OFF): bad.append(f"{L(d)}: offerta su una riga che non e' un gruppo")
    for d in con:
        for k in OFF:
            if not re.fullmatch(r"[1-9]\d*", d.get(k, "")): bad.append(f"{L(d)}: {k} '{d.get(k, '')}', serve un numero intero da 1 in su")
    if con and len(con) < len(by("gruppo")): bad.append(f"Offerte compilate solo su {len(con)} gruppi su {len(by('gruppo'))}")
    if by("gruppo"): print(f"Offerte dei gruppi: {len(con)} compilate su {len(by('gruppo'))}")
    for d in by("localita"):
        if not d.get("ID", "").isdigit(): bad.append(f"{L(d)}: ID localita' non numerico")
    for d in R:
        if camp and d["_t"] in ("localita", "gruppo", "keyword", "annuncio", "negativa") and d.get("Campaign") not in camp: bad.append(f"{L(d)}: campagna inesistente '{d.get('Campaign')}'")
        if d["_t"] in ("keyword", "annuncio") and (d.get("Campaign"), d.get("Ad Group")) not in gr: bad.append(f"{L(d)}: gruppo inesistente '{d.get('Ad Group')}'")
        if d["_t"] in ("keyword", "negativa"):
            ct = d.get("Criterion Type", "")
            if ct not in CRIT: bad.append(f"{L(d)}: Criterion Type '{ct}'")
            if ct.startswith("Campaign") == bool(d.get("Ad Group")): bad.append(f"{L(d)}: livello della keyword incoerente ({ct}, gruppo '{d.get('Ad Group', '')}')")
            if d.get("Ad Group") and (d["Campaign"], d["Ad Group"]) not in gr: bad.append(f"{L(d)}: gruppo inesistente '{d['Ad Group']}'")
        if d["_t"] == "annuncio":
            hs = [d[f"Headline {i}"] for i in range(1, 16) if d.get(f"Headline {i}")]; ds = [d[f"Description {i}"] for i in range(1, 5) if d.get(f"Description {i}")]
            if len(hs) < 3 or len(ds) < 2 or any(w(x) > 30 for x in hs) or any(w(x) > 90 for x in ds) or any(w(d.get(f"Path {i}", "")) > 15 for i in (1, 2)): bad.append(f"{L(d)}: annuncio fuori limite")
            if len({x.lower() for x in hs}) < len(hs) or len({x.lower() for x in ds}) < len(ds): bad.append(f"{L(d)}: testi ripetuti")
        if d["_t"] in ("annuncio", "sitelink") and not d.get("Final URL", "").startswith("http"): bad.append(f"{L(d)}: URL mancante")
        if d["_t"] == "sitelink" and (w(d["Link Text"]) > 25 or any(w(d.get(f"Description Line {i}", "")) > 35 for i in (1, 2))): bad.append(f"{L(d)}: sitelink fuori limite")
        if d["_t"] == "callout" and w(d["Callout text"]) > 25: bad.append(f"{L(d)}: callout fuori limite")
        if d["_t"] == "snippet" and not 3 <= len(d.get("Snippet Values", "").split(";")) <= 10: bad.append(f"{L(d)}: snippet fuori limite")
    for k, n in Counter((d["_t"], d.get("Campaign"), d.get("Ad Group"), d["Keyword"].lower(), d["Criterion Type"]) for d in R if d.get("Keyword")).items():
        if n > 1: bad.append(f"Riga doppia: {k}")

    if a.xlsx:
        from openpyxl import load_workbook
        wb = load_workbook(a.xlsx, data_only=True); s = lambda v: re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(v if v is not None else ""))).strip()
        def tab(n):
            it = wb[n].iter_rows(values_only=True); h = [s(x) for x in next(it)]
            return [dict(zip(h, map(s, r))) for r in it]
        strip = lambda k: k.strip('"[]“”').lower()
        for foglio, tp in (("Keyword", "keyword"), ("Negative", "negativa")):
            if foglio in wb.sheetnames:
                X = {(r["Campaign"], r["Ad group"], strip(r["Keyword"])) for r in tab(foglio) if r.get("Keyword") and r["Campaign"] in camp}
                C = {(d["Campaign"], d.get("Ad Group", ""), d["Keyword"].lower()) for d in by(tp)}
                if X != C: bad.append(f"{foglio}: {len(X - C)} perse, {len(C - X)} in piu' rispetto all'Excel: {list(X ^ C)[:3]}")
                else: print(f"{foglio}: {len(X)} su {len(X)} uguali all'Excel")
        if "Titoli e descrizioni" in wb.sheetnames:
            X = Counter((r["Campagna"], r["Ad group"], r["Testo"]) for r in tab("Titoli e descrizioni") if r.get("Testo"))
            C = Counter((d["Campaign"], d["Ad Group"], v) for d in by("annuncio") for k, v in d.items() if re.fullmatch(r"(Headline|Description) \d+", k))
            if X != C: bad.append(f"Testi annunci diversi dall'Excel: {list(((X - C) + (C - X)))[:3]}")
            else: print(f"Testi annunci: {sum(X.values())} su {sum(X.values())} uguali all'Excel")

    if a.riferimento:
        _, H, rows = read(a.riferimento); ref = {hn(h): i for i, h in enumerate(H)}; nostri = {h for d in R for h in d["_H"]}
        nuovo = {y: x for x, y in orig.items()}; manca = [h for h in nostri if hn(nuovo.get(h, h)) not in ref]
        serie = sorted({re.sub(r" \d+( position)?$", "", h) for h in manca if re.match(r"(Headline|Description|Path) \d", h)})
        for h in sorted(h for h in manca if not re.match(r"(Headline|Description|Path) \d", h)): note.append(f"La colonna '{h}' non c'e' nell'export: cerca li' il nome giusto e usa --colonna")
        if serie: note.append(f"Nell'export mancano colonne {', '.join(serie)}: probabilmente non contiene annunci adattabili della rete di ricerca")
        for h in ENUM:
            c = hn(nuovo.get(h, h))
            if c not in ref: continue
            sep = lambda v: {x.strip().lower() for x in (v.split(";") if h == "Networks" else [v])} - {""}
            veri = {r[ref[c]].strip() for r in rows if len(r) > ref[c]} - {""}; noti = set().union(*map(sep, veri)) if veri else set()
            for v in sorted({d[h] for d in R if d.get(h)}):
                if veri and not sep(v) <= noti: note.append(f"{h}: usiamo '{v}', nell'export si vede {sorted(veri)[:6]}. Se e' solo un altro valore possibile va bene, se e' un altro modo di scriverlo usa --valore")
        print(f"\nConfronto con {a.riferimento}: " + ("nessuna differenza" if not note else "")); [print("  ?", x) for x in note]

    print("\nElementi:", ", ".join(f"{k} {v}" for k, v in tot.items()))
    if bad: print(f"\nPROBLEMI: {len(bad)}"); [print("  -", x) for x in bad[:40]]; sys.exit(1)
    print("CONTROLLO SUPERATO: ogni riga e' un solo elemento, nessun riferimento orfano, limiti rispettati.")


if __name__ == "__main__":
    main()
