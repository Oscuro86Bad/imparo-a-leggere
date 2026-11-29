/* ============================================================
   IMPARO A LEGGERE — MODO G: COMPLETA LA PAROLA
   1. Compare l'immagine chiara di una parola italiana reale.
   2. La parola è divisa in sillabe: una o due possono mancare
      all'inizio, nel mezzo o alla fine.
   3. Sotto c'è la "sezione testo": tessere di sillabe toccabili
      con il dito. Ogni tessera viene letta a voce e inserita
      nella prima casella vuota; toccando una casella piena la
      tessera torna nel testo.
   4. Quando le caselle sono piene l'app verifica da sola:
      - giusto → stellina, parola pronunciata e parola successiva;
      - sbagliato → parola ROSSA, caselle cancellate e stessa
        parola da riprovare.
   La sezione resta svincolata da lunghezze, livelli e sillabe
   studiate: basta una consonante attiva e una sillaba da inserire
   composta solo da lettere conosciute.
   ============================================================ */
window.IAL = window.IAL || {};

IAL.Complete = (function () {
  const el = IAL.UI.el;
  let current = null;
  let sessionOn = false;
  let filled = [];
  let usedTiles = {};
  let answered = false;
  let wrong = false;
  let retryTimer = null;

  function show() {
    sessionOn = true;
    render();
    next();
  }

  function hide() {
    sessionOn = false;
    if (retryTimer) { clearTimeout(retryTimer); retryTimer = null; }
    IAL.UI.stopSpeech();
  }

  function render() {
    const topbar = el('div', { class: 'topbar' }, [
      el('button', { class: 'chip', onclick: function () { hide(); IAL.Home.show(); }, 'aria-label': 'Torna al menu' }, ['🏠 Menu'])
    ]);

    const card = el('div', { class: 'exercise-card cp-card' }, [
      el('div', { class: 'exercise-type', id: 'cp-type' }, ['Completa la parola']),
      el('div', { class: 'choice-img', id: 'cp-img' }, ['…']),
      el('div', { class: 'word-slots', id: 'cp-slots' }, []),
      el('div', { class: 'feedback-msg', id: 'cp-msg' }, ['']),
      el('div', { class: 'text-bank', id: 'cp-bank' }, [
        el('div', { class: 'bank-label' }, ['TESTO — tocca una sillaba con il dito 👆']),
        el('div', { class: 'bank-tiles', id: 'cp-tiles' }, [])
      ]),
      el('div', { class: 'actions', id: 'cp-actions' }, [
        el('button', { class: 'btn btn-primary', onclick: sayCurrent }, ['🔊', 'SENTI LA PAROLA']),
        el('button', { class: 'btn btn-soft', onclick: clearFilled }, ['🧽', 'CANCELLA']),
        el('button', { class: 'btn btn-soft', onclick: next }, ['⏭️', 'SALTA'])
      ])
    ]);

    IAL.UI.renderScreen([
      topbar,
      el('h1', { class: 'app-title' }, [
        'COMPLETA LA PAROLA',
        el('span', { class: 'cloud-badge' }, ['(NEW-BETA)'])
      ]),
      card,
      el('p', { class: 'progress-note', id: 'cp-note' }, ['']),
      el('button', { class: 'btn btn-soft btn-block', style: 'margin-top:10px', onclick: function () { hide(); IAL.Home.show(); } }, ['🏠 TORNA AL MENU'])
    ]);
  }

  // ---------- Esercizio ----------
  function next() {
    IAL.UI.stopSpeech();
    if (retryTimer) { clearTimeout(retryTimer); retryTimer = null; }
    const p = IAL.Store.active();
    const ex = IAL.Engine.nextComplete(p);

    const imgEl = document.getElementById('cp-img');
    if (!imgEl) return;

    answered = false;
    wrong = false;
    usedTiles = {};
    setMsg('', '');

    if (!ex) {
      current = null;
      filled = [];
      imgEl.textContent = '🤔';
      renderSlots();
      renderBank();
      const noteEl = document.getElementById('cp-note');
      if (noteEl) {
        noteEl.textContent = 'Per questa sezione serve almeno una consonante attiva: ' +
          'attivane una nell’Area Genitori 🔒';
      }
      return;
    }

    current = ex;
    filled = ex.parts.map(function () { return null; });
    imgEl.innerHTML = '';
    imgEl.appendChild(IAL.UI.pic(ex.img));
    renderSlots();
    renderBank();
    setMsg('Tocca le sillabe del testo e mettile nelle caselle 👆', '');
    updateNote();
  }

  function renderSlots() {
    const slots = document.getElementById('cp-slots');
    if (!slots) return;
    slots.innerHTML = '';
    slots.className = 'word-slots' + (wrong ? ' wrong' : '') + (answered && !wrong ? ' checking' : '');
    if (!current) return;
    // una sillaba per riquadro: anche le parole lunghe stanno su una riga
    slots.style.setProperty('--ws-n', current.parts.length);
    current.parts.forEach(function (syl, i) {
      if (current.missing.indexOf(i) === -1) {
        slots.appendChild(el('span', { class: 'ws-letter' }, [syl]));
        return;
      }
      const text = filled[i] || '';
      slots.appendChild(el('span', {
        class: 'ws-blank' + (text ? ' filled' : ''),
        id: 'cp-b' + i,
        onclick: function () { unchoose(i); },
        'aria-label': text ? 'Tocca per togliere ' + text : 'Casella vuota'
      }, [text]));
    });
  }

  function renderBank() {
    const box = document.getElementById('cp-tiles');
    if (!box) return;
    box.innerHTML = '';
    if (!current) return;
    current.tiles.forEach(function (tile) {
      const used = !!usedTiles[tile.id];
      box.appendChild(el('button', {
        class: 'cp-tile' + (used ? ' used' : ''),
        id: 'cp-t-' + tile.id,
        onclick: function () { chooseTile(tile); }
      }, [tile.text]));
    });
  }

  // Il dito tocca una tessera del "testo": viene letta e va nella prima
  // casella vuota. Le caselle possono essere inizio, metà o fine parola.
  function chooseTile(tile) {
    if (!current || answered || wrong || !tile || usedTiles[tile.id]) return;
    const pos = current.missing.filter(function (i) { return !filled[i]; })[0];
    if (pos === undefined) return;
    filled[pos] = tile.text;
    usedTiles[tile.id] = true;
    IAL.UI.say(tile.text);
    renderSlots();
    renderBank();
    if (current.missing.every(function (i) { return !!filled[i]; })) {
      answered = true;
      setTimeout(checkAnswer, 320);
    }
  }

  // Toccare una casella piena restituisce la tessera al testo.
  function unchoose(i) {
    if (!current || answered || wrong || !filled[i]) return;
    let tile = null;
    current.tiles.forEach(function (t) {
      if (!tile && usedTiles[t.id] && t.text === filled[i]) tile = t;
    });
    if (tile) delete usedTiles[tile.id];
    filled[i] = null;
    renderSlots();
    renderBank();
  }

  function clearFilled() {
    if (!current) return;
    if (retryTimer) { clearTimeout(retryTimer); retryTimer = null; }
    answered = false;
    wrong = false;
    usedTiles = {};
    filled = current.parts.map(function () { return null; });
    renderSlots();
    renderBank();
    setMsg('Tocca le sillabe del testo e mettile nelle caselle 👆', '');
  }

  function checkAnswer() {
    if (!current || !answered || !sessionOn) return;
    const ex = current;
    const ok = ex.blanks.every(function (syl, k) { return filled[ex.missing[k]] === syl; });
    if (ok) {
      const p = IAL.Store.active();
      IAL.Store.record(p, ex, true);
      IAL.UI.starBurst('⭐');
      setMsg(IAL.UI.praise(), '');
      updateNote();
      IAL.UI.say(ex.word, function () {
        if (!sessionOn || current !== ex) return;
        setTimeout(function () {
          if (sessionOn && current === ex) next();
        }, 550);
      });
      return;
    }

    // Errore: parola rossa, poi si cancellano caselle e tessere e si
    // ripropone LA STESSA parola, senza passare alla successiva.
    wrong = true;
    IAL.UI.stopSpeech();
    renderSlots();
    setMsg('Non è giusto: riprova 🔁', 'try');
    retryTimer = setTimeout(function () {
      if (!sessionOn || current !== ex) return;
      retryTimer = null;
      wrong = false;
      answered = false;
      usedTiles = {};
      filled = ex.parts.map(function () { return null; });
      renderSlots();
      renderBank();
      setMsg('Riprova: tocca le sillabe giuste 👆', 'try');
    }, 1000);
  }

  function sayCurrent() {
    if (current) IAL.UI.say(current.word);
  }

  function setMsg(text, cls) {
    const msgEl = document.getElementById('cp-msg');
    if (!msgEl) return;
    msgEl.textContent = text;
    msgEl.className = 'feedback-msg' + (cls ? ' ' + cls : '');
  }

  function updateNote() {
    const p = IAL.Store.active();
    const noteEl = document.getElementById('cp-note');
    if (!noteEl) return;
    noteEl.textContent = '⭐ ' + p.stats.stars + ' stelline · ' + p.stats.correct + ' esercizi corretti';
  }

  return {
    show: show,
    hide: hide,
    currentForTest: function () { return current; },
    filledForTest: function () { return filled.slice(); },
    bankForTest: function () {
      return current ? current.tiles.map(function (t) { return t.text; }) : [];
    },
    wrongForTest: function () { return wrong; },
    tapTileForTest: function (text) {
      const tile = current && current.tiles.filter(function (t) {
        return t.text === text && !usedTiles[t.id];
      })[0];
      if (tile) chooseTile(tile);
      return !!tile;
    }
  };
})();
