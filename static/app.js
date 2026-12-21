// Menu mobilne, filtrowanie listy tekstów, kopiowanie notki biograficznej.
{
  const menu = document.querySelector('.menu-btn');
  const nav = document.getElementById('nav');
  if (menu && nav) {
    menu.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      menu.setAttribute('aria-expanded', String(open));
    });
  }

  for (const b of document.querySelectorAll('[data-copy]')) {
    b.addEventListener('click', async () => {
      const el = document.querySelector(b.dataset.copy);
      try { await navigator.clipboard.writeText(el.textContent.trim()); b.textContent = b.dataset.done; }
      catch (e) { const r = document.createRange(); r.selectNodeContents(el); getSelection().removeAllRanges(); getSelection().addRange(r); }
    });
  }

  const list = document.getElementById('list');
  if (list) {
    const items = [...list.querySelectorAll('.item')];
    const q = document.getElementById('q');
    const outlet = document.getElementById('outlet');
    const year = document.getElementById('year');
    const agata = document.getElementById('agata');
    const chips = [...document.querySelectorAll('.chip')];
    const count = document.getElementById('count');
    const empty = document.getElementById('empty');
    let topic = '';

    const norm = s => s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/ł/g, 'l');
    const text = items.map(li => norm(li.textContent));

    // separatory lat
    let last = null;
    for (const li of items) {
      const y = li.dataset.year || list.dataset.nodate;
      if (y !== last) {
        const sep = document.createElement('li');
        sep.className = 'year-sep'; sep.textContent = y; sep.dataset.sep = y;
        li.before(sep); last = y;
      }
    }
    const seps = [...list.querySelectorAll('.year-sep')];

    const save = () => { try { sessionStorage.setItem('wb-filters', JSON.stringify({ q: q.value, o: outlet.value, y: year.value, a: agata.checked, t: topic })); } catch (e) {} };

    const apply = () => {
      const words = norm(q.value).split(/\s+/).filter(Boolean);
      let n = 0;
      items.forEach((li, i) => {
        const ok = (!topic || li.dataset.topics.split(' ').includes(topic))
          && (!outlet.value || li.dataset.outlet === outlet.value)
          && (!year.value || li.dataset.year === year.value)
          && (!agata.checked || li.dataset.agata === '1')
          && words.every(w => text[i].includes(w));
        li.hidden = !ok; if (ok) n++;
      });
      for (const s of seps) s.hidden = !items.some(li => !li.hidden && (li.dataset.year || list.dataset.nodate) === s.dataset.sep);
      count.textContent = `${list.dataset.shown} ${n} ${list.dataset.of} ${items.length}`;
      empty.hidden = n > 0;
      save();
    };

    const setTopic = t => { topic = t; chips.forEach(c => c.setAttribute('aria-pressed', String(c.dataset.topic === t))); };
    chips.forEach(c => c.addEventListener('click', () => { setTopic(c.dataset.topic); apply(); }));
    [q, outlet, year, agata].forEach(el => el.addEventListener('input', apply));
    document.getElementById('reset').addEventListener('click', () => {
      q.value = ''; outlet.value = ''; year.value = ''; agata.checked = false; setTopic(''); apply();
    });

    // temat z adresu: /teksty/#ai
    const hash = location.hash.slice(1);
    try {
      const s = JSON.parse(sessionStorage.getItem('wb-filters') || 'null');
      if (s) { q.value = s.q || ''; outlet.value = s.o || ''; year.value = s.y || ''; agata.checked = !!s.a; setTopic(s.t || ''); }
    } catch (e) {}
    if (hash && chips.some(c => c.dataset.topic === hash)) setTopic(hash);
    apply();
  }
}
