import SplitHeading from './ui/SplitHeading'
import Marquee from './ui/Marquee'
import Icon from './ui/Icon'
import { pillars } from '../data/content'
import './Pillars.css'

/* Testimonial-style endless card strip → "what to know about Dira 2050". */
export default function Pillars() {
  return (
    <section className="pillars section flag-edge" id="nguzo">
      <div className="container pillars__head">
        <span className="eyebrow" data-reveal>
          {pillars.eyebrow}
        </span>
        <SplitHeading className="h2" text={pillars.title} />
        <p className="lead muted" data-reveal>
          {pillars.lead}
        </p>
      </div>

      <Marquee
        duration={110}
        pauseOnHover
        className="pillars__marquee"
        render={(clone) =>
          pillars.cards.map((c) => (
            <article className="pcard" key={c.title + clone}>
              <header className="pcard__head">
                <span className={`pcard__icon tone-${c.tone}`}>
                  <Icon name={c.icon} size={26} />
                </span>
                <span>
                  <h3 className="pcard__title">{c.title}</h3>
                  <span className="pcard__sub">{c.sub}</span>
                </span>
              </header>
              <p className="pcard__text">{c.text}</p>
              <span className="pcard__label">{c.label}</span>
            </article>
          ))
        }
      />
    </section>
  )
}
