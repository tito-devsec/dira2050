/* Sauti 2050 mark: a speech bubble holding voice bars ("sauti" = voice). */
export default function Logo({ className = '', withWord = true }) {
  return (
    <span className={`logo ${className}`}>
      <svg className="logo__mark" viewBox="0 0 32 32" aria-hidden="true">
        <path
          className="logo__bubble"
          d="M8 3h16a6 6 0 0 1 6 6v10a6 6 0 0 1-6 6H13l-6.2 4.6A1 1 0 0 1 5.2 29V24.3A6 6 0 0 1 2 19V9a6 6 0 0 1 6-6Z"
        />
        <rect className="logo__bar" x="8.5" y="11" width="3" height="6" rx="1.5" />
        <rect className="logo__bar" x="13.5" y="7.5" width="3" height="13" rx="1.5" />
        <rect className="logo__bar" x="18.5" y="9.5" width="3" height="9" rx="1.5" />
        <rect className="logo__bar" x="23.5" y="12" width="2.6" height="4" rx="1.3" />
      </svg>
      {withWord && (
        <span className="logo__word">
          sauti<em>2050</em>
        </span>
      )}
    </span>
  )
}
