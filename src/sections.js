// Everything below the hero film.
//  · story   — the statement lights up word by word while short film clips open between the words (Arifa Pack style).
//  · worlds  — red section, pinned track of six film/image cards (swipe strip on phones); media drifts against the
//              track, cards rise in, hover opens a red sweep; filmed worlds jump back into the hero film.
//  · loop    — pinned row of six columns; each scroll beat opens the next one (red rises in, icon draws, words slide).
//  · numbers — counters + a marquee that follows the scroll velocity.
//  · why     — stacking image cards.  · team — the red-sun circle opens into the picture.
//  · contact — offices with live local time.  · footer — deep red, letters rise.
//  · every section enters the same way: vertical strips of its own colour rise one after another (like the intro).
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SplitText } from 'gsap/SplitText';
import { WORLDS, LOOP, WHY, STORY, icon } from './content.js';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

export function initSections({ lenis, reduced }) {
  buildMarkup();
  const mm = gsap.matchMedia();
  const desktop = '(min-width: 1025px) and (hover: hover) and (pointer: fine)';

  /* ---------- shared: split headings + reveals ---------- */
  // inside a section that enters behind curtains, headings wait until the curtains lift
  const when = (el, start) => { const host = el.closest('[data-strips]'); const r = el.getBoundingClientRect().top - (host ? host.getBoundingClientRect().top : 0);
    return host && r < innerHeight * 0.9 ? { st: { trigger: host, start: 'top 45%' }, delay: 0.45 } : { st: { trigger: el, start }, delay: 0 }; };
  $$('[data-split]').forEach((el) => {
    const split = SplitText.create(el, { type: 'lines', mask: 'lines', linesClass: 'split-line' });
    const w = when(el, 'top 86%');
    gsap.from(split.lines, { yPercent: 112, duration: 1.25, stagger: 0.09, ease: 'expo.out', delay: w.delay, scrollTrigger: w.st });
  });
  $$('[data-reveal]').forEach((el) => { const w = when(el, 'top 90%'); gsap.from(el, { y: 40, opacity: 0, duration: 1.1, ease: 'expo.out', delay: w.delay, scrollTrigger: w.st }); });

  /* ---------- our story: statement with film clips ---------- */
  initStatement();

  /* ---------- worlds ---------- */
  const track = $('.worlds-track'), cards = $$('.wc', track), wmBar = $('.worlds-meter b'), wmN = $('.wm-n');
  const setWorld = (p) => { wmBar.style.transform = `scaleX(${p})`; wmN.textContent = String(Math.min(6, Math.floor(p * 6) + 1)).padStart(2, '0'); };
  mm.add(desktop, () => {
    const dist = () => Math.max(0, track.scrollWidth - innerWidth);
    const tw = gsap.to(track, { x: () => -dist(), ease: 'none',
      scrollTrigger: { trigger: '.worlds', pin: '.worlds-pin', start: 'top top', end: () => `+=${dist()}`, scrub: 0.9, invalidateOnRefresh: true, onUpdate: (s) => setWorld(s.progress) } });
    cards.forEach((c) => {
      const m = c.querySelector('.wc-media');
      if (m) gsap.fromTo(m, { xPercent: -6 }, { xPercent: 6, ease: 'none', scrollTrigger: { trigger: c, containerAnimation: tw, start: 'left right', end: 'right left', scrub: true } });
      gsap.from(c, { y: 120, rotate: 2.5, opacity: 0, duration: 1.3, ease: 'expo.out', scrollTrigger: { trigger: c, containerAnimation: tw, start: 'left 96%' } });
    });
  });
  mm.add(`not (${desktop})`, () => {
    const onScroll = () => { const max = track.scrollWidth - track.clientWidth; setWorld(max > 0 ? Math.min(1, track.scrollLeft / max) : 1); };
    track.addEventListener('scroll', onScroll, { passive: true }); onScroll();
    cards.forEach((c) => gsap.from(c, { y: 60, opacity: 0, duration: 1, ease: 'expo.out', scrollTrigger: { trigger: '.worlds-track', start: 'top 88%' } }));
    return () => track.removeEventListener('scroll', onScroll);
  });
  // card videos play only while visible
  const io = new IntersectionObserver((es) => es.forEach((e) => { const v = e.target; if (e.isIntersecting) v.play().catch(() => {}); else v.pause(); }), { threshold: 0.15 });
  $$('.wc video').forEach((v) => io.observe(v));
  cards.forEach((c) => c.addEventListener('click', (e) => {
    if (e.target.closest('a')) return;
    const f = c.dataset.film;
    if (f !== undefined && f !== '') window.dispatchEvent(new CustomEvent('kx:world', { detail: +f }));
    else document.querySelector('#contact') && lenis.scrollTo('#contact', { duration: 1.6 });
  }));

  /* ---------- how it works: six columns, one opens per scroll beat ---------- */
  const lpCols = $$('.lp-col'), lpWrap = $('.lp-cols'), lpCount = $('.lp-count'), GROW = 5;
  const sizeOpen = () => { const k = GROW / (GROW + lpCols.length - 1);
    lpWrap.style.setProperty('--ow', `${lpWrap.clientWidth * k}px`); lpWrap.style.setProperty('--oh', `${lpWrap.clientHeight * k}px`); };
  sizeOpen(); ScrollTrigger.addEventListener('refreshInit', sizeOpen);
  let lpi = -1;
  const showStep = (i) => {
    if (i === lpi) return;
    const prev = lpi; lpi = i;
    lpCount.textContent = String(i + 1).padStart(2, '0');
    lpCols.forEach((c, k) => gsap.to(c, { flexGrow: k === i ? GROW : 1, duration: 1.1, ease: 'expo.inOut', overwrite: 'auto' }));
    if (prev >= 0) {
      const o = lpCols[prev];
      gsap.to(o.querySelector('.lp-bg'), { scaleY: 0, transformOrigin: '50% 0%', duration: 0.9, ease: 'expo.inOut', overwrite: true });
      gsap.to(o.querySelectorAll('.lp-open .ln > *, .lp-open .top > *'), { yPercent: -110, opacity: 0, duration: 0.45, ease: 'power3.in', overwrite: true,
        onComplete: () => gsap.set(o.querySelector('.lp-open'), { visibility: 'hidden' }) });
      gsap.to(o.querySelector('.lp-shut'), { opacity: 1, duration: 0.6, delay: 0.55, overwrite: true });
    }
    const n = lpCols[i], d = prev >= 0 ? 0.35 : 0;
    gsap.fromTo(n.querySelector('.lp-bg'), { scaleY: 0, transformOrigin: '50% 100%' }, { scaleY: 1, duration: 1, ease: 'expo.inOut', overwrite: true });
    gsap.to(n.querySelector('.lp-shut'), { opacity: 0, duration: 0.25, overwrite: true });
    gsap.set(n.querySelector('.lp-open'), { visibility: 'visible' });
    gsap.fromTo(n.querySelector('.lp-ghost'), { yPercent: 60, opacity: 0 }, { yPercent: 0, opacity: 1, duration: 1.3, delay: d, ease: 'expo.out', overwrite: true });
    gsap.set(n.querySelector('.top svg'), { yPercent: 0, opacity: 1, overwrite: true });
    gsap.fromTo(n.querySelectorAll('.top svg [pathLength]'), { strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: 1.4, delay: d + 0.15, stagger: 0.12, ease: 'power2.inOut', overwrite: true });
    gsap.fromTo(n.querySelectorAll('.lp-open .ln > *'), { yPercent: 110, opacity: 1 }, { yPercent: 0, duration: 1, delay: d + 0.1, stagger: 0.08, ease: 'expo.out', overwrite: true });
  };
  const lpST = ScrollTrigger.create({ trigger: '.loop', start: 'top top', end: '+=320%', pin: '.loop-pin', scrub: true,
    onUpdate: (st) => {
      const p = st.progress * lpCols.length, i = Math.min(lpCols.length - 1, Math.floor(p));
      showStep(i);
      gsap.set(lpCols[i].querySelector('.lp-bar i'), { scaleX: Math.min(1, p - i) });
    } });
  showStep(0);
  lpCols.forEach((c, k) => {
    const go = () => lenis.scrollTo(lpST.start + (lpST.end - lpST.start) * ((k + 0.5) / lpCols.length), { duration: 1.2 });
    c.addEventListener('click', go); c.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
  });

  /* ---------- numbers + marquee ---------- */
  $$('[data-count]').forEach((el) => {
    const o = { v: 0 }, to = +el.dataset.count;
    gsap.to(o, { v: to, duration: 2.2, ease: 'power3.out', scrollTrigger: { trigger: el, start: 'top 88%' }, onUpdate: () => { el.textContent = String(Math.round(o.v)).padStart(2, '0'); } });
  });
  gsap.from('.stat', { y: 70, opacity: 0, stagger: 0.12, duration: 1.3, ease: 'expo.out', scrollTrigger: { trigger: '.stats-grid', start: 'top 85%' } });
  const mq = $('.mq-track'); let mqx = 0, dir = -1;
  gsap.ticker.add((t, dt) => {
    const v = lenis.velocity || 0;
    if (Math.abs(v) > 0.5) dir = v > 0 ? -1 : 1;
    mqx += dir * (0.05 + Math.min(Math.abs(v), 60) * 0.02) * dt;
    const w = mq.scrollWidth / 2; if (mqx < -w) mqx += w; if (mqx > 0) mqx -= w;
    mq.style.transform = `translate3d(${mqx}px,0,0)`;
  });

  /* ---------- why: stacking image cards ---------- */
  const wy = $$('.wy');
  wy.forEach((c, i) => {
    gsap.fromTo(c.querySelector('.wy-img img'), { scale: 1.25 }, { scale: 1, ease: 'none', scrollTrigger: { trigger: c, start: 'top bottom', end: 'top 110px', scrub: true } });
    gsap.from(c.querySelectorAll('.k, h3, .body'), { y: 50, opacity: 0, stagger: 0.08, duration: 1.1, ease: 'expo.out', scrollTrigger: { trigger: c, start: 'top 75%' } });
    if (i === wy.length - 1) return;
    gsap.to(c, { scale: 0.92 + i * 0.015, opacity: 0.45, ease: 'none', scrollTrigger: { trigger: wy[i + 1], start: 'top bottom', end: 'top 110px', scrub: true } });
  });

  /* ---------- team: circle opens ---------- */
  const teamTl = gsap.timeline({ scrollTrigger: { trigger: '.team', start: 'top top', end: '+=170%', pin: '.team-pin', scrub: 0.8 } });
  teamTl.fromTo('.team-frame', { clipPath: 'circle(11% at 50% 56%)' }, { clipPath: 'circle(78% at 50% 50%)', ease: 'power2.inOut' }, 0)
    .fromTo('.team-img', { scale: 1.35 }, { scale: 1, ease: 'none' }, 0)
    .from('.team-copy > *', { y: 70, opacity: 0, stagger: 0.1, ease: 'power3.out', duration: 0.4 }, 0.45);

  /* ---------- contact: live office clocks ---------- */
  const clocks = $$('.clock[data-tz]');
  const tick = () => clocks.forEach((c) => { try { c.textContent = new Intl.DateTimeFormat('en-GB', { timeZone: c.dataset.tz, hour: '2-digit', minute: '2-digit' }).format(new Date()); } catch (e) {} });
  tick(); setInterval(tick, 20000);
  gsap.from('.office', { y: 80, opacity: 0, stagger: 0.12, duration: 1.2, ease: 'expo.out', scrollTrigger: { trigger: '.offices', start: 'top 85%' } });
  gsap.from('.direct a', { y: 30, opacity: 0, stagger: 0.08, duration: 1, ease: 'expo.out', scrollTrigger: { trigger: '.direct', start: 'top 92%' } });

  /* ---------- footer ---------- */
  gsap.from('.foot-col, .foot-brand', { y: 50, opacity: 0, stagger: 0.08, duration: 1.1, ease: 'expo.out', scrollTrigger: { trigger: '.foot-cols', start: 'top 92%' } });
  gsap.from('.foot-word span', { yPercent: 110, ease: 'expo.out', stagger: 0.06, duration: 1.5, scrollTrigger: { trigger: '.foot-word', start: 'top 98%' } });
  gsap.from('.foot-sun', { scaleY: 0, opacity: 0, duration: 1.6, ease: 'expo.out', delay: 0.4, scrollTrigger: { trigger: '.foot-word', start: 'top 98%' } });

  /* ---------- micro-interactions (desktop) ---------- */
  mm.add('(pointer: fine)', () => {
    $$('.magnetic, .btn, .all, .nav-b.red, .totop').forEach((b) => {
      const xTo = gsap.quickTo(b, 'x', { duration: 0.5, ease: 'power3' }), yTo = gsap.quickTo(b, 'y', { duration: 0.5, ease: 'power3' });
      b.addEventListener('mousemove', (e) => { const r = b.getBoundingClientRect(); xTo((e.clientX - r.left - r.width / 2) * 0.25); yTo((e.clientY - r.top - r.height / 2) * 0.35); });
      b.addEventListener('mouseleave', () => { xTo(0); yTo(0); });
    });
    $$('[data-tilt], .wc:not(.end)').forEach((c) => {
      c.addEventListener('mousemove', (e) => { const r = c.getBoundingClientRect(); gsap.to(c, { rotateY: ((e.clientX - r.left) / r.width - 0.5) * 6, rotateX: -((e.clientY - r.top) / r.height - 0.5) * 6, transformPerspective: 1100, duration: 0.7, ease: 'power3.out' }); });
      c.addEventListener('mouseleave', () => gsap.to(c, { rotateX: 0, rotateY: 0, duration: 0.9, ease: 'elastic.out(1,0.6)' }));
    });
  });
  /* ---------- shared: section transition — once a section has arrived, curtains in the previous section's colour
     lift off it one after another (created after the pinned sections so positions include the pin spacing) ---------- */
  $$('[data-strips]').forEach((sec) => {
    let prev = sec.previousElementSibling;
    if (!prev || prev.tagName === 'SCRIPT') prev = document.querySelector('main')?.lastElementChild;
    while (prev && prev.classList.contains('pin-spacer')) prev = prev.firstElementChild;
    const bg = prev ? getComputedStyle(prev).backgroundColor : '';
    const n = innerWidth < 760 ? 5 : 8;
    const wrap = document.createElement('div');
    wrap.className = 'strips'; wrap.setAttribute('aria-hidden', 'true');
    wrap.innerHTML = '<i></i>'.repeat(n);
    if (bg && bg !== 'rgba(0, 0, 0, 0)') wrap.style.setProperty('--pc', bg);
    sec.prepend(wrap);
    const tl = gsap.timeline({ paused: true, onComplete: () => wrap.classList.add('done'), onReverseComplete: () => wrap.classList.remove('done') })
      .to(wrap.children, { scaleY: 0, duration: 1.05, ease: 'expo.inOut', stagger: 0.075 });
    ScrollTrigger.create({ trigger: sec, start: 'top 45%', onEnter: () => { wrap.classList.remove('done'); tl.play(); }, onLeaveBack: () => { wrap.classList.remove('done'); tl.reverse(); } });
  });
  ScrollTrigger.sort();
  if (reduced) ScrollTrigger.getAll().forEach((t) => t.animation?.progress(1));
}

/* ======================================================= our story: words light up, film pills open in the sentence */
function initStatement() {
  const text = $('[data-pills]'); if (!text) return;
  $('.st-steps').innerHTML = STORY.steps.map((s) => `<div class="st-step"><span class="mono">${s.n}</span><h3>${s.t}</h3><p>${s.d}</p></div>`).join('');
  const split = SplitText.create(text, { type: 'words', wordsClass: 'word' });
  const seq = [...text.querySelectorAll('.word, .pill')];
  const pills = seq.filter((el) => el.classList.contains('pill'));
  gsap.set(split.words, { opacity: 0.13 });
  gsap.set(pills, { scale: 0, opacity: 0 });
  const tl = gsap.timeline({ scrollTrigger: { trigger: text, start: 'top 80%', end: 'bottom 50%', scrub: 0.6 } });
  seq.forEach((el, i) => {
    const at = i / seq.length;
    if (el.classList.contains('pill')) tl.to(el, { scale: 1, opacity: 1, duration: 0.07, ease: 'back.out(2.2)' }, at);
    else tl.to(el, { opacity: 1, color: /control|matters/i.test(el.textContent) ? '#c8102e' : '#2b1912', duration: 0.035, ease: 'none' }, at);
  });
  // clips load and play only while they are on screen
  const io = new IntersectionObserver((es) => es.forEach((e) => {
    const v = e.target;
    if (e.isIntersecting) { if (!v.src && v.dataset.src) v.src = v.dataset.src; v.play().catch(() => {}); } else v.pause();
  }), { rootMargin: '200px' });
  pills.forEach((p) => io.observe(p.querySelector('video')));
  gsap.from('.st-step', { y: 40, opacity: 0, duration: 1.2, ease: 'expo.out', stagger: 0.1, scrollTrigger: { trigger: '.st-steps', start: 'top 90%' } });
}

function buildMarkup() {
  $('.worlds-track').innerHTML = WORLDS.map((w) => `
    <article class="wc" data-hover data-film="${w.film ?? ''}" aria-label="${w.title}">
      <div class="wc-media">${w.video
        ? `<video muted loop playsinline preload="none" poster="${w.poster}" src="${w.video}"></video>`
        : `<img src="${w.img}" alt="" loading="lazy">`}</div>
      <i class="wc-sweep"></i>
      <div class="wc-top"><span class="wc-n">${w.n}</span><span class="wc-ic">${icon(w.icon)}</span></div>
      ${w.video ? '<span class="wc-film">Live in the film</span>' : ''}
      <div class="wc-body">
        <div><span class="wc-jp">${w.jp}</span><h3>${w.title.replace('&', '&amp;')}</h3><p class="wc-tag">${w.tag}</p></div>
        <ul class="wc-mods">${w.mods.map((m) => `<li>${m}</li>`).join('')}</ul>
      </div>
    </article>`).join('') + `
    <article class="wc end"><p class="eyebrow">One core</p><h3 class="h-l">Six worlds.<br><em>One intelligence.</em></h3><div><a class="btn" href="#contact" data-hover>Book a walkthrough <span>→</span></a></div><i class="sun"></i></article>`;
  const STEP_IC = [
    '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/><path d="M3 17.5l9 5 9-5"/>',
    '<path d="M3 20h18"/><path d="M4 16l5-5 4 3 7-8"/><path d="M15 6h5v5"/>',
    '<circle cx="6" cy="6" r="2.5"/><circle cx="6" cy="18" r="2.5"/><circle cx="18" cy="12" r="2.5"/><path d="M8.5 6c5 0 4 6 7 6M8.5 18c5 0 4-6 7-6"/>',
    '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 3v5h-5"/><circle cx="12" cy="12" r="2"/>'];
  const svg = (p, draw) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${draw ? p.replace(/<(path|circle)/g, '<$1 pathLength="1" stroke-dasharray="1"') : p}</svg>`;
  $('.lp-cols').innerHTML = LOOP.map(([t, d], i) => { const n = String(i + 1).padStart(2, '0'); return `
    <div class="lp-col" role="button" tabindex="0" aria-label="Step ${n}: ${t}">
      <span class="lp-bg"></span>
      <span class="lp-shut"><small>${n}</small><span class="vt">${t}</span>${svg(STEP_IC[i])}</span>
      <span class="lp-open"><span class="top"><span class="lp-ghost">${n}</span>${svg(STEP_IC[i], true)}</span>
        <span class="txt"><span class="ln"><small>Step ${n} of 06</small></span><span class="ln"><h3>${t}</h3></span><span class="ln"><p>${d}</p></span><span class="lp-bar"><i></i></span></span></span>
    </div>`; }).join('');
  const words = ['Manufacturing', 'Real Estate', 'AI Agents', 'AI Workshop', 'Recruitment', 'IoT', '<span class="jp">カイロクス</span>'];
  const row = words.map((w) => `<span>${w}<i></i></span>`).join('');
  $('.mq-track').innerHTML = row + row;
}
