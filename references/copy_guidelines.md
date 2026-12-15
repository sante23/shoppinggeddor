# Regole per titoli e descrizioni (RSA)

## Limiti e policy Google Ads
- 15 titoli da massimo 30 caratteri, 4 descrizioni da massimo 90 per ogni ad group. Accenti e spazi contano 1.
- Niente "!" nei titoli; al massimo uno per descrizione. Niente simboli decorativi (★ ✓ → •), niente parole tutte maiuscole tranne i nomi dei brand che si scrivono così (MC2, 4B12).
- Niente titoli doppi nello stesso gruppo: Google li rifiuta e l'efficacia annuncio cala.
- Pin: suggerisci (non imporre) i primi 2 titoli, quelli con il nome, in posizione 1. Senza pin l'efficacia annuncio è più alta: la scelta resta all'utente.

## Personalizzazione
- La maggior parte dei titoli nomina il brand o la categoria ("Piumini Colmar uomo e donna", "Borselli Sprayground"). 3-4 titoli per gruppo possono essere garanzie di servizio (spedizione, reso, recensioni): Google li alterna agli altri.
- Ogni descrizione nomina il brand o la categoria.
- Nei gruppi di categoria i testi parlano a uomo e donna insieme ("Piumini uomo e donna"), perché un solo annuncio serve keyword di entrambi i generi. Citare i brand venduti in quella categoria aiuta ("Piumini K-Way, Colmar e altri").
- Usa nomi di modelli e linee solo se compaiono nei titoli prodotto del report prodotti del periodo attuale (sono in stock e nel feed). Un modello dell'anno scorso può non esserci più.

## Promesse: solo quelle verificate oggi sul sito
Prima di scrivere apri con WebFetch homepage, pagina spedizioni e resi, contatti, e guarda footer e banner. Annota in `verified_claims` del plan cosa hai trovato, con la pagina.
- Spedizione: costo, soglia gratuita, corriere, tempi.
- Resi: giorni, chi paga, come rimborsano (denaro o buono).
- Pagamenti a rate (Scalapay, Klarna, PayPal in 3 rate): solo se il sito li presenta come tali, non basta un logo.
- Recensioni: voto e numero come scritti sul sito.
- "Originali", "rivenditore autorizzato", "ufficiale": usa la formula che usa il sito.
- Store fisici: città e indirizzo.
- Anni di fondazione dei brand: solo se sei sicuro (K-Way 1965, Colmar 1923, Refrigiwear 1954 sono corretti). Nel dubbio, niente data.
- Claim ambientali ("sostenibile", "eco", "green"): evita le formule generiche, vietate dalle regole UE sui claim ambientali. Una frase specifica ("in materiali riciclati") va bene solo se il prodotto lo è davvero; segnalala nel report come da verificare.
- I vecchi copy del cliente (documenti di progetto, annunci Meta) possono essere superati: in un caso reale dicevano reso in 30 giorni e Scalapay, mentre il sito diceva 14 giorni e niente Scalapay. Vince il sito.
Metti le promesse da evitare in `banned_phrases` del plan: `validate_plan.py` le blocca.

## Tono per brand
Leggi i documenti del progetto o del cliente sul tono dei brand prima di scrivere. Se non ci sono, scegli un registro coerente con il posizionamento e scrivilo nel report. Esempi da un e-commerce moda multibrand:
- MC2 Saint Barth: registro sobrio, niente "saldi", niente fretta.
- Sprayground: drop, edizioni limitate, scarsità ("Quando finisce, finisce").
- K-Way: funzionale ed heritage ("K-Way, icona dal 1965").
- Refrigiwear: valore e durata, urgenza bassa ("Refrigiwear, fatto per durare").

## Testi stagionali
- Al massimo 1 titolo e 1 descrizione stagionali per gruppo (Natale, Black Friday, saldi), segnati con `true` nel plan: nell'Excel diventano gialli. Così togliendoli l'annuncio resta valido.
- Nel report scrivi entro quando sostituirli e con cosa, ricordando i brand dove "saldi" non si usa.
- "Consegna garantita entro Natale" solo con la data limite per ordinare: altrimenti l'annuncio continua a prometterla quando non vale più.

## Italiano umano, non da chatbot
Scrivi come un commesso bravo che conosce i prodotti: concreto, caldo, breve. Se è disponibile la skill `italiano-scrittura-anti-ai` o `humanize-copy`, passaci i testi prima di chiudere.
Evita queste formule, tipiche dei testi generati:
- "Scopri", "Esplora", "Immergiti", "Lasciati sorprendere", "Un mondo di..."
- "Eleva il tuo stile", "Il tuo stile, la tua scelta", "Stile senza compromessi", "nessun compromesso"
- "Non perdere", "Perfetto per", "Il top per", "Qualità e stile"
- Terne di aggettivi ("elegante, versatile e confortevole") e domande retoriche in serie.
Preferisci nomi concreti (piumino, borsello, suola, cappuccio), una situazione d'uso reale ("dal lavoro alla sera", "per pioggia e fango in città"), frasi di lunghezza diversa.

Esempi che hanno funzionato:
- "Colmar Originals dal 1923"
- "Stivali da pioggia Hunter"
- "Zaini e borselli K-Way"
- "Reso entro 14 giorni senza giustificazioni e rimborso sul metodo di pagamento usato."
- "Il regalo più comodo dell'inverno? Un paio di Mou. Con l'express arriva in 24-48 ore."

## Asset
- Sitelink: testo fino a 25 caratteri, due righe fino a 35, URL dalla sitemap o dalle pagine del sito.
- Callout fino a 25 caratteri; valori degli snippet strutturati fino a 25.
- Asset località: la scheda Google Business Profile dello store, con l'indirizzo confermato dall'utente.
