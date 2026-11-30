import { useRef } from 'react'

/**
 * Pill button with a "directional" circle fill: the fill grows from the point
 * where the pointer enters and collapses toward the point where it leaves.
 */
export default function Button({
  href,
  onClick,
  variant = 'dark',
  size,
  icon,
  children,
  className = '',
  external = false,
  type = 'button',
  ...rest
}) {
  const ref = useRef(null)
  const circle = useRef(null)

  const onHover = (event) => {
    const el = ref.current
    const c = circle.current
    if (!el || !c) return
    const r = el.getBoundingClientRect()
    const enter = event.type === 'mouseenter'
    const x = ((event.clientX - r.left) / r.width) * 100
    const y = ((event.clientY - r.top) / r.height) * 100
    const fromCenter = Math.abs(((event.clientX - (r.left + r.width / 2)) / (r.width / 2)) * 50)
    c.style.left = `${x.toFixed(1)}%`
    c.style.top = `${y.toFixed(1)}%`
    c.style.width = `${(115 + fromCenter * 2).toFixed(1)}%`
    c.style.transform = `translate(-50%, -50%) scale(${enter ? 1 : 0}) rotate(0.001deg)`
    el.classList.toggle('is-hover', enter)
  }

  const cls = [
    'btn',
    variant !== 'dark' && `btn--${variant}`,
    size === 'sm' && 'btn--sm',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  const inner = (
    <>
      <span className="btn__circle-wrap" aria-hidden="true">
        <span ref={circle} className="btn__circle" />
      </span>
      <span className="btn__text">{children}</span>
      {icon}
    </>
  )

  const handlers = { onMouseEnter: onHover, onMouseLeave: onHover, onClick }

  if (href) {
    const ext = external ? { target: '_blank', rel: 'noopener noreferrer' } : {}
    return (
      <a ref={ref} href={href} className={cls} {...handlers} {...ext} {...rest}>
        {inner}
      </a>
    )
  }
  return (
    <button ref={ref} type={type} className={cls} {...handlers} {...rest}>
      {inner}
    </button>
  )
}
