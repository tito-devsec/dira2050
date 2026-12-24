import { useCallback, useEffect, useRef, useState } from 'react'
import { lockScroll } from '../../lib/motion'
import Phone from '../ui/Phone'
import { COPY } from './copy'
import DesktopApp from './DesktopApp'
import { useClock, useFit, useFocusTrap, useMedia, useVisualViewport } from './hooks'
import PhoneApp from './PhoneApp'
import { IconButton } from './ui'
import useChat from './useChat'
import './chat.css'

// Phones (and very short windows) get the app full screen; larger screens get the phone frame.
const SHEET = '(max-width: 639.98px), (max-height: 599.98px)'
// The full-screen desktop layout is only offered on computers: wide screen, mouse or trackpad.
const COMPUTER = '(min-width: 1024px) and (hover: hover) and (pointer: fine)'
const SHORT = '(max-height: 599.98px)'
// The floating phone frame's design height (see .dchat-float in chat.css) and its space to the window edges.
const FRAME_HEIGHT = 760
const FRAME_MARGIN = 48

export default function ChatPanel({ state, onClose }) {
  const chat = useChat()
  const sheet = useMedia(SHEET)
  const computer = useMedia(COMPUTER)
  const short = useMedia(SHORT)
  const [wantDesktop, setWantDesktop] = useState(false)
  const [screen, setScreen] = useState('home')
  const root = useRef(null)
  const time = useClock()

  const visible = state !== 'closed'
  const desktop = visible && computer && (wantDesktop || short) // a short computer window can't fit the phone frame
  const modal = visible && (desktop || sheet)
  const t = COPY[chat.lang || 'sw']

  useVisualViewport(visible && sheet && !desktop)
  const fit = useFit(FRAME_HEIGHT, FRAME_MARGIN, visible && !sheet && !desktop)
  useFocusTrap(root, modal)

  useEffect(() => {
    if (!modal) return undefined
    lockScroll(true)
    return () => lockScroll(false)
  }, [modal])

  // Move focus into the chatbot when it opens or changes layout, unless a control already has it.
  useEffect(() => {
    if (state === 'open' && root.current && !root.current.contains(document.activeElement)) {
      root.current.focus({ preventScroll: true })
    }
  }, [state, desktop, sheet])

  const close = useCallback(() => {
    setWantDesktop(false)
    onClose()
  }, [onClose])

  // Escape leaves full screen first, then closes.
  useEffect(() => {
    if (!visible) return undefined
    const onKey = (e) => {
      if (e.key !== 'Escape' || e.defaultPrevented) return
      if (desktop && !short) setWantDesktop(false)
      else close()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [visible, desktop, short, close])

  if (!visible) return null
  const anim = state === 'closing' ? 'is-closing' : ''

  if (desktop) {
    return (
      <div ref={root} className={`dchat-root dchat-deskwrap ${anim}`} role="dialog" aria-modal="true" aria-label={t.name} tabIndex={-1}>
        <DesktopApp chat={chat} t={t} canCompress={!short} onCompress={() => setWantDesktop(false)} onClose={close} />
      </div>
    )
  }

  const app = <PhoneApp chat={chat} t={t} screen={screen} go={setScreen} framed={!sheet} onClose={close} />
  if (sheet) {
    return (
      <div ref={root} className={`dchat-root dchat-sheet ${anim}`} role="dialog" aria-modal="true" aria-label={t.name} tabIndex={-1}>
        {app}
      </div>
    )
  }
  return (
    <div
      ref={root}
      className={`dchat-root dchat-float ${anim}`}
      role="dialog"
      aria-label={t.name}
      tabIndex={-1}
      style={{ '--dchat-fit': fit }}
    >
      <div className="dchat-float__side">
        <IconButton icon="close" label={t.close} onClick={close} className="dchat-side-btn" />
        {computer && <IconButton icon="expand" label={t.expand} onClick={() => setWantDesktop(true)} className="dchat-side-btn" />}
      </div>
      <Phone time={time} darkStatus className="dchat-phone">
        {app}
      </Phone>
    </div>
  )
}
