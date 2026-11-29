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

// Tap-to-boop for touch screens (hover covers mice): add the class, then
// remove it so the spring transition carries the rocket back.
const rocket = document.getElementById('rocket');
if (rocket) {
  rocket.addEventListener('click', () => {
    rocket.classList.add('boop');
    setTimeout(() => rocket.classList.remove('boop'), 220);
  });
}

// Reveal sections once as they scroll into view.
const io = new IntersectionObserver(entries => {
  for (const e of entries) {
    if (e.isIntersecting) { e.target.classList.add('on'); io.unobserve(e.target); }
  }
}, { threshold: 0.2 });
document.querySelectorAll('.reveal').forEach(n => io.observe(n));
