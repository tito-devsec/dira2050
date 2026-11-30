import { Fragment } from 'react'

/**
 * Parse "Plain words *italic serif words*" (and "\n" for a forced line break)
 * into segments. Mirrors the inspo's grotesk + italic-serif headline mix.
 */
export function parseEm(text) {
  return String(text)
    .split(/(\*[^*]+\*)/)
    .filter(Boolean)
    .map((t) => (t.startsWith('*') && t.endsWith('*') ? { t: t.slice(1, -1), em: true } : { t, em: false }))
}

export const plain = (text) => String(text).replace(/\*/g, '').replace(/\n/g, ' ')

/** Inline renderer without word masks (for small text, buttons, cards). */
export function Em({ text }) {
  return parseEm(text).map((seg, i) => {
    const lines = seg.t.split('\n')
    const content = lines.map((l, j) => (
      <Fragment key={j}>
        {j > 0 && <br />}
        {l}
      </Fragment>
    ))
    return seg.em ? <em key={i}>{content}</em> : <Fragment key={i}>{content}</Fragment>
  })
}

/**
 * Heading split into masked words. App-level motion code animates
 * `[data-split] .w` upward from behind the mask when the heading scrolls in.
 */
export default function SplitHeading({ as: Tag = 'h2', text, className = '', onLoad = false, ...rest }) {
  const tokens = []
  parseEm(text).forEach((seg) => {
    seg.t.split(/(\n|\s+)/).forEach((tok) => {
      if (!tok) return
      if (tok === '\n') tokens.push({ br: true })
      else if (/^\s+$/.test(tok)) tokens.push({ space: true })
      else tokens.push({ w: tok, em: seg.em })
    })
  })

  return (
    <Tag
      className={className}
      aria-label={plain(text)}
      data-split={onLoad ? 'load' : 'scroll'}
      {...rest}
    >
      {tokens.map((tk, i) => {
        if (tk.br) return <br key={i} />
        if (tk.space) return ' '
        return (
          <span className="w-mask" key={i} aria-hidden="true">
            {tk.em ? <em className="w">{tk.w}</em> : <span className="w">{tk.w}</span>}
          </span>
        )
      })}
    </Tag>
  )
}
