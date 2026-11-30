import { useRef } from 'react'
import { gsap, ScrollTrigger, useGSAP, reducedMotion } from '../lib/motion'
import SplitHeading from './ui/SplitHeading'
import Odometer from './ui/Odometer'
import ArcEdge from './ui/ArcEdge'
import Button from './ui/Button'
import { stats } from '../data/content'
import './DiraStats.css'

const ROLL = 1.6
const LIFT = 0.6
const ITEM_STAGGER = 0.15
const DIGIT_STAGGER = 0.06

export default function DiraStats() {
  const root = useRef(null)

  useGSAP(
    () => {
      if (reducedMotion()) return
      const tl = gsap.timeline({ paused: true })
      gsap.utils.toArray('[data-odometer]', root.current).forEach((odo, k) => {
        const at = k * ITEM_STAGGER
        const rollers = gsap.utils.toArray('.odo__roller', odo)
        // a placeholder "0" flies off while the real number lifts into place
        tl.fromTo(odo.querySelector('.odo__zero'), { autoAlpha: 1, x: 0, y: 0 }, { autoAlpha: 0, x: '-0.6em', y: '-1.1em', duration: LIFT, ease: 'power2.out' }, at)
        tl.fromTo(odo.querySelector('.odo__num'), { yPercent: 105 }, { yPercent: 0, duration: LIFT, ease: 'power2.out' }, at)
        rollers.forEach((r, i) => {
          const digit = Number(r.dataset.digit)
          tl.fromTo(
            r,
            { yPercent: 0 },
            { yPercent: -((10 + digit) / 20) * 100, duration: ROLL, ease: 'power3.out' },
            at + (rollers.length - 1 - i) * DIGIT_STAGGER,
          )
        })
      })
      ScrollTrigger.create({
        trigger: root.current.querySelector('.stats__list'),
        start: 'top 82%',
        once: true,
        onEnter: () => tl.play(),
      })
    },
    { scope: root },
  )

  return (
    <section className="stats" id="dira" ref={root}>
      <ArcEdge mode="reveal" color="var(--white)" />
      <div className="container stats__grid">
        <div className="stats__text">
          <span className="eyebrow" data-reveal>
            {stats.eyebrow}
          </span>
          <SplitHeading className="h2" text={stats.title} />
          <p className="lead" data-reveal>
            {stats.lead}
          </p>
          <div data-reveal>
            <Button href="#nguzo" variant="mint-dark">
              {stats.cta}
            </Button>
          </div>
        </div>
        <div className="stats__list">
          {stats.items.map((s) => (
            <div className="stat" key={s.label}>
              <Odometer value={s.value} className="stat__value" />
              <p className="stat__label">{s.label}</p>
            </div>
          ))}
        </div>
      </div>
      <div className="container">
        <ol className="stats__timeline" data-reveal>
          {stats.timeline.map((t) => (
            <li key={t.date}>
              <span className="stats__date">{t.date}</span>
              <span className="stats__event">{t.text}</span>
            </li>
          ))}
        </ol>
        <p className="stats__source">{stats.source}</p>
      </div>
      <ArcEdge mode="cover" color="var(--white)" />
    </section>
  )
}
