(() => {
  const $ = (s) => document.querySelector(s);
  if (!$('#pet')) return;
  const lab = $('#base'),
    reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const pet = $('#pet'),
    wing = $('#wing'),
    kite = $('#kite'),
    jet = $('#jet'),
    canvas = $('#pet-dust') || $('canvas'),
    ctx = canvas.getContext('2d');
  const clamp = (n, a, b) => Math.max(a, Math.min(b, n)),
    now = () => performance.now() / 1000;
  let x,
    y,
    hx,
    hy,
    vx = 0,
    vy = 0,
    state,
    start,
    last = now(),
    id = null,
    dx,
    dy,
    historyPoints = [],
    dust = [],
    ax,
    ay,
    duration,
    frame;
  let activity = now(),
    near = -Infinity,
    mouseX = 0,
    walkAt,
    tailAt,
    side = -1;
  function enter(s) {
    delete pet.dataset.idle;
    delete pet.dataset.secret;
    secretUntil = 0;
    pet.style.pointerEvents = s === '离场' || s === '换落点' || s === '轻落' ? 'none' : '';
    pet.style.clipPath = '';
    if (s !== '轻跳' && s !== '着陆回弹') delete pet.dataset.thanks;
    if (s === '待机') {
      activity = now();
      near = -Infinity;
      walkAt = activity + 15;
      tailAt = activity + 2;
    }
    if (lab) document.body.classList.toggle('flying', s !== '待机' && s !== '着陆回弹');
    state = s;
    start = now();
    if (lab) $('output').textContent = '● ' + s;
    kite.style.display = s === '滑翔返航' ? 'block' : 'none';
    wing.style.display = s === '开伞下降' ? 'block' : 'none';
    jet.style.display = s === '喷射返航' ? 'block' : 'none';
    if (!frame) frame = requestAnimationFrame(tick);
  }
  let walkRange = 32;
  const divider = $('.hero__main');
  const research = $('#research .directions-grid');
  const backTop = $('[data-back-to-top]');
  let perch, settleTimer, portal;
  const windup = 0.085;
  const exitLine = () => clamp(innerHeight * 0.3, 160, 280);
  const settleDelay = 2500;
  // Only use structural edges with clear space around them.
  const edges = [...document.querySelectorAll('#about, #research, #github, #toolbox, #principles, #notes')];
  function edgeY(element) {
    if (element === divider) return element.closest('.hero').getBoundingClientRect().bottom;
    const box = element.getBoundingClientRect();
    return element === research ? box.top : box.bottom;
  }
  function landingSpot() {
    if (lab) return lab;
    const fits = (el) =>
      el && el.getClientRects().length && edgeY(el) >= exitLine() && edgeY(el) <= innerHeight - 12;
    // Don't make the cow change places for a small reading adjustment.
    if (perch !== backTop && fits(perch)) return perch;
    if (fits(divider)) return divider;
    if (fits(research)) return research;
    const edge = edges
      .filter(fits)
      .sort((a, b) => Math.abs(edgeY(a) - innerHeight * 0.68) - Math.abs(edgeY(b) - innerHeight * 0.68))[0];
    return edge || (backTop && !backTop.hidden ? backTop : null);
  }
  function placeHome(target = landingSpot()) {
    perch = target;
    pet.style.visibility = target ? 'visible' : 'hidden';
    if (!target) return;
    const box = target.getBoundingClientRect();
    if (lab) {
      hx = box.left + box.width / 2;
      hy = box.top + 2;
    } else if (target === backTop) {
      hx = box.left + box.width / 2;
      hy = box.top + 1;
      walkRange = 5;
    } else {
      const right = edges.includes(target) ? Math.min(innerWidth - 40, innerWidth / 2 + 520) : box.right;
      hx = Math.round(right - (target === research ? 58 : 90));
      hy = Math.round(edgeY(target)) + 1;
      walkRange = 16;
    }
  }
  function followAnchor(animate = false) {
    if (lab || pet.hidden || state !== '待机' || settleTimer) return;
    const previous = perch;
    const visible = pet.style.visibility !== 'hidden';
    placeHome();
    if (animate === true && perch && previous !== perch && !reduced.matches) {
      // Keep automatic hops local. Long flights across text are reserved for manual throws.
      const far = !visible || Math.hypot(hx - x, hy - y) > 280;
      ax = far ? hx + (perch === backTop ? -34 : 24) : x;
      ay = far ? hy + 42 : y;
      portal = far;
      duration = far ? 0.57 : 0.48;
      enter('换落点');
      if (far) pet.style.clipPath = 'inset(100%)';
      return;
    }
    x = hx;
    y = hy;
    if (reduced.matches) draw(0);
    else idleTick();
  }
  function park() {
    if (!backTop || backTop.hidden) return false;
    placeHome(backTop);
    x = hx;
    y = hy;
    draw(0);
    return true;
  }
  function onScroll() {
    if (pet.hidden || lab) return;
    clearTimeout(settleTimer);
    if (state === '换落点' || state === '轻落') {
      dust = [];
      perch = null;
      pet.style.visibility = 'hidden';
      enter('待机');
    }
    if (state === '待机') {
      const nextY = perch && perch !== backTop ? edgeY(perch) : null;
      // Hold the last visible position while the page continues scrolling underneath.
      if (nextY !== null && nextY < exitLine() && !reduced.matches && pet.style.visibility !== 'hidden') {
        ax = x;
        hy = y;
        enter('离场');
      } else if (perch && (perch !== backTop || !backTop.hidden)) {
        placeHome(perch);
        if (hy < 110 || hy > innerHeight) pet.style.visibility = 'hidden';
        x = hx;
        y = hy;
        if (reduced.matches) draw(0);
        else idleTick();
      } else pet.style.visibility = 'hidden';
      if (state === '待机' && pet.style.visibility === 'hidden') park();
    }
    settleTimer = setTimeout(() => {
      settleTimer = 0;
      const target = landingSpot();
      if (
        state === '待机' &&
        perch === backTop &&
        target &&
        target !== backTop &&
        !reduced.matches &&
        !backTop.hidden
      ) {
        ax = x;
        hy = y;
        enter('离场');
      } else followAnchor(true);
    }, settleDelay);
  }
  function reset() {
    hx = innerWidth - 38;
    hy = innerHeight - 57;
    placeHome();
    canvas.width = innerWidth;
    canvas.height = innerHeight;
    if (id !== null && pet.hasPointerCapture(id)) pet.releasePointerCapture(id);
    id = null;
    x = hx;
    y = hy;
    vx = vy = 0;
    dust = [];
    enter('待机');
    draw(0);
  }
  function sample(e) {
    const t = now(),
      px = x,
      py = y;
    x = clamp(e.clientX - dx, 40, innerWidth - 40);
    y = clamp(e.clientY - dy, 54, innerHeight - 2);
    historyPoints.push({ x, y, t });
    while (historyPoints.length > 1 && t - historyPoints[0].t > 0.13) historyPoints.shift();
    const a = historyPoints[0],
      dt = Math.max(0.016, t - a.t);
    vx = (x - a.x) / dt;
    vy = (y - a.y) / dt;
    if (px !== x || py !== y) draw(t - start);
  }
  pet.onpointerdown = (e) => {
    if (id !== null || e.button !== 0) return;
    id = e.pointerId;
    pet.setPointerCapture(id);
    dx = e.clientX - x;
    dy = e.clientY - y;
    historyPoints = [{ x, y, t: now() }];
    vx = vy = 0;
    enter('抓取');
  };
  pet.onpointermove = (e) => {
    if (id === e.pointerId) sample(e);
  };
  pet.onpointerup = (e) => {
    if (id !== e.pointerId) return;
    sample(e);
    id = null;
    if (reduced.matches) {
      reset();
      return;
    }
    const speed = Math.hypot(vx, vy);
    if (speed > 650) {
      const scale = Math.min(0.66, 1400 / speed);
      vx *= scale;
      vy *= scale;
      enter('惯性滑行');
    } else home();
  };
  pet.onlostpointercapture = pet.onpointercancel = (e) => {
    if (id === e.pointerId) {
      id = null;
      home();
    }
  };
  pet.onclick = (e) => {
    if (!reduced.matches && e.detail === 0 && state === '待机') {
      vx = 240;
      vy = -920;
      enter('惯性滑行');
    }
  };
  function home(fast = false) {
    if (!lab) {
      placeHome();
      pet.style.visibility = 'visible';
    }
    ax = x;
    ay = y;
    const distance = Math.hypot(hx - x, hy - y);
    // Choose the return path from the position after coasting.
    const height = hy - y,
      offset = Math.abs(hx - x);
    const levelBand = clamp(hy * 0.12, 36, 70);
    const horizontal = Math.abs(height) <= levelBand && offset >= Math.abs(height) * 1.4;
    const jump = distance < 72 || (height <= 0 && !horizontal);
    const descending = !jump && !horizontal;
    const chute = descending && !fast && offset <= clamp(height * 0.25, 48, 100);
    const glide = descending && !chute;
    duration = jump
      ? 0.38
      : chute
        ? clamp(distance / 210, 1.2, 3.5)
        : glide
          ? clamp(distance / 380, 0.85, 2.8)
          : clamp(distance / 690, 0.58, 1.5);
    enter(jump ? '轻跳' : chute ? '开伞下降' : glide ? '滑翔返航' : '喷射返航');
  }
  function puff(a, b) {
    dust.push({ x, y, vx: a, vy: b, life: 0.34 });
  }
  // Preserve the original sleeping sprite. Build airborne poses on the same pixel grid.
  const body = pet.querySelector('svg[width="78"]'),
    outline = body.querySelector('path');
  const sleeping = outline.getAttribute('d'),
    poses = new Map();
  body.style.overflow = 'visible';
  function pose(mode, beat) {
    const key = mode + beat;
    if (poses.has(key)) return poses.get(key);
    const pixels = new Set();
    const rect = (x, y, w, h, on = true) => {
      for (let i = x; i < x + w; i++)
        for (let j = y; j < y + h; j++) {
          const cell = 'M' + i + ' ' + j + 'h1v1h-1z';
          if (on) pixels.add(cell);
          else pixels.delete(cell);
        }
    };
    for (const [, a, b] of sleeping.matchAll(/M(\d+) (\d+)h1v1h-1z/g)) {
      if (+b <= 21) rect(+a, +b, 1, 1);
    }
    const tucked = mode === '喷射返航' || mode === '滑翔返航';
    const startled = mode === '抓取' || mode === '惯性滑行';
    for (const eye of [8, 18]) {
      rect(eye, 14, 4, 2);
      rect(eye + 1, 14, 2, startled ? 3 : 2, false);
    }
    // Alternate front and rear hooves, with legs trailing in flight.
    for (const [i, left] of [8, 15, 25, 31].entries()) {
      const lift = (beat + i) % 2;
      const length = tucked ? 1 + lift : startled ? 3 + lift * 3 : 4 + lift;
      const shift = tucked ? 2 + lift : lift ? 1 : -1;
      rect(left, 21, 3, length);
      rect(left + shift, 21 + length, 3, 2);
    }
    const d = [...pixels].join('');
    poses.set(key, d);
    return d;
  }
  let lastPose;
  // Keep the feet planted while the head lifts and the tail sweeps.
  function groundPose(rise, head, stride, wag, blink, mouth) {
    const key = [rise, head, stride, wag, blink, mouth].join('/');
    if (poses.has(key)) return poses.get(key);
    let d = '';
    function box(a, b, w, h) {
      d += 'M' + a + ' ' + b + 'h' + w + 'v' + h + 'h-' + w + 'z';
    }
    for (const [, a, b] of sleeping.matchAll(/M(\d+) (\d+)h1v1h-1z/g)) {
      const i = +a,
        j = +b;
      if (mouth && i >= 13 && i <= 15 && j >= 20 && j < 20 + mouth) continue;
      if (rise && j > 21) continue;
      if (j >= 14 && j <= 15 && [9, 10, 19, 20].includes(i) && (!blink || j === 15)) continue;
      const lift = i < 25 || j < 9 ? head : 0;
      box(i, j - rise - lift, 1, 1 + (j === 20 || (j === 15 && i < 7) ? lift : 0));
    }
    for (const i of [8, 18]) {
      for (let k = 0; k < 4; k++) if (k === 0 || k === 3) box(i + k, 14 - rise - head, 1, 2);
    }
    if (rise)
      for (const [i, l] of [8, 15, 25, 31].entries()) {
        const step = i % 2 ? stride : -stride;
        box(l, 21 - rise, 3, rise + 2);
        box(l + step, 23 - (step > 0 ? 1 : 0), 4, 2);
      }
    const tip = 16 - rise + wag * 2;
    for (let i = 0; i < 9; i++) box(34 + i, Math.round(14 - rise + ((tip - 14 + rise) * i) / 8), 2, 2);
    box(42, tip - 1, 3, 4);
    poses.set(key, d);
    return d;
  }
  let secretUntil = 0,
    nextChance = now() + 12;
  function idleTick() {
    if (
      pet.style.visibility === 'hidden' ||
      state !== '待机' ||
      document.hidden ||
      pet.hidden ||
      frame ||
      reduced.matches
    )
      return;
    const n = now(),
      asleep = n - activity >= 30,
      look = n - near < 1.8;
    if (n > walkAt + 3.2) {
      walkAt += Math.ceil((n - walkAt) / 15) * 15;
      side = -side;
    }
    if (n > tailAt + 1.1) tailAt = n + 3 + Math.random() * 3;
    const t = n - walkAt,
      walking = t >= 0 && t < 3.2 && !asleep;
    const quiet = !walking && !look && !asleep && !settleTimer && perch !== backTop;
    if (quiet && n >= nextChance) {
      nextChance = n + 12;
      if (Math.random() < 0.06) {
        pet.dataset.secret = ['peek', 'yawn', 'flower'][Math.floor(Math.random() * 3)];
        secretUntil = n + 2;
        nextChance = n + 90;
      }
    }
    if ((!quiet || n >= secretUntil) && pet.dataset.secret) delete pet.dataset.secret;
    const secret = pet.dataset.secret;
    const stretch = secret ? Math.sin((Math.PI * (secretUntil - n)) / 2) : 0;
    const wag = n >= tailAt && !asleep ? Math.round(2 * Math.sin((n - tailAt) * 12)) : 0;
    let rise = 0,
      stride = 0,
      right = false;
    x = hx;
    if (walking) {
      const f = Math.min(t, 3.2 - t);
      rise = Math.round(4 * clamp(f / 0.32, 0, 1));
      x += side * walkRange * clamp((f - 0.32) / 1.08, 0, 1);
      right = t < 1.6 ? side > 0 : side < 0;
      if (f > 0.32 && f < 1.4) stride = [0, 2, 0, -2][Math.floor((f - 0.32) * 8) % 4];
    }
    if (look) right = mouseX > x + 8;
    const mode = asleep ? '熟睡' : look ? '抬头看你' : walking ? '散步' : n >= tailAt ? '甩尾巴' : '待机';
    if (pet.dataset.idle !== mode) {
      pet.dataset.idle = mode;
      if (lab) $('output').textContent = '● ' + mode;
    }
    const head = look ? 3 : secret === 'peek' ? Math.round(stretch * 5) : 0;
    const mouth = secret === 'yawn' ? Math.round(stretch * 3) : 0;
    const d = asleep ? sleeping : groundPose(rise, head, stride, wag, mouth > 0 || n % 4.7 < 0.15, mouth);
    if (d !== lastPose) {
      outline.setAttribute('d', d);
      lastPose = d;
    }
    body.style.transform = 'scaleX(' + (right ? -1 : 1) + ')';
    pet.style.transform =
      'translate(' +
      (x - 39) +
      'px,' +
      (y - 52) +
      'px) scaleY(' +
      (1 + 0.022 * Math.sin(n * (asleep ? 1.8 : 3))) +
      ')';
    if (!lab) pet.style.transform += ' scale(.625)';
    if (lab) $('#meter').textContent = Math.round(Math.abs(x - hx)) + ' px';
  }
  window.addEventListener('pointermove', (e) => {
    activity = now();
    if (
      state === '待机' &&
      e.pointerType === 'mouse' &&
      Math.hypot(e.clientX - x, e.clientY - y + 26) < 120
    ) {
      near = activity;
      mouseX = e.clientX;
    }
  });
  if (!lab) {
    // React from the margin without moving over the link or taking focus.
    function notice(event) {
      const target = event.target.closest('.hero__ctas a, [data-back-to-top], [data-copy-email]');
      if (!target || pet.hidden || reduced.matches || state !== '待机') return;
      if (event.relatedTarget && target.contains(event.relatedTarget)) return;
      activity = near = tailAt = now();
      mouseX = target.getBoundingClientRect().left;
    }
    document.addEventListener('pointerover', notice);
    document.addEventListener('focusin', notice);
    pet.addEventListener('berry-copy', () => {
      if (pet.hidden || reduced.matches || state !== '待机') return;
      pet.dataset.thanks = '';
      home();
    });
  }
  for (const event of ['keydown', 'pointerdown', 'wheel'])
    window.addEventListener(event, () => (activity = now()));
  let idleTimer;
  function syncActivity() {
    clearInterval(idleTimer);
    clearTimeout(settleTimer);
    settleTimer = 0;
    if (pet.hidden || document.hidden) {
      cancelAnimationFrame(frame);
      frame = 0;
      id = null;
      dust = [];
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      return;
    }
    reset();
    if (!reduced.matches) idleTimer = setInterval(idleTick, 80);
  }
  new MutationObserver(syncActivity).observe(pet, { attributes: true, attributeFilter: ['hidden'] });
  document.addEventListener('visibilitychange', syncActivity);
  reduced.addEventListener('change', syncActivity);
  function animateCow(t) {
    const rest =
      state === '待机' || state === '着陆回弹' || state === '轻落' || (state === '换落点' && t < windup);
    const beat = Math.floor(t * ({ 抓取: 8, 惯性滑行: 12, 开伞下降: 3, 滑翔返航: 4 }[state] || 7)) % 2;
    const next = rest ? sleeping : pose(state, beat);
    if (next !== lastPose) {
      outline.setAttribute('d', next);
      lastPose = next;
    }
    const right = !rest && state !== '抓取' && (state === '惯性滑行' ? vx > 0 : ax < hx);
    body.style.transform = 'translateY(' + (rest ? 0 : -5) + 'px) scaleX(' + (right ? -1 : 1) + ')';
  }
  function draw(t) {
    animateCow(t);
    let sx = 1,
      sy = 1,
      rot = 0;
    if (state === '抓取') {
      sx = 0.92;
      sy = 1.13;
      rot = clamp(-vx / 6000, -0.24, 0.24) + 0.045 * Math.sin(t * 12);
    }
    if (state === '滑翔返航') {
      const u = Math.min(1, t / duration);
      rot = Math.sign(hx - ax) * 0.15 * Math.sin(Math.PI * u);
      kite.style.transform =
        'scale(' +
        Math.max(0, Math.min(1, t / 0.14, (y - 42) / 52, (x - 3) / 80, (innerWidth - x - 3) / 80)) +
        ')';
    }
    if (state === '开伞下降') {
      wing.style.transform =
        'scale(' +
        Math.max(0, Math.min(1, t / 0.18, (y - 40) / 84, (x - 4) / 60, (innerWidth - x - 4) / 60)) +
        ')';
      rot = 0.075 * Math.sin(t * 6);
    }
    if (state === '喷射返航') {
      rot = Math.sign(hx - ax) * 0.13;
      jet.style.transform =
        'rotate(' +
        (Math.atan2(hx - ax, ay - hy) - rot) +
        'rad) scaleY(' +
        (1 + 0.23 * Math.sin(t * 55)) +
        ')';
    }
    if (state === '换落点') {
      if (portal) {
        // Reveal only the part of the sprite above the portal's surface.
        const hidden = (y - hy) / 0.625;
        pet.style.clipPath = hidden > 0 ? 'inset(-24px -24px ' + hidden + 'px)' : '';
      }
      const compression =
        t < windup
          ? 0.12 * Math.sin((Math.PI * t) / windup)
          : -0.06 * Math.sin((Math.PI * (t - windup)) / duration);
      sx += compression;
      sy -= compression;
    }
    if (state === '轻落') {
      const bounce = 0.19 * Math.sin(31 * t) * Math.exp(-12 * t);
      sx += bounce;
      sy -= bounce;
    }
    if (state === '着陆回弹') {
      let a = 0.3 * Math.sin(t * 30) * Math.exp(-t * 9);
      sx += a;
      sy -= a;
    }
    pet.style.transform =
      'translate(' + (x - 39) + 'px,' + (y - 52) + 'px) rotate(' + rot + 'rad) scale(' + sx + ',' + sy + ')';
    if (!lab) pet.style.transform += ' scale(.625)';
    if (lab) $('#meter').textContent = Math.round(Math.hypot(x - hx, y - hy)) + ' px';
  }
  // Stepped rings share the particle canvas, outside the cow's clipping mask.
  function drawPortal(t) {
    const open = clamp(t / 0.13, 0, 1);
    const close = clamp((t - 0.32) / 0.23, 0, 1);
    const size = Math.sin(((open - close) * Math.PI) / 2);
    if (size <= 0) return;
    ctx.save();
    ctx.translate(Math.round(ax), Math.round(hy));
    const colors = getComputedStyle(document.body);
    function ring(width, height, color, alpha) {
      ctx.fillStyle = color;
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      for (let row = -height; row < height; row++) {
        const radius = Math.round(width * size * Math.sqrt(1 - ((row + 0.5) / height) ** 2));
        ctx.rect(-radius, row * 2, radius * 2, 2);
      }
      ctx.fill();
    }
    ring(32, 4, colors.getPropertyValue('--accent'), 0.2);
    ring(29, 3, colors.getPropertyValue('--accent'), 0.95);
    ring(24, 2, colors.getPropertyValue('--bg'), 1);
    ring(16, 1, colors.getPropertyValue('--accent-2'), 0.85);
    ctx.globalAlpha = size;
    for (let i = 0; i < 4; i++) {
      const angle = t * 8 + (i * Math.PI) / 2;
      ctx.fillRect(Math.round(30 * size * Math.cos(angle)), Math.round(7 * Math.sin(angle)) - 1, 3, 2);
    }
    ctx.restore();
  }
  function tick() {
    const n = now(),
      dt = Math.min(0.04, n - last),
      t = n - start;
    last = n;
    if (state === '离场') {
      const u = clamp((t - 0.1) / 0.25, 0, 1);
      y = hy + 44 * u * u * (3 - 2 * u) - 5 * Math.sin(Math.PI * u);
      pet.style.clipPath = 'inset(-24px -24px ' + Math.max(0, (y - hy) / 0.625) + 'px)';
      if (t >= 0.46) {
        perch = null;
        pet.style.visibility = 'hidden';
        enter('待机');
        if (settleTimer) park();
        else followAnchor(true);
      }
    } else if (state === '惯性滑行') {
      x += vx * dt;
      y += vy * dt;
      vy += 1050 * dt;
      if (x < 40 || x > innerWidth - 40) {
        vx *= -0.46;
        x = clamp(x, 40, innerWidth - 40);
      }
      if (y > innerHeight - 3) {
        y = innerHeight - 3;
        vy = -Math.abs(vy) * 0.4;
      }
      if (y < 54) {
        y = 54;
        home(true);
      } else if (t > 0.26) home(true);
    } else if (['换落点', '轻跳', '开伞下降', '滑翔返航', '喷射返航'].includes(state)) {
      const elapsed = state === '换落点' ? Math.max(0, t - windup) : t;
      const u = Math.min(1, elapsed / duration),
        arc = Math.sin(Math.PI * u),
        glide = state === '滑翔返航',
        chute = state === '开伞下降';
      const k = chute ? u : glide ? u * (1.35 - 0.35 * u) : u * u * (3 - 2 * u);
      x = ax + (hx - ax) * k + (chute ? Math.sin(4 * Math.PI * u) * arc * 9 : 0);
      // Rise vertically through the ring before moving towards the landing point.
      const emerging = state === '换落点' && portal;
      const rise = emerging ? 1 - (1 - u) ** 5 : k;
      y =
        ay +
        (hy - ay) * (glide ? u * (2 - u) : rise) -
        arc *
          (glide || chute
            ? 0
            : state === '换落点'
              ? portal
                ? 16
                : 23
              : state === '轻跳'
                ? Math.min(ay - 54, 32 + Math.max(0, ay - hy) * 0.5)
                : Math.min(70, ay - 54));
      if (state === '喷射返航')
        puff(((ax - hx) / duration) * 0.3 + Math.random() * 70 - 35, ((ay - hy) / duration) * 0.3 + 50);
      if (u === 1) {
        x = hx;
        y = hy;
        if (state === '换落点') {
          enter('轻落');
          // A small, symmetric puff at the hooves, without a trail.
          for (const direction of [-1, 1]) {
            for (let i = 0; i < 3; i++) {
              dust.push({
                x: x + direction * 14,
                y,
                vx: direction * (40 + 35 * i),
                vy: -74 + 11 * i,
                life: 0.23,
              });
            }
          }
        } else {
          enter('着陆回弹');
          for (let i = 0; i < 14; i++) puff((Math.random() - 0.5) * 350, -Math.random() * 120);
        }
      }
    } else if (state === '轻落' && t > 0.24) enter('待机');
    else if (state === '着陆回弹' && t > 0.36) enter('待机');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = getComputedStyle(document.body).getPropertyValue(lab ? '--pink' : '--accent');
    dust = dust.filter((p) => {
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.vy += 450 * dt;
      p.life -= dt;
      if (p.life <= 0) return false;
      ctx.globalAlpha = p.life / 0.34;
      const size = lab ? 4 : 2;
      ctx.fillRect(p.x, p.y - size, size, size);
      return true;
    });
    if (state === '离场') drawPortal((t * 0.55) / 0.46);
    if (state === '换落点' && portal) drawPortal(n - start);
    draw(n - start);
    frame = state === '待机' && !dust.length ? 0 : requestAnimationFrame(tick);
    if (!frame && !settleTimer) followAnchor();
  }
  if (lab)
    $('#theme').onclick = (e) =>
      (e.target.textContent = document.body.classList.toggle('dark') ? '浅色模式' : '深色模式');
  if (lab) $('#reset').onclick = reset;
  if (!lab) {
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('load', followAnchor);
    if (backTop)
      new MutationObserver(onScroll).observe(backTop, { attributes: true, attributeFilter: ['hidden'] });
    if (divider) new ResizeObserver(() => followAnchor()).observe(divider);
  }
  window.addEventListener('resize', syncActivity);
  syncActivity();
})();
