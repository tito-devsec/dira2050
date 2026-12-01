import Marquee from './ui/Marquee'
import Icon from './ui/Icon'
import { sources } from '../data/content'
import './Sources.css'

/* "Trusted by" strip → the official documents Sauti's answers come from. */
export default function Sources() {
  return (
    <section className="sources flag-edge" aria-label={sources.heading}>
      <div className="container sources__inner">
        <p className="sources__heading" data-reveal>
          {sources.heading}
        </p>
        <Marquee
          duration={42}
          className="sources__marquee"
          render={(clone) =>
            sources.items.map((s) => (
              <span className="sources__item" key={s.name + clone}>
                <Icon name={s.icon} size={26} />
                <span>
                  <b>{s.name}</b>
                  <small>{s.sub}</small>
                </span>
              </span>
            ))
          }
        />
      </div>
    </section>
  )
}
