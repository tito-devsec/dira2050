import { useRef } from 'react'
import { gsap, ScrollTrigger, useGSAP, DESKTOP_MOTION } from '../../lib/motion'

const VB = 100
const RANGES = {
  // the neighbour colour recedes from the section's top edge with a rising dome
  reveal: { start: 'top bottom', end: 'top 30%' },
  // the next section's colour climbs over the bottom edge with a curved line
  cover: { start: 'bottom 60%', end: 'bottom top' },
}

/**
 * Curved section transition, drawn in a thin band at the top (reveal) or
 * bottom (cover) of a `position:relative` section. The band sits inside the
 * section's padding, so it never covers content. `color` = neighbour colour.
 */
export default function ArcEdge({ mode = 'reveal', color = '#ffffff', depth = 45 }) {
  const wrap = useRef(null)
  const path = useRef(null)

  useGSAP(
    () => {
      const mm = gsap.matchMedia()
      mm.add(DESKTOP_MOTION, () => {
        const section = wrap.current.parentElement
        const view = { p: 0 }
        const round = (v) => Math.round(v * 100) / 100

        const draw = () => {
          const fill = mode === 'cover' ? view.p : 1 - view.p
          const bend = 2 * depth * Math.sin(fill * Math.PI)
          if (mode === 'cover') {
            const top = round(VB - VB * fill)
            path.current.setAttribute('d', `M0 ${VB} L0 ${top} Q${VB / 2} ${round(top + bend)} ${VB} ${top} L${VB} ${VB} Z`)
          } else {
            const bottom = round(VB * fill)
            path.current.setAttribute('d', `M0 0 L0 ${bottom} Q${VB / 2} ${round(bottom - bend)} ${VB} ${bottom} L${VB} 0 Z`)
          }
        }

        const st = ScrollTrigger.create({
          trigger: section,
          ...RANGES[mode],
          onRefresh: (self) => {
            if (!gsap.isTweening(view)) view.p = self.progress
            draw()
          },
          onUpdate: (self) => {
            const lag = mode === 'reveal' && self.direction < 0 ? 0.4 : 1
            gsap.to(view, { p: self.progress, duration: lag, ease: 'expo.out', overwrite: true, onUpdate: draw })
          },
        })
        view.p = st.progress
        draw()

        return () => {
          gsap.killTweensOf(view)
          path.current?.setAttribute('d', '')
        }
      })
    },
    { scope: wrap },
  )

  return (
    <div ref={wrap} className={`arc-edge arc-edge--${mode}`} aria-hidden="true" style={{ color }}>
      <svg viewBox={`0 0 ${VB} ${VB}`} preserveAspectRatio="none">
        <path ref={path} />
      </svg>
    </div>
  )
}
