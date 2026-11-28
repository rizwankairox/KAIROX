// All copy + media in one place.
import heroTrack from './data/hero-hotspots.json';

export const HERO = {
  video: './media/hero.mp4', videoMobile: './media/hero-720.mp4', poster: './media/hero-poster.jpg', track: heroTrack,
  hotspots: [
    { key: 'tower', title: 'Kairox HQ', text: 'One central intelligence that runs all six worlds — from Tokyo and Chennai.' },
    { key: 'ops', title: 'Operations centre', text: 'Orders, projects and hiring pipelines — coordinated by AI, approved by people.' },
    { key: 'entrance', title: 'Kairox robotaxi', text: 'Autonomous, on time, every time. AI that moves the real world.' },
    { key: 'pad', title: 'Kairox helipad', text: 'The Kairox helicopter lands on HQ — fast, connected and always moving, like our AI.' },
  ],
};

// The Emons-style film: one continuous video = [loop][bridge][loop][bridge]...  (frame numbers @ FILM.fps)
// Rendered in Blender (HQ + bridge to the factory) and Kling (factory, real estate, AI agents).
export const FILM = {
  src: './media/kairox-film.mp4', srcMobile: './media/kairox-film-720.mp4', poster: './media/kairox-film-poster.jpg', fps: 30,
};

// Phase 0 = HQ. 1..6 = the six worlds. `view` = where the camera "looks" until each world gets its own render.
export const PHASES = [
  { n: '00', icon: 'hq', film: { start: 0, end: 359 }, short: 'Kairox HQ', eyebrow: 'カイロクス', kicker: 'Deep tech beyond AI',
    title: 'Intelligence,<br>built for <em>reality.</em>',
    lead: 'One central intelligence powering six worlds — from factory floors and construction sites to classrooms, hiring teams and connected machines.',
    view: { s: 1, x: 0, y: 0 } },
  { n: '01', icon: 'gear', film: { start: 460, end: 683, in: { start: 360, end: 459 } }, short: 'Manufacturing', eyebrow: '製造', kicker: 'World 01',
    title: 'Manufacturing <em>Intelligence</em>',
    lead: 'AI that runs order intake, procurement, production, quality and dispatch as one living system — people approve what matters.',
    tags: ['Order Intelligence', 'Autonomous Procurement', 'Production Autopilot', 'AI Vision & Quality'],
    view: { s: 1.35, x: 18, y: 8 } },
  { n: '02', icon: 'tower', film: { start: 774, end: 997, in: { start: 684, end: 773 } }, short: 'Real Estate', eyebrow: '不動産', kicker: 'World 02',
    title: 'Real Estate <em>Intelligence</em>',
    lead: 'Kairox OPEX AI for real estate and construction — see the risk before it becomes the delay.',
    tags: ['ProjectFlow', 'SiteSense AI', 'Resolve AI'],
    view: { s: 1.5, x: -16, y: 14 } },
  { n: '03', icon: 'bot', film: { start: 1098, end: 1321, in: { start: 998, end: 1097 } }, short: 'AI Agents', eyebrow: 'エージェント', kicker: 'World 03',
    title: 'AI Tools <em>&amp; Agents</em>',
    lead: 'Agents that act — not just answer. Sales, support, voice, research and operations, live within weeks.',
    tags: ['Sales', 'Support', 'Voice AI', 'Research', 'Operations'],
    view: { s: 1.45, x: -6, y: -14 } },
  { n: '04', icon: 'cap', short: 'AI Workshop', eyebrow: 'ワークショップ', kicker: 'World 04',
    title: 'AI <em>Workshop</em>',
    lead: 'From curious to capable — hands-on AI from Grade 7 to a startup prototype.',
    tags: ['AI Explorer', 'AI Builder', 'AI Specialist'],
    view: { s: 1.3, x: 22, y: -10 } },
  { n: '05', icon: 'people', short: 'Recruitment', eyebrow: '採用', kicker: 'World 05',
    title: 'AI <em>Recruitment</em>',
    lead: 'AI sources, screens and shortlists. People make the final call.',
    tags: ['AI Recruitment', 'Automation', 'Executive Hiring'],
    view: { s: 1.4, x: -20, y: -4 } },
  { n: '06', icon: 'signal', short: 'IoT', eyebrow: 'IoT・自動化', kicker: 'World 06',
    title: 'IoT <em>&amp; Automation</em>',
    lead: 'Sensors that don’t just report — they respond. Facilities, factories and fleets that look after themselves.',
    tags: ['Smart Facility', 'Smart Factory', 'Fleet'],
    view: { s: 1.55, x: 8, y: 18 } },
];

const M = './media/worlds/';
export const WORLDS = [
  { n: '01', icon: 'gear', jp: '製造', title: 'Manufacturing Intelligence', tag: 'From order to dispatch — one mind runs the floor.', film: 1,
    video: M + 'factory.mp4', poster: M + 'factory.webp', mods: ['Order Intelligence', 'Autonomous Procurement', 'Production Autopilot', 'AI Vision & Quality'] },
  { n: '02', icon: 'tower', jp: '不動産', title: 'Real Estate Intelligence', tag: 'See the risk before it becomes the delay.', film: 2,
    video: M + 'realestate.mp4', poster: M + 'realestate.webp', mods: ['ProjectFlow', 'SiteSense AI', 'Resolve AI'] },
  { n: '03', icon: 'bot', jp: 'エージェント', title: 'AI Tools & Agents', tag: 'Agents that act — not just answer.', film: 3,
    video: M + 'agents.mp4', poster: M + 'agents.webp', mods: ['Sales', 'Customer Support', 'Voice AI', 'Research', 'Marketing', 'Operations'] },
  { n: '04', icon: 'cap', jp: 'ワークショップ', title: 'AI Workshop', tag: 'From curious to capable — Grade 7 upward.',
    img: M + 'workshop.webp', mods: ['AI Explorer · Gr 7–9', 'AI Builder · Gr 10–12', 'AI Specialist'] },
  { n: '05', icon: 'people', jp: '採用', title: 'AI Recruitment', tag: 'AI finds the talent. People make the call.',
    img: M + 'recruitment.webp', mods: ['AI Recruitment', 'Recruitment Automation', 'Specialist & Executive Hiring'] },
  { n: '06', icon: 'signal', jp: 'IoT・自動化', title: 'IoT & Automation', tag: 'Sensors that don’t just report — they respond.',
    img: M + 'iot.webp', mods: ['Smart Facility', 'Smart Factory', 'Fleet'] },
];

// The three steps under the Our story statement
export const STORY = {
  steps: [
    { n: '01 · HQ', t: 'One core', d: 'Every world reports to one intelligence at Kairox HQ — orders, sites, agents and machines.' },
    { n: '02 · Flight', t: 'It goes where the work is', d: 'The same mind travels out to factories, sites and teams — no new system to learn.' },
    { n: '03 · Floor', t: 'And runs it, live', d: 'It opens the floor up, sees everything at once and acts. People approve what matters.' },
  ],
};

export const LOOP = [
  ['Observe', 'Every order, sensor, site camera and conversation becomes signal.', M + 'factory.webp'],
  ['Understand', 'Context from your data, your rules and your people.', M + 'agents.webp'],
  ['Predict', 'Shortages, delays and risks — before they happen.', M + 'realestate.webp'],
  ['Decide', 'Options ranked. People approve what matters.', M + 'hq.webp'],
  ['Act', 'Purchase orders drafted, alerts sent, agents dispatched.', M + 'iot.webp'],
  ['Learn', 'Every outcome makes the next decision sharper.', M + 'workshop.webp'],
];

export const WHY = [
  { k: '01', t: 'Built for reality', d: 'We ship systems that run factories, sites and teams — not demos. Success is measured on the floor, not in a slide.', img: M + 'factory.webp' },
  { k: '02', t: 'People stay in control', d: 'AI drafts, predicts and acts — humans approve every decision that matters. Clear audit trails, always.', img: M + 'agents.webp' },
  { k: '03', t: 'Japanese discipline', d: 'Seven years in Japan shaped how we build: precise, reliable, quietly excellent.', img: M + 'hq.webp' },
  { k: '04', t: 'Live in weeks', d: 'Most first agents and modules go live within weeks, on top of the tools you already use.', img: M + 'realestate.webp' },
];

export const ICONS = {
  hq: '<path d="M4 21V8l8-5 8 5v13"/><path d="M9 21v-6h6v6"/>',
  gear: '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M4.6 4.6l2.1 2.1M17.3 17.3l2.1 2.1M2.5 12h3M18.5 12h3M4.6 19.4l2.1-2.1M17.3 6.7l2.1-2.1"/>',
  tower: '<path d="M5 21V6l7-3v18M12 9h7v12M8 8h1M8 12h1M8 16h1M15 13h1M15 17h1M3 21h18"/>',
  bot: '<rect x="5" y="8" width="14" height="11" rx="3"/><path d="M12 4v4M9.5 13h.01M14.5 13h.01M9.5 16.5h5"/>',
  cap: '<path d="M2 9.5l10-5 10 5-10 5z"/><path d="M6 11.5v4.5c3.5 2.2 8.5 2.2 12 0v-4.5M22 9.5v5"/>',
  people: '<circle cx="9" cy="8" r="3"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><circle cx="17" cy="9" r="2.4"/><path d="M17 14c2.6 0 4 2 4 5"/>',
  signal: '<path d="M12 12v9M8.5 8.5a5 5 0 0 1 7 0M5.5 5.5a9.2 9.2 0 0 1 13 0"/><circle cx="12" cy="11" r="1"/>',
};
export const icon = (k) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[k]}</svg>`;
