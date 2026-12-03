/* ============================================================
   IMPARO A LEGGERE — DETTATO
   Un insegnante virtuale che detta sillabe, parole o frasi
   usando SOLO le lettere e le sillabe già attive nel profilo.
   Sezione autonoma: non modifica il motore né le altre schermate.
   ============================================================ */
window.IAL = window.IAL || {};

IAL.Dictation = (function () {
  const el = IAL.UI.el;

  const TYPES = [
    { id: 'syllables', label: 'SILLABE', emoji: '🔤', noun: 'la sillaba' },
    { id: 'words', label: 'PAROLE', emoji: '📝', noun: 'la parola' },
    { id: 'sentences', label: 'FRASI', emoji: '💬', noun: 'la frase' }
  ];
  const SPEEDS = [
    { id: 'slow', label: 'Lenta', emoji: '🐢' },
    { id: 'normal', label: 'Normale', emoji: '🚶' },
    { id: 'fast', label: 'Veloce', emoji: '🐇' }
  ];
  const AUDIO_RATE = { slow: 0.8, normal: 1, fast: 1.25 };
  const TTS_RATE = { slow: 0.72, normal: 0.9, fast: 1.08 };

  const settings = {
    type: 'words',
    quantity: 10,
    repetitions: 2,
    speed: 'normal',
    pauses: { syllables: 3, words: 4, sentences: 5 }
  };

  let currentSession = null;
  let activeSpeech = null;
  let dictAudio = (typeof Audio !== 'undefined') ? new Audio() : null;

  // ---------- utilità ----------
  function ensureStyles() {
    if (document.getElementById('dictation-style')) return;
    const style = document.createElement('style');
    style.id = 'dictation-style';
    style.textContent = [
      '.btn-dict { background: #3C8DAD; }',
      '.dict-pauses { display: flex; flex-wrap: wrap; gap: 10px; }',
      '.dict-pauses .field { flex: 1 1 90px; margin-bottom: 0; }',
      '.dict-stage { text-align: center; padding: 28px 18px; }',
      '.dict-ear { font-size: clamp(64px, 18vw, 110px); line-height: 1.1; animation: dict-pulse 1.6s ease-in-out infinite; }',
      '.dict-status { font-size: clamp(20px, 5vw, 28px); font-weight: bold; color: var(--primary-dark); margin-top: 10px; min-height: 1.2em; }',
      '.dict-write { font-size: clamp(16px, 4vw, 20px); color: var(--muted); margin-top: 6px; }',
      '.dict-progress { align-self: center; background: #fff; border-radius: 999px; padding: 8px 18px; font-weight: bold; color: var(--primary-dark); box-shadow: 0 3px 0 rgba(0,0,0,0.08); margin: 2px auto 8px; }',
      '.dict-bar { height: 12px; border-radius: 999px; background: #E3EEF8; overflow: hidden; margin: 0 4px 4px; }',
      '.dict-bar-fill { height: 100%; width: 0%; background: linear-gradient(90deg,#2AB7A9,#4A90D9); transition: width .3s ease; }',
      '.dict-controls { display: grid; grid-template-columns: repeat(auto-fit,minmax(140px,1fr)); gap: 10px; margin-top: 12px; }',
      '.dict-controls .btn { min-height: 64px; font-size: clamp(17px,4.4vw,22px); padding: 12px 10px; }',
      '.dict-summary { padding-left: 0; margin: 8px 0 0; list-style: none; }',
      '.dict-summary li { font-size: clamp(18px,4.6vw,24px); font-weight: bold; margin: 8px 0; text-align: left; }',
      '.dict-summary .dict-num { display: inline-block; min-width: 2em; color: var(--muted); font-weight: normal; }',
      '@keyframes dict-pulse { 0%,100% { transform: scale(1); } 50% { transform: scale(1.08); } }'
    ].join('\n');
    document.head.appendChild(style);
  }

  function clampInt(value, min, max, fallback) {
    const n = parseInt(value, 10);
    if (!isFinite(n)) return fallback;
    return Math.max(min, Math.min(max, n));
  }

  function uniq(list) {
    const seen = {};
    return list.filter(function (v) {
      if (seen[v]) return false;
      seen[v] = true;
      return true;
    });
  }

  function sample(list, n) {
    const copy = list.slice();
    for (let i = copy.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const tmp = copy[i];
      copy[i] = copy[j];
      copy[j] = tmp;
    }
    return copy.slice(0, Math.min(n, copy.length));
  }

  // ---------- generazione rispettando il profilo ----------
  function syllablePool(p) {
    const out = [];
    const letters = IAL.Engine.enabledLetters(p);
    (p.letters.consonants || []).forEach(function (c) {
      const studied = (p.syllables && p.syllables[c]) ? p.syllables[c] : [];
      IAL.cvSyllables(c).forEach(function (syl) {
        if (syl === 'QUU') return; // non è una sillaba italiana
        if (studied.indexOf(syl) === -1) return;
        if (IAL.syllableKind(syl) !== 'cv') return;
        if (!IAL.Engine.canShowSyllable(p, syl, letters)) return;
        out.push(syl);
      });
    });
    return uniq(out);
  }

  // ---------- sillabe semplici e parole reali ----------
  function isSingleVowel(syl) {
    return IAL.isSingleVowel(syl.toUpperCase());
  }

  // Sillaba CV semplice (es. PA, TO, MA: consonante+vocale di due lettere)
  // o vocale singola: niente dittonghi, gruppi, doppie, VC, QUA…
  function isSimpleSyllable(syl) {
    const s = syl.toUpperCase();
    if (isSingleVowel(s)) return true;
    if (s.length !== 2) return false;
    if (IAL.lettersOf(s).length !== 2) return false;
    return !IAL.isVowel(s[0]) && IAL.isVowel(s[1]);
  }

  function isSimpleRealWord(entry) {
    if (!entry || !entry.w) return false;
    const w = entry.w.toUpperCase();
    if (w.length < 2 || w.length > 6) return false;
    if ((entry.diff || 1) > 1) return false;        // solo parole semplici
    const syllables = entry.s || [];
    if (!syllables.length) return false;
    if (syllables.join('') !== w) return false;     // sillabazione coerente
    return syllables.every(isSimpleSyllable);        // solo sillabe CV/V
  }

  function wordPool(p) {
    // Parole reali semplici complete: valgono solo le lettere/sillabe
    // conosciute, senza limiti di categoria, e senza vocali ambigue.
    return uniq(IAL.Engine.realWords(p, null, true)
      .filter(isSimpleRealWord)
      .map(function (e) { return e.w; }));
  }

  function sentencePool(p) {
    return uniq(IAL.Engine.sentencePool(p)
      // Frasi brevi: al massimo 6 parole.
      .filter(function (e) { return e.w <= 6; })
      .map(function (e) { return e.t; }));
  }

  function poolFor(type, p) {
    if (!p) return [];
    if (type === 'syllables') return syllablePool(p);
    if (type === 'words') return wordPool(p);
    if (type === 'sentences') return sentencePool(p);
    return [];
  }

  function typeInfo(id) {
    return TYPES.filter(function (t) { return t.id === id; })[0] || TYPES[0];
  }

  // ---------- voce ----------
  function audioUrlFor(text) {
    const key = String(text || '').toUpperCase();
    const map = window.IAL && IAL.AUDIO_MAP;
    return (map && map[key]) ? map[key] : '';
  }

  function italianVoice() {
    if (!('speechSynthesis' in window)) return null;
    let voices = [];
    try { voices = window.speechSynthesis.getVoices() || []; } catch (e) { voices = []; }
    const italian = voices.filter(function (v) { return /^it/i.test(v.lang || ''); });
    const preferred = italian.filter(function (v) { return /elsa/i.test(v.name || ''); })[0];
    return preferred || italian[0] || null;
  }

  function stopCurrentSpeech() {
    if (activeSpeech && activeSpeech.stop) {
      try { activeSpeech.stop(); } catch (e) { /* ignora */ }
    }
    activeSpeech = null;
    if (dictAudio) {
      try { dictAudio.pause(); } catch (e) { /* ignora */ }
    }
    if ('speechSynthesis' in window) {
      try { window.speechSynthesis.cancel(); } catch (e) { /* ignora */ }
    }
  }

  function playUrl(url, speed, done) {
    if (!dictAudio) { done('error'); return; }
    let finished = false;
    let safety = null;

    function finish(result) {
      if (finished) return;
      finished = true;
      if (safety) { clearTimeout(safety); safety = null; }
      dictAudio.onended = null;
      dictAudio.onerror = null;
      if (activeSpeech && activeSpeech.stop === stop) activeSpeech = null;
      done(result);
    }
    function stop() {
      if (finished) return;
      try { dictAudio.pause(); } catch (e) { /* ignora */ }
      finish(false);
    }

    activeSpeech = { stop: stop };
    try {
      dictAudio.pause();
      dictAudio.src = url;
      dictAudio.currentTime = 0;
      dictAudio.volume = 1;
      dictAudio.playbackRate = AUDIO_RATE[speed] || 1;
      dictAudio.onended = function () { finish(true); };
      dictAudio.onerror = function () { finish('error'); };
      const play = dictAudio.play();
      if (play && play.catch) {
        play.catch(function () { finish('error'); });
      }
    } catch (e) {
      finish('error');
      return;
    }
    // Se Safari perde l'evento "ended", non blocchiamo il dettato.
    safety = setTimeout(function () { finish(true); }, 12000);
  }

  function speakTTS(text, speed, done) {
    if (!('speechSynthesis' in window)) { done('error'); return; }
    const synth = window.speechSynthesis;
    let finished = false;
    let watchdog = null;

    function finish(result) {
      if (finished) return;
      finished = true;
      if (watchdog) { clearTimeout(watchdog); watchdog = null; }
      if (activeSpeech && activeSpeech.stop === stop) activeSpeech = null;
      done(result);
    }
    function stop() {
      if (finished) return;
      try { synth.cancel(); } catch (e) { /* ignora */ }
      finish(false);
    }

    activeSpeech = { stop: stop };
    try {
      // Sulle voci di sistema il testo TUTTO MAIUSCOLO si sente spesso lettera
      // per lettera; e le vocali ambigue (E→è, PAPA→papà…) si sbagliano.
      // Usiamo la stessa normalizzazione di IAL.UI.say, senza alterare la
      // pronuncia degli MP3 preregistrati.
      const spoken = (window.IAL && IAL.UI && IAL.UI.spokenText)
        ? IAL.UI.spokenText(text)
        : String(text);
      const u = new SpeechSynthesisUtterance(spoken);
      u.lang = 'it-IT';
      u.rate = TTS_RATE[speed] || 0.9;
      u.pitch = 1;
      const voice = italianVoice();
      if (voice) u.voice = voice;
      u.onend = function () { finish(true); };
      u.onerror = function () { finish('error'); };
      try { synth.cancel(); } catch (e) { /* ignora */ }
      synth.speak(u);
    } catch (e) {
      finish('error');
      return;
    }
    watchdog = setTimeout(function () { finish(true); }, Math.max(6000, String(text).length * 900));
  }

  function speakElement(text, speed, session) {
    return new Promise(function (resolve) {
      if (session !== currentSession || session.cancelled) { resolve('stopped'); return; }
      const url = audioUrlFor(text);
      if (!url) {
        speakTTS(text, speed, function (result) {
          resolve(result === true ? true : (result === 'error' ? 'error' : 'stopped'));
        });
        return;
      }
      playUrl(url, speed, function (result) {
        if (result === true) { resolve(true); return; }
        if (result === 'error' && session === currentSession && !session.cancelled) {
          speakTTS(text, speed, function (ttsResult) {
            resolve(ttsResult === true ? true : (ttsResult === 'error' ? 'error' : 'stopped'));
          });
          return;
        }
        resolve(result === 'error' ? 'error' : 'stopped');
      });
    });
  }

  // ---------- attese interrompibili ----------
  function waitIfPaused(session) {
    return new Promise(function (resolve) {
      function tick() {
        if (session !== currentSession || session.cancelled || !session.paused) {
          resolve();
          return;
        }
        setTimeout(tick, 120);
      }
      tick();
    });
  }

  function waitPause(ms, session) {
    return new Promise(function (resolve) {
      if (ms <= 0) { resolve(); return; }
      const start = Date.now();
      const timer = setInterval(function () {
        if (session !== currentSession || session.cancelled || session.paused ||
            session.repeatNow || (Date.now() - start) >= ms) {
          clearInterval(timer);
          resolve();
        }
      }, 80);
    });
  }

  function pauseMs(session) {
    const value = session.settings.pauses[session.settings.type];
    return Math.max(0, Number(value) || 0) * 1000;
  }

  // ---------- schermate ----------
  function setStatus(text) {
    const node = document.getElementById('dict-status');
    if (node) node.textContent = text;
  }

  function setProgress(session) {
    const node = document.getElementById('dict-progress');
    if (node) {
      node.textContent = 'Elemento ' + Math.min(session.index + 1, session.list.length) +
        ' di ' + session.list.length;
    }
    const bar = document.getElementById('dict-bar-fill');
    if (bar) {
      const pct = session.list.length ? (session.index / session.list.length) * 100 : 0;
      bar.style.width = pct + '%';
    }
  }

  function updatePauseButton(session) {
    const pauseBtn = document.getElementById('dict-pause');
    const resumeBtn = document.getElementById('dict-resume');
    if (pauseBtn) pauseBtn.disabled = session.paused;
    if (resumeBtn) resumeBtn.disabled = !session.paused;
  }

  function setPaused(session, paused) {
    if (!session || session.finished) return;
    session.paused = paused;
    if (paused) {
      stopCurrentSpeech();
      setStatus('Dettato in pausa ⏸️');
    } else {
      setStatus('Riprendo…');
    }
    updatePauseButton(session);
  }

  function pauseDictation() {
    setPaused(currentSession, true);
  }

  function resumeDictation() {
    setPaused(currentSession, false);
  }

  function optionButton(current, id, label, onPick) {
    return el('button', {
      class: 'opt-chip' + (current === id ? ' on' : ''),
      onclick: function () { onPick(id); }
    }, [label]);
  }

  function pauseField(label, key) {
    return el('div', { class: 'field' }, [
      el('label', {}, [label + ' (sec)']),
      el('input', {
        type: 'number',
        id: 'dict-pause-' + key,
        min: '0',
        max: '20',
        step: '1',
        value: String(settings.pauses[key]),
        inputmode: 'numeric',
        oninput: function (e) {
          settings.pauses[key] = clampInt(e.target.value, 0, 20, settings.pauses[key]);
        }
      })
    ]);
  }

  function renderSetup() {
    ensureStyles();
    stopCurrentSpeech();
    currentSession = null;
    const p = IAL.Store.active();
    if (!p) { IAL.Home.show(); return; }

    const counts = {
      syllables: poolFor('syllables', p).length,
      words: poolFor('words', p).length,
      sentences: poolFor('sentences', p).length
    };
    const currentInfo = typeInfo(settings.type);

    const typeButtons = TYPES.map(function (t) {
      return optionButton(settings.type, t.id, t.emoji + ' ' + t.label, function (id) {
        settings.type = id;
        renderSetup();
      });
    });

    const speedButtons = SPEEDS.map(function (sp) {
      return optionButton(settings.speed, sp.id, sp.emoji + ' ' + sp.label, function (id) {
        settings.speed = id;
        renderSetup();
      });
    });

    IAL.UI.renderScreen([
      el('div', { class: 'topbar' }, [
        el('button', { class: 'chip', onclick: function () { IAL.Home.show(); }, 'aria-label': 'Torna al menu' }, ['🏠 Menu'])
      ]),
      el('h1', { class: 'app-title' }, ['DETTATO']),
      el('p', { class: 'app-subtitle' }, ['Ascolta la voce e scrivi sul foglio ✏️']),
      el('div', { class: 'exercise-card' }, [
        el('div', { class: 'field' }, [
          el('label', {}, ['1. Cosa vuoi dettare?']),
          el('div', { class: 'opt-row' }, typeButtons)
        ]),
        el('div', { class: 'field' }, [
          el('label', {}, ['2. Quanti elementi? (1–30)']),
          el('input', {
            type: 'number', id: 'dict-qty', min: '1', max: '30', step: '1',
            value: String(settings.quantity), inputmode: 'numeric',
            oninput: function (e) { settings.quantity = clampInt(e.target.value, 1, 30, settings.quantity); }
          })
        ]),
        el('div', { class: 'field' }, [
          el('label', {}, ['3. Quante volte ripetere? (2–4)']),
          el('input', {
            type: 'number', id: 'dict-reps', min: '2', max: '4', step: '1',
            value: String(settings.repetitions), inputmode: 'numeric',
            oninput: function (e) { settings.repetitions = clampInt(e.target.value, 2, 4, settings.repetitions); }
          })
        ]),
        el('div', { class: 'field' }, [
          el('label', {}, ['4. Velocità della voce']),
          el('div', { class: 'opt-row' }, speedButtons)
        ]),
        el('div', { class: 'field' }, [
          el('label', {}, ['5. Pause per scrivere (secondi)']),
          el('div', { class: 'dict-pauses' }, [
            pauseField('Sillabe', 'syllables'),
            pauseField('Parole', 'words'),
            pauseField('Frasi', 'sentences')
          ])
        ]),
        el('p', { class: 'progress-note' }, [
          'Con le lettere attive: ' + counts.syllables + ' sillabe · ' +
          counts.words + ' parole · ' + counts.sentences + ' frasi.'
        ])
      ]),
      el('button', { class: 'btn btn-dict btn-block', style: 'margin-top:12px', onclick: begin }, [
        '▶️ INIZIA DETTATO'
      ]),
      el('button', { class: 'btn btn-soft btn-block', style: 'margin-top:10px', onclick: function () { IAL.Home.show(); } }, [
        '🏠 TORNA AL MENU'
      ]),
      el('p', { class: 'progress-note' }, ['Stai per dettare: ' + currentInfo.label.toLowerCase() + '.'])
    ]);
  }

  function renderPlayer(session) {
    ensureStyles();
    IAL.UI.renderScreen([
      el('div', { class: 'topbar' }, [
        el('button', { class: 'chip', onclick: leaveToHome }, ['🏠 Menu'])
      ]),
      el('h1', { class: 'app-title' }, ['DETTATO']),
      el('div', { class: 'dict-progress', id: 'dict-progress' }, [
        'Elemento 1 di ' + session.list.length
      ]),
      el('div', { class: 'dict-bar' }, [
        el('div', { class: 'dict-bar-fill', id: 'dict-bar-fill' })
      ]),
      el('div', { class: 'exercise-card dict-stage' }, [
        el('div', { class: 'dict-ear' }, ['👂']),
        el('div', { class: 'dict-status', id: 'dict-status' }, ['Ascolta…']),
        el('div', { class: 'dict-write' }, ['✏️ Scrivi sul foglio'])
      ]),
      el('div', { class: 'dict-controls' }, [
        el('button', { class: 'btn btn-gold', id: 'dict-pause', onclick: pauseDictation }, ['⏸️ PAUSA']),
        el('button', { class: 'btn btn-green', id: 'dict-resume', onclick: resumeDictation }, ['▶️ RIPRENDI']),
        el('button', { class: 'btn btn-primary', id: 'dict-repeat', onclick: repeatCurrent }, ['🔁 RIPETI']),
        el('button', { class: 'btn btn-danger', id: 'dict-terminate', onclick: terminate }, ['⏹️ TERMINA'])
      ])
    ]);
    updatePauseButton(session);
  }

  // ---------- avvio e sequenza ----------
  function normalizeSettings() {
    settings.quantity = clampInt(settings.quantity, 1, 30, 10);
    settings.repetitions = clampInt(settings.repetitions, 2, 4, 2);
    settings.pauses.syllables = clampInt(settings.pauses.syllables, 0, 20, 3);
    settings.pauses.words = clampInt(settings.pauses.words, 0, 20, 4);
    settings.pauses.sentences = clampInt(settings.pauses.sentences, 0, 20, 5);
  }

  function begin() {
    ensureStyles();
    normalizeSettings();
    const p = IAL.Store.active();
    if (!p) { IAL.Home.show(); return; }
    const pool = poolFor(settings.type, p);
    if (!pool.length) {
      IAL.UI.toast('Non ci sono ancora elementi con le lettere attive 🔒');
      return;
    }
    const list = sample(pool, settings.quantity);
    if (list.length < settings.quantity) {
      IAL.UI.toast('Ci sono solo ' + list.length + ' elementi disponibili con queste lettere.');
    }
    startWithList(list, {
      type: settings.type,
      speed: settings.speed,
      repetitions: settings.repetitions,
      pauses: Object.assign({}, settings.pauses)
    });
  }

  function startWithList(list, snapshot) {
    stopCurrentSpeech();
    const session = {
      list: list.slice(),
      index: 0,
      announced: [],
      paused: false,
      cancelled: false,
      repeatNow: false,
      finished: false,
      settings: {
        type: snapshot.type,
        speed: snapshot.speed,
        repetitions: Math.max(2, snapshot.repetitions || 2),
        pauses: Object.assign({}, snapshot.pauses)
      }
    };
    currentSession = session;
    renderPlayer(session);
    runSequence(session);
  }

  function runSequence(session) {
    const info = typeInfo(session.settings.type);
    const pause = pauseMs(session);
    const reps = session.settings.repetitions;

    (async function () {
      while (session.index < session.list.length) {
        if (session !== currentSession || session.cancelled) return;
        await waitIfPaused(session);
        if (session !== currentSession || session.cancelled) return;

        setProgress(session);
        const text = session.list[session.index];
        let r = 0;

        while (r < reps) {
          if (session !== currentSession || session.cancelled) return;
          if (session.repeatNow) { session.repeatNow = false; r = 0; }
          await waitIfPaused(session);
          if (session !== currentSession || session.cancelled) return;
          if (session.repeatNow) { session.repeatNow = false; r = 0; continue; }

          setStatus('Ascolta ' + info.noun + '… (' + (r + 1) + ' di ' + reps + ')');
          const spoken = await speakElement(text, session.settings.speed, session);
          if (session !== currentSession || session.cancelled) return;
          if (spoken === true && session.announced.indexOf(text) === -1) {
            session.announced.push(text);
          }
          if (session.repeatNow) { session.repeatNow = false; r = 0; continue; }

          // Voce interrotta (pausa): la stessa ripetizione viene rifatta
          // appena il dettato riprende, così ogni elemento si sente davvero.
          if (spoken === 'stopped') {
            await waitIfPaused(session);
            if (session !== currentSession || session.cancelled) return;
            continue;
          }

          r++;
          if (r < reps) {
            setStatus('Scrivi sul foglio ✏️');
            await waitPause(pause, session);
          }
        }

        if (session !== currentSession || session.cancelled) return;
        setStatus('Scrivi sul foglio ✏️');
        await waitPause(pause, session);
        if (session !== currentSession || session.cancelled) return;
        await waitIfPaused(session);
        if (session !== currentSession || session.cancelled) return;
        if (session.repeatNow) { session.repeatNow = false; continue; }
        session.index++;
        setProgress(session);
      }

      if (session !== currentSession || session.cancelled) return;
      session.finished = true;
      showSummary(session.announced.slice(), session.settings);
    })();
  }

  // ---------- controlli ----------
  function repeatCurrent() {
    const session = currentSession;
    if (!session || session.finished) return;
    session.paused = false;
    session.repeatNow = true;
    stopCurrentSpeech();
    setStatus('Ripeto…');
    updatePauseButton(session);
  }

  function terminate() {
    const session = currentSession;
    if (!session) { renderSetup(); return; }
    session.cancelled = true;
    stopCurrentSpeech();
    showSummary(session.announced.slice(), session.settings);
  }

  function leaveToHome() {
    if (currentSession) currentSession.cancelled = true;
    stopCurrentSpeech();
    currentSession = null;
    IAL.Home.show();
  }

  function showSummary(list, snapshot) {
    currentSession = null;
    stopCurrentSpeech();
    ensureStyles();

    const items = list.map(function (text, i) {
      return el('li', {}, [
        el('span', { class: 'dict-num' }, [(i + 1) + '.']),
        el('span', {}, [text])
      ]);
    });
    const body = items.length
      ? el('ol', { class: 'dict-summary' }, items)
      : el('p', { class: 'progress-note' }, ['Nessun elemento pronunciato.']);

    IAL.UI.renderScreen([
      el('div', { class: 'topbar' }, [
        el('button', { class: 'chip', onclick: function () { IAL.Home.show(); }, 'aria-label': 'Torna al menu' }, ['🏠 Menu'])
      ]),
      el('h1', { class: 'app-title' }, ['RIEPILOGO']),
      el('p', { class: 'app-subtitle' }, ['Controlla sul tuo foglio ✏️']),
      el('div', { class: 'exercise-card' }, [body]),
      items.length ? el('button', {
        class: 'btn btn-dict btn-block',
        style: 'margin-top:12px',
        onclick: function () { startWithList(list, snapshot); }
      }, ['🔁 RIPETI TUTTO']) : null,
      el('button', {
        class: 'btn btn-soft btn-block',
        style: 'margin-top:10px',
        onclick: renderSetup
      }, ['✏️ NUOVO DETTATO']),
      el('button', {
        class: 'btn btn-soft btn-block',
        style: 'margin-top:10px',
        onclick: function () { IAL.Home.show(); }
      }, ['🏠 TORNA AL MENU'])
    ]);
  }

  function show() {
    ensureStyles();
    stopCurrentSpeech();
    currentSession = null;
    renderSetup();
  }

  // Gli stili servono già nella home (pulsante DETTATO): li inseriamo
  // subito, senza toccare il foglio di stile condiviso.
  ensureStyles();

  return {
    show: show,
    // esposti solo per i test automatici
    _poolFor: poolFor,
    _settings: settings,
    _currentForTest: function () { return currentSession; }
  };
})();
