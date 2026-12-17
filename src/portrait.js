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
      image.style.opacity = '';
    });
  }

  function dissolve(from, to) {
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const width = canvas.width = card.clientWidth < 400 ? 64 : 100;
    const height = canvas.height = width * 1.25;
    function sample(image) {
      ctx.clearRect(0, 0, width, height);
      // Match the top-aligned cover crop in .portrait-stage.
      const scale = Math.max(width / image.naturalWidth, height / image.naturalHeight);
      const w = image.naturalWidth * scale;
      ctx.drawImage(image, (width - w) / 2, 0, w, image.naturalHeight * scale);
      return ctx.getImageData(0, 0, width, height).data;
    }
    const a = sample(from);
    const b = sample(to);
    const particles = [];
    for (let i = 0; i < a.length; i += 4) {
      const angle = Math.random() * Math.PI * 2;
      const r = width * (.03 + Math.random() * .21);
      particles.push({
        x: i / 4 % width, y: Math.floor(i / 4 / width),
        dx: Math.cos(angle) * r, dy: Math.sin(angle) * r
      });
    }
    const start = performance.now();
    function draw(now) {
      const t = Math.max(0, (now - start) / 850);
      if (t >= 1 || reduced.matches) return settle();
      const spread = Math.sin(t * Math.PI);
      const mix = t * t * (3 - 2 * t);
      const channel = i => Math.round(a[i] + (b[i] - a[i]) * mix);
      ctx.clearRect(0, 0, width, height);
      particles.forEach((p, index) => {
        const i = index * 4;
        ctx.globalAlpha = channel(i + 3) / 255;
        ctx.fillStyle = 'rgb(' + channel(i) + ',' + channel(i+1) + ',' + channel(i+2) + ')';
        ctx.fillRect(Math.round(p.x + spread*p.dx), Math.round(p.y + spread*p.dy), 1, 1);
      });
      from.style.opacity = Math.max(0, 1 - t * 3);
      to.style.opacity = Math.max(0, t * 3 - 2);
      canvas.style.opacity = Math.min(1, 4*t, 4*(1-t));
      frame = requestAnimationFrame(draw);
    }
    from.hidden = to.hidden = canvas.hidden = false;
    draw(start);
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
        try { dissolve(previous, target); } catch { settle(); }
      }
    });
  });
  card.querySelector('figcaption').hidden = false;
})();
