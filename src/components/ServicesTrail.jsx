import { useEffect, useRef } from 'react'
import { reducedMotion } from '../lib/motion'
import SplitHeading from './ui/SplitHeading'
import Button from './ui/Button'
import Icon from './ui/Icon'
import { trail, site } from '../data/content'
import './ServicesTrail.css'

const MIN_INTERVAL = 90 // ms between spawns
const IDLE_AFTER = 1800 // ms without pointer movement before the auto-trail starts

/**
 * "Rotating image trail": moving the pointer across the section leaves a
 * trail of tilted photo cards that pop in and spin away. When the pointer is
 * idle (or on touch screens) the trail draws itself along a figure-eight.
 */
export default function ServicesTrail() {
  const root = useRef(null)
  const layer = useRef(null)

  useEffect(() => {
    if (reducedMotion()) return
    const area = root.current
    const host = layer.current
    let index = 0
    let last = null
    let lastSpawn = 0
    let lastPointer = 0
    let inView = false
    let raf = 0

    const step = () => Math.max(110, area.clientWidth * 0.065)

    const spawn = (x, y) => {
      const item = trail.images[index]
      index = (index + 1) % trail.images.length
      const card = document.createElement('div')
      card.className = 'trail-card'
      card.style.left = `${x}px`
      card.style.top = `${y}px`
      card.style.setProperty('--r', `${(Math.random() * 18 - 9).toFixed(1)}deg`)
      const img = document.createElement('img')
      img.src = item.src
      img.alt = ''
      img.draggable = false
      card.appendChild(img)
      if (item.label) {
        const label = document.createElement('span')
        label.className = 'trail-card__label'
        label.textContent = item.label
        card.appendChild(label)
      }
      host.appendChild(card)
      void card.offsetWidth
      card.classList.add('is-in')
      setTimeout(() => card.classList.replace('is-in', 'is-out'), 450)
      setTimeout(() => card.remove(), 1350)
      last = { x, y }
      lastSpawn = performance.now()
    }

    const maybeSpawn = (x, y) => {
      if (performance.now() - lastSpawn < MIN_INTERVAL) return
      if (!last || Math.hypot(x - last.x, y - last.y) >= step()) spawn(x, y)
    }

    const onMove = (e) => {
      const r = area.getBoundingClientRect()
      const x = e.clientX - r.left
      const y = e.clientY - r.top
      lastPointer = performance.now()
      if (x < 0 || y < 0 || x > r.width || y > r.height) {
        last = null
        return
      }
      maybeSpawn(x, y)
    }

    const auto = () => {
      raf = requestAnimationFrame(auto)
      if (!inView || document.hidden || performance.now() - lastPointer < IDLE_AFTER) return
      const t = performance.now() * 0.00066 // time-based so the path speed ignores frame rate
      const w = area.clientWidth
      const h = area.clientHeight
      const x = w / 2 + w * 0.36 * Math.sin(t)
      const y = h / 2 + h * 0.3 * Math.sin(t * 2)
      maybeSpawn(x, y)
    }

    const io = new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting
    })
    io.observe(area)
    area.addEventListener('mousemove', onMove)
    raf = requestAnimationFrame(auto)

    return () => {
      io.disconnect()
      area.removeEventListener('mousemove', onMove)
      cancelAnimationFrame(raf)
      host.replaceChildren()
    }
  }, [])

  return (
    <section className="trail" id="huduma" ref={root}>
      <div className="trail__layer" ref={layer} aria-hidden="true" />

      {/* keeps trail photos warm in the cache before they are needed */}
      <div className="trail__preload" aria-hidden="true">
        {trail.images.map((im) => (
          <img key={im.src} src={im.src} alt="" loading="lazy" />
        ))}
      </div>

      {/* static collage for reduced-motion users */}
      <div className="trail__static" aria-hidden="true">
        {trail.images.slice(0, 3).map((im, i) => (
          <img key={im.src} src={im.src} alt="" loading="lazy" style={{ '--n': i }} />
        ))}
      </div>

      <div className="container trail__content">
        <span className="eyebrow" data-reveal>
          {trail.eyebrow}
        </span>
        <SplitHeading className="h2 trail__title" text={trail.title} />
        <p className="lead trail__lead" data-reveal>
          {trail.lead}
        </p>
        <ul className="trail__services" data-reveal>
          {trail.services.map((s) => (
            <li key={s.name}>
              <a href={s.href} className={`trail__service tone-${s.tone}`}>
                <span className="trail__service-icon">
                  <Icon name={s.icon} size={22} />
                </span>
                <span>
                  <b>{s.name}</b>
                  <small>{s.text}</small>
                </span>
              </a>
            </li>
          ))}
        </ul>
        <div data-reveal>
          <Button href={site.whatsappUrl} external icon={<Icon name="whatsapp" className="btn__icon" />}>
            {trail.cta}
          </Button>
        </div>
      </div>
    </section>
  )
}
