import { useRef, useState } from 'react'
import { gsap, useGSAP, DESKTOP_MOTION } from '../lib/motion'
import SplitHeading from './ui/SplitHeading'
import Button from './ui/Button'
import Icon from './ui/Icon'
import { contact, site } from '../data/content'
import './Contact.css'

/* CTA over a photo + partnership form ("Mawasiliano na ushirikiano"). */
export default function Contact() {
  const root = useRef(null)
  const [sent, setSent] = useState(false)

  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add(DESKTOP_MOTION, () => {
        gsap.fromTo(
          '.contact__bg',
          { yPercent: -8 },
          { yPercent: 8, ease: 'none', scrollTrigger: { trigger: root.current, start: 'top bottom', end: 'bottom top', scrub: true } },
        )
      })
    },
    { scope: root },
  )

  const onSubmit = (e) => {
    e.preventDefault()
    // TODO: connect to the real endpoint (e.g. the Sauti API or a form service) before launch.
    const data = Object.fromEntries(new FormData(e.currentTarget))
    console.info('[Sauti 2050] partnership form', data)
    setSent(true)
  }

  return (
    <section className="contact" id="wasiliana" ref={root}>
      <div className="contact__media" aria-hidden="true">
        <img className="contact__bg" src={contact.image} alt="" loading="lazy" decoding="async" />
      </div>
      <div className="contact__shade" aria-hidden="true" />

      <div className="container contact__grid">
        <div className="contact__text">
          <span className="eyebrow" data-reveal>
            {contact.eyebrow}
          </span>
          <SplitHeading className="h2" text={contact.title} />
          <p className="lead" data-reveal>
            {contact.lead}
          </p>
          <div className="contact__ctas" data-reveal>
            <Button href={site.whatsappUrl} external variant="white" icon={<Icon name="whatsapp" className="btn__icon" />}>
              {contact.cta}
            </Button>
            <Button href={site.visionDocUrl} external variant="ghost" icon={<Icon name="arrowUpRight" className="btn__icon" />}>
              {contact.cta2}
            </Button>
          </div>
          <ul className="contact__who" data-reveal>
            {contact.partners.map((p) => (
              <li key={p.title}>
                <Icon name={p.icon} size={22} />
                <span>
                  <b>{p.title}</b>
                  <span>{p.text}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>

        <div data-reveal>
          <form className={`cform ${sent ? 'is-sent' : ''}`} onSubmit={onSubmit}>
            {sent ? (
              <div className="cform__done" role="status">
                <span className="cform__done-icon">
                  <Icon name="check" size={30} strokeWidth={2.4} />
                </span>
                <h3>{contact.form.doneTitle}</h3>
                <p>{contact.form.doneText}</p>
                <button type="button" className="cform__again" onClick={() => setSent(false)}>
                  {contact.form.again}
                </button>
              </div>
            ) : (
              <>
                <h3 className="cform__title">{contact.form.title}</h3>
                <p className="cform__sub">{contact.form.sub}</p>
                <div className="cform__row">
                  <label className="field">
                    <span>{contact.form.name}</span>
                    <input name="name" required autoComplete="name" />
                  </label>
                  <label className="field">
                    <span>{contact.form.email}</span>
                    <input name="email" type="email" required autoComplete="email" />
                  </label>
                </div>
                <label className="field">
                  <span>{contact.form.org}</span>
                  <input name="organisation" autoComplete="organization" />
                </label>
                <label className="field">
                  <span>{contact.form.type}</span>
                  <select name="type" defaultValue="">
                    <option value="" disabled>
                      {contact.form.typePlaceholder}
                    </option>
                    {contact.form.types.map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  <span>{contact.form.message}</span>
                  <textarea name="message" rows={4} required />
                </label>
                <Button type="submit" variant="yellow" icon={<Icon name="arrowRight" className="btn__icon" />}>
                  {contact.form.submit}
                </Button>
                <p className="cform__note">{contact.form.privacy}</p>
              </>
            )}
          </form>
        </div>
      </div>
    </section>
  )
}
