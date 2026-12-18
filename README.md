# 🦉 IMPARO A LEGGERE

**App online:** https://oscuro86bad.github.io/imparo-a-leggere/

Applicazione educativa **PWA (Progressive Web App)** per aiutare i bambini di prima elementare
(circa 6 anni) a imparare a leggere: riconoscimento delle lettere, sillabe, parole reali e
inventate, associazione parola-immagine.

- ✅ Funziona su smartphone Android, iPhone, tablet, iPad e computer.
- ✅ Installabile sulla schermata Home (PWA).
- ✅ Funziona **completamente offline** (unica eccezione: la lettura delle parole da
  foto scarica una volta il motore OCR, poi resta in cache sul dispositivo).
- ✅ Le parole sono lette da una **voce registrata** (neurale, chiara anche su iPad),
  non dalla sintesi vocale del telefono.
- ✅ Nessuna pubblicità, nessun tracciamento.
- ✅ Multi-profilo: ogni bambino ha lettere, esercizi e progressi indipendenti.
- ✅ I dati restano sul dispositivo (privacy, GDPR: nessun dato dei minori raccolto online).

---

## 🚀 Come usare l'app subito (senza installare nulla)

1. Apri il file `index.html` con un doppio clic (l'app funziona anche così).
2. Crea il profilo del bambino (nome + mascotte).
3. Entra in **AREA GENITORI → Lettere** e attiva le lettere già studiate a scuola
   (es. vocali + P + M).
4. Ogni consonante attivata in **Lettere** porta con sé **automaticamente** le sue
   sillabe (PA, PE, PI…): se serve, in **Combinazioni** togli quelle non ancora
   studiate o attiva strutture speciali (doppie, gruppi, GN, GLI…).
5. Il bambino usa **SOLO LETTURA**, **UNISCI LE SILLABE**, **LEGGI E GUARDA**,
   **CON COSA INIZIA?**, **ASCOLTA E SELEZIONA**, **COMPLETA LA PAROLA**,
   **COLLEGA L'IMMAGINE**, **LEGGI LA FRASE** e **DETTATO** (cinque sezioni con
   etichetta NEW).
   **ASCOLTA LENTO** è temporaneamente nascosta: il codice è pronto e basta
   `IAL.CONFIG.SHOW_SLOW_LISTEN = true` per farla ricomparire. Anche **DICO LA
   PAROLA** è nascosta (il riconoscimento vocale funziona male): per riattivarla
   basta `IAL.CONFIG.SHOW_SPEAK_GAME = true`.

> Nota: per l'installazione come PWA e l'offline completo serve servire l'app via `http(s)`
> (GitHub Pages, o un mini-server locale, vedi sotto). Aprendo il file direttamente
> (`file://`) l'app funziona lo stesso, ma il service worker non viene registrato.

### Mini-server locale (consigliato per provare la PWA)

Con Python installato:
```
cd "IMPARO A LEGGERE"
python -m http.server 8080
```
poi apri `http://localhost:8080`.
In alternativa basta l'estensione *Live Server* di VS Code.

---

## 🖼️ Funzionalità

### SOLO LETTURA
- Categorie: **lettere** (vocali/consonanti), **sillabe**, **parole reali**,
  **parole inventate** foneticamente corrette (contrassegnate come «senza significato»).
- Tipo di parole selezionabile dal genitore: solo reali / solo inventate / miste.
- Lunghezza selezionabile: 2, 3, 4, 5, 6 lettere.
- Pulsanti: **NUOVO**, **CORRETTO**, **🔊 SENTI**, **TORNA AL MENU**.
- Stelle e messaggi incoraggianti, senza obiettivi né premi: l'app serve solo come ripasso.
- Anti-ripetizione: gli ultimi 15 esercizi non vengono riproposti subito.
- Dopo **CORRETTO** l'app **pronuncia la parola** e poi passa alla successiva:
  il bambino collega ciò che ha letto al suono giusto.
- Le **parole inventate** includono anche combinazioni curate a mano
  (TATU, TATO, MIMI, LOLO…), sempre leggibili con le sillabe già studiate.

### UNISCI LE SILLABE (novità — NEW)
1. Compaiono i riquadri delle sillabe di **una parola reale**, **sempre mescolati**
   (es. `[ MMA ] + [ MA ]` invece di `[ MA ] + [ MMA ]`): il bambino deve
   riconoscere l'ordine giusto e toccare i riquadri uno alla volta fino a formare
   **MAMMA**. Non sono mai disegnati già in fila nell'ordine corretto.
2. Le doppie compaiono solo se attivate nell'Area Genitori: con vocali + P/M/N/L/T
   si uniscono parole come `ME + LA = MELA`, `PA + NE = PANE`, `LU + NA = LUNA`.
3. Vengono usate **solo parole reali interamente leggibili**, con 2–6 sillabe già
   studiate (anche dittonghi come `AU`, `IO`, `UO`, che non richiedono studio
   aggiuntivo): nessuna parola inventata e nessuna lettera nuova può entrare di nascosto.
4. Se l'ordine è sbagliato non c'è una X rossa: i riquadri si scuotono piano e
   compare un suggerimento gentile («Prima MA, poi MMA»). Si riprova senza penalty;
   il riquadro già scelto resta evidenziato, così il bambino vede cosa manca.
5. Il pulsante **🔊 SENTI LA PAROLA** pronuncia sempre **la parola intera da
   comporre** (non la sola prossima sillaba), così il bambino sa cosa ricostruire.
   A fusione completata la parola viene **pronunciata** con l'audio preregistrato,
   compare l'immagine come premio (se disponibile) e arriva una stellina; finita la voce si passa **da sola alla parola successiva**.
6. **🔄 NUOVA** passa a un'altra parola; l'anti-ripetizione evita il ripetersi
   della stessa parola due volte di seguito.

### LEGGI E GUARDA
1. Compare **una parola completa reale** → il bambino legge ad alta voce.
2. Il genitore conferma con **CORRETTO**.
3. Compare l'immagine associata con la parola completa (PANE → 🍞).
4. Solo parole che la bambina può leggere con le **lettere e le sillabe conosciute**.
5. Sezione **svincolata dalla lunghezza** selezionata nell'Area Genitori; mai la
   stessa parola due volte di seguito.
6. Dopo **CORRETTO** la parola viene **pronunciata** insieme al disegno e,
   finita la voce, si passa **da sola alla successiva** (niente tasto AVANTI).
7. Le parole lunghe si **rimpiccioliscono automaticamente** per restare dentro
   lo schermo anche su smartphone.

### DICO LA PAROLA (temporaneamente nascosta)
> Su richiesta la sezione non compare più nel menu: il riconoscimento vocale
> funziona male. Il codice resta integro; per riattivarla basta
> `IAL.CONFIG.SHOW_SPEAK_GAME = true`.

1. Compariva **una parola completa reale** (mai sillabe) → il bambino la leggeva
   a voce alta quando era pronto.
2. Il microfono **non** era attivo in automatico: il bambino premeva il pulsante
   **🎤 VERIFICA** e l'app ascoltava (riconoscimento vocale in italiano).
3. La valutazione era **tollerante con le voci infantili**, ma il servizio si è
   dimostrato poco affidabile: per questo la sezione è ora nascosta.
4. Se il microfono non è disponibile (es. iPhone/iPad con Safari), il genitore
   può sempre usare le altre sezioni, che non richiedono riconoscimento vocale.

### CON COSA INIZIA?
1. Compare **solo l'immagine** della parola (senza scriverla), es. ⚽.
2. Sotto, **scelta multipla** con 2–4 opzioni: l'inizio della parola
   (prime due lettere), es. **PA / PE / MA / PU** per ⚽ PALLA.
3. Le opzioni sono **solo sillabe studiate e attive** nell'Area Genitori.
4. La parola deve iniziare con una sillaba conosciuta: il resto può contenere
   lettere ancora da studiare → archivio molto ricco (oltre 370 parole, quasi tutte con immagine).
5. Risposta giusta → opzione **VERDE**, stellina, **parola completa rivelata**
   e pronunciata, poi **passaggio automatico** alla parola successiva.
6. Risposta sbagliata → opzione **ROSSA** disabilitata; si riprova sulle altre.
7. Pulsante **🔊 SENTI** per riascoltare la parola in qualsiasi momento.

### ASCOLTA E SELEZIONA (novità — NEW-BETA)
1. L'app **pronuncia una parola** senza scriverla (la nuvoletta «NEW-BETA»
   segnala la sezione appena introdotta).
2. Sotto compaiono **4 parole scritte**: si sceglie quella sentita.
   I distrattori sono parole simili (stessa lunghezza o stesso inizio),
   così serve ascoltare e leggere con attenzione.
3. **🔊 RIPETI** riascolta la parola, **⏭️ SALTA** passa a una nuova parola.
   La scelta è **immediata**: non serve premere «Corretto».
4. Risposta giusta → parola **VERDE**, stellina, parola pronunciata e
   **passaggio automatico** alla successiva.
   Risposta sbagliata → parola **ROSSA** disabilitata: si sceglie un'altra
   parola e si riprova.
5. Si usano parole reali. Con molte lettere attive le scelte sono **tutte
   interamente leggibili** con le lettere e sillabe studiate; quando sono
   poche (per esempio con la **sola consonante T**) il vocabolario si
   allarga a parole reali con **al massimo una lettera nuova**, così
   l'esercizio non si esaurisce in tre parole.

### COMPLETA LA PAROLA (novità — NEW-BETA)
1. Compare l'**immagine chiara** di una parola italiana reale e di senso
   compiuto (🍫 CIOCCOLATO, 🍲 PENTOLA, 💡 LAMPIONE…): niente plurali
   evidenti, un solo oggetto nelle immagini dei singolari (un mattone,
   un lampone, una ciliegia) e niente immagini ambigue come quadrati
   colorati o simboli.
2. La parola è mostrata **divisa in sillabe**: manca **una sillaba di due
   lettere** (es. `TA`, `TE`, `TI`, `TO`, `TU`), che può stare **all'inizio,
   nel mezzo o alla fine**, non solo alla fine.
3. Le due lettere mancanti hanno **due caselle vuote separate**. Sotto c'è
   una **lavagna**: il bambino scrive la sillaba **con il dito**. L'app
   **non legge** e **non riconosce** ciò che è stato scritto: le caselle
   restano vuote finché il genitore non conferma, e **nessuna sillaba viene
   pronunciata**.
4. Sotto la lavagna ci sono **solo i quattro tasti del genitore**:
   **✅ CONFERMA** mette le **due lettere mancanti corrette** nelle caselle,
   fa sentire **solo la parola intera**, colora la parola
   di **verde**, dà una stellina e dopo **2 secondi** passa alla successiva;
   **🔁 RIPROVA** colora la parola di **rosso**, cancella la lavagna e
   ripropone la stessa parola; **🧽 CANCELLA** pulisce la lavagna senza
   giudicare; **🔊 ASCOLTA** fa sentire la parola da completare.
   **✅ CONFERMA** è il giudizio del genitore: è lui a leggere la parola
   scritta dal bambino e a decidere se è corretta.
   Non ci sono più **CONTROLLA**, **CORRETTO**, **SENTI LA PAROLA** né
   **SALTA**. Nessuna consonante o sillaba viene pronunciata al passaggio
   da una parola all'altra.
5. La sezione resta **svincolata da lunghezze, livelli e sillabe** dell'Area
   Genitori: basta una consonante attiva. Le uniche sillabe accettate sono
   le combinazioni di **consonanti conosciute + vocali**, sempre di due
   lettere. L'app preferisce comunque le parole con **poche lettere nuove**.

### COLLEGA L'IMMAGINE (novità — NEW-BETA)
1. Compaiono **8 immagini** di parole che il bambino sa già leggere e, sotto,
   i loro **inizi (prime due lettere)** dentro riquadri bianchi.
2. Si **trascina** l'inizio sopra la sua immagine (dito o mouse). In alternativa
   si può **toccare** l'inizio e poi l'immagine: più facile per le dita piccole.
   **Quando si sceglie un’immagine, l’app pronuncia la parola corrispondente**;
   basta toccarla o trascinarla di nuovo per riascoltarla quando il disegno non è chiaro.
3. Coppia giusta → i due riquadri diventano **verdi**, arriva una **stellina**,
   la parola viene **pronunciata** e i due riquadri **spariscono**.
4. Coppia sbagliata → i riquadri diventano **rossi** per un attimo e quello
   trascinato **torna al suo posto**; la parola dell’immagine scelta è stata annunciata
   quando l’immagine è stata selezionata.
5. Quando tutte le coppie sono collegate, il pulsante **🔄 RICOMINCIA** in
   basso prepara **parole nuove** (si può usare anche prima di finire).
6. Solo **parole reali con immagine**, interamente leggibili con le lettere e le
   sillabe attive. Ogni inizio è diverso dagli altri: c'è **una sola immagine
   giusta** per ogni riquadro. Se le parole disponibili sono meno di 8, si gioca
   con tutte quelle che ci sono.

### LEGGI LA FRASE (novità — NEW)
1. Compare **una frase italiana compiuta** in caratteri grandi dentro una
   nuvoletta di testo: soggetto + verbo + complemento, oppure una domanda
   completa (es. «IO AMO LA MAMMA.», «CHI E?», «DOVE E LA MELA?»).
   **Nessuna immagine e nessuna vignetta**: solo testo grande.
   La frase si può ascoltare con **🔊 SENTI LA FRASE** (voce normale) oppure
   con **🐢 ASCOLTA LENTO**: la voce rallenta e la parola letta si illumina,
   con la sillaba corrente evidenziata dentro la parola. Se il browser non
   invia l'evento `onboundary` (tipico su iOS), un timer interno avanza
   comunque parola per parola. Uscendo dalla schermata la voce si ferma.
2. **🔄 NUOVA** passa a un'altra frase; **✅ HO LETTO** dà una stellina e passa
   alla successiva dopo averla pronunciata.
3. La frase compare solo se **tutte le sue lettere** — vocali comprese — sono
   attivate nell'Area Genitori. Se anche una sola lettera non è attiva, la
   frase non viene proposta. La **H è una consonante** (muta), non una vocale.
4. **Lunghezza e difficoltà crescono con le consonanti conosciute**: con 1
   consonante fino a 3 parole (livello 1); con 2–3 consonanti fino a 4 parole;
   con 4–5 fino a 5; con 6 fino a 6; con 7 o più fino a 9 parole e livello 4.
   La scelta pesa le frasi per difficoltà (peso = livello²): con molte
   consonanti note dominano le frasi ricche di senso compiuto e quelle
   minime ("BEBE CORRE.") restano rare, riservate ai primi passi.
5. L'archivio contiene **2624 frasi** (`js/data/sentences.js`): 496 brevi
   (livello 1), 954 facili (livello 2), 816 più lunghe (livello 3) e 358
   ricche (livello 4). Le 1400 frasi storiche sono state conservate e si
   aggiungono 1224 frasi chieste dall'utente in sette blocchi (55 + 142 + 178 + 88 + 241 + 165 + 355
   nuove). 80 del terzo blocco usano solo vocali + L/M/T/P: con queste
   consonanti attive sono leggibili 116 frasi in totale. Le 241 frasi del
   quinto blocco usano solo le lettere **A B E I L M N O P T U**: sono **257**
   in totale le frasi con la B leggibili appena si attiva la B insieme a
   L M N T P, senza immagini e senza suoni nuovi. Il sesto blocco aggiunge
   **165 frasi** con le sole vocali + **B L M N P T**, complete e adatte alla
   scuola primaria; la **B è la consonante nuova**. Il settimo blocco aggiunge
   **355 frasi** con la **F**: **190** usano solo le lettere **A B E F I L M N O P T U**
   e sono giocabili subito con **F + B L M N P T** (anche senza le flag), quindi
   le frasi con la F disponibili con quella consonante passano da 0 a **190**;
   le altre **165** arricchiscono la F con il lessico più ampio dell'archivio
   (FIGLIO, FRATELLO, FRAGOLA, FINESTRA, FORMAGGIO, FORBICE, FIOCCO…).
   Ogni consonante, H e Q comprese, compare in almeno
   60 frasi. Niente virgole tra le parole, nessuna vignetta e nessun campo
   `e`/immagine nei dati. Le frasi sono generate da lessico e modelli
   italiani curati (`tools/generate_sentences.py`), senza ripetere la stessa
   frase due volte di seguito.

### DETTATO
1. È una **voce propria nel menu** (azzurro dedicato): un insegnante virtuale
   che detta elementi da scrivere **sul foglio**, non sullo schermo. La sezione
   è indipendente e legge dal profilo solo le lettere e le sillabe già attive.
2. Prima di iniziare si sceglie:
   - **cosa dettare**: solo **SILLABE**, solo **PAROLE** oppure solo **FRASI**;
   - **quanti elementi** (da 1 a 30);
   - **quante volte ripetere** ogni elemento (da 2 a 4);
   - la **velocità** della voce: lenta, normale o veloce;
   - le **pause per scrivere**, impostabili separatamente per sillabe, parole e
     frasi.
3. **▶️ INIZIA DETTATO** avvia la dettatura: la voce è quella preregistrata
   (ElsaNeural) e, se un audio manca, la sintesi vocale italiana del dispositivo.
   La sintesi di sistema riceve testo minuscolo con le vocali normalizzate
   (`IAL.UI.spokenText`: PAPA→papà, E→è…) per non sbagliare le vocali.
   **Il testo dettato non compare mai sullo schermo**: il bambino ascolta e
   scrive sul foglio.
4. Durante il dettato si vedono solo il **numero dell'elemento corrente e il
   totale**, un orecchio animato e i controlli **⏸️ PAUSA**, **▶️ RIPRENDI**,
   **🔁 RIPETI** e **⏹️ TERMINA**.
5. Gli elementi sono generati **solo con vocali e consonanti attive**:
   - le sillabe sono quelle consonante+vocale effettivamente studiate;
   - le parole sono parole **reali e semplici** dell'archivio (sillabe CV
     semplici, lunghezza max 6, difficoltà minima), già leggibili con le
     lettere conosciute e senza vocali ambigue;
   - le frasi sono frasi brevi (al massimo 6 parole) con le sole lettere attive.
6. Alla fine compare un **riepilogo completo e ordinato** di ciò che è stato
   dettato, per il confronto con il foglio, con **🔁 RIPETI TUTTO** per
   risentire l'intero dettato e **✏️ NUOVO DETTATO** per ricominciare.

### ASCOLTA LENTO (codice pronto, nascosto per ora)
> Temporaneamente disattivata su richiesta: né la voce nel menu né il pulsante
> interno compaiono. Il codice resta integro; per riattivarla basta il flag.
1. È una **voce propria nel menu** (colore corallo, accanto a LEGGI LA FRASE):
   non va cercata dentro un'altra sezione. Un tocco apre una frase e la legge
   subito piano, senza bisogno di premere un pulsante interno.
2. Il titolo della schermata diventa **ASCOLTA LENTO** e compare la spiegazione
   «La frase si legge piano 🐢 e le parole si illuminano».
3. La parola pronunciata si illumina in giallo e, dentro di essa, si accende
   anche la sillaba corrente. Se il browser non invia `onboundary` (tipico su
   iOS), un timer interno avanza comunque parola per parola.
4. **🔄 NUOVA** passa a un'altra frase e la rilegge piano automaticamente;
   **✅ HO LETTO** dà la stellina e passa alla frase successiva sempre in
   modalità lenta. Uscendo dalla schermata la voce si ferma.
5. Lo stesso comando è disponibile anche come pulsante **🐢 ASCOLTA LENTO**
   dentro LEGGI LA FRASE, per chi vuole alternare lettura normale e lenta.

### PAROLE PERSONALIZZATE
1. Il genitore scrive le parole da far leggere (nomi della famiglia, oggetti,
   parole del quaderno…): restano salvate sul dispositivo.
2. **📸 Scatta foto / 🖼️ Galleria**: il genitore fotografa una pagina (quaderno, libro,
   elenco) oppure sceglie una foto già scattata. «Scatta foto» apre direttamente la
   fotocamera posteriore del telefono (scatto in tempo reale).
   L'app legge le parole **sul telefono** (OCR con Tesseract.js in WebAssembly:
   nessuna immagine viene inviata a un server), ne ricava le parole una per una
   e le mostra in un elenco modificabile: si possono correggere o togliere prima
   di aggiungerle. Parole spezzate a fine riga (`PAR-` / `LA`) vengono ricomposte,
   numeri e righe di rumore vengono scartati.
   Come funziona la lettura: la foto viene raddrizzata nella luminosità (ombre,
   luce gialla e foglio storto), poi il testo viene letto **più volte** con
   impostazioni diverse (pagina intera, parole sparse, bianco e nero) e si tiene
   per ogni parola il risultato con il punteggio di sicurezza più alto. Gli errori
   tipici vengono corretti (`0→O`, `1→I`, `5→S`, `8→B`); le parole poco credibili
   vengono scartate.
   *La prima volta il browser scarica il motore OCR (~8 MB da CDN); poi resta in cache
   e la funzione lavora anche offline. Con il testo stampato dei libri la lettura è
   molto affidabile; con la scrittura a mano è meglio controllare l'elenco prima di
   aggiungere.*
3. **🗑️ Cancella tutte le parole**: svuota l'elenco (con conferma) per ripartire da zero;
   stelline e progressi restano.
4. Le parole girano **in ordine casuale**, senza mai ripetersi di seguito.
5. Pulsanti **CORRETTO** (+stellina, con **pronuncia della parola** e passaggio
   automatico), **RITENTA** e **NUOVO**.
6. Si possono aggiungere o togliere parole a piacere da 📝 GESTISCI LE PAROLE.
7. Sezione svincolata da lettere attive e livelli: la parola è scelta
   apposta da un adulto.

### 🔊 VOCE E PRONUNCIA
- Dopo ogni risposta corretta l'app **pronuncia la parola** e poi passa alla
  successiva (in LEGGI E GUARDA la pronuncia accompagna il disegno).
- Ogni sezione con le parole ha anche il pulsante **🔊 SENTI** per riascoltare.
- **Tutti i testi dell'app usano un audio preregistrato con un'unica voce**,
  `it-IT-ElsaNeural` alla velocità `-30%`: 2325 parole in `audio/w/` (manifest
  `js/data/audio.js`) più 3962 fra sillabe, coppie di vocali, frasi e parole degli
  esercizi laterali in `audio/extra/` (manifesto `js/data/audio-extra.js`, generato
  da `tools/generate_extra_audio.py`). Anche su iPhone/iPad, dove Safari espone
  spesso solo voci "compact" robotiche, la voce resta sempre la stessa.
- **Parole con l'accento e parole inglesi**: l'app scrive tutto in maiuscolo, ma
  alcune parole vanno pronunciate diversamente (PAPA → papà, META → metà,
  CAFFE → caffè, PRINCIPI → prìncipi, COMPITI → cómpiti, PESCA → pèsca,
  BOTTE → bótte, FILE → fàil, CLUB → clàb, SKATE → schéit…). La tabella
  `SPOKEN` in `tools/generate_audio.py` registra la forma corretta;
  `IAL.PRONOUNCE_MAP` in `js/data/audio.js` viene applicata anche alle frasi
  preregistrate, così `PAPA`, `BEBE` e la `E` del verbo (→ è) suonano giusti.
- **Cache busting**: ogni audio rigenerato ha un `?v=<hash>` nel manifesto: il
  browser scarica solo i file cambiati, senza invalidare tutta la cache audio.
- **Fallback**: se un audio manca (per esempio una parola personalizzata appena
  scritta dal genitore) o il browser blocca la riproduzione, l'app ripiega sulla
  sintesi vocale: l'esercizio non si blocca mai. In quel caso l'app preferisce
  comunque Elsa, se è installata, e pronuncia il testo in minuscolo.
- **Offline**: gli audio vengono scaricati in background dopo il primo avvio e
  conservati in una cache separata (`imparo-a-leggere-audio-v1`) che non viene
  cancellata dagli aggiornamenti dell'app.
- Se non si sente nulla: alzare il volume dei **contenuti multimediali**,
  togliere il **silenzioso** (su iPhone è l'interruttore laterale).
- Nell'**Area Genitori → Esercizi** c'è **🔊 Prova la voce**: pronuncia una parola
  registrata e mostra il nome della voce di sistema usata solo come fallback.

### AREA GENITORI (protetta da PIN opzionale a 4 cifre)
- **Profili**: profili multipli indipendenti, modifica, eliminazione.
- **Lettere**: alfabeto italiano completo, vocali e consonanti distinte, attivazione
  individuale, pulsante «Tutte le vocali», salvataggio automatico.
- **Combinazioni**: si attivano **automaticamente** quando si attiva una consonante;
  qui si possono togliere/riattivare le singole sillabe (PA, PE…) + strutture
  ortografiche speciali: doppie, gruppi consonantici, sillabe vocalica+consonante
  (ER, OR, AL), SC, GN, GLI.
- **Esercizi**: tipo di parole, lunghezze, categorie e 6 livelli di progressione che limitano
  automaticamente lunghezza e difficoltà degli esercizi (sempre sotto controllo del genitore,
  niente avanzamento automatico). **LEGGI E GUARDA** usa solo parole
  complete reali con le lettere conosciute ed è svincolata da lunghezze e categorie.
- **Progressi**: stelline, corretti, da ripetere, statistiche
  per lettera e per giorno.
- **Sicurezza**: PIN opzionale a 4 cifre per proteggere l'Area Genitori.

---

## 🧠 Motore di generazione (controllo linguistico reale)

Nessuna parola casuale: il motore verifica **prima** di proporre qualunque esercizio:

1. tutte le lettere della parola sono abilitate dal genitore;
2. ogni sillaba è stata studiata (sillabe CV per consonante, oppure strutture
   doppiette/gruppi/SC/GN/GLI se e solo se le relative opzioni sono attive);
3. la lunghezza corrisponde a quella selezionata;
4. la classificazione reale/inventata è corretta: le parole inventate sono costruite
   **solo con sillabe studiate** e se per caso coincidono con una parola reale
   dell'archivio vengono classificate come reali (es. PUMA).

Archivio incluso: **2774 parole italiane reali**, di cui **2329 con immagine**, più 172 parole
aggiuntive per COMPLETA LA PAROLA (`js/data/words.js`). Un blocco curato di **204 parole reali e semplici**
aggiunge varietà con le sole vocali + **B L M N P T**; la **B è la consonante nuova**. Un blocco curato di 20 parole
(OLIO, PIANO, MULINO, NATALE, TANA, LINEA, UMANO, LUMI, TOPINI, PINI, NIPOTI,
MANINA, TOPOLINA, PANINI, OMINO, PULITI, TONNO, LETTI, TETTI, TUTTI) dà più varietà
quando sono attivate solo le vocali e le consonanti **M, N, L, T, P**. Un blocco
gemello con la **B** (BIBITA, BAULE, ABITO, ABETE, NUBE, BOBINE, EBANO, BIMBO,
BALLO, BOLLA, BULBO, BETULLA, BATTELLO, BALLATA, BOLLETTA, BAMBOLINA…) rende subito
giocabili **51 parole reali con la B** senza le flag; con le flag già previsti dal
pannello genitore salgono a **118**: le prime usano solo sillabe CV, le altre doppie e gruppi. Il blocco
dedicato alla **F** aggiunge **78 parole reali tutte illustrate** (FIABA, FIENO, FIUME,
FIFONE, FILATO, FINALE, FETA, FALENA, FANALE, FIUTO, FANTINO, FELPA, FONTE, FONTANA,
FIAMMA, FOLLA, NINFEA, FIGLIO, FRATELLO, FRAGOLA, FINESTRA, FORMAGGIO, FORBICE,
FIOCCO, FURGONE, FARMACIA, STUFA, PIANOFORTE, MICROFONO…): con **F + B L M N P T**
le parole reali con la F sono **52 senza le flag** e **79 con le flag**. Tutte le **74 combinazioni
consonante+vocale** (Q incluso) hanno almeno una parola illustrata e una parola che inizia
con quella sillaba. Le combinazioni più rare sono coperte da
parole concrete: QUOTA (QUO), QUI (QUI), QUESTO (QUE), VULCANO (VU), ZIA/ZIO/ZIBIBBO (ZI).

Il vocabolario esteso proviene dalle annotazioni CLDR italiane (emoji validate con `pyphen`
e le regole sillabiche del motore), con inflessioni reali attestate da `wordfreq`.

Ogni parola illustrata ha il suo **MP3 preregistrato** (2324 voci nel manifesto
`js/data/audio.js`; 2325 MP3 in `audio/w/`): la voce neurale è sempre disponibile anche offline, senza ricorrere alla
sintesi vocale del dispositivo.

Per **LEGGI LA FRASE** l'archivio aggiunge **2624 frasi italiane compiute** in
`js/data/sentences.js`: 496 brevi (livello 1), 954 facili (livello 2),
816 più lunghe (livello 3) e 358 ricche (livello 4). Ogni frase richiede solo
lettere già attivate, vocali comprese (H come consonante), e non contiene
immagini. Anche le frasi hanno il loro **MP3 preregistrato** in `audio/extra/`
(manifesto `js/data/audio-extra.js`): la voce è la stessa Elsa, quindi la
lettura resta identica anche offline.

---

## 📁 Struttura del progetto

```
IMPARO A LEGGERE/
├── index.html              # app (nessuna build necessaria)
├── manifest.webmanifest    # PWA
├── sw.js                   # service worker (offline)
├── css/style.css
├── js/
│   ├── config.js           # alfabeto, sillabe, livelli, messaggi
│   ├── data/words.js       # archivio parole reali (con immagini)
│   ├── data/sentences.js   # 2624 frasi compiute, senza immagini
│   ├── data/associations.js# associazioni sillaba→parola→immagine
│   ├── data/audio.js       # elenco parole → audio preregistrato
│   ├── data/audio-extra.js # sillabe, frasi e testi aggiuntivi → audio preregistrato
│   ├── state/store.js      # profili, impostazioni, progressi (localStorage)
│   ├── engine/generator.js # motore di generazione con controlli didattici
│   ├── ui/*.js             # schermate: home, lettura, leggi e guarda, area genitori, parole personalizzate
│   ├── ui/blend.js         # UNISCI LE SILLABE (riquadri mescolati da toccare in ordine)
│   ├── ui/sentences.js     # LEGGI LA FRASE + ASCOLTA LENTO (solo testo, evidenziatore)
│   ├── ui/dictation.js     # DETTATO (sillabe, parole o frasi con le lettere attive)
│   ├── ui/ocr.js           # lettura parole da FOTO (Tesseract.js, tutto in locale)
│   └── app.js              # avvio
├── audio/w/                # 2325 MP3 parole (voce it-IT-ElsaNeural)
├── audio/extra/            # sillabe, frasi e testi aggiuntivi (stessa voce)
├── icons/                  # icone (generate con scripts/make-icon.ps1)
├── img/                    # disegni delle parole (SVG: mimo, magia, lago, merenda, pirata)
├── scripts/make-icon.ps1   # rigenera le icone (Windows, senza dipendenze)
├── tools/generate_audio.py # rigenera gli audio delle parole (edge-tts)
├── tools/generate_extra_audio.py # rigenera sillabe, frasi e testi aggiuntivi
├── tools/generate_sentences.py # rigenera l'archivio frasi (lessico curato)
├── tools/audio-words.txt   # elenco delle parole da registrare
├── supabase/schema.sql     # schema database online (opzionale, vedi sotto)
├── .github/workflows/deploy.yml  # pubblicazione automatica su GitHub Pages
├── test.html               # collaudo automatico del motore
├── uitest.html             # collaudo automatico dell'interfaccia
└── README.md
```

---

## ☁️ Pubblicazione online (link condivisibile con la classe)

1. Crea un repository su GitHub (es. `imparo-a-leggere`).
2. Carica tutti i file di questa cartella (branch `main`).
3. In GitHub → **Settings → Pages** → Source: **GitHub Actions**.
4. Il workflow incluso (`.github/workflows/deploy.yml`) pubblica l'app a ogni aggiornamento:
   il link resterà sempre
   **https://oscuro86bad.github.io/imparo-a-leggere/**
   anche dopo le successive modifiche. Repository: https://github.com/Oscuro86Bad/imparo-a-leggere
5. Condividi il link nel gruppo WhatsApp della classe: ogni famiglia crea il proprio profilo.

Gli aggiornamenti del codice **non cancellano i dati**: sono nel localStorage dei dispositivi
delle famiglie. Per non perdere i dati a lungo termine, ogni famiglia può esportare un
backup JSON dall'Area Genitori.

---

## 🔁 Sincronizzazione online tra dispositivi (Supabase) — OPZIONALE, NON ATTIVA

**Stato attuale: NON attiva.** L'app non finge nulla: finché non configuri Supabase, i dati
vivono solo sul dispositivo (con backup JSON manuale).

Per attivarla (richiede un intervento del proprietario):

1. Crea un progetto gratuito su [supabase.com](https://supabase.com).
2. In **SQL Editor** esegui tutto il file `supabase/schema.sql` (include tabelle,
   statistiche e policy **Row Level Security**: ogni famiglia vede solo i suoi dati).
3. In **Authentication → Providers → Email** abilita l'accesso con email (con recupero password).
4. In **Settings → API** copia l'**URL** e la chiave pubblica **anon key**
   (la chiave anon è pensata per il frontend e protetta dalle policy RLS; la
   `service_role key` NON va mai messa nel codice frontend).
5. Sviluppo: integrare `@supabase/supabase-js` nel frontend, mappare
   `js/state/store.js` su tabelle `children`, `child_settings`, `child_stats`,
   `activity`, con coda di sincronizzazione offline (il service worker + `activity`
   permettono di risincronizzare senza duplicati usando un `client_id` esercizio).

Il progetto è già predisposto: schema completo, separazione netta tra dati
(perché il motore non cambia) e policy di sicurezza.

---

## 🧪 Collaudo

Due pagine di collaudo automatico (apribili da browser, anche da `file://`):
- `test.html` — motore di generazione: nessuna lettera non abilitata, nessuna combinazione
  non studiata, correttezza reali/inventate, filtro lunghezza, zero esercizi se tutto spento,
  copertura di tutte le 74 sillabe CV, audio uniforme per sillabe/frasi e solo parole
  reali in UNISCI LE SILLABE, COMPLETA LA PAROLA senza plurali evidenti, parole delle liste illustrate raggiungibili nel gioco e sillabate correttamente, parole rimosse assenti dall'archivio e immagini coerenti per singolari/plurali (155 controlli: anche sillabe mancanti in ogni posizione e tessere del testo).
- `uitest.html` — interfaccia completa: creazione profilo, 30 esercizi in SOLO LETTURA con
  controllo delle lettere, CORRETTO con avanzamento automatico in LEGGI E GUARDA, tutte le
  schede dell'Area Genitori, PIN, stelline e statistiche, uso dell'audio preregistrato e
  fallback alla sintesi vocale, sillabe mescolate, SENTI LA PAROLA e
  ASCOLTA LENTO nascosto ma pronto (213 controlli: COMPLETA LA PAROLA con due caselle,
  solo i quattro tasti del genitore, nessun riconoscimento, nessun audio della sillaba
  e parole lunghe dentro lo schermo).

Checklist manuale consigliata (2 minuti):
- [ ] Attiva solo vocali + P: nessuna parola con altre lettere compare.
- [ ] Disattiva PA: la sillaba PA sparisce dagli esercizi.
- [ ] Attiva «Doppie»: compaiono MAMMA, MAPPA, LATTE…
- [ ] UNISCI LE SILLABE: i riquadri sono mescolati; **🔊 SENTI LA PAROLA** dice la parola intera; toccandoli in ordine si forma la parola e si sente l'audio.
- [ ] ASCOLTA LENTO: per ora nascosta sia dal menu sia da LEGGI LA FRASE.
- [ ] Modalità «solo inventate»: le parole mostrano la dicitura «senza significato».
- [ ] CORRETTO aumenta le stelline.
- [ ] PIN: l'Area Genitori è inaccessibile ai bambini senza codice.

---

## 🛠️ Manutenzione

- **Aggiungere parole**: aggiungi una riga in `js/data/words.js`
  (`{ w, s, img, diff }`, con sillabazione e vincoli impliciti).
- **Aggiungere immagini/associazioni**: aggiorna `js/data/associations.js`
  e il campo `img` in `words.js`. Nel campo `img` va un'emoji (`'🍞'`) **oppure
  il percorso di un disegno** (`'img/mimo.svg'`): in quel caso l'app lo mostra
  come immagine vera (es. MAGIA, MIMO, LAGO, MERENDA, PIRATA). I disegni nuovi vanno messi in `img/`
  e aggiunti a `ASSETS` in `sw.js` per averli anche offline.
- **Rigenerare le icone**: `powershell -ExecutionPolicy Bypass -File scripts/make-icon.ps1`
- **Rigenerare gli audio delle parole** (dopo aver aggiunto parole nuove):
  1. `pip install edge-tts`
  2. aggiorna `tools/audio-words.txt` con le parole in maiuscolo (una per riga)
  3. `python tools/generate_audio.py` → crea gli MP3 mancanti in `audio/w/` e
     riscrive `js/data/audio.js`.
  Voce predefinita: `it-IT-ElsaNeural`, velocità `-30%` (si può cambiare con
  `--voice` e `--rate`). Se gli audio cambiano, aggiorna `AUDIO_CACHE` in
  `sw.js` e `CACHE` in `js/app.js` (es. `imparo-a-leggere-audio-v2`).
- **Rigenerare gli audio di sillabe e frasi** (dopo aver aggiunto frasi o
  sillabe): `python tools/generate_extra_audio.py` crea gli MP3 mancanti in
  `audio/extra/` e riscrive `js/data/audio-extra.js`, usando la stessa voce
  ElsaNeural. I file già presenti non vengono toccati; per forzarne alcuni:
  `python tools/generate_extra_audio.py --redo "PA,CHI E?"`.
- **Funzionalità presenti**: pronuncia con audio preregistrato + sintesi vocale
  come riserva. La nuova sezione **DETTATO** detta sillabe, parole o frasi brevi
  usando solo le lettere attive, con ripetizioni, pause e velocità regolabili.
  Il riconoscimento vocale della lettura (**DICO LA PAROLA**,
  Web Speech API) resta nel codice ma la sezione è nascosta.
- **Rigenerare le frasi** (dopo aver aggiunto parole): `python tools/generate_sentences.py`
  riscrive `js/data/sentences.js` e stampa i conteggi per livello e consonante.
- **Funzionalità future predisposte**: esercizi personalizzati sugli errori.

---

## 💻 Lavorare al progetto da un altro terminale

Il codice sorgente completo vive su GitHub, quindi si può modificare da qualsiasi PC:

1. Installa [git](https://git-scm.com) (e, facoltativo, [GitHub CLI](https://cli.github.com)).
2. Scarica il progetto:
   ```
   git clone https://github.com/Oscuro86Bad/imparo-a-leggere.git
   cd imparo-a-leggere
   ```
3. Apri `index.html` nel browser per provare, modifica i file, poi:
   ```
   git add -A
   git commit -m "descrizione della modifica"
   git push
   ```
4. Il push su `main` **ripubblica automaticamente** il sito online in ~30 secondi
   (workflow GitHub Actions incluso in `.github/workflows/deploy.yml`): il link resta
   sempre https://oscuro86bad.github.io/imparo-a-leggere/

Per autenticarsi da un nuovo terminale serve un accesso GitHub: il modo più semplice
è [GitHub CLI](https://cli.github.com) (`gh auth login`) oppure un *Personal Access Token*
(Servings → Developer settings) al posto della password quando git lo chiede.

Le pagine `test.html` e `uitest.html` sono i collaudi automatici: aprile nel browser
dopo ogni modifica per verificare che tutto funzioni (motore, interfaccia, livelli e categorie).

---

## 🔒 Privacy e GDPR

- Nessun account richiesto, nessun dato inviato online (finché non si attiva Supabase).
- Il bambino non inserisce mai password o dati personali.
- Salvo solo: nome (max 14 caratteri), mascotte, lettere abilitate e progressi di lettura.
- Nessun cookie di tracciamento, nessuna pubblicità, nessun servizio terzo.
- Cancellazione immediata: eliminazione profilo o azzeramento dall'Area Genitori.
