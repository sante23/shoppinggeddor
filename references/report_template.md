# Report delle campagne

Il report è un documento da tenere e condividere col cliente o col team: crealo come artifact Docs se la sessione ha il tipo Docs, altrimenti con la skill docx o in markdown. Ogni sezione si apre con la sua conclusione e il suo numero, non con una premessa. Frasi brevi, cifre con unità, niente "questo documento illustra".

## Sezioni

1. **In sintesi**: cosa cambia senza Shopping e cosa facciamo. Quota di valore delle query con brand (periodo attuale e anno scorso) contro le generiche, con i ROAS. Offerta scelta, budget di partenza, copertura delle vendite dei gruppi scelti. Una riga sul file consegnato.
2. **Cosa dicono i dati**: spesa e valore Shopping al giorno, periodo attuale contro anno scorso (normalizza per giorni: i periodi hanno lunghezze diverse). Un grafico: per ogni brand il valore conversioni al giorno nei due periodi, a manubrio (punto grigio anno scorso, punto blu oggi), ordinato per il valore attuale; titolo = la scoperta ("MC2 cresce, K-Way cala"). Sotto: vendite e-commerce del periodo, quota dei primi brand, categoria principale, copertura del report termini di ricerca, dati mancanti (es. vendite dell'anno scorso non fornite).
3. **Campagna Brand**: tabella ad group | n. keyword | esempi a frase | URL principale | vendite periodo | ROAS Shopping attuale | ROAS anno scorso | note (negative particolari, ambiguità). Sotto: come sono gestiti i brand con nomi ambigui e quali brand restano fuori e perché.
4. **Campagna Categorie**: tabella ad group | keyword | esempi | URL principali uomo/donna | vendite | impressioni query generiche | ROAS query generiche anno scorso | negative dedicate. Sotto: categorie escluse (collection vuota, niente landing).
5. **Impostazioni, budget e asset**: tabella impostazione | valore | perché. Una nota sull'offerta (Massimizza conversioni conta ordini, non valore: quando passare al valore con ROAS target) e sui CPC Search più alti di Shopping.
6. **Keyword negative**: tabella lista | voci | esempi | campagne | costo e valore bloccati nei due periodi (da `neg_impact.csv`). Sotto: le query che convertivano e che le negative bloccano, con il valore, e come recuperarle se l'utente vuole.
7. **Annunci**: numero di RSA, limiti rispettati, promesse verificate sul sito con link, promesse lasciate fuori e perché, tono per brand, testi stagionali e quando cambiarli, pin opzionali.
8. **Da confermare e prossimi passi**: checklist (`- [ ]`) con indirizzo store, sovrapposizioni con campagne esistenti (brand protection), claim da verificare, controllo a 7-10 giorni, secondo giro di brand. Fonti in fondo (file usati, pagine del sito).

## Controlli prima di consegnare
- Ogni numero del report si ritrova in `totals.json`, `metrics.csv` o `neg_impact.csv`.
- Ogni keyword citata come esempio esiste nel plan.
- Ogni promessa citata è in `verified_claims`.
