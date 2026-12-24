// WhatsApp simulator: renders SimEvents (in / read / out) like a real chat.
(() => {
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const $ = (id) => document.getElementById(id);
  const chat = $('chat'), text = $('text'), sendBtn = $('send'), statusEl = $('status');
  const S = { key: null, name: null, after: 0, timer: null, typingUntil: 0, typingEl: null, userMsgs: new Map(), pending: [], lastRead: -1, order: 0 };
  const RANK = { sent: 0, delivered: 1, read: 2 };
  const ICONS = document.body.dataset.icons;  // Flaticon UIcons sprite
  const ic = (name) => `<svg class="i" aria-hidden="true" focusable="false"><use href="${ICONS}#${name}"></use></svg>`;

  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  function fmt(s) {
    let h = esc(s);
    h = h.replace(/```([\s\S]+?)```/g, '<code>$1</code>')
      .replace(/(^|[\s(])\*([^*\n]+)\*(?=[\s).,!?:;]|$)/g, '$1<b>$2</b>')
      .replace(/(^|[\s(])_([^_\n]+)_(?=[\s).,!?:;]|$)/g, '$1<i>$2</i>')
      .replace(/(^|[\s(])~([^~\n]+)~(?=[\s).,!?:;]|$)/g, '$1<s>$2</s>')
      .replace(/(https?:\/\/[^\s<]+)/g, '<a href="$1" target="_blank" rel="noopener">$1</a>');
    return h.replace(/\n/g, '<br>');
  }
  const hhmm = (iso) => new Date(iso || Date.now()).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const scroll = () => { chat.scrollTop = chat.scrollHeight; };

  function reset() {
    chat.innerHTML = '<div class="wa-day">Leo</div>';
    S.after = 0; S.userMsgs.clear(); S.pending = []; S.lastRead = -1; S.order = 0; S.typingUntil = 0; hideTyping();
  }

  // ------------------------------------------------------------ typing
  function showTyping(seconds) {
    S.typingUntil = Date.now() + seconds * 1000;
    statusEl.textContent = 'inaandika…';
    if (!S.typingEl) {
      S.typingEl = document.createElement('div');
      S.typingEl.className = 'typing';
      S.typingEl.innerHTML = '<i></i><i></i><i></i>';
    }
    chat.appendChild(S.typingEl);
    scroll();
  }
  function hideTyping() {
    S.typingUntil = 0;
    statusEl.textContent = 'Akaunti ya biashara';
    if (S.typingEl && S.typingEl.parentNode) S.typingEl.remove();
  }
  setInterval(() => { if (S.typingUntil && Date.now() > S.typingUntil) hideTyping(); }, 500);

  // ------------------------------------------------------------ bubbles
  function ticks(state) {
    if (state === 'sent') return `<span class="ticks" title="Imetumwa">${ic('check')}</span>`;
    return `<span class="ticks ${state === 'read' ? 'read' : ''}" title="${state === 'read' ? 'Imesomwa' : 'Imefika'}">${ic('ticks')}</span>`;
  }
  function userBubble(wamid, label, iso, state) {
    const el = document.createElement('div');
    el.className = 'msg out';
    el.innerHTML = `${fmt(label)}<span class="t">${hhmm(iso)} ${ticks(state)}</span>`;
    chat.insertBefore(el, S.typingEl && S.typingEl.parentNode ? S.typingEl : null);
    const rec = { el, state, order: S.order++, label };
    if (wamid) S.userMsgs.set(wamid, rec);
    scroll();
    return rec;
  }
  function setTick(rec, state) {
    if (RANK[state] <= RANK[rec.state]) return;  // ticks only move forward: sent -> delivered -> read (blue)
    rec.state = state;
    const t = rec.el.querySelector('.ticks');
    if (t) t.outerHTML = ticks(state);
  }
  function markRead(wamid) {
    const target = S.userMsgs.get(wamid);
    const upTo = target ? target.order : S.order;
    for (const rec of S.userMsgs.values()) if (rec.order <= upTo && rec.state !== 'read') setTick(rec, 'read');
  }

  function botBubble(ev) {
    hideTyping();
    const m = ev.data.message || {};
    const el = document.createElement('div');
    el.className = 'msg in';
    let html = '';
    const q = ev.data.reply_to && S.userMsgs.get(ev.data.reply_to);
    if (q) html += `<div class="quote"><b>Wewe</b>${fmt(q.label).slice(0, 160)}</div>`;
    if (m.type === 'image') {
      html += `<img src="${esc(m.url)}" alt="">` + (m.caption ? fmt(m.caption) : '');
    } else {
      if (m.header) html += `<div class="head">${fmt(m.header)}</div>`;
      html += fmt(m.body || '');
      if (m.footer) html += `<div class="foot">${fmt(m.footer)}</div>`;
    }
    html += `<span class="t">${hhmm(ev.at)}</span>`;
    el.innerHTML = html;
    chat.appendChild(el);

    if (m.type === 'buttons' || m.type === 'list' || m.type === 'template') {
      const box = document.createElement('div');
      box.className = 'btns';
      if (m.type === 'buttons') {
        for (const b of m.buttons) box.appendChild(button(b.title, () => send({ reply_id: b.id, reply_title: b.title, reply_kind: 'button_reply' })));
      } else if (m.type === 'list') {
        box.appendChild(button(m.button, () => openSheet(m), 'menu'));
      } else {
        box.appendChild(button('Piga kura', () => send({ reply_id: 'poll:open', reply_title: 'Piga kura', reply_kind: 'template_button' }), 'vote'));
      }
      chat.appendChild(box);
    }
    scroll();
  }
  function button(label, onClick, iconName) {
    const b = document.createElement('button');
    b.type = 'button';
    b.innerHTML = (iconName ? ic(iconName) : '') + esc(label);
    b.onclick = onClick;
    return b;
  }

  // -------------------------------------------------------------- lists
  function openSheet(m) {
    $('sheet-title').textContent = m.button;
    const rows = $('sheet-rows');
    rows.innerHTML = '';
    for (const sec of m.sections) {
      if (sec.title) { const h = document.createElement('div'); h.className = 'wa-sec'; h.textContent = sec.title; rows.appendChild(h); }
      for (const r of sec.rows) {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'wa-row';
        b.innerHTML = `${esc(r.title)}${r.description ? `<small>${esc(r.description)}</small>` : ''}`;
        b.onclick = () => { $('sheet').hidden = true; send({ reply_id: r.id, reply_title: r.title, reply_kind: 'list_reply' }); };
        rows.appendChild(b);
      }
    }
    $('sheet').hidden = false;
  }
  $('sheet-close').onclick = () => { $('sheet').hidden = true; };

  // ------------------------------------------------------------- events
  function handle(ev) {
    if (ev.kind === 'in') {
      const label = ev.data.text || ev.data.reply_title || '';
      let rec = S.userMsgs.get(ev.data.wamid);
      if (!rec) {
        // The poll can see our message before the send request returns: adopt the waiting bubble, don't draw a twin.
        const i = S.pending.findIndex((p) => p.label === label);
        if (i >= 0) { rec = S.pending.splice(i, 1)[0]; S.userMsgs.set(ev.data.wamid, rec); }
      }
      if (rec) setTick(rec, 'delivered');
      else userBubble(ev.data.wamid, label, ev.at, 'delivered');
    } else if (ev.kind === 'read') {
      markRead(ev.data.wamid);
      if (ev.data.typing) showTyping(ev.data.typing_seconds || 25);
    } else if (ev.kind === 'out') {
      botBubble(ev);
    }
  }
  async function pollEvents() {
    if (!S.key) return;
    try {
      const r = await fetch(`/admin/simulator/api/events?user_key=${encodeURIComponent(S.key)}&after=${S.after}`);
      if (r.ok) {
        const { events } = await r.json();
        for (const ev of events) { S.after = Math.max(S.after, ev.id); handle(ev); }
      }
    } catch (e) { /* offline for a moment */ }
  }

  async function send(payload) {
    if (!S.key) return;
    const label = payload.text || payload.reply_title;
    const rec = userBubble(null, label, null, 'sent');
    S.pending.push(rec);
    const r = await fetch('/admin/simulator/api/send', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf },
      body: JSON.stringify({ user_key: S.key, name: S.name, ...payload }),
    });
    const i = S.pending.indexOf(rec);
    if (i >= 0) S.pending.splice(i, 1);
    if (r.ok) {
      const { wamid } = await r.json();
      if (!S.userMsgs.has(wamid)) S.userMsgs.set(wamid, rec);
      setTick(rec, 'delivered');
    } else {
      rec.el.style.opacity = .5;
    }
  }

  function select(key, name) {
    S.key = key; S.name = name;
    document.querySelectorAll('.sim-user').forEach((b) => b.classList.toggle('on', b.dataset.key === key));
    text.disabled = sendBtn.disabled = false;
    reset();
    pollEvents();
    clearInterval(S.timer);
    S.timer = setInterval(pollEvents, 450);
    text.focus();
  }

  document.querySelectorAll('.sim-user').forEach((b) => (b.onclick = () => select(b.dataset.key, b.dataset.name)));
  $('new-user').onsubmit = (e) => {
    e.preventDefault();
    const name = $('new-name').value.trim() || 'Mgeni';
    select($('new-kind').value, name);
  };
  $('composer').onsubmit = (e) => {
    e.preventDefault();
    const value = text.value.trim();
    if (!value) return;
    text.value = '';
    send({ text: value });
  };
  document.querySelectorAll('[data-say]').forEach((b) => (b.onclick = () => {
    if (!S.key) { $('new-name').focus(); return; }
    send({ text: b.dataset.say });
  }));
  $('reset').onclick = async () => {
    if (!S.key || !confirm('Futa mazungumzo na taarifa za mtumiaji huyu wa majaribio?')) return;
    await fetch('/admin/simulator/api/reset', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf }, body: JSON.stringify({ user_key: S.key }),
    });
    reset();
  };
})();
