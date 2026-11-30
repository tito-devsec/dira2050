const DIGITS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9]

/**
 * Number whose digits roll up like an odometer. Markup only — the roll is
 * driven by GSAP in the section that owns it (see DiraStats).
 */
export default function Odometer({ value, className = '' }) {
  const chars = [...String(value)]
  return (
    <span className={`odo ${className}`} data-odometer aria-label={value} role="text">
      <span className="odo__zero" aria-hidden="true">
        0
      </span>
      <span className="odo__num" aria-hidden="true">
        {chars.map((ch, i) =>
          /\d/.test(ch) ? (
            <span className="odo__mask" key={i}>
              <span className="odo__ghost">{ch}</span>
              <span className="odo__roller" data-digit={ch}>
                {DIGITS.map((d, j) => (
                  <span key={j}>{d}</span>
                ))}
              </span>
            </span>
          ) : (
            <span className="odo__static" key={i}>
              {ch}
            </span>
          ),
        )}
      </span>
    </span>
  )
}
