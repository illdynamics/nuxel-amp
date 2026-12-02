/* Optional Nuxel Home companion. No credential, unlock, track metadata or file access. */
(function () {
  'use strict';
  const lock = document.getElementById('lockscreen');
  const meta = lock && lock.querySelector('.lockscreen-meta');
  if (window.parent !== window || !meta || !window.NuxelHost || !window.NuxelHost.available) return;
  const card = document.createElement('div');
  card.id = 'amp-lock-media'; card.hidden = true;
  card.setAttribute('role','group'); card.setAttribute('aria-label','Nuxel Amp playback');
  const label = document.createElement('span'); label.textContent = 'Nuxel Amp';
  const button = document.createElement('button'); button.type = 'button'; button.textContent = 'Pause';
  card.append(label,button); meta.after(card);
  let playing = false, timer = null, busy = false, epoch = 0;
  const active = () => !lock.hidden && document.body.classList.contains('lockscreen-active') &&
    !document.body.classList.contains('display-off') && !lock.classList.contains('lockscreen-panel-open') && !document.hidden;
  function schedule(delay) { clearTimeout(timer); timer = active() ? setTimeout(refresh,delay) : null; }
  async function refresh() {
    if (!active()) { card.hidden = true; return; }
    if (busy) { schedule(1000); return; }
    busy = true; const generation = epoch;
    try {
      const reply = await window.NuxelHost.call('amp-lock.status',{});
      if (generation !== epoch || !active()) return;
      card.hidden = !(reply.ok && reply.available && typeof reply.playing === 'boolean');
      if (!card.hidden) { playing = reply.playing; button.textContent = playing ? 'Pause' : 'Play'; }
    } catch (_) { card.hidden = true; }
    finally { busy = false; schedule(2000); }
  }
  function reconcile() { epoch++; if (!active()) card.hidden = true; schedule(0); }
  for (const name of ['pointerdown','pointerup','pointermove','pointercancel']) card.addEventListener(name,e=>e.stopPropagation());
  button.addEventListener('click',async e=>{
    e.stopPropagation(); if (!e.isTrusted || !active() || card.hidden || busy) return;
    busy = true; button.disabled = true; const generation = epoch;
    try { await window.NuxelHost.call(playing ? 'amp-lock.pause' : 'amp-lock.play',{}); }
    finally { busy = false; button.disabled = false; if (generation === epoch) schedule(0); }
  });
  const observer = new MutationObserver(reconcile);
  observer.observe(lock,{attributes:true,attributeFilter:['hidden','class']});
  observer.observe(document.body,{attributes:true,attributeFilter:['class']});
  document.addEventListener('visibilitychange',reconcile);
  document.addEventListener('nuxel:lockscreen-shown',reconcile);
  document.addEventListener('nuxel:lockscreen-hidden',reconcile);
  reconcile();
})();
