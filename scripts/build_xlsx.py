#!/usr/bin/env python3
"""Costruisce l'Excel di Shoppinggeddor da plan.json e dai risultati di analyze.py / negatives.py.

Uso:
  python build_xlsx.py --plan plan.json --work WORKDIR --out OUTPUT.xlsx

Fogli: Leggimi | Titoli e descrizioni | Annunci (Editor) | Keyword | Negative | Asset | Impostazioni | Dati ad group
- "Titoli e descrizioni": una riga per testo, conteggio caratteri con formula, rosso se oltre limite, giallo se stagionale.
- "Annunci (Editor)", "Keyword", "Negative": intestazioni in inglese per Google Ads Editor.
Dopo il salvataggio ricalcola le formule (scripts/recalc.py della skill xlsx, o LibreOffice).
"""
import argparse, json, os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter
from openpyxl.comments import Comment

F = "Arial"
HFONT = Font(name=F, bold=True, color="FFFFFF", size=10); HFILL = PatternFill("solid", fgColor="1F2A44")
BODY = Font(name=F, size=10); EDIT = Font(name=F, size=10, color="0000FF"); LINK = Font(name=F, size=10, color="008000")
BOLD = Font(name=F, size=10, bold=True); TITLE = Font(name=F, size=14, bold=True); NOTE = Font(name=F, size=9, italic=True)
SEAS = PatternFill("solid", fgColor="FFF4CC"); RED = PatternFill("solid", fgColor="F8D7DA")
BRD = Border(bottom=Side(style="thin", color="D9D9D9"))
NUM = '#,##0;-#,##0;"-"'


def url_of(domain, slug):
    domain = domain.rstrip("/")
    if slug.startswith("http"): return slug
    if slug == "": return domain + "/"
    if "/" in slug: return f"{domain}/{slug.lstrip('/')}"
    return f"{domain}/collections/{slug}"


def header(ws, row, cols, widths):
    for i, c in enumerate(cols, 1):
        cell = ws.cell(row=row, column=i, value=c); cell.font, cell.fill = HFONT, HFILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def put(ws, r, vals, fonts=None, fill=None):
    for i, v in enumerate(vals, 1):
        c = ws.cell(row=r, column=i, value=v); c.font = (fonts or {}).get(i, BODY); c.border = BRD
        if fill: c.fill = fill


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True); ap.add_argument("--work", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    plan = json.load(open(a.plan)); cl = plan["client"]; dom = cl["domain"]
    CB = plan.get("campaign_names", {}).get("brand", f"{cl.get('short', cl['name'])} | Search | Brand")
    CC = plan.get("campaign_names", {}).get("category", f"{cl.get('short', cl['name'])} | Search | Categorie")
    B, C = plan.get("brand_groups", []), plan.get("category_groups", [])
    camps = [(CB, B), (CC, C)]
    tot = json.load(open(os.path.join(a.work, "totals.json"))) if os.path.exists(os.path.join(a.work, "totals.json")) else {}
    inv = json.load(open(os.path.join(a.work, "data", "inventory.json"))) if os.path.exists(os.path.join(a.work, "data", "inventory.json")) else []
    negs = json.load(open(os.path.join(a.work, "negatives_final.json")))
    wb = Workbook()

    # Leggimi
    ws = wb.active; ws.title = "Leggimi"; ws.column_dimensions["A"].width = 30; ws.column_dimensions["B"].width = 110
    ws["A1"] = f"{cl['name']} | Campagne Search Brand e Categorie"; ws["A1"].font = TITLE
    src = "; ".join(f"{e['kind']} {e['start']} - {e['end']}" for e in inv)
    rows = [("Preparato il", plan.get("date", "")),
            ("Campagne", f"{CB} ({len(B)} ad group) | {CC} ({len(C)} ad group)"),
            ("Strategia di offerta", plan.get("bidding", "Massimizza le conversioni")),
            ("Corrispondenza keyword", "Solo a frase. Niente broad e niente AI Max: le query restano sotto controllo"),
            ("Testo blu", "Celle modificabili (titoli, descrizioni, keyword, URL). Il conteggio caratteri si aggiorna da solo"),
            ("Sfondo giallo", plan.get("seasonal_note", "Testo stagionale: da sostituire a fine stagione")),
            ("Sfondo rosso", "Testo oltre il limite: titoli 30 caratteri, descrizioni 90"),
            ("Import in Google Ads Editor", "Annunci (Editor), Keyword e Negative hanno intestazioni in inglese: copia e incolla con 'Apporta più modifiche'"),
            ("URL", "Dalla sitemap del sito. L'URL a livello keyword manda ogni ricerca sulla collection giusta"),
            ("Fonti dati", src)]
    for i, (k, v) in enumerate(rows, 3):
        ws.cell(row=i, column=1, value=k).font = BOLD
        c = ws.cell(row=i, column=2, value=v); c.font = BODY; c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.cell(row=7, column=2).font = EDIT; ws.cell(row=8, column=2).fill = SEAS; ws.cell(row=9, column=2).fill = RED

    # Titoli e descrizioni
    wt = wb.create_sheet("Titoli e descrizioni")
    header(wt, 1, ["Campagna", "Ad group", "Tipo", "N.", "Testo", "Caratteri", "Limite", "Controllo", "Stagionale", "Pin suggerito"], [26, 22, 12, 5, 70, 10, 8, 13, 11, 16])
    r, pos = 2, {}
    for camp, G in camps:
        for g in G:
            for tipo, items, lim in [("Titolo", g["headlines"], 30), ("Descrizione", g["descriptions"], 90)]:
                for n, it in enumerate(items, 1):
                    txt, s = it[0], (bool(it[1]) if len(it) > 1 else False)
                    pin = "Pos. 1 (opzionale)" if tipo == "Titolo" and n <= 2 else ""
                    put(wt, r, [camp, g["name"], tipo, n, txt, f"=LEN(E{r})", lim, f'=IF(F{r}>G{r},"Troppo lungo","OK")', "Sì" if s else "", pin],
                        fonts={5: EDIT}, fill=SEAS if s else None)
                    pos[(camp, g["name"], tipo, n)] = r; r += 1
    wt.conditional_formatting.add(f"A2:J{r-1}", FormulaRule(formula=["$F2>$G2"], fill=RED)); wt.auto_filter.ref = f"A1:J{r-1}"

    # Annunci (Editor)
    we = wb.create_sheet("Annunci (Editor)")
    header(we, 1, ["Campaign", "Ad group", "Ad type", "Final URL", "Path 1", "Path 2"] + [f"Headline {i}" for i in range(1, 16)] + [f"Description {i}" for i in range(1, 5)],
           [26, 22, 22, 55, 16, 14] + [28] * 15 + [60] * 4)
    r = 2
    for camp, G in camps:
        for g in G:
            vals = [camp, g["name"], "Responsive search ad", url_of(dom, g.get("slug", "")), g.get("path1", ""), g.get("path2", "")]
            vals += [f"='Titoli e descrizioni'!E{pos[(camp, g['name'], 'Titolo', i)]}" for i in range(1, len(g["headlines"]) + 1)]
            vals += [""] * (15 - len(g["headlines"]))
            vals += [f"='Titoli e descrizioni'!E{pos[(camp, g['name'], 'Descrizione', i)]}" for i in range(1, len(g["descriptions"]) + 1)]
            fonts = {4: EDIT, 5: EDIT, 6: EDIT}; fonts.update({i: LINK for i in range(7, 26)})
            put(we, r, vals, fonts=fonts); r += 1
    we.cell(row=r + 1, column=1, value="Titoli e descrizioni (verdi) sono collegati al foglio 'Titoli e descrizioni': modifica il testo lì.").font = NOTE

    # Keyword
    wk = wb.create_sheet("Keyword")
    header(wk, 1, ["Campaign", "Ad group", "Keyword", "Criterion Type", "Final URL", "Note"], [26, 22, 32, 14, 70, 50])
    r = 2
    for camp, G in camps:
        for g in G:
            notes = g.get("keyword_notes", {})
            for k, s in g["keywords"]:
                put(wk, r, [camp, g["name"], k, "Phrase", url_of(dom, s), notes.get(k, "")], fonts={3: EDIT, 5: EDIT}); r += 1
    wk.auto_filter.ref = f"A1:F{r-1}"

    # Negative
    wn = wb.create_sheet("Negative")
    header(wn, 1, ["Livello", "Campaign", "Ad group", "Lista / motivo", "Keyword", "Criterion Type"], [14, 26, 22, 52, 28, 16])
    r = 2
    for lista, words in negs["shared"].items():
        for camp in (CB, CC):
            for w in words: put(wn, r, ["Campagna", camp, "", lista, w, "Negative Phrase"], fonts={5: EDIT}); r += 1
    for lista, words in negs["category_only"].items():
        for w in words: put(wn, r, ["Campagna", CC, "", lista, w, "Negative Phrase"], fonts={5: EDIT}); r += 1
    for camp, G in camps:
        for g in G:
            for w in g.get("negatives", []):
                put(wn, r, ["Ad group", camp, g["name"], "Significati diversi o smistamento tra gruppi", w, "Negative Phrase"], fonts={5: EDIT}); r += 1
    wn.auto_filter.ref = f"A1:F{r-1}"
    c = wn.cell(row=2, column=8, value="Le liste comuni vanno su entrambe le campagne (meglio come elenchi di negative condivisi). Le liste 'solo Categorie' solo sulla campagna Categorie.")
    c.font = NOTE; c.alignment = Alignment(wrap_text=True); wn.column_dimensions["H"].width = 60

    # Asset
    A = plan.get("assets", {})
    wa = wb.create_sheet("Asset")
    header(wa, 1, ["Tipo asset", "Testo / intestazione", "Riga 1 / valori", "Riga 2", "URL", "Livello", "Stagionale"], [18, 26, 60, 32, 62, 14, 11])
    r = 2
    for sl in A.get("sitelinks", []):
        t, d1, d2, u = sl[:4]; s = bool(sl[4]) if len(sl) > 4 else False
        for k, lim in [(t, 25), (d1, 35), (d2, 35)]:
            if len(k) > lim: print(f"ATTENZIONE sitelink oltre {lim} caratteri: {k}")
        put(wa, r, ["Sitelink", t, d1, d2, u if u.startswith("http") else url_of(dom, u), "Account", "Sì" if s else ""], fonts={2: EDIT, 3: EDIT, 4: EDIT}, fill=SEAS if s else None); r += 1
    for t in A.get("callouts", []):
        if len(t) > 25: print(f"ATTENZIONE callout oltre 25 caratteri: {t}")
        put(wa, r, ["Callout", t, "", "", "", "Account", ""], fonts={2: EDIT}); r += 1
    for h, vals in A.get("snippets", []):
        put(wa, r, ["Snippet strutturato", h, ", ".join(vals), "", "", "Account", ""], fonts={3: EDIT}); r += 1
    loc = A.get("location")
    if loc:
        put(wa, r, ["Località", loc.get("label", "Store"), loc.get("text", ""), loc.get("status", "Indirizzo da confermare"), "", "Account", ""])
        if loc.get("comment"): wa.cell(row=r, column=4).comment = Comment(loc["comment"], "Claude")
        r += 1
    wa.cell(row=r + 1, column=1, value="Limiti: sitelink 25 caratteri, righe 35, callout 25, valori snippet 25.").font = NOTE

    # Dati ad group
    wd = wb.create_sheet("Dati ad group")
    days = tot.get("days", {}); dc = days.get("products_current") or 30; dl = days.get("products_ly") or 1
    dq = days.get("search_current") or 30
    cols = ["Campagna", "Ad group", "Vendite periodo attuale (€)", "Articoli",
            "Shopping attuale costo (€)", "Shopping attuale valore (€)", "Shopping attuale ROAS",
            "Shopping anno scorso costo (€)", "Shopping anno scorso valore (€)", "Shopping anno scorso ROAS",
            "Valore/giorno attuale (€)", "Valore/giorno anno scorso (€)",
            "Query attuale impressioni", "Query attuale costo (€)", "Query attuale valore (€)",
            "Query anno scorso impressioni", "Query anno scorso costo (€)", "Query anno scorso valore (€)"]
    header(wd, 1, cols, [12, 22] + [14] * 16); wd.row_dimensions[1].height = 54
    mpath = os.path.join(a.work, "metrics.csv")
    m = pd.read_csv(mpath) if os.path.exists(mpath) else pd.DataFrame()
    g = lambda x, k: (None if k not in x or pd.isna(x[k]) else x[k])
    r = 2
    for _, x in m.iterrows():
        put(wd, r, [x.campagna, x.ad_group, g(x, "vendite_current"), g(x, "articoli_current"), g(x, "shop_current_cost"), g(x, "shop_current_value"), None,
                    g(x, "shop_ly_cost"), g(x, "shop_ly_value"), None, None, None, g(x, "q_current_impr"), g(x, "q_current_cost"), g(x, "q_current_value"),
                    g(x, "q_ly_impr"), g(x, "q_ly_cost"), g(x, "q_ly_value")])
        wd.cell(row=r, column=7, value=f'=IF(N(E{r})>0,F{r}/E{r},"-")'); wd.cell(row=r, column=10, value=f'=IF(N(H{r})>0,I{r}/H{r},"-")')
        wd.cell(row=r, column=11, value=f"=N(F{r})/{dc}"); wd.cell(row=r, column=12, value=f"=N(I{r})/{dl}")
        for j in (3, 4, 5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 18): wd.cell(row=r, column=j).number_format = NUM
        for j in (7, 10): wd.cell(row=r, column=j).number_format = "0.00"
        r += 1
    last = r - 1; r += 1
    for n in ["Vendite: export e-commerce per brand e tipo prodotto, periodo attuale.",
              f"Shopping: report prodotti Google Ads ({dc} giorni attuali, {dl} giorni anno scorso). Valore conv. = costo x valore conv./costo se il report non ha il valore.",
              "Categorie dei prodotti assegnate dal titolo con regole a parole chiave (stima).",
              "Query: termini di ricerca Shopping. Brand = query con il nome del brand; Categorie = query senza nessun brand venduto, assegnate alla categoria."]:
        wd.cell(row=r, column=1, value=n).font = NOTE; r += 1
    r += 1; rb = r
    wd.cell(row=rb, column=1, value="Brand").font = BOLD; wd.cell(row=rb, column=2, value=f"Spesa query brand / {dq} giorni").font = BODY
    wd.cell(row=rb, column=3, value=f'=ROUND(SUMIFS(N2:N{last},A2:A{last},"Brand")/{dq},0)')
    wd.cell(row=rb + 1, column=1, value="Categorie").font = BOLD; wd.cell(row=rb + 1, column=2, value=f"Spesa query generiche / {dq} giorni").font = BODY
    wd.cell(row=rb + 1, column=3, value=f'=ROUND(SUMIFS(N2:N{last},A2:A{last},"Categorie")/{dq},0)')
    for rr in (rb, rb + 1): wd.cell(row=rr, column=3).number_format = '#,##0 "€/giorno"'; wd.cell(row=rr, column=3).font = BODY
    wd.cell(row=rb + 2, column=1, value="Su Search i CPC sono di solito più alti che su Shopping: punto di partenza da rivedere dopo 7-10 giorni.").font = NOTE

    # Impostazioni
    wi = wb.create_sheet("Impostazioni")
    header(wi, 1, ["Impostazione", CB, CC, "Perché"], [30, 40, 40, 70])
    bid = plan.get("bidding", "Massimizza le conversioni")
    sett = plan.get("settings") or [
        ["Tipo", "Rete di ricerca", "Rete di ricerca", ""],
        ["Reti", "Solo Ricerca Google", "Solo Ricerca Google", "Partner e Display spenti all'inizio, per dati puliti"],
        ["Strategia di offerta", bid, bid, "Scelta del cliente/utente"],
        ["Budget giornaliero di partenza (€)", "__BUDGET_B__", "__BUDGET_C__", "Quanto Shopping spendeva al giorno sulle stesse ricerche (foglio Dati)"],
        ["Località", cl.get("geo", "Italia"), cl.get("geo", "Italia"), "Opzione 'Presenza'"],
        ["Lingua", cl.get("language", "Italiano"), cl.get("language", "Italiano"), ""],
        ["AI Max / espansione URL", "Disattivati", "Disattivati", "Query sotto controllo, niente corrispondenze verso brand simili"],
        ["Asset creati automaticamente", "Disattivati", "Disattivati", "I testi restano quelli approvati"],
        ["Obiettivo di conversione", "Acquisto (primaria)", "Acquisto (primaria)", "Lo stesso delle Shopping"],
        ["Negative", "Liste comuni", "Liste comuni + solo Categorie", "Foglio Negative"],
        ["Asset località", cl.get("store", "-"), cl.get("store", "-"), "Tramite Google Business Profile"]]
    for i, row in enumerate(sett, 2):
        row = [f"='Dati ad group'!C{rb}" if v == "__BUDGET_B__" else f"='Dati ad group'!C{rb+1}" if v == "__BUDGET_C__" else v for v in row]
        put(wi, i, row)
        for j in (1, 2, 3, 4): wi.cell(row=i, column=j).alignment = Alignment(wrap_text=True, vertical="top")
        if str(row[1]).startswith("='Dati"):
            for j in (2, 3): wi.cell(row=i, column=j).number_format = '#,##0 "€"'; wi.cell(row=i, column=j).font = LINK

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    wb.save(a.out); print("Salvato", a.out)


if __name__ == "__main__":
    main()
