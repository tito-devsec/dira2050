import { useRef } from 'react'
import { gsap, useGSAP, DESKTOP_MOTION, scrollToTarget } from '../lib/motion'
import Logo from './ui/Logo'
import Icon from './ui/Icon'
import { footer } from '../data/content'
import './Footer.css'

/* White card on the dark page; on desktop it rises out from under the section above. */
export default function Footer() {
  const root = useRef(null)

  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add(DESKTOP_MOTION, () => {
        const shift = () => Math.min(window.innerHeight * 0.25, root.current.offsetHeight * 0.5)
        gsap.fromTo(
          root.current,
          { y: () => -shift() },
          {
            y: 0,
            ease: 'none',
            scrollTrigger: {
              trigger: root.current,
              start: 'top bottom',
              end: () => `+=${Math.min(root.current.offsetHeight, window.innerHeight * 0.6)}`,
              scrub: true,
              invalidateOnRefresh: true,
            },
          },
        )
      })
    },
    { scope: root },
  )

  const go = (e, href) => {
    if (!href.startsWith('#')) return
    e.preventDefault()
    scrollToTarget(href === '#top' ? 0 : href)
  }

  return (
    <footer className="footer" ref={root}>
      <div className="footer__card">
        <div className="footer__top">
          <div className="footer__brand">
            <a href="#top" onClick={(e) => go(e, '#top')} aria-label="Sauti 2050 — rudi juu">
              <Logo />
            </a>
            <p>{footer.tagline}</p>
          </div>
          <nav className="footer__cols" aria-label="Viungo vya chini">
            {footer.columns.map((col) => (
              <div className="footer__col" key={col.title}>
                <h4>{col.title}</h4>
                <ul>
                  {col.links.map((l) => (
                    <li key={l.label}>
                      <a
                        href={l.href}
                        onClick={(e) => go(e, l.href)}
                        {...(l.href.startsWith('http') ? { target: '_blank', rel: 'noopener noreferrer' } : {})}
                      >
                        {l.label}
                        {l.href.startsWith('http') && <Icon name="arrowUpRight" size={14} />}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </div>

        <div className="footer__info">
          {footer.info.map((c) => (
            <div className="footer__info-card" key={c.title}>
              <span className="footer__info-title">
                <Icon name={c.icon} size={20} /> {c.title}
              </span>
              <span>{c.text}</span>
            </div>
          ))}
        </div>

        <div className="footer__legal">
          <p>
            {footer.legal.replace('{year}', String(new Date().getFullYear()))}{' '}
            <span className="footer__credit">
              Aikoni za chatbot:{' '}
              <a href={footer.credit.href} target="_blank" rel="noopener noreferrer">
                {footer.credit.label}
              </a>
            </span>
          </p>
          <div className="footer__legal-right">
            <ul className="footer__legal-links">
              {footer.legalLinks.map((l) => (
                <li key={l.label}>
                  <a href={l.href}>{l.label}</a>
                </li>
              ))}
            </ul>
            <ul className="footer__social">
              {footer.social.map((s) => (
                <li key={s.name}>
                  <a href={s.href} aria-label={s.name}>
                    <Icon name={s.icon} size={20} />
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      <div className="footer__giant" aria-hidden="true">
        sauti<em>2050</em>
      </div>
      <div className="footer__flag" aria-hidden="true" />
    </footer>
  )
}
