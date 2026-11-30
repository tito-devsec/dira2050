import './Phone.css'

/* Realistic phone shell: titanium frame, side buttons, Dynamic Island,
   iOS-style status bar and home indicator. Put any app UI inside. */
export default function Phone({ children, time = '9:41', darkStatus = false, className = '' }) {
  return (
    <div className={`phone-x ${className}`}>
      <span className="phone-x__btn phone-x__btn--action" />
      <span className="phone-x__btn phone-x__btn--vol-up" />
      <span className="phone-x__btn phone-x__btn--vol-down" />
      <span className="phone-x__btn phone-x__btn--power" />
      <div className="phone-x__screen">
        <div className={`phone-x__status ${darkStatus ? 'is-dark' : ''}`}>
          <span className="phone-x__time">{time}</span>
          <span className="phone-x__island" />
          <span className="phone-x__icons">
            <svg viewBox="0 0 18 12" aria-hidden="true">
              <rect x="0" y="8" width="3" height="4" rx="1" />
              <rect x="5" y="5.5" width="3" height="6.5" rx="1" />
              <rect x="10" y="3" width="3" height="9" rx="1" />
              <rect x="15" y="0" width="3" height="12" rx="1" />
            </svg>
            <svg viewBox="0 0 16 12" aria-hidden="true">
              <path d="M8 2.2c2.3 0 4.4.9 6 2.4l1.3-1.4A10.4 10.4 0 0 0 8 .3 10.4 10.4 0 0 0 .7 3.2L2 4.6a8.5 8.5 0 0 1 6-2.4Zm0 3.9c1.3 0 2.5.5 3.4 1.3l1.3-1.4A6.8 6.8 0 0 0 8 4.2c-1.8 0-3.5.7-4.7 1.8l1.3 1.4C5.5 6.6 6.7 6.1 8 6.1Zm0 3.9 2-2.1a3 3 0 0 0-4 0L8 10Z" />
            </svg>
            <span className="phone-x__battery">
              <span />
            </span>
          </span>
        </div>
        <div className="phone-x__app">{children}</div>
        <span className="phone-x__home" />
      </div>
    </div>
  )
}
