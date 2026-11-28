// Intro: the real Kairox logo (traced SVG) builds itself while the film loads —
// K wipes in, the copper arc sweeps and glints, AIROX rises, the red sun climbs over its horizon,
// カイロクス appears and the tagline spreads. Then the cream screen splits into vertical curtains
// that lift one after another (a thin red layer trails each one) to reveal the hero film.
import gsap from 'gsap';

export function playIntro({ ready, reduced, onReveal = () => {} }) {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const introEl = $('.intro');
  // only on the first visit of the session — a refresh goes straight to the site
  let seen = false;
  try { seen = !!sessionStorage.getItem('kx-intro'); } catch (e) {}
  if (seen || !introEl) {
    introEl?.remove();
    return Promise.resolve().then(() => { onReveal(); });
  }
  const intro = introEl, svg = $('.intro-logo svg'), count = $('.intro-count b'), bar = $('.intro-bar i');
  const NS = 'http://www.w3.org/2000/svg';
  const vb = svg.viewBox.baseVal, W = vb.width, H = vb.height;

  /* ---------- curtains (built here so the strip count follows the screen) ---------- */
  const N = innerWidth < 760 ? 4 : 7;
  $('.intro-curtains').innerHTML = Array.from({ length: N }, (_, i) =>
    '<span class="cs"><i class="cs-red"></i><i class="cs-cream"></i></span>').join('');
  $$('.cs-cream').forEach((el, i) => { el.style.backgroundSize = `${N * 100}% 100%`; el.style.backgroundPosition = `${(i / Math.max(1, N - 1)) * 100}% 0`; });

  /* ---------- clip helpers: reveal groups with animated SVG clip rects ---------- */
  let cid = 0;
  function clipRect(target, x, y, w, h) {
    const id = `ic${cid++}`, cp = document.createElementNS(NS, 'clipPath'), r = document.createElementNS(NS, 'rect');
    cp.id = id; cp.setAttribute('clipPathUnits', 'userSpaceOnUse');
    Object.entries({ x, y, width: w, height: h }).forEach(([k, v]) => r.setAttribute(k, v));
    cp.appendChild(r); svg.querySelector('defs').appendChild(cp);
    target.setAttribute('clip-path', `url(#${id})`);
    return r;
  }
  const kClip = clipRect($('.lg-k', svg), 0, 0, 0, H);
  const arcClip = clipRect($('.lg-arcg', svg), 0, 0, 0, H);
  const word = $('.lg-word', svg), wb = word.getBBox();
  clipRect(word, wb.x - 20, wb.y - 10, wb.width + 40, wb.height + 14);          // letters rise out of their baseline
  const horizon = $('.lg-horizon', svg), hb = horizon.getBBox();
  clipRect($('.lg-sunwrap', svg), hb.x - 20, 0, hb.width + 40, hb.y + 1);       // sun rises from behind the horizon

  gsap.set('.lg-ch', { yPercent: 115 });
  gsap.set('.lg-sun', { y: hb.y * 0.92 });
  gsap.set('.lg-kata', { opacity: 0, y: 14 });
  gsap.set(horizon, { scaleX: 0, transformOrigin: '50% 50%' });
  gsap.set('.lg-dash', { scaleX: 0, transformOrigin: (i) => (i ? '0% 50%' : '100% 50%') });
  gsap.set('.lg-tc', { opacity: 0, y: 18 });
  gsap.set('.intro-logo', { opacity: 1 });

  const prog = { v: 0 };
  const setProg = () => { count.textContent = Math.round(prog.v); bar.style.transform = `scaleX(${prog.v / 100})`; };
  const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });
  if (reduced) tl.timeScale(5);
  tl.to(prog, { v: 86, duration: 2.8, ease: 'power1.inOut', onUpdate: setProg }, 0)
    .to(kClip, { attr: { width: W * 0.34 }, duration: 1.0, ease: 'power4.inOut' }, 0.15)
    .to(arcClip, { attr: { width: W * 0.38 }, duration: 1.1, ease: 'expo.inOut' }, 0.55)
    .to('.lg-ch', { yPercent: 0, duration: 1.0, stagger: 0.08, ease: 'expo.out' }, 0.95)
    .to(horizon, { scaleX: 1, duration: 0.7, ease: 'power3.inOut' }, 1.25)
    .to('.lg-sun', { y: 0, duration: 1.2, ease: 'expo.out' }, 1.5)
    .to('.lg-kata', { opacity: 1, y: 0, duration: 0.6 }, 1.95)
    .to('.lg-dash', { scaleX: 1, duration: 0.9, ease: 'power3.inOut' }, 1.75)
    .to('.lg-tc', { opacity: 1, y: 0, duration: 0.7, stagger: { each: 0.035, from: 'center' } }, 1.8)
    .fromTo('.lg-sheen', { x: 0 }, { x: W * 0.62, duration: 1.3, ease: 'power2.inOut' }, 2.2);

  return new Promise((resolve) => {
    tl.add(async () => {
      await ready;
      try { sessionStorage.setItem('kx-intro', '1'); } catch (e) {}
      const out = gsap.timeline({ onComplete: () => { intro.remove(); resolve(); } });
      out.to(prog, { v: 100, duration: 0.45, ease: 'power2.out', onUpdate: setProg })
        .to('.intro-load', { opacity: 0, y: 10, duration: 0.35 }, '+=0.1')
        .to('.intro-logo', { y: -40, opacity: 0, scale: 0.96, duration: 0.6, ease: 'power3.in' }, '<')
        .add(onReveal, '-=0.05')
        // curtains: cream strips lift one after another, a thin red layer trails each one
        .to('.cs-cream', { yPercent: -100, duration: 1.05, ease: 'expo.inOut', stagger: 0.075 }, '<')
        .to('.cs-red', { yPercent: -100, duration: 1.05, ease: 'expo.inOut', stagger: 0.075 }, '<0.045');
      if (reduced) out.timeScale(3);
    });
  });
}
