import { useEffect, useId, useRef, useState } from 'react'
import { reducedMotion } from '../../lib/motion'
import DiraAvatar from './Avatar'
import { ChatIcon, IconButton, RichText } from './ui'

function Sources({ items, t }) {
  return (
    <div className="dchat-sources">
      <span className="dchat-sources__label">{t.source}:</span>
      {items.map((s) =>
        s.url ? (
          <a key={s.label} className="dchat-source" href={s.url} target="_blank" rel="noopener noreferrer">
            <ChatIcon name="document" size={13} />
            {s.label}
            <ChatIcon name="external" size={11} />
          </a>
        ) : (
          <span key={s.label} className="dchat-source">
            <ChatIcon name="document" size={13} />
            {s.label}
          </span>
        ),
      )}
    </div>
  )
}

export function Chips({ items, onPick }) {
  return (
    <div className="dchat-chips">
      {items.map((q) => (
        <button key={q} type="button" className="dchat-chip" onClick={() => onPick(q)}>
          <ChatIcon name="sparkles" size={13} />
          <span>{q}</span>
        </button>
      ))}
    </div>
  )
}

export function Thread({ chat, t, variant }) {
  const box = useRef(null)
  const { thread, typing, busy, send } = chat

  useEffect(() => {
    const el = box.current
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: reducedMotion() ? 'auto' : 'smooth' })
  }, [thread.length, typing])

  return (
    <div className={`dchat-thread dchat-thread--${variant}`} ref={box} data-lenis-prevent role="log" aria-label={t.conversation}>
      <div className="dchat-thread__inner">
        {thread.map((m, i) => {
          const lastOne = i === thread.length - 1
          return (
            <div key={m.id} className={`dchat-msg dchat-msg--${m.role}`} lang={m.lang}>
              {m.role === 'bot' && variant === 'desktop' && <DiraAvatar size="xs" online={false} />}
              <div className="dchat-msg__body">
                <div className="dchat-bubble">
                  <RichText text={m.text} />
                </div>
                {m.sources?.length > 0 && <Sources items={m.sources} t={t} />}
                {lastOne && m.role === 'bot' && !busy && m.suggestions?.length > 0 && <Chips items={m.suggestions} onPick={send} />}
              </div>
            </div>
          )
        })}
        {typing && (
          <div className="dchat-msg dchat-msg--bot">
            {variant === 'desktop' && <DiraAvatar size="xs" online={false} />}
            <div className="dchat-bubble dchat-typing" role="status" aria-label={t.typing}>
              <i />
              <i />
              <i />
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

export function Composer({ chat, t, variant, onMic, focus = false }) {
  const [text, setText] = useState('')
  const input = useRef(null)
  const id = useId()

  useEffect(() => {
    if (focus && window.matchMedia('(pointer: fine)').matches) input.current?.focus({ preventScroll: true })
  }, [focus])

  const submit = (e) => {
    e.preventDefault()
    const value = text.trim()
    if (!value || chat.busy) return
    setText('')
    chat.send(value)
  }

  const placeholder = variant === 'desktop' ? t.deskPlaceholder : t.placeholder
  return (
    <form className={`dchat-composer dchat-composer--${variant}`} onSubmit={submit}>
      <div className="dchat-composer__field">
        <label className="dchat-sr" htmlFor={id}>
          {placeholder}
        </label>
        <input
          id={id}
          ref={input}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={placeholder}
          maxLength={600}
          autoComplete="off"
          enterKeyHint="send"
        />
        {onMic && <IconButton icon="mic" label={t.voice} onClick={onMic} className="dchat-composer__mic" size={19} />}
      </div>
      <button type="submit" className="dchat-send" aria-label={t.send} title={t.send} disabled={!text.trim() || chat.busy}>
        <ChatIcon name="send" size={18} />
      </button>
    </form>
  )
}
