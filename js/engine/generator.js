/* ============================================================
   IMPARO A LEGGERE — MOTORE DI GENERAZIONE DEGLI ESERCIZI
   ------------------------------------------------------------
   Nessun esercizio viene mostrato senza prima aver verificato:
   1. che TUTTE le lettere della parola siano abilitate;
   2. che TUTTE le combinazioni ortografiche siano state studiate
      (sillabe CV studiate per ogni consonante + strutture:
       doppie, gruppi consonantici, SC, GN, GLI);
   3. che la parola sia adatta alla lunghezza selezionata;
   4. che sia classificata correttamente come reale o inventata.

   Inoltre: evita ripetizioni recenti e privilegia leggermente
   le lettere che il bambino deve ancora consolidare.
   ============================================================ */
window.IAL = window.IAL || {};

IAL.Engine = (function () {

  // ---------- Helper ----------
  function enabledLetters(p) {
    const set = p.letters.vowels.concat(p.letters.consonants);
    return {
      set: set,
      has: function (ch) { return set.indexOf(ch) !== -1; }
    };
  }

  // Insieme delle sillabe CV studiate per l'intero profilo
  function studiedSyllables(p) {
    const set = [];
    Object.keys(p.syllables || {}).forEach(function (c) {
      (p.syllables[c] || []).forEach(function (s) {
        if (set.indexOf(s) === -1) set.push(s);
      });
    });
    return set;
  }

  function hasFlag(p, kind) {
    return !!(p.flags && p.flags[kind]);
  }

  // ---------- Livello di progressione ----------
  // Il livello scelto dal genitore limita AUTOMATICAMENTE ciò che compare
  // in TUTTE le sezioni: il livello restringe, non amplia mai (non attiva
  // nulla che il genitore ha spento; taglia solo ciò che è troppo avanzato).
  function levelCap(p) {
    const L = (IAL.CONFIG.LEVELS || []).filter(function (l) { return l.n === p.settings.level; })[0];
    return (L && L.cap) ? L.cap : null;
  }

  // Categorie effettive: impostazioni del genitore INTERSECTATE con il livello
  function effectiveCategories(p) {
    const c = p.settings.categories || {};
    const cap = levelCap(p);
    function ok(k) { return !!c[k] && (!cap || cap.cats.indexOf(k) !== -1); }
    return { letters: ok('letters'), syllables: ok('syllables'), words: ok('words') };
  }

  // Una sillaba è proponibile?
  function canShowSyllable(p, syl, letters) {
    const kind = IAL.syllableKind(syl);
    if (kind === 'v') return letters.has(syl);
    if (kind === 'cv') {
      // deve essere stata studiata E tutte le sue lettere devono essere attive
      return studiedSyllables(p).indexOf(syl) !== -1 &&
        IAL.lettersOf(syl).every(function (l) { return letters.has(l); });
    }
    if (kind === 'doppia') return hasFlag(p, 'doppie') && letters.has(syl[0]);
    if (kind === 'gruppo') return hasFlag(p, 'gruppi') && IAL.lettersOf(syl).every(function (l) { return letters.has(l); });
    if (kind === 'vc') return hasFlag(p, 'vc') && IAL.lettersOf(syl).every(function (l) { return letters.has(l); });
    if (kind === 'sc') return hasFlag(p, 'sc');
    if (kind === 'gn') return hasFlag(p, 'gn');
    if (kind === 'gli') return hasFlag(p, 'gli');
    return false;
  }

  // Una parola dell'archivio è proponibile per questo profilo?
  function canShowWord(p, entry, letters) {
    letters = letters || enabledLetters(p);
    // 1. tutte le lettere abilitate
    for (const ch of IAL.lettersOf(entry.w)) {
      if (!letters.has(ch)) return false;
    }
    // 2. tutte le combinazioni studiate
    for (const syl of entry.s) {
      if (!canShowSyllable(p, syl, letters)) return false;
    }
    return true;
  }

  // Parole reali disponibili, filtrate per lunghezza e livello.
  // Con noCap=true ignora il livello (sezioni "parole complete" come
  // LEGGI E GUARDA e DICO LA PAROLA: conta solo ciò che la bambina conosce).
  function realWords(p, lengths, noCap) {
    const letters = enabledLetters(p);
    const cap = noCap ? null : levelCap(p);
    return IAL.WORDS.filter(function (entry) {
      if (lengths && lengths.length && lengths.indexOf(entry.w.length) === -1) return false;
      if (cap) {
        if (entry.w.length > cap.maxLen) return false;
        if ((entry.diff || 1) > cap.maxDiff) return false;
      }
      return canShowWord(p, entry, letters);
    });
  }

  // ---------- Parole inventate ----------
  // Alcune combinazioni sono scritte a mano (IAL.INVENTED_WORDS): sono
  // più carine e varie dei puri accostamenti casuali (TATU, MIMI, LOLO…).
  // Restano comunque filtrate: si usano solo se TUTTE le loro sillabe sono
  // state studiate e tutte le loro lettere sono abilitate.
  function curatedInvented(p, targetLen, exclude, letters) {
    const pool = (IAL.INVENTED_WORDS || []).filter(function (entry) {
      if (entry.w.length !== targetLen) return false;
      if (IAL.WORDS_BY_KEY[entry.w]) return false;           // è una parola reale
      if (exclude && exclude.indexOf(entry.w) !== -1) return false;
      return entry.s.every(function (s) { return canShowSyllable(p, s, letters); });
    });
    if (!pool.length) return null;
    return pool[Math.floor(Math.random() * pool.length)];
  }

  function inventedExercise(text) {
    return {
      kind: 'word', text: text, invented: true,
      img: null, img2: null, typeLabel: 'Parola inventata'
    };
  }

  // Costruite SOLO con sillabe effettivamente studiate: sono quindi
  // foneticamente corrette e mai fuori dal percorso didattico.
  function makeInvented(p, targetLen, exclude) {
    const letters = enabledLetters(p);

    // 1. spesso una combinazione curata (più leggibile e divertente)
    if (Math.random() < 0.7) {
      const curated = curatedInvented(p, targetLen, exclude, letters);
      if (curated) return inventedExercise(curated.w);
    }

    // 2. altrimenti generazione sillabica casuale
    const syls = studiedSyllables(p).filter(function (s) {
      return s.length <= 3 && canShowSyllable(p, s, letters);
    });
    if (!syls.length) return null;
    for (let attempt = 0; attempt < 40; attempt++) {
      let text = '';
      let len = 0;
      while (len < targetLen) {
        const s = syls[Math.floor(Math.random() * syls.length)];
        if (len + s.length > targetLen) break;
        text += s;
        len += s.length;
      }
      if (len !== targetLen) continue;
      text = text.toUpperCase();
      // Se la sequenza coincide con una parola reale, si classifica come REALE
      if (IAL.WORDS_BY_KEY[text]) return realExercise(IAL.WORDS_BY_KEY[text]);
      if (exclude && exclude.indexOf(text) !== -1) continue;
      return inventedExercise(text);
    }
    return null;
  }

  function realExercise(entry) {
    return {
      kind: 'word', text: entry.w, invented: false,
      img: entry.img, typeLabel: 'Parola reale'
    };
  }

  // ---------- Selezione casuale con anti-ripetizione ----------
  function pick(list, recent) {
    if (!list.length) return null;
    if (list.length === 1) return list[0];
    let fresh = list.filter(function (x) { return recent.indexOf(xKey(x)) === -1; });
    if (!fresh.length) {
      // Tutto già proposto di recente: esclude comunque gli ULTIMI mostrati,
      // così la stessa voce non esce mai due volte di seguito.
      const n = Math.min(Math.max(1, Math.ceil(list.length / 2)), recent.length);
      const lastKeys = recent.slice(-n);
      fresh = list.filter(function (x) { return lastKeys.indexOf(xKey(x)) === -1; });
      if (!fresh.length) fresh = list.filter(function (x) { return xKey(x) !== recent[recent.length - 1]; });
      if (!fresh.length) fresh = list;
    }
    return weightedPick(fresh);
  }

  function xKey(x) { return (typeof x === 'string') ? x : (x.text || x.w || x); }

  function weightedPick(list) {
    // Peso maggiore per le lettere/parole non ancora consolidate
    const p = IAL.Store.active();
    function weight(item) {
      const text = (typeof item === 'string') ? item : (item.text || item.w);
      if (!p) return 1;
      const s = p.stats;
      let shown = 0, correct = 0;
      IAL.lettersOf(text).forEach(function (L) {
        const d = s.byLetter[L];
        if (d) { shown += d.shown; correct += d.correct; }
      });
      if (shown === 0) return 1.3;                       // mai esercitata → leggera priorità
      const ratio = correct / shown;
      return 0.7 + ratio * 0.9;                          // poco consolidata → peso maggiore
    }
    let total = 0;
    const weights = list.map(function (x) { const w = weight(x); total += w; return w; });
    let r = Math.random() * total;
    for (let i = 0; i < list.length; i++) {
      r -= weights[i];
      if (r <= 0) return list[i];
    }
    return list[list.length - 1];
  }

  // ---------- Esercizi SOLO LETTURA ----------
  const recent = [];

  function remember(ex) {
    recent.push(xKey(ex));
    if (recent.length > 15) recent.shift();
  }

  function nextReading(p, opts) {
    // opts: { categories: {letters, syllables, words}, wordType, lengths }
    // Le categorie passate vengono intersecate con quelle effettive del
    // profilo (impostazioni del genitore ∩ livello di progressione).
    const cats = opts.categories || p.settings.categories;
    const eff = effectiveCategories(p);
    const choices = [];
    if (cats.letters && eff.letters) choices.push('letters');
    if (cats.syllables && eff.syllables) choices.push('syllables');
    if (cats.words && eff.words) choices.push('words');
    if (!choices.length) return null;

    const letters = enabledLetters(p);
    const cap = levelCap(p);

    for (let i = 0; i < 12; i++) {
      const cat = choices[Math.floor(Math.random() * choices.length)];
      let ex = null;

      if (cat === 'letters') {
        // Mai lettere singole: si propongono sempre coppie di vocali (minimo 2 lettere)
        const vow = p.letters.vowels;
        if (vow.length < 2) continue;
        const i1 = Math.floor(Math.random() * vow.length);
        const i2 = (i1 + 1 + Math.floor(Math.random() * (vow.length - 1))) % vow.length;
        const pair = vow[i1] + vow[i2];
        if (recent.indexOf(pair) !== -1) continue;
        ex = {
          kind: 'letter', text: pair, invented: false, img: null,
          typeLabel: 'Coppia di vocali'
        };
      } else if (cat === 'syllables') {
        const syls = studiedSyllables(p).filter(function (s) { return canShowSyllable(p, s, letters); });
        if (!syls.length) continue;
        const syl = pick(syls, recent);
        ex = { kind: 'syllable', text: syl, invented: false, img: null, typeLabel: 'Sillaba' };
      } else {
        const useReal = opts.wordType === 'real' || (opts.wordType === 'mixed' && Math.random() < 0.6);
        if (useReal) {
          const entry = pick(realWords(p, opts.lengths), recent);
          if (entry) ex = realExercise(entry);
        }
        if (!ex && opts.wordType !== 'real') {
          const lens = (opts.lengths && opts.lengths.length) ? opts.lengths : [3];
          let len = lens[Math.floor(Math.random() * lens.length)];
          if (cap) len = Math.min(len, cap.maxLen);   // il livello limita anche le inventate
          ex = makeInvented(p, len, recent);
        }
      }
      if (ex) { remember(ex); return ex; }
    }
    return null; // nessun esercizio possibile con le impostazioni attuali
  }

  // ---------- Esercizi LEGGI E GUARDA ----------
  // SEMPRE parole reali complete con immagine associata. Sezione svincolata
  // dalle impostazioni di lunghezza e dalle categorie dell'Area Genitori:
  // conta solo ciò che la bambina sa leggere (lettere e sillabe conosciute).
  function nextMatch(p) {
    const pool = realWords(p, null, true).filter(function (entry) { return !!entry.img; });
    if (!pool.length) return null;
    const chosen = pick(pool, recent);
    const ex = {
      kind: 'match', text: chosen.w, invented: false, img: chosen.img,
      assocWord: chosen.w, typeLabel: 'Parola'
    };
    remember(ex);
    return ex;
  }

  // ---------- Esercizi DICO LA PAROLA ----------
  // SEMPRE parole reali complete, leggibili con le lettere/sillabe conosciute.
  // Sezione svincolata da lunghezze e categorie dell'Area Genitori (come
  // LEGGI E GUARDA): nessuna sillaba, nessuna parola inventata.
  function nextSpeech(p) {
    const pool = realWords(p, null, true);
    if (!pool.length) return null;
    const entry = pick(pool, recent);
    if (!entry) return null;
    const ex = realExercise(entry);
    remember(ex);
    return ex;
  }

  // ---------- Esercizi PAROLE MIE ----------
  // Parole inserite manualmente dal genitore: girano in ordine casuale,
  // senza mai ripetersi di seguito. Sezione svincolata da lettere attive,
  // livelli e categorie: sono una scelta consapevole del genitore.
  function customWords(p) {
    return (p.customWords || []).filter(function (w) {
      return typeof w === 'string' && w.length >= 2;
    });
  }

  function nextCustom(p) {
    const pool = customWords(p);
    if (!pool.length) return null;
    const text = pick(pool, recent);
    if (!text) return null;
    const ex = { kind: 'word', text: text, invented: false, img: null, typeLabel: 'Parola mia' };
    remember(ex);
    return ex;
  }

  // ---------- Esercizi VEDI E SCEGLI (inizio della parola) ----------
  function shuffleArr(a) {
    const r = a.slice();
    for (let i = r.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const t = r[i]; r[i] = r[j]; r[j] = t;
    }
    return r;
  }

  // Immagine della parola + scelta multipla dell'inizio (prime due lettere).
  // Basta che la parola INIZI con una sillaba studiata e attiva: il resto della
  // parola può contenere lettere ancora da studiare → archivio molto più ricco.
  // Sezione svincolata da lunghezze e categorie (come LEGGI E GUARDA).
  function choiceDistractors(p, correctSyl, letters) {
    return shuffleArr(studiedSyllables(p).filter(function (s) {
      return s.length === 2 && s !== correctSyl && canShowSyllable(p, s, letters);
    })).slice(0, 3);
  }

  function nextChoice(p, opts) {
    const letters = enabledLetters(p);
    const candidates = IAL.WORDS.filter(function (e) {
      return !!e.img && e.s.length && e.s[0].length === 2 && canShowSyllable(p, e.s[0], letters);
    });
    if (!candidates.length) return null;
    const entry = pick(candidates, recent);
    if (!entry) return null;
    remember({ text: entry.w });
    return {
      kind: 'choice', text: entry.w, invented: false,
      word: entry.w, img: entry.img, syllable: entry.s[0],
      options: shuffleArr([entry.s[0]].concat(choiceDistractors(p, entry.s[0], letters))),
      typeLabel: 'Inizio della parola'
    };
  }

  // ---------- Esercizi COLLEGA L'IMMAGINE ----------
  // Coppie "immagine + prime due lettere". Si usano SOLO parole reali
  // INTERAMENTE leggibili (stesse regole di LEGGI E GUARDA) e con l'inizio
  // di due lettere già studiate: il bambino non incontra nulla di nuovo.
  // L'inizio (es. PA) è unico dentro il gioco: ogni riquadro di lettere ha
  // una sola immagine giusta. Se le parole disponibili sono meno di `count`,
  // si mostrano tutte quelle che ci sono.
  function linkPairs(p, count) {
    const letters = enabledLetters(p);
    const max = count || 8;
    const seenKey = {};
    const seenWord = {};
    const out = [];
    const pool = realWords(p, null, true).filter(function (e) {
      return !!e.img && e.s && e.s.length &&
        e.s[0].length === 2 && e.w.slice(0, 2) === e.s[0] &&
        canShowSyllable(p, e.s[0], letters);
    });
    shuffleArr(pool).forEach(function (e) {
      if (out.length >= max) return;
      if (seenKey[e.s[0]] || seenWord[e.w]) return;
      seenKey[e.s[0]] = true;
      seenWord[e.w] = true;
      out.push({ word: e.w, key: e.s[0], img: e.img });
    });
    return out;
  }

  // ---------- Esercizi ASCOLTA E SELEZIONA ----------
  // L'app pronuncia una parola reale: il bambino sceglie tra 4 parole
  // scritte quella che ha sentito. La sezione è svincolata da lunghezze e
  // categorie: valgono le lettere e le sillabe studiate.
  // I distrattori sono parole simili (stessa lunghezza, se possibile anche
  // stesso inizio), per allenare l'orecchio e la lettura attenta.

  // Parole proposte. Si parte dalle parole interamente leggibili (tutte le
  // lettere note e le sillabe studiate). Se sono poche — tipico con una sola
  // consonante attiva, per esempio la T — il vocabolario si allarga con
  // parole reali che contengono almeno una consonante attiva, ordinate per
  // numero di lettere ancora da studiare: prima quelle con una sola lettera
  // nuova, poi due, ecc. Ci si ferma appena ci sono 12 parole, così le
  // scelte restano leggibili.
  function listenCandidates(p) {
    const strict = realWords(p, null, true);
    if (strict.length >= 30) return strict;
    const letters = enabledLetters(p);
    const consonants = (p.letters && p.letters.consonants) || [];
    if (!consonants.length) return strict;

    const chosen = {};
    const out = [];
    function add(e) {
      if (!e || !e.w || chosen[e.w]) return;
      chosen[e.w] = true;
      out.push(e);
    }
    strict.forEach(add);

    const tiers = {};
    completeWords().forEach(function (e) {
      if (chosen[e.w]) return;
      const used = IAL.lettersOf(e.w);
      if (!used.some(function (ch) { return consonants.indexOf(ch) !== -1; })) return;
      const n = unknownLetters(e, letters);
      if (!tiers[n]) tiers[n] = [];
      tiers[n].push(e);
    });
    Object.keys(tiers).map(Number).sort(function (a, b) { return a - b; }).forEach(function (n) {
      if (out.length >= 30) return;
      tiers[n].forEach(add);
    });
    return out.length >= 2 ? out : strict;
  }

  function nextListen(p) {
    const pool = listenCandidates(p);
    if (pool.length < 2) return null;
    const entry = pick(pool, recent);
    if (!entry) return null;

    const others = pool.filter(function (e) { return e.w !== entry.w; });
    const sameLen = others.filter(function (e) { return e.w.length === entry.w.length; });
    const start = entry.s && entry.s[0];
    const sameStart = start ? sameLen.filter(function (e) { return e.s && e.s[0] === start; }) : [];
    let candidates = others;
    if (sameLen.length >= 3) candidates = sameLen;
    if (sameStart.length >= 3) candidates = sameStart;
    const distractors = shuffleArr(candidates).slice(0, 3);

    const options = shuffleArr([entry.w].concat(distractors.map(function (e) { return e.w; })));
    remember({ text: entry.w });
    return {
      kind: 'listen', text: entry.w, word: entry.w, invented: false,
      options: options, typeLabel: 'Ascolta e scegli'
    };
  }

  // ---------- Esercizi COMPLETA LA PAROLA ----------
  // Sezione volutamente SVINCOLATA da lunghezze, livelli e sillabe studiate:
  // al bambino serve solo scrivere le ultime due lettere, quindi si possono
  // proporre parole lunghe e ricche. Due soli vincoli:
  //  1. la parola contiene almeno una consonante attiva (allena le lettere
  //     scelte dal genitore);
  //  2. le DUE lettere da scrivere sono conosciute (vocali + consonanti
  //     attive), perché è quello che il bambino deve tracciare.
  // Le altre lettere della parola possono essere nuove: l'immagine e la voce
  // aiutano, e comunque si preferiscono parole con meno lettere nuove.
  // Filtro anti-plurali: l'immagine mostra UN oggetto, non più oggetti.
  // Singolari da cui una parola può derivare come plurale, secondo le
  // regole ortografiche italiane: PESCHE←PESCA, BUCHI←BUCO, PANI←PANE…
  // (serve per non scambiare PESCE per il plurale di PESCA).
  function pluralSingulars(w) {
    const out = [];
    function add(s) { if (s && out.indexOf(s) === -1) out.push(s); }
    if (/I$/.test(w)) {
      const s = w.slice(0, -1);
      add(s + 'O'); add(s + 'E');
      if (/CHI$/.test(w)) add(w.slice(0, -3) + 'CO');
      if (/GHI$/.test(w)) add(w.slice(0, -3) + 'GO');
    } else if (/E$/.test(w)) {
      const s = w.slice(0, -1);
      if (/CHE$/.test(w)) add(w.slice(0, -3) + 'CA');
      else if (/GHE$/.test(w)) add(w.slice(0, -3) + 'GA');
      else if (!/[CG]$/.test(s)) add(s + 'A');
    }
    return out;
  }

  // Singolari italiani che hanno la forma di un plurale: vanno tenuti
  // (LATTE non è il plurale di LATTA, TELE non è il plurale di TELA…).
  const AMBIGUOUS_SINGULARS = {
    LATTE: 1, TELE: 1, TRE: 1, CINE: 1, LENTE: 1,
    DELLE: 1, MEZZE: 1, SCOPE: 1, VOLE: 1
  };

  function isPluralForm(w, realSet) {
    if (AMBIGUOUS_SINGULARS[w]) return false;
    return pluralSingulars(w).some(function (s) { return !!realSet[s]; });
  }

  // COMPLETA LA PAROLA propone solo immagini che riconoscono davvero la
  // parola: niente quadrati colorati, simboli numerici o forme geometriche.
  const UNCLEAR_IMAGES = {
    '🟫': 1, '🟥': 1, '🟦': 1, '🟩': 1, '🟨': 1, '🟧': 1, '🟪': 1,
    '🟤': 1, '🟡': 1, '🟢': 1, '🔵': 1, '🔴': 1, '🟣': 1,
    '⚪': 1, '⚫': 1, '⬛': 1, '⬜': 1, '🔺': 1, '🔻': 1, '🔢': 1, '💠': 1,
    '🟢🟢': 1
  };

  // Sillabe della parola: quelle già presenti nell'archivio, oppure la
  // sillabazione condivisa per le voci di COMPLETE_EXTRA.
  function completeSyllables(e) {
    const s = e.s && e.s.length ? e.s : IAL.splitSyllables(e.w);
    return s.length >= 2 && s.join('') === e.w ? s : null;
  }

  function completeWords() {
    const out = [];
    const seen = {};
    const realSet = {};
    function add(e) {
      if (!e || !e.w || !e.img || UNCLEAR_IMAGES[e.img] || e.w.length < 4) return;
      if (!completeSyllables(e)) return;
      if (seen[e.w]) return;
      seen[e.w] = true;
      realSet[e.w] = true;
      out.push(e);
    }
    (IAL.WORDS || []).forEach(add);
    (IAL.COMPLETE_EXTRA || []).forEach(add);
    // Solo forme singolari: l'immagine mostra UN oggetto, non più oggetti.
    // La posizione delle sillabe mancanti è variabile, quindi non serve più
    // che la parola finisca con una vocale.
    return out.filter(function (e) { return !isPluralForm(e.w, realSet); });
  }

  function completePool(p) {
    const letters = enabledLetters(p);
    const consonants = (p.letters && p.letters.consonants) || [];
    if (!consonants.length) return [];
    return completeWords().filter(function (e) {
      // 1. la parola deve contenere almeno una consonante attiva
      const used = IAL.lettersOf(e.w);
      if (!used.some(function (ch) { return consonants.indexOf(ch) !== -1; })) return false;
      // 2. la sillaba da scrivere con il dito deve essere SEMPRE di due
      //    lettere (consonante conosciuta + vocale: TA, TE, TI, TO, TU…).
      const syls = completeSyllables(e);
      if (!syls || syls.length < 2) return false;
      return syls.some(function (s) { return isCompleteCv(s, p); });
    });
  }

  // Sillaba di due lettere scrivibile con il dito: consonante attiva + vocale
  // attiva (TA, TE, TI, TO, TU…). La vocale deve essere conosciuta: così
  // l'app può leggere a voce ciò che il bambino ha scritto.
  function isCompleteCv(syl, p) {
    if (syl.length !== 2 || IAL.isVowel(syl[0]) || !IAL.isVowel(syl[1])) return false;
    const letters = enabledLetters(p);
    return ((p.letters && p.letters.consonants) || []).indexOf(syl[0]) !== -1 &&
      letters.has(syl[1]);
  }

  // Tutte le combinazioni consonante + vocale conosciute dal bambino.
  // Sono le sole sillabe che COMPLETA LA PAROLA può chiedere e pronunciare.
  function completeCandidates(p) {
    const vowels = (p.letters && p.letters.vowels) || IAL.CONFIG.VOWELS;
    const out = [];
    ((p.letters && p.letters.consonants) || []).forEach(function (c) {
      vowels.forEach(function (v) { out.push(c + v); });
    });
    return out;
  }

  // Quante lettere della parola il bambino non ha ancora studiato
  function unknownLetters(e, letters) {
    const seen = {};
    let n = 0;
    for (const ch of e.w) {
      if (!letters.has(ch) && !seen[ch]) { seen[ch] = 1; n++; }
    }
    return n;
  }

  // UNA sillaba alla volta, sempre di due lettere (consonante conosciuta +
  // vocale). La posizione ruota tra inizio, mezzo e fine della parola: la
  // casella non è mai sempre alla fine.
  const COMPLETE_POSITION_RULES = [
    function (n) { return 0; },
    function (n) { return n > 2 ? Math.floor((n - 1) / 2) : 1; },
    function (n) { return n - 1; }
  ];
  let completePosIndex = 0;

  function nextComplete(p) {
    const pool = completePool(p);
    if (!pool.length) return null;
    const letters = enabledLetters(p);
    // Preferisce le parole più leggibili: prima quelle fatte solo di lettere
    // conosciute, poi quelle con UNA sola lettera nuova, e così via, finché
    // non ci sono abbastanza scelte (la sillaba da scrivere è sempre nota).
    const tiers = {};
    pool.forEach(function (e) {
      const n = unknownLetters(e, letters);
      if (!tiers[n]) tiers[n] = [];
      tiers[n].push(e);
    });
    let use = [];
    Object.keys(tiers).map(Number).sort(function (a, b) { return a - b; }).forEach(function (n) {
      if (use.length >= 12) return;
      use = use.concat(tiers[n]);
    });
    if (!use.length) use = pool;
    // Privilegia le parole più lunghe (dai 5 caratteri in su)
    const longer = use.filter(function (e) { return e.w.length >= 5; });
    const finalPool = longer.length >= 5 ? longer : use;
    const entry = pick(finalPool, recent);
    if (!entry) return null;
    remember({ text: entry.w });

    const parts = completeSyllables(entry);
    const usable = [];
    parts.forEach(function (syl, i) { if (isCompleteCv(syl, p)) usable.push(i); });
    if (!usable.length) return null;

    // Prova la posizione desiderata; se quella sillaba non è scrivibile,
    // passa alla regola successiva (inizio → mezzo → fine).
    let pos = null;
    for (let k = 0; k < COMPLETE_POSITION_RULES.length && pos === null; k++) {
      const want = COMPLETE_POSITION_RULES[(completePosIndex + k) % COMPLETE_POSITION_RULES.length](parts.length);
      if (usable.indexOf(want) !== -1) pos = want;
    }
    completePosIndex++;
    if (pos === null) pos = usable[0];

    const hidden = parts[pos];
    return {
      kind: 'complete', text: entry.w, word: entry.w, invented: false,
      img: entry.img,
      parts: parts.slice(),
      missing: [pos],
      blanks: [hidden],
      prefix: parts.slice(0, pos).join(''),
      hidden: hidden,
      candidates: completeCandidates(p),
      typeLabel: 'Completa la parola'
    };
  }

  // ---------- LEGGI LA FRASE ----------
  // Il gating controlla TUTTE le lettere del testo, vocali comprese:
  // una frase non compare mai se contiene una lettera non attivata
  // nell'Area Genitori. La H è una consonante e conta come tale.
  // La difficoltà cresce con il numero di consonanti conosciute.
  function sentenceCap(p) {
    const n = (p.letters.consonants || []).length;
    return {
      maxWords: Math.min(9, 2 + Math.ceil((n + 1) / 2)),
      maxDiff: Math.min(4, 1 + Math.floor(Math.max(0, n - 1) / 2))
    };
  }

  function canShowSentence(p, entry) {
    if (!entry || typeof entry.t !== 'string' || !entry.t) return false;
    const letters = enabledLetters(p);
    return entry.t.toUpperCase().split('').every(function (ch) {
      return !/[A-Z]/.test(ch) || letters.has(ch);
    });
  }

  function sentencePool(p) {
    const cap = sentenceCap(p);
    return (IAL.SENTENCES || []).filter(function (entry) {
      return canShowSentence(p, entry) && entry.w <= cap.maxWords && entry.d <= cap.maxDiff;
    });
  }

  const recentSentences = [];

  // Con molte consonanti conosciute le frasi ricche devono dominare: il
  // livello 1 ("BEBE CORRE.") serve ai primi passi. Il peso cresce col
  // quadrato della difficoltà, così resta comunque un po' di varietà.
  function sentenceWeight(entry) {
    const d = entry && entry.d ? entry.d : 1;
    return d * d;
  }

  function nextSentence(p) {
    const pool = sentencePool(p);
    if (!pool.length) return null;
    const fresh = pool.filter(function (s) { return recentSentences.indexOf(s.t) === -1; });
    const list = fresh.length ? fresh : pool;
    let total = 0;
    list.forEach(function (s) { total += sentenceWeight(s); });
    let roll = Math.random() * total;
    let entry = list[list.length - 1];
    for (let i = 0; i < list.length; i++) {
      roll -= sentenceWeight(list[i]);
      if (roll < 0) { entry = list[i]; break; }
    }
    recentSentences.push(entry.t);
    if (recentSentences.length > 12) recentSentences.shift();
    return entry;
  }

  // ---------- UNISCI LE SILLABE ----------
  // Parole reali e catene di sillabe dedicate: solo voci INTERAMENTE
  // leggibili con lettere e sillabe studiate. Nessuna lettera nuova entra
  // di nascosto. Le voci con almeno 3 sillabe sono privilegiate; quelle
  // a 2 sillabe restano come fallback per i primissimi passi.
  // Fino a 6 sillabe: così entrano MATEMATICA, MATEMATICO e INTELLETTUALE.
  function canShowBlendSyllable(p, syl, letters) {
    // Due vocali attive (es. IA) si leggono senza studio aggiuntivo.
    const chars = IAL.lettersOf(syl);
    if (syl.length <= 2 && chars.length === syl.length &&
        chars.every(function (ch) { return letters.has(ch); }) &&
        chars.every(function (ch) { return IAL.isVowel(ch); })) return true;
    return canShowSyllable(p, syl, letters);
  }

  function canShowBlendEntry(p, entry, letters) {
    letters = letters || enabledLetters(p);
    return IAL.lettersOf(entry.w).every(function (ch) { return letters.has(ch); }) &&
      entry.s.every(function (syl) { return canShowBlendSyllable(p, syl, letters); });
  }

  function blendPool(p) {
    const letters = enabledLetters(p);
    // Qui la regola è più larga che nelle altre sezioni: le sillabe di sole
    // vocali (AU, IO, UO…) non vanno studiate, quindi USIAMO canShowBlendEntry
    // invece del filtro rigido di realWords.
    const real = IAL.WORDS.filter(function (entry) {
      return entry.s && entry.s.length >= 2 && entry.s.length <= 6 &&
        canShowBlendEntry(p, entry, letters);
    });
    // IAL.BLEND_WORDS è vuoto: UNISCI LE SILLABE usa solo parole reali.
    // Il filtro resta per eventuali catene future di parole italiane vere.
    const chains = (IAL.BLEND_WORDS || []).filter(function (entry) {
      return entry.s && entry.s.length >= 2 && entry.s.length <= 6 &&
        !!IAL.WORDS_BY_KEY[entry.w] && canShowBlendEntry(p, entry, letters);
    });
    return real.concat(chains);
  }

  // Parole complesse: almeno tre sillabe. Se il profilo non ne ha ancora,
  // nextBlend ricade sulle parole a due sillabe senza lasciare la sezione vuota.
  function complexBlendPool(p) {
    return blendPool(p).filter(function (entry) { return entry.s.length >= 3; });
  }

  const recentBlends = [];

  function nextBlend(p) {
    const full = blendPool(p);
    if (!full.length) return null;
    const complex = complexBlendPool(p);
    const list = complex.length ? complex : full;
    const fresh = list.filter(function (e) { return recentBlends.indexOf(e.w) === -1; });
    const candidates = fresh.length ? fresh : list;
    const entry = candidates[Math.floor(Math.random() * candidates.length)];
    recentBlends.push(entry.w);
    if (recentBlends.length > 12) recentBlends.shift();
    return {
      kind: 'blend', text: entry.w, word: entry.w, invented: false,
      syllables: entry.s.slice(), img: entry.img || null,
      typeLabel: 'Unisci le sillabe'
    };
  }

  // Descrizione leggibile di ciò che il profilo rende disponibile
  function availability(p) {
    const letters = enabledLetters(p);
    const usableSyllables = studiedSyllables(p).filter(function (s) {
      return canShowSyllable(p, s, letters);
    });
    return {
      letters: p.letters.vowels.length + p.letters.consonants.length,
      syllables: usableSyllables.length,
      realWords: realWords(p, null).length,
      invented: usableSyllables.length >= 2,
      sentences: sentencePool(p).length,
      blends: blendPool(p).length
    };
  }

  return {
    enabledLetters: enabledLetters,
    studiedSyllables: studiedSyllables,
    canShowWord: canShowWord,
    canShowSyllable: canShowSyllable,
    realWords: realWords,
    levelCap: levelCap,
    effectiveCategories: effectiveCategories,
    nextReading: nextReading,
    nextMatch: nextMatch,
    nextSpeech: nextSpeech,
    nextCustom: nextCustom,
    nextChoice: nextChoice,
    linkPairs: linkPairs,
    nextListen: nextListen,
    listenCandidates: listenCandidates,
    nextComplete: nextComplete,
    completePool: completePool,
    completeCandidates: completeCandidates,
    completeWords: completeWords,
    makeInvented: makeInvented,
    sentenceCap: sentenceCap,
    canShowSentence: canShowSentence,
    sentencePool: sentencePool,
    sentenceWeight: sentenceWeight,
    nextSentence: nextSentence,
    blendPool: blendPool,
    complexBlendPool: complexBlendPool,
    nextBlend: nextBlend,
    availability: availability
  };
})();
