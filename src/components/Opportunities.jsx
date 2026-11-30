import SplitHeading from './ui/SplitHeading'
import Button from './ui/Button'
import Icon from './ui/Icon'
import { opportunities as opp, site } from '../data/content'
import './Opportunities.css'

/* Case-study style sector cards (hover: blur + highlights) + verified youth programmes. */
export default function Opportunities() {
  const cols = [opp.sectors.filter((_, i) => i % 2 === 0), opp.sectors.filter((_, i) => i % 2 === 1)]
  return (
    <section className="opps section" id="fursa">
      <div className="container">
        <header className="sec-head">
          <div className="sec-head__text">
            <span className="eyebrow" data-reveal>
              {opp.eyebrow}
            </span>
            <SplitHeading className="h2" text={opp.title} />
            <p className="lead" data-reveal>
              {opp.lead}
            </p>
          </div>
          <div data-reveal>
            <Button href={site.whatsappUrl} external>
              {opp.cta}
            </Button>
          </div>
        </header>

        <div className="opps__grid">
          {cols.map((col, ci) => (
            <div className="opps__col" key={ci}>
              {col.map((s) => (
                <article className="ocard" key={s.title} tabIndex={0} style={{ '--h': s.height }} data-reveal>
                  <img className="ocard__img" src={s.image} alt={s.alt} loading="lazy" decoding="async" />
                  <span className="ocard__shade" aria-hidden="true" />
                  <span className="ocard__blur" aria-hidden="true" />
                  <div className="ocard__content">
                    <div className="ocard__titles">
                      <span className="ocard__icon">
                        <Icon name={s.icon} size={20} />
                      </span>
                      <h3 className="ocard__title">{s.title}</h3>
                    </div>
                    <ul className="ocard__stats">
                      {s.highlights.map((h, i) => (
                        <li key={h.v} style={{ '--k': i }}>
                          <b>{h.v}</b>
                          <span>{h.l}</span>
                        </li>
                      ))}
                      <li className="ocard__src" style={{ '--k': s.highlights.length }}>
                        <span>{s.source}</span>
                      </li>
                    </ul>
                  </div>
                  <ul className="ocard__tags">
                    {s.tags.map((t) => (
                      <li key={t}>{t}</li>
                    ))}
                  </ul>
                </article>
              ))}
            </div>
          ))}
        </div>

        <div className="programs" id="programu">
          <div className="programs__head">
            <SplitHeading as="h3" className="h3" text={opp.programsTitle} />
            <p className="muted" data-reveal>
              {opp.programsNote}
            </p>
          </div>
          <ul className="programs__list">
            {opp.programs.map((p) => (
              <li key={p.name} data-reveal>
                <a className="program" href={p.url} target="_blank" rel="noopener noreferrer">
                  <span className={`program__kind tone-${p.tone}`}>
                    <Icon name={p.icon} size={18} /> {p.kind}
                  </span>
                  <b className="program__name">{p.name}</b>
                  <span className="program__text">{p.text}</span>
                  <span className="program__link">
                    {p.host} <Icon name="arrowUpRight" size={16} />
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  )
}
