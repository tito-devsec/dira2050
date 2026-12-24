/* The chatbot's avatar: the Sauti 2050 mark (speech bubble with voice bars) on a flag-blue disc,
   with a green "online" dot. Kept apart from the icon set so the launcher stays light. */
export default function DiraAvatar({ size = 'md', online = true }) {
  return (
    <span className={`dchat-ava dchat-ava--${size}`}>
      <svg viewBox="0 0 32 32" aria-hidden="true" focusable="false">
        <path
          className="dchat-ava__bubble"
          d="M8 3h16a6 6 0 0 1 6 6v10a6 6 0 0 1-6 6H13l-6.2 4.6A1 1 0 0 1 5.2 29V24.3A6 6 0 0 1 2 19V9a6 6 0 0 1 6-6Z"
        />
        <rect className="dchat-ava__bar" x="8.5" y="11" width="3" height="6" rx="1.5" />
        <rect className="dchat-ava__bar" x="13.5" y="7.5" width="3" height="13" rx="1.5" />
        <rect className="dchat-ava__bar" x="18.5" y="9.5" width="3" height="9" rx="1.5" />
        <rect className="dchat-ava__bar" x="23.5" y="12" width="2.6" height="4" rx="1.3" />
      </svg>
      {online && <span className="dchat-ava__dot" />}
    </span>
  )
}
