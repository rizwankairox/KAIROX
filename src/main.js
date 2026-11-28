// Kairox — landing page bootstrap.
// Stack: Vite · GSAP (ScrollTrigger, SplitText) · Lenis smooth scroll · Emons-style hero film (Blender + Kling).
import '@fontsource-variable/jost';
import './styles/main.css';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SplitText } from 'gsap/SplitText';
import Lenis from 'lenis';
import { playIntro } from './intro.js';
import { initHero } from './hero.js';
import { initSections } from './sections.js';

gsap.registerPlugin(ScrollTrigger, SplitText);
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const mobile = matchMedia('(max-width: 760px)').matches;
const fine = matchMedia('(pointer: fine)').matches;
document.body.classList.add('is-loading');
history.scrollRestoration = 'manual';
scrollTo(0, 0);

/* ---------- smooth scroll ---------- */
const lenis = new Lenis({ duration: 1.15, easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)), smoothWheel: !reduced, touchMultiplier: 1.4 });
lenis.on('scroll', ScrollTrigger.update);
gsap.ticker.add((t) => lenis.raf(t * 1000));
gsap.ticker.lagSmoothing(0);
lenis.stop();

/* ---------- page ---------- */
const hero = initHero({ lenis, mobile });
$('#yr').textContent = new Date().getFullYear();

/* a filmed world card below → fly back up into that world of the hero film */
addEventListener('kx:world', (e) => {
  lenis.scrollTo(0, { duration: 1.6, force: true, onComplete: () => hero.goTo(e.detail) });
});

/* anchors → smooth scroll */
$$('a[href^="#"]').forEach((a) => a.addEventListener('click', (e) => {
  const id = a.getAttribute('href');
  if (id === '#') return;
  const el = id === '#top' ? 0 : $(id);
  if (el === null) return;
  e.preventDefault(); closeMenu();
  if (el === 0) { lenis.scrollTo(0, { duration: 1.8 }); hero.goTo(0); return; }
  hero.release();
  lenis.scrollTo(el, { duration: 1.8, offset: 0 });
}));

/* nav: hide on scroll down, show on scroll up */
const nav = $('.nav'); let lastY = 0;
lenis.on('scroll', ({ scroll }) => {
  nav.classList.toggle('hide', scroll > innerHeight * 1.2 && scroll > lastY + 2);
  if (scroll < lastY - 2) nav.classList.remove('hide');
  lastY = scroll;
});

/* mobile menu */
const burger = $('.burger');
function closeMenu() { document.documentElement.classList.remove('menu-open'); burger.setAttribute('aria-expanded', 'false'); if (!hero.active) lenis.start(); }
burger.addEventListener('click', () => {
  const open = document.documentElement.classList.toggle('menu-open');
  burger.setAttribute('aria-expanded', String(open));
  if (open) { lenis.stop(); gsap.fromTo('.menu-in a', { y: 60, opacity: 0 }, { y: 0, opacity: 1, stagger: 0.06, duration: 0.9, ease: 'expo.out', delay: 0.25 }); } else if (!hero.active) lenis.start();
});
addEventListener('keydown', (e) => { if (e.key === 'Escape') closeMenu(); });

/* custom cursor */
if (fine && !reduced) {
  const c = $('.cursor'), dot = c.querySelector('i'), ring = c.querySelector('b');
  const dx = gsap.quickTo(dot, 'x', { duration: 0.12 }), dy = gsap.quickTo(dot, 'y', { duration: 0.12 });
  const rx = gsap.quickTo(ring, 'x', { duration: 0.5, ease: 'power3' }), ry = gsap.quickTo(ring, 'y', { duration: 0.5, ease: 'power3' });
  addEventListener('pointermove', (e) => { dx(e.clientX); dy(e.clientY); rx(e.clientX); ry(e.clientY); }, { passive: true });
  addEventListener('pointerdown', () => c.classList.add('down')); addEventListener('pointerup', () => c.classList.remove('down'));
  document.addEventListener('pointerover', (e) => c.classList.toggle('hover', !!e.target.closest('a,button,[data-hover]')));
} else $('.cursor').remove();

/* ---------- intro → reveal ---------- */
const fontsReady = document.fonts ? document.fonts.ready : Promise.resolve();
fontsReady.then(() => initSections({ lenis, reduced }));
const ready = Promise.all([fontsReady, hero.videoReady, new Promise((r) => setTimeout(r, 300))]);
playIntro({ ready, reduced, onReveal: () => { hero.enter(); } }).then(() => {
  document.body.classList.remove('is-loading');
  hero.activate();          // the film owns the scroll until its last world, then releases the page
  ScrollTrigger.refresh();
});
addEventListener('load', () => ScrollTrigger.refresh());
