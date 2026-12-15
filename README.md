# Shoppinggeddor

Skill per Claude che costruisce le campagne Google Ads Search **Brand** e **Categorie** con cui un e-commerce sostituisce le Shopping. Lavora sui dati del cliente: vendite per brand e tipo di prodotto, report prodotti e termini di ricerca di Google Ads, sitemap del sito.

Versione corrente: **0.2** (15/12/2026)

## Cosa consegna

- Analisi: quanto valore arriva dalle ricerche con il nome di un brand rispetto a quelle generiche, confronto con la stessa stagione dell'anno scorso, budget di partenza.
- Un ad group per brand e uno per categoria, con keyword a frase e URL finali presi dalla sitemap (anche a livello di keyword, per mandare uomo e donna sulla collection giusta).
- Negative in 8 liste comuni più concorrenti e smistamento tra le due campagne, con il controllo dei conflitti e l'impatto sui termini di ricerca storici.
- Annunci adattabili con 15 titoli fino a 30 caratteri e 4 descrizioni fino a 90, con solo le promesse che il sito del cliente mantiene oggi.
- Excel pronto per Google Ads Editor e report delle campagne.

## Installazione

- **Claude (app e web):** scarica [release/shoppinggeddor-v0.2.skill](release/shoppinggeddor-v0.2.skill) e caricalo dove si gestiscono le skill.
- **Claude Code:** `git clone https://github.com/sante23/shoppinggeddor.git ~/.claude/skills/shoppinggeddor`

## Uso

Dai a Claude:
1. l'export vendite per brand e tipo di prodotto degli ultimi 30 giorni;
2. i report Google Ads prodotti e termini di ricerca, ultimi 30 giorni e stessa stagione dell'anno scorso;
3. URL della sitemap, città dello store fisico e strategia di offerta.

Poi chiedi, per esempio: "con lo stop delle Shopping creiamo le Search per brand e categorie per questo cliente".

## File

- `SKILL.md`: il flusso di lavoro in dieci passi e le impostazioni di default.
- `scripts/`: caricamento dei report (`load_reports.py`), analisi (`analyze.py`), negative (`negatives.py`), controlli sui testi (`validate_plan.py`), Excel (`build_xlsx.py`).
- `references/`: regole per i testi, liste base di negative, schema di `plan.json`, struttura del report.
- `assets/example_plan.json`: un piano completo di 27 ad group per un e-commerce moda di esempio.
- `release/`: i pacchetti `.skill` di ogni versione.

Richiede Python con `pandas` e `openpyxl`.

## Versioni

| Versione | Data | Note |
| --- | --- | --- |
| 0.2 | 15/12/2026 | Repo pubblico dedicato, esempio anonimizzato |
| 0.1 | 14/12/2026 | Prima versione (non pubblica) |
