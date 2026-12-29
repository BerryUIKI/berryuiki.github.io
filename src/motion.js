// Pixel ribbons and edge lighting. No animation loop while idle or off screen.
(() => {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const fine = matchMedia('(hover: hover) and (pointer: fine)');
  const cards = document.querySelectorAll('main .card');
  let edgeFrame = 0;
  function resetEdges() {
    cancelAnimationFrame(edgeFrame);
    edgeFrame = 0;
    cards.forEach(card => card.removeAttribute('data-lit'));
  }
  document.addEventListener('pointermove', event => {
    if (edgeFrame || reduced.matches || !fine.matches || event.pointerType === 'touch') return;
    edgeFrame = requestAnimationFrame(() => {
      edgeFrame = 0;
      const boxes = Array.from(cards, card => card.getBoundingClientRect());
      cards.forEach((card, i) => {
        const rect = boxes[i];
        const x = event.clientX - rect.left, y = event.clientY - rect.top;
        const near = x > -60 && y > -60 && x < rect.width + 60 && y < rect.height + 60;
        card.toggleAttribute('data-lit', near);
        if (near) {
          card.style.setProperty('--edge-x', x + 'px');
          card.style.setProperty('--edge-y', y + 'px');
        }
      });
    });
  });
  document.documentElement.addEventListener('pointerleave', resetEdges);
  window.addEventListener('scroll', resetEdges, { passive: true });
  reduced.addEventListener('change', resetEdges);

  const hero = document.querySelector('.hero');
  const canvas = hero?.querySelector('.hero__flow');
  const ctx = canvas?.getContext('2d');
  if (!ctx || !window.ResizeObserver || !window.IntersectionObserver) return;
  const desktop = matchMedia('(min-width: 961px) and (pointer: fine)');
  let width, height, points, pink, mint;
  let visible = true, frame = 0, last = 0, phase = 0, remaining = 0;
  let x = 0, y = 0, strength = 0, inside = false, offset = 0;
  let targetX = 0, targetY = 0;

  function wake(duration) {
    remaining = desktop.matches ? Math.max(remaining, duration) : 0;
    if (!frame && visible && !document.hidden && !reduced.matches) {
      frame = requestAnimationFrame(draw);
    }
  }

  function resize() {
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    const constrained = !desktop.matches || navigator.hardwareConcurrency <= 4 || navigator.connection?.saveData;
    const scale = Math.min(devicePixelRatio, constrained ? 1 : 1.5);
    canvas.width = Math.round(width * scale);
    canvas.height = Math.round(height * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    const count = desktop.matches ? 2400 : 680;
    points = Array.from({ length: constrained ? count / 2 : count }, (_, i) => ({
      u: Math.random(), lane: Math.random() * 2 - 1,
      noise: (Math.random() + Math.random() - 1) * 0.09,
      size: Math.random() < 0.14 ? 2 : 1,
      opacity: 0.14 + Math.random() * 0.42, cool: i % 3 === 0
    }));
    wake(4200);
  }

  function colors() {
    const style = getComputedStyle(hero);
    pink = style.getPropertyValue('--accent').trim();
    mint = style.getPropertyValue('--accent-2').trim();
    wake(100);
  }

  function draw(now) {
    frame = 0;
    if (!visible || document.hidden || reduced.matches) { last = 0; return; }
    const dt = last ? Math.min(48, now - last) : 16;
    last = now;
    remaining -= dt;
    phase += dt * 0.00048 * Math.min(1, Math.max(0, remaining / 900));
    const ease = 1 - Math.exp(-dt / 85);
    x += (targetX - x) * ease;
    y += (targetY - y) * ease;
    strength += ((inside ? 1 : 0) - strength) * ease;
    ctx.clearRect(0, 0, width, height);
    for (const p of points) {
      const angle = p.u * 8 + phase + p.lane * 1.3;
      let px = width * p.u + 10 * Math.cos(angle);
      let py = height * (0.88 - p.u * 0.59 + 0.12 * Math.sin(angle)
        + p.lane * (0.11 + 0.06 * Math.cos(phase + p.u * 12)) + p.noise) + offset;
      const dx = x - px, dy = y - py;
      const pull = strength * Math.max(0, 1 - (dx * dx + dy * dy) / 25600) ** 2;
      px += dx * pull * 0.68;
      py += dy * pull * 0.68;
      ctx.globalAlpha = Math.min(0.95, p.opacity * (desktop.matches ? 0.16 + 0.84 * p.u : 0.48) + pull * 0.62);
      ctx.fillStyle = p.cool ? mint : pink;
      ctx.fillRect(Math.round(px), Math.round(py), p.size, p.size);
    }
    if (remaining > 0) wake(0);
    else last = 0;
  }

  function scroll() {
    if (!desktop.matches || !visible || reduced.matches) return;
    offset = desktop.matches ? Math.min(24, Math.max(0, -hero.getBoundingClientRect().top * 0.065)) : 0;
    hero.style.setProperty('--drift', offset / 3 + 'px');
    wake(80);
  }
  hero.addEventListener('pointermove', event => {
    if (!fine.matches || reduced.matches || event.pointerType === 'touch') return;
    const box = canvas.getBoundingClientRect();
    targetX = event.clientX - box.left;
    targetY = event.clientY - box.top;
    if (!inside) { x = targetX; y = targetY; }
    inside = true;
    wake(1600);
  });
  hero.addEventListener('pointerleave', () => { inside = false; wake(900); });
  window.addEventListener('scroll', () => {
    inside = false;
    if (strength > 0.01) wake(800);
    scroll();
  }, { passive: true });
  new ResizeObserver(() => { resize(); scroll(); }).observe(hero);
  new MutationObserver(colors).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (visible) { scroll(); wake(2400); }
  }).observe(hero);
  document.addEventListener('visibilitychange', () => wake(900));
  reduced.addEventListener('change', () => {
    inside = false;
    strength = 0;
    hero.style.removeProperty('--drift');
    resize();
    scroll();
  });
  colors();
  resize();
})();
