import Logo from './ui/Logo'
import Icon from './ui/Icon'

/* Cards that ride the hero wheel: photos plus small product mock-ups
   (WhatsApp chat, menu, tracker chart, weekly poll). Purely decorative. */
export default function HeroCard({ card, eager }) {
  if (card.type === 'photo') {
    return (
      <div className="hcard hcard--photo">
        <img src={card.src} alt={card.alt || ''} loading={eager ? 'eager' : 'lazy'} decoding="async" />
        {card.label && <span className="hcard__label">{card.label}</span>}
      </div>
    )
  }

  if (card.type === 'chat') {
    return (
      <div className="hcard hcard--wa">
        <WaHeader subtitle="Dira AI" />
        <div className="wa__body">
          <p className="wa__msg wa__msg--out">{card.question}</p>
          <p className="wa__msg wa__msg--in">
            {card.answer}
            <span className="wa__src">
              <Icon name="doc" size={13} /> {card.source}
            </span>
          </p>
        </div>
      </div>
    )
  }

  if (card.type === 'menu') {
    return (
      <div className="hcard hcard--wa">
        <WaHeader subtitle="mtandaoni" />
        <div className="wa__body">
          <p className="wa__msg wa__msg--out wa__msg--short">Habari</p>
          <div className="wa__msg wa__msg--in wa__msg--menu">
            <span>{card.text}</span>
            <span className="wa__btns">
              {card.buttons.map((b) => (
                <span key={b} className="wa__btn">
                  {b}
                </span>
              ))}
            </span>
          </div>
        </div>
      </div>
    )
  }

  if (card.type === 'tracker') {
    return (
      <div className="hcard hcard--tracker">
        <div className="hcard__top">
          <span className="hcard__chip">
            <Icon name="chart" size={15} /> Dira Tracker
          </span>
          <span className="hcard__muted">{card.sector}</span>
        </div>
        <svg className="tracker__chart" viewBox="0 0 300 120" preserveAspectRatio="none" aria-hidden="true">
          <defs>
            <linearGradient id="trk" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0" stopColor="#1eb53a" stopOpacity=".35" />
              <stop offset="1" stopColor="#1eb53a" stopOpacity="0" />
            </linearGradient>
          </defs>
          {[30, 60, 90].map((y) => (
            <line key={y} x1="0" x2="300" y1={y} y2={y} stroke="rgba(16,32,26,.08)" />
          ))}
          <path d="M0 104 C40 100 60 92 90 86 S150 70 180 58 S240 30 300 14 L300 120 L0 120Z" fill="url(#trk)" />
          <path d="M0 104 C40 100 60 92 90 86 S150 70 180 58 S240 30 300 14" fill="none" stroke="#0c6a35" strokeWidth="3" />
          <circle cx="180" cy="58" r="5" fill="#fff" stroke="#0c6a35" strokeWidth="3" />
        </svg>
        <div className="tracker__axis">
          <span>2025</span>
          <span>2030</span>
          <span>2040</span>
          <span>2050</span>
        </div>
        <p className="hcard__note">{card.note}</p>
      </div>
    )
  }

  if (card.type === 'poll') {
    return (
      <div className="hcard hcard--poll">
        <div className="hcard__top">
          <span className="hcard__chip hcard__chip--ink">
            <Icon name="vote" size={15} /> Sauti Yangu
          </span>
          <span className="hcard__muted">Kura ya wiki · mfano</span>
        </div>
        <p className="poll__q">{card.question}</p>
        <ul className="poll__bars">
          {card.options.map((o) => (
            <li key={o.label} style={{ '--v': `${o.value}%` }}>
              <span>{o.label}</span>
              <b>{o.value}%</b>
            </li>
          ))}
        </ul>
      </div>
    )
  }

  return null
}

function WaHeader({ subtitle }) {
  return (
    <div className="wa__head">
      <span className="wa__avatar">
        <Logo withWord={false} />
      </span>
      <span className="wa__who">
        <b>
          Sauti 2050 <Icon name="check" size={13} strokeWidth={3} />
        </b>
        <span>{subtitle}</span>
      </span>
    </div>
  )
}
