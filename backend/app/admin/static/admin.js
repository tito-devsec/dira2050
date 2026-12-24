// Sauti 2050 admin: small progressive enhancements. Every page works without this file.
(() => {
  const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

  // ------------------------------------------------ search: Ctrl/Cmd+K or "/"
  const search = document.getElementById('q');
  document.addEventListener('keydown', (e) => {
    const el = document.activeElement;
    const typing = el && (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable);
    if (search && ((e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey)) || (e.key === '/' && !typing))) {
      e.preventDefault();
      search.focus();
      search.select();
    }
    if (e.key === 'Escape') {
      $$('details.pop[open]').forEach((d) => { d.removeAttribute('open'); d.querySelector('summary')?.focus(); });
      hideTip();
    }
  });

  // ------------------------------------------------ popovers (bell, account)
  document.addEventListener('click', (e) => {
    $$('details.pop[open]').forEach((d) => { if (!d.contains(e.target)) d.removeAttribute('open'); });
  });
  $$('details.pop').forEach((d) => d.addEventListener('toggle', () => {
    if (d.open) $$('details.pop[open]').forEach((o) => { if (o !== d) o.removeAttribute('open'); });
  }));

  // ------------------------------------------------ confirm before risky submits
  $$('form[data-confirm]').forEach((f) => f.addEventListener('submit', (e) => {
    if (!window.confirm(f.dataset.confirm)) e.preventDefault();
  }));

  // ------------------------------------------------ show / hide password
  $$('[data-toggle-password]').forEach((btn) => {
    const input = document.getElementById(btn.dataset.togglePassword);
    btn.addEventListener('click', () => {
      const show = input.type === 'password';
      input.type = show ? 'text' : 'password';
      btn.setAttribute('aria-pressed', String(show));
      btn.setAttribute('aria-label', show ? 'Ficha nenosiri' : 'Onyesha nenosiri');
      btn.querySelector('use')?.setAttribute('href', `${document.body.dataset.icons}#${show ? 'eye-off' : 'eye'}`);
      input.focus();
    });
  });

  // ------------------------------------------------ chart tooltips (hover + keyboard focus)
  // data-tip = JSON rows [name, value, colourKey]; names are set with textContent, never as HTML.
  const tip = document.createElement('div');
  tip.className = 'tip';
  tip.hidden = true;
  tip.setAttribute('role', 'tooltip');
  document.body.appendChild(tip);

  function fill(el) {
    let rows = [];
    try { rows = JSON.parse(el.dataset.tip || '[]'); } catch { rows = []; }
    tip.replaceChildren();
    if (el.dataset.tipTitle) {
      const t = document.createElement('div');
      t.className = 'tip-title';
      t.textContent = el.dataset.tipTitle;
      tip.appendChild(t);
    }
    for (const [name, value, key] of rows) {
      const row = document.createElement('div');
      row.className = 'tip-row';
      const k = document.createElement('i');
      k.className = `tip-key k-${key}`;
      const v = document.createElement('b');
      v.textContent = Number(value).toLocaleString('en-US');
      const n = document.createElement('span');
      n.textContent = name;
      row.append(k, v, n);
      tip.appendChild(row);
    }
    tip.hidden = false;
  }
  function place(x, y) {
    const w = tip.offsetWidth, h = tip.offsetHeight;
    const left = Math.min(Math.max(8, x - w / 2), window.innerWidth - w - 8);
    const top = y - h - 14 < 8 ? y + 18 : y - h - 14;
    tip.style.left = `${left}px`;
    tip.style.top = `${top}px`;
  }
  function hideTip() { tip.hidden = true; }

  $$('[data-tip]').forEach((el) => {
    el.addEventListener('pointerenter', (e) => { fill(el); place(e.clientX, e.clientY); });
    el.addEventListener('pointermove', (e) => place(e.clientX, e.clientY));
    el.addEventListener('pointerleave', hideTip);
    el.addEventListener('focus', () => {
      fill(el);
      const r = (el.querySelector('.bar') || el).getBoundingClientRect();
      place(r.left + r.width / 2, r.top);
    });
    el.addEventListener('blur', hideTip);
  });
  window.addEventListener('scroll', hideTip, { passive: true });
})();
