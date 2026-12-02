"""Interactive 3D background for the home page: a slowly turning cloud of glowing points joined by thin lines.
Move the mouse and the whole cloud turns toward it.

It is plain JavaScript on a <canvas> (real 3D rotation + perspective, no library, works offline).
Streamlit cannot put a canvas behind its page by itself, so a tiny script runs in a hidden
component and adds the canvas to the page; the canvas removes itself when the home page closes.
"""

import streamlit as st

JS = """
<script>
(function () {
  var P = window.parent, D = P && P.document;
  if (!D) return;
  if (P.__mynqCleanup) { try { P.__mynqCleanup(); } catch (e) {} }          // never stack two backgrounds
  if (P.matchMedia && P.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  var c = D.createElement('canvas');
  c.id = 'mynq-bg3d';
  c.style.cssText = 'position:fixed;inset:0;width:100vw;height:100vh;z-index:-1;pointer-events:none;';
  (D.querySelector('[data-testid="stApp"]') || D.body).appendChild(c);
  var ctx = c.getContext('2d'), W = 0, H = 0;

  function resize() {
    var dpr = Math.min(P.devicePixelRatio || 1, 2);
    W = P.innerWidth; H = P.innerHeight;
    c.width = W * dpr; c.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  resize();

  var N = 90, pts = [];
  for (var i = 0; i < N; i++) {                      // random points inside a ball
    var x, y, z;
    do { x = Math.random() * 2 - 1; y = Math.random() * 2 - 1; z = Math.random() * 2 - 1; } while (x*x + y*y + z*z > 1);
    pts.push({ x: x, y: y, z: z, g: i % 2 === 0 });  // g: blue or green
  }

  var tx = 0, ty = 0, mx = 0, my = 0, ang = 0, raf = 0;
  function onMove(e) { tx = (e.clientX / W - 0.5) * 2; ty = (e.clientY / H - 0.5) * 2; }
  P.addEventListener('mousemove', onMove);
  P.addEventListener('resize', resize);

  function frame() {
    ang += 0.0016; mx += (tx - mx) * 0.04; my += (ty - my) * 0.04;
    var ay = ang + mx * 1.0, ax = my * 0.7;
    var cy = Math.cos(ay), sy = Math.sin(ay), cx = Math.cos(ax), sx = Math.sin(ax);
    var R = Math.min(W, H) * 0.46, cxp = W / 2, cyp = H * 0.48, proj = [];

    for (var i = 0; i < N; i++) {
      var p = pts[i];
      var x1 = p.x * cy + p.z * sy, z1 = -p.x * sy + p.z * cy;      // turn around the vertical axis
      var y2 = p.y * cx - z1 * sx, z2 = p.y * sx + z1 * cx;         // tilt
      var s = 1 / (1.9 - z2);                                        // perspective: nearer = bigger
      proj.push({ X: cxp + x1 * R * s * 1.9, Y: cyp + y2 * R * s * 1.9, s: s, z: z2, g: p.g, x: x1, y: y2 });
    }
    ctx.clearRect(0, 0, W, H);
    for (var a = 0; a < N; a++) {
      for (var b = a + 1; b < N; b++) {
        var dx = proj[a].x - proj[b].x, dy = proj[a].y - proj[b].y, dz = proj[a].z - proj[b].z;
        var d = Math.sqrt(dx*dx + dy*dy + dz*dz);
        if (d < 0.5) {
          ctx.strokeStyle = 'rgba(140,200,255,' + ((1 - d / 0.5) * 0.28 * (0.5 + proj[a].s)) + ')';
          ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(proj[a].X, proj[a].Y); ctx.lineTo(proj[b].X, proj[b].Y); ctx.stroke();
        }
      }
    }
    for (var k = 0; k < N; k++) {
      var q = proj[k], r = 1.2 + q.s * 3.4, alpha = 0.35 + (q.z + 1) * 0.3;
      ctx.fillStyle = q.g ? 'rgba(79,227,178,' + alpha + ')' : 'rgba(110,177,255,' + alpha + ')';
      ctx.shadowColor = q.g ? '#4FE3B2' : '#6EB1FF'; ctx.shadowBlur = 10;
      ctx.beginPath(); ctx.arc(q.X, q.Y, r, 0, 6.2832); ctx.fill();
    }
    ctx.shadowBlur = 0;
    raf = P.requestAnimationFrame(frame);
  }
  frame();

  function cleanup() {                                // called when the home page closes
    P.cancelAnimationFrame(raf);
    P.removeEventListener('mousemove', onMove);
    P.removeEventListener('resize', resize);
    if (c.parentNode) c.parentNode.removeChild(c);
    P.__mynqCleanup = null;
  }
  P.__mynqCleanup = cleanup;
  window.addEventListener('pagehide', cleanup);
  window.addEventListener('unload', cleanup);
})();
</script>
"""


def show_3d_background() -> None:
    """Start the background (call while the home page is drawn).

    The HTML is our own fixed text (never user input), so it is safe to run in the iframe.
    """
    st.iframe(JS.strip(), height=1)
