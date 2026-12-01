import { useState } from 'react'
import SplitHeading from './ui/SplitHeading'
import Icon from './ui/Icon'
import { faq } from '../data/content'
import './Faq.css'

/* Two-column accordion; only one answer open at a time. */
export default function Faq() {
  const [open, setOpen] = useState(null)
  const half = Math.ceil(faq.items.length / 2)
  const cols = [faq.items.slice(0, half), faq.items.slice(half)]

  return (
    <section className="faq section flag-edge" id="maswali">
      <div className="container">
        <header className="faq__head">
          <span className="eyebrow" data-reveal>
            {faq.eyebrow}
          </span>
          <SplitHeading className="h2" text={faq.title} />
        </header>

        <div className="faq__cols">
          {cols.map((col, ci) => (
            <div className="faq__col" key={ci}>
              {col.map((item, ii) => {
                const id = `faq-${ci}-${ii}`
                const isOpen = open === id
                return (
                  <div className={`faq__item ${isOpen ? 'is-open' : ''}`} key={id} data-reveal>
                    <button
                      type="button"
                      className="faq__q"
                      aria-expanded={isOpen}
                      aria-controls={`${id}-a`}
                      onClick={() => setOpen(isOpen ? null : id)}
                    >
                      <span>{item.q}</span>
                      <span className="faq__icon" aria-hidden="true">
                        <Icon name="plus" size={22} strokeWidth={2} />
                      </span>
                    </button>
                    <div className="faq__a" id={`${id}-a`} role="region" inert={!isOpen ? true : undefined}>
                      <div>
                        <p>{item.a}</p>
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
