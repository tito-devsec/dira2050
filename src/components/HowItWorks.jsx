import { useEffect, useRef, useState } from 'react'
import SplitHeading, { Em } from './ui/SplitHeading'
import Button from './ui/Button'
import Icon from './ui/Icon'
import Logo from './ui/Logo'
import Phone from './ui/Phone'
import { how, site } from '../data/content'
import './HowItWorks.css'

/* Bento of glass cards over living visuals — one card per step of the flow. */
export default function HowItWorks() {
  const [s1, s2, s3, s4] = how.steps
  return (
    <section className="how section" id="jinsi">
      <div className="container">
        <header className="sec-head">
          <div className="sec-head__text">
            <span className="eyebrow" data-reveal>
              {how.eyebrow}
            </span>
            <SplitHeading className="h2" text={how.title} />
            <p className="lead" data-reveal>
              {how.lead}
            </p>
          </div>
          <div data-reveal>
            <Button href={site.whatsappUrl} external icon={<Icon name="whatsapp" className="btn__icon" />}>
              {how.cta}
            </Button>
          </div>
        </header>

        <div className="how__grid">
          <Card step={s1} className="how__card--tall" tone="a">
            <SearchVisual />
          </Card>
          <div className="how__pair">
            <Card step={s2} tone="b" compact>
              <ConsentVisual />
            </Card>
            <Card step={s3} tone="c" className="how__card--dark" compact>
              <MenuVisual />
            </Card>
          </div>
          <Card step={s4} className="how__card--wide" tone="d">
            <FlowVisual />
          </Card>
        </div>
      </div>
    </section>
  )
}

function Card({ step, className = '', tone, compact, children }) {
  return (
    <article className={`how__card ${className} ${compact ? 'is-compact' : ''}`} data-reveal>
      <div className={`how__aurora how__aurora--${tone}`} aria-hidden="true" />
      <div className="how__visual" aria-hidden="true">
        {children}
      </div>
      <div className="how__glass">
        <span className="how__num">{step.num}</span>
        <h3 className="how__title">
          <Em text={step.title} />
        </h3>
        <p>{step.text}</p>
      </div>
    </article>
  )
}

/*
 * Scripted WhatsApp flow on a realistic phone, looping while visible:
 * search "sauti2050" → open the chat → "Habari" → welcome + consent → menu.
 * One tick = 450ms.
 */
const WORD = 'sauti2050'
const T = { typeFrom: 2, result: 11, tap: 13, chat: 14, hello: 15, welcome: 18, agree: 20, menu: 23, end: 34 }

function useFlowTick(ref) {
  const [tick, setTick] = useState(T.menu) // static final frame until it plays
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
    let timer = 0
    let t = 0
    const io = new IntersectionObserver(([e]) => {
      clearInterval(timer)
      if (!e.isIntersecting) return
      timer = setInterval(() => {
        t = t >= T.end ? 0 : t + 1
        setTick(t)
      }, 450)
    }, { threshold: 0.25 })
    io.observe(ref.current)
    return () => {
      io.disconnect()
      clearInterval(timer)
    }
  }, [ref])
  return tick
}

const Ticks = () => (
  <svg className="wa-ticks" viewBox="0 0 16 10" aria-hidden="true">
    <path d="m1 5.5 2.6 2.6L9.3 2M6.2 8.1 7 8.9l6-6.9" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
)
const Verified = () => (
  <span className="wa-verified">
    <Icon name="check" size={9} strokeWidth={3.4} />
  </span>
)

function SearchVisual() {
  const ref = useRef(null)
  const tick = useFlowTick(ref)
  const inChat = tick >= T.chat
  const typed = WORD.slice(0, Math.max(0, Math.min(WORD.length, tick - T.typeFrom + 1)))
  const at = (n) => tick >= n
  const typing = (from, to) => tick >= from && tick < to

  return (
    <div className="vis-search" ref={ref}>
      <Phone darkStatus={!inChat}>
        {/* scene 1 — chats list with search */}
        <div className={`wa-app wa-app--list ${inChat ? 'is-hidden' : ''}`}>
          <div className="wa-list__top">
            <div className="wa-list__title">
              WhatsApp
              <Icon name="plus" size={18} />
            </div>
            <div className="wa-search">
              <Icon name="search" size={14} />
              {typed ? (
                <span>
                  {typed}
                  <i className="wa-caret" />
                </span>
              ) : (
                <span className="ph">
                  Tafuta
                  <i className="wa-caret" />
                </span>
              )}
            </div>
          </div>
          <div className="wa-list__label">{at(T.result) ? 'Akaunti za biashara' : 'Mazungumzo'}</div>
          <div className={`wa-row ${at(T.result) ? '' : 'is-off'} ${at(T.tap) ? 'is-tap' : ''}`}>
            <span className="wa-row__avatar">
              <Logo withWord={false} />
            </span>
            <span className="wa-row__body">
              <span className="wa-row__name">
                Sauti 2050 <Verified />
              </span>
              <span className="wa-row__sub">@sauti2050 · Dira 2050 kwa vijana</span>
            </span>
          </div>
          {!at(T.result) &&
            [0, 1, 2].map((k) => (
              <div className="wa-row" key={k}>
                <span className="wa-row__avatar wa-row__avatar--muted" />
                <span className="wa-row__body">
                  <span className="wa-skeleton" style={{ width: `${62 - k * 12}%` }} />
                  <span className="wa-skeleton" style={{ width: `${80 - k * 9}%`, marginTop: '0.4rem' }} />
                </span>
              </div>
            ))}
        </div>

        {/* scene 2 — the Sauti 2050 chat */}
        <div className={`wa-app wa-app--chat ${inChat ? '' : 'is-hidden'}`}>
          <div className="wa-chat__head">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M15 5 8 12l7 7" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <span className="wa-row__avatar">
              <Logo withWord={false} />
            </span>
            <span className="wa-chat__who">
              <b>
                Sauti 2050 <Verified />
              </b>
              <small>{typing(T.hello + 1, T.welcome) || typing(T.agree + 1, T.menu) ? 'inaandika…' : 'Akaunti ya biashara'}</small>
            </span>
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="12" cy="5" r="1.6" fill="currentColor" />
              <circle cx="12" cy="12" r="1.6" fill="currentColor" />
              <circle cx="12" cy="19" r="1.6" fill="currentColor" />
            </svg>
          </div>
          <div className="wa-chat__body">
            <span className="wa-day">Leo</span>
            {at(T.hello) && (
              <p className="wa-bubble wa-bubble--out">
                Habari 👋
                <span className="wa-meta">
                  9:41 <Ticks />
                </span>
              </p>
            )}
            {typing(T.hello + 1, T.welcome) && (
              <span className="wa-typing" aria-hidden="true">
                <i />
                <i />
                <i />
              </span>
            )}
            {at(T.welcome) && (
              <>
                <p className="wa-bubble wa-bubble--in">
                  Karibu Sauti 2050! Kabla hatujaanza, soma tangazo fupi la faragha. Je, unakubali?
                  <span className="wa-meta">9:41</span>
                </p>
                {!at(T.agree) && (
                  <div className="wa-actions">
                    <span className="wa-action">Nakubali</span>
                  </div>
                )}
              </>
            )}
            {at(T.agree) && (
              <p className="wa-bubble wa-bubble--out">
                Nakubali
                <span className="wa-meta">
                  9:42 <Ticks />
                </span>
              </p>
            )}
            {typing(T.agree + 1, T.menu) && (
              <span className="wa-typing" aria-hidden="true">
                <i />
                <i />
                <i />
              </span>
            )}
            {at(T.menu) && (
              <>
                <p className="wa-bubble wa-bubble--in">
                  Asante! Chagua huduma:
                  <span className="wa-meta">9:42</span>
                </p>
                <div className="wa-actions">
                  <span className="wa-action">
                    <Icon name="chat" size={12} /> Dira AI
                  </span>
                  <span className="wa-action">
                    <Icon name="chart" size={12} /> Dira Tracker
                  </span>
                  <span className="wa-action">
                    <Icon name="vote" size={12} /> Sauti Yangu
                  </span>
                </div>
              </>
            )}
          </div>
          <div className="wa-input">
            <span className="wa-input__field">
              <Icon name="sparkle" size={14} />
              <span>Andika ujumbe</span>
              <Icon name="doc" size={14} />
            </span>
            <span className="wa-mic">
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <rect x="9" y="3" width="6" height="11" rx="3" fill="currentColor" />
                <path d="M6 11a6 6 0 0 0 12 0M12 17v4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
              </svg>
            </span>
          </div>
        </div>
      </Phone>

      <span className="float-chip float-chip--a">
        <Icon name="qr" size={18} /> Msimbo wa QR
      </span>
      <span className="float-chip float-chip--b">
        <Icon name="arrowUpRight" size={16} /> wa.me/…
      </span>
      <span className="float-chip float-chip--c">TikTok · Bango · Redio</span>
    </div>
  )
}

function ConsentVisual() {
  return (
    <div className="vis-consent">
      <div className="bubble bubble--in bubble--wide">
        <Icon name="shield" size={16} /> Tangazo fupi la faragha · ridhaa
      </div>
      <div className="chip-grid">
        {['Dar es Salaam', 'Dodoma', 'Mwanza', 'Arusha', 'Mbeya', 'Zanzibar'].map((r, i) => (
          <span key={r} className="chip" style={{ '--d': `${i * 0.6}s` }}>
            {r}
          </span>
        ))}
      </div>
      <div className="chip-row">
        {['15–19', '20–24', '25–29', '30–35'].map((a, i) => (
          <span key={a} className="chip chip--age" style={{ '--d': `${i * 0.9 + 0.3}s` }}>
            {a}
          </span>
        ))}
      </div>
    </div>
  )
}

function MenuVisual() {
  return (
    <div className="vis-menu">
      {[
        ['Dira AI', 'chat'],
        ['Dira Tracker', 'chart'],
        ['Sauti Yangu', 'vote'],
      ].map(([b, ic], i) => (
        <span key={b} className={`menu-btn menu-btn--${i}`}>
          <Icon name={ic} size={18} /> {b}
        </span>
      ))}
      <svg className="cursor" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 3l14 7.5-6.2 1.7L10 18.5 5 3Z" fill="#0b0b0b" stroke="#fff" strokeWidth="1.5" strokeLinejoin="round" />
      </svg>
    </div>
  )
}

function FlowVisual() {
  return (
    <div className="vis-flow">
      <div className="flow__track">
        <span className="flow__packet" />
      </div>
      <ol className="flow__nodes">
        {how.flow.map((n, i) => (
          <li key={n.name} style={{ '--n': i }}>
            <span className="flow__dot">
              <Icon name={n.icon} size={20} />
            </span>
            <b>{n.name}</b>
            <small>{n.text}</small>
          </li>
        ))}
      </ol>
    </div>
  )
}
