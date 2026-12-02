/* Goat Factor site script. Small on purpose: navigation, gentle reveals, video loading, forms, event hooks. */
(function () {
  var doc = document.documentElement;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var CFG = window.GF || {};

  // Analytics hook: sends events only if an analytics tool has been configured (see README). Never sends form contents.
  function track(name, props) {
    try {
      if (window.dataLayer) window.dataLayer.push(Object.assign({ event: name }, props || {}));
      if (window.plausible) window.plausible(name, { props: props || {} });
    } catch (e) {}
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest('[data-track]');
    if (a) track(a.getAttribute('data-track'), { page: location.pathname });
  });

  // Mobile menu
  var btn = document.querySelector('.menu-toggle');
  var menu = document.getElementById('menu');
  if (btn && menu) {
    btn.addEventListener('click', function () {
      var open = menu.classList.toggle('open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu.classList.contains('open')) { menu.classList.remove('open'); btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
    });
  }
  // Close other dropdowns when one opens
  var drops = document.querySelectorAll('.menu details');
  drops.forEach(function (d) {
    d.addEventListener('toggle', function () { if (d.open) drops.forEach(function (o) { if (o !== d) o.open = false; }); });
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.menu details')) drops.forEach(function (d) { d.open = false; }); });

  // Reveal on scroll (content is visible without JS or with reduced motion)
  if (!reduce && 'IntersectionObserver' in window) {
    var ro = new IntersectionObserver(function (es) { es.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); ro.unobserve(en.target); } }); }, { rootMargin: '0px 0px -8% 0px' });
    document.querySelectorAll('.reveal').forEach(function (el) { ro.observe(el); });
  } else {
    document.querySelectorAll('.reveal').forEach(function (el) { el.classList.add('in'); });
  }

  // Videos: nothing downloads until a video is near the screen. Muted loops play only while visible and the tab is active.
  var vids = Array.prototype.slice.call(document.querySelectorAll('video[data-src]'));
  function load(v) { if (!v.src) { v.src = v.getAttribute('data-src'); v.load(); } }
  function setBtn(v) { var b = v.parentNode.querySelector('.vid-btn'); if (b) b.textContent = v.paused ? 'Play' : 'Pause'; }
  vids.forEach(function (v) {
    var b = v.parentNode.querySelector('.vid-btn');
    if (b) b.addEventListener('click', function () {
      load(v);
      if (v.paused) { v.dataset.user = 'play'; var p = v.play(); if (p) p.catch(function () {}); track('video_play', { video: v.dataset.name || '' }); }
      else { v.dataset.user = 'pause'; v.pause(); }
      setBtn(v);
    });
    v.addEventListener('play', function () { setBtn(v); });
    if (!v.hasAttribute('data-autoplay')) {
      var marks = {};
      v.addEventListener('play', function () { if (!marks.s) { marks.s = 1; track('video_start', { video: v.dataset.name || '' }); } });
      v.addEventListener('timeupdate', function () {
        if (!v.duration) return;
        var pc = v.currentTime / v.duration * 100;
        [25, 50, 75].forEach(function (m) { if (pc >= m && !marks[m]) { marks[m] = 1; track('video_progress', { video: v.dataset.name || '', percent: m }); } });
      });
      v.addEventListener('ended', function () { track('video_complete', { video: v.dataset.name || '' }); });
    }
    v.addEventListener('pause', function () { setBtn(v); });
  });
  if ('IntersectionObserver' in window) {
    var vo = new IntersectionObserver(function (es) {
      es.forEach(function (en) {
        var v = en.target;
        if (en.isIntersecting) {
          load(v);
          if (v.hasAttribute('data-autoplay') && !reduce && v.dataset.user !== 'pause' && !document.hidden) { var p = v.play(); if (p) p.catch(function () {}); }
        } else if (!v.paused) { v.pause(); }
      });
    }, { rootMargin: '200px 0px' });
    vids.forEach(function (v) { vo.observe(v); });
  }
  document.addEventListener('visibilitychange', function () {
    vids.forEach(function (v) { if (document.hidden && !v.paused) { v.pause(); v.dataset.hiddenPause = '1'; } else if (!document.hidden && v.dataset.hiddenPause) { delete v.dataset.hiddenPause; var p = v.play(); if (p) p.catch(function () {}); } });
  });

  // Forms: only submit if an endpoint is configured. Never pretend success.
  document.querySelectorAll('form[data-gf-form]').forEach(function (f) {
    var status = f.querySelector('.form-status');
    var submit = f.querySelector('[type=submit]');
    function say(cls, msg) { status.className = 'form-status ' + cls; status.textContent = msg; status.hidden = false; }
    if (!CFG.formEndpoint) {
      submit.disabled = true;
      say('info', CFG.email ? 'Our form is not connected yet. Please email ' + CFG.email + ' instead.' : 'Our contact form is being connected. It will be available shortly.');
      return;
    }
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      var ok = true;
      f.querySelectorAll('[required]').forEach(function (el) {
        var bad = !el.value.trim() || (el.type === 'email' && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(el.value));
        el.setAttribute('aria-invalid', bad ? 'true' : 'false');
        var m = document.getElementById(el.id + '-err'); if (m) m.hidden = !bad;
        if (bad && ok) { el.focus(); ok = false; }
      });
      if (!ok) { say('bad', 'Please check the highlighted fields.'); return; }
      if (f.querySelector('.hp input').value) return; // spam trap
      submit.disabled = true; say('info', 'Sending…');
      var data = new FormData(f);
      if (CFG.formKey) data.append('access_key', CFG.formKey);
      fetch(CFG.formEndpoint, { method: 'POST', body: data, headers: { Accept: 'application/json' } })
        .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { return { ok: r.ok && j.success !== false }; }); })
        .then(function (res) {
          if (res.ok) { f.reset(); say('ok', 'Thanks. Your message was sent and we will reply within two working days.'); track('contact_submit', { form: f.getAttribute('data-gf-form') }); }
          else { say('bad', 'Sorry, your message did not send. Please try again in a moment.'); }
        })
        .catch(function () { say('bad', 'Sorry, your message did not send. Please check your connection and try again.'); })
        .finally(function () { submit.disabled = false; });
    });
  });
})();
