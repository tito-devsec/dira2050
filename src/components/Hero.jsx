import { useRef } from 'react'
import { gsap, ScrollTrigger, useGSAP, DESKTOP_MOTION, reducedMotion } from '../lib/motion'
import SplitHeading from './ui/SplitHeading'
import Button from './ui/Button'
import Icon from './ui/Icon'
import HeroCard from './HeroCard'
import { hero, site } from '../data/content'
import './Hero.css'

/*
 * Yellow hero with the radial card wheel. The wheel is a pure CSS animation
 * (one full turn every 100s, never paused) — 16 cards spaced 22.5° apart on a
 * large circle so every card keeps a clear gap from its neighbours.
 */
export default function Hero() {
  const root = useRef(null)

  useGSAP(
    () => {
      const q = gsap.utils.selector(root)
      if (!reducedMotion()) {
        gsap
          .timeline({ delay: 0.1 })
          .from(q('.hero__eyebrow'), { y: 24, autoAlpha: 0, duration: 0.9, ease: 'expo.out' })
          .from(q('[data-split="load"] .w'), { yPercent: 118, duration: 1.25, ease: 'expo.out', stagger: 0.055 }, '<0.05')
          .from(q('[data-hero-fade]'), { y: 32, autoAlpha: 0, duration: 1.1, ease: 'expo.out', stagger: 0.09 }, '-=0.95')
      }

      // Desktop: hold the hero in place while the next section slides over it.
      const mm = gsap.matchMedia()
      mm.add(DESKTOP_MOTION, () => {
        ScrollTrigger.create({
          trigger: root.current,
          start: 'bottom bottom',
          end: '+=80%',
          pin: true,
          pinSpacing: false,
        })
      })
    },
    { scope: root },
  )

  const cards = [...hero.cards, ...hero.cards]

  return (
    <section className="hero" id="top" ref={root}>
      <div className="container hero__inner">
        <span className="eyebrow hero__eyebrow">{hero.eyebrow}</span>
        <SplitHeading as="h1" className="display hero__title" text={hero.title} onLoad />
        <p className="lead hero__lead" data-hero-fade>
          {hero.lead}
        </p>
        <div className="hero__ctas" data-hero-fade>
          <Button href={site.whatsappUrl} external icon={<Icon name="whatsapp" className="btn__icon" />}>
            {hero.cta}
          </Button>
          <Button href="#jinsi" variant="white">
            {hero.cta2}
          </Button>
        </div>
      </div>

      <div className="hero__stage">
        <ul className="hero__wheel" style={{ '--total': cards.length }} aria-hidden="true">
          {cards.map((card, i) => (
            <li key={i} className="hero__card" style={{ '--i': i }}>
              <HeroCard card={card} eager={i < 3} />
            </li>
          ))}
        </ul>

        <div className="hero__badge" data-hero-fade>
          <span className="hero__badge-icon">
            <Icon name="whatsapp" size={30} />
          </span>
          <span className="hero__badge-text">
            <span className="hero__badge-top">{hero.badge.top}</span>
            <strong>{hero.badge.handle}</strong>
          </span>
        </div>
      </div>
    </section>
  )
}
