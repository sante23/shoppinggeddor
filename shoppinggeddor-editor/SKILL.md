---
name: shoppinggeddor-editor
description: Trasforma l'Excel prodotto da shoppinggeddor (Annunci, Keyword, Negative, Asset, Impostazioni) nei file CSV da importare in Google Ads Editor, per qualsiasi cliente, controllando prima tutto quello che farebbe fallire l'import. Usala quando si chiede di importare, caricare o portare su Google Ads Editor le campagne Search Brand e Categorie, di avere il "file per Editor" o il CSV di un cliente, o quando un import da quell'Excel dà errori, anche se la skill non viene nominata.
---

# Shoppinggeddor Editor v0.1

Versione corrente: **0.1** (15/12/2026).

Prende l'Excel di shoppinggeddor, quello che il team legge e corregge, e ne ricava i file che Google Ads Editor importa davvero. Serve un passaggio a parte perché l'Excel non è importabile così com'è: i fogli sono separati, i testi sono formule, le negative di campagna hanno un tipo che Editor non interpreta come tale e le impostazioni sono scritte in italiano per chi legge.

Funziona con ogni cliente che usa lo stesso formato. Campagne, gruppi, budget, offerta, paese e lingua arrivano dall'Excel: nello script non c'è niente di scritto per un cliente.

## Flusso

### 1. Converti
```bash
python scripts/convert.py EXCEL.xlsx --out CARTELLA --nome Nome_Cliente
```
Escono due file:
- `Nome_Cliente_1_campagne_editor.csv`: campagne in pausa, località, gruppi, keyword, annunci, negative.
- `Nome_Cliente_2_asset_editor.csv`: sitelink, callout, snippet. Sta a parte perché gli asset a livello account valgono per **tutte** le campagne dell'account, anche quelle già attive: importarli è una scelta, non un effetto collaterale.

Lo script rilegge da solo i file scritti (`check_import.py`) e li confronta con l'Excel.

### 2. Se si ferma
Con un errore che Editor rifiuterebbe non scrive niente ed elenca foglio e riga. Non aggirarlo:
- Errori di forma con una sola soluzione possibile (uno spazio nell'URL, il nome di un gruppo scritto in due modi): correggi una **copia** dell'Excel, rilancia e di' cosa hai cambiato.
- Testi oltre il limite, budget, località, strategia: proponi la correzione e fattela confermare, perché cambiano quello che il cliente ha approvato.

Nelle correzioni con openpyxl apri il file senza `data_only`, altrimenti perdi le formule. Titoli e descrizioni si correggono nel foglio "Titoli e descrizioni"; "Annunci (Editor)" li richiama.

### 3. Leggi gli avvisi
Non bloccano l'import ma contano:
- **Negativa che blocca una keyword**: l'import riesce e quella keyword non uscirà mai. Va deciso con l'utente.
- **Testi stagionali**: se la stagione è passata, non consegnare senza dirlo.
- **Da fare a mano**: riportali sempre. Sono le cose che il file non può portare (target CPA o ROAS, asset località).

### 4. Consegna
Invia i CSV con SendUserFile e spiega l'import in poche righe, con i numeri che l'utente deve ritrovare in Editor:

1. In Editor scarica le modifiche recenti dell'account giusto.
2. Account > Importa > Da file, scegli il file 1. Nell'anteprima le colonne devono essere tutte riconosciute; se una non lo è, sceglila dal menu a tendina e segnala quale.
3. Confronta i conteggi (campagne, gruppi, keyword, annunci, negative).
4. Seleziona le campagne nuove e guarda il pannello: **AI Max, personalizzazione del testo ed espansione dell'URL finale spenti**, località giusta con "Presenza", dichiarazione UE compilata.
5. Se gli asset servono a livello account, importa il file 2.
6. Verifica modifiche, poi Pubblica. Le campagne sono in pausa: si attivano quando tutto torna.

Di' chiaramente che il file è controllato sulle regole ma non provato dentro Editor, a meno che non sia successo davvero. Chiedi di non aprire e risalvare i CSV con Excel: le correzioni si fanno nell'Excel di partenza e si rigenera.

Se nell'account c'è già una campagna con lo stesso nome, l'import la modifica invece di crearne una nuova: ricordalo quando il file viene rigenerato dopo un primo caricamento. Cambiare i testi di un annuncio già pubblicato crea un annuncio nuovo accanto al vecchio.

## Il passaggio su AI Max
Da Editor 2.14 (novembre 2026) ogni nuova campagna Search nasce con AI Max, testi generati ed espansione dell'URL **accesi**. Le campagne di shoppinggeddor si reggono su keyword a frase, testi approvati e URL scelti, quindi il file li scrive spenti in modo esplicito. I nomi di queste tre colonne non sono nella documentazione pubblica di Google: è il motivo per cui le campagne partono in pausa e il punto 4 dell'import non va saltato.

## Quando c'è un export vero
Un export di Editor dell'utente (Account > Esporta, anche una sola campagna Search) toglie ogni dubbio sui nomi usati dalla sua versione:
```bash
python scripts/check_import.py FILE_1.csv --riferimento EXPORT.csv
```
Se una colonna o un valore risulta scritto in modo diverso, rilancia la conversione con `--colonna "AI Max=Nome giusto"` o `--valore "AI Max=Valore giusto"` e annota la scoperta in `references/regole_editor.md`, proponendo l'aggiornamento della skill. Proponi questo controllo la prima volta che si usa la skill, dopo un aggiornamento di Editor, o se l'import segnala una colonna sconosciuta.

## Opzioni
| Opzione | Quando |
|---|---|
| `--stato enabled` | L'utente vuole le campagne già attive. Di base sono in pausa |
| `--budget "Campagna=120"` | Budget mancante o diverso dall'Excel. Ripetibile |
| `--localita "ID:Nome"` | Regioni, città o paesi che lo script non conosce. ID dalla tabella geotargets di Google |
| `--pin` | Blocca in posizione 1 i titoli segnati in "Pin suggerito". Nell'Excel è facoltativo, quindi di base no |
| `--politica-ue si` | La campagna fa pubblicità politica. Di base dichiara di no |
| `--lingua it` | Solo se l'account mostra ancora la lingua nelle campagne Search: Google l'ha tolta da settembre 2026 |
| `--solo-controllo` | Trova i problemi senza scrivere file |

## Regole e fonti
`references/regole_editor.md` ha colonne, valori, limiti e quanto è solida ogni informazione. Leggilo se l'import dà un errore inatteso o prima di modificare gli script.

## Versione e aggiornamenti
A ogni modifica: aumenta la versione di 0.1 nel titolo e in "Versione corrente", aggiungi una riga al changelog e ripacchetta con lo stesso nome, `shoppinggeddor-editor`.

## Changelog
- **0.1** (15/12/2026): prima versione. Conversione generica per cliente, blocco sugli errori, rilettura automatica, confronto con un export di Editor.
