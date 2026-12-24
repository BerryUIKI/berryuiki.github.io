// BerryUIKI — Pixel Lab interactions: theme, sound, motion, demos, palette, terminal
(function () {
  function ready(fn) {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
    else fn();
  }
  function each(list, fn) {
    for (var i = 0; i < list.length; i++) fn(list[i], i);
  }
  ready(function () {
    var root = document.documentElement;
    var data = {};
    var dataEl = document.getElementById('site-i18n');
    if (dataEl) {
      try { data = JSON.parse(dataEl.textContent); } catch (e) { data = {}; }
    }
    var reduce = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };
    var fine = window.matchMedia ? window.matchMedia('(hover: hover) and (pointer: fine)') : { matches: false };
    var lang = root.lang || 'en';

    function store(key, value) {
      try { localStorage.setItem(key, value); } catch (e) {}
    }
    function load(key) {
      try { return localStorage.getItem(key); } catch (e) { return null; }
    }
    function formatNumber(value) {
      try { return new Intl.NumberFormat(lang).format(value); } catch (e) { return String(value); }
    }
    function hasAncestor(el, selector) {
      return !!(el && el.closest && el.closest(selector));
    }

    // ---------- Interaction sounds (opt-in, off by default) ----------
    var audioCtx = null;
    function soundOn() { return load('berry-sound') === 'on'; }
    function playTone(kind) {
      if (!soundOn()) return;
      try {
        var Ctor = window.AudioContext || window.webkitAudioContext;
        if (!Ctor) return;
        if (!audioCtx) audioCtx = new Ctor();
        if (audioCtx.state === 'suspended') audioCtx.resume();
        var osc = audioCtx.createOscillator();
        var gain = audioCtx.createGain();
        var now = audioCtx.currentTime;
        osc.type = 'square';
        osc.frequency.value = kind === 'open' ? 660 : (kind === 'toggle' ? 880 : 520);
        gain.gain.setValueAtTime(0.03, now);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.07);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now);
        osc.stop(now + 0.08);
      } catch (e) {}
    }

    // ---------- Theme (E8) ----------
    var themeMeta = document.querySelector('meta[name="theme-color"]');
    var themeButtons = document.querySelectorAll('[data-theme-toggle]');
    function currentTheme() { return root.getAttribute('data-theme') === 'light' ? 'light' : 'dark'; }
    function syncThemeButtons() {
      var theme = currentTheme();
      var tu = data.theme || {};
      each(themeButtons, function (btn) {
        btn.setAttribute('aria-label', tu.group || 'Theme');
        btn.title = theme === 'dark' ? (tu.toLight || 'Light') : (tu.toDark || 'Dark');
        btn.setAttribute('aria-pressed', theme === 'light' ? 'true' : 'false');
        btn.textContent = (tu.group || 'Theme') + ' · ' + (theme === 'light' ? '☀' : '☾');
      });
      if (themeMeta) themeMeta.setAttribute('content', theme === 'light' ? '#F5F1EA' : '#07080C');
    }
    function setTheme(theme) {
      root.setAttribute('data-theme', theme);
      store('berry-theme', theme);
      syncThemeButtons();
      playTone('toggle');
    }
    each(themeButtons, function (btn) {
      btn.addEventListener('click', function () { setTheme(currentTheme() === 'dark' ? 'light' : 'dark'); });
    });
    syncThemeButtons();

    // ---------- Sound toggle (E11) ----------
    var soundButtons = document.querySelectorAll('[data-sound-toggle]');
    function syncSoundButtons() {
      var on = soundOn();
      var su = data.sound || {};
      each(soundButtons, function (btn) {
        btn.setAttribute('aria-pressed', on ? 'true' : 'false');
        btn.setAttribute('aria-label', on ? (su.off || 'Sound off') : (su.on || 'Sound on'));
        btn.textContent = (su.label || 'Sound') + ' · ' + (on ? '♪' : '×');
      });
    }
    function toggleSound() {
      store('berry-sound', soundOn() ? 'off' : 'on');
      syncSoundButtons();
      if (soundOn()) playTone('open');
    }
    each(soundButtons, function (btn) {
      btn.addEventListener('click', toggleSound);
    });
    syncSoundButtons();
    document.addEventListener('click', function (event) {
      if (!soundOn()) return;
      if (hasAncestor(event.target, '[data-sound-toggle]')) return;
      if (hasAncestor(event.target, 'a, button, summary')) playTone('tap');
    });

    // ---------- Pixel pet (E10) ----------
    var petEl = document.querySelector('[data-pet]');
    var petButtons = document.querySelectorAll('[data-pet-toggle]');
    var petScreen = window.matchMedia('(orientation: landscape) and (min-width: 1280px)');
    petScreen.addEventListener('change', syncPet);
    function petVisible() { return load('berry-pet') !== 'hidden'; }
    function syncPet() {
      var visible = petVisible();
      var pu = data.pet || {};
      if (petEl) petEl.hidden = !visible || !petScreen.matches;
      each(petButtons, function (btn) {
        btn.hidden = !petScreen.matches;
        btn.setAttribute('aria-pressed', visible ? 'true' : 'false');
        btn.setAttribute('aria-label', visible ? (pu.hide || 'Hide pet') : (pu.show || 'Show pet'));
        btn.textContent = (pu.label || 'Pet') + ' · ' + (visible ? '●' : '○');
      });
    }
    function togglePet() {
      store('berry-pet', petVisible() ? 'hidden' : 'shown');
      syncPet();
    }
    each(petButtons, function (btn) {
      btn.addEventListener('click', togglePet);
    });
    syncPet();

    // ---------- Reading progress (E2) and back to top (E3) ----------
    var progressBar = document.querySelector('.scroll-progress');
    var progressFill = progressBar ? progressBar.querySelector('span') : null;
    var backTop = document.querySelector('[data-back-to-top]');
    var scrollHint = document.querySelector('[data-scroll-hint]');
    function toggleScrollHint() {
      if (!scrollHint) return;
      var hidden = window.scrollY > 80;
      scrollHint.classList.toggle('is-hidden', hidden);
      scrollHint.tabIndex = hidden ? -1 : 0;
      if (hidden) scrollHint.setAttribute('aria-hidden', 'true');
      else scrollHint.removeAttribute('aria-hidden');
    }
    function onScroll() {
      var doc = document.documentElement;
      var max = doc.scrollHeight - window.innerHeight;
      var ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
      if (progressFill) progressFill.style.transform = 'scaleX(' + ratio + ')';
      if (progressBar) progressBar.setAttribute('aria-valuenow', String(Math.round(ratio * 100)));
      if (backTop) backTop.hidden = window.scrollY < 480;
      toggleScrollHint();
    }
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    onScroll();
    if (backTop) {
      backTop.addEventListener('click', function () {
        window.scrollTo({ top: 0, behavior: reduce.matches ? 'auto' : 'smooth' });
        var target = document.querySelector('.hero__title') || document.querySelector('.global-nav__logo');
        if (target && target.focus) target.focus({ preventScroll: true });
      });
    }

    // ---------- Logo pixel heart (E6) ----------
    var logo = document.querySelector('.global-nav__logo');
    if (logo) {
      logo.addEventListener('click', function (event) {
        var heart = logo.querySelector('.logo-heart');
        if (heart) {
          heart.classList.remove('is-beating', 'is-static');
          void heart.offsetWidth;
          if (reduce.matches) {
            heart.classList.add('is-static');
            setTimeout(function () { heart.classList.remove('is-static'); }, 500);
          } else {
            heart.classList.add('is-beating');
          }
        }
        if (document.querySelector('.hero')) {
          event.preventDefault();
          window.scrollTo({ top: 0, behavior: reduce.matches ? 'auto' : 'smooth' });
        }
        playTone('tap');
      });
    }

    // ---------- Subtle tilt on fine pointers only ----------
    each(document.querySelectorAll('[data-tilt]'), function (el) {
      el.addEventListener('pointermove', function (event) {
        if (!fine.matches || reduce.matches || event.pointerType === 'touch') return;
        var box = el.getBoundingClientRect();
        if (!box.width || !box.height) return;
        var nx = (event.clientX - box.left) / box.width - 0.5;
        var ny = (event.clientY - box.top) / box.height - 0.5;
        el.style.setProperty('--ry', (nx * 6).toFixed(2) + 'deg');
        el.style.setProperty('--rx', (-ny * 6).toFixed(2) + 'deg');
        el.style.setProperty('--cx', (-nx * 8).toFixed(2) + 'px');
        el.style.setProperty('--cy', (-ny * 8).toFixed(2) + 'px');
      });
      el.addEventListener('pointerleave', function () {
        el.style.setProperty('--ry', '0deg');
        el.style.setProperty('--rx', '0deg');
        el.style.setProperty('--cx', '0px');
        el.style.setProperty('--cy', '0px');
      });
    });

    // ---------- Section reveal once (motion B) ----------
    var revealEls = document.querySelectorAll('[data-reveal]');
    if (revealEls.length && 'IntersectionObserver' in window && !reduce.matches) {
      var revealObs = new IntersectionObserver(function (entries) {
        each(entries, function (entry) {
          if (!entry.isIntersecting) return;
          var el = entry.target;
          revealObs.unobserve(el);
          if (!el.animate) return;
          var siblings = el.parentNode ? el.parentNode.children : [el];
          var order = Array.prototype.indexOf.call(siblings, el);
          var delay = Math.min(240, Math.max(0, order) * 70);
          el.animate([
            { opacity: 0, transform: 'translateY(14px)' },
            { opacity: 1, transform: 'translateY(0)' }
          ], { duration: 320, delay: delay, easing: 'cubic-bezier(.2,.7,.2,1)', fill: 'backwards' });
        });
      }, { threshold: 0.08, rootMargin: '0px 0px -8% 0px' });
      each(revealEls, function (el) { revealObs.observe(el); });
    }

    // ---------- Active section navigation ----------
    var navLinks = document.querySelectorAll('.global-nav__links a, .global-nav__mobile a');
    var watched = [];
    each(navLinks, function (link) {
      var href = link.getAttribute('href') || '';
      var hash = href.indexOf('#') !== -1 ? href.slice(href.indexOf('#') + 1) : '';
      if (!hash) return;
      var section = document.getElementById(hash);
      if (section && watched.indexOf(section) === -1) watched.push(section);
    });
    if (watched.length && 'IntersectionObserver' in window) {
      var navObs = new IntersectionObserver(function (entries) {
        each(entries, function (entry) {
          if (!entry.isIntersecting) return;
          var id = entry.target.id;
          each(navLinks, function (link) {
            var href = link.getAttribute('href') || '';
            if (href.indexOf('#' + id) !== -1) link.setAttribute('aria-current', 'location');
            else link.removeAttribute('aria-current');
          });
        });
      }, { rootMargin: '-45% 0px -50% 0px', threshold: 0 });
      each(watched, function (section) { navObs.observe(section); });
    }

    // ---------- Count-up totals on first view ----------
    var counters = document.querySelectorAll('.stat__num[data-count]');
    function animateCount(el) {
      var target = Number(el.getAttribute('data-count'));
      if (!isFinite(target)) return;
      var start = null;
      function step(now) {
        if (start === null) start = now;
        var t = Math.min(1, (now - start) / 700);
        var eased = 1 - Math.pow(1 - t, 3);
        el.textContent = formatNumber(Math.round(target * eased));
        if (t < 1) requestAnimationFrame(step);
        else el.textContent = formatNumber(target);
      }
      el.textContent = formatNumber(0);
      requestAnimationFrame(step);
    }
    if (counters.length && 'IntersectionObserver' in window && !reduce.matches) {
      var countObs = new IntersectionObserver(function (entries) {
        each(entries, function (entry) {
          if (!entry.isIntersecting) return;
          countObs.unobserve(entry.target);
          animateCount(entry.target);
        });
      }, { threshold: 0.4 });
      each(counters, function (el) { countObs.observe(el); });
    }

    // ---------- Contribution calendar: tooltip, keyboard, monthly totals ----------
    var heatWrap = document.querySelector('[data-heatmap]');
    if (heatWrap) {
      var rects = Array.prototype.slice.call(heatWrap.querySelectorAll('.github-activity__day'));
      var tooltip = heatWrap.querySelector('.github-activity__tooltip');
      var template = heatWrap.getAttribute('data-day-template') || '{date} · {count}';
      var activeIndex = -1;
      var scrollRegion = heatWrap.querySelector('.github-activity__scroll');
      function labelFor(rect) {
        return template.replace('{date}', rect.getAttribute('data-date')).replace('{count}', rect.getAttribute('data-count'));
      }
      function showDay(index) {
        if (index < 0 || index >= rects.length) return;
        activeIndex = index;
        var rect = rects[index];
        each(rects, function (item) { item.classList.toggle('is-active', item === rect); });
        if (!tooltip) return;
        tooltip.textContent = labelFor(rect);
        tooltip.hidden = false;
        var wr = heatWrap.getBoundingClientRect();
        var rr = rect.getBoundingClientRect();
        var tw = tooltip.offsetWidth;
        var th = tooltip.offsetHeight;
        var x = rr.left - wr.left + rr.width / 2 - tw / 2;
        x = Math.max(4, Math.min(Math.max(4, wr.width - tw - 4), x));
        var y = rr.top - wr.top - th - 6;
        if (y < 0) y = rr.bottom - wr.top + 6;
        tooltip.style.left = Math.round(x) + 'px';
        tooltip.style.top = Math.round(y) + 'px';
      }
      function hideDay() {
        activeIndex = -1;
        if (tooltip) tooltip.hidden = true;
        each(rects, function (item) { item.classList.remove('is-active'); });
      }
      each(rects, function (rect, index) {
        rect.addEventListener('pointerenter', function () { showDay(index); });
        rect.addEventListener('click', function () { showDay(index); });
      });
      heatWrap.addEventListener('pointerleave', function () {
        if (!scrollRegion || document.activeElement !== scrollRegion) hideDay();
      });
      if (scrollRegion) {
        scrollRegion.addEventListener('keydown', function (event) {
          if (!rects.length) return;
          var next = activeIndex < 0 ? rects.length - 1 : activeIndex;
          if (event.key === 'ArrowLeft') next = Math.max(0, next - 7);
          else if (event.key === 'ArrowRight') next = Math.min(rects.length - 1, next + 7);
          else if (event.key === 'ArrowUp') next = Math.max(0, next - 1);
          else if (event.key === 'ArrowDown') next = Math.min(rects.length - 1, next + 1);
          else if (event.key === 'Home') next = 0;
          else if (event.key === 'End') next = rects.length - 1;
          else if (event.key === 'Escape') { hideDay(); return; }
          else return;
          event.preventDefault();
          showDay(next);
        });
        scrollRegion.addEventListener('focus', function () {
          if (activeIndex < 0 && rects.length) showDay(rects.length - 1);
        });
        scrollRegion.addEventListener('blur', hideDay);
      }
      var monthButtons = document.querySelectorAll('.github-activity [data-month]');
      var monthStatus = document.querySelector('.github-activity [data-month-status]');
      var heat = data.heatmap || {};
      each(monthButtons, function (btn) {
        btn.addEventListener('click', function () {
          var month = Number(btn.getAttribute('data-month')) || 0;
          each(monthButtons, function (other) {
            other.setAttribute('aria-pressed', other === btn ? 'true' : 'false');
          });
          each(rects, function (rect) {
            var value = Number((rect.getAttribute('data-date') || '').split('-')[1]) || 0;
            rect.classList.toggle('is-muted', month !== 0 && value !== month);
          });
          if (!monthStatus) return;
          if (month === 0) {
            monthStatus.hidden = true;
            monthStatus.textContent = '';
          } else {
            var total = Number(btn.getAttribute('data-total')) || 0;
            monthStatus.hidden = false;
            monthStatus.textContent = (heat.monthTotal || '{month} · {total}').replace('{month}', (heat.months || [])[month - 1] || '').replace('{total}', formatNumber(total));
          }
        });
      });
    }

    // ---------- Research demo 1: mini writing workspace ----------
    each(document.querySelectorAll('[data-demo="writing"]'), function (demo) {
      var sample = demo.getAttribute('data-sample') || '';
      var docLabel = demo.getAttribute('data-doc-label') || 'Document';
      var dirtyLabel = demo.getAttribute('data-dirty-label') || '';
      var savedLabel = demo.getAttribute('data-saved-label') || '';
      var input = demo.querySelector('[data-writing-input]');
      var render = demo.querySelector('[data-writing-render]');
      var source = demo.querySelector('[data-writing-source]');
      var stateEl = demo.querySelector('[data-writing-state]');
      var tabs = demo.querySelectorAll('[data-writing-view]');
      var panes = demo.querySelectorAll('[data-writing-pane]');
      var views = ['reading', 'writing', 'source'];
      var text = sample;
      var saveTimer = null;
      function renderViews() {
        if (render) {
          render.textContent = '';
          var parts = text.split('\n');
          for (var i = 0; i < parts.length; i++) {
            var p = document.createElement('p');
            p.textContent = parts[i];
            render.appendChild(p);
          }
        }
        if (source) source.textContent = '# ' + docLabel + '\n\n' + text;
        if (input && input.value !== text) input.value = text;
      }
      function setState(saved) {
        if (stateEl) {
          stateEl.textContent = saved ? savedLabel : dirtyLabel;
          stateEl.setAttribute('data-state', saved ? 'saved' : 'dirty');
        }
      }
      function selectView(name, focusTab) {
        each(tabs, function (tab) {
          var on = tab.getAttribute('data-writing-view') === name;
          tab.setAttribute('aria-selected', on ? 'true' : 'false');
          tab.setAttribute('tabindex', on ? '0' : '-1');
          if (on && focusTab) tab.focus();
        });
        each(panes, function (pane) { pane.hidden = pane.getAttribute('data-writing-pane') !== name; });
        if (name === 'writing' && input && focusTab) input.focus();
      }
      each(tabs, function (tab) {
        tab.addEventListener('click', function () { selectView(tab.getAttribute('data-writing-view'), false); });
        tab.addEventListener('keydown', function (event) {
          var idx = views.indexOf(tab.getAttribute('data-writing-view'));
          if (event.key === 'ArrowRight') idx = (idx + 1) % views.length;
          else if (event.key === 'ArrowLeft') idx = (idx + views.length - 1) % views.length;
          else return;
          event.preventDefault();
          selectView(views[idx], true);
        });
      });
      if (input) {
        input.addEventListener('input', function () {
          text = input.value;
          renderViews();
          setState(false);
          if (saveTimer) clearTimeout(saveTimer);
          saveTimer = setTimeout(function () { setState(true); }, 700);
        });
      }
      var resetBtn = demo.querySelector('[data-demo-reset]');
      if (resetBtn) resetBtn.addEventListener('click', function () {
        if (saveTimer) clearTimeout(saveTimer);
        text = sample;
        renderViews();
        setState(true);
        selectView('reading', false);
      });
      renderViews();
      setState(true);
    });

    // ---------- Research demo 2: mini collection ----------
    each(document.querySelectorAll('[data-demo="collection"]'), function (demo) {
      var items = demo.querySelectorAll('[data-collection-item]');
      var filters = demo.querySelectorAll('[data-collection-filter]');
      var counter = demo.querySelector('[data-collection-counter]');
      var counterTemplate = demo.getAttribute('data-counter') || '{n} / {total}';
      var favButton = demo.querySelector('[data-collection-fav]');
      var favLabel = demo.querySelector('[data-collection-fav-label]');
      var heart = demo.querySelector('.collection__heart');
      var emptyEl = demo.querySelector('[data-collection-empty]');
      var favData = [];
      var filter = 'all';
      var current = 0;
      each(items, function () { favData.push(false); });
      function visibleIndexes() {
        var list = [];
        for (var k = 0; k < items.length; k++) if (filter === 'all' || favData[k]) list.push(k);
        return list;
      }
      function renderCollection() {
        var list = visibleIndexes();
        if (list.indexOf(current) === -1) current = list.length ? list[0] : -1;
        each(items, function (item, k) { item.hidden = k !== current; });
        if (emptyEl) emptyEl.hidden = list.length !== 0;
        if (counter) counter.textContent = counterTemplate.replace('{n}', String(list.length && current >= 0 ? list.indexOf(current) + 1 : 0)).replace('{total}', String(list.length));
        var fav = current >= 0 && favData[current];
        if (favButton) {
          favButton.setAttribute('aria-pressed', fav ? 'true' : 'false');
          favButton.disabled = current < 0;
        }
        if (favLabel) favLabel.textContent = fav ? demo.getAttribute('data-favorited-label') : demo.getAttribute('data-favorite-label');
        if (heart) heart.textContent = fav ? '♥' : '♡';
      }
      function stepCollection(dir) {
        var list = visibleIndexes();
        if (!list.length) return;
        var pos = list.indexOf(current);
        pos = (pos + dir + list.length) % list.length;
        current = list[pos];
        renderCollection();
      }
      each(filters, function (btn) {
        btn.addEventListener('click', function () {
          filter = btn.getAttribute('data-collection-filter');
          each(filters, function (other) { other.setAttribute('aria-pressed', other === btn ? 'true' : 'false'); });
          renderCollection();
        });
      });
      var prevBtn = demo.querySelector('[data-collection-prev]');
      var nextBtn = demo.querySelector('[data-collection-next]');
      if (prevBtn) prevBtn.addEventListener('click', function () { stepCollection(-1); });
      if (nextBtn) nextBtn.addEventListener('click', function () { stepCollection(1); });
      if (favButton) favButton.addEventListener('click', function () {
        if (current < 0) return;
        favData[current] = !favData[current];
        renderCollection();
      });
      var stage = demo.querySelector('[data-collection-stage]');
      if (stage) stage.addEventListener('keydown', function (event) {
        if (event.key === 'ArrowLeft') { event.preventDefault(); stepCollection(-1); }
        else if (event.key === 'ArrowRight') { event.preventDefault(); stepCollection(1); }
      });
      var resetBtn = demo.querySelector('[data-demo-reset]');
      if (resetBtn) resetBtn.addEventListener('click', function () {
        for (var k = 0; k < favData.length; k++) favData[k] = false;
        filter = 'all';
        current = 0;
        each(filters, function (btn) {
          btn.setAttribute('aria-pressed', btn.getAttribute('data-collection-filter') === 'all' ? 'true' : 'false');
        });
        renderCollection();
      });
      renderCollection();
    });

    // ---------- Research demo 3: mini agent workflow ----------
    each(document.querySelectorAll('[data-demo="agent"]'), function (demo) {
      var steps = demo.querySelectorAll('[data-agent-step]');
      var statusEl = demo.querySelector('[data-agent-status]');
      var noteEl = demo.querySelector('[data-agent-note]');
      var trace = demo.querySelector('.agent-trace');
      var runBtn = demo.querySelector('[data-agent-run]');
      var approveBtn = demo.querySelector('[data-agent-approve]');
      var rejectBtn = demo.querySelector('[data-agent-reject]');
      var timers = [];
      var state = 'ready';
      function clearTimers() {
        each(timers, function (id) { clearTimeout(id); });
        timers = [];
      }
      function setSteps(active, doneCount, blocked) {
        each(steps, function (step, i) {
          step.classList.toggle('is-active', i === active);
          step.classList.toggle('is-done', i < doneCount);
          step.classList.toggle('is-blocked', blocked && i === 2);
        });
      }
      function resetAgent() {
        clearTimers();
        state = 'ready';
        trace.hidden = true;
        noteEl.hidden = false;
        setSteps(-1, 0, false);
        if (statusEl) statusEl.textContent = demo.getAttribute('data-ready-label');
        if (noteEl) noteEl.textContent = '';
        if (runBtn) runBtn.disabled = false;
        if (approveBtn) approveBtn.disabled = true;
        if (rejectBtn) rejectBtn.disabled = true;
      }
      function pauseAgent() {
        state = 'paused';
        setSteps(2, 2, false);
        if (statusEl) statusEl.textContent = demo.getAttribute('data-paused-label');
        if (noteEl) noteEl.textContent = demo.getAttribute('data-waiting-label');
        if (approveBtn) approveBtn.disabled = false;
        if (rejectBtn) rejectBtn.disabled = false;
      }
      if (runBtn) runBtn.addEventListener('click', function () {
        if (state === 'running') return;
        resetAgent();
        state = 'running';
        runBtn.disabled = true;
        setSteps(0, 0, false);
        var delay = reduce.matches ? 0 : 420;
        timers.push(setTimeout(function () { setSteps(1, 1, false); }, delay));
        timers.push(setTimeout(function () { pauseAgent(); }, delay * 2));
      });
      function decide(approved) {
        if (state !== 'paused') return;
        state = approved ? 'approved' : 'rejected';
        noteEl.hidden = approved;
        trace.hidden = !approved;
        clearTimers();
        if (approveBtn) approveBtn.disabled = true;
        if (rejectBtn) rejectBtn.disabled = true;
        setSteps(-1, approved ? 3 : 2, !approved);
        var message = approved ? demo.getAttribute('data-approved-label') : demo.getAttribute('data-rejected-label');
        if (statusEl) statusEl.textContent = message;
        if (noteEl) noteEl.textContent = '';
        if (runBtn) runBtn.disabled = false;
      }
      if (approveBtn) approveBtn.addEventListener('click', function () { decide(true); });
      if (rejectBtn) rejectBtn.addEventListener('click', function () { decide(false); });
      var resetBtn = demo.querySelector('[data-demo-reset]');
      if (resetBtn) resetBtn.addEventListener('click', resetAgent);
      resetAgent();
    });

    // ---------- Copy email (E1) ----------
    each(document.querySelectorAll('[data-copy-email]'), function (btn) {
      btn.addEventListener('click', function () {
        var email = btn.getAttribute('data-copy-email') || '';
        var status = btn.parentNode ? btn.parentNode.querySelector('[data-copy-status]') : null;
        function report(ok) {
          if (ok && petEl) petEl.dispatchEvent(new Event('berry-copy'));
          if (!status) return;
          status.textContent = ok ? btn.getAttribute('data-copy-done') : btn.getAttribute('data-copy-failed');
          status.setAttribute('data-state', ok ? 'ok' : 'error');
          setTimeout(function () { status.textContent = ''; status.removeAttribute('data-state'); }, 2400);
        }
        function fallback() {
          try {
            var ta = document.createElement('textarea');
            ta.value = email;
            ta.setAttribute('readonly', '');
            ta.style.position = 'fixed';
            ta.style.opacity = '0';
            document.body.appendChild(ta);
            ta.select();
            var ok = document.execCommand('copy');
            document.body.removeChild(ta);
            report(ok);
          } catch (e) { report(false); }
        }
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(email).then(function () { report(true); }, fallback);
        } else fallback();
      });
    });

    // ---------- Command palette (E4) and hidden terminal (E9) ----------
    var palette = document.querySelector('[data-palette]');
    var terminalModal = document.querySelector('[data-terminal]');
    var paletteInput = palette ? palette.querySelector('[data-palette-input]') : null;
    var paletteList = palette ? palette.querySelector('[data-palette-list]') : null;
    var paletteEmpty = palette ? palette.querySelector('[data-palette-empty]') : null;
    var terminalInput = terminalModal ? terminalModal.querySelector('[data-terminal-input]') : null;
    var terminalLog = terminalModal ? terminalModal.querySelector('[data-terminal-log]') : null;
    var terminalForm = terminalModal ? terminalModal.querySelector('[data-terminal-form]') : null;
    var lastFocus = null;
    var paletteItems = [];
    function editableTarget(el) {
      if (!el) return false;
      var tag = el.tagName ? el.tagName.toLowerCase() : '';
      return tag === 'input' || tag === 'textarea' || tag === 'select' || el.isContentEditable === true;
    }
    function focusables(container) {
      return container.querySelectorAll('a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
    }
    function trapTab(container, event) {
      if (!container || event.key !== 'Tab') return;
      var list = focusables(container);
      if (!list.length) return;
      var first = list[0];
      var last = list[list.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    }
    function restoreFocus() {
      if (lastFocus && lastFocus !== document.body && lastFocus.isConnected) lastFocus.focus();
      else document.activeElement.blur();
    }
    function closePalette(restore) {
      if (!palette || palette.hidden) return;
      palette.hidden = true;
      if (restore) restoreFocus();
    }
    function closeTerminal(restore) {
      if (!terminalModal || terminalModal.hidden) return;
      stopLife();
      terminalModal.hidden = true;
      if (restore) restoreFocus();
    }
    window.berryCloseOverlays = function () {
      if (palette) palette.hidden = true;
      if (terminalModal) terminalModal.hidden = true;
    };

    function normalizeLanguageToken(value) {
      return String(value || '').replace(/^[\s"'`*\-]+/, '').replace(/[\s"'`*]+$/, '').toLowerCase();
    }
    var languageAliases = null;
    function findLocale(value) {
      var token = normalizeLanguageToken(value);
      if (!token) return null;
      if (!languageAliases) {
        languageAliases = {
          en: ['en', 'eng', 'english'],
          zh: ['zh', 'zh-cn', 'zh-hans', 'cn', 'chinese', '中文', '简体中文', '简中', '简体'],
          'zh-hant': ['zh-hant', 'zh-tw', 'zh-hk', 'tw', 'hk', 'traditional chinese', '繁體中文', '繁中', '繁體', '繁体中文'],
          ja: ['ja', 'jp', 'japanese', '日本語', '日语', '日語'],
          ko: ['ko', 'kr', 'korean', '한국어', '韩语', '韓語'],
          de: ['de', 'ger', 'german', 'deutsch', '德语', '德語'],
          fr: ['fr', 'fra', 'french', 'français', 'francais', '法语', '法語']
        };
        each(data.locales || [], function (loc) {
          var list = languageAliases[loc.code] || (languageAliases[loc.code] = []);
          each([loc.code, loc.path, loc.short, loc.label, loc.htmlLang], function (item) {
            var normalized = normalizeLanguageToken(item);
            if (normalized && list.indexOf(normalized) === -1) list.push(normalized);
          });
        });
      }
      for (var code in languageAliases) {
        if (Object.prototype.hasOwnProperty.call(languageAliases, code) && languageAliases[code].indexOf(token) !== -1) {
          for (var i = 0; i < (data.locales || []).length; i++) {
            if (data.locales[i].code === code) return data.locales[i];
          }
        }
      }
      return null;
    }
    function currentLocaleInfo() {
      var locales = data.locales || [];
      for (var i = 0; i < locales.length; i++) {
        if (locales[i].code === data.currentLocale) return locales[i];
      }
      return { code: data.currentLocale || 'en', label: data.lang || 'English' };
    }
    function languageMessage(key, fallback, replacements) {
      var text = (data.language && data.language[key]) || fallback;
      each(Object.keys(replacements || {}), function (name) {
        text = text.replace('{' + name + '}', replacements[name]);
      });
      return text;
    }
    function switchLocale(code) {
      var targetInfo = null;
      each(data.locales || [], function (loc) { if (loc.code === code) targetInfo = loc; });
      if (!targetInfo) return false;
      var target = (data.localePaths && data.localePaths[code]) || ('/' + targetInfo.path + '/');
      var hash = location.hash || '';
      if (hash && target.indexOf('#') === -1) target += hash;
      store('berry-lang', code);
      location.href = target;
      return true;
    }
    function executeLanguageCommand(raw) {
      var match = String(raw || '').trim().match(/^\/(?:lang|language)(?:\s+(.+))?$/i);
      if (!match) return null;
      var arg = (match[1] || '').trim();
      var usage = languageMessage('usage', 'Use /lang -en, /language -en, or /language -English.');
      var current = currentLocaleInfo();
      if (!arg) {
        return {
          handled: true,
          action: 'menu',
          switched: false,
          usage: usage,
          current: languageMessage('current', 'Current language: {language}', { language: current.label })
        };
      }
      var target = findLocale(arg);
      if (!target) {
        return {
          handled: true,
          error: true,
          switched: false,
          message: languageMessage('unknown', 'Unknown language: {lang}.', { lang: arg })
        };
      }
      var already = languageMessage('current', 'Current language: {language}', { language: target.label });
      if (target.code === data.currentLocale) {
        return { handled: true, switched: false, message: already };
      }
      switchLocale(target.code);
      return { handled: true, switched: true };
    }
    function openLanguageMenu() {
      var switcher = document.querySelector('.lang-switch');
      if (!switcher) return;
      switcher.open = true;
      var summary = switcher.querySelector('summary');
      if (summary) summary.focus();
    }
    function buildPalette() {
      paletteItems = [];
      var anchors = data.anchors || [];
      var navGroup = (data.palette && data.palette.navigate) || 'Navigate';
      var actGroup = (data.palette && data.palette.actions) || 'Actions';
      each(anchors, function (item) {
        paletteItems.push({
          command: item.id,
          group: navGroup,
          keywords: (document.getElementById(item.id) || {}).textContent,
          label: item.label,
          run: function () {
            var el = document.getElementById(item.id);
            if (!el) {
              location.href = data.home + '#' + item.id;
              return;
            }
            el.scrollIntoView({ behavior: reduce.matches ? 'auto' : 'smooth', block: 'start' });
            if (history.replaceState) history.replaceState(null, '', '#' + item.id);
          }
        });
      });
      var theme = currentTheme();
      paletteItems.push({ command: 'copy', group: actGroup, label: (data.copy && data.copy.label) || 'Copy email', run: function () {
        var btn = document.querySelector('[data-copy-email]');
        if (btn) btn.click();
      } });
      paletteItems.push({ command: 'theme', group: actGroup, label: theme === 'dark' ? ((data.theme && data.theme.toLight) || 'Light') : ((data.theme && data.theme.toDark) || 'Dark'), run: function () {
        setTheme(currentTheme() === 'dark' ? 'light' : 'dark');
      } });
      paletteItems.push({ command: 'sound', group: actGroup, label: soundOn() ? ((data.sound && data.sound.off) || 'Sound off') : ((data.sound && data.sound.on) || 'Sound on'), run: toggleSound });
      if (petScreen.matches) paletteItems.push({ command: 'pet', group: actGroup, label: petVisible() ? ((data.pet && data.pet.hide) || 'Hide pet') : ((data.pet && data.pet.show) || 'Show pet'), run: togglePet });
      paletteItems.push({ command: 'terminal', group: actGroup, label: (data.terminal && data.terminal.open) || 'Open terminal', run: function () { openTerminal(lastFocus); } });
      var languageLabel = (data.language && data.language.label) || 'Switch language';
      var languageUsage = (data.language && data.language.usage) || 'Use /lang -en or /language -English.';
      each(['lang', 'language'], function (command) {
        paletteItems.push({
          command: command,
          group: actGroup,
          label: languageLabel,
          keywords: languageUsage + ' locale language ' + (data.lang || ''),
          run: openLanguageMenu
        });
      });
    }
    // Both inputs use the same keyboard, pointer and prefix matching rules.
    function picker(input, list, empty, isTerminal) {
      var items = [];
      var matches = [];
      var index = 0;
      var notice = '';
      var emptyDefault = empty ? empty.textContent : '';
      function select(next) {
        index = next;
        each(list.children, function (option, i) {
          option.setAttribute('aria-selected', String(i === index));
        });
        var active = list.children[index];
        if (active) {
          input.setAttribute('aria-activedescendant', active.id);
          active.scrollIntoView({ block: 'nearest' });
        } else input.removeAttribute('aria-activedescendant');
      }
      function render() {
        var q = input.value.trim().toLowerCase();
        var slash = q.startsWith('/');
        var token = slash ? q.slice(1).split(/\s+/)[0] : '';
        matches = items.filter(function (item) {
          if (slash) return item.command.startsWith(token);
          if (!q) return !isTerminal;
          if (item.command === 'clear') return false;
          var label = item.command === 'help' ? '' : item.label;
          return [item.command, label, item.group, item.keywords].join(' ').toLowerCase().includes(q);
        });
        if (q && !slash) {
          function rank(item) {
            if (item.command === q) return 0;
            if (item.command.startsWith(q) || item.label.toLowerCase().includes(q)) return 1;
            return 2;
          }
          matches.sort(function (a, b) { return rank(a) - rank(b); });
        }
        list.textContent = '';
        each(matches, function (item, i) {
          var li = document.createElement('li');
          li.id = list.id + '-opt-' + i;
          li.className = 'palette__item';
          li.setAttribute('role', 'option');
          var name = document.createElement('span');
          name.className = 'palette__group';
          name.textContent = '/' + item.command;
          var label = document.createElement('span');
          label.className = 'palette__label';
          label.textContent = item.label;
          li.append(name, label);
          li.addEventListener('mousedown', function (event) { event.preventDefault(); });
          li.addEventListener('click', function () { choose(i); });
          li.addEventListener('pointermove', function () { if (index !== i) select(i); });
          list.appendChild(li);
        });
        if (empty) empty.textContent = notice || emptyDefault;
        list.hidden = !matches.length || !!notice;
        empty.hidden = notice ? false : (!q || !!matches.length);
        input.setAttribute('aria-expanded', String(!!matches.length && !notice));
        select(0);
      }
      function choose(i) {
        var item = matches[i];
        var raw = input.value.trim();
        var languageResult = executeLanguageCommand(raw);
        if (isTerminal) {
          if (languageResult) runCommand(raw);
          else if (item) runCommand('/' + item.command);
          else if (raw.startsWith('/')) runCommand(raw);
          else return;
          input.value = '';
          notice = '';
          render();
          input.focus();
          return;
        }
        if (languageResult) {
          if (languageResult.switched) {
            notice = '';
            closePalette(false);
            return;
          }
          if (languageResult.action === 'menu') {
            notice = '';
            closePalette(false);
            openLanguageMenu();
            return;
          }
          notice = languageResult.message || '';
          render();
          return;
        }
        if (item) {
          closePalette(true);
          item.run();
        }
      }
      input.addEventListener('input', function () {
        notice = '';
        render();
      });
      input.addEventListener('keydown', function (event) {
        if (event.isComposing || event.keyCode === 229) return;
        if (event.key === 'Enter') {
          event.preventDefault();
          choose(index);
        } else if (!notice && matches.length && (event.key === 'ArrowDown' || event.key === 'ArrowUp')) {
          event.preventDefault();
          select((index + (event.key === 'ArrowDown' ? 1 : -1) + matches.length) % matches.length);
        }
      });
      if (isTerminal) terminalForm.addEventListener('submit', function (event) {
        event.preventDefault();
        choose(index);
      });
      return function (choices, initial) {
        items = choices;
        input.value = initial || '';
        notice = '';
        input.focus();
        render();
      };
    }
    var showPalette = paletteInput && picker(paletteInput, paletteList, paletteEmpty, false);
    var showTerminal = terminalInput && picker(terminalInput, document.getElementById('terminal-list'),
      terminalModal.querySelector('[data-terminal-empty]'), true);

    function openPalette(opener, initial) {
      if (!palette) return;
      if (window.berryCloseOverlays) window.berryCloseOverlays();
      if (window.berryCloseMenus) window.berryCloseMenus();
      lastFocus = opener || document.activeElement;
      buildPalette();
      palette.hidden = false;
      showPalette(paletteItems, initial);
    }

    function terminalPrint(text, cls) {
      if (!terminalLog) return;
      var line = document.createElement('div');
      line.className = 'terminal__line' + (cls ? ' ' + cls : '');
      line.textContent = text;
      terminalLog.appendChild(line);
      terminalLog.scrollTop = terminalLog.scrollHeight;
    }
    // A small toroidal Life board. Run /life again for a fresh seed.
    var lifeTimer;
    function stopLife() {
      clearInterval(lifeTimer);
    }
    function playLife() {
      stopLife();
      var board = document.createElement('canvas');
      board.className = 'terminal__life';
      board.setAttribute('role', 'img');
      board.setAttribute('aria-label', data.terminal.life);
      var w = board.width = 80;
      var h = board.height = 26;
      var ctx = board.getContext('2d');
      if (!ctx) return;
      var cells = Uint8Array.from({ length: w * h }, function () { return Math.random() < 0.26; });
      var generation = 0;
      function advance() {
        if (terminalModal.hidden || !board.isConnected || reduce.matches) return stopLife();
        if (document.hidden) return;
        var next = new Uint8Array(cells.length);
        ctx.clearRect(0, 0, w, h);
        for (var y = 0; y < h; y++) {
          for (var x = 0; x < w; x++) {
            var i = y * w + x;
            var count = -cells[i];
            for (var dy = -1; dy <= 1; dy++) {
              for (var dx = -1; dx <= 1; dx++) {
                count += cells[((y + dy + h) % h) * w + (x + dx + w) % w];
              }
            }
            next[i] = count === 3 || (cells[i] && count === 2);
            if (next[i]) {
              ctx.fillStyle = cells[i] ? '#49e0c2' : '#ff5fa2';
              ctx.fillRect(x, y, 1, 1);
            }
          }
        }
        cells = next;
        if (++generation >= 30) stopLife();
      }
      terminalLog.appendChild(board);
      terminalLog.scrollTop = terminalLog.scrollHeight;
      if (reduce.matches) {
        ctx.fillStyle = '#49e0c2';
        cells.forEach(function (cell, i) { if (cell) ctx.fillRect(i % w, Math.floor(i / w), 1, 1); });
      } else {
        advance();
        lifeTimer = setInterval(advance, 150);
      }
    }

    function runCommand(raw) {
      var cmd = String(raw || '').trim();
      if (!cmd) return;
      terminalPrint('$ ' + cmd, 'terminal__line--cmd');
      var key = cmd.slice(1).toLowerCase();
      var tdata = data.terminal || {};
      var outputs = tdata.outputs || {};
      stopLife();
      var languageResult = executeLanguageCommand(cmd);
      if (languageResult) {
        if (languageResult.switched) return;
        if (languageResult.action === 'menu') {
          terminalPrint(languageResult.current, 'terminal__line--out');
          terminalPrint(languageResult.usage, 'terminal__line--hint');
          return;
        }
        terminalPrint(languageResult.message, languageResult.error ? 'terminal__line--error' : 'terminal__line--out');
        return;
      }
      if (key === 'life') return playLife();
      if (key === 'clear') {
        if (terminalLog) terminalLog.textContent = '';
        return;
      }
      if (Object.prototype.hasOwnProperty.call(outputs, key)) {
        terminalPrint(outputs[key], 'terminal__line--out');
        return;
      }
      terminalPrint(String(tdata.unknown || '{cmd}').replace('{cmd}', cmd), 'terminal__line--error');
    }
    function openTerminal(opener) {
      if (!terminalModal) return;
      if (window.berryCloseOverlays) window.berryCloseOverlays();
      if (window.berryCloseMenus) window.berryCloseMenus();
      lastFocus = opener || document.activeElement;
      terminalModal.hidden = false;
      if (terminalLog && !terminalLog.hasChildNodes()) {
        terminalPrint(data.title || 'BerryUIKI', 'terminal__line--out');
        terminalPrint((data.terminal && data.terminal.hint) || 'help', 'terminal__line--hint');
      }
      var outputs = data.terminal.outputs;
      var choices = Object.keys(outputs).map(function (key) {
        return { command: key, label: outputs[key] };
      });
      choices.push({ command: 'life', label: data.terminal.life });
      var languageUsage = (data.language && data.language.usage) || 'Use /lang -en or /language -English.';
      choices.push({ command: 'lang', label: languageUsage });
      choices.push({ command: 'language', label: languageUsage });
      choices.push({ command: 'clear', label: data.terminal.clear });
      showTerminal(choices);
    }

    each(document.querySelectorAll('[data-open-palette]'), function (btn) {
      btn.addEventListener('click', function () { openPalette(btn); });
    });
    each(document.querySelectorAll('[data-open-terminal]'), function (btn) {
      btn.addEventListener('click', function () { openTerminal(btn); });
    });
    each(document.querySelectorAll('[data-terminal-close]'), function (btn) {
      btn.addEventListener('click', function () { closeTerminal(true); });
    });
    if (palette) palette.addEventListener('mousedown', function (event) { if (event.target === palette) closePalette(true); });
    if (terminalModal) terminalModal.addEventListener('mousedown', function (event) { if (event.target === terminalModal) closeTerminal(true); });
    document.addEventListener('keydown', function (event) {
      if (event.defaultPrevented || event.isComposing || event.keyCode === 229) return;
      if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey &&
          !editableTarget(event.target) && palette && palette.hidden && (!terminalModal || terminalModal.hidden)) {
        event.preventDefault();
        openPalette(document.activeElement, '/');
        return;
      }
      if ((event.ctrlKey || event.metaKey) && !event.altKey && (event.key === 'k' || event.key === 'K')) {
        if (terminalModal && !terminalModal.hidden) return;
        var paletteOpen = palette && !palette.hidden;
        if (editableTarget(event.target) && !paletteOpen) return;
        event.preventDefault();
        if (paletteOpen) closePalette(true);
        else openPalette(document.activeElement);
        return;
      }
      if (event.key === 'Escape') {
        if (palette && !palette.hidden) { event.preventDefault(); closePalette(true); }
        if (terminalModal && !terminalModal.hidden) { event.preventDefault(); closeTerminal(true); }
      }
      if (palette && !palette.hidden) trapTab(palette.querySelector('.palette'), event);
      if (terminalModal && !terminalModal.hidden) trapTab(terminalModal.querySelector('.terminal'), event);
    });

    // ---------- Toolbox inventory: one open item per column ----------
    each(document.querySelectorAll('.slot'), function (slot) {
      var items = slot.querySelectorAll('details.item');
      each(items, function (item) {
        item.addEventListener('toggle', function () {
          if (!item.open) return;
          each(items, function (other) { if (other !== item) other.open = false; });
        });
      });
    });
  });
})();
