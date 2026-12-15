# Shoppinggeddor

Skill per Claude che costruisce le campagne Google Ads Search **Brand** e **Categorie** con cui un e-commerce sostituisce le Shopping. Lavora sui dati del cliente: vendite per brand e tipo di prodotto, report prodotti e termini di ricerca di Google Ads, sitemap del sito.

Versione corrente: **0.3** (15/12/2026)

## Cosa consegna

- Analisi: quanto valore arriva dalle ricerche con il nome di un brand rispetto a quelle generiche, confronto con la stessa stagione dell'anno scorso, budget di partenza.
- Un ad group per brand e uno per categoria, con keyword a frase e URL finali presi dalla sitemap (anche a livello di keyword, per mandare uomo e donna sulla collection giusta).
- Negative in 8 liste comuni più concorrenti e smistamento tra le due campagne, con il controllo dei conflitti e l'impatto sui termini di ricerca storici.
- Annunci adattabili con 15 titoli fino a 30 caratteri e 4 descrizioni fino a 90, con solo le promesse che il sito del cliente mantiene oggi.
- Excel pronto per Google Ads Editor e report delle campagne.

## Installazione

- **Claude (app e web):** scarica [release/shoppinggeddor-v0.3.skill](release/shoppinggeddor-v0.3.skill) e caricalo dove si gestiscono le skill.
- **Claude Code:** `git clone https://github.com/sante23/shoppinggeddor.git ~/.claude/skills/shoppinggeddor`
- **Skill per l'import in Editor:** scarica [release/shoppinggeddor-editor-v0.3.skill](release/shoppinggeddor-editor-v0.3.skill) e caricalo allo stesso modo. Con Claude Code, dopo il clone: `ln -s ~/.claude/skills/shoppinggeddor/shoppinggeddor-editor ~/.claude/skills/shoppinggeddor-editor`

## Dall'Excel a Google Ads Editor

`shoppinggeddor-editor` è una seconda skill, separata, che trasforma l'Excel nei CSV da importare in Google Ads Editor (Account > Importa > Da file). Vale per ogni cliente con lo stesso formato di Excel: campagne, gruppi, budget, offerta e paese vengono letti dal file.

- Scrive un file con campagne, località, gruppi, keyword, annunci e negative, e uno a parte con sitelink, callout e snippet, che a livello account valgono per tutte le campagne.
- Se trova qualcosa che Editor rifiuterebbe (testi lunghi, URL rotti, gruppi inesistenti) non scrive niente e indica foglio e riga.
- Le campagne arrivano in pausa, con AI Max, testi generati ed espansione dell'URL spenti: da Editor 2.14 sono accesi di base nelle nuove Search.
- Le offerte dei gruppi (CPC massimo, CPA target) si compilano con i dati del cliente: con le strategie automatiche non cambiano niente, ma Editor segna in giallo i campi vuoti.
- La prima colonna è l'ID account Google Ads del cliente, ripetuto su ogni riga: senza, Editor può rifiutare il file.

Per usarla: allega l'Excel e scrivi "preparami il file per Google Ads Editor, account 123-456-7890" con l'ID del cliente. I CSV sono controllati sulle regole di Google, ma la prima volta conviene confrontarli con un export del proprio Editor: la skill spiega come.

## Come usarla

Allega tutti i file nella stessa richiesta e scrivi, per esempio: "con lo stop delle Shopping creiamo le Search per brand e categorie per questo cliente".

I file vanno bene esportati in inglese o in italiano, con i numeri in formato inglese (1,234.50) o italiano (1.234,50). Le colonne in più non danno fastidio: vengono ignorate.

### Riepilogo dei file

| File | Periodo | Obbligatorio |
| --- | --- | --- |
| 1. Report prodotti Google Ads | Ultimi 30 giorni | Sì |
| 1. Report prodotti Google Ads | Stessa stagione dell'anno scorso | Consigliato |
| 2. Report termini di ricerca Google Ads | Ultimi 30 giorni | Sì |
| 2. Report termini di ricerca Google Ads | Stessa stagione dell'anno scorso | Consigliato |
| 3. Vendite e-commerce per brand e tipo di prodotto | Ultimi 30 giorni | Sì |
| 3. Vendite e-commerce per brand e tipo di prodotto | Stessa stagione dell'anno scorso | Facoltativo |

"Stessa stagione dell'anno scorso" vuol dire i mesi che stanno per arrivare, presi un anno prima: lavorando a dicembre, per esempio, dicembre e gennaio dell'anno scorso.

### 1. Report prodotti Google Ads

Report delle campagne Shopping e Performance Max a livello di prodotto, esportato in CSV dall'editor dei report di Google Ads. Lascia le due righe che Google mette sopra la tabella (nome del report e intervallo di date): la skill legge il periodo da lì.

| Dato | Nome della colonna (inglese / italiano) | Serve |
| --- | --- | --- |
| ID prodotto | Item ID / ID articolo | Sì, riconosce il report da questa colonna |
| Brand | Brand / Marca | Sì |
| Titolo prodotto | Product Title / Titolo prodotto | Sì |
| Tipo di prodotto | Product type (1st level) / Tipo di prodotto (1° livello) | Consigliato |
| Impressioni | Impr. / Impressioni | Sì |
| Clic | Clicks / Clic | Sì |
| Costo | Cost / Costo | Sì |
| Conversioni | Conversions / Conversioni, oppure Cost / conv. / Costo/conv. | Sì, una delle due |
| Valore conversioni | Conv. value / Valore conv., oppure Conv. value / cost / Valore conv./costo | Sì, una delle due |

### 2. Report termini di ricerca Google Ads

Termini di ricerca delle stesse campagne, stesso formato e stesse due righe iniziali.

| Dato | Nome della colonna (inglese / italiano) | Serve |
| --- | --- | --- |
| Termine di ricerca | Search term / Termine di ricerca | Sì, riconosce il report da questa colonna |
| Impressioni | Impr. / Impressioni | Sì |
| Clic | Clicks / Clic | Sì |
| Costo | Cost / Costo | Sì |
| Conversioni | Conversions / Conversioni, oppure Cost / conv. / Costo/conv. | Sì, una delle due |
| Valore conversioni | Conv. value / Valore conv., oppure Conv. value / cost / Valore conv./costo | Sì, una delle due |

### 3. Vendite e-commerce

Vendite online per brand e tipo di prodotto, per esempio il report Shopify "Articoli venduti online x Brand" in CSV. Se il nome del file contiene le date (`..._2026-11-14_-_2026-12-14.csv`, come negli export Shopify), la skill legge il periodo da lì.

| Dato | Nome della colonna | Serve |
| --- | --- | --- |
| Brand | Venditore del prodotto / Product vendor / Vendor / Brand / Fornitore | Sì |
| Tipo di prodotto | Tipo di prodotto / Product type | Sì |
| Vendite | Vendite totali / Total sales / Vendite nette / Net sales | Sì |
| Articoli venduti | Articoli venduti netti / Net items sold / Articoli venduti / Quantity | Consigliato |
| Resi | Storni vendite totali / Returns / Resi | Facoltativo |
| Ordini | Ordini / Orders | Facoltativo |

### Da scrivere nella richiesta

- URL della sitemap del sito (es. `https://www.sito.it/sitemap.xml`).
- Città o indirizzo dello store fisico, se c'è.
- Strategia di offerta (se non la indichi: Massimizza le conversioni).
- Eventuali negative già usate dal cliente e documenti sul tono dei brand.

## File

- `SKILL.md`: il flusso di lavoro in dieci passi e le impostazioni di default.
- `scripts/`: caricamento dei report (`load_reports.py`), analisi (`analyze.py`), negative (`negatives.py`), controlli sui testi (`validate_plan.py`), Excel (`build_xlsx.py`).
- `references/`: regole per i testi, liste base di negative, schema di `plan.json`, struttura del report.
- `assets/example_plan.json`: un piano completo di 27 ad group per un e-commerce moda di esempio.
- `shoppinggeddor-editor/`: la skill per l'import in Google Ads Editor, con i suoi script e le regole con le fonti. Ha un pacchetto suo e non va inclusa in quello di `shoppinggeddor`.
- `release/`: i pacchetti `.skill` di ogni versione.

Richiede Python con `pandas` e `openpyxl`.

## Versioni

| Versione | Data | Note |
| --- | --- | --- |
| 0.3 | 15/12/2026 | Elenco dei report e delle colonne da allegare; numeri in formato italiano |
| 0.2 | 15/12/2026 | Repo pubblico dedicato, esempio anonimizzato |
| 0.1 | 14/12/2026 | Prima versione (non pubblica) |

### shoppinggeddor-editor

| Versione | Data | Note |
| --- | --- | --- |
| 0.3 | 15/12/2026 | Offerte dei gruppi di annunci compilate con CPC e costo per conversione reali; file a parte per i gruppi già importati |
| 0.2 | 15/12/2026 | Colonna Account obbligatoria, lettura di "opzione Presenza" e delle località da escludere, guida ai triangoli gialli |
| 0.1 | 15/12/2026 | Prima versione: dall'Excel ai CSV per Google Ads Editor |
