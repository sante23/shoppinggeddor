# plan.json

Un solo file guida tutti gli script. Si costruisce in due tempi: prima i campi di analisi (client, brand_patterns, category_rules), poi gruppi, keyword e testi. Esempio completo e funzionante: `assets/example_plan.json`.

```json
{
 "skill_version": "0.1",
 "client": {"name": "Esempio Moda", "short": "EM", "domain": "https://www.esempio-moda.it",
            "store": "Store Esempio Moda", "geo": "Italia", "language": "Italiano",
            "sitemap": "https://www.esempio-moda.it/sitemap.xml"},
 "date": "14/12/2026",
 "bidding": "Massimizza le conversioni",
 "campaign_names": {"brand": "EM | Search | Brand", "category": "EM | Search | Categorie"},
 "seasonal_note": "Testo di Natale: da sostituire dopo il 24/12",
 "verified_claims": ["Spedizione gratuita con InPost in Italia", "Reso entro 14 giorni"],
 "banned_phrases": ["scalapay", "30 giorni"],

 "brand_patterns": {"K-Way": "\\bk ?way\\b|\\bkway\\b", "Mou": "\\bmou\\b"},
 "category_rules": [["Pochette e borselli", "pochette|borsell|marsupio"], ["Borse", "\\bborse?\\b|tote"]],
 "brand_category_fallback": {"k-way": "Giacche e cappotti"},

 "brand_groups": [{
   "name": "K-Way", "pattern_key": "K-Way",
   "sales_names": ["K-Way"], "ads_names": ["k-way"],
   "slug": "k-way", "path1": "k-way", "path2": "giacche",
   "keywords": [["k way", "k-way"], ["zaino k way", "zaini-k-way"]],
   "keyword_notes": {"zaino k way": "va sulla collection zaini"},
   "negatives": ["keeway", "moto"],
   "headlines": [["K-Way shop online", false], ["Regala un K-Way", true]],
   "descriptions": [["K-Way uomo e donna originali al 100%.", false]]
 }],
 "category_groups": [{
   "name": "Zaini", "sales_types": ["Zaini"], "ads_category": "Zaini",
   "slug": "zaini-uomo", "path1": "zaini", "path2": "uomo-donna",
   "keywords": [["zaino uomo", "zaini-uomo"], ["zaino donna", "zaini-donna"]],
   "negatives": ["trekking"], "headlines": [], "descriptions": []
 }],

 "negatives": {"use_base": true,
               "add": {"5. Negozio fisico": ["comune dello store"]},
               "remove": ["capri"],
               "category_only": {"9. Brand concorrenti": ["moncler"], "10. Brand della campagna Brand (smistamento)": ["k way", "kway"]}},

 "assets": {"sitelinks": [["Spedizione e resi", "Spedizione gratis con InPost", "Reso entro 14 giorni", "pages/spedizione-e-resi", false]],
            "callouts": ["Reso entro 14 giorni"],
            "snippets": [["Brand", ["K-Way", "Sprayground"]]],
            "location": {"label": "Store", "text": "Città dello store", "status": "Indirizzo da confermare", "comment": "..."}}
}
```

## Campi
- `brand_patterns`: una regex per OGNI brand venduto, anche quelli senza ad group. Serve a dire se una query è "brand" o "generica". Il testo è in minuscolo e i trattini diventano spazi prima del confronto. Metti gli errori di battitura frequenti visti in `explore/top_generic_*.csv` (es. "purai", "refrigue").
- `category_rules`: in ordine, vince la prima che corrisponde. Le più specifiche prima (pochette prima di borse, portafogli prima di borse).
- `brand_category_fallback`: categoria di default per i titoli prodotto senza parole riconoscibili (nomi di modello). Chiave = brand come scritto nel feed, minuscolo.
- `pattern_key`: chiave di `brand_patterns` che corrisponde al gruppo (default = name).
- `sales_names`: nomi del brand nell'export vendite. `ads_names`: nomi del brand nel report prodotti Google Ads (minuscolo). Possono differire ("Marcelo Burlon - County Of Milan").
- `sales_types` / `ads_category`: tipi prodotto dell'export vendite e categoria da `category_rules` per il gruppo di categoria.
- `slug`: slug della collection (diventa dominio/collections/slug); "" = homepage; un percorso con "/" (es. "pages/guida-taglie") resta com'è; un URL completo resta com'è.
- `keywords`: coppie [keyword a frase, slug]. Lo slug è l'URL finale a livello keyword.
- `headlines` / `descriptions`: coppie [testo, stagionale].
- `negatives` del gruppo: negative a frase di ad group (significati diversi, smistamento tra gruppi).
- `settings` (facoltativo): righe [impostazione, brand, categorie, perché] per il foglio Impostazioni. Usa "__BUDGET_B__" e "__BUDGET_C__" per collegare i budget di riferimento calcolati.
