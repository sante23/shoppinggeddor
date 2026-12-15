# Regole di importazione di Google Ads Editor

Verificate il 15/12/2026 (versione attuale: Editor 2.14). Solidità:
**A** = scritto nella guida Google. **B** = visto in un export vero di Editor 2.13.4 o in più fonti concordi. **C** = deduzione dai nomi nel pannello di Editor, da confermare con un export dell'utente.

## Formato del file
- Una riga = un solo elemento (campagna, località, keyword, annuncio...). Intestazioni in inglese; maiuscole e spazi non contano. (A)
- Testo Unicode UTF-16 con tabulazioni: è il formato che Google indica per i file salvati da Excel. Editor non importa .xls. (A)
- Più valori in una cella: punto e virgola. (A)
- Cella vuota = nessuna modifica; `[]` = cancella il valore. (A)
- Se un'impostazione di una campagna nuova manca o non si legge, Editor usa il suo valore predefinito **senza fermarsi**. Per questo il file scrive ogni impostazione che conta. (A)
- L'anteprima mostra solo 100 righe, ma importa tutto. (A)

## Colonne e valori
| Elemento | Colonne | Valori | |
|---|---|---|---|
| Ogni riga | Account, prima colonna | ID cliente `123-456-7890`, uguale su tutte le righe | B |
| Campagna | Campaign, Campaign Type, Networks, Budget, Campaign Status | `Search`; `Google Search`; maggiore di zero; `Paused` | A |
| | Budget type | `Daily` | B |
| | EU political ads | `Doesn't have EU political ads` | B |
| | Bid Strategy Type | `Maximize conversions`, `Maximize conversion value`, `Maximize clicks`, `Manual CPC` | B |
| | Targeting method, Exclusion method | `Location of presence` | colonna A, valore B |
| | AI Max, Text customization, Final URL expansion | `Disabled` | C |
| Località | Campaign, Location, ID | ID Google; per i paesi è 2000 + codice ISO (Italia 2380) | A/B |
| Gruppo | Campaign, Ad Group, Ad Group Status | `Enabled` | A |
| Keyword | Keyword, Criterion Type, Final URL, Status | `Phrase`, `Exact`, `Broad` | A |
| Negativa di gruppo | Campaign, Ad Group, Keyword, Criterion Type | `Negative Phrase` | A/B |
| Negativa di campagna | Campaign, Keyword, Criterion Type, gruppo vuoto | `Campaign Negative Phrase` | A/B |
| Annuncio RSA | Ad type, Headline 1-15, Description 1-4, Path 1-2, Final URL | `Responsive search ad` | A/B |
| Pin | Headline N position | `1`, `2`, `3` | A |
| Sitelink | Link Text, Description Line 1-2, Final URL | | A |
| Callout | Callout text | | A |
| Snippet | Header, Snippet Values | valori separati da `;` | colonne A, separatore dalla regola generale |
| Asset di account | Campaign = `<Account-level>` | Campaign **vuoto** crea invece un asset condiviso, non collegato | A |

## Differenze tra l'Excel e quello che vuole Editor
- Le negative di campagna nell'Excel sono `Negative Phrase` con gruppo vuoto: incollate così non sono negative di campagna. Diventano `Campaign Negative Phrase`.
- Le intestazioni degli snippet sono una lista chiusa, diversa per lingua. In italiano "Brand" non esiste: è "Marche". Le altre: Servizi, Stili, Tipi, Destinazioni, Corsi, Quartieri, Programmi, Copertura assicurativa, Corsi di studio, Hotel consigliati, Modelli.
- Lingua: da fine settembre 2026 Google l'ha tolta dalle campagne Search e abbina in base alla lingua degli annunci. La colonna Languages non viene scritta, salvo `--lingua`.
- Account: la guida dice che il file può avere una colonna account con gli ID cliente e tra le colonne elenca `Account ID`; chi ha avuto l'errore "A required account column is missing" lo ha risolto con `Account` e l'ID con i trattini. Se l'import non la riconosce, si sceglie dal menu a tendina o si rigenera con `--colonna "Account=Account ID"`.
- Località: nell'Excel la cella contiene anche l'opzione ("Italia, opzione Presenza") e a volte le esclusioni ("escludere Livigno"). Nel file entra solo il paese; l'opzione sta in Targeting method e le esclusioni sono un passaggio a mano.
- Target CPA e ROAS: il formato del valore nel CSV non è confermato, quindi restano da impostare a mano. Un ROAS letto male (4 invece di 400%) costa più di un passaggio manuale.

## Avvisi ed errori in Editor
- Icona gialla = avviso, non blocca la pubblicazione. Icona rossa = errore, l'elemento non si pubblica finché non si corregge. (A)
- Regola integrata "Not targeting Search Partners": avvisa sulle campagne Search con i partner spenti. Le regole integrate si possono mettere in pausa da Regole personalizzate. (A)
- Nell'elenco delle regole integrate non ce n'è una sulle offerte di gruppo (CPC, CPM, CPA, CPV): il motivo del triangolo su quei campi vuoti non è documentato. Visto in Editor con Massimizza le conversioni il 15/12/2026.
- Un gruppo può avere offerte di più tipi insieme: conta solo quella della strategia attiva, le altre restano salvate e ignorate. (A, Google Ads API)
- Il CPA target del gruppo vale solo se la campagna ha un CPA target, e in quel caso vince su quello della campagna. Altrimenti è ignorato. (A, Google Ads API)
- Creando un gruppo Search senza offerte, Google mette da solo un valore in CPC, CPM, CPM target e CPV target. (B)
- Importi sempre in unità intere: con i decimali un'installazione italiana potrebbe leggere 0.80 come 80. (C)
- Partner e Display non hanno una colonna propria: si spengono scrivendo solo `Google Search` in Networks. (A)
- Colonne delle offerte di gruppo: `Max CPC`, `Max CPM`, `Target CPA` (anche `CPA bid`), `Max CPV`, `Target CPM` (A); `Target CPV` (B).

## Limiti
Titoli 30 (3-15), descrizioni 90 (2-4), path 15, sitelink 25 con righe da 35 (due o nessuna), callout 25, snippet 3-10 valori da 25. Keyword 80 caratteri e 10 parole, senza `, ! @ % ^ ( ) = { } ; ~ < > ? \ | *`. Tre RSA attivi per gruppo. I caratteri cinesi, giapponesi e coreani valgono doppio.

## Fonti
- Colonne CSV: https://support.google.com/google-ads/editor/answer/57747
- Preparare il file, asset di account: https://support.google.com/google-ads/editor/answer/56368
- Colonna account, import su più account: https://support.google.com/google-ads/editor/answer/7412706
- Errore "A required account column is missing" e soluzione: https://krasenslavov.com/copy-google-ads-campaign/
- Offerte di più tipi sullo stesso gruppo: https://developers.google.com/google-ads/api/docs/campaigns/bidding/set-bids
- CPA target del gruppo: https://developers.google.cn/google-ads/api/rest/reference/rest/v7/customers.adGroups
- Offerte che Google mette da solo: https://www.mail-archive.com/adwords-api@googlegroups.com/msg112908.html
- Icone gialle e rosse: https://support.google.com/google-ads/editor/answer/30576
- Regole integrate: https://support.google.com/google-ads/editor/answer/7437941
- Passaggi dell'import: https://support.google.com/google-ads/editor/answer/30564
- Località nel CSV: https://support.google.com/google-ads/editor/answer/30573
- Sitelink: https://support.google.com/google-ads/editor/answer/56366
- Intestazioni snippet: https://developers.google.com/google-ads/api/reference/data/structured-snippet-headers
- AI Max acceso di base in Editor 2.14: https://searchengineland.com/google-ads-editor-2-14-rolls-out-with-ai-max-defaults-and-new-retention-controls-501674
- Lingua tolta dalle campagne Search: https://support.google.com/google-ads/answer/1722078
- Valori ripresi da un export di Editor 2.13.4: https://github.com/matas-offpixel/meta-campaign-builder/pull/1038
