// Before / after slider on /why-us. Drag (mouse or finger) or use the arrow keys on the range input.
document.querySelectorAll('[data-diff-stage]').forEach(stage => {
  const range = stage.querySelector('[data-diff-range]');
  if (!range) return;
  const set = () => stage.style.setProperty('--pos', range.value + '%');
  const fromPointer = e => {
    const r = stage.getBoundingClientRect();
    range.value = Math.round(Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * 100);
    set();
  };
  let dragging = false;
  stage.addEventListener('pointerdown', e => { dragging = true; stage.setPointerCapture(e.pointerId); fromPointer(e); });
  stage.addEventListener('pointermove', e => { if (dragging) fromPointer(e); });
  const stop = () => { dragging = false; };
  stage.addEventListener('pointerup', stop);
  stage.addEventListener('pointercancel', stop);
  range.addEventListener('input', set);
  set();
});
