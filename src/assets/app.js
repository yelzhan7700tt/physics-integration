(() => {
  document.documentElement.classList.add('js');
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const store = {
    get(k, d) { try { return JSON.parse(localStorage.getItem('pi:' + k)) ?? d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem('pi:' + k, JSON.stringify(v)); } catch {} }
  };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const icon = id => `<svg class="icon" aria-hidden="true"><use href="#${id}"/></svg>`;

  /* header */
  const top = $('.top');
  const onScroll = () => top && top.classList.toggle('scrolled', scrollY > 8);
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
  const nav = $('#nav'), mb = $('#menuBtn');
  const closeMenu = () => { nav.classList.remove('open'); mb.setAttribute('aria-expanded', 'false'); mb.setAttribute('aria-label', 'Мәзірді ашу'); };
  mb && mb.addEventListener('click', () => {
    const o = nav.classList.toggle('open');
    mb.setAttribute('aria-expanded', o); mb.setAttribute('aria-label', o ? 'Мәзірді жабу' : 'Мәзірді ашу');
  });
  $$('.dd').forEach(b => {
    const sm = document.getElementById(b.getAttribute('aria-controls'));
    b.addEventListener('click', e => { e.stopPropagation(); const o = sm.classList.toggle('open'); b.setAttribute('aria-expanded', o); });
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('.menu li')) $$('.submenu.open').forEach(s => { s.classList.remove('open'); $(`[aria-controls="${s.id}"]`).setAttribute('aria-expanded', 'false'); });
  });
  addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    const open = $('.submenu.open');
    if (open) { open.classList.remove('open'); const b = $(`[aria-controls="${open.id}"]`); b.setAttribute('aria-expanded', 'false'); b.focus(); return; }
    if (nav && nav.classList.contains('open')) { closeMenu(); mb.focus(); }
  });

  /* reveal */
  const io = new IntersectionObserver(es => es.forEach(en => { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } }), { rootMargin: '0px 0px -6% 0px' });
  $$('.reveal').forEach(el => io.observe(el));

  /* video dialog */
  const dlg = $('#vid');
  if (dlg) {
    const box = $('#vidBox'); let last = null;
    document.addEventListener('click', e => {
      const b = e.target.closest('[data-v]'); if (!b) return;
      last = b; $('#vidTitle').textContent = b.dataset.t;
      box.innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(b.dataset.v)}?autoplay=1&rel=0" title="${esc(b.dataset.t)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
      dlg.showModal();
    });
    $('#vidClose').addEventListener('click', () => dlg.close());
    dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close(); });
    dlg.addEventListener('close', () => { box.innerHTML = ''; last && last.focus(); });
  }
  $$('.thumb img').forEach(i => i.addEventListener('error', () => i.remove()));

  /* home: integration map */
  const map = $('#map');
  if (map) {
    const subs = JSON.parse($('#mapData').textContent);
    const cx = 270, cy = 270, R = 196, L = [], N = [];
    subs.forEach((s, i) => {
      const a = -Math.PI / 2 + i * 2 * Math.PI / subs.length, x = cx + R * Math.cos(a), y = cy + R * Math.sin(a);
      L.push(`<line class="link" data-i="${i}" x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}"/>`);
      const w = s.n.split(' ');
      const t = w.length > 1 ? `<text x="${x}" y="${y - 8}">${esc(w[0])}</text><text x="${x}" y="${y + 8}">${esc(w.slice(1).join(' '))}</text>` : `<text x="${x}" y="${y}">${esc(s.n)}</text>`;
      N.push(`<a class="node" href="${s.href}" data-i="${i}" aria-label="Физика және ${esc(s.n)}"><circle cx="${x}" cy="${y}" r="48"/>${t}</a>`);
    });
    $('#mapLinks').innerHTML = L.join(''); $('#mapNodes').innerHTML = N.join('');
    const hl = (i, on) => { const l = $(`.link[data-i="${i}"]`, map); l && l.classList.toggle('on', on); };
    $$('.node', map).forEach(n => {
      ['mouseenter', 'focus'].forEach(ev => n.addEventListener(ev, () => hl(n.dataset.i, true)));
      ['mouseleave', 'blur'].forEach(ev => n.addEventListener(ev, () => hl(n.dataset.i, false)));
    });
  }

  /* lectures: read state + search */
  const read = new Set(store.get('read', []));
  const lecList = $('#lecList');
  if (lecList) {
    const items = $$('.lec', lecList);
    const paint = () => {
      items.forEach(a => { const r = read.has(a.dataset.n); a.classList.toggle('read', r); $('.st', a).innerHTML = r ? icon('i-check-c') + 'Оқылды' : 'Оқу'; });
      const p = Math.round(read.size / items.length * 100);
      $('#lecBar').style.width = p + '%'; $('#lecPct').textContent = `${read.size} / ${items.length} оқылды`;
    };
    paint();
    document.addEventListener('pi:synced', () => { store.get('read', []).forEach(x => read.add(x)); paint(); });
    const s = $('#lecSearch'), empty = $('#lecEmpty'); let t;
    s.addEventListener('input', () => {
      clearTimeout(t); t = setTimeout(() => {
        const q = s.value.trim().toLowerCase(); let n = 0;
        items.forEach(a => { const ok = !q || a.dataset.q.includes(q); a.hidden = !ok; if (ok) n++; });
        empty.style.display = n ? 'none' : 'block';
      }, 140);
    });
  }
  const mr = $('#markRead');
  if (mr) {
    const n = mr.dataset.n;
    const paint = () => { const r = read.has(n); mr.setAttribute('aria-pressed', r); mr.innerHTML = icon('i-check-c') + (r ? 'Оқылды деп белгіленді' : 'Оқылды деп белгілеу'); };
    paint();
    mr.addEventListener('click', () => { const on = !read.has(n); on ? read.add(n) : read.delete(n); store.set('read', [...read]); paint(); document.dispatchEvent(new CustomEvent('pi:read', { detail: { n, on } })); });
    document.addEventListener('pi:synced', () => { store.get('read', []).forEach(x => read.add(x)); paint(); });
    const bar = $('.read-progress'), art = $('.article');
    const upd = () => { const r = art.getBoundingClientRect(); const h = r.height - innerHeight; const p = Math.min(1, Math.max(0, -r.top / (h > 0 ? h : 1))); bar.style.width = (p * 100) + '%'; };
    addEventListener('scroll', upd, { passive: true }); upd();
  }

  /* tests index: best scores */
  const paintBest = () => $$('[data-best]').forEach(el => { const b = store.get('best:' + el.dataset.best, null); if (b != null) { el.hidden = false; el.innerHTML = icon('i-check-c') + `Үздік нәтиже: ${b}%`; } });
  paintBest(); document.addEventListener('pi:synced', paintBest);

  /* quiz engine */
  const qroot = $('#quiz');
  if (qroot) {
    const D = JSON.parse($('#quizData').textContent);
    const total = D.qs.length, L = 'ABCDE';
    let i = 0, score = 0, answers = [];
    const card = $('.q-card', qroot);
    const go = html => { card.innerHTML = html; const f = $('[data-focus]', card); f && f.focus({ preventScroll: true }); };
    const start = () => {
      go(`<div class="q-start"><div class="big">${total}</div><div class="q-num" style="margin-top:6px">сұрақ</div>
        <p>Әр сұраққа бір дұрыс жауап бар. Жауапты таңдағаннан кейін бірден дұрыс-бұрысын көресіз. Соңында нәтиже мен қателеріңіздің талдауы шығады.</p>
        <button class="btn btn-primary" id="qGo" data-focus>Тестті бастау ${icon('i-arrow')}</button></div>`);
      $('#qGo').addEventListener('click', () => { i = 0; score = 0; answers = []; show(); });
    };
    const show = () => {
      const q = D.qs[i];
      go(`<div class="q-top"><span>Сұрақ ${i + 1} / ${total}</span><div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${i}"><i style="width:${i / total * 100}%"></i></div><span>${score} дұрыс</span></div>
        <div class="q-body"><div class="q-num">Сұрақ ${String(i + 1).padStart(2, '0')}</div>
        <h2 class="q-text" tabindex="-1" data-focus>${q.q}</h2>
        ${q.img ? `<img class="q-img" src="${q.img}" alt="" onerror="this.remove()">` : ''}
        <ul class="opts">${q.a.map((a, k) => `<li><button class="opt" data-k="${k + 1}"><span class="k">${L[k]}</span><span>${a}</span><span class="mark"></span></button></li>`).join('')}</ul></div>
        <div class="q-foot"><div class="feedback" aria-live="polite"></div><button class="btn btn-primary" id="qNext" hidden>${i + 1 < total ? 'Келесі сұрақ' : 'Нәтижені көру'} ${icon('i-arrow')}</button></div>`);
      $$('.opt', card).forEach(b => b.addEventListener('click', () => pick(+b.dataset.k)));
    };
    const pick = k => {
      const q = D.qs[i], ok = k === q.r;
      if (ok) score++;
      answers.push({ k, ok });
      $$('.opt', card).forEach(b => {
        const n = +b.dataset.k; b.disabled = true;
        if (n === q.r) { b.classList.add('right'); $('.mark', b).innerHTML = icon('i-check-c'); }
        else if (n === k) { b.classList.add('wrong'); $('.mark', b).innerHTML = icon('i-x'); }
        else b.classList.add('dim');
      });
      const fb = $('.feedback', card);
      fb.className = 'feedback ' + (ok ? 'ok' : 'no');
      fb.textContent = ok ? 'Дұрыс! Жарайсыз.' : `Қате. Дұрыс жауап: ${L[q.r - 1]}`;
      $('.q-top span:last-child', card).textContent = `${score} дұрыс`;
      const nx = $('#qNext'); nx.hidden = false; nx.focus();
      nx.addEventListener('click', () => { i++; i < total ? show() : result(); });
    };
    const result = () => {
      const p = Math.round(score / total * 100);
      const best = Math.max(p, store.get('best:' + D.slug, 0)); store.set('best:' + D.slug, best);
      const [title, msg, c] = p >= 80 ? ['Тамаша!', 'Тақырыпты жақсы меңгергенсіз.', 'var(--ok)'] : p >= 50 ? ['Жаман емес!', 'Қателеріңізді қарап шығып, қайта тапсырып көріңіз.', 'var(--secondary)'] : ['Қайта тапсырып көр', 'Материалды қайталап, тағы бір рет байқап көріңіз.', 'var(--bad)'];
      const wrong = answers.map((a, n) => ({ ...a, n })).filter(a => !a.ok);
      go(`<div class="q-res"><div class="ring" style="--p:${p};--c:${c}"><div><span>${p}%<small>${score} / ${total}</small></span></div></div>
        <h2 tabindex="-1" data-focus>${title}</h2><p>${msg} Үздік нәтижеңіз: ${best}%.</p>
        <p class="save-note" id="saveNote" aria-live="polite"></p>
        <div class="btns"><button class="btn btn-primary" id="qAgain">${icon('i-refresh')}Қайта тапсыру</button><a class="btn btn-ghost" href="/tests/">Басқа тесттер</a></div>
        ${wrong.length ? `<div class="review"><h3 style="font-size:18px;margin:8px 0 4px">Қате жауаптар (${wrong.length})</h3>${wrong.map(w => { const q = D.qs[w.n]; return `<details><summary><span class="x">${icon('i-x')}</span><span>${w.n + 1}. ${q.q}</span></summary><div class="body">Сіздің жауабыңыз: ${q.a[w.k - 1]}<br>Дұрыс жауап: <b>${q.a[q.r - 1]}</b></div></details>`; }).join('')}</div>` : ''}
      </div>`);
      $('#qAgain').addEventListener('click', () => { i = 0; score = 0; answers = []; show(); });
      document.dispatchEvent(new CustomEvent('pi:test', { detail: { slug: D.slug, score, total, p } }));
    };
    start();
  }
})();
