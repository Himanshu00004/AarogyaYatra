(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

  const burger = $('.burger');
  burger.addEventListener('click', () => burger.setAttribute('aria-expanded', $('#nav').classList.toggle('open')));
  $$('form[data-confirm]').forEach(f => f.addEventListener('submit', e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));

  // Home: cost comparison bars
  const proc = $('#cmp-proc');
  if (proc) {
    const draw = () => {
      const o = proc.selectedOptions[0], [us, sg, th, tr] = JSON.parse(o.dataset.costs);
      const rows = [['India', +o.dataset.in], ['Thailand', th], ['Turkey', tr], ['Singapore', sg], ['USA', us]];
      const max = Math.max(...rows.map(r => r[1]));
      $('#bars').innerHTML = rows.map(([n, v]) => `<div class="row ${n === 'India' ? 'in' : ''}"><span>${n}</span><div><i data-w="${100 * v / max}"></i></div><b>$${v.toLocaleString('en-US')}</b></div>`).join('');
      requestAnimationFrame(() => $$('#bars i').forEach(i => i.style.width = i.dataset.w + '%'));
    };
    proc.addEventListener('change', draw); draw();
  }

  // Hospital cards: pick up to four to compare
  const boxes = $$('.cmp');
  if (boxes.length) {
    const bar = Object.assign(document.createElement('a'), { id: 'cmp-bar', className: 'btn accent', hidden: true });
    document.body.append(bar);
    boxes.forEach(b => b.addEventListener('change', () => {
      let ids = [...new Set(boxes.filter(x => x.checked).map(x => x.value))];
      if (ids.length > 4) { b.checked = false; ids = ids.filter(i => i !== b.value); alert('You can compare up to four hospitals.'); }
      bar.hidden = ids.length < 2;
      bar.href = '/compare?' + ids.map(i => 'h=' + i).join('&');
      bar.textContent = `Compare ${ids.length} hospitals`;
    }));
  }

  // Package builder
  const form = $('#builder');
  if (!form) return;
  const el = form.elements;
  let timer, seq = 0;

  // Only offer hospitals that match the city and department, and doctors at that hospital.
  const filter = () => {
    const dept = el.treatment.selectedOptions[0]?.dataset.dept, city = el.city.value;
    const apply = (select, ok) => {
      [...select.options].slice(1).forEach(o => { o.hidden = o.disabled = !ok(o); });
      if (select.selectedOptions[0]?.disabled) select.value = '';
    };
    apply(el.hospital, o => (!city || o.dataset.city === city) && (!dept || o.dataset.depts.split('|').includes(dept)));
    apply(el.doctor, o => o.dataset.hospital === el.hospital.value && (!dept || o.dataset.dept === dept));
    $$('[data-sights]').forEach(s => s.hidden = s.dataset.sights !== city);
    const ids = el.treatment.value ? '?treatment=' + el.treatment.value : '';
    $('#cmp-link').href = '/compare' + ids;
  };

  const params = () => {
    const p = new URLSearchParams(new FormData(form));
    p.delete('csrf'); p.delete('notes');
    return p;
  };

  const refresh = () => {
    clearTimeout(timer);
    timer = setTimeout(async () => {
      const mine = ++seq, p = params();
      try {
        const res = await fetch('/api/estimate?' + p);
        if (!res.ok) throw new Error(res.status);
        const html = await res.text();
        if (mine === seq) $('#summary').innerHTML = html;
      } catch { if (mine === seq) $('#summary').innerHTML = '<p class="flash error">Could not update the estimate. Check your connection and change any option to retry.</p>'; }
      // Keep choices in the address bar, so signing in or reloading does not lose them.
      const keep = new URLSearchParams(p);
      if (el.notes.value) keep.set('notes', el.notes.value.slice(0, 500));
      history.replaceState(null, '', '/plan-trip?' + keep);
    }, 180);
  };

  el.treatment.addEventListener('change', () => { el.stay_days.value = el.treatment.selectedOptions[0]?.dataset.stay || ''; });
  form.addEventListener('change', () => { filter(); refresh(); });
  // Signed-out visitors: keep the selections through sign-in instead of posting and losing them.
  form.addEventListener('submit', e => {
    if (form.dataset.signedIn) return;
    e.preventDefault();
    const p = params(); p.set('notes', el.notes.value.slice(0, 500));
    location.href = '/login?next=' + encodeURIComponent('/plan-trip?' + p);
  });
  filter(); refresh();
})();
