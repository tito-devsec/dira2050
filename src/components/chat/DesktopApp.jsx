import DiraAvatar from './Avatar'
import { COPY, starterQuestions } from './copy'
import { Composer, Thread } from './Thread'
import { ChatIcon, ChatMenu, IconButton, TzFlag } from './ui'

const EN = COPY.en

/* Full-screen chatbot for computers: a centred greeting with one big question box, then the
   conversation in a centred column. */
export default function DesktopApp({ chat, t, onCompress, canCompress, onClose }) {
  const bilingual = !chat.lang
  const status = chat.typing ? t.typing : chat.offline ? t.offline : t.online

  return (
    <div className="dchat-desk" lang={chat.lang || 'sw'}>
      <div className="dchat-desk__glow" aria-hidden="true" />
      <header className="dchat-desk__top">
        <div className="dchat-who">
          <DiraAvatar size="md" />
          <div className="dchat-who__text">
            <strong>{t.name}</strong>
            <span>{status}</span>
          </div>
        </div>
        <div className="dchat-desk__actions">
          <ChatMenu t={t} lang={chat.lang} onLang={chat.setLang} onNewChat={chat.reset} onClearHistory={chat.clearRecent} />
          {canCompress && <IconButton icon="compress" label={t.compress} onClick={onCompress} className="dchat-round" />}
          <IconButton icon="close" label={t.close} onClick={onClose} className="dchat-round" />
        </div>
      </header>

      {chat.started ? (
        <>
          <Thread chat={chat} t={t} variant="desktop" />
          <div className="dchat-desk__dock">
            <Composer chat={chat} t={t} variant="desktop" focus />
          </div>
        </>
      ) : (
        <main className="dchat-desk__hero">
          <DiraAvatar size="xl" online={false} />
          <h2>
            {t.deskTitle}
            {bilingual && (
              <span className="dchat-desk__alt" lang="en">
                {EN.deskTitle}
              </span>
            )}
          </h2>
          <p>
            {bilingual ? (
              <>
                {COPY.sw.ask} <span lang="en">{EN.ask}</span>
              </>
            ) : (
              t.deskSub
            )}
          </p>
          <Composer chat={chat} t={t} variant="desktop" focus />
          <ul className="dchat-desk__ideas">
            {starterQuestions(chat.lang).map((q) => (
              <li key={q}>
                <button type="button" onClick={() => chat.send(q)}>
                  <TzFlag />
                  <span>{q}</span>
                  <ChatIcon name="external" size={15} className="dchat-desk__go" />
                </button>
              </li>
            ))}
          </ul>
        </main>
      )}

      <footer className="dchat-desk__foot">
        <ChatIcon name="info" size={14} />
        <span>{t.disclaimer}</span>
      </footer>
    </div>
  )
}
