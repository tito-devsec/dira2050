import { useRef } from 'react'
import { gsap, useGSAP, DESKTOP_MOTION } from '../../lib/motion'

/** Image that drifts inside its rounded frame while the frame scrolls past. */
export default function ParallaxImage({ src, alt = '', speed = 0.1, className = '', eager = false, children }) {
  const frame = useRef(null)
  const img = useRef(null)

  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add(DESKTOP_MOTION, () => {
        gsap.fromTo(
          img.current,
          { yPercent: -speed * 100 },
          {
            yPercent: speed * 100,
            ease: 'none',
            scrollTrigger: { trigger: frame.current, start: 'top bottom', end: 'bottom top', scrub: true },
          },
        )
      })
    },
    { scope: frame },
  )

  return (
    <div ref={frame} className={`plx ${className}`}>
      <img ref={img} src={src} alt={alt} loading={eager ? 'eager' : 'lazy'} decoding="async" />
      {children}
    </div>
  )
}
