/* Guest landing decoration: a "sieve". Grey circles (noise) stop on the mesh and fade,
   red squares (facts) fall through. The pointer pushes shapes away. Canvas only, no DOM text,
   runs only for guests (html.gated), pauses off-screen / in background tabs, static under reduced motion. */
(function () {
  'use strict';
  var root = document.documentElement;
  var cv, ctx, W = 0, H = 0, dpr = 1, parts = [], mouse = { x: -1e4, y: -1e4 }, raf = 0, visible = true, col = {}, tick = 0;
  var still = matchMedia('(prefers-reduced-motion: reduce)');
  var MAX = 60, R = 70;

  function colors() {
    var s = getComputedStyle(root);
    col.muted = s.getPropertyValue('--muted').trim() || '#888';
    col.accent = s.getPropertyValue('--accent-strong').trim() || '#C3073F';
  }
  function sieveY() { return Math.round(H * 0.58); }

  function spawn(y) {
    var fact = Math.random() < 0.16;
    return { x: 8 + Math.random() * (W - 16), y: y == null ? -10 : y, vx: (Math.random() - 0.5) * 0.3,
      vy: 0.4 + Math.random() * 0.5, s: fact ? 4 + Math.random() * 2 : 2 + Math.random() * 2.5,
      fact: fact, a: 1, stuck: false, rot: Math.random() * 6.28 };
  }

  function resize() {
    var r = cv.getBoundingClientRect();
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = Math.max(1, Math.round(r.width)); H = Math.max(1, Math.round(r.height));
    cv.width = W * dpr; cv.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (!parts.length) {
      for (var i = 0; i < MAX * 0.6; i++) {
        var p = spawn(Math.random() * H);
        if (!p.fact && p.y > sieveY()) { p.y = sieveY() - p.s; p.stuck = true; p.a = 0.3 + Math.random() * 0.7; }
        parts.push(p);
      }
    }
    draw();
  }

  function step() {
    var sy = sieveY();
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i];
      var dx = p.x - mouse.x, dy = p.y - mouse.y, d2 = dx * dx + dy * dy;
      if (d2 < R * R && d2 > 0.01) {
        var d = Math.sqrt(d2), f = (1 - d / R) * 0.9;
        p.vx += dx / d * f; p.vy += dy / d * f * 0.6;
        if (p.stuck && f > 0.3) p.stuck = false;
      }
      if (p.stuck) { p.a -= 0.012; p.vx *= 0.9; }
      else { p.vy = Math.min(p.vy + 0.015, 2.2); }
      p.vx *= 0.96; p.x += p.vx; p.y += p.vy; p.rot += p.vx * 0.05;
      if (!p.fact && !p.stuck && p.y + p.s > sy && p.y < sy + 20) { p.y = sy - p.s; p.vy = 0; p.stuck = true; }
      if (p.x < 2) { p.x = 2; p.vx = Math.abs(p.vx); } else if (p.x > W - 2) { p.x = W - 2; p.vx = -Math.abs(p.vx); }
      if (p.fact && p.y > H - 14) p.a -= 0.04;
      if (p.a <= 0 || p.y > H + 20 || p.y < -60) parts.splice(i, 1);
    }
    if (parts.length < MAX && Math.random() < 0.18) parts.push(spawn());
  }

  function draw() {
    if (!ctx) return;
    ctx.clearRect(0, 0, W, H);
    var sy = sieveY();
    for (var x = 4; x < W; x += 12) {  // mesh: short dashes, the ones near the pointer light up
      var near = Math.abs(x - mouse.x) < R && Math.abs(sy - mouse.y) < R;
      ctx.fillStyle = near ? col.accent : col.muted;
      ctx.globalAlpha = near ? 0.9 : 0.45;
      ctx.fillRect(x, sy, 7, 2);
    }
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i];
      ctx.globalAlpha = Math.max(0, p.a) * (p.fact ? 1 : 0.55);
      if (p.fact) {
        ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.rot);
        ctx.fillStyle = col.accent; ctx.fillRect(-p.s, -p.s, p.s * 2, p.s * 2); ctx.restore();
      } else {
        ctx.fillStyle = col.muted; ctx.beginPath(); ctx.arc(p.x, p.y, p.s, 0, 6.2832); ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
  }

  function loop() {
    raf = 0;
    if (!visible || document.hidden || still.matches || !root.classList.contains('gated')) return;
    if (++tick % 90 === 0) colors();
    step(); draw();
    raf = requestAnimationFrame(loop);
  }
  function start() { if (!raf && !still.matches) raf = requestAnimationFrame(loop); }

  function init() {
    cv = document.getElementById('land-fx');
    if (!cv || !cv.getContext || !root.classList.contains('gated')) return;
    ctx = cv.getContext('2d');
    if (!ctx) return;
    colors(); resize();
    if (window.ResizeObserver) new ResizeObserver(resize).observe(cv); else window.addEventListener('resize', resize);
    function at(e) { var r = cv.getBoundingClientRect(); mouse.x = e.clientX - r.left; mouse.y = e.clientY - r.top; }
    window.addEventListener('pointermove', at, { passive: true });
    window.addEventListener('pointerdown', at, { passive: true });
    document.addEventListener('pointerleave', function () { mouse.x = mouse.y = -1e4; });
    document.addEventListener('visibilitychange', start);
    if (window.IntersectionObserver) new IntersectionObserver(function (es) { visible = es[0].isIntersecting; start(); }).observe(cv);
    new MutationObserver(function () { colors(); draw(); start(); })
      .observe(root, { attributes: true, attributeFilter: ['class', 'data-theme', 'data-accent'] });
    if (still.addEventListener) still.addEventListener('change', function () { draw(); start(); });
    start();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
