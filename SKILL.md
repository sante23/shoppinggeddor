---
name: shoppinggeddor
description: Shoppinggeddor crea campagne Google Ads Search per brand e per categoria che sostituiscono le Shopping di un e-commerce (moda e retail). Parte da vendite e report Google Ads e consegna analisi, ad group, keyword a frase con URL dalla sitemap, negative, annunci RSA con 15 titoli e 4 descrizioni, Excel per Google Ads Editor e report. Usala quando si parla di stop o fine delle Shopping, di spostare Shopping su Search o di campagne Search per i brand o le categorie più vendute di un cliente, anche se la skill non viene nominata.
---

# Shoppinggeddor v0.3

Versione corrente: **0.3** (15/12/2026). Aggiornamenti e versioni: vedi in fondo.

Trasforma la domanda che passava dalle Shopping in due campagne Search: **Brand** (un ad group per brand) e **Categorie** (un ad group per tipo di prodotto). Il punto di partenza sono i dati del cliente, non le ipotesi: quasi sempre la maggior parte del valore arriva da ricerche che contengono il nome di un brand venduto, e le ricerche generiche rendono meno. Il lavoro serve a misurarlo, a costruire le campagne di conseguenza e a scrivere annunci che promettono solo quello che il sito mantiene.

## Cosa serve

Dall'utente:
- Export vendite e-commerce per brand e tipo di prodotto degli ultimi 30 giorni (es. Shopify "Articoli venduti online x Brand"); se c'è, lo stesso export per la stessa stagione dell'anno scorso.
- Report Google Ads prodotti (Item ID, Brand, Product title, costo, conversioni o costo/conv. e valore/costo) e report termini di ricerca, per gli ultimi 30 giorni e per la stessa stagione dell'anno scorso.
- URL della sitemap, località dello store fisico, strategia di offerta (se non la dice: Massimizza le conversioni e lo scrivi nel report), eventuali liste di negative proprie.

L'elenco preciso dei report e delle colonne riconosciute dagli script è nel `README.md`, sezione "Come usarla": se l'utente chiede cosa esportare, rispondi da lì.

Se manca qualcosa di essenziale (i report Google Ads del periodo attuale, il dominio), chiedilo con una domanda sola. Il resto si assume e si scrive nel report. Se il progetto ha documenti sul tono dei brand o sui target, leggili prima di scrivere i testi.

## Flusso di lavoro

Apri una task list con questi passi: lavoro lungo, l'utente deve vedere a che punto sei.

### 1. Carica i file
```bash
python scripts/load_reports.py --work WORKDIR /percorso/file1.csv /percorso/file2.csv ...
```
Riconosce da solo report prodotti, termini di ricerca ed export vendite, assegna i periodi (attuale e anno scorso) e scarta i duplicati. Leggi le righe `MANCA:` in fondo: un periodo assente va detto nel report.

### 2. Verifica il sito
La shell di solito non raggiunge i siti: usa WebFetch.
- Sitemap: apri l'indice, poi la sitemap delle collection in italiano. Salva gli slug, uno per riga, in `WORKDIR/sitemap_slugs.txt`.
- Promesse: homepage (footer, banner, recensioni), pagina spedizioni e resi, contatti. Annota cosa dice oggi il sito su spedizione, resi, pagamenti a rate, recensioni, originalità, store.
- Collection dubbie: se una categoria o un brand ha una collection che potrebbe essere vuota (prodotti stagionali, mystery box), aprila. Senza prodotti non si usa come atterraggio.

### 3. Primo giro di analisi
Scrivi un `plan.json` con `client`, `brand_patterns` (una regex per ogni brand venduto, con varianti e errori di battitura), `category_rules`, `brand_category_fallback`. Schema in `references/plan_schema.md`, esempio completo in `assets/example_plan.json` (partire da quello fa risparmiare tempo: le regole di categoria e i brand moda sono riutilizzabili).
```bash
python scripts/analyze.py --work WORKDIR --plan plan.json
```
In `WORKDIR/explore/` trovi le tabelle per decidere: vendite per brand e tipo, Shopping per brand e categoria nei due periodi, query brand contro generiche, top query per brand, top query generiche e i token più frequenti delle generiche (utili per trovare concorrenti, retailer ed errori di battitura). Se tra le generiche compaiono errori di battitura dei brand venduti, aggiungili a `brand_patterns` e rilancia.

### 4. Scegli gli ad group
- **Brand**: incrocia vendite del periodo, valore Shopping dell'anno scorso e volume delle query brand. Di solito 10-15 gruppi. Lascia fuori i brand con poche ricerche (sotto qualche centinaio di impressioni brand al mese), quelli senza prodotti nel report prodotti attuale (fuori stock o fuori feed) e quelli senza collection. Il nome del negozio stesso può essere un gruppo, ma chiedi o segnala se esiste già una campagna brand protection.
- **Categorie**: i tipi di prodotto con più vendite, unendo le varianti dello stesso tipo (es. "Pochette" e "Pochette e borselli"). Niente gruppi separati per genere: il genere si gestisce con l'URL a livello keyword.
- Segna nel report cosa resta fuori e perché.

### 5. Keyword
- Solo corrispondenza a frase: tiene le query vicine al brand e lontane da brand simili o concorrenti.
- Il solo nome del brand come keyword va bene solo se il nome non significa altro. Se è una parola comune, una città o un altro brand (Mou = caramella, Hunter = videogiochi e un modello Refrigiwear, Colmar = città francese), usa sempre brand + prodotto ("stivali mou") e aggiungi negative di ad group per gli altri significati, prese da `explore/top_queries_brand.csv`.
- Aggiungi errori di battitura frequenti e nomi di linee o modelli che compaiono nei titoli prodotto attuali.
- Controlla le collisioni tra gruppi: un modello di un brand che si chiama come un altro brand va nel gruppo giusto e diventa negativa nell'altro.
- URL a livello keyword: la collection più specifica (zaini del brand, collection uomo o donna).
- Categorie: keyword sempre con genere o qualificatore ("piumino donna", "borsello uomo"), mai il solo nome della categoria.

### 6. Negative
Parti da `references/negative_lists_it.json` (8 liste per entrambe le campagne: marketplace, usato e non originale, informativo, post-vendita, negozio fisico con città e outlet village, lavoro, B2B, sito ufficiale e login). Nel plan:
- `add`: la città dello store e i comuni vicini, i retailer concorrenti visti nei dati.
- `remove`: città o parole che sono anche nomi di prodotti del cliente (es. un pantalone che porta il nome di una località, "capri").
- `category_only`: i brand concorrenti (parti da `competitors_fashion`, togli quelli che il cliente vende) e lo smistamento, cioè i nomi dei brand con un ad group, così le loro ricerche vanno alla campagna Brand.
```bash
python scripts/negatives.py --work WORKDIR --plan plan.json --base references/negative_lists_it.json
```
Risolvi ogni conflitto segnalato. Leggi `neg_impact.csv`: le query che convertivano e che una lista blocca (es. "nome-negozio città", "brand sito ufficiale") vanno nel report con il loro valore, lasciando decidere l'utente.

### 7. Testi
Segui `references/copy_guidelines.md`: limiti, personalizzazione, promesse verificate, tono per brand, testi stagionali, italiano non da chatbot. Scrivi titoli e descrizioni nel plan, metti le promesse da evitare in `banned_phrases`, poi:
```bash
python scripts/validate_plan.py --plan plan.json --sitemap WORKDIR/sitemap_slugs.txt
```
Correggi finché non restano errori.

### 8. Excel
Rilancia `analyze.py` (ora calcola le metriche per ad group), poi:
```bash
python scripts/build_xlsx.py --plan plan.json --work WORKDIR --out OUTPUT.xlsx
```
Ricalcola le formule con `scripts/recalc.py` della skill xlsx e rileggi il file: nessun "Troppo lungo" e budget valorizzati. Fogli: Leggimi, Titoli e descrizioni, Annunci (Editor), Keyword, Negative, Asset, Impostazioni, Dati ad group. Gli ultimi tre fogli per Editor hanno intestazioni in inglese. Nomina il file senza caratteri speciali (es. `Cliente_Search_Brand_Categorie_annunci.xlsx`).

### 9. Report
Segui `references/report_template.md`. Numeri da `totals.json`, `metrics.csv` e `neg_impact.csv`, nessuno a memoria.

### 10. Controllo e consegna
- Ogni numero del report si ritrova nei file di analisi; ogni promessa negli annunci è tra quelle verificate sul sito.
- Invia l'Excel con SendUserFile.
- Nel messaggio finale: due o tre scoperte, le scelte fatte (offerta, budget, cosa è rimasto fuori) e cosa va confermato prima di pubblicare (indirizzo dello store per l'asset località, sovrapposizioni con campagne esistenti, claim dubbi).
- Se la sessione è legata a un progetto, salva `plan.json` nel progetto: servirà per aggiornare le campagne o rifare il lavoro il mese dopo.

## Impostazioni di default
- Rete di ricerca, solo Ricerca Google; partner e Display spenti all'inizio.
- Località: il paese servito, opzione "Presenza". Lingua del sito.
- AI Max, espansione URL finale e asset creati automaticamente spenti: allargherebbero le query oltre le keyword a frase e cambierebbero i testi approvati.
- Offerta: quella scelta dall'utente. Con Massimizza le conversioni il budget è l'unico freno, e conta gli ordini, non il loro valore. Nel report suggerisci quando passare a Massimizza il valore di conversione con ROAS target (di solito dopo 4-6 settimane e almeno 30 conversioni per campagna).
- Budget di partenza: la spesa giornaliera che Shopping aveva sulle stesse ricerche (`budget_ref_*` in `totals.json`). Su Search i CPC sono di solito più alti: da ricontrollare dopo 7-10 giorni.
- Asset: sitelink (spedizioni e resi, guida taglie, uomo, donna, nuovi arrivi, eventuali collection stagionali), callout con le promesse verificate, snippet strutturati Brand e Tipi, località dello store tramite Google Business Profile.

## Versione e aggiornamenti
Quando l'utente chiede di modificare la skill:
1. Applica le modifiche.
2. Aumenta la versione di 0.1 (0.1 → 0.2 → 0.3...) nel titolo, nella riga "Versione corrente" con la data del giorno e nel campo `skill_version` di `assets/example_plan.json`.
3. Aggiungi una riga al changelog qui sotto: versione, data, cosa è cambiato in una frase.
4. Reimpacchetta con lo stesso nome, `shoppinggeddor`, così l'aggiornamento sostituisce la versione precedente.
5. Pubblica nel repo pubblico GitHub `sante23/shoppinggeddor`: file aggiornati nella radice, pacchetto in `release/shoppinggeddor-vX.Y.skill` (i vecchi restano), riga nuova nella tabella versioni del `README.md`. Il repo è pubblico: niente nomi di clienti, domini, indirizzi o dati di vendita nei file.

## Changelog
- **0.3** (15/12/2026): elenco dei report e delle colonne da allegare nel README; `load_reports.py` legge anche i numeri in formato italiano (1.234,50).
- **0.2** (15/12/2026): repo pubblico dedicato `sante23/shoppinggeddor`; esempio anonimizzato in `assets/example_plan.json` (cliente "Esempio Moda"); riferimenti al cliente tolti da regole e schema.
- **0.1** (14/12/2026): prima versione, nata dalle campagne Search Brand e Categorie di un e-commerce moda multibrand dopo lo stop delle Shopping. Script per caricare i report, analizzare, controllare le negative e costruire l'Excel; regole per i testi; schema del report.
