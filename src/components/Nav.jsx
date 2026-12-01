import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { gsap, scrollToTarget, lockScroll, reducedMotion } from '../lib/motion'
import Logo from './ui/Logo'
import Button from './ui/Button'
import Icon from './ui/Icon'
import Marquee from './ui/Marquee'
import { nav, banner } from '../data/content'
import './Nav.css'

const HOVER_ENTER = 120 // ms before a hovered menu opens (0 when one is already open)
const HOVER_LEAVE = 150 // ms grace period when the pointer leaves the nav

/*
 * Desktop: white pill nav. Hovering a menu widens the pill and drops a separate
 * white panel beneath it ("… zote →" header + four image cards). Switching menus
 * slides the cards in from the direction you moved; the panel height morphs.
 * Mobile: the pill grows to full height and the links reveal one by one.
 */
export default function Nav() {
  const bg = useRef(null)
  const bar = useRef(null)
  const dd = useRef(null)
  const panels = useRef({})
  const mobile = useRef(null)
  const timers = useRef({ enter: 0, leave: 0 })
  const shown = useRef(null) // panel currently on screen
  const tl = useRef(null)

  const [active, setActive] = useState(null)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [mobileGroup, setMobileGroup] = useState(null)
  const [scrolled, setScrolled] = useState(false)

  const ids = nav.dropdowns.map((d) => d.id)

  /* desktop: warm the mega-menu photos once the page has settled */
  useEffect(() => {
    if (!window.matchMedia('(min-width: 992px)').matches) return
    const idle = window.requestIdleCallback || ((fn) => setTimeout(fn, 1))
    const t = setTimeout(() => idle(() => prime()), 2500)
    return () => clearTimeout(t)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  /* hide the announcement strip once the page leaves the top */
  useEffect(() => {
    let raf = 0
    const onScroll = () => {
      cancelAnimationFrame(raf)
      raf = requestAnimationFrame(() => setScrolled(window.scrollY > 40))
    }
    onScroll()
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => {
      cancelAnimationFrame(raf)
      window.removeEventListener('scroll', onScroll)
    }
  }, [])

  /* desktop dropdown choreography: open / switch / close */
  useLayoutEffect(() => {
    const prev = shown.current
    const next = active
    if (prev === next) return
    shown.current = next

    const D = (v) => (reducedMotion() ? 0 : v)
    const panel = (id) => panels.current[id]
    const fades = (id) => panel(id).querySelectorAll('[data-fade]')
    tl.current?.kill()
    const t = gsap.timeline()

    ids.forEach((id) => {
      if (id !== prev && id !== next) gsap.set(panel(id), { autoAlpha: 0 })
    })

    if (next && !prev) {
      gsap.set(panel(next), { autoAlpha: 1 })
      gsap.set(fades(next), { autoAlpha: 0, x: 0, y: 8 })
      t.fromTo(dd.current, { height: 0 }, { height: panel(next).offsetHeight, duration: D(0.55), ease: 'power3.out' }, 0)
      t.to(fades(next), { autoAlpha: 1, y: 0, duration: D(0.45), stagger: { amount: D(0.35) }, ease: 'power3.out' }, D(0.05))
    } else if (next && prev) {
      const dir = ids.indexOf(next) > ids.indexOf(prev) ? 1 : -1
      t.to(fades(prev), { autoAlpha: 0, x: -30 * dir, duration: D(0.3), ease: 'power2.in' }, 0)
      t.set(panel(prev), { autoAlpha: 0 }, D(0.3))
      t.to(dd.current, { height: panel(next).offsetHeight, duration: D(0.6), ease: 'power3.out' }, D(0.05))
      t.set(panel(next), { autoAlpha: 1 }, D(0.15))
      t.fromTo(
        fades(next),
        { autoAlpha: 0, x: 30 * dir, y: 0 },
        { autoAlpha: 1, x: 0, duration: D(0.45), stagger: { amount: D(0.35) }, ease: 'power3.out' },
        D(0.15),
      )
    } else if (prev) {
      t.to(fades(prev), { autoAlpha: 0, y: -4, duration: D(0.21), ease: 'power2.in' }, 0)
      t.to(dd.current, { height: 0, duration: D(0.45), ease: 'power2.out' }, D(0.05))
      t.set(panel(prev), { autoAlpha: 0 })
    }
    tl.current = t
  }, [active]) // eslint-disable-line react-hooks/exhaustive-deps

  /* mobile menu: grow the pill to full height, then reveal the links */
  const firstMobileRun = useRef(true)
  useLayoutEffect(() => {
    if (firstMobileRun.current) {
      firstMobileRun.current = false
      return
    }
    const D = (v) => (reducedMotion() ? 0 : v)
    if (mobileOpen) {
      lockScroll(true)
      const top = bg.current.getBoundingClientRect().top
      gsap.fromTo(
        bg.current,
        { height: bar.current.offsetHeight },
        { height: window.innerHeight - top * 2, duration: D(0.6), ease: 'expo.inOut' },
      )
      gsap.set(mobile.current, { autoAlpha: 1 })
      gsap.fromTo(
        mobile.current.querySelectorAll('[data-mobile-item]'),
        { yPercent: 100, clipPath: 'inset(0% 0% 100% 0%)' },
        { yPercent: 0, clipPath: 'inset(0% 0% 0% 0%)', duration: D(0.6), stagger: D(0.05), ease: 'expo.out', delay: D(0.2) },
      )
    } else {
      lockScroll(false)
      gsap.to(mobile.current, { autoAlpha: 0, duration: D(0.2) })
      gsap.to(bg.current, {
        height: bar.current.offsetHeight,
        duration: D(0.5),
        ease: 'expo.inOut',
        delay: D(0.05),
        clearProps: 'height',
      })
      setMobileGroup(null)
    }
  }, [mobileOpen])

  useEffect(() => {
    const onResize = () => {
      if (window.innerWidth > 991) setMobileOpen(false)
      else setActive(null)
    }
    const onKey = (e) => {
      if (e.key !== 'Escape') return
      setActive(null)
      setMobileOpen(false)
    }
    window.addEventListener('resize', onResize)
    window.addEventListener('keydown', onKey)
    return () => {
      window.removeEventListener('resize', onResize)
      window.removeEventListener('keydown', onKey)
    }
  }, [])

  const clear = () => {
    clearTimeout(timers.current.enter)
    clearTimeout(timers.current.leave)
  }
  // Warm the panel photos the first time the pointer (or focus) reaches the nav,
  // so the cards are ready by the time a menu opens.
  const primed = useRef(false)
  const [imgsOn, setImgsOn] = useState(false)
  const prime = () => {
    if (primed.current) return
    primed.current = true
    setImgsOn(true) // panel <img>s get their src now and load eagerly
  }
  const hoverOpen = (id) => {
    prime()
    clear()
    timers.current.enter = setTimeout(() => setActive(id), shown.current ? 0 : HOVER_ENTER)
  }
  const hoverLeave = () => {
    clear()
    timers.current.leave = setTimeout(() => setActive(null), HOVER_LEAVE)
  }

  const go = (e, href, external) => {
    if (external || !href || !href.startsWith('#')) {
      setActive(null)
      return
    }
    e.preventDefault()
    setActive(null)
    setMobileOpen(false)
    scrollToTarget(href === '#top' ? 0 : href)
  }
  const ext = (it) => (it.external ? { target: '_blank', rel: 'noopener noreferrer' } : {})

  return (
    <header className={`nav ${scrolled ? 'is-scrolled' : ''} ${active ? 'is-dd-open' : ''} ${mobileOpen ? 'is-mobile-open' : ''}`}>
      <div className="nav__backdrop" onClick={() => setActive(null)} aria-hidden="true" />

      <div className="nav__wrap" onMouseLeave={hoverLeave} onMouseEnter={() => { prime(); clearTimeout(timers.current.leave) }} onFocus={prime}>
        <div className="nav__bg" ref={bg} aria-hidden="true" />

        <nav className="nav__bar" ref={bar} aria-label="Menyu kuu">
          <ul className="nav__group nav__group--left">
            {nav.dropdowns.map((d) => (
              <li key={d.id}>
                <button
                  type="button"
                  className="nav__link nav__link--dd"
                  aria-expanded={active === d.id}
                  aria-controls={`dd-${d.id}`}
                  onMouseEnter={() => hoverOpen(d.id)}
                  onClick={() => setActive((a) => (a === d.id ? null : d.id))}
                >
                  <span className="nav__label">{d.label}</span>
                  <Icon name="chevronDown" size={18} className="nav__chev" />
                </button>
              </li>
            ))}
          </ul>

          <a href="#top" className="nav__logo" aria-label="Sauti 2050 — mwanzo" onMouseEnter={hoverLeave} onClick={(e) => go(e, '#top')}>
            <Logo />
          </a>

          <ul className="nav__group nav__group--right">
            {nav.links.map((l) => (
              <li key={l.href}>
                <a href={l.href} className="nav__link" onMouseEnter={hoverLeave} onClick={(e) => go(e, l.href)}>
                  <span className="nav__label">{l.label}</span>
                </a>
              </li>
            ))}
            <li onMouseEnter={hoverLeave}>
              <Button href={nav.cta.href} variant="green" size="sm" onClick={(e) => go(e, nav.cta.href)}>
                {nav.cta.label}
              </Button>
            </li>
          </ul>

          <button
            type="button"
            className="nav__burger"
            aria-expanded={mobileOpen}
            aria-controls="nav-mobile"
            aria-label={mobileOpen ? 'Funga menyu' : 'Fungua menyu'}
            onClick={() => setMobileOpen((o) => !o)}
          >
            <span />
            <span />
          </button>
        </nav>

        {/* desktop mega panel — a separate white box under the pill */}
        <div className="nav__dd-wrap">
          <div className="nav__dd" ref={dd}>
            {nav.dropdowns.map((d) => (
              <div
                key={d.id}
                id={`dd-${d.id}`}
                className="nav__panel"
                ref={(el) => (panels.current[d.id] = el)}
                aria-hidden={active !== d.id}
                inert={active !== d.id ? true : undefined}
              >
                <a href={d.all.href} className="nav__panel-head" data-fade onClick={(e) => go(e, d.all.href)}>
                  <span>{d.all.label}</span>
                  <Icon name="arrowRight" size={18} strokeWidth={1.6} />
                </a>
                <ul className="nav__cards">
                  {d.cards.map((c) => (
                    <li key={c.title} data-fade>
                      <a href={c.href} className="nav__card" onClick={(e) => go(e, c.href, c.external)} {...ext(c)}>
                        <span className="nav__card-img">
                          <img src={imgsOn ? c.image : undefined} alt="" decoding="async" />
                        </span>
                        <span className="nav__card-title">
                          {c.title}
                          {c.external && <Icon name="arrowUpRight" size={15} />}
                        </span>
                        <span className="nav__card-desc">{c.desc}</span>
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        {/* mobile menu */}
        <div className="nav__mobile" id="nav-mobile" ref={mobile} inert={!mobileOpen ? true : undefined}>
          <ul className="nav__m-list">
            {nav.dropdowns.map((d) => (
              <li key={d.id} className={`nav__m-group ${mobileGroup === d.id ? 'is-open' : ''}`}>
                <div className="nav__m-clip">
                  <button
                    type="button"
                    className="nav__m-link"
                    data-mobile-item
                    aria-expanded={mobileGroup === d.id}
                    onClick={() => setMobileGroup((g) => (g === d.id ? null : d.id))}
                  >
                    {d.label}
                    <Icon name="chevronDown" size={22} className="nav__chev" />
                  </button>
                </div>
                <div className="nav__m-sub">
                  <ul>
                    {d.cards.map((c) => (
                      <li key={c.title}>
                        <a href={c.href} onClick={(e) => go(e, c.href, c.external)} {...ext(c)}>
                          <img src={c.image} alt="" loading="lazy" />
                          <span>{c.title}</span>
                        </a>
                      </li>
                    ))}
                  </ul>
                </div>
              </li>
            ))}
            {nav.links.map((l) => (
              <li key={l.href}>
                <div className="nav__m-clip">
                  <a href={l.href} className="nav__m-link" data-mobile-item onClick={(e) => go(e, l.href)}>
                    {l.label}
                  </a>
                </div>
              </li>
            ))}
          </ul>
          <div className="nav__m-clip nav__m-cta">
            <div data-mobile-item>
              <Button href={nav.cta.href} variant="yellow" onClick={(e) => go(e, nav.cta.href)}>
                {nav.cta.label}
              </Button>
            </div>
          </div>
        </div>
      </div>

      {/* announcement strip (marquee) */}
      <a href={banner.href} className="nav__banner" onClick={(e) => go(e, banner.href)} tabIndex={scrolled ? -1 : 0}>
        <Marquee
          duration={50}
          render={() =>
            banner.items.map((t, i) => (
              <span className="nav__banner-item" key={i}>
                <span>{t}</span>
                <Icon name="sparkle" size={16} />
              </span>
            ))
          }
        />
      </a>
    </header>
  )
}
