/* Strona autorska — iteracja 3.1: menu, kopiowanie biogramów, archiwum tekstów. */
(function () {
  // menu na wąskich ekranach
  var head = document.querySelector('.site-head'), btn = document.querySelector('.menu-btn');
  if (btn && head) {
    btn.addEventListener('click', function () {
      var open = head.classList.toggle('open');
      btn.setAttribute('aria-expanded', String(open));
      if (open) { var f = head.querySelector('.menu a'); if (f) f.focus(); }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && head.classList.contains('open')) { head.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
    });
  }

  // kopiowanie biogramów
  document.querySelectorAll('[data-copy]').forEach(function (b) {
    b.addEventListener('click', function () {
      var el = document.getElementById(b.getAttribute('data-copy'));
      if (!el || !navigator.clipboard) return;
      navigator.clipboard.writeText(el.innerText.trim()).then(function () {
        var t = b.textContent; b.textContent = b.getAttribute('data-done') || 'OK';
        setTimeout(function () { b.textContent = t; }, 1600);
      }, function () {});
    });
  });

  // archiwum tekstów
  var A = document.getElementById('archive');
  if (!A || !window.ARTICLES) return;
  var L = A.getAttribute('data-lang');
  var T = {
    pl: { undated: 'Bez daty', shown: 'Pokazano {n} z {m}', none: 'Brak tekstów spełniających te kryteria.', co: 'współautorstwo: ', iv: 'rozmówca: ', ivs: 'rozmówcy: ', guest: 'gość: ', podcast: 'Podcast' },
    en: { undated: 'Undated', shown: 'Showing {n} of {m}', none: 'No pieces match these filters.', co: 'with ', iv: 'interviewee: ', ivs: 'interviewees: ', guest: 'guest: ', podcast: 'Podcast' }
  }[L];
  var TOP = window.TOPICS, MONTHS = window.MONTHS, DIR = window.PIECE_DIR;
  var KEYS = ['q', 'topic', 'year', 'outlet', 'kind', 'genre', 'co', 'lang'];
  var st = { limit: 30 };
  var form = A.querySelector('.filters'), list = A.querySelector('.results'), bar = A.querySelector('.count');
  var moreBtn = A.querySelector('.load-more'), clearBtn = A.querySelector('.clear'), toggle = A.querySelector('.filters-toggle');
  var fields = { q: 'f-q', year: 'f-year', outlet: 'f-outlet', kind: 'f-kind', genre: 'f-genre', co: 'f-co', lang: 'f-lang' };

  function readUrl() {
    var p = new URLSearchParams(location.search);
    KEYS.forEach(function (k) { st[k] = p.get(k) || ''; });
  }
  function writeUrl() {
    var p = new URLSearchParams();
    KEYS.forEach(function (k) { if (st[k]) p.set(k, st[k]); });
    var q = p.toString();
    history.replaceState(null, '', location.pathname + (q ? '?' + q : '') + location.hash);
  }
  function syncControls() {
    Object.keys(fields).forEach(function (k) { var el = document.getElementById(fields[k]); if (el) el.value = st[k] || ''; });
    A.querySelectorAll('.topics button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-topic') === (st.topic || ''))); });
  }
  function active() { return KEYS.filter(function (k) { return st[k]; }).length; }
  function fmt(d) { if (!d) return ''; var p = d.split('-'); return (+p[2]) + ' ' + MONTHS[+p[1] - 1]; }
  function norm(s) { return (s || '').toLowerCase().replace(/ł/g, 'l').normalize('NFD').replace(/[\u0300-\u036f]/g, ''); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function match(a) {
    if (st.topic && a.topics.indexOf(st.topic) < 0) return false;
    if (st.year && (a.date || '').slice(0, 4) !== st.year) return false;
    if (st.outlet && a.outlet !== st.outlet) return false;
    if (st.kind && a.kind !== st.kind) return false;
    if (st.co && a.co.indexOf(st.co) < 0) return false;
    if (st.genre && a.genre !== st.genre) return false;
    // język publikacji (a.lang), nie obecność tłumaczenia tytułu
    if (st.lang && a.lang !== st.lang) return false;
    if (st.q) { var q = norm(st.q); if (norm(a.title).indexOf(q) < 0 && norm(a.title_en).indexOf(q) < 0) return false; }
    return true;
  }
  function row(a) {
    var title = a.title;
    var langAttr = (a.lang && a.lang !== L) ? ' lang="' + a.lang + '"' : '';
    var trl = (L === 'en' && a.title_en) ? '<span class="title-tr">' + esc(a.title_en) + '</span>' : '';
    var o = [esc(a.outlet)]; if (a.date) o.push(fmt(a.date));
    var who = (a.co.length ? '<br>' + T.co + esc(a.co.join(', ')) : '') + ((a.iv || []).length ? '<br>' + (a.iv.length > 1 ? T.ivs : T.iv) + esc(a.iv.join(', ')) : '') + (a.guests.length ? '<br>' + T.guest + esc(a.guests.join(', ')) : '');
    var tags = (a.kind === 'podcast' ? [T.podcast] : []).concat(a.topics.map(function (t) { return TOP[t]; }));
    var inPl = L === 'en' && a.lang === 'pl' ? '<span class="lang">In Polish</span>' : '';
    return '<div class="arow"><div><a class="t" href="' + DIR + a.slug + '/"' + langAttr + '>' + esc(title) + '</a>' + trl + inPl +
      (tags.length ? '<span class="tp">' + esc(tags.join(' · ')) + '</span>' : '') + '</div><div class="o">' + o.join(' · ') + who + '</div></div>';
  }
  function render() {
    var f = window.ARTICLES.filter(match), shown = f.slice(0, st.limit), groups = {}, order = [];
    shown.forEach(function (a) { var y = (a.date || '').slice(0, 4) || '—'; if (!groups[y]) { groups[y] = []; order.push(y); } groups[y].push(a); });
    list.innerHTML = order.map(function (y) {
      return '<section class="year"><h2' + (y === '—' ? ' class="undated"' : '') + '>' + (y === '—' ? T.undated : y) + '</h2><div>' + groups[y].map(row).join('') + '</div></section>';
    }).join('') || '<p class="muted" style="margin-top:32px">' + T.none + '</p>';
    bar.textContent = T.shown.replace('{n}', shown.length).replace('{m}', f.length);
    moreBtn.hidden = f.length <= st.limit;
    var n = active(); clearBtn.hidden = n === 0;
    if (toggle) toggle.querySelector('.count-active').textContent = n ? '(' + n + ')' : '';
  }
  function set(k, v) { st[k] = v; st.limit = 30; writeUrl(); render(); }

  Object.keys(fields).forEach(function (k) {
    var el = document.getElementById(fields[k]); if (!el) return;
    el.addEventListener(k === 'q' ? 'input' : 'change', function () { set(k, el.value); });
  });
  A.querySelectorAll('.topics button').forEach(function (b) {
    b.addEventListener('click', function () { set('topic', b.getAttribute('data-topic')); syncControls(); });
  });
  clearBtn.addEventListener('click', function () { KEYS.forEach(function (k) { st[k] = ''; }); st.limit = 30; syncControls(); writeUrl(); render(); });
  moreBtn.addEventListener('click', function () { st.limit += 30; render(); });
  if (toggle) toggle.addEventListener('click', function () { var o = form.classList.toggle('open'); toggle.setAttribute('aria-expanded', String(o)); });

  readUrl(); syncControls(); render();
  if (active() > (st.q ? 1 : 0) && toggle && getComputedStyle(toggle).display !== 'none') { form.classList.add('open'); toggle.setAttribute('aria-expanded', 'true'); }
})();
