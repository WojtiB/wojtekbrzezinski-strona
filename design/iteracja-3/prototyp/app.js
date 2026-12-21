/* Prototyp — iteracja 3. Paleta, menu, filtry archiwum, kopiowanie biogramu. */
(function () {
  var root = document.documentElement;

  // paleta: pasek prototypu
  function setPalette(p) {
    root.setAttribute('data-palette', p);
    try { localStorage.setItem('wb-palette', p); } catch (e) {}
    document.querySelectorAll('[data-set-palette]').forEach(function (b) {
      b.setAttribute('aria-pressed', String(b.getAttribute('data-set-palette') === p));
    });
  }
  document.querySelectorAll('[data-set-palette]').forEach(function (b) {
    b.addEventListener('click', function () { setPalette(b.getAttribute('data-set-palette')); });
  });
  setPalette(root.getAttribute('data-palette') || 'b');

  // menu na wąskich ekranach
  var head = document.querySelector('.site-head');
  var btn = document.querySelector('.menu-btn');
  if (btn && head) {
    btn.addEventListener('click', function () {
      var open = head.classList.toggle('open');
      btn.setAttribute('aria-expanded', String(open));
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && head.classList.contains('open')) { head.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
    });
  }

  // kopiowanie biogramu
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var el = document.getElementById(b.getAttribute('data-copy'));
      if (!el) return;
      var done = function () { var t = b.textContent; b.textContent = b.getAttribute('data-done') || 'OK'; setTimeout(function () { b.textContent = t; }, 1600); };
      if (navigator.clipboard) navigator.clipboard.writeText(el.innerText.trim()).then(done, function () {}); 
    });
  });

  // formularz kontaktowy w prototypie nic nie wysyła
  document.querySelectorAll('form[data-demo]').forEach(function (f) {
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var m = f.querySelector('[role="status"]');
      if (m) m.textContent = f.getAttribute('data-demo');
    });
  });

  // archiwum
  var A = document.getElementById('archive');
  if (!A || !window.ARTICLES) return;
  var L = A.getAttribute('data-lang');
  var T = {
    pl: { undated: 'Bez daty — daty uzupełni pierwszy import', shown: 'Pokazano {n} z {m}', none: 'Brak tekstów dla wybranych filtrów.', with: 'z ', more: 'Pokaż starsze', cycle: 'Cykl' },
    en: { undated: 'Undated — dates arrive with the first import', shown: 'Showing {n} of {m}', none: 'No pieces match these filters.', with: 'with ', more: 'Show older', cycle: 'Series' }
  }[L];
  var TOP = window.TOPICS, MONTHS = window.MONTHS;
  var st = { topic: '', year: '', outlet: '', kind: '', lang: '', co: false, q: '', limit: 30 };
  var list = A.querySelector('.results'), bar = A.querySelector('.count'), moreBtn = A.querySelector('.load-more');

  function fmt(d) {
    if (!d) return '';
    var p = d.split('-');
    return (p[2] ? (+p[2]) + ' ' : '') + (p[1] ? MONTHS[+p[1] - 1] : '');
  }
  function norm(s) { return (s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ł/g, 'l'); }
  function match(a) {
    if (st.topic && a.topics.indexOf(st.topic) < 0) return false;
    if (st.year && (a.date || '').slice(0, 4) !== st.year) return false;
    if (st.outlet && a.outlet !== st.outlet) return false;
    if (st.kind && a.kind !== st.kind) return false;
    if (st.lang === 'en' && !a.title_en) return false;
    if (st.co && a.co.length === 0) return false;
    if (st.q) { var q = norm(st.q); if (norm(a.title).indexOf(q) < 0 && norm(a.title_en).indexOf(q) < 0) return false; }
    return true;
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function row(a) {
    var title = (L === 'en' && a.title_en) ? a.title_en : a.title;
    var tag = L === 'en' ? (a.title_en ? '<span class="lang">PL</span>' : '<span class="lang">PL only</span>') : '';
    var href = a.page || a.url;
    var ext = a.page ? '' : ' rel="noopener"';
    var o = [esc(a.outlet)];
    var d = fmt(a.date); if (d) o.push(d);
    var co = a.co.length ? '<br>' + (L === 'pl' ? 'z Agatą Kaźmierską' : 'with Agata Kaźmierska') : '';
    var kind = a.kind === 'podcast' ? (L === 'en' ? 'Podcast · ' : 'Podcast · ') : '';
    var tp = a.topics.map(function (t) { return TOP[t]; }).join(' · ');
    return '<div class="arow"><div><a class="t" href="' + esc(href) + '"' + ext + (L === 'en' && !a.title_en ? ' lang="pl"' : '') + '>' + esc(title) + '</a>' + tag +
      (tp ? '<span class="tp">' + kind + esc(tp) + '</span>' : (kind ? '<span class="tp">Podcast</span>' : '')) + '</div><div class="o">' + o.join(' · ') + co + '</div></div>';
  }
  function render() {
    var f = window.ARTICLES.filter(match);
    var shown = f.slice(0, st.limit);
    var groups = {}, order = [];
    shown.forEach(function (a) { var y = (a.date || '').slice(0, 4) || '—'; if (!groups[y]) { groups[y] = []; order.push(y); } groups[y].push(a); });
    order.sort(function (a, b) { if (a === '—') return -1; if (b === '—') return 1; return b.localeCompare(a); });
    var html = order.map(function (y) {
      return '<section class="year"><h2>' + (y === '—' ? '<span class="h3" style="color:var(--muted);font-size:20px;display:block;line-height:1.3">' + T.undated + '</span>' : y) + '</h2><div>' + groups[y].map(row).join('') + '</div></section>';
    }).join('');
    list.innerHTML = html || '<p class="muted" style="margin-top:32px">' + T.none + '</p>';
    bar.textContent = T.shown.replace('{n}', shown.length).replace('{m}', f.length);
    moreBtn.hidden = f.length <= st.limit;
  }
  A.querySelectorAll('.topics button').forEach(function (b) {
    b.addEventListener('click', function () {
      st.topic = b.getAttribute('data-topic'); st.limit = 30;
      A.querySelectorAll('.topics button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      render();
    });
  });
  [['year', 'f-year'], ['outlet', 'f-outlet'], ['kind', 'f-kind'], ['lang', 'f-lang']].forEach(function (p) {
    var el = document.getElementById(p[1]); if (el) el.addEventListener('change', function () { st[p[0]] = el.value; st.limit = 30; render(); });
  });
  var co = document.getElementById('f-co'); if (co) co.addEventListener('change', function () { st.co = co.checked; render(); });
  var q = document.getElementById('f-q'); if (q) q.addEventListener('input', function () { st.q = q.value; st.limit = 30; render(); });
  moreBtn.addEventListener('click', function () { st.limit += 30; render(); });
  render();
})();
