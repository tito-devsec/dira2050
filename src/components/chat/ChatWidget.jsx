import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { reducedMotion } from '../../lib/motion'
import DiraAvatar from './Avatar'
import './launcher.css'

const loadPanel = () => import('./ChatPanel')
const ChatPanel = lazy(loadPanel)

/* Floating "Dira2050 Chatbot" button (bottom right). The chatbot itself loads on first use. */
export default function ChatWidget() {
  const [state, setState] = useState('closed') // closed | open | closing
  const [used, setUsed] = useState(false)
  const button = useRef(null)
  const timer = useRef(0)
  const refocus = useRef(false)

  const open = () => {
    clearTimeout(timer.current)
    setUsed(true)
    setState('open')
  }
  const close = useCallback(() => {
    setState('closing')
    timer.current = setTimeout(
      () => {
        refocus.current = true
        setState('closed')
      },
      reducedMotion() ? 0 : 220,
    )
  }, [])

  // Give focus back to the launcher once it is visible again (a hidden button can't take focus).
  useEffect(() => {
    if (state !== 'closed' || !refocus.current) return
    refocus.current = false
    button.current?.focus({ preventScroll: true })
  }, [state])

  return (
    <>
      <button
        ref={button}
        type="button"
        className={`dchat-launcher ${state === 'closed' ? '' : 'is-hidden'}`}
        onClick={open}
        onPointerEnter={loadPanel}
        onFocus={loadPanel}
        aria-haspopup="dialog"
        aria-expanded={state === 'open'}
        aria-label="Fungua Dira2050 chatbot"
      >
        <DiraAvatar size="launcher" />
        <span className="dchat-launcher__text" aria-hidden="true">
          <strong>Dira2050 Chatbot</strong>
          <span>Mtandaoni</span>
        </span>
      </button>
      {used && (
        <Suspense fallback={null}>
          <ChatPanel state={state} onClose={close} />
        </Suspense>
      )}
    </>
  )
}
