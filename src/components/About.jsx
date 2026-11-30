import SplitHeading from './ui/SplitHeading'
import ParallaxImage from './ui/ParallaxImage'
import Button from './ui/Button'
import Icon from './ui/Icon'
import { about } from '../data/content'
import './About.css'

export default function About() {
  return (
    <section className="about section" id="kuhusu">
      <div className="container">
        <header className="about__head">
          <div className="about__head-l">
            <span className="eyebrow" data-reveal>
              {about.eyebrow}
            </span>
            <SplitHeading className="h2" text={about.title} />
          </div>
          <div className="about__head-r" data-reveal>
            <p className="lead">{about.intro}</p>
            <ul className="about__facts">
              {about.facts.map((f) => (
                <li key={f.label}>
                  <Icon name={f.icon} size={20} />
                  <span>{f.label}</span>
                </li>
              ))}
            </ul>
          </div>
        </header>

        <div className="about__cards">
          {about.cards.map((c, i) => (
            <article className={`about__card ${i === 0 ? 'is-low' : ''}`} key={c.title}>
              <ParallaxImage src={c.image} alt={c.alt} className="about__img" speed={0.09}>
                <span className="about__tag">
                  <Icon name={c.icon} size={18} /> {c.tag}
                </span>
              </ParallaxImage>
              <div className="about__card-body">
                <SplitHeading as="h3" className="h3" text={c.title} />
                <p data-reveal>{c.text}</p>
                <div data-reveal>
                  <Button href={c.href}>{c.cta}</Button>
                </div>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  )
}
