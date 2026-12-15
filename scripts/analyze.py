#!/usr/bin/env python3
"""Analisi per Shoppinggeddor: vendite + Google Ads (prodotti e termini di ricerca).

Uso:
  python analyze.py --work WORKDIR --plan plan.json

Legge WORKDIR/data (da load_reports.py) e dal plan usa:
  brand_patterns         {nome brand: regex}  tutti i brand venduti (servono a separare query brand/generiche)
  category_rules         [[categoria, regex], ...]  in ordine: la prima che corrisponde vince
  brand_category_fallback {brand minuscolo nel feed: categoria}  per titoli prodotto senza parole utili
  brand_groups / category_groups (facoltativi al primo giro): per le metriche per ad group

Scrive:
  WORKDIR/explore/*.csv   tabelle per scegliere brand, categorie, keyword e negative
  WORKDIR/metrics.csv     una riga per ad group (se i gruppi sono nel plan)
  WORKDIR/totals.json     totali, quota brand vs generiche, budget di riferimento
"""
import argparse, collections, json, os, re
import pandas as pd

STOP = set("""di da a e in con per il la le lo i gli un una uomo donna bambino bambina ragazzo ragazza nero nera neri nere bianco bianca
blu rosso rossa verde grigio beige marrone rosa the of and de x taglia lungo corto lunga corta originale prezzo outlet sconto saldi
online shop sito""".split())


def rx(d):
    return {k: re.compile(v) for k, v in d.items()}


def agg(df):
    c = float(df.cost.sum()) if len(df) else 0.0
    v = float(df.value.sum()) if len(df) else 0.0
    return dict(cost=round(c, 2), value=round(v, 2), roas=round(v / c, 2) if c else None,
                conv=round(float(df.conv.sum()), 1) if len(df) else 0.0,
                clicks=int(df.clicks.sum()) if len(df) else 0, impr=int(df.impr.sum()) if len(df) else 0)


def table(df, key):
    g = df.groupby(key).agg(impr=("impr", "sum"), clicks=("clicks", "sum"), cost=("cost", "sum"), conv=("conv", "sum"), value=("value", "sum"))
    g["roas"] = (g.value / g.cost).round(2)
    return g.sort_values("value", ascending=False).round(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--plan", required=True)
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    D = os.path.join(a.work, "data"); E = os.path.join(a.work, "explore"); os.makedirs(E, exist_ok=True)
    inv = json.load(open(os.path.join(D, "inventory.json")))
    days = {(e["kind"], e["period"]): e["days"] for e in inv}
    load = lambda k, p: pd.read_pickle(os.path.join(D, f"{k}_{p}.pkl")) if os.path.exists(os.path.join(D, f"{k}_{p}.pkl")) else None

    BP = rx(plan.get("brand_patterns", {}))
    CR = [(c, re.compile(r)) for c, r in plan.get("category_rules", [])]
    FB = {k.lower(): v for k, v in plan.get("brand_category_fallback", {}).items()}

    def brand_of(t):
        t = re.sub(r"[\-_/]", " ", str(t).lower())
        for k, r in BP.items():
            if r.search(t):
                return k
        return None

    def cat_of(t, b=None):
        t = str(t).lower()
        for c, r in CR:
            if r.search(t):
                return c
        return FB.get(str(b).lower().strip(), "Altro") if b is not None else "Altro"

    S, P = {}, {}
    for p in ["current", "ly"]:
        s = load("search", p)
        if s is not None:
            s["brand_tag"] = s.term.map(brand_of); s["cat"] = s.term.map(cat_of)
            s.to_pickle(os.path.join(D, f"search_{p}_tagged.pkl")); S[p] = s
            table(s.assign(b=s.brand_tag.fillna("(generica)")), "b").to_csv(os.path.join(E, f"search_by_brand_{p}.csv"))
            gen = s[s.brand_tag.isna()]
            table(gen, "cat").to_csv(os.path.join(E, f"generic_by_cat_{p}.csv"))
            gen.sort_values("impr", ascending=False).head(300)[["term", "impr", "clicks", "cost", "conv", "value"]].to_csv(os.path.join(E, f"top_generic_{p}.csv"), index=False)
        pr = load("products", p)
        if pr is not None:
            pr["bl"] = pr.get("brand", pd.Series([""] * len(pr))).str.lower().str.strip()
            pt = pr["ptype"].str.lower().str.strip() if "ptype" in pr else pd.Series(["--"] * len(pr))
            pr["cat"] = [cat_of(t, b) for t, b in zip(pr.get("title", pd.Series([""] * len(pr))), pr["bl"])]
            pr.to_pickle(os.path.join(D, f"products_{p}_tagged.pkl")); P[p] = pr
            table(pr, "bl").to_csv(os.path.join(E, f"ads_by_brand_{p}.csv"))
            table(pr, "cat").to_csv(os.path.join(E, f"ads_by_cat_{p}.csv"))
    # top query per brand e token delle generiche (per keyword e negative)
    if S:
        allq = pd.concat([s.assign(periodo=p) for p, s in S.items()])
        rows = []
        for b, g in allq[allq.brand_tag.notna()].groupby("brand_tag"):
            t = g.groupby("term").agg(impr=("impr", "sum"), clicks=("clicks", "sum"), value=("value", "sum")).sort_values("impr", ascending=False).head(40)
            for term, r in t.iterrows():
                rows.append(dict(brand=b, term=term, impr=int(r.impr), clicks=int(r.clicks), value=round(r.value, 2)))
        pd.DataFrame(rows).to_csv(os.path.join(E, "top_queries_brand.csv"), index=False)
        cnt, cost = collections.Counter(), collections.Counter()
        for t, i, c in zip(allq[allq.brand_tag.isna()].term, allq[allq.brand_tag.isna()].impr, allq[allq.brand_tag.isna()].cost):
            for w in set(re.findall(r"[a-z0-9]+", t)):
                if w not in STOP and len(w) > 2:
                    cnt[w] += i; cost[w] += c
        pd.DataFrame([dict(token=w, impr=n, cost=round(cost[w], 2)) for w, n in cnt.most_common(300)]).to_csv(os.path.join(E, "generic_tokens.csv"), index=False)
    sales = load("sales", "current")
    if sales is not None:
        sales.groupby("brand")[["sales", "items", "returns", "orders"]].sum().sort_values("sales", ascending=False).to_csv(os.path.join(E, "sales_by_brand.csv"))
        sales.groupby("ptype")[["sales", "items", "returns", "orders"]].sum().sort_values("sales", ascending=False).to_csv(os.path.join(E, "sales_by_type.csv"))

    # metriche per ad group
    rows = []
    for kind, groups in [("Brand", plan.get("brand_groups", [])), ("Categorie", plan.get("category_groups", []))]:
        for g in groups:
            r = dict(campagna=kind, ad_group=g["name"])
            if sales is not None:
                sb = sales[sales.brand.isin(g.get("sales_names", []))] if kind == "Brand" else sales[sales.ptype.isin(g.get("sales_types", []))]
                r.update(vendite_current=round(float(sb.sales.sum()), 2), articoli_current=int(sb["items"].sum()))
            for p in ["current", "ly"]:
                if p in P:
                    pr = P[p]
                    sel = pr[pr.bl.isin([x.lower() for x in g.get("ads_names", [])])] if kind == "Brand" else pr[pr.cat == g.get("ads_category", g["name"])]
                    r.update({f"shop_{p}_{k}": v for k, v in agg(sel).items()})
                if p in S:
                    s = S[p]
                    sel = s[s.brand_tag == g.get("pattern_key", g["name"])] if kind == "Brand" else s[s.brand_tag.isna() & (s.cat == g.get("ads_category", g["name"]))]
                    r.update({f"q_{p}_{k}": v for k, v in agg(sel).items()})
            rows.append(r)
    if rows:
        pd.DataFrame(rows).to_csv(os.path.join(a.work, "metrics.csv"), index=False)

    tot = {"days": {f"{k}_{p}": d for (k, p), d in days.items()}}
    if sales is not None:
        tot["sales_current"] = round(float(sales.sales.sum()), 2); tot["items_current"] = int(sales["items"].sum())
    for p, pr in P.items():
        tot[f"products_{p}"] = agg(pr)
    for p, s in S.items():
        tot[f"search_{p}"] = agg(s); tot[f"search_{p}_brand"] = agg(s[s.brand_tag.notna()]); tot[f"search_{p}_generic"] = agg(s[s.brand_tag.isna()])
        b, al = tot[f"search_{p}_brand"]["value"], tot[f"search_{p}"]["value"]
        tot[f"search_{p}_brand_value_share"] = round(b / al, 3) if al else None
    if rows and "current" in S:
        m = pd.DataFrame(rows); d = days.get(("search", "current")) or 30
        tot["budget_ref_brand_per_day"] = round(m[m.campagna == "Brand"].get("q_current_cost", pd.Series([0])).sum() / d, 0)
        tot["budget_ref_category_per_day"] = round(m[m.campagna == "Categorie"].get("q_current_cost", pd.Series([0])).sum() / d, 0)
        if sales is not None:
            tot["coverage_brand_sales"] = round(m[m.campagna == "Brand"].get("vendite_current", pd.Series([0])).sum(), 2)
            tot["coverage_category_sales"] = round(m[m.campagna == "Categorie"].get("vendite_current", pd.Series([0])).sum(), 2)
    json.dump(tot, open(os.path.join(a.work, "totals.json"), "w"), indent=1)
    print(json.dumps(tot, indent=1, ensure_ascii=False))
    print("Tabelle in", E)


if __name__ == "__main__":
    main()
