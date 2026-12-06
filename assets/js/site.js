// Palette picker: one split dot per theme. The choice is remembered; the
// first visit follows the OS light/dark setting (see theme-init in head.html).
const themes = [
  ['b16-light', '#f8f8f8', '#ab4642', 'Base16 light'],
  ['sol-light', '#fdf6e3', '#268bd2', 'Solarized light'],
  ['b16-dark', '#181818', '#dc9656', 'Base16 dark'],
  ['sol-dark', '#002b36', '#b58900', 'Solarized dark'],
];
const palette = document.getElementById('palette');
function setTheme(t) {
  document.documentElement.dataset.theme = t;
  try { localStorage.setItem('krwTheme', t); } catch (e) {}
  palette.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', b.dataset.t === t));
}
if (palette) {
  for (const [t, bg, accent, label] of themes) {
    const b = document.createElement('button');
    b.type = 'button';
    b.dataset.t = t;
    b.title = label;
    b.setAttribute('aria-label', `${label} colours`);
    b.style.setProperty('--sw-bg', bg);
    b.style.setProperty('--sw-ac', accent);
    b.addEventListener('click', () => setTheme(t));
    palette.appendChild(b);
  }
  setTheme(document.documentElement.dataset.theme);
}

// The run (home page only). How far you've scrolled down the page is how far
// the runner is along the route: top of the page is the start, bottom is the
// finish. Everything is drawn in one requestAnimationFrame per scroll.
const route = document.getElementById('route');
if (route) {
  const cam = document.getElementById('cam');
  const base = cam.querySelector('.base');
  const trail = cam.querySelector('.trail');
  const runner = document.getElementById('runner');
  const mile = document.getElementById('mile');
  const miles = +mile.dataset.miles;
  const mapWidth = trail.viewBox.baseVal.width;
  const length = route.getTotalLength();
  const wide = matchMedia('(min-width: 900px) and (min-height: 600px)'); // same as site.css
  const still = matchMedia('(prefers-reduced-motion: reduce)');
  const clamp = (v, lo, hi) => Math.min(Math.max(v, lo), hi);

  let size, at, frame = 0; // size: measured layout; at: where the camera is now
  const measure = () => {
    size = { w: innerWidth, h: innerHeight, cw: cam.offsetWidth, ch: cam.offsetHeight,
             max: document.documentElement.scrollHeight - innerHeight };
    at = null; // jump straight to the runner after a resize
  };
  const draw = () => {
    frame = 0;
    const f = size.max > 0 ? clamp(scrollY / size.max, 0, 1) : 0;
    const p = route.getPointAtLength(f * length);
    runner.setAttribute('transform', `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)})`);
    trail.style.setProperty('--f', f.toFixed(4));
    mile.textContent = (f * miles).toFixed(1);

    // Full-strength map at the top, fading to a backdrop over the first screen.
    const t = clamp(scrollY / (size.h * .6), 0, 1);
    base.style.opacity = (1 - (wide.matches ? .65 : .78) * t).toFixed(3);
    trail.style.opacity = wide.matches ? '' : (1 - .45 * t).toFixed(3);

    if (wide.matches) { cam.style.transform = ''; return; }
    // Background mode: slide the (bigger than the screen) map so the runner
    // stays a little above centre, easing a quarter of the way each frame.
    const s = size.cw / mapWidth;
    const goal = [clamp(p.x * s - size.w / 2, 0, size.cw - size.w),
                  clamp(p.y * s - size.h * .55, 0, size.ch - size.h)];
    at = at && !still.matches ? at.map((v, i) => v + (goal[i] - v) * .25) : goal;
    cam.style.transform = `translate3d(${-at[0].toFixed(1)}px, ${-at[1].toFixed(1)}px, 0)`;
    if (Math.abs(goal[0] - at[0]) + Math.abs(goal[1] - at[1]) > .5) schedule();
  };
  const schedule = () => { frame ||= requestAnimationFrame(draw); };

  addEventListener('scroll', schedule, { passive: true });
  addEventListener('resize', () => { measure(); schedule(); });
  new ResizeObserver(() => { measure(); schedule(); }).observe(document.body); // late fonts / images change the page height
  measure();
  draw();
}
