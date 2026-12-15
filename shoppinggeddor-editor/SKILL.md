---
name: shoppinggeddor-editor
description: Trasforma l'Excel prodotto da shoppinggeddor (Annunci, Keyword, Negative, Asset, Impostazioni) nei file CSV da importare in Google Ads Editor, per qualsiasi cliente, controllando prima tutto quello che farebbe fallire l'import. Usala quando si chiede di importare, caricare o portare su Google Ads Editor le campagne Search Brand e Categorie, di avere il "file per Editor" o il CSV di un cliente, o quando un import da quell'Excel dà errori, anche se la skill non viene nominata.
---

# Shoppinggeddor Editor v0.3

Versione corrente: **0.3** (15/12/2026).

Prende l'Excel di shoppinggeddor, quello che il team legge e corregge, e ne ricava i file che Google Ads Editor importa davvero. Serve un passaggio a parte perché l'Excel non è importabile così com'è: i fogli sono separati, i testi sono formule, le negative di campagna hanno un tipo che Editor non interpreta come tale e le impostazioni sono scritte in italiano per chi legge.

Funziona con ogni cliente che usa lo stesso formato. Campagne, gruppi, budget, offerta, paese e lingua arrivano dall'Excel: nello script non c'è niente di scritto per un cliente.

## Flusso

### 1. Converti
```bash
python scripts/convert.py EXCEL.xlsx --account 123-456-7890 --offerte WORKDIR/metrics.csv --out CARTELLA --nome Nome_Cliente
```
`--account` è l'ID cliente Google Ads e finisce nella prima colonna, `Account`, su ogni riga: senza, Editor può rifiutare il file con "A required account column is missing". Cercalo nella richiesta, nell'Excel (riga "ID account" del foglio Impostazioni, che lo script legge da solo) e nei file del progetto. Se non c'è, chiedilo: sta in alto a destra in Google Ads e nell'elenco account di Editor. Non dedurlo e non riusare quello di un altro cliente, perché le campagne finirebbero nel suo account. Vuole l'account del cliente, non quello amministratore (MCC).

`--offerte` compila le offerte dei gruppi di annunci, che altrimenti Editor segna in giallo. `metrics.csv` è quello scritto da `analyze.py` di shoppinggeddor: il CPC massimo diventa il doppio del CPC medio, il CPA target il costo per conversione reale del gruppo. Se il file non c'è più, usa valori unici concordati con l'utente: `--offerte "cpc=1,cpa=40"`.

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
- **Da fare a mano**: riportali sempre. Sono le cose che il file non può portare (target CPA o ROAS, asset località, località da escludere).

### 4. Consegna
Invia i CSV con SendUserFile e spiega l'import in poche righe, con i numeri che l'utente deve ritrovare in Editor:

1. In Editor scarica le modifiche recenti dell'account giusto.
2. Account > Importa > Da file, scegli il file 1. Va bene anche Importa dall'elenco account: la colonna Account dice a Editor dove mettere ogni riga. Nell'anteprima le colonne devono essere tutte riconosciute; se una non lo è, sceglila dal menu a tendina e segnala quale.
3. Confronta i conteggi (campagne, gruppi, keyword, annunci, negative).
4. Seleziona le campagne nuove e guarda il pannello: **AI Max, personalizzazione del testo ed espansione dell'URL finale spenti**, località giusta con "Presenza", dichiarazione UE compilata.
5. Se gli asset servono a livello account, importa il file 2.
6. Verifica modifiche, poi Pubblica. I triangoli gialli non fermano la pubblicazione, i segni rossi sì (vedi sotto). Le campagne sono in pausa: si attivano quando tutto torna.

Di' chiaramente che il file è controllato sulle regole ma non provato dentro Editor, a meno che non sia successo davvero. Chiedi di non aprire e risalvare i CSV con Excel: le correzioni si fanno nell'Excel di partenza e si rigenera.

Se nell'account c'è già una campagna con lo stesso nome, l'import la modifica invece di crearne una nuova: ricordalo quando il file viene rigenerato dopo un primo caricamento. Cambiare i testi di un annuncio già pubblicato crea un annuncio nuovo accanto al vecchio.

## Triangoli gialli e segni rossi
Per la guida di Google il giallo è un avviso e non impedisce di pubblicare; il rosso è un errore e va corretto. Se l'utente manda uno screenshot con campi segnati, guarda prima il colore.

- **Includi partner di ricerca, Includi Rete Display su "Disattivato"**: è la scelta voluta. Editor ha una regola integrata che avvisa quando i partner sono spenti.
- **CPC max, CPM, CPA target, CPV vuoti nel gruppo di annunci**: si compilano con `--offerte`. Con Massimizza le conversioni o il valore non cambiano niente, perché Google usa solo l'offerta della strategia attiva. Mai valori di comodo come 0,01: il giorno in cui si passa al CPC manuale o a un CPA target diventerebbero un limite vero e fermerebbero il gruppo. Se l'utente mette un CPA target sulla campagna, ricordagli che quello del gruppo vince e va rivisto.
- **Campagne già importate in Editor**: non serve rifare tutto. `--offerte ... --solo-offerte` scrive `Nome_Cliente_3_offerte_gruppi_editor.csv`, che aggiorna solo quei campi nei gruppi con lo stesso nome.
- **Segno rosso**: apri la riga e leggi il testo sotto il pannello di modifica. Se dipende dal file, correggi l'Excel o lo script e rigenera.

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
| `--account 123-456-7890` | Sempre, salvo che l'ID sia già nell'Excel. Accetta anche le 10 cifre di fila |
| `--senza-account` | Solo se l'utente vuole un file senza colonna Account, per esempio per incollarlo in più account |
| `--offerte metrics.csv` | Sempre, se c'è il `metrics.csv` di shoppinggeddor. In alternativa `"cpc=1,cpa=40"`, in euro interi |
| `--solo-offerte` | Le campagne sono già in Editor e mancano solo le offerte dei gruppi |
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
- **0.3** (15/12/2026): offerte dei gruppi compilate con i dati reali (`--offerte`) e file a parte per aggiornare i gruppi già importati (`--solo-offerte`).
- **0.2** (15/12/2026): colonna Account con l'ID cliente su ogni riga, obbligatoria; letta anche "Italia, opzione Presenza" e separate le località da escludere; spiegati i triangoli gialli di Editor.
- **0.1** (15/12/2026): prima versione. Conversione generica per cliente, blocco sugli errori, rilettura automatica, confronto con un export di Editor.
