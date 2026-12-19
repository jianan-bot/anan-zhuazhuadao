/* 萌可乐园：开源于 MathDragon 的加减法题库 + 原创三维的爱心萌可成长体系
 * 本轮新增：凑十 / 破十 动手闯关、魔法提示星、鼓励语、打卡与小报告。仍只含 10/20 以内加减法。 */
(function () {
  const $ = (id) => document.getElementById(id);
  const SAVE = 'zzd_fishing_art_v1';
  const ROUND = 10;
  const NEED = [0, 1, 3, 6, 10, 15];
  const STAGE_NAMES = ['爱心萌可', '金夹萌可', '羽翼可心', '甜星可心', '花冠可心', '公主可心'];
  const PRAISE = ['答对啦，你太棒啦！', '哇，好厉害呀！', '完全正确，继续加油！', '真聪明，萌可为你骄傲！', '太厉害了，真是数学小天才！', '好样的，一步都没错！', '哇，星星都要为你闪闪啦！', '太精彩了，继续冲鸭！', '又答对啦，爱心都要甜化啦！', '今天也是闪闪发光的数学小明星！'];
  let st = null;
  let timer = null;
  let runEpoch = 0;
  let fxRaf = 0, fxParts = [];

  const dayKey = () => new Date().toLocaleDateString('sv-SE');

  function readState() {
    let s = {};
    try { s = JSON.parse(localStorage.getItem(SAVE) || '{}') || {}; } catch (_) { s = {}; }
    if (!s.mengke || typeof s.mengke !== 'object') s.mengke = {};
    const m = s.mengke;
    if (!Number.isSafeInteger(m.stars) || m.stars < 0) m.stars = 0;
    if (!Number.isSafeInteger(m.rounds) || m.rounds < 0) m.rounds = 0;
    if (!Array.isArray(m.wrongs)) m.wrongs = [];
    if (!Array.isArray(m.starsToday) || !Number.isSafeInteger(m.starsTodayDay)) m.starsToday = [];
    if (!Number.isSafeInteger(m.level) || ![10, 20].includes(m.level)) m.level = 10;
    if (!Number.isSafeInteger(m.magic) || m.magic < 0) m.magic = 2;
    if (!m.days || typeof m.days !== 'object') m.days = {};
    if (!Array.isArray(m.checkin)) m.checkin = [];
    if (!m.dayStars || typeof m.dayStars !== 'object') m.dayStars = {};
    return s;
  }
  function saveState() {
    try { localStorage.setItem(SAVE, JSON.stringify(st)); } catch (_) {}
  }
  function today() {
    const d = new Date();
    return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate();
  }
  function refreshDaily() {
    const m = st.mengke, t = today();
    if (m.starsTodayDay !== t) { m.starsTodayDay = t; m.starsToday = []; }
  }
  function stageOf(total) {
    let k = 0;
    for (let i = 0; i < NEED.length; i++) if (total >= NEED[i]) k = i;
    return k;
  }
  function allStages() {
    return (window.PAW_MENGKE && Array.isArray(window.PAW_MENGKE.stages) && window.PAW_MENGKE.stages.length === 6) ? window.PAW_MENGKE.stages : null;
  }
  function ensure() {
    if (!allStages() || !window.PawMath) return false;
    if (!st) st = readState();
    if (!Number.isSafeInteger(st.epoch)) st.epoch = 0;
    if (!st.mode) st.mode = 'quiz';
    return true;
  }
  function syncShared() {
    // Keep the existing main island save in sync so totals survive reload and all pages share the same coins.
    if (!st) return;
    const main = window.__pawState; if (main) { main.mengke = st.mengke; st.coins = main.coins || 0; }
    refreshHudSafe();
    saveState();
  }
  function refreshHudSafe() {
    document.querySelectorAll('.coinShow').forEach((el) => { const main = window.__pawState ? window.__pawState.coins : st.coins; el.textContent = st.coins ?? main ?? 0; });
    $('mengkeStars').textContent = st.mengke.stars;
  }

  function updateHero(kind, animate) {
    const stages = allStages();
    if (!stages) return;
    const k = Math.max(0, Math.min(5, kind));
    const hero = $('mengkeHero');
    if (hero.dataset.stage !== String(k) || hero.getAttribute('src') !== stages[k].image) {
      hero.dataset.stage = String(k);
      hero.src = stages[k].image;
    }
    hero.alt = STAGE_NAMES[k];
    $('mengkeStageName').textContent = STAGE_NAMES[k];
    $('mengkeBadge').src = stages[k].badge;
    $('mengkeLessonPortrait').src = stages[k].badge;
    const next = NEED.find((n) => n > (st.mengke.stars || 0));
    $('mengkeNeed').innerHTML = next ? `再攒 ${next - st.mengke.stars} 颗星<br>${STAGE_NAMES[NEED.indexOf(next)]}` : '已经长大啦<br>公主可心';
    $('mengkeStage').classList.toggle('bounce', !!animate);
    if (animate) setTimeout(() => $('mengkeStage').classList.remove('bounce'), 600);
  }

  /* ---------------- 魔法粒子特效 ---------------- */
  function reducedMotion() {
    return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }
  function fxBurst(x, y, count, big) {
    if (reducedMotion()) return;
    const cv = $('mengkeFx'); if (!cv) return;
    const w = cv.clientWidth || window.innerWidth, h = cv.clientHeight || window.innerHeight;
    if (cv.width !== w * 2 || cv.height !== h * 2) { cv.width = w * 2; cv.height = h * 2; }
    const colors = ['#ff8fb3', '#ffd166', '#8fe3d6', '#c8a7ff', '#ffffff', '#ffb36b'];
    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2, sp = (big ? 3.4 : 2.2) * (.35 + Math.random());
      fxParts.push({ x, y, vx: Math.cos(a) * sp, vy: Math.sin(a) * sp - 1.4, r: (big ? 4 : 3) + Math.random() * 3, life: 1, col: colors[i % colors.length], star: i % 3 === 0 });
    }
    cv.classList.add('on');
    if (!fxRaf) fxRaf = requestAnimationFrame(fxTick);
  }
  function fxTick() {
    const cv = $('mengkeFx');
    const ctx = cv && cv.getContext('2d');
    if (!ctx) { fxRaf = 0; return; }
    const dpr = 2;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, cv.width, cv.height);
    for (let i = fxParts.length - 1; i >= 0; i--) {
      const p = fxParts[i];
      p.x += p.vx; p.y += p.vy; p.vy += 0.11; p.vx *= 0.985; p.life -= 0.022 + Math.random() * 0.01;
      if (p.life <= 0) { fxParts.splice(i, 1); continue; }
      ctx.globalAlpha = Math.max(0, Math.min(1, p.life));
      ctx.fillStyle = p.col;
      ctx.beginPath();
      if (p.star) {
        ctx.save(); ctx.translate(p.x * dpr, p.y * dpr); ctx.rotate(p.life * 6);
        const r = p.r * dpr;
        for (let k = 0; k < 5; k++) {
          const a1 = k * (Math.PI * 2 / 5) - Math.PI / 2, a2 = a1 + Math.PI / 5;
          ctx.lineTo(Math.cos(a1) * r, Math.sin(a1) * r);
          ctx.lineTo(Math.cos(a2) * r * .45, Math.sin(a2) * r * .45);
        }
        ctx.closePath(); ctx.fill(); ctx.restore();
      } else {
        ctx.arc(p.x * dpr, p.y * dpr, p.r * dpr * (.6 + p.life * .4), 0, Math.PI * 2); ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
    if (fxParts.length) { fxRaf = requestAnimationFrame(fxTick); }
    else { fxRaf = 0; cv.classList.remove('on'); }
  }
  function burstAt(el, count, big) {
    if (!el) return;
    const r = el.getBoundingClientRect();
    fxBurst(r.left + r.width / 2, r.top + r.height / 2, count, big);
  }
  function clearFx() {
    fxParts = [];
    if (fxRaf) { cancelAnimationFrame(fxRaf); fxRaf = 0; }
    const cv = $('mengkeFx'); if (cv) { cv.classList.remove('on'); const c = cv.getContext('2d'); if (c) c.clearRect(0, 0, cv.width, cv.height); }
  }

  function flashPraise(text, ms) {
    const t = $('mengkeToastBig'); if (!t) return;
    t.textContent = text; t.classList.remove('show'); void t.offsetWidth; t.classList.add('show');
    clearTimeout(st && st._praiseT);
    const h = setTimeout(() => t.classList.remove('show'), ms || 1250);
    if (st) st._praiseT = h;
  }

  /* ---------------- 每日统计 / 打卡 / 奖励 ---------------- */
  function statAdd(source, right) {
    const m = st.mengke, key = dayKey();
    const d = m.days[key] || (m.days[key] = {});
    d[source + 'T'] = (d[source + 'T'] || 0) + 1;
    if (right) d[source + 'R'] = (d[source + 'R'] || 0) + 1;
  }
  function markCheckin(gainedStar) {
    const m = st.mengke, key = dayKey();
    if (!m.checkin.includes(key)) m.checkin.push(key);
    if (m.checkin.length > 60) m.checkin = m.checkin.slice(-60);
    if (gainedStar) m.dayStars[key] = (m.dayStars[key] || 0) + 1;
  }
  function streakDays() {
    const m = st.mengke; let n = 0;
    const d = new Date();
    for (;;) {
      const key = d.toLocaleDateString('sv-SE');
      if (m.checkin.includes(key)) { n++; d.setDate(d.getDate() - 1); } else break;
    }
    return n;
  }
  function grantStarIfDue(counts) {
    const m = st.mengke; let gained = 0;
    const beforeStage = stageOf(m.stars);
    if (counts !== false && m.starsToday.length < 2) {
      st.practiceCount = (st.practiceCount || 0) + 1;
      st.pendingStars = (st.pendingStars || 0) + 1;
      if (st.pendingStars >= 3) {
        st.pendingStars -= 3; gained = 1;
        m.stars++; m.starsToday.push(today()); m.rounds++;
        m.magic = (m.magic || 0) + 1; // 每次萌可长大一点，奖励一颗魔法星
        syncShared();
      }
    }
    markCheckin(gained > 0);
    const main = window.__pawState;
    if (main) { main.stars = (main.stars || 0) + gained; main.mengke = m; st.coins = main.coins || 0; st.stars = main.stars; }
    st.roundGainStars = (st.roundGainStars || 0) + gained;
    return { gained, beforeStage, afterStage: stageOf(m.stars) };
  }
  function refreshMagicUI() {
    const btn = $('mengkeMagic');
    if (!btn) return;
    const m = st ? st.mengke : null;
    $('mengkeMagicN').textContent = m ? (m.magic || 0) : 0;
    btn.hidden = !(st && st.mode === 'quiz' && (m.magic || 0) > 0);
  }

  function makeCurrent() {
    // Prefer reviewing a mistake from the previous round. An incorrect answer
    // stays in the book until the child gets the same question right later.
    const m = st.mengke;
    if (!st._review && m.wrongs.length && st._forceReview) {
      const w = m.wrongs[0];
      const q = window.PawMath.questionsFromWrongs([w])[0];
      q.options = q.options.slice(0, 3);
      st.current = q;
      st.currentSource = 'review';
      return q;
    }
    const level = m.level;
    const op = Math.random() < .55 ? 'add' : 'sub';
    const q = window.PawMath.makeQuestion(op, level);
    // Give three large, ordered choices instead of four dense choices.
    let opts = q.options.filter((v) => v >= 0 && v <= level);
    if (!opts.includes(q.answer)) opts.unshift(q.answer);
    const ansSet = new Set([q.answer]);
    const near = [];
    for (let d = 1; d <= level && near.length < 7; d++) { if (q.answer + d <= level) near.push(q.answer + d); if (q.answer - d >= 0) near.push(q.answer - d); }
    near.sort(() => Math.random() - .5).forEach((v) => { if (ansSet.size < 3) ansSet.add(v); });
    for (let v = 0; ansSet.size < 3 && v <= level; v++) ansSet.add(v);
    q.options = [...ansSet].sort(() => Math.random() - .5);
    st.current = q;
    st.currentSource = 'new';
    st.itemWrong = false;
    return q;
  }

  function renderQuestion() {
    const q = st.current;
    if (!q) return;
    $('mengkeQuestion').innerHTML = `${q.a} ${q.op === '-' ? '−' : q.op} ${q.b} = <span class="qmark">?</span>`;
    $('mengkeLevelTag').textContent = st._review ? '错题重练' : `${st.mengke.level} 以内`;
    $('mengkeNo').textContent = st.roundPos + 1;
    const next = NEED.find((n) => n > st.mengke.stars);
    $('mengkeProgress').textContent = next ? `${3 - ((st.pendingStars || 0) % 3)} 题` : '已满阶';
    document.querySelectorAll('.mk-answers .mk-choice').forEach((b) => b.remove());
    $('mengkeRedo').hidden = !(st.mengke.wrongs.length > 0 && !st._review);
    const wrap = $('mengkeAnswers');
    q.options.forEach((v) => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'mk-choice'; b.dataset.value = String(v);
      b.setAttribute('aria-label', `选择答案 ${v}`);
      b.innerHTML = `<span class="mk-pearl"></span><span>${v}</span>`;
      b.addEventListener('click', () => answer(b, v));
      wrap.appendChild(b);
    });
    document.querySelectorAll('[data-mk-tier]').forEach((b) => {
      const on = Number(b.dataset.mkTier) === st.mengke.level;
      b.classList.toggle('active', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    refreshMagicUI();
  }

  function active() { return location.hash==='#mengke' || ($('mengkeScreen') && $('mengkeScreen').classList.contains('show')); }
  function clearTimers() { runEpoch++; if (timer) { clearTimeout(timer); timer = null; } }
  function bumpEpoch() { st.epoch = (Number.isSafeInteger(st.epoch) ? st.epoch : 0) + 1; }
  function isHidden() {
    // CDP tests can simulate document.hidden for cancellation; visibilityState may remain visible.
    return document.hidden === true || document.visibilityState === 'hidden';
  }

  function answer(btn, v) {
    if (!st || !st.active || st.locked) return;
    if (st.mode !== 'quiz') return;
    const q = st.current;
    if (Number(btn.dataset.epoch || st.epoch) !== st.epoch) return;
    if (v !== q.answer) {
      btn.classList.remove('wrong'); void btn.offsetWidth; btn.classList.add('wrong');
      st.itemWrong = true;
      window.__pawSound?.bad();
      bumpEpoch(); st.locked = false;
      const existing = st.mengke.wrongs.findIndex((w) => w.a === q.a && w.b === q.b && w.op === q.op);
      if (st.currentSource === 'new' && existing < 0) {
        st.mengke.wrongs.unshift({ a: q.a, b: q.b, op: q.op, answer: q.answer, chosen: v, date: new Date().toLocaleDateString('sv-SE') });
        if (st.mengke.wrongs.length > 30) st.mengke.wrongs.length = 30;
      }
      saveState();
      // Mnemonic: let the child try once more; no punishment, no auto-advance.
      st.lastWrong = { a: q.a, b: q.b, op: q.op, answer: q.answer, chosen: v };
      showExplanation(q, true);
      return;
    }
    clearTimers();
    st.locked = true; bumpEpoch();
    refreshDaily();
    const m = st.mengke;
    // Star rhythm is the upstream idea (practice produces evolution), tuned to
    // one small reward per three correct answers, at most 2 growth stars per day.
    if (st.currentSource === 'new') statAdd('quiz', !st.itemWrong);
    const res = grantStarIfDue(st.currentSource !== 'review');
    const gained = res.gained, beforeStage = res.beforeStage;
    // Mastery removes the question from the mistake book whether it was
    // answered on first attempt or corrected after viewing the explanation.
    m.wrongs = m.wrongs.filter((w) => !(w.a === q.a && w.b === q.b && w.op === q.op));
    st.roundMarks = st.roundMarks || [];
    st.roundMarks.push(st.itemWrong ? 'fix' : 'ok');
    st.roundPos++;
    st.lastResult = { correct: true, gained, beforeStage, afterStage: stageOf(m.stars) };
    st._review = false;
    saveState(); syncShared();
    btn.classList.remove('wrong'); btn.classList.add('right'); btn.disabled = true;
    window.__pawSound?.good();
    burstAt(btn, gained ? 22 : 12, gained > 0);
    if (gained) {
      window.__pawSound?.coin();
      const toastCv = $('mengkeStage') || btn;
      burstAt(toastCv, 46, true);
      flashPraise(`⭐ 成长星 +${gained} · 萌可长大了一点！`, 1500);
    } else {
      flashPraise(PRAISE[Math.floor(Math.random() * PRAISE.length)]);
    }
    $('mengkeQuestion').innerHTML = `${q.a} ${q.op === '-' ? '−' : q.op} ${q.b} = <span class="qmark">${q.answer}</span>`;
    const stg = stageOf(m.stars);
    updateHero(stg, gained > 0);
    refreshMagicUI();
    if (typeof window.PawActors?.answer === 'function') { /* no dock in this scene */ }
    const epoch = st.epoch;
    const delay = st.roundPos >= ROUND ? 1150 : 820;
    timer = setTimeout(() => {
      if (epoch !== st.epoch || !st.active) return;
      if (isHidden()) { st.resumeAfterHide = true; return; }
      timer = null;
      if (st.roundPos >= ROUND) { finishRound(); return; }
      st.locked = false; bumpEpoch();
      const next = makeCurrent(); renderQuestion();
    }, delay);
  }

  function finishRound() {
    st.locked = true; st.active = false;
    const m = st.mengke;
    const k = stageOf(m.stars);
    const stages = allStages();
    $('mengkeDoneArt').src = stages[k].badge;
    $('mengkeDoneTitle').textContent = k === 5 ? '哇！萌可已经长成公主可心啦！' : `${STAGE_NAMES[k]}，今天也很棒！`;
    $('mengkeDoneText').textContent = `这一轮答对 10 题，给萌可攒了 ${st.roundGainStars || 0} 颗成长星，也帮岛上攒了星星。下一轮可以换 20 以内，或者先练一练错题。`;
    const marks = st.roundMarks || [];
    const starsEl = $('mengkeDoneStars'); if (starsEl) {
      starsEl.innerHTML = marks.map((v) => `<span class="${v === 'ok' ? '' : 'off'}">⭐</span>`).join('') + (marks.some((v) => v === 'fix') ? '<small style="display:block;font-size:11px;color:#9a7b55;font-weight:900">暗一点的星也亮啦：是你自己改正的！</small>' : '');
    }
    // 完成一轮，家长小屋获得 1 枚数学印章
    const main = window.__pawState;
    if (main) {
      main.parent = main.parent || { stamps: 0 };
      main.parent.stamps = (main.parent.stamps || 0) + 1;
      st.parent = main.parent;
      window.__pawPersist?.();
      window.__pawRefreshHud?.();
    }
    saveState();
    burstAt($('mengkeDone'), 40, true);
    $('mengkeDone').classList.add('show');
    window.__pawSound?.good(); window.__pawSound?.coin();
  }
  function startRound() {
    if (!ensure()) return;
    clearTimers();
    if (!st) return;
    st.mode = 'quiz';
    closeReport();
    document.querySelectorAll('.mk-mode').forEach((b) => { const on = b.dataset.mkMode === 'quiz'; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
    $('mengkeSplit').hidden = true;
    $('mengkeAnswers').hidden = false;
    $('mengkeShow').hidden = false; $('mengkeHome').hidden = true;
    st.active = true; st.locked = false; bumpEpoch(); st.roundPos = 0; st.roundGainStars = 0; st.pendingStars = (st.pendingStars || 0) % 3; st._review = false;
    st._forceReview = false;
    st.roundMarks = [];
    $('mengkeDone').classList.remove('show');
    closeLesson();
    refreshDaily();
    const q = makeCurrent(); renderQuestion();
    updateHero(stageOf(st.mengke.stars), false);
  }
  function hydrate() {
    // Deferred assets: only load when the child enters Mengke Wonderland.
    const screen = $('mengkeScreen');
    const bg = screen.querySelector('.scene-bg');
    if (bg && bg.dataset.src && bg.getAttribute('src') !== bg.dataset.src) bg.src = bg.dataset.src;
    const stages = allStages();
    if (stages && !hydrate.preloaded) {
      hydrate.preloaded = true;
      stages.forEach((s) => { const a = new Image(); a.src = s.image; const b = new Image(); b.src = s.badge; });
    }
  }
  function enter() {
    if (!ensure()) return;
    // Re-read the shared island save so purchases/feeding from other pages are kept.
    st = readState();
    window.__pawState && (window.__pawState.mengke = st.mengke);
    saveState();
    st.active = false; st.locked = true; st.mode = 'quiz';
    hydrate();
    $('mengkeScreen').classList.add('show');
    updateHero(stageOf(st.mengke.stars), false);
    startRound();
  }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden || !st || !st.active || !st.resumeAfterHide) return;
    st.resumeAfterHide = false;
    if (st.mode !== 'quiz') return;
    if (st.locked && st.roundPos > 0) {
      if (st.roundPos >= ROUND) { finishRound(); return; }
      st.locked = false; bumpEpoch();
      const q = makeCurrent(); renderQuestion();
    }
  });
  function leave() {
    clearTimers();
    clearFx();
    if (st) { st.active = false; st.locked = true; st._review = false; st.resumeAfterHide = false; st.mode = 'quiz'; st.reportOpen = false; }
    $('mengkeDone').classList.remove('show'); closeLesson();
    const rep = $('mengkeReport'); if (rep) rep.hidden = true;
    if (typeof window.PawActors?.clear === 'function') window.PawActors.clear();
  }

  /* ---------------- 魔法提示星：点亮后排除一个错答案 ---------------- */
  function useMagic() {
    if (!st || st.mode !== 'quiz' || !st.active || st.locked || !st.current) return;
    if ((st.mengke.magic || 0) <= 0) return;
    const q = st.current;
    const cands = [...document.querySelectorAll('#mengkeAnswers .mk-choice')].filter((b) => !b.disabled && Number(b.dataset.value) !== q.answer && !b.classList.contains('magic-off'));
    if (!cands.length) return;
    const pick = cands[Math.floor(Math.random() * cands.length)];
    pick.classList.add('magic-off'); pick.disabled = true;
    st.mengke.magic--; saveState();
    window.__pawSound?.coin();
    burstAt(pick, 18, false);
    flashPraise('✨ 魔法星帮你赶走了一个错答案！');
    refreshMagicUI();
  }

  /* ---------------- 凑十 / 破十：十格阵动手闯关 ---------------- */
  function makeOpts(answer, lo, hi) {
    const set = new Set([answer]); let guard = 0;
    while (set.size < 4 && guard++ < 60) { const v = Math.floor(Math.random() * (hi - lo + 1)) + lo; set.add(v); }
    let n = lo; while (set.size < 4 && n <= hi) { set.add(n); n++; }
    return [...set].sort(() => Math.random() - .5);
  }
  function newSplit(kind) {
    let a, b;
    if (kind === 'make') {
      do { a = 6 + Math.floor(Math.random() * 4); b = 5 + Math.floor(Math.random() * 5); } while (a + b < 11 || a + b > 18 || b <= 10 - a);
      const need = 10 - a, rest = b - need;
      st.split = { kind, a, b, op: '+', answer: a + b, need, rest, step: 0, solved: [], done: false, wrong: false };
    } else {
      do { a = 11 + Math.floor(Math.random() * 8); b = 3 + Math.floor(Math.random() * 7); } while (b <= a % 10 || b >= 10 || a - b < 1);
      const ones = a % 10, left = 10 - b;
      st.split = { kind, a, b, op: '−', answer: a - b, ones, left, step: 0, solved: [], done: false, wrong: false };
    }
    st.currentSource = 'split';
    refreshDaily();
    renderSplit();
  }
  function splitStep(sp) {
    if (sp.kind === 'make') {
      if (sp.step === 0) return { q: `看大数 ${sp.a}，还差几就凑成 10？`, ans: sp.need, lo: 0, hi: 10 };
      if (sp.step === 1) return { q: `把 ${sp.b} 拆成 ${sp.need} 和几？`, ans: sp.rest, lo: 0, hi: 9 };
      return { q: `最后一步：10 + ${sp.rest} = ?`, ans: sp.answer, lo: 10, hi: 18 };
    }
    if (sp.step === 0) return { q: `把 ${sp.a} 拆成 10 和几？`, ans: sp.ones, lo: 0, hi: 9 };
    if (sp.step === 1) return { q: `先破十：10 − ${sp.b} = ?`, ans: sp.left, lo: 0, hi: 10 };
    return { q: `再把剩下的加回来：${sp.ones} + ${sp.left} = ?`, ans: sp.answer, lo: 0, hi: 9 };
  }
  function renderSplit() {
    const sp = st && st.split; if (!sp) return;
    $('mengkeAnswers').hidden = true;
    $('mengkeSplit').hidden = false;
    const isMake = sp.kind === 'make';
    $('mengkeQuestion').innerHTML = `${sp.a} ${sp.op === '-' ? '−' : sp.op} ${sp.b} = <span class="qmark">?</span>`;
    $('mengkeLevelTag').textContent = isMake ? '凑十动手练' : '破十动手练';
    $('mengkeNo').textContent = sp.step + 1;
    const next = NEED.find((n) => n > st.mengke.stars);
    $('mengkeProgress').textContent = next ? `${3 - ((st.pendingStars || 0) % 3)} 题` : '已满阶';
    refreshMagicUI();
    $('mengkeShow').hidden = true; $('mengkeRedo').hidden = true; $('mengkeHome').hidden = true;
    const stageEl = $('mkSplitStage');
    const optsEl = $('mkSplitOptions');
    let cells = '', dots = '', lines = '';
    if (isMake) {
      // 十格阵：已有的 a 个（粉）＋ 凑十补的 need 个（黄）
      for (let i = 1; i <= 10; i++) {
        const cls = i <= sp.a ? 'on' : (sp.solved[0] && i <= sp.a + sp.need ? 'new' : '');
        cells += `<span class="sp-cell ${cls}"></span>`;
      }
      for (let i = 0; i < sp.rest; i++) dots += '<i></i>';
      lines = `<div class="sp-line ${sp.step === 0 ? 'active' : ''}"><span class="n ${sp.solved[0] ? 'ok' : ''}">1</span>凑十：${sp.a} + ${sp.solved[0] ? sp.need : '?'} = 10</div>
        <div class="sp-line ${sp.step === 1 ? 'active' : ''}"><span class="n ${sp.solved[1] ? 'ok' : ''}">2</span>拆数：${sp.b} = ${sp.need} + ${sp.solved[1] ? sp.rest : '?'}</div>
        <div class="sp-line ${sp.step === 2 ? 'active' : ''}"><span class="n ${sp.solved[2] ? 'ok' : ''}">3</span>10 + ${sp.rest} = <b class="ans ${sp.solved[2] ? 'filled' : ''}">${sp.solved[2] ? sp.answer : '?'}</b></div>`;
    } else {
      // 十格阵：10 个永远是满的粉色；破十那一步把要减掉的 b 个标成黄色
      for (let i = 1; i <= 10; i++) cells += `<span class="sp-cell ${sp.step >= 1 && i > 10 - sp.b ? 'new' : 'on'}"></span>`;
      // 外面剩下的个位数：紫色圆点；破十后多出来的 left 个用黄色圆点表示
      for (let i = 0; i < sp.ones; i++) dots += '<i></i>';
      if (sp.step >= 1) for (let i = 0; i < sp.left; i++) dots += '<i class="gold"></i>';
      lines = `<div class="sp-line ${sp.step === 0 ? 'active' : ''}"><span class="n ${sp.solved[0] ? 'ok' : ''}">1</span>拆数：${sp.a} = 10 + ${sp.solved[0] ? sp.ones : '?'}</div>
        <div class="sp-line ${sp.step === 1 ? 'active' : ''}"><span class="n ${sp.solved[1] ? 'ok' : ''}">2</span>破十：10 − ${sp.b} = ${sp.solved[1] ? sp.left : '?'}</div>
        <div class="sp-line ${sp.step === 2 ? 'active' : ''}"><span class="n ${sp.solved[2] ? 'ok' : ''}">3</span>合起来：${sp.ones} + ${sp.left} = <b class="ans ${sp.solved[2] ? 'filled' : ''}">${sp.solved[2] ? sp.answer : '?'}</b></div>`;
    }
    const step = splitStep(sp);
    stageEl.innerHTML = `<div class="sp-title">${isMake ? `🧩 凑十法` : `✂️ 破十法`}</div>
      <p class="sp-hint">${sp.done ? '太棒啦，整道题都会算啦！' : step.q}</p>
      <div class="sp-ten">${cells}</div>
      <div class="sp-rest">${dots}</div>
      <div class="sp-lines">${lines}</div>`;
    if (sp.done) {
      optsEl.innerHTML = '';
      const again = document.createElement('button');
      again.type = 'button'; again.className = 'sp-opt'; again.style.gridColumn = 'span 2'; again.style.fontSize = '19px'; again.textContent = '再来一题';
      again.addEventListener('click', () => { window.__pawSound?.good(); clearTimers(); newSplit(sp.kind); });
      const back = document.createElement('button');
      back.type = 'button'; back.className = 'sp-opt soft'; back.style.gridColumn = 'span 2'; back.style.fontSize = '19px'; back.textContent = '去答一答';
      back.addEventListener('click', () => switchMode('quiz'));
      optsEl.appendChild(again); optsEl.appendChild(back);
      return;
    }
    const hi = sp.kind === 'make' ? (sp.step === 2 ? 18 : (sp.step === 0 ? 10 : 9)) : 10;
    const opts = makeOpts(step.ans, sp.kind === 'break' && sp.step === 2 ? 0 : sp.step === 0 && sp.kind === 'break' ? 0 : Math.max(0, step.ans - 5), hi > step.ans ? hi : step.ans + 4);
    if (!opts.includes(step.ans)) opts.unshift(step.ans);
    optsEl.innerHTML = '';
    opts.slice(0, 4).forEach((v) => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'sp-opt'; b.dataset.value = String(v); b.textContent = String(v);
      b.setAttribute('aria-label', `选择 ${v}`);
      b.addEventListener('click', () => splitAnswer(b, v));
      optsEl.appendChild(b);
    });
  }
  let splitTimer = null;
  function splitAnswer(btn, v) {
    const sp = st && st.split; if (!sp || sp.done || st.locked) return;
    const step = splitStep(sp);
    if (v !== step.ans) {
      sp.wrong = true;
      btn.classList.remove('wrong'); void btn.offsetWidth; btn.classList.add('wrong');
      window.__pawSound?.bad();
      flashPraise('再想一想，萌可陪你数一数～');
      return;
    }
    st.locked = true;
    btn.classList.remove('wrong'); btn.classList.add('win'); btn.disabled = true;
    window.__pawSound?.good();
    burstAt(btn, 14, false);
    sp.solved[sp.step] = true;
    if (splitTimer) clearTimeout(splitTimer);
    splitTimer = setTimeout(() => {
      splitTimer = null;
      if (!st || st.mode !== sp.kind) return;
      if (sp.step < 2) { sp.step++; st.locked = false; renderSplit(); return; }
      sp.done = true; st.locked = false;
      statAdd(sp.kind, !sp.wrong);
      const res = grantStarIfDue();
      saveState(); syncShared();
      const stages = allStages();
      updateHero(stageOf(st.mengke.stars), res.gained > 0);
      if (res.gained) { burstAt($('mengkeStage'), 46, true); flashPraise(`⭐ 成长星 +${res.gained} · 凑十成功！`, 1500); }
      else flashPraise(PRAISE[Math.floor(Math.random() * PRAISE.length)], 1400);
      window.__pawSound?.coin();
      renderSplit();
      refreshMagicUI();
    }, 720);
  }

  /* ---------------- 萌可的小报告：给家长看进度，给孩子看奖杯 ---------------- */
  function openReport() {
    if (!ensure()) return;
    clearTimers();
    st.active = false; st.locked = true; st.mode = 'report';
    document.querySelectorAll('.mk-mode').forEach((b) => { const on = b.dataset.mkMode === 'report'; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
    $('mengkeAnswers').hidden = true;
    $('mengkeSplit').hidden = true;
    const rep = $('mengkeReport'); rep.hidden = false;
    renderReport();
  }
  function closeReport() {
    const rep = $('mengkeReport'); if (rep) rep.hidden = true;
    if (st && st.mode === 'report') st.mode = 'quiz';
  }
  function barRow(label, r, t, color) {
    const pct = t > 0 ? Math.round(r / t * 100) : 0;
    return `<div class="mk-bar-row"><span>${label}</span><span class="mk-bar"><i style="width:${pct}%;background:${color}"></i></span><span>${t ? pct + '%' : '—'}</span></div>`;
  }
  function renderReport() {
    const m = st.mengke, key = dayKey();
    const d = m.days[key] || {};
    const body = $('mengkeReportBody'); if (!body) return;
    const stages = allStages();
    const k = stageOf(m.stars);
    const streak = streakDays();
    const days = [];
    for (let i = 6; i >= 0; i--) {
      const dd = new Date(); dd.setDate(dd.getDate() - i);
      const kk = dd.toLocaleDateString('sv-SE');
      const on = m.checkin.includes(kk);
      const stN = m.dayStars[kk] || 0;
      days.push(`<span class="mk-chip" style="${on ? 'background:#fff3cf;border-color:#f3d58b' : 'opacity:.55'}">${dd.getMonth() + 1}/${dd.getDate()} ${on ? '⭐' + (stN || '') : '·'}</span>`);
    }
    const wrongs = m.wrongs.slice(0, 6).map((w) => `<div class="mk-wrong-item"><span>${w.a} ${w.op === '-' ? '−' : w.op} ${w.b} = ?</span><span>答案 ${w.answer}</span></div>`).join('');
    const main = window.__pawState || {};
    const stamps = (main.parent && main.parent.stamps) || 0;
    body.innerHTML = `
      <div class="mk-report-section"><h3>🌱 今天的练习</h3>
        <div class="mk-report-chips">
          <span class="mk-chip">答一答 <b>${d.quizT || 0}</b> 题</span>
          <span class="mk-chip">凑十 <b>${d.makeT || 0}</b> 次</span>
          <span class="mk-chip">破十 <b>${d.breakT || 0}</b> 次</span>
          <span class="mk-chip">连续打卡 <b>${streak}</b> 天</span>
        </div>
      </div>
      <div class="mk-report-section"><h3>🎯 今天答对的比例</h3>
        ${barRow('答一答', d.quizR || 0, d.quizT || 0, '#f39ab5')}
        ${barRow('凑十', d.makeR || 0, d.makeT || 0, '#f7c05c')}
        ${barRow('破十', d.breakR || 0, d.breakT || 0, '#8fd4c8')}
      </div>
      <div class="mk-report-section"><h3>⭐ 萌可长大了</h3>
        <div class="mk-report-chips">
          <span class="mk-chip">成长星 <b>${m.stars}</b></span>
          <span class="mk-chip">${stages ? STAGE_NAMES[k] : '爱心萌可'}</span>
          <span class="mk-chip">魔法星 <b>${m.magic || 0}</b></span>
          <span class="mk-chip">家长小屋印章 <b>${stamps}</b></span>
        </div>
      </div>
      <div class="mk-report-section"><h3>🗓️ 最近 7 天的打卡</h3><div class="mk-report-chips">${days.join('')}</div></div>
      <div class="mk-report-section mk-report-wrongs"><h3>📚 错题本（${m.wrongs.length}）</h3>${wrongs || '<div class="mk-empty">错题本空空的，真棒！</div>'}</div>
      <button class="btn-sub" id="mrGoBack" type="button">回去继续练</button>`;
    const back = $('mrGoBack');
    if (back) back.addEventListener('click', () => { closeReport(); startRound(); });
  }
  function switchMode(mode) {
    if (!ensure() || !st) return;
    if (mode === 'report') { openReport(); return; }
    clearTimers(); closeLesson();
    st.mode = mode; st.locked = false; st.active = true; bumpEpoch();
    document.querySelectorAll('.mk-mode').forEach((b) => { const on = b.dataset.mkMode === mode; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
    closeReport();
    $('mengkeDone').classList.remove('show');
    $('mengkeShow').hidden = false;
    $('mengkeHome').hidden = true;
    if (mode === 'quiz') {
      st.mode = 'quiz'; startRound();
    } else {
      st.active = true; st.locked = false;
      $('mengkeRedo').hidden = true;
      $('mengkeShow').hidden = true;
      newSplit(mode);
    }
  }

  /* 错题分步讲解：讲述和顺序沿用 MathDragon 的 explain.js；适配幼儿看的大字和步进按钮 */
  function showExplanation(q, afterWrong) {
    if (!st || !q) return;
    if (st.mode !== 'quiz') return;
    const exp = window.PawMath.buildExplanation(q);
    st.lesson = { steps: exp.steps, at: 0, q, afterWrong: !!afterWrong };
    $('mkLessonTitle').textContent = exp.title;
    $('mkLessonIntro').textContent = afterWrong ? '差一点点！跟着萌可一步一步看。' : '慢慢看，每一步都很简单。';
    $('mengkeLesson').classList.add('show');
    renderLesson();
  }
  function renderLesson() {
    const l = st && st.lesson; if (!l) return;
    const step = l.steps[l.at];
    const box = $('mkSteps');
    box.innerHTML = `<div class="mk-step-index">第 ${l.at + 1} / ${l.steps.length} 步</div><div class="mk-step-icon" aria-hidden="true">${step.icon}</div><div class="mk-step-text">${step.text}</div><div class="mk-step-math">${step.math || '&nbsp;'}</div><div class="mk-step-dots">${l.steps.map((_, i) => `<i class="${i === l.at ? 'on' : i < l.at ? 'done' : ''}"></i>`).join('')}</div>`;
    $('mkExplainPrev').disabled = l.at === 0;
    $('mkExplainNext').textContent = l.at === l.steps.length - 1 ? '知道啦' : '下一步';
  }
  function closeLesson() {
    const el = $('mengkeLesson'); if (!el) return;
    el.classList.remove('show');
    if (st) { st.lesson = null; }
    if (st && st.active) { st.locked = false; }
  }
  function showHint() {
    if (!st || !st.current) return;
    if (st.locked && st.active) return;
    showExplanation(st.current, false);
  }
  function redoWrongs() {
    if (!ensure() || !st.mengke.wrongs.length) return;
    clearTimers();
    const q = window.PawMath.questionsFromWrongs([st.mengke.wrongs[0]])[0];
    let opts = q.options.filter((v) => v >= 0 && v <= 20).slice(0, 3);
    if (!opts.includes(q.answer)) opts.unshift(q.answer);
    const seen = new Set(opts); let n = 0;
    while (opts.length < 3) { if (!seen.has(n)) { opts.push(n); seen.add(n); } n++; }
    q.options = opts.sort(() => Math.random() - .5);
    st.current = q; st.currentSource = 'review'; st._review = true; st._forceReview = true;
    st.mode = 'quiz';
    document.querySelectorAll('.mk-mode').forEach((b) => { const on = b.dataset.mkMode === 'quiz'; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
    $('mengkeSplit').hidden = true; $('mengkeAnswers').hidden = false; $('mengkeShow').hidden = false;
    st.active = true; st.locked = false; bumpEpoch(); st.roundPos = 0; st.roundGainStars = 0; st.active = true; st.itemWrong = false;
    closeLesson(); $('mengkeDone').classList.remove('show');
    renderQuestion();
  }
  function init() {
    if (!ensure()) return;
    document.querySelectorAll('[data-mk-tier]').forEach((b) => b.addEventListener('click', () => {
      if (!st || (st.active && st.locked)) return;
      st.mengke.level = Number(b.dataset.mkTier) === 20 ? 20 : 10; saveState();
      if (st.mode === 'quiz' && st.current) { st.locked = false; bumpEpoch(); st.currentSource = 'new'; const q = makeCurrent(); renderQuestion(); }
    }));
    document.querySelectorAll('.mk-mode').forEach((b) => b.addEventListener('click', () => switchMode(b.dataset.mkMode)));
    $('mengkeShow').addEventListener('click', showHint);
    $('mengkeRedo').addEventListener('click', redoWrongs);
    $('mengkeMagic').addEventListener('click', useMagic);
    $('mkExplainPrev').addEventListener('click', () => { if (st.lesson && st.lesson.at > 0) { st.lesson.at--; renderLesson(); } });
    $('mkExplainNext').addEventListener('click', () => { if (!st.lesson) return; if (st.lesson.at < st.lesson.steps.length - 1) { st.lesson.at++; renderLesson(); } else { closeLesson(); } });
    $('mkExplainClose').addEventListener('click', () => { closeLesson(); if (st && st.active) { st.locked = false; bumpEpoch(); renderQuestion(); } });
    $('mengkeLesson').addEventListener('click', (e) => { if (e.target === $('mengkeLesson')) closeLesson(); });
    $('mengkeDoneBtn').addEventListener('click', () => { $('mengkeDone').classList.remove('show'); startRound(); });
    $('mengkeDoneBack').addEventListener('click', () => { const b = document.querySelector('#mengkeScreen [data-back]'); if (b) b.click(); });
    $('mengkeReportClose').addEventListener('click', () => { closeReport(); startRound(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && st && st.lesson) closeLesson(); });
    window.PawMengke = {
      status: () => ({ active: st ? st.active : false, locked: st ? st.locked : true, roundPos: st ? st.roundPos : 0, stage: st ? stageOf(st.mengke.stars) : 0, wrongCount: st ? st.mengke.wrongs.length : 0, lessonAt: st && st.lesson ? st.lesson.at : null, stageName: STAGE_NAMES[st ? stageOf(st.mengke.stars) : 0], mode: st ? st.mode : 'quiz', magic: st ? (st.mengke.magic || 0) : 0, splitStep: st && st.split ? st.split.step : 0, splitKind: st && st.split ? st.split.kind : null, reportOpen: !!(st && st.mode === 'report') }),
      startRound, redoWrongs, showHint, switchMode, useMagic, report: () => { renderReport(); return $('mengkeReportBody').innerText; }
    };
  }

  // Expose lifecycle for main showScreen; do not hijack the whole game.
  window.PawMengkeLifecycle = {
    enter: function () { initOnce(); if (!ensure()) return; enter(); },
    leave: function () { leave(); },
    accessible: !!allStages && !!window.PawMath
  };
  let didInit = false;
  function initOnce() { if (didInit) return; didInit = true; init(); window.addEventListener('hashchange', () => { if (location.hash === '#mengke') { window.PawMengkeLifecycle?.enter(); } }); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initOnce); else initOnce();
})();
