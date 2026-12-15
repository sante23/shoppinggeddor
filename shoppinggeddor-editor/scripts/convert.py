#!/usr/bin/env python3
"""Trasforma l'Excel di shoppinggeddor in file pronti per Google Ads Editor (Account > Importa > Da file).

Uso:
  python convert.py CLIENTE.xlsx --account 123-456-7890 --out CARTELLA [--nome Cliente] [--stato paused|enabled]
                    [--budget "Nome campagna=120"] [--localita "2380:Italy"] [--lingua it]
                    [--pin] [--politica-ue no|si] [--solo-controllo]
                    [--offerte metrics.csv | --offerte "cpc=1,cpa=40"] [--solo-offerte]
                    [--valore "AI Max=Off"] [--colonna "AI Max=Nuovo nome"]   (se la versione di Editor usa nomi diversi)

Scrive:
  <Nome>_1_campagne_editor.csv  campagne, localita, gruppi, keyword, annunci RSA, negative
  <Nome>_2_asset_editor.csv     sitelink, callout, snippet strutturati (se il foglio Asset esiste)
  <Nome>_3_offerte_gruppi_editor.csv  con --solo-offerte, al posto degli altri due: aggiorna i gruppi gia' importati

Niente e' legato a un cliente: nomi campagna, gruppi, budget, paese e lingua arrivano dall'Excel.
Se trova errori che Editor rifiuterebbe NON scrive i file: elenca dove correggere ed esce con codice 1.
Le regole e le fonti sono in references/regole_editor.md.
"""
import argparse, csv, difflib, math, os, re, subprocess, sys, tempfile, unicodedata
from collections import Counter, defaultdict
from openpyxl import load_workbook

ACCOUNT = "<Account-level>"
NO_POL, SI_POL = "Doesn't have EU political ads", "Has EU political ads"
MAIN_COLS = (["Account", "Campaign", "Campaign Type", "Networks", "Budget", "Budget type", "EU political ads", "Languages",
              "Bid Strategy Type", "Targeting method", "Exclusion method", "AI Max", "Text customization",
              "Final URL expansion", "Campaign Status", "Location", "ID", "Ad Group", "Ad Group Status",
              "Max CPC", "Max CPM", "Target CPA", "Max CPV", "Target CPV", "Target CPM",
              "Keyword", "Criterion Type", "Final URL", "Ad type"]
             + [c for i in range(1, 16) for c in (f"Headline {i}", f"Headline {i} position")]
             + [f"Description {i}" for i in range(1, 5)] + ["Path 1", "Path 2", "Status"])
ASSET_COLS = ["Account", "Campaign", "Link Text", "Description Line 1", "Description Line 2", "Final URL",
              "Callout text", "Header", "Snippet Values", "Status"]

# Paese: nomi accettati -> (nome Google, codice ISO numerico). ID localita' Google = 2000 + codice ISO.
PAESI = {
    "italia|italy": ("Italy", 380), "svizzera|switzerland": ("Switzerland", 756), "francia|france": ("France", 250),
    "germania|germany": ("Germany", 276), "austria": ("Austria", 40), "spagna|spain": ("Spain", 724),
    "portogallo|portugal": ("Portugal", 620), "belgio|belgium": ("Belgium", 56),
    "paesi bassi|olanda|netherlands": ("Netherlands", 528), "lussemburgo|luxembourg": ("Luxembourg", 442),
    "regno unito|uk|united kingdom|gran bretagna": ("United Kingdom", 826), "irlanda|ireland": ("Ireland", 372),
    "danimarca|denmark": ("Denmark", 208), "svezia|sweden": ("Sweden", 752), "norvegia|norway": ("Norway", 578),
    "finlandia|finland": ("Finland", 246), "islanda|iceland": ("Iceland", 352), "polonia|poland": ("Poland", 616),
    "repubblica ceca|cechia|czechia": ("Czechia", 203), "slovacchia|slovakia": ("Slovakia", 703),
    "ungheria|hungary": ("Hungary", 348), "slovenia": ("Slovenia", 705), "croazia|croatia": ("Croatia", 191),
    "romania": ("Romania", 642), "bulgaria": ("Bulgaria", 100), "grecia|greece": ("Greece", 300),
    "cipro|cyprus": ("Cyprus", 196), "malta": ("Malta", 470), "estonia": ("Estonia", 233),
    "lettonia|latvia": ("Latvia", 428), "lituania|lithuania": ("Lithuania", 440),
    "san marino": ("San Marino", 674), "monaco|principato di monaco": ("Monaco", 492),
    "liechtenstein": ("Liechtenstein", 438), "stati uniti|usa|us|united states": ("United States", 840),
    "canada": ("Canada", 124), "australia": ("Australia", 36), "giappone|japan": ("Japan", 392),
    "emirati arabi uniti|emirati|uae|united arab emirates": ("United Arab Emirates", 784),
}
PAESI = {n: v for k, v in PAESI.items() for n in k.split("|")}

# Intestazioni snippet ammesse da Google, stesso ordine in ogni lingua (tabella ufficiale Google Ads API).
SNIPPET = {
    "en": ["Brands", "Amenities", "Styles", "Types", "Destinations", "Service catalog", "Courses", "Neighborhoods",
           "Shows", "Insurance coverage", "Degree programs", "Featured hotels", "Models"],
    "it": ["Marche", "Servizi", "Stili", "Tipi", "Destinazioni", "Servizi", "Corsi", "Quartieri", "Programmi",
           "Copertura assicurativa", "Corsi di studio", "Hotel consigliati", "Modelli"],
    "fr": ["Marques", "Équipements", "Styles", "Types", "Destinations", "Services", "Cours", "Quartiers", "Émissions",
           "Couverture d'assurance", "Programmes d'études", "Sélection d'hôtels", "Modèles"],
    "de": ["Marken", "Ausstattung", "Stile", "Typen", "Ziele", "Dienstleistungen", "Kurse", "Viertel", "Serien",
           "Versicherungsleistung", "Studiengänge", "Vorgestellte Hotels", "Modelle"],
    "es": ["Marcas", "Servicios adicionales", "Estilos", "Tipos", "Destinos", "Servicios", "Cursos", "Barrios",
           "Programas", "Cobertura de seguro", "Carreras universitarias", "Hoteles destacados", "Modelos"],
}
SNIPPET_ALIAS = {"brand": 0, "marchi": 0, "marchio": 0, "marca": 0, "tipo": 3, "tipologie": 3, "modello": 12, "stile": 2}
LINGUE = {"italiano": "it", "italian": "it", "inglese": "en", "english": "en", "francese": "fr", "french": "fr",
          "tedesco": "de", "german": "de", "spagnolo": "es", "spanish": "es"}
MATCH = {"phrase": "Phrase", "a frase": "Phrase", "frase": "Phrase", "exact": "Exact", "esatta": "Exact",
         "corrispondenza esatta": "Exact", "corrispondenza a frase": "Phrase", "broad": "Broad", "generica": "Broad",
         "corrispondenza generica": "Broad"}
BAD_KW = set(",!@%^()={};~`<>?\\|*")


class Esito:
    def __init__(self):
        self.errori, self.avvisi, self.mano, self.corretti = [], [], [], []


def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s).strip()


def clean(v):
    """Testo su una riga, spazi normali, niente caratteri invisibili: un a capo o un tab romperebbe la riga."""
    if v is None: return ""
    if isinstance(v, float) and v.is_integer(): v = int(v)
    s = unicodedata.normalize("NFC", str(v)).replace(" ", " ").replace(" ", " ")
    s = "".join(c for c in s if unicodedata.category(c) != "Cf" or c == "‍")
    return re.sub(r"\s+", " ", s).strip()


def width(s):
    """Lunghezza come la conta Google: i caratteri cinesi/giapponesi/coreani valgono 2; per {KeyWord:x} conta x."""
    s = re.sub(r"\{key ?word:([^}]*)\}", r"\1", s, flags=re.I)
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)


class Foglio:
    """Legge valori anche se l'Excel non e' mai stato ricalcolato: segue i rimandi tra fogli da solo."""
    REF = re.compile(r"^=\s*\+?(?:'((?:[^']|'')+)'|([A-Za-z0-9_]+))!\$?([A-Z]{1,3})\$?(\d+)\s*$")

    def __init__(self, path):
        self.path = path
        self.f = load_workbook(path); self.v = load_workbook(path, data_only=True); self._lo = None

    def find(self, *names):
        idx = {norm(n): n for n in self.f.sheetnames}
        for n in names:
            if norm(n) in idx: return idx[norm(n)]
        return None

    def _recalc(self):
        if self._lo is None:
            self._lo = False
            try:
                d = tempfile.mkdtemp()
                subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", d, self.path],
                               capture_output=True, timeout=120, check=True)
                self._lo = load_workbook(os.path.join(d, os.path.basename(self.path)), data_only=True)
            except Exception:
                pass
        return self._lo

    def get(self, sheet, coord, depth=0):
        x = self.f[sheet][coord].value
        if not (isinstance(x, str) and x.startswith("=")): return x
        m = self.REF.match(x)
        if m and depth < 10:
            s = self.find((m.group(1) or m.group(2)).replace("''", "'"))
            if s: return self.get(s, m.group(3) + m.group(4), depth + 1)
        val = self.v[sheet][coord].value
        if val is None:
            lo = self._recalc()
            if lo: val = lo[sheet][coord].value
        return None if isinstance(val, str) and val.startswith("#") else val

    def rows(self, sheet):
        """Righe come dizionari {intestazione normalizzata: valore}, con il numero di riga Excel in '_r'."""
        ws = self.f[sheet]
        head = {c.column_letter: norm(c.value) for c in ws[1] if c.value}
        for r in range(2, ws.max_row + 1):
            d = {h: clean(self.get(sheet, f"{col}{r}")) for col, h in head.items()}
            if any(d.values()): d["_r"] = r; yield d


def numero(v):
    if isinstance(v, (int, float)): return float(v)
    s = re.sub(r"[^\d.,]", "", str(v or ""))
    if not s: return None
    if "," in s and "." in s: s = s.replace(".", "").replace(",", ".") if s.rfind(",") > s.rfind(".") else s.replace(",", "")
    elif "," in s: s = s.replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", s): s = s.replace(".", "")
    try: return float(s)
    except ValueError: return None


def spento(v):
    return bool(re.search(r"disattiv|spent|\bno\b|disabled|\boff\b", norm(v)))


def leggi_account(wb, es, a):
    """ID cliente Google Ads per la prima colonna. Da --account, oppure da una riga 'ID account' del foglio Impostazioni.
    Non si deduce mai: con l'ID di un altro cliente le campagne finirebbero nel suo account."""
    trovati = [a.account] if a.account else []
    sh = wb.find("Impostazioni", "Settings")
    if sh:
        for riga in wb.f[sh].iter_rows(min_row=2):
            if re.match(r"(id |codice )?(account|cliente)\b|customer id", norm(riga[0].value)):
                trovati += [x for x in (clean(wb.get(sh, c.coordinate)) for c in riga[1:]) if re.fullmatch(r"[\d\s.-]+", x)]
    ids = set()
    for x in trovati:
        n = re.sub(r"\D", "", x)
        if len(n) != 10 or re.search(r"[^\d\s.-]", x): es.errori.append(f"ID account '{x}' non valido: servono 10 cifre, es. 123-456-7890")
        else: ids.add(f"{n[:3]}-{n[3:6]}-{n[6:]}")
    if len(ids) > 1: es.errori.append(f"ID account diversi tra Excel e comando: {', '.join(sorted(ids))}. Quale e' quello giusto?")
    elif not trovati and not a.senza_account:
        es.errori.append("Manca l'ID account Google Ads: Editor lo vuole nella prima colonna. Usa --account 123-456-7890 (lo trovi in alto a destra in Google Ads)")
    return next(iter(ids)) if len(ids) == 1 else ""


def leggi_localita(testo):
    """'Italia, opzione Presenza; escludere Livigno' -> (['italia'], 'livigno'). Le esclusioni si tolgono PRIMA di dividere:
    un paese da escludere finirebbe altrimenti tra quelli scelti."""
    g = re.sub(r"\(.*?\)", "", norm(testo)); esclusi = []
    def via(m): esclusi.append(m.group(1).strip(" :,.")); return ";"
    g = re.sub(r"\b(?:esclu\w*|tranne|eccetto|salvo|exclud\w*|except)\b([^;|]*)", via, g)
    g = re.sub(r"\b(?:opzione|option)?[\s:']*(?:solo )?(?:presenza|presence)(?: (?:o|or) (?:interesse|interest))?\b'?(?: option)?", ";", g)
    return [x.strip(" .:-") for x in re.split(r"[,;/+|]| e | and ", g) if x.strip(" .:-")], ", ".join(x for x in esclusi if x)


def leggi_impostazioni(wb, es, a):
    sh = wb.find("Impostazioni", "Settings")
    if not sh: es.errori.append("Manca il foglio 'Impostazioni': servono campagne, budget, localita' e offerta"); return {}
    ws = wb.f[sh]
    camp = {c.column_letter: clean(wb.get(sh, c.coordinate)) for c in ws[1][1:]
            if clean(c.value) and norm(c.value) not in ("perche", "note", "nota", "motivo", "why")}
    out = {c: {} for c in camp.values()}
    for r in range(2, ws.max_row + 1):
        lab = norm(ws[f"A{r}"].value)
        if lab:
            for col, c in camp.items(): out[c][lab] = wb.get(sh, f"{col}{r}")
    budget_man = dict(x.rsplit("=", 1) for x in a.budget)
    for c in budget_man:
        if c not in out: es.errori.append(f"--budget: la campagna '{c}' non esiste nel foglio Impostazioni ({', '.join(out)})")
    res = {}
    for c, s in out.items():
        def pick(*starts): return next((v for k, v in s.items() if any(k.startswith(x) for x in starts) and v not in (None, "")), None)
        d = res[c] = {}
        tipo = norm(pick("tipo") or "rete di ricerca")
        if not re.search(r"ricerca|search", tipo): es.errori.append(f"Impostazioni, {c}: tipo '{tipo}' non gestito, solo campagne sulla rete di ricerca")
        reti = norm(pick("reti") or "solo ricerca google"); net = ["Google Search"]
        if not reti.startswith("solo") and not spento(reti):
            if "partner" in reti: net.append("Search Partners")
            if "display" in reti: net.append("Display Network")
        d["Networks"] = ";".join(net)
        b = numero(budget_man.get(c, pick("budget")))
        if not b or b <= 0: es.errori.append(f"Impostazioni, {c}: budget giornaliero mancante o zero. Compilalo, oppure usa --budget \"{c}=100\"")
        else:
            d["Budget"] = str(int(b)) if b == int(b) else f"{b:.2f}"
            if b != int(b): es.avvisi.append(f"{c}: budget con decimali ({d['Budget']}). Dopo l'import controlla che Editor legga {d['Budget']} e non {d['Budget'].replace('.', '')}")
        # offerta
        o = norm(pick("strategia", "offerta") or "massimizza le conversioni")
        if re.search(r"valore|conversion value|roas", o): d["Bid Strategy Type"] = "Maximize conversion value"
        elif re.search(r"convers|cpa", o): d["Bid Strategy Type"] = "Maximize conversions"
        elif re.search(r"clic|click", o): d["Bid Strategy Type"] = "Maximize clicks"
        elif "cpc manuale" in o or "manual cpc" in o:
            d["Bid Strategy Type"] = "Manual CPC"; es.mano.append(f"{c}: con CPC manuale imposta tu il CPC massimo dei gruppi in Editor")
        else: es.errori.append(f"Impostazioni, {c}: strategia di offerta '{o}' non riconosciuta")
        t = re.search(r"(?:roas|cpa)[^\d]{0,20}(\d[\d.,]*)\s*(%|€|eur)?", o)
        if t and not re.search(r"senza", o):
            es.mano.append(f"{c}: imposta a mano in Editor il target indicato nell'Excel ({t.group(0).strip()}) PRIMA di attivare la campagna; il file porta solo la strategia")
        # localita'
        d["geo"] = []
        if a.localita:
            for x in a.localita:
                i, _, n = x.partition(":")
                if not i.isdigit() or not n: es.errori.append(f"--localita '{x}': usa il formato ID:Nome, es. 2380:Italy")
                else: d["geo"].append((n, i))
        else:
            testo = pick("localita", "paese", "location") or ""; g, esclusi = leggi_localita(testo)
            if esclusi: es.mano.append(f"{c}: escludi a mano in Editor le localita' indicate nell'Excel ({esclusi}) PRIMA di attivare la campagna")
            if re.search(r"presenza o interesse|presence or interest", norm(testo)): es.avvisi.append(f"{c}: l'Excel dice 'Presenza o interesse', il file imposta 'Presenza'")
            for p in g:
                if p in PAESI: n, iso = PAESI[p]; d["geo"].append((n, str(2000 + iso)))
                else: es.errori.append(f"Impostazioni, {c}: localita' '{p}' non riconosciuta. Trova l'ID su Google (geotargets) e usa --localita \"ID:Nome\"")
            if not g: es.errori.append(f"Impostazioni, {c}: localita' mancante. Senza, Editor userebbe la sua impostazione predefinita")
        d["lingua"] = LINGUE.get(norm(pick("lingua", "language") or "italiano").split(",")[0].split(" e ")[0].strip(), "it")
        ai = next((v for k, v in s.items() if "ai max" in k), None); ta = next((v for k, v in s.items() if "asset creati" in k or "testi" in k), None)
        on = lambda v: "Enabled" if v and not spento(v) else "Disabled"
        d["AI Max"] = on(ai); d["Final URL expansion"] = on(ai); d["Text customization"] = on(ta)
        if d["Final URL expansion"] == "Enabled" and d["Text customization"] == "Disabled": d["Final URL expansion"] = "Disabled"
        if "Enabled" in (d["AI Max"], d["Text customization"]): es.avvisi.append(f"{c}: l'Excel chiede AI Max o testi generati ACCESI, quindi il file li accende")
    return res


def chk_url(u, dove, es):
    if not re.match(r"^https?://[^\s/]+\.[^\s/]+(/\S*)?$", u): es.errori.append(f"{dove}: URL non valido '{u}' (serve l'indirizzo intero, con https:// e senza spazi)")
    elif len(u) > 2048: es.errori.append(f"{dove}: URL oltre 2048 caratteri")
    elif u.startswith("http://"): es.avvisi.append(f"{dove}: URL http, non https: {u}")


def host(u):
    h = re.sub(r"^https?://", "", u).split("/")[0].lower(); return h[4:] if h.startswith("www.") else h


def leggi_annunci(wb, camp, es, a):
    sh = wb.find("Annunci (Editor)", "Annunci", "Ads")
    if not sh: es.errori.append("Manca il foglio 'Annunci (Editor)'"); return []
    ts = wb.find("Titoli e descrizioni"); pins = defaultdict(dict); stag = 0
    if ts:
        for d in wb.rows(ts):
            if norm(d.get("stagionale")) in ("si", "yes"): stag += 1
            m = re.search(r"pos\.?\s*([123])", norm(d.get("pin suggerito")))
            if m and norm(d.get("tipo")) == "titolo": pins[(d["campagna"], d["ad group"])][clean(d["testo"])] = m.group(1)
    if stag: es.avvisi.append(f"{stag} testi stagionali nell'Excel (colonna Stagionale): ricordati la data in cui vanno sostituiti")
    ads = []
    for d in wb.rows(sh):
        r = d["_r"]
        if not any(v for k, v in d.items() if k not in ("campaign", "_r")): continue      # nota a fondo foglio
        dove = f"{sh} riga {r} ({d.get('ad group') or '?'})"
        H = [d.get(f"headline {i}", "") for i in range(1, 16)]; D = [d.get(f"description {i}", "") for i in range(1, 5)]
        H = [x for x in H if x]; D = [x for x in D if x]
        ad = {"c": d.get("campaign", ""), "g": d.get("ad group", ""), "u": d.get("final url", ""), "H": H, "D": D,
              "p1": d.get("path 1", "").strip("/"), "p2": d.get("path 2", "").strip("/"), "r": r}
        if ad["c"] not in camp: es.errori.append(f"{dove}: campagna '{ad['c']}' assente nel foglio Impostazioni{simile(ad['c'], camp)}")
        if not ad["g"]: es.errori.append(f"{dove}: ad group vuoto")
        chk_url(ad["u"], dove, es)
        if len(H) < 3: es.errori.append(f"{dove}: {len(H)} titoli, ne servono almeno 3")
        elif len(H) < 8: es.avvisi.append(f"{dove}: solo {len(H)} titoli su 15")
        if len(D) < 2: es.errori.append(f"{dove}: {len(D)} descrizioni, ne servono almeno 2")
        for lab, items, lim in (("titolo", H, 30), ("descrizione", D, 90)):
            for t in items:
                if width(t) > lim: es.errori.append(f"{dove}: {lab} di {width(t)} caratteri (max {lim}): {t}")
                resto = re.sub(r"\{(key ?word:[^{}]*|location\([^{}]*\)[^{}]*|countdown\([^{}]*\)[^{}]*)\}", "", t, flags=re.I)
                if "{" in resto or "}" in resto: es.errori.append(f"{dove}: parentesi graffe non valide in: {t}")
                if lab == "titolo" and "!" in t: es.avvisi.append(f"{dove}: punto esclamativo nel titolo, Google lo disapprova: {t}")
                if t.count("!") > 1 or re.search(r"[!?.,]{2,}", t.replace("...", "")): es.avvisi.append(f"{dove}: punteggiatura ripetuta: {t}")
                if any(unicodedata.category(x) == "So" and x not in "®©™°" for x in t): es.avvisi.append(f"{dove}: simbolo o emoji a rischio disapprovazione: {t}")
            for t, n in Counter(x.lower() for x in items).items():
                if n > 1: es.errori.append(f"{dove}: {lab} ripetuto {n} volte nello stesso annuncio: {t}")
        for lab, p in (("Path 1", ad["p1"]), ("Path 2", ad["p2"])):
            if width(p) > 15: es.errori.append(f"{dove}: {lab} di {width(p)} caratteri (max 15): {p}")
            if re.search(r"[\s/]", p): es.errori.append(f"{dove}: {lab} con spazi o barre: {p}")
        if ad["p2"] and not ad["p1"]: es.errori.append(f"{dove}: Path 2 senza Path 1")
        ad["pin"] = {i + 1: pins[(ad["c"], ad["g"])].get(t) for i, t in enumerate(H)} if a.pin else {}
        ads.append(ad)
    for (c, g), n in Counter((x["c"], x["g"]) for x in ads).items():
        if n > 3: es.errori.append(f"{c} > {g}: {n} annunci RSA attivi, Google ne accetta 3 per gruppo")
    doms = Counter(host(x["u"]) for x in ads)
    if len(doms) > 1: es.avvisi.append(f"Annunci su domini diversi: {dict(doms)}. Se e' voluto va bene, altrimenti correggi")
    return ads


def righe(rr):
    return f"{rr[0]}-{rr[-1]}" if len(rr) > 1 and rr[-1] - rr[0] == len(rr) - 1 else ", ".join(map(str, rr[:8])) + (" ..." if len(rr) > 8 else "")


def simile(x, opzioni):
    m = difflib.get_close_matches(x, [o for o in opzioni if o], 1, 0.6)
    return f". Forse intendevi '{m[0]}'?" if m else ""


def chk_kw(k, dove, es):
    bad = sorted(set(k) & BAD_KW)
    if bad: es.errori.append(f"{dove}: caratteri non ammessi da Google {' '.join(bad)} in '{k}'")
    if len(k) > 80: es.errori.append(f"{dove}: keyword oltre 80 caratteri: {k}")
    if len(k.split()) > 10: es.errori.append(f"{dove}: keyword oltre 10 parole: {k}")
    if k.startswith(("-", "+")): es.errori.append(f"{dove}: la keyword inizia con '{k[0]}': {k}")


def nuda(k):
    """Toglie virgolette e parentesi: la corrispondenza sta nella colonna Criterion Type."""
    return k[1:-1].strip() if len(k) > 2 and (k[0], k[-1]) in (('"', '"'), ("[", "]"), ("“", "”")) else k


def leggi_keyword(wb, gruppi, es):
    sh = wb.find("Keyword", "Keywords")
    if not sh: es.errori.append("Manca il foglio 'Keyword'"); return []
    out, visti, orfani = [], set(), defaultdict(list)
    for d in wb.rows(sh):
        if not d.get("keyword"):
            if d.get("ad group"): es.errori.append(f"{sh} riga {d['_r']}: keyword vuota")
            continue
        c, g, k = d.get("campaign", ""), d.get("ad group", ""), nuda(d["keyword"]); dove = f"{sh} riga {d['_r']}"
        if (c, g) not in gruppi: orfani[(c, g)].append(d["_r"])
        m = MATCH.get(norm(d.get("criterion type") or "phrase"))
        if not m: es.errori.append(f"{dove}: corrispondenza '{d.get('criterion type')}' non riconosciuta"); continue
        chk_kw(k, dove, es); u = d.get("final url", "")
        if u:
            chk_url(u, dove, es)
            if (c, g) in gruppi and host(u) != gruppi[(c, g)]: es.avvisi.append(f"{dove}: la keyword porta su {host(u)}, l'annuncio su {gruppi[(c, g)]}")
        key = (c, g, k.lower(), m)
        if key in visti: es.corretti.append(f"{dove}: keyword doppia tolta ({k})"); continue
        visti.add(key); out.append({"c": c, "g": g, "k": k, "m": m, "u": u, "r": d["_r"]})
    for (c, g), rr in orfani.items():
        es.errori.append(f"{sh} righe {righe(rr)}: il gruppo '{c} > {g}' non ha un annuncio{simile(g, [y for x, y in gruppi if x == c])}")
    senza = [f"{c} > {g}" for c, g in gruppi if not any((x["c"], x["g"]) == (c, g) for x in out)]
    if senza: es.avvisi.append("Gruppi senza keyword: " + ", ".join(senza))
    per = defaultdict(set)
    for x in out: per[(x["c"], x["k"].lower(), x["m"])].add(x["g"])
    for (c, k, m), gs in per.items():
        if len(gs) > 1: es.avvisi.append(f"'{k}' e' in piu' gruppi di {c}: {', '.join(sorted(gs))}")
    return out


def leggi_negative(wb, camp, gruppi, es):
    sh = wb.find("Negative", "Keyword negative")
    if not sh: es.avvisi.append("Nessun foglio Negative: il file non contiene keyword negative"); return []
    out, visti, orfani = [], set(), defaultdict(list)
    for d in wb.rows(sh):
        if not d.get("keyword"): continue
        c, g, k = d.get("campaign", ""), d.get("ad group", ""), nuda(d["keyword"]); dove = f"{sh} riga {d['_r']}"
        liv = norm(d.get("livello"))
        if c not in camp: orfani[f"campagna '{c}' assente nel foglio Impostazioni{simile(c, camp)}"].append(d["_r"])
        elif g and (c, g) not in gruppi: orfani[f"gruppo '{g}' inesistente{simile(g, [y for x, y in gruppi if x == c])}"].append(d["_r"])
        if liv.startswith("ad group") and not g: es.errori.append(f"{dove}: livello 'Ad group' ma il gruppo e' vuoto")
        if liv.startswith("campagna") and g: es.errori.append(f"{dove}: livello 'Campagna' ma c'e' un gruppo ('{g}'): quale dei due?")
        base = re.sub(r"^(campaign )?negative\s*|\s*negativa$", "", norm(d.get("criterion type") or "phrase")) or "phrase"
        m = MATCH.get(base)
        if not m: es.errori.append(f"{dove}: corrispondenza '{d.get('criterion type')}' non riconosciuta"); continue
        chk_kw(k, dove, es); key = (c, g, k.lower(), m)
        if key in visti: es.corretti.append(f"{dove}: negativa doppia tolta ({k})"); continue
        visti.add(key); out.append({"c": c, "g": g, "k": k, "m": m, "r": d["_r"]})
    es.errori += [f"{sh} righe {righe(rr)}: {msg}" for msg, rr in orfani.items()]
    return out


def blocca(neg, kw):
    t = lambda s: re.split(r"[\s\-]+", s.lower()); n, k = t(neg["k"]), t(kw["k"])
    if neg["m"] == "Exact": return n == k
    if neg["m"] == "Broad": return set(n) <= set(k)
    return any(k[i:i + len(n)] == n for i in range(len(k) - len(n) + 1))


def leggi_asset(wb, camp, imp, es):
    sh = wb.find("Asset", "Assets", "Estensioni")
    if not sh: es.avvisi.append("Nessun foglio Asset: il secondo file non viene creato"); return []
    out = []; lingua = next(iter(imp.values()), {}).get("lingua", "it")
    for d in wb.rows(sh):
        v = {k: x for k, x in d.items() if k != "_r"}; tipo = norm(v.get("tipo asset"))
        if sum(bool(x) for x in v.values()) <= 1: continue                                   # nota a fondo foglio
        dove = f"{sh} riga {d['_r']}"; t = v.get("testo / intestazione", ""); r1 = v.get("riga 1 / valori", ""); r2 = v.get("riga 2", "")
        liv = norm(v.get("livello"))
        if liv in ("", "account"): dest = [ACCOUNT]
        else:
            q = re.sub(r"^campagn[ae]\s*", "", liv)
            dest = [c for c in camp if norm(c) == q] or [c for c in camp if q and q in norm(c)] or (list(camp) if q in ("", "entrambe", "tutte") else [])
            if not dest: es.errori.append(f"{dove}: livello '{v.get('livello')}' non corrisponde a nessuna campagna"); continue
        if tipo.startswith("sitelink"):
            u = v.get("url", ""); chk_url(u, dove, es)
            for lab, x, lim in (("testo", t, 25), ("riga 1", r1, 35), ("riga 2", r2, 35)):
                if width(x) > lim: es.errori.append(f"{dove}: sitelink, {lab} di {width(x)} caratteri (max {lim}): {x}")
            if not t: es.errori.append(f"{dove}: sitelink senza testo")
            if bool(r1) != bool(r2): es.errori.append(f"{dove}: sitelink '{t}' con una sola riga descrittiva, ne servono due o nessuna")
            riga = {"Link Text": t, "Description Line 1": r1, "Description Line 2": r2, "Final URL": u}
        elif tipo.startswith("callout"):
            if not t or width(t) > 25: es.errori.append(f"{dove}: callout vuoto o oltre 25 caratteri: {t}")
            riga = {"Callout text": t}
        elif tipo.startswith("snippet"):
            idx = SNIPPET_ALIAS.get(norm(t))
            if idx is None: idx = next((i for L in [lingua] + list(SNIPPET) for i, h in enumerate(SNIPPET.get(L, [])) if norm(h) == norm(t)), None)
            if idx is None: es.errori.append(f"{dove}: '{t}' non e' un'intestazione snippet ammessa. Scegli tra: {', '.join(dict.fromkeys(SNIPPET.get(lingua, SNIPPET['en'])))}"); continue
            h = SNIPPET.get(lingua, SNIPPET["en"])[idx]
            if h != t: es.corretti.append(f"{dove}: intestazione snippet '{t}' diventa '{h}' (Google accetta solo le sue)")
            vals = [x.strip() for x in re.split(r"[,;]", r1) if x.strip()]
            if not 3 <= len(vals) <= 10: es.errori.append(f"{dove}: snippet con {len(vals)} valori, ne servono da 3 a 10")
            for x in vals:
                if width(x) > 25: es.errori.append(f"{dove}: valore snippet oltre 25 caratteri: {x}")
            if len({x.lower() for x in vals}) < len(vals): es.errori.append(f"{dove}: valori ripetuti nello snippet")
            riga = {"Header": h, "Snippet Values": ";".join(vals)}
        elif tipo.startswith("localita"):
            es.mano.append(f"Asset localita' ({t or r1}): si collega dal Profilo dell'attivita' su Google nell'interfaccia web, non da file"); continue
        else: es.avvisi.append(f"{dove}: asset '{v.get('tipo asset')}' non gestito, aggiungilo a mano"); continue
        out += [dict(riga, Campaign=c, Status="Enabled") for c in dest]
    visti, uni = set(), []
    for x in out:
        k = (x["Campaign"], norm(x.get("Link Text") or x.get("Callout text") or x.get("Header")))
        if k in visti: es.corretti.append(f"Asset doppio tolto: {k[1]}")
        else: visti.add(k); uni.append(x)
    return uni


def leggi_offerte(a, gruppi, imp, es):
    """Offerte dei gruppi. Conta solo quella della strategia attiva, le altre restano ferme: per questo devono essere
    valori credibili, non 0,01, che strozzerebbe il gruppo il giorno in cui si cambia strategia.
    Euro interi: cosi' Editor non puo' leggere 0.80 come 80 in un'installazione con la virgola decimale."""
    if not a.offerte: return {}
    fisse = dict(re.findall(r"(cpc|cpa)\s*=\s*(\d+)(?![\d.])", a.offerte.lower()))
    if not os.path.exists(a.offerte):
        if set(fisse) != {"cpc", "cpa"} or not all(int(v) for v in fisse.values()):
            es.errori.append(f"--offerte '{a.offerte}': indica il metrics.csv di shoppinggeddor oppure \"cpc=1,cpa=40\" in euro interi"); return {}
        cpc = {k: int(fisse["cpc"]) for k in gruppi}; cpa = {k: int(fisse["cpa"]) for k in gruppi}
    else:
        with open(a.offerte, encoding="utf-8-sig", newline="") as f: M = list(csv.DictReader(f))
        n = lambda r, k: float(r.get(k) or 0); cpc, cpa = {}, {}
        costo = lambda R: sum(n(r, "shop_current_cost") + n(r, "shop_ly_cost") for r in R); conv = lambda R: sum(n(r, "shop_current_conv") + n(r, "shop_ly_conv") for r in R)
        for c, g in gruppi:
            R = [r for r in M if norm(r.get("ad_group")) == norm(g)]
            if len(R) > 1: R = [r for r in R if norm(r.get("campagna")) in norm(c)]
            if len(R) != 1: es.errori.append(f"--offerte: il gruppo '{c} > {g}' non si trova in {os.path.basename(a.offerte)}"); continue
            r = R[0]; medi = [n(r, f"{k}_cost") / n(r, f"{k}_clicks") for k in ("q_current", "shop_current") if n(r, f"{k}_clicks")]
            base = R if conv(R) >= 5 else [x for x in M if x.get("campagna") == r.get("campagna")]   # poche conversioni: media della campagna
            if base is not R: es.avvisi.append(f"{g}: meno di 5 conversioni, il CPA viene dalla media di tutta la campagna")
            if not medi or not conv(base): es.errori.append(f"--offerte: dati insufficienti per '{g}'. Usa --offerte \"cpc=1,cpa=40\""); continue
            cpc[c, g] = max(1, math.ceil(2 * max(medi))); cpa[c, g] = max(1, round(costo(base) / conv(base)))
    for c, d in imp.items():
        if d.get("Bid Strategy Type") == "Manual CPC": es.avvisi.append(f"{c}: con CPC manuale il CPC massimo conta davvero ed e' arrotondato all'euro. Rivedilo prima di attivare")
    return {k: {"Max CPC": str(cpc[k]), "Max CPM": "1", "Target CPA": str(cpa[k]), "Max CPV": "1", "Target CPV": "1", "Target CPM": "1"} for k in cpc}


def scrivi(path, cols, rows, nomi={}):
    """UTF-16 con tabulazioni: e' il formato 'Testo Unicode' che Google indica per i file da Excel."""
    usate = [c for c in cols if any(r.get(c) for r in rows)]
    with open(path, "w", encoding="utf-16", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\r\n"); w.writerow([nomi.get(c, c) for c in usate])
        for r in rows: w.writerow([r.get(c, "") for c in usate])


def main():
    p = argparse.ArgumentParser(); p.add_argument("xlsx"); p.add_argument("--out", default=".")
    p.add_argument("--account", help="ID cliente Google Ads, es. 123-456-7890: va nella prima colonna di ogni riga")
    p.add_argument("--senza-account", action="store_true", help="scrive i file senza la colonna Account")
    p.add_argument("--nome"); p.add_argument("--stato", choices=["paused", "enabled"], default="paused")
    p.add_argument("--budget", action="append", default=[]); p.add_argument("--localita", action="append", default=[])
    p.add_argument("--lingua", help="codice (es. it). Di norma non serve: Google ha tolto la lingua dalle campagne Search")
    p.add_argument("--pin", action="store_true", help="applica la colonna 'Pin suggerito'")
    p.add_argument("--politica-ue", choices=["no", "si"], default="no"); p.add_argument("--solo-controllo", action="store_true")
    p.add_argument("--offerte", help='compila le offerte dei gruppi: metrics.csv di shoppinggeddor oppure "cpc=1,cpa=40"')
    p.add_argument("--solo-offerte", action="store_true", help="scrive solo il file che aggiorna le offerte dei gruppi gia' importati")
    p.add_argument("--valore", action="append", default=[], help='cambia un valore di campagna, es. "AI Max=Off"')
    p.add_argument("--colonna", action="append", default=[], help='rinomina una colonna, es. "AI Max=Nuovo nome"')
    a = p.parse_args()
    for opt in ("valore", "colonna"):
        for x in getattr(a, opt):
            if x.split("=")[0] not in MAIN_COLS + ASSET_COLS or "=" not in x: p.error(f"--{opt} '{x}': usa COLONNA=... con una di queste colonne: {', '.join(MAIN_COLS[:29])}")
    valori, nomi = (dict(x.split("=", 1) for x in getattr(a, o)) for o in ("valore", "colonna"))
    es = Esito(); wb = Foglio(a.xlsx)
    if a.solo_offerte and not a.offerte: p.error("--solo-offerte vuole anche --offerte")
    if a.account and a.senza_account: p.error("--account e --senza-account insieme non hanno senso")
    if any("=" not in x for x in a.budget): p.error('--budget vuole il formato "Nome campagna=120"')

    acc = "" if a.senza_account else leggi_account(wb, es, a)
    imp = leggi_impostazioni(wb, es, a); camp = list(imp)
    ads = leggi_annunci(wb, camp, es, a); gruppi = {}
    for x in ads: gruppi.setdefault((x["c"], x["g"]), host(x["u"]))
    kws = leggi_keyword(wb, gruppi, es); negs = leggi_negative(wb, camp, gruppi, es); ass = leggi_asset(wb, camp, imp, es)
    # Campagna prevista dal modello ma senza gruppi (es. cliente con la sola campagna Brand): non si crea vuota.
    for c in [c for c in camp if not any(x == c for x, _ in gruppi)]:
        n = sum(x["c"] == c for x in negs); del imp[c]; negs = [x for x in negs if x["c"] != c]; ass = [x for x in ass if x["Campaign"] != c]
        es.errori = [e for e in es.errori if not e.startswith(f"Impostazioni, {c}:")]; es.mano = [e for e in es.mano if not e.startswith(f"{c}:")]
        es.avvisi.append(f"La campagna '{c}' non ha gruppi nell'Excel: lasciata fuori dal file, con le sue {n} negative")
    if not imp and not es.errori: es.errori.append("Nessuna campagna con almeno un gruppo e un annuncio")
    camp = list(imp); off = leggi_offerte(a, gruppi, imp, es)
    if a.offerte: es.mano = [x for x in es.mano if "imposta tu il CPC massimo" not in x]
    for n in negs:
        col = [k for k in kws if k["c"] == n["c"] and (not n["g"] or n["g"] == k["g"]) and blocca(n, k)]
        if col: es.avvisi.append(f"La negativa '{n['k']}' ({n['g'] or 'tutta la campagna ' + n['c']}) blocca le tue keyword: " + ", ".join(k["k"] for k in col[:5]))

    R = []
    for c, d in imp.items():
        R.append({"Campaign": c, "Campaign Type": "Search", "Networks": d["Networks"], "Budget": d.get("Budget", ""), "Budget type": "Daily",
                  "EU political ads": NO_POL if a.politica_ue == "no" else SI_POL, "Languages": a.lingua or "",
                  "Bid Strategy Type": d.get("Bid Strategy Type", ""), "Targeting method": "Location of presence",
                  "Exclusion method": "Location of presence", "AI Max": d["AI Max"], "Text customization": d["Text customization"],
                  "Final URL expansion": d["Final URL expansion"], "Campaign Status": a.stato.capitalize()})
        R[-1].update({k: v for k, v in valori.items() if k not in ("Account", "Campaign")})
    R += [{"Campaign": c, "Location": n, "ID": i} for c, d in imp.items() for n, i in d["geo"]]
    R += [{"Campaign": c, "Ad Group": g, "Ad Group Status": "Enabled", **off.get((c, g), {})} for c, g in gruppi]
    R += [{"Campaign": k["c"], "Ad Group": k["g"], "Keyword": k["k"], "Criterion Type": k["m"], "Final URL": k["u"], "Status": "Enabled"} for k in kws]
    for x in ads:
        r = {"Campaign": x["c"], "Ad Group": x["g"], "Ad type": "Responsive search ad", "Final URL": x["u"], "Path 1": x["p1"], "Path 2": x["p2"], "Status": "Enabled"}
        r.update({f"Headline {i}": t for i, t in enumerate(x["H"], 1)}); r.update({f"Description {i}": t for i, t in enumerate(x["D"], 1)})
        r.update({f"Headline {i} position": v for i, v in x["pin"].items() if v}); R.append(r)
    R += [{"Campaign": n["c"], "Ad Group": n["g"], "Keyword": n["k"], "Criterion Type": ("Negative " if n["g"] else "Campaign Negative ") + n["m"]} for n in negs]

    for r in R + ass: r["Account"] = acc                   # su ogni riga: Editor legge ogni riga da sola

    for tit, items in (("ERRORI (Editor li rifiuterebbe: il file non viene scritto)", es.errori), ("AVVISI", es.avvisi),
                       ("SISTEMATO DA SOLO", es.corretti), ("DA FARE A MANO", es.mano)):
        if items: print(f"\n{tit}: {len(items)}"); [print("  -", x) for x in items]
    print(f"\nAccount {acc or 'non indicato'}\nCampagne {len(camp)} | gruppi {len(gruppi)} | keyword {len(kws)} | annunci {len(ads)} | negative di campagna "
          f"{sum(not n['g'] for n in negs)} | negative di gruppo {sum(bool(n['g']) for n in negs)} | asset {len(ass)}")
    for c, d in imp.items(): print(f"  {c}: {d.get('Budget')}/giorno, {d.get('Bid Strategy Type')}, {d['Networks']}, {', '.join(n for n, _ in d['geo'])}, AI Max {d['AI Max']}, stato {a.stato}")
    if off:
        print("\nOfferte dei gruppi (euro): CPC max e CPA target; CPM e CPV a 1, non si usano sulla rete di ricerca")
        for (c, g), o in off.items(): print(f"  {c} > {g}: CPC {o['Max CPC']}, CPA {o['Target CPA']}")
    if es.errori: print("\nFILE NON SCRITTI: correggi gli errori e rilancia."); sys.exit(1)
    if a.solo_controllo: return
    nome = a.nome or re.sub(r"^\d{6,}-", "", os.path.splitext(os.path.basename(a.xlsx))[0])
    nome = re.sub(r"[^\w.-]+", "_", nome).strip("_"); os.makedirs(a.out, exist_ok=True)
    chk = os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_import.py")
    if a.solo_offerte:
        f3 = os.path.join(a.out, f"{nome}_3_offerte_gruppi_editor.csv"); scrivi(f3, MAIN_COLS, [r for r in R if r.get("Ad Group Status")], nomi)
        print("\nScritto:", f3, sep="\n  "); print("\n--- Rilettura del file ---", flush=True)
        sys.exit(subprocess.run([sys.executable, chk, f3, *[y for x in a.colonna for y in ("--colonna", x)]]).returncode)
    f1 = os.path.join(a.out, f"{nome}_1_campagne_editor.csv"); files = [f1]; scrivi(f1, MAIN_COLS, R, nomi)
    if ass: f2 = os.path.join(a.out, f"{nome}_2_asset_editor.csv"); scrivi(f2, ASSET_COLS, ass, nomi); files.append(f2)
    print("\nScritti:", *files, sep="\n  ")
    print("\n--- Rilettura dei file ---", flush=True)
    sys.exit(subprocess.run([sys.executable, chk, *files, "--xlsx", a.xlsx, *[y for x in a.colonna for y in ("--colonna", x)]]).returncode)


if __name__ == "__main__":
    main()
