/* ============================================================
   IMPARO A LEGGERE — MODO G: COMPLETA LA PAROLA
   1. Compare l'immagine chiara di una parola italiana reale.
   2. La parola è divisa in sillabe: manca UNA sillaba di due
      lettere (consonante conosciuta + vocale: TA, TE, TI…),
      all'inizio, nel mezzo o alla fine.
   3. Il bambino scrive la sillaba CON IL DITO sulla lavagna,
      poi preme CONTROLLA: l'app riconosce le due lettere e le
      mette nelle DUE caselle vuote della parola.
   4. Il GIUDIZIO è del genitore, con i pulsanti CORRETTO,
      RIPROVA e CANCELLA sotto la lavagna:
      - CORRETTO → si sente SOLO la parola intera, diventa VERDE
        e dopo 2 secondi si passa alla successiva;
      - RIPROVA → parola ROSSA, caselle e lavagna cancellate,
        stessa parola da riscrivere;
      - CANCELLA → pulisce soltanto le caselle e la lavagna.
   Il riconoscimento è locale: confronta il tratto con lettere
   disegnate in diversi font (maiuscole e minuscole) e accetta
   solo le combinazioni che il bambino conosce. Nessuna sillaba
   viene pronunciata: al momento del passaggio si sente solo la
   parola completata.
   ============================================================ */
window.IAL = window.IAL || {};

IAL.Complete = (function () {
  const el = IAL.UI.el;

  // ---------- Riconoscimento della scrittura a mano ----------
  // Tutto funziona offline: nessun OCR da scaricare, nessun dato
  // inviato online. Il disegno viene confrontato con lettere e
  // sillabe CV disegnate in locale con diversi caratteri.
  const Recognizer = (function () {
    const GW = 32, GH = 44;   // griglia per una singola lettera
    const PW = 72, PH = 44;   // griglia per la sillaba intera
    const FONTS = [
      '"Comic Sans MS", "Chalkboard SE", "Segoe Print", "Segoe UI", sans-serif',
      'Arial, "Helvetica Neue", sans-serif',
      '"Times New Roman", Georgia, serif'
    ];
    const glyphCache = {};
    const pairCache = {};

    function contextOf(canvas) {
      try { return canvas.getContext('2d', { willReadFrequently: true }); }
      catch (err) { return canvas.getContext('2d'); }
    }

    // Ritaglia il disegno, lo ingrandisce e lo riduce a una piccola
    // griglia binaria: così la posizione del dito non conta più.
    function gridFromCanvas(src, w, h, crop) {
      if (!src || !src.width || !src.height) return null;
      const g = contextOf(src);
      if (!g) return null;
      const sx = crop ? (crop.x || 0) : 0;
      const sy = crop ? (crop.y || 0) : 0;
      const sw = crop ? crop.w : src.width - sx;
      const sh = crop ? crop.h : src.height - sy;
      if (sw <= 0 || sh <= 0) return null;
      let data;
      try { data = g.getImageData(sx, sy, sw, sh).data; }
      catch (err) { return null; }

      let minX = sw, minY = sh, maxX = -1, maxY = -1;
      for (let y = 0; y < sh; y++) {
        for (let x = 0; x < sw; x++) {
          if (data[(y * sw + x) * 4 + 3] > 40) {
            if (x < minX) minX = x;
            if (x > maxX) maxX = x;
            if (y < minY) minY = y;
            if (y > maxY) maxY = y;
          }
        }
      }
      if (maxX < 0) return null;

      const small = document.createElement('canvas');
      small.width = w; small.height = h;
      const sg = contextOf(small);
      if (!sg) return null;
      sg.imageSmoothingEnabled = true;
      sg.clearRect(0, 0, w, h);
      sg.drawImage(src, sx + minX, sy + minY, maxX - minX + 1, maxY - minY + 1, 0, 0, w, h);
      const sd = sg.getImageData(0, 0, w, h).data;
      const mask = new Uint8Array(w * h);
      for (let i = 0; i < mask.length; i++) mask[i] = sd[i * 4 + 3] > 80 ? 1 : 0;
      return mask;
    }

    function renderText(text, font) {
      const c = document.createElement('canvas');
      c.width = 240; c.height = 160;
      const g = contextOf(c);
      g.clearRect(0, 0, 240, 160);
      g.fillStyle = '#000';
      g.textAlign = 'center';
      g.textBaseline = 'middle';
      g.font = 'bold 110px ' + font;
      const m = g.measureText(text);
      const scale = Math.min((240 * 0.86) / (m.width || 1), (160 * 0.86) / 110, 1.8);
      g.save();
      g.translate(120, 80);
      g.scale(scale, scale);
      g.fillText(text, 0, 0);
      g.restore();
      return c;
    }

    function textMask(text, w, h, font) {
      return gridFromCanvas(renderText(text, font), w, h);
    }

    function variants(text) {
      const t = String(text || '');
      const list = [t.toUpperCase(), t.toLowerCase()];
      if (t.length === 2) {
        list.push(t[0].toUpperCase() + t[1].toLowerCase());
        list.push(t[0].toLowerCase() + t[1].toUpperCase());
      }
      return list.filter(function (v, i) { return v && list.indexOf(v) === i; });
    }

    function glyphTemplate(ch, fontIndex) {
      const key = ch + '|' + fontIndex;
      if (!glyphCache[key]) glyphCache[key] = textMask(ch, GW, GH, FONTS[fontIndex]);
      return glyphCache[key];
    }

    function pairTemplate(text, fontIndex) {
      const key = text + '|' + fontIndex;
      if (!pairCache[key]) pairCache[key] = textMask(text, PW, PH, FONTS[fontIndex]);
      return pairCache[key];
    }

    // Distanza di Chamfer: quanto le due forme differiscono, in cellule
    // della griglia. Viene calcolata in entrambe le direzioni.
    function distanceMap(mask, w, h) {
      const INF = 1e6;
      const d = new Float32Array(w * h);
      for (let i = 0; i < mask.length; i++) d[i] = mask[i] ? 0 : INF;
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const i = y * w + x;
          let v = d[i];
          if (x > 0) v = Math.min(v, d[i - 1] + 1);
          if (y > 0) v = Math.min(v, d[i - w] + 1);
          if (x > 0 && y > 0) v = Math.min(v, d[i - w - 1] + 1.414);
          if (x < w - 1 && y > 0) v = Math.min(v, d[i - w + 1] + 1.414);
          d[i] = v;
        }
      }
      for (let y = h - 1; y >= 0; y--) {
        for (let x = w - 1; x >= 0; x--) {
          const i = y * w + x;
          let v = d[i];
          if (x < w - 1) v = Math.min(v, d[i + 1] + 1);
          if (y < h - 1) v = Math.min(v, d[i + w] + 1);
          if (x < w - 1 && y < h - 1) v = Math.min(v, d[i + w + 1] + 1.414);
          if (x > 0 && y < h - 1) v = Math.min(v, d[i + w - 1] + 1.414);
          d[i] = v;
        }
      }
      return d;
    }

    function chamfer(a, b, w, h) {
      if (!a || !b) return 999;
      const da = distanceMap(a, w, h);
      const db = distanceMap(b, w, h);
      let sum = 0, n = 0;
      for (let i = 0; i < a.length; i++) {
        if (a[i]) { sum += db[i]; n++; }
        if (b[i]) { sum += da[i]; n++; }
      }
      return n ? sum / n : 999;
    }

    function pairScore(text, userMask) {
      let best = 999;
      variants(text).forEach(function (v) {
        FONTS.forEach(function (font, fi) {
          const t = pairTemplate(v, fi);
          if (t) best = Math.min(best, chamfer(userMask, t, PW, PH));
        });
      });
      return best;
    }

    function glyphScore(ch, userMask) {
      let best = 999;
      FONTS.forEach(function (font, fi) {
        const t = glyphTemplate(ch, fi);
        if (t) best = Math.min(best, chamfer(userMask, t, GW, GH));
      });
      return best;
    }

    // Divide il tratto in due lettere quando c'è uno spazio tra loro.
    // Se il bambino ha scritto attaccato, si usa il confronto sulla
    // sillaba intera.
    function columnRuns(mask, w, h) {
      const col = new Uint8Array(w);
      for (let x = 0; x < w; x++) {
        for (let y = 0; y < h; y++) {
          if (mask[y * w + x]) { col[x] = 1; break; }
        }
      }
      const runs = [];
      let start = -1;
      for (let x = 0; x <= w; x++) {
        const on = x < w && !!col[x];
        if (on && start < 0) start = x;
        if (!on && start >= 0) { runs.push({ a: start, b: x - 1 }); start = -1; }
      }
      // Il punto della "i" o un piccolo spacco possono creare tre o più
      // pezzi: si uniscono i buchi più piccoli fino ad averne due.
      while (runs.length > 2) {
        let best = 0, gap = Infinity;
        for (let i = 0; i < runs.length - 1; i++) {
          const g = runs[i + 1].a - runs[i].b;
          if (g < gap) { gap = g; best = i; }
        }
        runs[best] = { a: runs[best].a, b: runs[best + 1].b };
        runs.splice(best + 1, 1);
      }
      return runs;
    }

    function defaultCandidates() {
      const out = [];
      IAL.CONFIG.CONSONANTS.forEach(function (c) {
        IAL.CONFIG.VOWELS.forEach(function (v) { out.push(c + v); });
      });
      return out;
    }

    function recognize(canvas, candidates) {
      const user = gridFromCanvas(canvas, PW, PH);
      if (!user) return null;

      // Se il tratto si separa in due lettere, confronto ognuna con
      // l'alfabeto; altrimenti confronto la sillaba intera.
      let segments = null;
      const runs = columnRuns(user, PW, PH);
      if (runs.length === 2 && canvas.width && canvas.height) {
        const sx = canvas.width / PW;
        segments = [
          gridFromCanvas(canvas, GW, GH, {
            x: Math.floor(runs[0].a * sx), y: 0,
            w: Math.max(1, Math.ceil((runs[0].b - runs[0].a + 1) * sx)), h: canvas.height
          }),
          gridFromCanvas(canvas, GW, GH, {
            x: Math.floor(runs[1].a * sx), y: 0,
            w: Math.max(1, Math.ceil((runs[1].b - runs[1].a + 1) * sx)), h: canvas.height
          })
        ];
        if (!segments[0] || !segments[1]) segments = null;
      }

      const list = (candidates && candidates.length ? candidates : defaultCandidates());
      let best = null, second = null;
      list.forEach(function (raw) {
        const syl = String(raw || '').toUpperCase();
        if (syl.length !== 2) return;
        let score = pairScore(syl, user);
        if (segments) {
          const splitScore = glyphScore(syl[0], segments[0]) + glyphScore(syl[1], segments[1]);
          score = Math.min(score, splitScore);
        }
        const item = { text: syl, score: score };
        if (!best || score < best.score) { second = best; best = item; }
        else if (!second || score < second.score) { second = item; }
      });
      if (!best) return null;
      // Soglia calibrata sulle lettere disegnate con il dito: se il
      // tratto non somiglia a nessuna CV, meglio chiedere di riprovare.
      if (best.score > 3.4) return null;
      if (second && (second.score - best.score) < 0.12 && best.score > 1.5) return null;
      return best.text;
    }

    // Usato solo dai collaudi: disegna la sillaba come la disegnerebbe
    // il bambino, con lo stesso carattere dei modelli di riconoscimento.
    function drawForTest(canvas, ctx, text) {
      if (!canvas || !ctx) return false;
      const rect = canvas.getBoundingClientRect();
      const w = rect.width || canvas.width;
      const h = rect.height || canvas.height;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.scale(dpr, dpr);
      ctx.fillStyle = '#2F5E91';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.font = 'bold ' + Math.round(h * 0.62) + 'px ' + FONTS[0];
      ctx.fillText(String(text || '').toUpperCase(), w / 2, h / 2);
      ctx.restore();
      return true;
    }

    return { recognize: recognize, drawForTest: drawForTest };
  })();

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
  let checking = false;
  let nextTimer = null;
  let lastRecognized = '';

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
      el('button', { class: 'btn btn-green btn-block cp-check', id: 'cp-check-btn', onclick: check }, ['✅', 'CONTROLLA']),
      el('div', { class: 'parent-label' }, ['🔒 Solo per il genitore']),
      el('div', { class: 'actions parent-actions', id: 'cp-parent' }, [
        el('button', { class: 'btn btn-green', onclick: parentCorrect }, ['✅', 'CORRETTO']),
        el('button', { class: 'btn btn-orange', onclick: parentRetry }, ['🔁', 'RIPROVA']),
        el('button', { class: 'btn btn-soft', onclick: clearFilled }, ['🧽', 'CANCELLA'])
      ]),
      el('div', { class: 'actions', id: 'cp-actions' }, [
        el('button', { class: 'btn btn-primary', onclick: sayCurrent }, ['🔊', 'SENTI LA PAROLA']),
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
    if (!ctx || !sessionOn || correct || checking) return;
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
    checking = false;
    lastRecognized = '';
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
    setMsg('Scrivi con il dito la sillaba che manca (due lettere) ✍️', '');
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
      const letters = filled[i] ? String(filled[i]).slice(0, 2) : '';
      for (let k = 0; k < 2; k++) {
        const ch = letters[k] || '';
        slots.appendChild(el('span', {
          class: 'ws-blank' + (ch ? ' filled' : ''),
          id: 'cp-b' + i + '-' + k,
          'aria-label': ch ? 'Lettera ' + ch : 'Casella vuota'
        }, [ch]));
      }
    });
  }

  // CONTROLLA: l'app legge le due lettere disegnate e le mette nelle
  // due caselle. NON dà il giudizio: tocca al genitore.
  function check() {
    if (!current || !sessionOn || correct || checking) return;
    if (!hasInk) { IAL.UI.toast('Scrivi le due lettere con il dito ✍️'); return; }
    checking = true;
    const p = IAL.Store.active();
    const candidates = current.candidates || IAL.Engine.completeCandidates(p);
    const text = Recognizer.recognize(canvas, candidates);
    checking = false;

    if (!text) {
      setMsg('Non ho capito: riprova a scrivere più grande ✍️', 'try');
      return;
    }

    lastRecognized = text;
    filled[current.missing[0]] = text;
    renderSlots();
    setMsg('Ora chiedi a un adulto: CORRETTO o RIPROVA 👨‍👩‍👧', '');
  }

  // Il genitore conferma: si sente SOLO la parola intera, la parola
  // diventa verde e dopo 2 secondi arriva quella successiva.
  function parentCorrect() {
    if (!current || correct) return;
    const ex = current;
    clearTimers();
    IAL.UI.stopSpeech();   // nessun audio della sillaba può restare
    correct = true;
    wrong = false;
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

  // Il genitore riprova: parola rossa, tutto cancellato, stessa parola.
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
    setMsg('Scrivi con il dito la sillaba che manca (due lettere) ✍️', '');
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
    wrongForTest: function () { return wrong; },
    correctForTest: function () { return correct; },
    recognizedForTest: function () { return lastRecognized; },
    drawnForTest: function () { return hasInk; },
    writeForTest: function (text) {
      if (!current || !canvas || !ctx) return false;
      wrong = false;
      correct = false;
      Recognizer.drawForTest(canvas, ctx, text);
      hasInk = true;
      return true;
    }
  };
})();
