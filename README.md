# Sauti 2050 — landing page

Landing page for **Sauti 2050**, a WhatsApp service that helps young Tanzanians understand
*Dira ya Maendeleo ya Taifa 2050* (Tanzania Development Vision 2050), follow sector progress and
share their views. Copy is in Kiswahili.

> **WhatsApp backend:** the Python + SQL service that runs the bot itself (Meta webhook, Dira AI,
> Dira Tracker, weekly polls, staff dashboard and a WhatsApp simulator) lives in [`backend/`](backend/README.md).

The layout and motion are inspired by the structure of broworks.net (colour-blocked sections,
grotesk + italic-serif headlines, card wheel, odometer stats, cursor image trail). All copy,
imagery, branding and code are original to this project.

## Colours

White plus the four colours of the Tanzania flag, used in the flag's own order down the page:

| Colour | Hex | Used for |
| --- | --- | --- |
| Green | `#1EB53A` | Hero, primary "Wasiliana" button, step 1 card |
| Yellow | `#FCD116` | Thin diagonal stripes between every colour block, figures, highlights |
| Black | `#000000` | The Dira 2050 band, FAQ, footer, primary buttons |
| Blue | `#00A3DD` | Dira AI section, step 4 card |
| White | `#FFFFFF` | Base for all content sections and cards |

Colour blocks meet on a diagonal (lower-left to upper-right, like the flag) with a yellow stripe
along the edge — see `.flag-edge` in `src/styles/global.css`. Text on green, yellow and blue is
black, because white text on those colours fails contrast; text on black is white with yellow accents.

## Stack

- React 19 + Vite
- GSAP 3 (ScrollTrigger) + `@gsap/react` for scroll and load animations
- Lenis for smooth scrolling (desktop, fine pointer only)
- Fonts: Bricolage Grotesque (sans) and Fraunces Italic (accent), self-hosted via Fontsource

## Run it

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # production build in dist/
npm run preview  # serve the production build
```

## Page sections

| Section (id) | Purpose | Inspo pattern |
| --- | --- | --- |
| Hero (`#top`) | Welcome / Home | Yellow hero, rotating card wheel, pinned while the next section slides over |
| Sources strip | Official documents behind the answers | Logo marquee |
| About (`#kuhusu`) | Explains the project | Two-column intro + parallax image cards |
| Services (`#huduma`) | Dira AI · Dira Tracker · Sauti Yangu | Cursor image trail (auto-plays when idle / on touch) |
| How it works (`#jinsi`) | From "Habari" to a sourced answer | Glass bento cards over moving colour fields |
| Dira 2050 (`#dira`, `#nguzo`) | Policy and vision education | Odometer stats with curved section edges + card marquee |
| Youth opportunities (`#fursa`, `#programu`) | Jobs, training, capital | Case-study cards with hover blur + verified programme links |
| Toa Sauti Yako (`#toa-sauti`) | Weekly poll and feedback | Interactive sample poll |
| Dira AI (`#dira-ai`) | Q&A chatbot | Chat card with typed, sourced answers |
| FAQ (`#maswali`) | Common questions | Two-column accordion |
| Contact (`#wasiliana`) | Contact and partnerships | Photo CTA + partnership form |
| Footer | Links and info | White card that rises from under the page |

## Where things live

- `src/data/content.js` — all project copy (nav, hero, about, FAQ, contact, footer…)
- `src/data/dira.js` — Dira 2050 facts, sector cards, youth programmes, Dira AI demo answers (with sources)
- `src/data/images.js` — photo URLs
- `src/components/` — one component (+ CSS) per section; shared pieces in `src/components/ui/`
- `src/lib/motion.js` — GSAP/ScrollTrigger registration, Lenis smooth scroll, scroll helpers

## Before launch

- [ ] Replace `site.whatsappUrl` in `src/data/content.js` with the approved WhatsApp number / wa.me link.
- [ ] Connect the partnership form in `src/components/Contact.jsx` to a real endpoint (it only logs to the console now).
- [ ] Replace the hot-linked Unsplash photos in `src/data/images.js` with Sauti 2050's own photos (or self-host them).
- [ ] Add real links for the social icons and the privacy / terms / consent pages in the footer.
- [ ] Have the content lead review all Dira 2050 facts in `src/data/dira.js` against the final official documents.
