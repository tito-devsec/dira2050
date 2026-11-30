import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { useGSAP } from '@gsap/react'
import Lenis from 'lenis'

gsap.registerPlugin(ScrollTrigger, useGSAP)

export { gsap, ScrollTrigger, useGSAP }

export const reducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

export const finePointer = () =>
  typeof window !== 'undefined' && window.matchMedia('(pointer: fine)').matches

/* Desktop-only effects follow the inspo site: pointer:fine, >=992px, motion allowed. */
export const DESKTOP_MOTION = '(min-width: 992px) and (prefers-reduced-motion: no-preference)'

let lenis = null

/** Smooth scrolling (Lenis, lerp 0.1) driven by the GSAP ticker so ScrollTrigger stays in sync. */
export function startSmoothScroll() {
  if (lenis || reducedMotion() || !finePointer()) return () => {}
  lenis = new Lenis({ lerp: 0.1, smoothWheel: true })
  lenis.on('scroll', ScrollTrigger.update)
  const raf = (time) => lenis?.raf(time * 1000)
  gsap.ticker.add(raf)
  gsap.ticker.lagSmoothing(0)
  return () => {
    gsap.ticker.remove(raf)
    lenis?.destroy()
    lenis = null
  }
}

export const NAV_OFFSET = -96

/** Scroll to an element id (or 0) — smooth via Lenis when available. */
export function scrollToTarget(target) {
  const el = typeof target === 'string' ? document.querySelector(target) : target
  if (el == null && target !== 0) return
  if (lenis) {
    lenis.scrollTo(target === 0 ? 0 : el, { offset: NAV_OFFSET, duration: 1.4 })
    return
  }
  const top = target === 0 ? 0 : el.getBoundingClientRect().top + window.scrollY + NAV_OFFSET
  window.scrollTo({ top, behavior: reducedMotion() ? 'auto' : 'smooth' })
}

export const lockScroll = (locked) => {
  if (lenis) locked ? lenis.stop() : lenis.start()
  document.documentElement.style.overflow = locked ? 'hidden' : ''
}
