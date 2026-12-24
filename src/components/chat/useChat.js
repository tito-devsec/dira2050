import { useCallback, useEffect, useRef, useState } from 'react'
import { reducedMotion } from '../../lib/motion'
import { askDira } from './api'
import { COPY, SUGGESTIONS, starterQuestions } from './copy'

const STORE = 'dira2050-chat'
const RECENT = 'dira2050-chat-recent'

const read = (storage, key, fallback) => {
  try {
    return JSON.parse(storage.getItem(key)) ?? fallback
  } catch {
    return fallback
  }
}
const write = (storage, key, value) => {
  try {
    storage.setItem(key, JSON.stringify(value))
  } catch {
    /* private browsing or full storage: the chat still works, it just isn't remembered */
  }
}
const newSession = () =>
  globalThis.crypto?.randomUUID?.() ?? `s${Date.now().toString(36)}${Math.random().toString(36).slice(2, 12)}`
let seq = 0
const nextId = () => `m${Date.now().toString(36)}${(seq++).toString(36)}`
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

/** The opening message: both languages until the visitor's language is known. */
export function greetingMessages(lang) {
  if (lang) {
    return [{ id: `g-${lang}`, role: 'bot', kind: 'greeting', lang, text: COPY[lang].greeting, suggestions: starterQuestions(lang) }]
  }
  return [
    { id: 'g-sw', role: 'bot', kind: 'greeting', lang: 'sw', text: COPY.sw.greeting },
    { id: 'g-en', role: 'bot', kind: 'greeting', lang: 'en', text: COPY.en.greeting, suggestions: starterQuestions(null) },
  ]
}

/** How long the bot "types" a message: a little longer for longer messages. */
const typingTime = (text) => Math.min(2400, Math.max(650, 380 + text.length * 15))

export default function useChat() {
  const saved = useRef(null)
  if (saved.current === null) saved.current = read(sessionStorage, STORE, {})
  const initial = saved.current

  const [lang, setLangState] = useState(initial.lang === 'en' || initial.lang === 'sw' ? initial.lang : null)
  const [messages, setMessages] = useState(Array.isArray(initial.messages) ? initial.messages : [])
  const [typing, setTyping] = useState(false)
  const [busy, setBusy] = useState(false)
  const [offline, setOffline] = useState(false)
  const [recent, setRecent] = useState(() =>
    read(localStorage, RECENT, [])
      .filter((q) => typeof q === 'string')
      .slice(0, 6),
  )
  const session = useRef(typeof initial.session === 'string' ? initial.session : newSession())
  const langRef = useRef(lang)
  const busyRef = useRef(false)
  const run = useRef(0) // bumps when a new chat starts, so a late reply to the old one is dropped
  const controller = useRef(null)

  useEffect(() => {
    write(sessionStorage, STORE, { session: session.current, lang, messages: messages.slice(-40) })
  }, [messages, lang])
  useEffect(() => write(localStorage, RECENT, recent), [recent])

  const setLang = useCallback((next) => {
    langRef.current = next
    setLangState(next)
  }, [])

  const send = useCallback(async (raw) => {
    const text = String(raw ?? '').trim().slice(0, 600)
    if (!text || busyRef.current) return null
    const id = run.current
    busyRef.current = true
    setBusy(true)
    setTyping(true)
    setRecent((list) => [text, ...list.filter((q) => q.toLowerCase() !== text.toLowerCase())].slice(0, 6))
    setMessages((list) => [...(list.length ? list : greetingMessages(langRef.current)), { id: nextId(), role: 'user', text }])

    const started = performance.now()
    controller.current = new AbortController()
    let reply
    try {
      reply = await askDira({ message: text, session: session.current, lang: langRef.current, signal: controller.current.signal })
    } catch {
      return null // a new chat was started while waiting
    }
    if (id !== run.current) return null
    setOffline(reply.offline)
    setLang(reply.lang)

    const fast = reducedMotion()
    const parts = reply.messages.length ? reply.messages : [COPY[reply.lang].error]
    for (let i = 0; i < parts.length; i += 1) {
      const waited = i === 0 ? performance.now() - started : 0
      setTyping(true)
      await sleep(fast ? 0 : Math.max(300, typingTime(parts[i]) - waited))
      if (id !== run.current) return null
      const last = i === parts.length - 1
      setTyping(false)
      setMessages((list) => [
        ...list,
        {
          id: nextId(),
          role: 'bot',
          kind: reply.kind,
          lang: reply.lang,
          text: parts[i],
          sources: last ? reply.sources : [],
          suggestions: last ? reply.suggestions : [],
        },
      ])
      if (!last) {
        await sleep(fast ? 0 : 420)
        if (id !== run.current) return null
      }
    }
    busyRef.current = false
    setBusy(false)
    return reply
  }, [setLang])

  const reset = useCallback(() => {
    run.current += 1
    controller.current?.abort()
    busyRef.current = false
    setBusy(false)
    setTyping(false)
    session.current = newSession()
    setMessages([])
  }, [])

  const showTopics = useCallback(() => {
    if (busyRef.current) return
    const l = langRef.current || 'sw'
    setMessages((list) => {
      const base = list.length ? list : greetingMessages(langRef.current)
      const last = base[base.length - 1]
      if (last?.kind === 'topics' && last.lang === l) return base
      return [...base, { id: nextId(), role: 'bot', kind: 'topics', lang: l, text: COPY[l].topics, suggestions: SUGGESTIONS[l] }]
    })
  }, [])

  const clearRecent = useCallback(() => setRecent([]), [])

  return {
    lang,
    setLang,
    messages,
    thread: messages.length ? messages : greetingMessages(lang),
    started: messages.some((m) => m.role === 'user'),
    typing,
    busy,
    offline,
    recent,
    send,
    reset,
    showTopics,
    clearRecent,
  }
}
