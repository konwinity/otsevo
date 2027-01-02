/* Guest landing decoration: a "sieve" (canvas 2D, no libraries).
   Grey circles (noise) hit the dashed line, squash, bounce low and break into fading dots — they never get below it.
   Red squares (facts) slow down, pass through with a short flash, calm their spin and sink, fading at the bottom.
   3 depth layers, object pools, delta time, DPR ≤ 2, pauses off-screen / in hidden tabs, static frame under
   prefers-reduced-motion, mouse-only deflection (off on touch). Runs only for guests (html.gated) and tears down
   (listeners, observers, loop) when the visitor signs in. */
(function () {
  'use strict';

  var CONFIG = {
    count: { desktop: 70, mobile: 30 },        // particles on screen
    squareShare: 0.15,                          // share of squares (facts)
    gravity: 60,                                // px/s², gentle acceleration
    startSpeed: [18, 34],                       // px/s when a particle appears
    maxSpeed: 120,                              // px/s, fall speed cap for the near layer
    drift: { amp: 9, freq: [0.35, 0.9] },       // side drift: sum of two sines, px/s
    layers: [                                   // far → near: smaller, dimmer, slower → bigger, brighter, faster
      { scale: 0.55, alpha: 0.35, speed: 0.55, share: 0.35 },
      { scale: 0.8, alpha: 0.6, speed: 0.8, share: 0.35 },
      { scale: 1.0, alpha: 0.95, speed: 1.0, share: 0.30 }
    ],
    circleR: [2, 3.4],                          // circle radius, px (near layer)
    squareHalf: [3.2, 4.4],                     // half of a square side, px (near layer)
    lineY: 0.58,                                // line position, share of the canvas height
    dash: { len: 7, gap: 5, width: 2, dent: [2, 4], spring: 260, damping: 14, tintMs: 300 },
    bounce: 0.28,                               // circle rebound (share of impact speed)
    squashMs: 110,
    fragments: { count: [3, 5], lifeMs: [400, 600], speed: [25, 60], size: [0.7, 1.3], gravity: 120 },
    square: { slow: 0.3, flashMs: 180, trail: 6, trailStepMs: 16, calm: 3.5, afterSpeed: 55 },
    fadeInMs: 350,
    fadeBottom: 26,                             // px above the bottom edge where squares fade out
    cursor: { radius: 100, force: 900 },
    colors: {                                   // accent comes from the site theme (--accent-strong), these are fallbacks
      dark: { noise: ['#55555b', '#85858b', '#b3adb0'], line: '#6a6a70', accent: '#E0245E' },
      light: { noise: ['#cbc5c7', '#a09a9d', '#6f6a6d'], line: '#a8a2a5', accent: '#C3073F' }
    },
    maxDt: 0.05,                                // s; no jump after returning to the tab
    dprMax: 2,
    pool: { particles: 90, fragments: 160 },
    inset: 10                                   // px kept clear along the side edges (the canvas has a frame)
  };

  var TAU = Math.PI * 2;
  var root = document.documentElement;
  var still = matchMedia('(prefers-reduced-motion: reduce)');
  var coarse = matchMedia('(pointer: coarse)');
  var cv, ctx, host, glow, glowCtx, pal;
  var W = 0, H = 0, dpr = 1, lineY = 0, target = 0, active = 0, spawnGap = 0.05, spawnT = 0, seq = Math.random(), time = 0;
  var raf = 0, last = 0, visible = true, alive = false;
  var P = [], F = [], D = [], mouse = { x: 0, y: 0, on: false };
  var offs = [], ro = null, io = null, mo = null;

  function rand(a, b) { return a + Math.random() * (b - a); }
  function gated() { return root.classList.contains('gated'); }
  function on(t, ev, fn, opt) { t.addEventListener(ev, fn, opt); offs.push(function () { t.removeEventListener(ev, fn, opt); }); }

  for (var i = 0; i < CONFIG.pool.particles; i++) P.push({ on: false, tx: new Float32Array(CONFIG.square.trail), ty: new Float32Array(CONFIG.square.trail) });
  for (i = 0; i < CONFIG.pool.fragments; i++) F.push({ on: false });

  // ---------------------------------------------------------------- colours + glow sprite (no shadowBlur per particle)
  function colors() {
    var dark = root.getAttribute('data-theme') === 'dark';
    var base = dark ? CONFIG.colors.dark : CONFIG.colors.light;
    var acc = getComputedStyle(root).getPropertyValue('--accent-strong').trim() || base.accent;
    pal = { noise: base.noise, line: base.line, accent: acc };
    if (!glow) { glow = document.createElement('canvas'); glow.width = glow.height = 64; glowCtx = glow.getContext('2d'); }
    glowCtx.clearRect(0, 0, 64, 64);
    glowCtx.fillStyle = acc;                     // the browser normalises any colour to #rrggbb here
    var hex = glowCtx.fillStyle, r = 224, g = 36, b = 94;
    if (/^#[0-9a-f]{6}$/i.test(hex)) { r = parseInt(hex.slice(1, 3), 16); g = parseInt(hex.slice(3, 5), 16); b = parseInt(hex.slice(5, 7), 16); }
    var gr = glowCtx.createRadialGradient(32, 32, 0, 32, 32, 32);
    gr.addColorStop(0, 'rgba(' + r + ',' + g + ',' + b + ',0.55)');
    gr.addColorStop(0.4, 'rgba(' + r + ',' + g + ',' + b + ',0.18)');
    gr.addColorStop(1, 'rgba(' + r + ',' + g + ',' + b + ',0)');
    glowCtx.fillStyle = gr; glowCtx.fillRect(0, 0, 64, 64);
  }

  // ---------------------------------------------------------------- pools
  function take(arr) { for (var k = 0; k < arr.length; k++) if (!arr[k].on) return arr[k]; return null; }

  function pickLayer() {
    var u = Math.random(), L = CONFIG.layers;
    return u < L[0].share ? 0 : u < L[0].share + L[1].share ? 1 : 2;
  }

  function spawn(y) {
    var p = take(P); if (!p) return null;
    seq = (seq + 0.6180339887) % 1;              // golden-ratio sequence: even spread across the width, no clumps
    var jitter = (Math.random() - 0.5) / Math.max(8, target);
    var L = pickLayer(), ly = CONFIG.layers[L];
    p.on = true; active++;
    p.sq = Math.random() < CONFIG.squareShare; p.L = L;
    p.size = (p.sq ? rand(CONFIG.squareHalf[0], CONFIG.squareHalf[1]) : rand(CONFIG.circleR[0], CONFIG.circleR[1])) * ly.scale;
    var pad = CONFIG.inset;
    p.x = Math.min(W - pad, Math.max(pad, pad + (seq + jitter) * (W - pad * 2)));
    p.y = y == null ? -p.size - rand(0, 24) : y;
    p.vy = rand(CONFIG.startSpeed[0], CONFIG.startSpeed[1]) * ly.speed;
    p.px = 0; p.py = 0; p.ph = Math.random() * 100;
    p.rot = Math.random() * TAU; p.vr = (Math.random() - 0.5) * 2.4;
    p.st = 0;                                    // 0 falling, 1 bounced (circle), 2 passing the line, 3 below (square)
    p.sqz = 0; p.flash = 0; p.a = 1; p.age = y == null ? 0 : 1; p.tn = 0; p.ti = 0; p.tacc = 0;
    return p;
  }
  function kill(p) { p.on = false; active--; }

  function burst(p) {
    var ly = CONFIG.layers[p.L], fc = CONFIG.fragments;
    var n = Math.round(rand(fc.count[0], fc.count[1]));
    for (var k = 0; k < n; k++) {
      var f = take(F); if (!f) return;
      var ang = -Math.PI / 2 + (Math.random() - 0.5) * 2.4, sp = rand(fc.speed[0], fc.speed[1]) * (0.6 + 0.4 * ly.scale);
      f.on = true; f.L = p.L; f.x = p.x; f.y = lineY - 1;
      f.vx = Math.cos(ang) * sp; f.vy = Math.sin(ang) * sp;
      f.life = 0; f.max = rand(fc.lifeMs[0], fc.lifeMs[1]) / 1000;
      f.s = Math.max(0.6, rand(fc.size[0], fc.size[1]) * ly.scale);
    }
  }

  // ---------------------------------------------------------------- line
  function buildLine() {
    var step = CONFIG.dash.len + CONFIG.dash.gap, n = Math.max(1, Math.floor((W - CONFIG.inset * 2 + CONFIG.dash.gap) / step));
    D.length = 0;
    for (var k = 0; k < n; k++) D.push({ o: 0, v: 0, tint: 0 });
  }
  function dent(x, L) {
    var dc = CONFIG.dash, idx = Math.floor((x - CONFIG.inset) / (dc.len + dc.gap));
    var amp = rand(dc.dent[0], dc.dent[1]) * (0.6 + 0.4 * CONFIG.layers[L].scale);
    for (var k = -2; k <= 2; k++) {
      var d = D[idx + k]; if (!d) continue;
      var w = k === 0 ? 1 : Math.abs(k) === 1 ? 0.55 : 0.2;
      d.o = Math.min(dc.dent[1], d.o + amp * w);
    }
  }
  function tint(x) {
    var dc = CONFIG.dash, idx = Math.floor((x - CONFIG.inset) / (dc.len + dc.gap));
    for (var k = -2; k <= 2; k++) if (D[idx + k]) D[idx + k].tint = dc.tintMs / 1000;
  }

  // ---------------------------------------------------------------- simulation
  function update(dt) {
    time += dt;
    var dc = CONFIG.dash, sc = CONFIG.square, R = CONFIG.cursor.radius, R2 = R * R;
    var f0 = CONFIG.drift.freq[0], f1 = CONFIG.drift.freq[1], damp = Math.exp(-4 * dt);

    spawnT -= dt;
    if (active < target && spawnT <= 0) { spawn(); spawnT = spawnGap; }

    for (var k = 0; k < D.length; k++) {         // springy dashes
      var d = D[k];
      d.v += (-dc.spring * d.o - dc.damping * d.v) * dt; d.o += d.v * dt;
      if (d.tint > 0) d.tint = Math.max(0, d.tint - dt);
    }

    for (k = 0; k < P.length; k++) {
      var p = P[k]; if (!p.on) continue;
      var ly = CONFIG.layers[p.L];
      p.age += dt;
      var drift = CONFIG.drift.amp * ly.speed * (Math.sin(time * f0 + p.ph) + 0.5 * Math.sin(time * f1 + p.ph * 1.7));
      if (mouse.on) {
        var dx = p.x - mouse.x, dy = p.y - mouse.y, d2 = dx * dx + dy * dy;
        if (d2 < R2 && d2 > 1) {
          var dist = Math.sqrt(d2), force = (1 - dist / R) * CONFIG.cursor.force * dt * (0.5 + 0.5 * ly.scale);
          p.px += dx / dist * force; p.py += dy / dist * force * 0.5;
        }
      }
      p.px *= damp; p.py *= damp;

      var g = CONFIG.gravity * ly.speed;
      if (p.st === 2) p.vy += g * 0.5 * dt;
      else if (p.st === 3) { p.vy += (sc.afterSpeed * ly.speed - p.vy) * Math.min(1, 2 * dt); p.vr *= Math.exp(-sc.calm * dt); }
      else p.vy = Math.min(p.vy + g * dt, CONFIG.maxSpeed * ly.speed);

      p.x += (drift + p.px) * dt; p.y += (p.vy + p.py) * dt; p.rot += p.vr * dt;
      var lo = CONFIG.inset * 0.6, hi = W - lo;
      if (p.x < lo) { p.x = lo; p.px = Math.abs(p.px); } else if (p.x > hi) { p.x = hi; p.px = -Math.abs(p.px); }
      if (p.sqz > 0) p.sqz = Math.max(0, p.sqz - dt * 1000 / CONFIG.squashMs);
      if (p.flash > 0) p.flash = Math.max(0, p.flash - dt * 1000 / sc.flashMs);

      if (!p.sq) {                               // circles never get below the line
        if (p.y + p.size >= lineY) {
          p.y = lineY - p.size;
          if (p.st === 0) { dent(p.x, p.L); p.sqz = 1; p.vy = -Math.max(p.vy, 20) * CONFIG.bounce; p.py = Math.min(p.py, 0); p.st = 1; }
          else if (p.vy + p.py >= 0) { burst(p); kill(p); continue; }
        }
      } else {
        if (p.st === 0 && p.y + p.size >= lineY && p.vy > 0) { p.st = 2; p.vy *= sc.slow; p.flash = 1; dent(p.x, p.L); tint(p.x); }
        if (p.st === 2 && p.y - p.size > lineY) p.st = 3;
        if (p.st >= 2) {
          p.tacc += dt;
          if (p.tacc >= sc.trailStepMs / 1000) { p.tacc = 0; p.tx[p.ti] = p.x; p.ty[p.ti] = p.y; p.ti = (p.ti + 1) % sc.trail; if (p.tn < sc.trail) p.tn++; }
        }
        var edge = H - p.size * 1.6;             // fully faded before touching the bottom edge (no clipped strips)
        if (p.y > edge - CONFIG.fadeBottom) { var u = Math.max(0, (edge - p.y) / CONFIG.fadeBottom); p.a = u * u; }
        if (p.a <= 0 || p.y - p.size > H) { kill(p); continue; }
      }
      if (p.y < -80) kill(p);
    }

    var fg = CONFIG.fragments.gravity;
    for (k = 0; k < F.length; k++) {
      var f = F[k]; if (!f.on) continue;
      f.life += dt; if (f.life >= f.max) { f.on = false; continue; }
      f.vy += fg * dt; f.x += f.vx * dt; f.y += f.vy * dt;
      if (f.y > lineY - 0.5) { f.y = lineY - 0.5; f.vy *= -0.3; f.vx *= 0.7; }
    }
  }

  // ---------------------------------------------------------------- drawing
  function draw() {
    if (!ctx) return;
    ctx.clearRect(0, 0, W, H);
    var dc = CONFIG.dash, step = dc.len + dc.gap, sc = CONFIG.square;
    for (var k = 0; k < D.length; k++) {
      var d = D[k], t = d.tint > 0 ? d.tint / (dc.tintMs / 1000) : 0;
      ctx.globalAlpha = t > 0 ? 0.55 + 0.45 * t : 0.55;
      ctx.fillStyle = t > 0 ? pal.accent : pal.line;
      ctx.fillRect(CONFIG.inset + k * step, lineY - dc.width / 2 + d.o, dc.len, dc.width);
    }
    for (var L = 0; L < 3; L++) {
      var ly = CONFIG.layers[L];
      for (k = 0; k < P.length; k++) {
        var p = P[k]; if (!p.on || p.L !== L) continue;
        var al = ly.alpha * p.a * Math.min(1, p.age * 1000 / CONFIG.fadeInMs);
        if (!p.sq) {
          var q = p.sqz * 0.35;
          ctx.globalAlpha = al; ctx.fillStyle = pal.noise[L];
          ctx.beginPath(); ctx.ellipse(p.x, p.y + p.size * q, p.size * (1 + q), p.size * (1 - q), 0, 0, TAU); ctx.fill();
          continue;
        }
        ctx.fillStyle = pal.accent;
        for (var j = 0; j < p.tn; j++) {          // short translucent trail
          var ix = (p.ti - 1 - j + sc.trail) % sc.trail, s = p.size * (1 - j / (sc.trail * 1.4)) * 0.7;
          ctx.globalAlpha = al * 0.28 * (1 - j / sc.trail);
          ctx.fillRect(p.tx[ix] - s, p.ty[ix] - s, s * 2, s * 2);
        }
        if (p.flash > 0) { var gs = p.size * 9; ctx.globalAlpha = p.flash * 0.8 * ly.alpha; ctx.drawImage(glow, p.x - gs / 2, p.y - gs / 2, gs, gs); }
        ctx.globalAlpha = al;
        ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot); ctx.fillRect(-p.size, -p.size, p.size * 2, p.size * 2); ctx.restore();
      }
      for (k = 0; k < F.length; k++) {
        var f = F[k]; if (!f.on || f.L !== L) continue;
        ctx.globalAlpha = ly.alpha * (1 - f.life / f.max); ctx.fillStyle = pal.noise[L];
        ctx.beginPath(); ctx.arc(f.x, f.y, f.s, 0, TAU); ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }

  // ---------------------------------------------------------------- setup
  function clear() { for (var k = 0; k < P.length; k++) P[k].on = false; for (k = 0; k < F.length; k++) F[k].on = false; active = 0; }

  function staticFrame() {                       // prefers-reduced-motion: one calm picture that still tells the story
    clear();
    for (var k = 0; k < target; k++) {
      var p = spawn(rand(4, lineY - 6)); if (!p) break;
      if (p.sq && Math.random() < 0.6) { p.y = rand(lineY + 8, H - CONFIG.fadeBottom); p.st = 3; p.vr = 0; }
      else if (!p.sq && Math.random() < 0.35) p.y = lineY - p.size;
    }
    draw();
  }

  function resize() {
    var r = cv.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, CONFIG.dprMax);
    W = Math.max(1, Math.round(r.width)); H = Math.max(1, Math.round(r.height));
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    lineY = Math.round(H * CONFIG.lineY);
    target = coarse.matches || W < 560 ? CONFIG.count.mobile : CONFIG.count.desktop;
    spawnGap = Math.max(0.02, 2.2 / target);
    buildLine();
    if (still.matches) { staticFrame(); return; }
    if (!active) { clear(); for (var k = 0; k < 300; k++) update(1 / 60); }  // pre-warm: the flow is already running on load
    for (k = 0; k < P.length; k++) if (P[k].on && P[k].x > W - CONFIG.inset) P[k].x = W - CONFIG.inset;
    draw();
  }

  function frame(ts) {
    raf = 0;
    if (!alive) return;
    var dt = last ? Math.min((ts - last) / 1000, CONFIG.maxDt) : 1 / 60;
    last = ts;
    update(dt); draw();
    schedule();
  }
  function schedule() {
    if (alive && !raf && visible && !document.hidden && !still.matches) raf = requestAnimationFrame(frame);
    else if (!raf) last = 0;                     // paused: restart without a time jump
  }

  function destroy() {
    alive = false;
    if (raf) cancelAnimationFrame(raf);
    raf = 0; last = 0;
    offs.forEach(function (off) { off(); }); offs = [];
    if (ro) ro.disconnect(); if (io) io.disconnect(); if (mo) mo.disconnect();
    ro = io = mo = null;
    clear();
    if (ctx) ctx.clearRect(0, 0, W, H);
  }

  function init() {
    cv = document.getElementById('land-fx');
    if (!cv || !cv.getContext || !gated()) return;
    ctx = cv.getContext('2d'); if (!ctx) return;
    host = cv.parentElement || document.body;
    alive = true;
    colors(); resize();

    if (window.ResizeObserver) { ro = new ResizeObserver(resize); ro.observe(cv); } else on(window, 'resize', resize);
    on(host, 'pointermove', function (e) {       // mouse only: no deflection on touch screens
      if (e.pointerType !== 'mouse' || coarse.matches) { mouse.on = false; return; }
      var r = cv.getBoundingClientRect(); mouse.x = e.clientX - r.left; mouse.y = e.clientY - r.top; mouse.on = true;
    }, { passive: true });
    on(host, 'pointerleave', function () { mouse.on = false; });
    on(document, 'visibilitychange', schedule);
    if (window.IntersectionObserver) { io = new IntersectionObserver(function (es) { visible = es[0].isIntersecting; schedule(); }); io.observe(cv); }
    mo = new MutationObserver(function () {
      if (!gated()) { destroy(); return; }       // signed in: the landing is gone
      colors(); draw();
    });
    mo.observe(root, { attributes: true, attributeFilter: ['class', 'data-theme', 'data-accent'] });
    var onMotion = function () { if (still.matches) staticFrame(); else { clear(); resize(); schedule(); } };
    if (still.addEventListener) { still.addEventListener('change', onMotion); offs.push(function () { still.removeEventListener('change', onMotion); }); }
    schedule();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true }); else init();
})();
