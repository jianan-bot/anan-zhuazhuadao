/* 家长小屋：现实小任务 → 萌可印章 → 心愿兑换
 * 孩子做到一件现实里的小事，爸爸妈妈在小屋里点「确认」，就能得到印章；
 * 印章可以兑换一个个真实世界的小心愿。数据仍保存在 zzd_fishing_art_v1 里。 */
(function () {
  const $ = (id) => document.getElementById(id);
  const SAVE = 'zzd_fishing_art_v1';
  const POOL = [
    { id: 'teeth', emoji: '🪥', name: '早晚认真刷牙', cost: 1 },
    { id: 'tidy', emoji: '🧸', name: '玩完自己收拾玩具', cost: 1 },
    { id: 'book', emoji: '📖', name: '和爸爸妈妈读 10 分钟绘本', cost: 1 },
    { id: 'water', emoji: '💧', name: '今天喝够 6 杯水', cost: 1 },
    { id: 'outdoor', emoji: '🌳', name: '到外面跑跑跳跳 20 分钟', cost: 1 },
    { id: 'bed', emoji: '🛏️', name: '自己穿衣服、叠小被子', cost: 1 },
    { id: 'veg', emoji: '🥦', name: '好好吃饭，不挑食', cost: 1 },
    { id: 'wash', emoji: '🧼', name: '饭前便后自己洗手', cost: 1 },
    { id: 'draw', emoji: '✏️', name: '写一页数字或描红', cost: 1 }
  ];
  const WISHES = [
    { id: 'snack', emoji: '🍪', name: '挑一个小零食', cost: 1 },
    { id: 'icecream', emoji: '🍦', name: '一个冰淇淋', cost: 2 },
    { id: 'cartoon', emoji: '📺', name: '看 15 分钟动画片', cost: 2 },
    { id: 'craft', emoji: '🎨', name: '和爸爸妈妈做手工', cost: 3 },
    { id: 'sleep', emoji: '🌙', name: '今晚晚睡 15 分钟', cost: 3 },
    { id: 'park', emoji: '🎠', name: '去公园玩一会儿', cost: 4 },
    { id: 'book', emoji: '📚', name: '挑一本新绘本', cost: 5 }
  ];
  let tab = 'tasks';
  let holdTimer = null, holdEl = null, holdStart = 0;

  function todayStr() {
    const d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function dayIndex() {
    const d = new Date();
    return Math.floor(d.getTime() / 86400000);
  }
  function state() {
    const s = window.__pawState;
    if (!s) return null;
    if (!s.parent || typeof s.parent !== 'object') s.parent = { stamps: 0 };
    const p = s.parent;
    if (!Number.isSafeInteger(p.stamps) || p.stamps < 0) p.stamps = 0;
    if (!Array.isArray(p.wishesDone)) p.wishesDone = [];
    if (!Array.isArray(p.history)) p.history = [];
    if (!Array.isArray(p.custom)) p.custom = [];
    if (p.day !== todayStr()) {
      p.day = todayStr();
      p.tasks = {};
      p.custom = (p.custom || []).filter((c) => c && c.name);
    }
    if (!p.tasks || typeof p.tasks !== 'object') p.tasks = {};
    return p;
  }
  function persist() { window.__pawPersist?.(); }
  function refreshStampHud() {
    const p = state(); if (!p) return;
    const el = $('parentStamps'); if (el) el.textContent = p.stamps;
    window.__pawRefreshHud?.();
  }
  function todayTasks() {
    const p = state(); if (!p) return [];
    const n = POOL.length, start = ((dayIndex() * 3) % n + n) % n;
    const picks = [POOL[start], POOL[(start + 3) % n], POOL[(start + 6) % n]];
    const list = picks.map((t) => Object.assign({ custom: false }, t));
    (p.custom || []).forEach((c, i) => list.push({ id: 'custom-' + i, emoji: '🌟', name: c.name, cost: 1, custom: true }));
    return list;
  }
  function taskStatus(p, id) {
    const st = p.tasks[id];
    return st === 'pending' || st === 'done' ? st : 'todo';
  }
  function toast(msg, color) { window.__pawToast?.(msg, color); }

  /* ---------- 渲染 ---------- */
  function renderTabs() {
    document.querySelectorAll('#parentScreen .pt-tab').forEach((b) => {
      const on = b.dataset.ptTab === tab;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }
  function render() {
    const p = state(); if (!p) return;
    renderTabs();
    refreshStampHud();
    const body = $('ptBody');
    if (!body) return;
    body.innerHTML = '';
    if (tab === 'tasks') renderTasks(body, p);
    else if (tab === 'wishes') renderWishes(body, p);
    else renderGrownup(body, p);
  }

  function renderTasks(body, p) {
    const lead = document.createElement('div');
    lead.className = 'pt-lead';
    lead.innerHTML = `<img src="assets/parent/parent-npc.png" alt="爸爸妈妈"><p>做到一件<b>真真正正的小事</b>，就点一下告诉爸爸妈妈。<br>他们点「确认」后，你就能得到一枚 <b>🎟️ 萌可印章</b>！</p>`;
    body.appendChild(lead);
    const list = document.createElement('div');
    list.className = 'pt-list';
    todayTasks().forEach((t) => {
      const status = taskStatus(p, t.id);
      const row = document.createElement('div');
      row.className = 'pt-task' + (status === 'done' ? ' done' : '');
      row.dataset.task = t.id;
      const info = document.createElement('div');
      info.className = 't-info';
      info.innerHTML = `<div class="t-name">${t.emoji} ${escapeHtml(t.name)}</div><div class="t-reward">做到可得 🎟️ ×${t.cost}</div>`;
      row.appendChild(info);
      const btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'pt-btn';
      if (status === 'todo') { btn.textContent = '我做到啦'; btn.addEventListener('click', () => markPending(t.id)); }
      else if (status === 'pending') { btn.textContent = '等爸爸妈妈确认 ⏳'; btn.classList.add('soft'); btn.disabled = true; }
      else { btn.textContent = '已确认 ✓'; btn.classList.add('green'); btn.disabled = true; }
      row.appendChild(btn);
      list.appendChild(row);
    });
    body.appendChild(list);
    const note = document.createElement('div');
    note.className = 'pt-empty';
    note.textContent = '今天的印章还能兑换小心愿，去「🎁 心愿兑换」看看吧。';
    body.appendChild(note);
  }
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function markPending(id) {
    const p = state(); if (!p) return;
    if (taskStatus(p, id) !== 'todo') return;
    p.tasks[id] = 'pending';
    persist(); window.__pawSound?.good?.();
    toast('告诉爸爸妈妈啦！等他们确认 ✨', '#ffe06b');
    render();
  }
  function confirmTask(id) {
    const p = state(); if (!p) return;
    if (taskStatus(p, id) !== 'pending') return;
    const t = todayTasks().find((x) => x.id === id);
    p.tasks[id] = 'done';
    p.stamps += (t && t.cost) || 1;
    p.history.push({ d: todayStr(), kind: 'task', name: t ? t.name : '小任务' });
    if (p.history.length > 60) p.history = p.history.slice(-60);
    persist(); window.__pawSound?.coin?.();
    window.__pawSound?.confetti?.(10);
    toast(`🎟️ 印章 +${(t && t.cost) || 1}！你真棒！`, '#ffe06b');
    render();
  }
  function unpend(id) {
    const p = state(); if (!p) return;
    if (taskStatus(p, id) !== 'pending') return;
    p.tasks[id] = 'todo';
    persist();
    render();
  }

  function renderWishes(body, p) {
    const lead = document.createElement('div');
    lead.className = 'pt-lead';
    lead.innerHTML = `<img src="assets/parent/parent-npc.png" alt="爸爸妈妈"><p>你现在有 <b>🎟️ ${p.stamps} 枚印章</b>。<br>攒够了就换一个<b>真实的小心愿</b>，换好以后记得找爸爸妈妈一起实现哦！</p>`;
    body.appendChild(lead);
    const grid = document.createElement('div');
    grid.className = 'pt-wish-grid';
    WISHES.forEach((w) => {
      const doneToday = p.wishesDone.includes(w.id + '@' + todayStr());
      const card = document.createElement('div');
      card.className = 'pt-wish' + (doneToday ? ' owned' : '');
      card.dataset.wish = w.id;
      const can = p.stamps >= w.cost && !doneToday;
      card.innerHTML = `<div class="w-emoji">${w.emoji}</div><div class="w-name">${escapeHtml(w.name)}</div><div class="w-cost">🎟️ ×${w.cost}</div>`;
      const btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'pt-btn' + (can ? '' : ' soft');
      btn.textContent = doneToday ? '今天已兑换 ✓' : (p.stamps >= w.cost ? '兑换' : '印章还差 ' + (w.cost - p.stamps));
      btn.disabled = !can;
      btn.addEventListener('click', () => redeemWish(w.id));
      card.appendChild(btn);
      grid.appendChild(card);
    });
    body.appendChild(grid);
    const note = document.createElement('div');
    note.className = 'pt-empty';
    note.textContent = '每天每种心愿可以换一次。印章不够？去萌可乐园答对题目，会送你魔法星和成长星，每一轮还会带一枚印章回来哦。';
    body.appendChild(note);
  }
  function redeemWish(id) {
    const p = state(); if (!p) return;
    const w = WISHES.find((x) => x.id === id); if (!w) return;
    const key = w.id + '@' + todayStr();
    if (p.wishesDone.includes(key) || p.stamps < w.cost) return;
    p.stamps -= w.cost;
    p.wishesDone.push(key);
    if (p.wishesDone.length > 40) p.wishesDone = p.wishesDone.slice(-40);
    p.history.push({ d: todayStr(), kind: 'wish', name: w.name });
    if (p.history.length > 60) p.history = p.history.slice(-60);
    persist(); window.__pawSound?.coin?.(); window.__pawSound?.confetti?.(14);
    toast(`🎉 兑换成功：${w.name}`, '#ffe06b');
    render();
  }

  function renderGrownup(body, p) {
    const wrap = document.createElement('div');
    wrap.className = 'pt-grownup';
    const list = todayTasks();
    const pending = list.filter((t) => taskStatus(p, t.id) === 'pending');
    const done = list.filter((t) => taskStatus(p, t.id) === 'done');
    wrap.innerHTML = `<div class="pt-lead" style="display:block"><p><b>给爸爸妈妈</b>：这里是孩子的「现实任务确认台」。<br>今日已确认 <b>${done.length}</b> 件 · 等待确认 <b>${pending.length}</b> 件 · 印章余额 <b>🎟️ ${p.stamps}</b></p></div>`;
    const h = document.createElement('div');
    h.className = 'pt-empty';
    h.style.padding = '4px 0 2px';
    h.textContent = pending.length ? '下面这些事，孩子说做到了，请确认：' : '现在没有等待确认的任务。';
    wrap.appendChild(h);
    pending.forEach((t) => {
      const row = document.createElement('div');
      row.className = 'pt-task';
      row.dataset.pending = t.id;
      const info = document.createElement('div');
      info.className = 't-info';
      info.innerHTML = `<div class="t-name">${t.emoji} ${escapeHtml(t.name)}</div><div class="t-reward">确认后孩子得到 🎟️ ×${t.cost}</div>`;
      row.appendChild(info);
      const ok = document.createElement('button');
      ok.type = 'button'; ok.className = 'pt-btn green'; ok.textContent = '确认 ✓';
      ok.addEventListener('click', () => confirmTask(t.id));
      row.appendChild(ok);
      const no = document.createElement('button');
      no.type = 'button'; no.className = 'pt-btn soft'; no.textContent = '再等等';
      no.addEventListener('click', () => unpend(t.id));
      row.appendChild(no);
      wrap.appendChild(row);
    });
    // 自定义今天的小任务
    const adder = document.createElement('div');
    adder.className = 'pt-task';
    adder.style.marginTop = '8px';
    adder.innerHTML = '<div class="t-info"><div class="t-name">🌟 加一个今日小任务</div><div class="t-reward">例如：自己整理小书包（印章 ×1）</div></div>';
    const addBtn = document.createElement('button');
    addBtn.type = 'button'; addBtn.className = 'pt-btn'; addBtn.textContent = '添加';
    addBtn.addEventListener('click', openAddTask);
    adder.appendChild(addBtn);
    wrap.appendChild(adder);
    const recent = p.history.slice(-4).reverse();
    if (recent.length) {
      const h2 = document.createElement('div');
      h2.className = 'pt-empty';
      h2.style.textAlign = 'left';
      h2.textContent = '最近记录：' + recent.map((r) => `${r.d.slice(5)} ${r.kind === 'task' ? '✅' : '🎁'} ${r.name}`).join(' · ');
      wrap.appendChild(h2);
    }
    body.appendChild(wrap);
  }

  /* ---------- 自定义小任务弹层 ---------- */
  function modal(html) {
    const m = document.getElementById('ptModal');
    m.innerHTML = `<div class="pt-card">${html}</div>`;
    m.classList.add('show');
  }
  function closeModal() { const m = document.getElementById('ptModal'); if (!m) return; m.classList.remove('show'); m.innerHTML = ''; }
  function openAddTask() {
    modal(`<h3>🌟 加一个今天的任务</h3><p>写一件孩子今天能做到的小事吧。</p>
      <input id="ptAddText" type="text" maxlength="24" placeholder="例如：自己整理小书包" aria-label="小任务内容">
      <div class="pt-error" id="ptAddErr"></div>
      <div class="pt-modal-actions"><button class="pt-btn" id="ptAddOk" type="button">添加</button><button class="pt-btn soft" id="ptAddCancel" type="button">取消</button></div>`);
    const input = $('ptAddText'); input.focus();
    $('ptAddCancel').addEventListener('click', closeModal);
    $('ptAddOk').addEventListener('click', () => {
      const p = state(); if (!p) return;
      const v = input.value.trim();
      if (!v) { $('ptAddErr').textContent = '写一点内容吧～'; return; }
      if (p.custom.length >= 3) { $('ptAddErr').textContent = '一天最多加 3 个自定义任务。'; return; }
      p.custom.push({ name: v.slice(0, 24) });
      persist(); closeModal(); toast('🌟 已加入今天的任务', '#ffe06b'); render();
    });
    input.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); $('ptAddOk').click(); } });
  }

  /* ---------- 进入 / 离开 ---------- */
  function hydrate() {
    const screen = $('parentScreen'); if (!screen) return;
    const bg = screen.querySelector('.scene-bg');
    if (bg && bg.dataset.src && bg.getAttribute('src') !== bg.dataset.src) bg.src = bg.dataset.src;
  }
  function enter() {
    hydrate();
    state();
    tab = 'tasks';
    const screen = $('parentScreen'); if (screen) screen.classList.add('show');
    render();
  }
  function leave() {
    clearHold();
    closeModal();
    if (holdTimer) { clearInterval(holdTimer); holdTimer = null; }
  }
  function clearHold() {
    if (holdTimer) { clearInterval(holdTimer); holdTimer = null; }
    if (holdEl) { holdEl.style.removeProperty('--fill'); holdEl = null; }
  }
  function init() {
    if (!$('parentScreen')) return;
    const modalEl = document.createElement('div');
    modalEl.className = 'pt-modal'; modalEl.id = 'ptModal';
    $('parentScreen').appendChild(modalEl);
    modalEl.addEventListener('click', (e) => { if (e.target === modalEl) closeModal(); });
    document.querySelectorAll('#parentScreen .pt-tab').forEach((b) => b.addEventListener('click', () => {
      if (b.dataset.ptTab === 'grownup') {
        // 进入家长确认页前清掉任何按住计时
        clearHold();
      }
      tab = b.dataset.ptTab; render();
    }));
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && modalEl.classList.contains('show')) closeModal(); });
    window.PawParent = {
      status: () => {
        const p = state(); if (!p) return null;
        const tasks = todayTasks().map((t) => ({ id: t.id, name: t.name, status: taskStatus(p, t.id), cost: t.cost }));
        return { stamps: p.stamps, tab, day: p.day, tasks, pending: tasks.filter((t) => t.status === 'pending').length, done: tasks.filter((t) => t.status === 'done').length, redeemed: p.wishesDone.filter((k) => k.endsWith('@' + todayStr())).length, custom: p.custom.length };
      },
      enter, render, confirmTask, markPending, redeemWish, setTab: (t) => { tab = t; render(); }
    };
  }
  window.PawParentLifecycle = { enter: () => { if (!window.PawParent) return; window.PawParent.enter(); }, leave: () => { leave(); } };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
