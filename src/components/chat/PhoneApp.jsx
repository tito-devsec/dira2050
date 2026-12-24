import DiraAvatar from './Avatar'
import { COPY, SUGGESTIONS } from './copy'
import { Composer, Thread } from './Thread'
import { ChatIcon, ChatMenu, IconButton, Silk } from './ui'
import VoiceScreen from './VoiceScreen'

const EN = COPY.en

/* The phone-sized chatbot: home (cards + recent questions), chat and voice screens. */
export default function PhoneApp({ chat, t, screen, go, framed, onClose }) {
  const bilingual = !chat.lang
  const status = chat.typing ? t.typing : chat.offline ? t.offline : t.online
  const popular = chat.recent.length === 0
  const rows = popular
    ? bilingual
      ? [SUGGESTIONS.sw[0], SUGGESTIONS.en[1], SUGGESTIONS.sw[3], SUGGESTIONS.en[4]]
      : SUGGESTIONS[chat.lang].slice(0, 4)
    : chat.recent.slice(0, 4)

  const ask = (q) => {
    go('chat')
    chat.send(q)
  }
  const startNew = () => {
    chat.reset()
    go('chat')
  }
  const menu = (
    <ChatMenu t={t} lang={chat.lang} onLang={chat.setLang} onNewChat={startNew} onClearHistory={chat.clearRecent} />
  )
  const second = (sw, en) => (bilingual ? <small lang="en">{en}</small> : <small>{sw}</small>)

  return (
    <div className={`dchat-app ${framed ? 'is-framed' : 'is-full'}`} lang={chat.lang || 'sw'}>
      <section className="dchat-screen dchat-home" data-pos={screen === 'home' ? 'on' : 'left'} inert={screen !== 'home'}>
        <header className="dchat-top">
          <div className="dchat-who">
            <DiraAvatar size="md" />
            <div className="dchat-who__text">
              <strong>{t.name}</strong>
              <span>{status}</span>
            </div>
          </div>
          <div className="dchat-top__actions">
            {menu}
            {!framed && <IconButton icon="close" label={t.close} onClick={onClose} className="dchat-round" />}
          </div>
        </header>

        <div className="dchat-home__scroll" data-lenis-prevent>
          <p className="dchat-eyebrow">{bilingual ? 'Habari! · Hello!' : t.hello}</p>
          <h2 className="dchat-home__title">
            {t.lead} <span>{t.ask}</span>
          </h2>
          {bilingual && (
            <p className="dchat-home__sub" lang="en">
              {EN.lead} {EN.ask}
            </p>
          )}

          <div className="dchat-cards">
            <button type="button" className="dchat-card dchat-card--talk" onClick={() => go('voice')}>
              <Silk />
              <span className="dchat-card__top">
                <span className="dchat-card__icon">
                  <ChatIcon name="mic" size={18} />
                </span>
                <ChatIcon name="external" size={16} className="dchat-card__go" />
              </span>
              <span className="dchat-card__text">
                <strong>{t.talk}</strong>
                {second(t.talkSub, EN.talk)}
              </span>
            </button>
            <button type="button" className="dchat-card dchat-card--chat" onClick={() => go('chat')}>
              <span className="dchat-card__top">
                <span className="dchat-card__icon">
                  <ChatIcon name="chat" size={17} />
                </span>
                <ChatIcon name="external" size={16} className="dchat-card__go" />
              </span>
              <span className="dchat-card__text">
                <strong>{t.chat}</strong>
                {second(t.chatSub, EN.chat)}
              </span>
            </button>
            <button
              type="button"
              className="dchat-card dchat-card--explore"
              onClick={() => {
                chat.showTopics()
                go('chat')
              }}
            >
              <span className="dchat-card__top">
                <span className="dchat-card__icon">
                  <ChatIcon name="compass" size={17} />
                </span>
                <ChatIcon name="external" size={16} className="dchat-card__go" />
              </span>
              <span className="dchat-card__text">
                <strong>{t.explore}</strong>
                {second(t.exploreSub, EN.explore)}
              </span>
            </button>
          </div>

          <div className="dchat-recent">
            <div className="dchat-recent__head">
              <h3>
                {popular ? t.popular : t.recent}
                {bilingual && <span lang="en"> · {popular ? EN.popular : EN.recent}</span>}
              </h3>
              {!popular && (
                <button type="button" onClick={chat.clearRecent}>
                  {t.clear}
                </button>
              )}
            </div>
            <ul>
              {rows.map((q) => (
                <li key={q}>
                  <button type="button" onClick={() => ask(q)}>
                    <span className="dchat-recent__icon">
                      <ChatIcon name={popular ? 'idea' : 'history'} size={16} />
                    </span>
                    <span className="dchat-recent__q">{q}</span>
                    <ChatIcon name="external" size={14} className="dchat-recent__go" />
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="dchat-home__foot">
          <button type="button" className="dchat-cta" onClick={startNew}>
            <span className="dchat-cta__label">
              {t.startNew}
              {bilingual && <small lang="en">{EN.startNew}</small>}
            </span>
            <span className="dchat-cta__go">
              <ChatIcon name="forward" size={18} />
            </span>
          </button>
        </div>
      </section>

      <section className="dchat-screen dchat-chat" data-pos={screen === 'chat' ? 'on' : 'right'} inert={screen !== 'chat'}>
        <header className="dchat-bar">
          <IconButton icon="back" label={t.back} onClick={() => go('home')} className="dchat-round" />
          <div className="dchat-who">
            <DiraAvatar size="sm" />
            <div className="dchat-who__text">
              <strong>{t.name}</strong>
              <span>{status}</span>
            </div>
          </div>
          <div className="dchat-top__actions">
            {menu}
            {!framed && <IconButton icon="close" label={t.close} onClick={onClose} className="dchat-round" />}
          </div>
        </header>
        <Thread chat={chat} t={t} variant="phone" />
        <Composer chat={chat} t={t} variant="phone" onMic={() => go('voice')} focus={screen === 'chat'} />
      </section>

      {screen === 'voice' && (
        <VoiceScreen chat={chat} t={t} onBack={() => go('home')} onKeyboard={() => go('chat')} />
      )}
    </div>
  )
}
