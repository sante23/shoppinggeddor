#!/usr/bin/env python3
"""Riconosce e carica gli export del cliente per Shoppinggeddor.

Uso:
  python load_reports.py --work WORKDIR file1.csv file2.csv ...

Riconosce da solo:
  - export Google Ads (riga 1 titolo, riga 2 intervallo date, riga 3 intestazioni):
      * report prodotti  -> colonne Item ID / ID articolo
      * termini di ricerca -> colonna Search term / Termine di ricerca
  - export vendite e-commerce per brand x tipo prodotto (es. Shopify "Articoli venduti"):
      colonne brand/venditore, tipo prodotto, vendite totali, articoli netti

Scarta i file duplicati (stesso contenuto). Scrive in WORKDIR/data:
  products_<periodo>.pkl, search_<periodo>.pkl, sales_<periodo>.pkl, inventory.json
dove <periodo> e' "current" (intervallo piu' recente) o "ly" (piu' vecchio).
Ogni riga Google Ads ottiene le colonne normalizzate: impr, clicks, cost, conv, value.
"""
import argparse, hashlib, json, os, re, sys
from datetime import date
import pandas as pd

MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"])}
MONTHS.update({m: i + 1 for i, m in enumerate(
    ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"])})
SHORT = {k[:3]: v for k, v in list(MONTHS.items())}
MONTHS.update(SHORT)

COLS = {
    "term": ["search term", "termine di ricerca", "termini di ricerca"],
    "item_id": ["item id", "id articolo", "id prodotto"],
    "brand": ["brand", "marca"],
    "title": ["product title", "titolo prodotto", "titolo del prodotto"],
    "ptype": ["product type (1st level)", "tipo di prodotto (1° livello)", "tipo di prodotto (1 livello)", "product type"],
    "impr": ["impr.", "impressions", "impressioni", "impr"],
    "clicks": ["clicks", "clic", "click"],
    "cost": ["cost", "costo"],
    "cpa": ["cost / conv.", "cost/conv.", "costo/conv.", "costo / conv."],
    "roas": ["conv. value / cost", "conv. value/cost", "valore conv./costo", "valore conv. / costo"],
    "conv": ["conversions", "conversioni", "conv."],
    "value": ["conv. value", "valore conv.", "conversion value", "valore conversioni"],
}
SALES_COLS = {
    "brand": ["venditore del prodotto", "product vendor", "vendor", "brand", "fornitore"],
    "ptype": ["tipo di prodotto", "product type"],
    "sales": ["vendite totali", "total sales", "vendite nette", "net sales"],
    "items": ["articoli venduti netti", "net items sold", "articoli venduti", "quantity"],
    "returns": ["storni vendite totali", "returns", "resi"],
    "orders": ["ordini", "orders"],
}


def norm(s):
    return re.sub(r"\s+", " ", str(s).strip().lower())


def pick(cols, cands):
    lc = {norm(c): c for c in cols}
    for c in cands:
        if c in lc:
            return lc[c]
    return None


def parse_date(s):
    s = norm(s).replace(",", "")
    m = re.match(r"([a-zà-ù]+)\.? (\d{1,2}) (\d{4})", s)          # November 14 2026
    if m and m.group(1)[:3] in MONTHS:
        return date(int(m.group(3)), MONTHS[m.group(1)[:3]], int(m.group(2)))
    m = re.match(r"(\d{1,2}) ([a-zà-ù]+)\.? (\d{4})", s)          # 14 nov 2026
    if m and m.group(2)[:3] in MONTHS:
        return date(int(m.group(3)), MONTHS[m.group(2)[:3]], int(m.group(1)))
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s)
    if m:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    return None


def parse_range(line):
    line = line.strip().strip('"')
    parts = re.split(r"\s+[-–]\s+|_-_", line)
    if len(parts) == 2:
        a, b = parse_date(parts[0]), parse_date(parts[1])
        if a and b:
            return a, b
    return None


def italian_numbers(series):
    """True se i numeri usano la virgola decimale (1.234,50), come negli export in italiano."""
    s = series.dropna().astype(str).str.strip()
    return bool(s.str.contains(r",\d{1,2}$").any() and not s.str.contains(r"\.\d{1,2}$").any())


def num(series, it=False):
    s = series.astype(str).str.replace("%", "", regex=False).str.replace("--", "0", regex=False).str.strip()
    s = s.str.replace(".", "", regex=False).str.replace(",", ".", regex=False) if it else s.str.replace(",", "", regex=False)
    return pd.to_numeric(s, errors="coerce").fillna(0)


def load_ads(path, head):
    df = pd.read_csv(path, skiprows=2, dtype=str)
    cols = df.columns
    out = pd.DataFrame()
    kind = "search" if pick(cols, COLS["term"]) else ("products" if pick(cols, COLS["item_id"]) else None)
    if not kind:
        return None, None
    for k in ["term", "item_id", "brand", "title", "ptype"]:
        c = pick(cols, COLS[k])
        if c:
            out[k] = df[c].astype(str).str.strip()
    ccost = pick(cols, COLS["cost"])
    it = italian_numbers(df[ccost]) if ccost else False
    for k in ["impr", "clicks", "cost"]:
        c = pick(cols, COLS[k])
        out[k] = num(df[c], it) if c else 0.0
    cconv, cval = pick(cols, COLS["conv"]), pick(cols, COLS["value"])
    ccpa, croas = pick(cols, COLS["cpa"]), pick(cols, COLS["roas"])
    if cconv:
        out["conv"] = num(df[cconv], it)
    elif ccpa:
        cpa = num(df[ccpa], it); out["conv"] = (out["cost"] / cpa.where(cpa > 0)).fillna(0)
    else:
        out["conv"] = 0.0
    if cval:
        out["value"] = num(df[cval], it)
    elif croas:
        out["value"] = out["cost"] * num(df[croas], it)
    else:
        out["value"] = 0.0
    if "term" in out:
        out = out[out["term"].str.len() > 0]
        out["term"] = out["term"].str.lower()
    return kind, out


def load_sales(path):
    df = pd.read_csv(path, dtype=str)
    cols = df.columns
    b, t, s = pick(cols, SALES_COLS["brand"]), pick(cols, SALES_COLS["ptype"]), pick(cols, SALES_COLS["sales"])
    if not (b and t and s):
        return None
    it = italian_numbers(df[s])
    out = pd.DataFrame({"brand": df[b].str.strip(), "ptype": df[t].str.strip(), "sales": num(df[s], it)})
    for k in ["items", "returns", "orders"]:
        c = pick(cols, SALES_COLS[k])
        out[k] = num(df[c], it) if c else 0.0
    return out[out["brand"].notna() & (out["brand"] != "nan")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("files", nargs="+")
    a = ap.parse_args()
    os.makedirs(os.path.join(a.work, "data"), exist_ok=True)
    seen, found = {}, []
    for f in a.files:
        h = hashlib.md5(open(f, "rb").read()).hexdigest()
        if h in seen:
            print(f"DUPLICATO, ignorato: {os.path.basename(f)} (uguale a {os.path.basename(seen[h])})")
            continue
        seen[h] = f
        with open(f, encoding="utf-8-sig", errors="replace") as fh:
            head = [fh.readline() for _ in range(3)]
        rng = parse_range(head[1]) if len(head) > 1 else None
        entry = {"file": os.path.basename(f)}
        if rng:
            kind, df = load_ads(f, head)
            if kind is None:
                print(f"NON RICONOSCIUTO (Google Ads senza colonne note): {f}"); continue
        else:
            df = load_sales(f); kind = "sales" if df is not None else None
            m = re.search(r"(\d{4}-\d{2}-\d{2})\s*_?-_?\s*(\d{4}-\d{2}-\d{2})", os.path.basename(f))
            rng = (parse_date(m.group(1)), parse_date(m.group(2))) if m else None
            if kind is None:
                print(f"NON RICONOSCIUTO: {f}"); continue
        entry.update(kind=kind, start=str(rng[0]) if rng else None, end=str(rng[1]) if rng else None,
                     days=((rng[1] - rng[0]).days + 1) if rng else None, rows=int(len(df)))
        if kind == "sales":
            entry["sales_total"] = round(float(df["sales"].sum()), 2)
        else:
            entry.update(cost=round(float(df.cost.sum()), 2), value=round(float(df.value.sum()), 2),
                         conv=round(float(df.conv.sum()), 1), clicks=int(df.clicks.sum()), impr=int(df.impr.sum()))
        entry["_df"] = df
        found.append(entry)
    # assegna periodi: per ogni tipo, il piu' recente = current, gli altri = ly
    inv = []
    for kind in ["products", "search", "sales"]:
        items = sorted([e for e in found if e["kind"] == kind], key=lambda e: e["end"] or "", reverse=True)
        for i, e in enumerate(items):
            e["period"] = "current" if i == 0 else ("ly" if i == 1 else f"old{i}")
            e["_df"].to_pickle(os.path.join(a.work, "data", f"{kind}_{e['period']}.pkl"))
            inv.append({k: v for k, v in e.items() if k != "_df"})
    json.dump(inv, open(os.path.join(a.work, "data", "inventory.json"), "w"), indent=1, default=str)
    for e in inv:
        print(json.dumps(e, ensure_ascii=False))
    kinds = {(e["kind"], e["period"]) for e in inv}
    for need in [("products", "current"), ("search", "current"), ("sales", "current"), ("products", "ly"), ("search", "ly")]:
        if need not in kinds:
            print(f"MANCA: {need[0]} periodo {need[1]}")


if __name__ == "__main__":
    main()
