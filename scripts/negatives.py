#!/usr/bin/env python3
"""Negative per Shoppinggeddor: costruisce le liste finali, cerca conflitti e misura l'impatto storico.

Uso:
  python negatives.py --work WORKDIR --plan plan.json --base references/negative_lists_it.json

Dal plan (chiave "negatives"):
  use_base        true/false  usa le 8 liste base
  add             {nome lista: [voci]}       voci aggiunte (anche liste nuove, valgono su entrambe le campagne)
  remove          [voci]                      voci tolte da qualsiasi lista (es. una citta' che e' anche un nome prodotto)
  category_only   {nome lista: [voci]}       solo campagna Categorie (concorrenti, smistamento verso Brand)
Negative di ad group: campo "negatives" di ogni gruppo.

Scrive WORKDIR/negatives_final.json e WORKDIR/neg_impact.csv.
Esce con codice 1 se una negativa blocca una keyword del piano (conflitto).
"""
import argparse, json, os, re, sys
import pandas as pd


def norm(t):
    return re.sub(r"[\-_/']", " ", str(t).lower()).strip()


def rx(words):
    words = [norm(w) for w in words if str(w).strip()]
    if not words:
        return None
    return re.compile(r"(?<![\w])(?:" + "|".join(re.escape(w) for w in sorted(set(words), key=len, reverse=True)) + r")(?![\w])")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True); ap.add_argument("--plan", required=True); ap.add_argument("--base", required=True)
    a = ap.parse_args()
    plan = json.load(open(a.plan)); base = json.load(open(a.base)); cfg = plan.get("negatives", {})
    shared = {k: list(v) for k, v in base["lists"].items()} if cfg.get("use_base", True) else {}
    for k, v in cfg.get("add", {}).items():
        shared.setdefault(k, []); shared[k] += [w for w in v if w not in shared[k]]
    rem = {norm(w) for w in cfg.get("remove", [])}
    shared = {k: [w for w in v if norm(w) not in rem] for k, v in shared.items()}
    cat_only = cfg.get("category_only", {})
    final = {"shared": shared, "category_only": cat_only,
             "ad_group": {g["name"]: g.get("negatives", []) for g in plan.get("brand_groups", []) + plan.get("category_groups", [])}}
    json.dump(final, open(os.path.join(a.work, "negatives_final.json"), "w"), ensure_ascii=False, indent=1)

    # conflitti
    conflicts = []
    r_shared = rx([w for v in shared.values() for w in v])
    r_cat = rx([w for v in shared.values() for w in v] + [w for v in cat_only.values() for w in v])
    for kind, groups, r in [("Brand", plan.get("brand_groups", []), r_shared), ("Categorie", plan.get("category_groups", []), r_cat)]:
        for g in groups:
            ra = rx(g.get("negatives", []))
            for k, _ in g.get("keywords", []):
                m = r.search(norm(k)) if r else None
                if m: conflicts.append(f"[{kind}] {g['name']}: keyword '{k}' bloccata dalla negativa di campagna '{m.group(0)}'")
                m = ra.search(norm(k)) if ra else None
                if m: conflicts.append(f"[{kind}] {g['name']}: keyword '{k}' bloccata dalla negativa di ad group '{m.group(0)}'")

    # impatto storico sui termini di ricerca
    rows = []
    D = os.path.join(a.work, "data")
    for p in ["current", "ly"]:
        f = os.path.join(D, f"search_{p}.pkl")
        if not os.path.exists(f):
            continue
        s = pd.read_pickle(f); s["n"] = s.term.map(norm)
        for name, words in list(shared.items()) + [(k + " (solo Categorie)", v) for k, v in cat_only.items()]:
            r = rx(words)
            if r is None: continue
            m = s.n.str.contains(r)
            x = s[m]
            top = x[x.value > 0].sort_values("value", ascending=False).head(5)
            rows.append(dict(lista=name, periodo=p, voci=len(words), query=int(len(x)), impr=int(x.impr.sum()), clic=int(x.clicks.sum()),
                             costo=round(float(x.cost.sum()), 2), conv=round(float(x.conv.sum()), 1), valore=round(float(x.value.sum()), 2),
                             query_con_valore="; ".join(f"{t} ({v:.0f})" for t, v in zip(top.term, top.value))))
    if rows:
        pd.DataFrame(rows).to_csv(os.path.join(a.work, "neg_impact.csv"), index=False)
        print(pd.DataFrame(rows)[["lista", "periodo", "voci", "impr", "costo", "valore"]].to_string(index=False))
    if conflicts:
        print("\nCONFLITTI:"); print("\n".join(conflicts)); sys.exit(1)
    print("\nNessun conflitto tra negative e keyword.")


if __name__ == "__main__":
    main()
