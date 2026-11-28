// Hero — Emons-style film player.
// One Blender/Kling film (FILM.src) holds every world as   [loop] [bridge] [loop] [bridge] [loop] ...
// While a world is on screen its loop repeats seamlessly. One scroll (wheel / swipe / key / tab) plays the
// pre-rendered camera bridge into the next world, then that world's loop takes over — no cuts, no reload.
// Scrolling past the last world releases the page; scrolling back to the top re-enters the film.
import gsap from 'gsap';
import { FILM, PHASES, icon } from './content.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

export function initHero({ lenis, mobile }) {
  const sec = $('#hero'), film = $('.film'), vid = $('.vid'), card = $('.card'), tabs = $('.tabs');
  const WORLDS = PHASES.filter((p) => p.film);          // worlds that have their film section
  const N = WORLDS.length, FPS = FILM.fps, T = (f) => f / FPS;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- video ---------- */
  vid.removeAttribute('loop');
  vid.poster = FILM.poster;
  vid.src = mobile ? FILM.srcMobile : FILM.src;
  vid.preload = 'auto';
  const videoReady = new Promise((res) => {
    const done = () => res();
    vid.addEventListener('canplaythrough', done, { once: true });
    vid.addEventListener('error', done, { once: true });
    setTimeout(done, 4000);
  });
  const play = () => vid.play().catch(() => {});
  play();
  vid.addEventListener('ended', () => { vid.currentTime = T(WORLDS[cur].film.start); play(); });
  document.addEventListener('visibilitychange', () => (document.hidden ? vid.pause() : play()));
  new IntersectionObserver(([e]) => (e.isIntersecting ? play() : vid.pause())).observe(sec);

  /* ---------- state machine ---------- */
  // mode 'loop'   : repeat WORLDS[cur].film loop
  // mode 'bridge' : playing WORLDS[cur].film.in (cur already = target); hands over to the loop at its end
  let cur = 0, mode = 'loop', busy = false, active = false;
  const sect = (i) => WORLDS[i].film;

  function frameNow(mediaTime) { return Math.round((mediaTime ?? vid.currentTime) * FPS); }
  function watch(mediaTime) {
    const s = sect(cur), f = frameNow(mediaTime);
    if (mode === 'bridge') {
      if (f >= s.start) { mode = 'loop'; busy = false; }       // bridge ran straight into the loop (contiguous frames)
      return;
    }
    if (pendingNext !== null) {                                 // loop is about to end -> let it flow into the next bridge
      if (f >= s.end) { const n = pendingNext; pendingNext = null; startBridge(n, false); }
      return;
    }
    if (f >= s.end || f < s.start - 1) vid.currentTime = T(s.start);   // seamless wrap (last frame == first frame)
  }
  // frame-accurate watcher (requestVideoFrameCallback where available, rAF fallback)
  if ('requestVideoFrameCallback' in HTMLVideoElement.prototype) {
    const tick = (_, meta) => { watch(meta.mediaTime); vid.requestVideoFrameCallback(tick); };
    vid.requestVideoFrameCallback(tick);
  } else gsap.ticker.add(() => { if (!vid.paused) watch(); });

  let pendingNext = null;
  function startBridge(i, seek = true) {
    cur = i; mode = 'bridge';
    if (seek) vid.currentTime = T(sect(i).in.start);
    play();
    setPhase(i);
  }
  function next() {
    if (busy || cur >= N - 1) return false;
    busy = true;
    const s = sect(cur), n = cur + 1, left = s.end - frameNow();
    // close to the end of the loop: let it play on into the bridge (it is the same continuous film, no seek)
    if (left >= 0 && left < FPS * 0.45 && sect(n).in.start === s.end + 1) { pendingNext = n; setPhase(n); }
    else startBridge(n);
    return true;
  }
  function jump(i) {                                          // backwards / far tabs: quick dip, then the loop
    if (busy || i === cur) return;
    busy = true; pendingNext = null;
    gsap.timeline({ onComplete: () => { busy = false; } })
      .to(film, { opacity: 0, duration: reduced ? 0 : 0.28, ease: 'power2.in' })
      .add(() => { cur = i; mode = 'loop'; vid.currentTime = T(sect(i).start); play(); setPhase(i); })
      .to(film, { opacity: 1, duration: reduced ? 0 : 0.45, ease: 'power2.out' }, '+=0.08');
  }
  function goTo(i) {
    i = Math.max(0, Math.min(N - 1, i));
    if (!active) activate(true);
    if (i === cur + 1) next(); else jump(i);
  }

  /* ---------- page lock: the hero owns the scroll until the last world ---------- */
  let releasedAt = 0, wheelAcc = 0, wheelT = 0, lastStep = 0;
  function activate(fromTop = false) {
    if (active) return;
    active = true;
    lastStep = performance.now();                               // swallow the rest of the gesture that brought us back
    wheelAcc = 0;
    document.documentElement.classList.add('hero-lock');
    lenis.stop();
    lenis.scrollTo(0, { immediate: true, force: true });        // settle exactly at the top, kill any momentum
  }
  function release(target) {
    if (!active) return;
    active = false;
    releasedAt = performance.now();
    document.documentElement.classList.remove('hero-lock');
    lenis.start();
    if (target !== undefined) lenis.scrollTo(target, { duration: 1.4, force: true });
  }
  const afterHero = () => sec.nextElementSibling || innerHeight;
  // back at the very top while scrolling up -> the film takes the scroll again
  lenis.on('scroll', ({ scroll, direction }) => {
    if (!active && scroll <= 2 && direction < 0 && performance.now() - releasedAt > 1200) activate();
  });

  function step(dir) {
    const now = performance.now();
    if (now - lastStep < 650) return;                          // one gesture = one world
    if (dir > 0) {
      if (busy) return;
      lastStep = now;
      if (cur >= N - 1) release(afterHero()); else next();
    } else if (dir < 0 && cur > 0) { lastStep = now; jump(cur - 1); }
  }
  addEventListener('wheel', (e) => {
    if (!active) return;
    e.preventDefault();
    const now = performance.now();
    if (now - wheelT > 220) wheelAcc = 0;
    wheelT = now; wheelAcc += e.deltaY;
    if (Math.abs(wheelAcc) > 40) { step(Math.sign(wheelAcc)); wheelAcc = 0; }
  }, { passive: false });
  let ty = null;
  addEventListener('touchstart', (e) => { if (active) ty = e.touches[0].clientY; }, { passive: true });
  addEventListener('touchmove', (e) => { if (active) e.preventDefault(); }, { passive: false });
  addEventListener('touchend', (e) => {
    if (!active || ty === null) return;
    const dy = ty - e.changedTouches[0].clientY; ty = null;
    if (Math.abs(dy) > 45) step(Math.sign(dy));
  }, { passive: true });
  addEventListener('keydown', (e) => {
    if (!active || document.documentElement.classList.contains('menu-open')) return;
    if (['ArrowDown', 'PageDown', ' ', 'Spacebar'].includes(e.key)) { e.preventDefault(); step(1); }
    if (['ArrowUp', 'PageUp'].includes(e.key)) { e.preventDefault(); step(-1); }
  });

  /* ---------- tabs ---------- */
  $('.tabs-row').innerHTML = WORLDS.map((p, i) => `
    <button class="tab" type="button" data-i="${i}" aria-label="${p.short}">
      <span class="tab-n">${p.n}</span><span class="tab-ic">${icon(p.icon)}</span><span class="tab-lb">${p.short}</span>
    </button>`).join('');
  $$('.tab').forEach((t) => t.addEventListener('click', () => goTo(+t.dataset.i)));
  // phones: one pill bar, the active world widens to show its name and a red pill slides under it
  const phone = matchMedia('(max-width: 760px)');
  const ind = document.createElement('span'); ind.className = 'tab-ind'; $('.tabs-row').prepend(ind);
  const placeInd = () => { const t = $('.tab.on'); if (t && phone.matches) gsap.set(ind, { x: t.offsetLeft, width: t.offsetWidth }); };
  const growTabs = (i, instant) => {
    if (!phone.matches) { gsap.set('.tab', { clearProps: 'flexGrow' }); return; }
    $$('.tab').forEach((t, k) => gsap.to(t, { flexGrow: k === i ? 2.7 : 1, duration: instant ? 0 : 0.8, ease: 'expo.inOut', overwrite: 'auto', onUpdate: placeInd }));
  };
  addEventListener('resize', () => { growTabs(shownPhase, true); placeInd(); });
  document.fonts?.ready.then(placeInd);

  /* ---------- skip: leave the film and go straight to the content ---------- */
  $$('.skip-film').forEach((b) => b.addEventListener('click', () => { if (active) release(afterHero()); else lenis.scrollTo(afterHero(), { duration: 1.4, force: true }); }));

  /* ---------- card (Emons: old text slides out, new text slides in) ---------- */
  const cardHTML = (p, i) => i === 0
    ? `<p class="c-eye"><span class="jp">${p.eyebrow}</span>${p.kicker}</p><h1>${p.title}</h1><p class="c-lead">${p.lead}</p>
       <div class="c-ctas"><a class="btn" href="#contact">Book a live walkthrough <span>→</span></a><button class="btn soft" data-go="1">Explore the worlds</button></div>
       <p class="c-mk"><b>Serving</b>Japan · India · USA · UK · Middle East</p>`
    : `<p class="c-eye"><span class="c-num">${p.n}</span>/ 06 <span class="jp">${p.eyebrow}</span></p><h1>${p.title}</h1><p class="c-lead">${p.lead}</p>
       <ul class="c-tags">${p.tags.map((t) => `<li>${t}</li>`).join('')}</ul>
       <div class="c-ctas"><a class="btn" href="#contact">Talk to us <span>→</span></a>${i < N - 1 ? `<button class="btn soft" data-go="${i + 1}">Next world →</button>` : '<a class="btn soft" href="#worlds">All worlds →</a>'}</div>`;
  let shownPhase = -1, cardTl = null;
  function setPhase(i, instant = false) {
    if (i === shownPhase) return;
    shownPhase = i;
    $$('.tab').forEach((t, k) => t.classList.toggle('on', k === i));
    tabs.style.setProperty('--p', N > 1 ? i / (N - 1) : 0);
    growTabs(i, instant);
    cardTl?.kill();
    const swap = () => {
      card.innerHTML = cardHTML(WORLDS[i], i);
      $$('[data-go]', card).forEach((b) => b.addEventListener('click', () => goTo(+b.dataset.go)));
      $$('a[href^="#"]', card).forEach((a) => a.addEventListener('click', () => release()));
    };
    if (instant || reduced) { swap(); return; }
    cardTl = gsap.timeline()
      .to(card.children, { yPercent: -60, opacity: 0, duration: 0.35, stagger: 0.03, ease: 'power2.in' })
      .add(() => { swap(); gsap.fromTo(card.children, { yPercent: 60, opacity: 0 }, { yPercent: 0, opacity: 1, duration: 0.8, stagger: 0.06, ease: 'expo.out' }); });
  }

  /* ---------- entrance zoom (film scale) ---------- */
  const cam = { s: 1 };
  gsap.ticker.add(() => gsap.set(film, { scale: cam.s }));

  setPhase(0, true);

  /* ---------- entrance (called when the intro curtain lifts) ---------- */
  function enter() {
    gsap.timeline()
      .fromTo(cam, { s: 1.18 }, { s: 1, duration: 2.6, ease: 'expo.out' })
      .fromTo(film, { filter: 'blur(8px)' }, { filter: 'blur(0px)', duration: 1.6, ease: 'power2.out', clearProps: 'filter' }, 0)
      .from('.nav', { y: -100, duration: 1, ease: 'expo.out' }, 0.2)
      .fromTo(card, { opacity: 0, y: 50 }, { opacity: 1, y: 0, duration: 1.1, ease: 'expo.out' }, 0.5)
      .fromTo(card.children, { opacity: 0, y: 20 }, { opacity: 1, y: 0, duration: 0.8, stagger: 0.07, ease: 'power3.out' }, 0.6)
      .from('.tabs', { y: 100, opacity: 0, duration: 1, ease: 'expo.out' }, 0.8)
      .from('.tab', { y: 24, opacity: 0, stagger: 0.05, duration: 0.6, ease: 'power3.out' }, 0.95)
      .from('.hint', { opacity: 0, duration: 0.8 }, 1.4)
      .from('.skip', { opacity: 0, x: 30, duration: 0.9, ease: 'expo.out' }, 1.1)
  }
  return { videoReady, enter, goTo, activate, release, get active() { return active; } };
}
