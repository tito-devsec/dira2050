/**
 * Seamless CSS marquee: the content is rendered twice and the track moves -50%.
 * `render(isClone)` lets clones drop out of the tab order / accessibility tree.
 */
export default function Marquee({ render, duration = 40, className = '', pauseOnHover = false, reverse = false }) {
  return (
    <div
      className={`marquee ${pauseOnHover ? 'marquee--pause' : ''} ${reverse ? 'marquee--reverse' : ''} ${className}`}
      style={{ '--dur': `${duration}s` }}
    >
      <div className="marquee__track">
        <div className="marquee__group">{render(false)}</div>
        <div className="marquee__group" aria-hidden="true">
          {render(true)}
        </div>
      </div>
    </div>
  )
}
