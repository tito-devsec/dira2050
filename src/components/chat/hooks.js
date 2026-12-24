import { useEffect, useState } from 'react'

export function useMedia(query) {
  const [match, setMatch] = useState(() => typeof window !== 'undefined' && window.matchMedia(query).matches)
  useEffect(() => {
    const m = window.matchMedia(query)
    const update = () => setMatch(m.matches)
    update()
    m.addEventListener('change', update)
    return () => m.removeEventListener('change', update)
  }, [query])
  return match
}

/** "9:41"-style clock for the phone's status bar. */
export function useClock() {
  const now = () => {
    const d = new Date()
    return `${d.getHours()}:${String(d.getMinutes()).padStart(2, '0')}`
  }
  const [time, setTime] = useState(now)
  useEffect(() => {
    const id = setInterval(() => setTime(now()), 15000)
    return () => clearInterval(id)
  }, [])
  return time
}

/** Keeps a full-screen sheet above the on-screen keyboard: phones shrink only the visual viewport. */
// How much to shrink the floating phone frame so its full design height fits the window.
// The frame is laid out at its real size and scaled as a whole, like a picture of a phone,
// instead of squeezing its content into a narrower screen.
const fitFor = (height, margin) => Math.min(1, Math.max(0.5, (window.innerHeight - margin) / height))

export function useFit(height, margin, active) {
  const [fit, setFit] = useState(() => (typeof window === 'undefined' ? 1 : fitFor(height, margin)))
  useEffect(() => {
    if (!active) return undefined
    const update = () => setFit(fitFor(height, margin))
    update()
    window.addEventListener('resize', update)
    return () => window.removeEventListener('resize', update)
  }, [height, margin, active])
  return fit
}

export function useVisualViewport(active) {
  useEffect(() => {
    const vv = window.visualViewport
    if (!active || !vv) return undefined
    const root = document.documentElement
    const update = () => {
      root.style.setProperty('--dchat-vh', `${Math.round(vv.height)}px`)
      root.style.setProperty('--dchat-top', `${Math.round(vv.offsetTop)}px`)
    }
    update()
    vv.addEventListener('resize', update)
    vv.addEventListener('scroll', update)
    return () => {
      vv.removeEventListener('resize', update)
      vv.removeEventListener('scroll', update)
      root.style.removeProperty('--dchat-vh')
      root.style.removeProperty('--dchat-top')
    }
  }, [active])
}

const FOCUSABLE = 'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

/** While active, Tab and Shift+Tab cycle inside `ref` (modal layouts). */
export function useFocusTrap(ref, active) {
  useEffect(() => {
    if (!active) return undefined
    const onKey = (e) => {
      const root = ref.current
      if (e.key !== 'Tab' || !root) return
      const items = [...root.querySelectorAll(FOCUSABLE)].filter((el) => !el.closest('[inert]') && el.getClientRects().length)
      if (!items.length) return
      const first = items[0]
      const last = items[items.length - 1]
      const inside = root.contains(document.activeElement)
      if (e.shiftKey && (!inside || document.activeElement === first || document.activeElement === root)) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && (!inside || document.activeElement === last)) {
        e.preventDefault()
        first.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [ref, active])
}
