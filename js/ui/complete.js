/* ============================================================
   IMPARO A LEGGERE — MODO G: COMPLETA LA PAROLA
   1. Compare l'immagine chiara di una parola italiana reale.
   2. La parola è divisa in sillabe: manca UNA sillaba di due
      lettere (consonante conosciuta + vocale: TA, TE, TI…),
      all'inizio, nel mezzo o alla fine.
   3. Il bambino scrive la sillaba CON IL DITO sulla lavagna.
      L'app NON legge e NON riconosce ciò che è stato scritto.
   4. Il GENITORE legge la parola scritta dal bambino e decide
      con i quattro pulsanti sotto la lavagna:
      - CONFERMA → mette le DUE LETTERE mancanti nelle caselle, fa
        sentire SOLO la parola intera, diventa VERDE e dopo 2 secondi
        si passa alla successiva;
      - RIPROVA → parola ROSSA, lavagna cancellata, stessa parola;
      - CANCELLA → pulisce soltanto la lavagna, senza giudicare;
      - ASCOLTA → fa sentire la parola da completare.
    ============================================================ */
window.IAL = window.IAL || {};

IAL.Complete = (function () {
  const el = IAL.UI.el;

  // ---------- Stato ----------
  let current = null;
  let sessionOn = false;
  let filled = [];
  let canvas = null;
  let ctx = null;
  let padRect = null;
  let drawing = false;
  let hasInk = false;
  let wrong = false;
  let correct = false;
  let nextTimer = null;

  function show() {
    sessionOn = true;
    render();
    next();
  }

  function hide() {
    sessionOn = false;
    clearTimers();
    IAL.UI.stopSpeech();
  }

  function clearTimers() {
    if (nextTimer) { clearTimeout(nextTimer); nextTimer = null; }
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
      el('canvas', { class: 'draw-pad', id: 'cp-canvas', 'aria-label': 'Scrivi qui la sillaba con il dito' }),
      el('div', { class: 'parent-label' }, ['🔒 Genitore: leggi la parola scritta e decidi']),
      el('div', { class: 'actions parent-actions', id: 'cp-parent' }, [
        el('button', { class: 'btn btn-green', onclick: parentConfirm }, ['✅', 'CONFERMA']),
        el('button', { class: 'btn btn-orange', onclick: parentRetry }, ['🔁', 'RIPROVA']),
        el('button', { class: 'btn btn-soft', onclick: clearFilled }, ['🧽', 'CANCELLA']),
        el('button', { class: 'btn btn-primary', onclick: listen }, ['🔊', 'ASCOLTA'])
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

    bindPad();
  }

  // ---------- Lavagna (canvas) ----------
  function bindPad() {
    canvas = document.getElementById('cp-canvas');
    if (!canvas) return;
    padRect = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.round(padRect.width * dpr));
    canvas.height = Math.max(1, Math.round(padRect.height * dpr));
    ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.lineWidth = 10;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.strokeStyle = '#2F5E91';
    canvas.addEventListener('pointerdown', padDown);
    canvas.addEventListener('pointermove', padMove);
    canvas.addEventListener('pointerup', padUp);
    canvas.addEventListener('pointercancel', padUp);
    canvas.addEventListener('pointerleave', padUp);
  }

  function padPoint(e) {
    if (!padRect) padRect = canvas.getBoundingClientRect();
    return { x: e.clientX - padRect.left, y: e.clientY - padRect.top };
  }

  function padDown(e) {
    if (!ctx || !sessionOn || correct) return;
    e.preventDefault();
    // Appena ricomincia a scrivere, la parola torna nera.
    if (wrong) { wrong = false; renderSlots(); }
    padRect = canvas.getBoundingClientRect();
    drawing = true;
    hasInk = true;
    try { canvas.setPointerCapture(e.pointerId); } catch (err) { /* non sempre disponibile */ }
    const pt = padPoint(e);
    ctx.beginPath();
    ctx.moveTo(pt.x, pt.y);
    ctx.lineTo(pt.x + 0.1, pt.y + 0.1);
    ctx.stroke();
  }

  function padMove(e) {
    if (!drawing || !ctx) return;
    e.preventDefault();
    const pt = padPoint(e);
    ctx.lineTo(pt.x, pt.y);
    ctx.stroke();
  }

  function padUp() { drawing = false; }

  function clearPad() {
    if (!ctx || !canvas) return;
    ctx.save();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.restore();
    drawing = false;
    hasInk = false;
  }

  // ---------- Esercizio ----------
  function next() {
    IAL.UI.stopSpeech();
    clearTimers();
    const p = IAL.Store.active();
    const ex = IAL.Engine.nextComplete(p);

    const imgEl = document.getElementById('cp-img');
    if (!imgEl) return;

    current = ex;
    filled = ex ? ex.parts.map(function () { return null; }) : [];
    wrong = false;
    correct = false;
    clearPad();
    setMsg('', '');

    if (!ex) {
      imgEl.textContent = '🤔';
      renderSlots();
      const noteEl = document.getElementById('cp-note');
      if (noteEl) {
        noteEl.textContent = 'Per questa sezione serve almeno una consonante attiva: ' +
          'attivane una nell’Area Genitori 🔒';
      }
      return;
    }

    imgEl.innerHTML = '';
    imgEl.appendChild(IAL.UI.pic(ex.img));
    renderSlots();
    setMsg('Scrivi con il dito la sillaba che manca (due lettere) ✍️ — il genitore ascolta e decide', '');
    updateNote();
  }

  function renderSlots() {
    const slots = document.getElementById('cp-slots');
    if (!slots) return;
    slots.innerHTML = '';
    slots.className = 'word-slots' + (wrong ? ' wrong' : '') + (correct ? ' correct' : '');
    if (!current) return;
    // Una casella per ogni lettera mancante: la sillaba è di due lettere.
    const total = current.parts.length + current.missing.length;
    slots.style.setProperty('--ws-n', total);
    current.parts.forEach(function (syl, i) {
      if (current.missing.indexOf(i) === -1) {
        slots.appendChild(el('span', { class: 'ws-letter' }, [syl]));
        return;
      }
      // Fino al giudizio del genitore le caselle restano vuote: chi scrive
      // è il bambino. Solo CONFERMA mostra le due lettere corrette.
      const letters = correct ? (filled[i] || '') : '';
      for (let k = 0; k < 2; k++) {
        slots.appendChild(el('span', {
          class: 'ws-blank' + (letters[k] ? ' filled' : ''),
          id: 'cp-b' + i + '-' + k,
          'aria-label': letters[k] ? 'Lettera mancante' : 'Casella vuota'
        }, [letters[k] || '']));
      }
    });
  }

  // Il genitore conferma: le due caselle prendono le lettere mancanti
  // corrette, si sente SOLO la parola intera, la parola diventa verde e
  // dopo 2 secondi arriva quella successiva.
  function parentConfirm() {
    if (!current || correct) return;
    const ex = current;
    clearTimers();
    IAL.UI.stopSpeech();
    correct = true;
    wrong = false;
    ex.missing.forEach(function (i, n) { filled[i] = ex.blanks[n] || ''; });
    renderSlots();
    const p = IAL.Store.active();
    IAL.Store.record(p, ex, true);
    IAL.UI.starBurst('⭐');
    setMsg(IAL.UI.praise(), '');
    updateNote();
    IAL.UI.say(ex.word);
    nextTimer = setTimeout(function () {
      if (sessionOn && current === ex) next();
    }, 2000);
  }

  // Il genitore riprova: parola rossa, lavagna cancellata, stessa parola.
  function parentRetry() {
    if (!current) return;
    clearTimers();
    IAL.UI.stopSpeech();
    wrong = true;
    correct = false;
    filled = current.parts.map(function () { return null; });
    clearPad();
    renderSlots();   // la parola resta rossa finché il bambino non riscrive
    setMsg('Riprova: scrivi di nuovo le lettere mancanti ✍️', 'try');
  }

  function clearFilled() {
    if (!current) return;
    clearTimers();
    wrong = false;
    correct = false;
    filled = current.parts.map(function () { return null; });
    clearPad();
    renderSlots();
    setMsg('Scrivi con il dito la sillaba che manca (due lettere) ✍️ — il genitore ascolta e decide', '');
  }

  function listen() {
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
    wrongForTest: function () { return wrong; },
    correctForTest: function () { return correct; },
    drawnForTest: function () { return hasInk; },
    writeForTest: function (text) {
      if (!current || !canvas || !ctx) return false;
      wrong = false;
      correct = false;
      filled = current.parts.map(function () { return null; });
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = canvas.width / dpr;
      const h = canvas.height / dpr;
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.restore();
      ctx.fillStyle = '#2F5E91';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = 'bold ' + Math.max(28, Math.min(76, w / 3)) + 'px sans-serif';
      ctx.fillText(String(text || '').toUpperCase(), w / 2, h / 2);
      hasInk = true;
      return true;
    }
  };
})();
