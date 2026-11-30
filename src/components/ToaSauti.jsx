import { useState } from 'react'
import SplitHeading from './ui/SplitHeading'
import Button from './ui/Button'
import Icon from './ui/Icon'
import ArcEdge from './ui/ArcEdge'
import { voice, site } from '../data/content'
import './ToaSauti.css'

export default function ToaSauti() {
  return (
    <section className="voice section" id="toa-sauti">
      <ArcEdge mode="reveal" color="var(--white)" />
      <div className="container voice__grid">
        <div className="voice__text">
          <span className="eyebrow" data-reveal>
            {voice.eyebrow}
          </span>
          <SplitHeading className="h2" text={voice.title} />
          <p className="lead" data-reveal>
            {voice.lead}
          </p>
          <ul className="voice__features">
            {voice.features.map((f) => (
              <li key={f.title} data-reveal>
                <span className="voice__f-icon">
                  <Icon name={f.icon} size={22} />
                </span>
                <span>
                  <b>{f.title}</b>
                  <span>{f.text}</span>
                </span>
              </li>
            ))}
          </ul>
        </div>
        <div data-reveal>
          <PollCard />
        </div>
      </div>
    </section>
  )
}

/* Interactive sample of the weekly WhatsApp poll (local only — real votes happen in WhatsApp). */
function PollCard() {
  const { poll } = voice
  const [region, setRegion] = useState(poll.regions[0].name)
  const [choice, setChoice] = useState(null)
  const results = poll.regions.find((r) => r.name === region).results
  const voted = choice !== null

  return (
    <div className={`poll ${voted ? 'is-voted' : ''}`}>
      <div className="poll__top">
        <span className="poll__chip">
          <Icon name="vote" size={16} /> {poll.label}
        </span>
        <span className="poll__week">{poll.week}</span>
      </div>

      <div className="poll__regions" role="radiogroup" aria-label="Chagua mkoa">
        {poll.regions.map((r) => (
          <button
            key={r.name}
            type="button"
            role="radio"
            aria-checked={region === r.name}
            className={`poll__region ${region === r.name ? 'is-on' : ''}`}
            onClick={() => setRegion(r.name)}
          >
            <Icon name="pin" size={15} /> {r.name}
          </button>
        ))}
      </div>

      <h3 className="poll__question">{poll.question}</h3>

      <ul className="poll__options">
        {poll.options.map((o, i) => (
          <li key={o}>
            <button
              type="button"
              className={`poll__option ${choice === i ? 'is-picked' : ''}`}
              onClick={() => setChoice(i)}
              aria-pressed={choice === i}
              style={{ '--v': voted ? `${results[i]}%` : '0%' }}
            >
              <span className="poll__fill" aria-hidden="true" />
              <span className="poll__label">
                {choice === i && <Icon name="check" size={18} strokeWidth={2.6} />}
                {o}
              </span>
              <span className="poll__pct">{voted ? `${results[i]}%` : ''}</span>
            </button>
          </li>
        ))}
      </ul>

      <div className="poll__foot" aria-live="polite">
        {voted ? (
          <>
            <p className="poll__thanks">
              <b>{poll.thanks}</b> {poll.thanksNote.replace('{region}', region)}
            </p>
            <div className="poll__actions">
              <Button href={site.whatsappUrl} external variant="dark" size="sm" icon={<Icon name="whatsapp" className="btn__icon" />}>
                {poll.cta}
              </Button>
              <button type="button" className="poll__reset" onClick={() => setChoice(null)}>
                {poll.reset}
              </button>
            </div>
          </>
        ) : (
          <p className="poll__hint">{poll.hint}</p>
        )}
        <p className="poll__disclaimer">{poll.disclaimer}</p>
      </div>
    </div>
  )
}
