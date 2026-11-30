import { useEffect, useRef, useState } from 'react'
import SplitHeading from './ui/SplitHeading'
import Button from './ui/Button'
import Icon from './ui/Icon'
import ArcEdge from './ui/ArcEdge'
import Logo from './ui/Logo'
import { ai, site } from '../data/content'
import { reducedMotion } from '../lib/motion'
import './DiraAI.css'

export default function DiraAI() {
  return (
    <section className="ai section" id="dira-ai">
      <ArcEdge mode="reveal" color="var(--yellow)" />
      <div className="container ai__grid">
        <div className="ai__text">
          <span className="eyebrow" data-reveal>
            {ai.eyebrow}
          </span>
          <SplitHeading className="h2" text={ai.title} />
          <p className="lead" data-reveal>
            {ai.lead}
          </p>
          <div data-reveal>
            <Button href={site.whatsappUrl} external variant="yellow" icon={<Icon name="whatsapp" className="btn__icon" />}>
              {ai.cta}
            </Button>
          </div>
          <ul className="ai__rules" data-reveal>
            {ai.rules.map((r) => (
              <li key={r}>
                <Icon name="check" size={18} strokeWidth={2.4} /> {r}
              </li>
            ))}
          </ul>
        </div>
        <div data-reveal>
          <ChatDemo />
        </div>
      </div>
      <ArcEdge mode="cover" color="var(--ink)" />
    </section>
  )
}

/* Scripted demo: pick a sample question and watch the sourced answer type out. */
function ChatDemo() {
  const box = useRef(null)
  const [qi, setQi] = useState(0)
  const [phase, setPhase] = useState('idle') // idle → thinking → typing → done
  const [shown, setShown] = useState('')
  const started = useRef(false)
  const qa = ai.demo[qi]

  // start the first conversation when the card scrolls into view
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => {
      if (e.isIntersecting && !started.current) {
        started.current = true
        setPhase('thinking')
      }
    }, { threshold: 0.35 })
    io.observe(box.current)
    return () => io.disconnect()
  }, [])

  useEffect(() => {
    if (phase === 'thinking') {
      const t = setTimeout(() => setPhase('typing'), reducedMotion() ? 0 : 900)
      return () => clearTimeout(t)
    }
    if (phase === 'typing') {
      if (reducedMotion()) {
        setShown(qa.a)
        setPhase('done')
        return
      }
      let i = 0
      const timer = setInterval(() => {
        i = Math.min(qa.a.length, i + 3)
        setShown(qa.a.slice(0, i))
        if (i >= qa.a.length) {
          clearInterval(timer)
          setPhase('done')
        }
      }, 22)
      return () => clearInterval(timer)
    }
  }, [phase, qa])

  const ask = (i) => {
    setQi(i)
    setShown('')
    started.current = true
    setPhase('thinking')
  }

  return (
    <div className="chat" ref={box}>
      <div className="chat__head">
        <span className="chat__avatar">
          <Logo withWord={false} />
        </span>
        <span className="chat__who">
          <b>Dira AI</b>
          <small>{ai.demoLabel}</small>
        </span>
      </div>

      <div className="chat__q">{qa.q}</div>

      <div className={`chat__a ${phase}`} aria-live="polite">
        {phase === 'thinking' || phase === 'idle' ? (
          <span className="chat__dots" aria-label="Dira AI inaandika">
            <i />
            <i />
            <i />
          </span>
        ) : (
          <>
            <p>
              {shown}
              {phase === 'typing' && <span className="chat__caret" />}
            </p>
            <div className={`chat__src ${phase === 'done' ? 'is-on' : ''}`}>
              <Icon name="doc" size={16} />
              <span>
                {ai.sourceLabel} <b>{qa.source}</b>
              </span>
            </div>
          </>
        )}
      </div>

      <div className="chat__try">
        <span>{ai.tryLabel}</span>
        <div className="chat__chips">
          {ai.demo.map((d, i) => (
            <button key={d.q} type="button" className={`chat__chip ${i === qi ? 'is-on' : ''}`} onClick={() => ask(i)}>
              {d.short}
            </button>
          ))}
        </div>
      </div>

      <div className="chat__docs">
        <span>{ai.docsLabel}</span>
        <ul>
          {ai.docs.map((d) => (
            <li key={d}>
              <Icon name="book" size={15} /> {d}
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
