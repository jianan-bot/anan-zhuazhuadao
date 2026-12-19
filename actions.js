/* Fixed-canvas render playback. No fetch: runtime-manifest.js also works on file://. */
(() => {
  'use strict';
  const m = window.PAW_ACTIONS, $ = id => document.getElementById(id);
  if (!m) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const screen = $('fishScreen');
  const layer = document.createElement('div'); layer.className = 'dock-actors';
  layer.innerHTML = '<img id="actorAnan" alt="安安" draggable="false"><img id="actorDog" alt="小黑" draggable="false"><button id="touchAnan" type="button" aria-label="和安安打招呼"></button><button id="touchDog" type="button" aria-label="摸摸小黑"></button>';
  screen.querySelector('.fishing-bg').src = m.background;
  screen.insertBefore(layer, screen.querySelector('.qwrap'));
  const slots = new Map(), cache = new Map();
  function getImage(src) {
    if (!cache.has(src)) {
      const img = new Image();
      const ready = new Promise(resolve => { img.onload = () => resolve(true); img.onerror = () => resolve(false); });
      img.src = src; cache.set(src, {img, ready});
    }
    return cache.get(src);
  }
  function valid(s) {
    return !document.hidden && (s.name === 'feed' ? $('cookOverlay').classList.contains('show') && s.img.isConnected : screen.classList.contains('show'));
  }
  function stop(s, reset = true) {
    s.epoch++; clearTimeout(s.timer); s.timer = null; s.loading = false;
    s.img.dataset.playing = 'false';
    if (reset) { s.img.src = s.idle; s.img.dataset.action = 'idle'; s.img.dataset.frame = '0'; }
  }
  function make(name, img, who, idle) {
    const s = {name, img, who, idle, epoch:0, timer:null, loading:false}; slots.set(name,s); stop(s); return s;
  }
  make('anan', $('actorAnan'), 'anan', m.characters.anan.idle[0]);
  make('dog', $('actorDog'), 'dog', m.characters.dog.idle[0]);
  async function play(name, action) {
    if (name === 'dog' && window.PawGait?.busy()) { window.PawGait.queue(action); return; }
    const s = slots.get(name); if (!s) return;
    stop(s); if (!valid(s) || reduced.matches) return;
    const paths = m.characters[s.who][action]; if (!paths) return;
    const epoch = s.epoch; s.loading = true;
    const loaded = await Promise.all(paths.map(p => getImage(p).ready));
    if (s.epoch !== epoch || !valid(s) || reduced.matches) return;
    s.loading = false; if (loaded.some(v => !v)) {s.img.dataset.error='load'; return;}
    let frame = 0;
    function tick() {
      s.timer = null;
      if (epoch !== s.epoch || !valid(s) || reduced.matches) {stop(s); return;}
      if (frame >= paths.length) {stop(s); return;}
      s.img.src = getImage(paths[frame]).img.src; s.img.dataset.frame = String(frame++);
      s.img.dataset.action = action; s.img.dataset.playing = 'true';
      s.timer = setTimeout(tick, 125);
    }
    tick();
  }
  function clear() {slots.forEach(s => stop(s));}
  function motionChanged() {
    slots.forEach(s => {
      // Gait owns the visible dog pose until it returns home. Invalidate the
      // ordinary wag timer/load epoch without overwriting that pose.
      stop(s, !(s.name === 'dog' && window.PawGait?.busy()));
    });
  }
  $('touchAnan').addEventListener('click', () => play('anan','wave'));
  $('touchDog').addEventListener('click', () => play('dog','wag'));
  // Public bridge is animation-only: it never reads/writes rewards or game state.
  window.PawActors = {
    play, clear,
    answer(good) {play('anan',good?'happy':'gentle'); if (good) play('dog','wag');},
    feed(img) {const prev=slots.get('feed');if(prev)stop(prev);make('feed',img,'dog',m.characters.dog.feed[0]);play('feed','feed');},
    closeFeed() {const s=slots.get('feed');if(s)stop(s);slots.delete('feed');},
    status() {return [...slots.values()].map(s=>({name:s.name,timer:s.timer!==null,loading:s.loading,frame:s.img.dataset.frame,action:s.img.dataset.action,playing:s.img.dataset.playing,connected:s.img.isConnected}));}
  };
  document.addEventListener('visibilitychange', () => {if(document.hidden)clear();});
  reduced.addEventListener('change', motionChanged);
  new MutationObserver(() => {
    slots.forEach(s => {if(!valid(s))stop(s);});
  }).observe($('app'), {subtree:true,attributes:true,attributeFilter:['class']});
  // Only load animation frames when requested. Keep a visible loading status
  // until both characters and their matching background can actually be shown.
  const loadingNote = document.createElement('div');
  loadingNote.setAttribute('role', 'status');
  loadingNote.style.cssText = 'position:absolute;top:48%;left:50%;transform:translateX(-50%);z-index:12;padding:8px 12px;border-radius:14px;background:#fff9e9;color:#694b27;font-size:14px;white-space:nowrap';
  const retry = document.createElement('button');
  retry.type = 'button'; retry.textContent = '重试'; retry.style.marginLeft = '8px';
  const label = document.createElement('span');
  loadingNote.append(label, retry); screen.append(loadingNote);
  const essentials = [$('actorAnan'), $('actorDog'), screen.querySelector('.fishing-bg')];
  const failed = new Set();
  function updateLoading() {
    loadingNote.hidden = essentials.every(img => img.complete && img.naturalWidth > 0);
    label.textContent = failed.size ? '人物或场景加载失败，请重试' : '正在请安安和小黑过来…';
    retry.hidden = failed.size === 0;
  }
  for (const img of essentials) {
    img.fetchPriority = 'high';
    img.addEventListener('load', () => { failed.delete(img); updateLoading(); });
    img.addEventListener('error', () => { failed.add(img); updateLoading(); });
    if (img.complete && !img.naturalWidth) failed.add(img);
  }
  retry.addEventListener('click', () => {
    for (const img of failed) { const src = img.getAttribute('src'); img.removeAttribute('src'); img.src = src; }
    failed.clear(); updateLoading();
  });
  updateLoading();
})();
