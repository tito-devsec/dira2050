import { useEffect, useRef, useState } from 'react'
import { reducedMotion } from '../../lib/motion'
import { ChatIcon, IconButton } from './ui'

const Recognition = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null
const synth = typeof window !== 'undefined' && 'speechSynthesis' in window ? window.speechSynthesis : null
const LOCALES = { sw: 'sw-TZ', en: 'en-US' }

const plain = (text) => text.replace(/[*_]/g, '').replace(/\s+/g, ' ').trim()

function pickVoice(lang) {
  if (!synth) return null
  const voices = synth.getVoices()
  const norm = (v) => (v.lang || '').toLowerCase().replace('_', '-')
  if (lang === 'en') return voices.find((v) => norm(v) === 'en-gb') || voices.find((v) => norm(v).startsWith('en')) || null
  return voices.find((v) => norm(v) === 'sw-tz') || voices.find((v) => norm(v).startsWith('sw')) || null
}

/* Voice mode: speak a question (Web Speech API), hear the answer read aloud when the device has a
   voice for the language. The answer appears as large text; words not yet read stay faded. */
export default function VoiceScreen({ chat, t, onBack, onKeyboard }) {
  const lang = chat.lang || 'sw'
  const [phase, setPhase] = useState(Recognition ? 'idle' : 'unsupported') // idle|listening|thinking|speaking|done|unsupported
  const [said, setSaid] = useState('')
  const [hearing, setHearing] = useState('')
  const [answer, setAnswer] = useState('')
  const [progress, setProgress] = useState(0)
  const [notice, setNotice] = useState('')
  const [readAloud, setReadAloud] = useState(Boolean(synth))
  const rec = useRef(null)
  const alive = useRef(true)
  const pace = useRef(null)
  const cap = useRef(0)
  const shown = useRef(0)
  const reveal = (n) => {
    shown.current = Math.max(shown.current, n)
    setProgress(shown.current)
  }

  useEffect(() => {
    alive.current = true
    synth?.getVoices() // voices load lazily in some browsers
    return () => {
      alive.current = false
      rec.current?.abort()
      synth?.cancel()
      clearInterval(pace.current)
    }
  }, [])

  const finish = (text) => {
    clearInterval(pace.current)
    if (!alive.current) return
    reveal(text.length)
    setPhase('done')
  }

  const present = (raw, replyLang) => {
    const text = plain(raw)
    setAnswer(text)
    shown.current = 0
    setProgress(0)
    setPhase('speaking')
    clearInterval(pace.current)
    if (reducedMotion() && !readAloud) return finish(text)
    const voice = readAloud ? pickVoice(replyLang) : null
    if (!voice) {
      if (readAloud && synth) setNotice(replyLang === lang ? t.noVoice : '')
      pace.current = setInterval(() => {
        reveal(Math.min(text.length, shown.current + 5))
        if (shown.current >= text.length) finish(text)
      }, 55)
      return undefined
    }
    // Read sentence by sentence (long utterances get cut off in some browsers); the words light up
    // with the voice's word boundaries, or at reading pace when the voice doesn't report them.
    synth.cancel()
    const sentences = text.match(/[^.!?;:]+[.!?;:]*\s*/g) || [text]
    let offset = 0
    cap.current = 0
    pace.current = setInterval(() => reveal(Math.min(cap.current, shown.current + 2)), 140)
    sentences.forEach((sentence, i) => {
      const start = offset
      offset += sentence.length
      const u = new SpeechSynthesisUtterance(sentence.trim())
      u.voice = voice
      u.lang = voice.lang
      u.onstart = () => {
        cap.current = start + sentence.length
        reveal(start)
      }
      u.onboundary = (e) => reveal(start + e.charIndex + (e.charLength || 0))
      u.onend = () => {
        reveal(start + sentence.length)
        if (i === sentences.length - 1) finish(text)
      }
      u.onerror = () => {
        if (i === sentences.length - 1) finish(text)
      }
      synth.speak(u)
    })
    return undefined
  }

  const ask = async (text) => {
    setSaid(text)
    setHearing('')
    setPhase('thinking')
    const reply = await chat.send(text)
    if (!alive.current) return
    if (!reply) {
      setPhase('idle')
      return
    }
    present(reply.messages.join(' '), reply.lang)
  }

  const listen = () => {
    if (!Recognition || chat.busy) return
    synth?.cancel()
    clearInterval(pace.current)
    setNotice('')
    setSaid('')
    setHearing('')
    setAnswer('')
    shown.current = 0
    setProgress(0)
    const r = new Recognition()
    r.lang = LOCALES[lang]
    r.interimResults = true
    r.continuous = false
    r.maxAlternatives = 1
    let finalText = ''
    let interimText = ''
    let failed = false
    r.onresult = (e) => {
      let interim = ''
      for (let i = e.resultIndex; i < e.results.length; i += 1) {
        const result = e.results[i]
        if (result.isFinal) finalText += `${result[0].transcript} `
        else interim += result[0].transcript
      }
      interimText = interim
      setSaid(finalText.trim())
      setHearing(interim.trim())
    }
    r.onerror = (e) => {
      if (e.error === 'aborted') return
      failed = true
      const messages = {
        'not-allowed': t.voiceDenied,
        'service-not-allowed': t.voiceDenied,
        'no-speech': t.voiceNoSpeech,
        'audio-capture': t.voiceNoMic,
        'language-not-supported': t.voiceLangMissing,
      }
      setNotice(messages[e.error] || t.voiceError)
    }
    r.onend = () => {
      rec.current = null
      if (!alive.current) return
      const text = (finalText || interimText).trim()
      if (text && !failed) {
        ask(text)
        return
      }
      setPhase('idle')
      if (!failed) setNotice(t.voiceNoSpeech)
    }
    try {
      r.start()
      rec.current = r
      setPhase('listening')
    } catch {
      setNotice(t.voiceError)
    }
  }

  const stop = () => rec.current?.stop()

  const toggleRead = () => {
    if (readAloud) synth?.cancel()
    setReadAloud((v) => !v)
  }

  const cut = answer ? (answer.indexOf(' ', progress) === -1 ? answer.length : answer.indexOf(' ', progress)) : 0
  const listening = phase === 'listening'
  const hint = {
    idle: t.voiceTap,
    listening: t.voiceStop,
    thinking: t.voiceThinking,
    speaking: t.voiceTap,
    done: t.voiceTap,
    unsupported: '',
  }[phase]

  return (
    <section className="dchat-voice" aria-label={t.voiceTitle}>
      <div className="dchat-voice__bg" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <header className="dchat-voice__top">
        <IconButton icon="back" label={t.back} onClick={onBack} className="dchat-round dchat-glass" />
        <h2>{t.voiceTitle}</h2>
        {synth ? (
          <IconButton
            icon={readAloud ? 'volume' : 'mute'}
            label={t.readAloud}
            aria-pressed={readAloud}
            onClick={toggleRead}
            className="dchat-round dchat-glass"
          />
        ) : (
          <span className="dchat-voice__spacer" />
        )}
      </header>

      <div className="dchat-voice__langs" role="group" aria-label={t.language}>
        {[
          ['sw', 'Kiswahili'],
          ['en', 'English'],
        ].map(([code, label]) => (
          <button
            key={code}
            type="button"
            lang={code}
            aria-pressed={lang === code}
            disabled={listening || phase === 'thinking'}
            onClick={() => chat.setLang(code)}
          >
            {label}
          </button>
        ))}
      </div>

      <div className="dchat-voice__stage">
        {answer && said && <p className="dchat-voice__q">“{said}”</p>}
        <p className="dchat-voice__text" aria-hidden="true">
          {phase === 'unsupported' ? (
            <span className="is-said is-small">{t.voiceUnsupported}</span>
          ) : answer ? (
            <>
              <span className="is-said">{answer.slice(0, cut)}</span>
              <span className="is-pending">{answer.slice(cut)}</span>
            </>
          ) : said || hearing ? (
            <>
              <span className="is-said">{said}</span> <span className="is-pending">{hearing}</span>
              {phase === 'thinking' && <span className="dchat-voice__dots"> …</span>}
            </>
          ) : (
            <span className="is-pending">{listening ? t.voiceListening : t.voiceIdle}</span>
          )}
        </p>
        <p className="dchat-sr" aria-live="polite">
          {phase === 'unsupported'
            ? t.voiceUnsupported
            : phase === 'listening'
              ? t.voiceListening
              : phase === 'thinking'
                ? t.voiceThinking
                : phase === 'done' || phase === 'speaking'
                  ? answer
                  : ''}
        </p>
        {notice && (
          <p className="dchat-voice__notice" role="status">
            <ChatIcon name="info" size={15} />
            <span>{notice}</span>
          </p>
        )}
      </div>

      <div className="dchat-voice__controls">
        <IconButton icon="keyboard" label={t.keyboard} onClick={onKeyboard} className="dchat-round dchat-glass dchat-voice__side" size={22} />
        <button
          type="button"
          className={`dchat-mic ${listening ? 'is-on' : ''}`}
          onClick={listening ? stop : listen}
          disabled={phase === 'unsupported' || phase === 'thinking'}
          aria-label={listening ? t.stop : t.voice}
          aria-pressed={listening}
        >
          <ChatIcon name={listening ? 'stop' : phase === 'unsupported' ? 'micOff' : 'mic'} size={30} />
        </button>
        <IconButton icon="close" label={t.closeVoice} onClick={onBack} className="dchat-round dchat-glass dchat-voice__side" size={24} />
      </div>
      <p className="dchat-voice__hint">{hint}</p>
    </section>
  )
}
