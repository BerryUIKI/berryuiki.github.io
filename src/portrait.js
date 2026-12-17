(() => {
  const card = document.querySelector('.about-portrait');
  if (!card) return;
  const images = card.querySelectorAll('img');
  const buttons = card.querySelectorAll('button');
  const canvas = card.querySelector('canvas');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let current = 0;
  let frame;
  let request = 0;

  function settle() {
    cancelAnimationFrame(frame);
    canvas.hidden = true;
    images.forEach((image, i) => {
      image.hidden = i !== current;
    });
  }

  // Keep the decoded destination visible behind a full-resolution snapshot.
  function dissolve(from, forward) {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const layer = document.createElement('canvas');
    const base = layer.getContext('2d', { willReadFrequently: true });
    if (!base) return;
    const dpr = Math.min(2, devicePixelRatio);
    const w = layer.width = canvas.width = Math.round(canvas.parentElement.clientWidth * dpr);
    const h = layer.height = canvas.height = Math.round(canvas.parentElement.clientHeight * dpr);
    if (!w || !h) return;
    const scale = Math.max(w / from.naturalWidth, h / from.naturalHeight);
    const sw = from.naturalWidth * scale;
    base.drawImage(from, (w - sw) / 2, 0, sw, from.naturalHeight * scale);

    // A rippled front releases neighboring pixels at slightly different times.
    const step = Math.ceil(4 * dpr);
    const colors = base.getImageData(0, 0, w, h).data;
    const cells = [];
    const sign = forward ? -1 : 1;
    for (let y = 0; y < h; y += step) {
      const ripple = 14 * Math.sin(10 * y / h) + 9 * Math.sin(23 * y / h);
      for (let x = 0; x < w; x += step) {
        const progress = forward ? x / w : 1 - x / w;
        const k = (y * w + x) * 4;
        cells.push({
          color: 'rgb(' + colors[k] + ',' + colors[k + 1] + ',' + colors[k + 2] + ')',
          x, y, at: 24 + 300 * progress + ripple + Math.random() * 40,
          drift: sign * dpr * (14 + Math.random() * 30),
          lift: dpr * (4 + Math.random() * 15),
          phase: Math.random() * Math.PI * 2
        });
      }
    }
    cells.sort((a, b) => a.at - b.at);
    let first = 0, next = 0;
    const start = performance.now();
    function draw(now) {
      const elapsed = Math.max(0, now - start);
      if (elapsed >= 520 || reduced.matches) return settle();
      while (next < cells.length && cells[next].at <= elapsed) {
        const cell = cells[next++];
        base.clearRect(cell.x, cell.y, step, step);
      }
      ctx.clearRect(0, 0, w, h);
      ctx.globalAlpha = 1;
      ctx.drawImage(layer, 0, 0);
      while (first < next && elapsed - cells[first].at >= 132) first++;
      for (let i = first; i < next; i++) {
        const c = cells[i];
        const t = (elapsed - c.at) / 132;
        const size = step * (1 - t * t);
        const dx = c.drift * t * (0.4 + 0.6 * t);
        const dy = -c.lift * t + step * Math.sin(c.phase + t * 4) * t;
        ctx.globalAlpha = 1 - t * t;
        ctx.fillStyle = c.color;
        ctx.fillRect(Math.round(c.x + dx), Math.round(c.y + dy), Math.ceil(size), Math.ceil(size));
      }
      frame = requestAnimationFrame(draw);
    }
    canvas.hidden = false;
    draw(start);
  }

  // Warm the second image as About approaches the viewport.
  if (window.IntersectionObserver) {
    const preload = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) return;
      images[1].loading = 'eager';
      preload.disconnect();
    }, { rootMargin: '240px' });
    preload.observe(card);
  }

  buttons.forEach((button, index) => {
    button.addEventListener('click', async () => {
      const token = ++request;
      settle();
      if (current === index) return;
      const target = images[index];
      target.loading = 'eager';
      try {
        await target.decode();
      } catch {
        if (!target.naturalWidth) return;
      }
      if (token !== request) return;
      const previous = images[current];
      current = index;
      buttons.forEach((item, i) => item.setAttribute('aria-pressed', String(i === index)));
      settle();
      if (!reduced.matches && previous.naturalWidth) {
        try { dissolve(previous, index === 1); } catch { settle(); }
      }
    });
  });
  card.querySelector('figcaption').hidden = false;
})();
