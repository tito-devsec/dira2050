import { Fragment, useEffect, useId, useRef, useState } from 'react'
import { ICONS } from './icons'

export function ChatIcon({ name, size = 20, className = '' }) {
  return (
    <svg
      className={`dchat-i ${className}`}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      aria-hidden="true"
      focusable="false"
    >
      <path d={ICONS[name]} />
    </svg>
  )
}

export function IconButton({ icon, label, size = 20, className = '', ...rest }) {
  return (
    <button type="button" className={`dchat-ibtn ${className}`} aria-label={label} title={label} {...rest}>
      <ChatIcon name={icon} size={size} />
    </button>
  )
}

/* *bold*, _italic_, line breaks and links, rendered as React elements (never as HTML). */
const INLINE =
  /(\*[^*\n]+\*|_[^_\n]+_|https?:\/\/[^\s<>()]+[^\s<>().,;:!?'"]|\b(?:[a-z0-9-]+\.)+(?:go|or|ac|co)\.tz\b)/gi

function inline(line, key) {
  const out = []
  let last = 0
  for (const m of line.matchAll(INLINE)) {
    const token = m[0]
    if (m.index > last) out.push(line.slice(last, m.index))
    const k = `${key}-${m.index}`
    if (token.startsWith('*')) out.push(<strong key={k}>{token.slice(1, -1)}</strong>)
    else if (token.startsWith('_')) out.push(<em key={k}>{token.slice(1, -1)}</em>)
    else {
      const href = /^https?:/i.test(token) ? token : `https://${token}`
      out.push(
        <a key={k} href={href} target="_blank" rel="noopener noreferrer">
          {token.replace(/^https?:\/\//i, '')}
        </a>,
      )
    }
    last = m.index + token.length
  }
  if (last < line.length) out.push(line.slice(last))
  return out
}

export function RichText({ text }) {
  return String(text)
    .split('\n')
    .map((line, i) => (
      <Fragment key={i}>
        {i > 0 && <br />}
        {inline(line, i)}
      </Fragment>
    ))
}

/* Flag-colour silk ribbons for the "talk" card (decorative). */
export function Silk({ className = '' }) {
  const id = useId().replace(/[^a-zA-Z0-9_-]/g, '')
  return (
    <svg className={`dchat-silk ${className}`} viewBox="0 0 220 240" preserveAspectRatio="xMidYMax slice" aria-hidden="true" focusable="false">
      <defs>
        <linearGradient id={`${id}a`} x1="0" y1="0.2" x2="1" y2="0.8">
          <stop offset="0" stopColor="#1eb53a" />
          <stop offset="0.5" stopColor="#fcd116" />
          <stop offset="1" stopColor="#00a3dd" />
        </linearGradient>
        <linearGradient id={`${id}b`} x1="0" y1="1" x2="1" y2="0">
          <stop offset="0" stopColor="#00a3dd" />
          <stop offset="0.6" stopColor="#7fd3f0" />
          <stop offset="1" stopColor="#e9f8fd" />
        </linearGradient>
        <linearGradient id={`${id}c`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0" stopColor="#0b0b0b" stopOpacity="0" />
          <stop offset="0.5" stopColor="#0b0b0b" stopOpacity="0.85" />
          <stop offset="1" stopColor="#0b0b0b" stopOpacity="0" />
        </linearGradient>
        <filter id={`${id}f`} x="-30%" y="-30%" width="160%" height="160%">
          <feGaussianBlur stdDeviation="4" />
        </filter>
      </defs>
      <g filter={`url(#${id}f)`}>
        <path d="M-40 214C20 150 70 250 124 186S214 96 262 150" fill="none" stroke={`url(#${id}a)`} strokeWidth="46" strokeLinecap="round" />
        <path d="M-30 158C30 112 98 196 142 128S226 58 252 92" fill="none" stroke={`url(#${id}b)`} strokeWidth="24" strokeLinecap="round" opacity="0.9" />
      </g>
      <path d="M-20 184C34 136 82 222 130 168S210 100 250 134" fill="none" stroke={`url(#${id}c)`} strokeWidth="5" strokeLinecap="round" />
      <path d="M-26 200C26 146 78 236 128 176S212 92 256 142" fill="none" stroke="#fff" strokeOpacity="0.6" strokeWidth="1.6" />
    </svg>
  )
}

/* Small round Tanzania flag for suggestion rows (decorative). */
export function TzFlag() {
  return (
    <span className="dchat-flag" aria-hidden="true">
      <svg viewBox="0 0 24 24" focusable="false">
        <path d="M0 0h24L0 24Z" fill="#1eb53a" />
        <path d="M24 0v24H0Z" fill="#00a3dd" />
        <path d="M-2 26 26 -2" stroke="#fcd116" strokeWidth="9" />
        <path d="M-2 26 26 -2" stroke="#000" strokeWidth="5.4" />
      </svg>
    </span>
  )
}

/* The staggered-lines menu: language, new chat, clear history, disclaimer. */
export function ChatMenu({ t, lang, onLang, onNewChat, onClearHistory, className = '' }) {
  const [open, setOpen] = useState(false)
  const root = useRef(null)
  const id = useId()

  useEffect(() => {
    if (!open) return undefined
    const onDown = (e) => {
      if (!root.current?.contains(e.target)) setOpen(false)
    }
    const onKey = (e) => {
      if (e.key !== 'Escape') return
      e.preventDefault()
      e.stopPropagation()
      setOpen(false)
      root.current?.querySelector('button')?.focus()
    }
    document.addEventListener('pointerdown', onDown)
    document.addEventListener('keydown', onKey, true)
    root.current?.querySelector('[role="menu"] button')?.focus()
    return () => {
      document.removeEventListener('pointerdown', onDown)
      document.removeEventListener('keydown', onKey, true)
    }
  }, [open])

  const choose = (fn) => () => {
    setOpen(false)
    fn()
    root.current?.querySelector('button')?.focus()
  }
  const onMenuKey = (e) => {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
    e.preventDefault()
    const items = [...e.currentTarget.querySelectorAll('button')]
    const i = items.indexOf(document.activeElement)
    items[(i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length]?.focus()
  }

  return (
    <div className={`dchat-menu ${className}`} ref={root}>
      <IconButton
        icon="menu"
        label={t.menu}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? id : undefined}
        onClick={() => setOpen((o) => !o)}
        className="dchat-round"
      />
      {open && (
        <div className="dchat-menu__pop" role="menu" id={id} aria-label={t.menu} onKeyDown={onMenuKey}>
          <p className="dchat-menu__label">{t.language}</p>
          {[
            ['sw', 'Kiswahili'],
            ['en', 'English'],
          ].map(([code, label]) => (
            <button key={code} type="button" role="menuitemradio" aria-checked={lang === code} lang={code} onClick={choose(() => onLang(code))}>
              <ChatIcon name="language" size={17} />
              <span>{label}</span>
              {lang === code && <ChatIcon name="check" size={16} className="dchat-menu__check" />}
            </button>
          ))}
          <hr />
          <button type="button" role="menuitem" onClick={choose(onNewChat)}>
            <ChatIcon name="retry" size={17} />
            <span>{t.newChat}</span>
          </button>
          <button type="button" role="menuitem" onClick={choose(onClearHistory)}>
            <ChatIcon name="trash" size={17} />
            <span>{t.clearHistory}</span>
          </button>
          <p className="dchat-menu__note">
            <ChatIcon name="info" size={14} />
            <span>{t.disclaimer}</span>
          </p>
        </div>
      )}
    </div>
  )
}
