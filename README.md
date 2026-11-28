# Kairox AI Tech — landing page

An Emons-style cinematic site. The hero is a Blender-rendered film. The rest of the page uses smooth scroll and animates as you scroll.

**Stack:** Vite · GSAP (ScrollTrigger, SplitText) · Lenis smooth scroll · Blender Cycles (hero film)

## Open it
- **Quick look:** open `dist/index.html` through a local server (`npm run preview`), or deploy the `dist/` folder.
- **Develop:** `npm install`, then `npm run dev` (opens http://localhost:5173).
- **Build:** `npm run build` writes `dist/`. Upload that folder to Vercel, Netlify or Cloudflare Pages.

> Browsers block video and fonts on `file://` pages, so always view the site through `npm run dev` or `npm run preview`, or host it.

## Page flow
1. **Logo intro.** The K draws itself, the copper arc sweeps in, AIROX rises, the red sun comes up with カイロクス, the tagline spreads out, and the logo flies into the nav.
2. **Hero.** The Blender film loops full-screen. The page pins here: each scroll moves to the next world and the card changes. The `+` hotspots follow the buildings in the video, and the numbered tabs jump straight to a world.
3. **Manifesto.** Words light up as you read them, and a red sun rises behind them.
4. **Six worlds.** Cards scroll sideways on desktop, with tilt and hover effects. On phones they stack vertically.
5. **How it works.** A pinned loop: Observe → Understand → Predict → Decide → Act → Learn.
6. **Stats.** Numbers count up as they come into view.
7. **Why Kairox.** Stacked cards that scale back as the next one arrives.
8. **Marquee.** A strip that reacts to how fast you scroll.
9. **Team.** A red-sun circle opens into the group photo. **Add your photo at `public/media/team.jpg`**, then run `npm run build`.
10. **Founder** and **Contact** (magnetic buttons, tilting office cards).
11. **Footer.** The giant KAIROX letters rise, with the red sun behind them.

Other touches: a custom cursor on desktop, a nav that hides when you scroll down and comes back when you scroll up, a circular-reveal mobile menu, and support for reduced-motion settings.

## Edit content
All the text lives in `src/content.js`: hero worlds, the six world cards, the loop steps, Why Kairox and the hotspot text.

## Hero film (Blender)
- The scene is built in `blender/kairox_hq.py`. Run it in Blender to rebuild the scene.
- Render it on the GPU: 360 frames, about 4 seconds per frame on an RTX 5060.
- Encode `public/media/hero.mp4` (1080p) and `hero-720.mp4` (mobile). Hotspot positions are in `src/data/hero-hotspots.json`.
