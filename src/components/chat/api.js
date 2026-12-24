/* Talks to the Sauti 2050 backend (POST /api/chat). In development Vite proxies /api to the
   local backend; a deployed site sets VITE_DIRA_API_URL. When the server can't be reached the
   chatbot answers from offline.js and tries the server again after a minute. */

import { offlineReply } from './offline'

const BASE = (import.meta.env.VITE_DIRA_API_URL || '').replace(/\/+$/, '')
const TIMEOUT_MS = 20000
const RETRY_MS = 60000
let offlineUntil = 0

const safeUrl = (url) => {
  try {
    const u = new URL(url)
    return u.protocol === 'https:' || u.protocol === 'http:' ? u.href : null
  } catch {
    return null
  }
}

const strings = (list, max) =>
  Array.isArray(list) ? list.filter((s) => typeof s === 'string' && s.trim()).slice(0, max) : []

function normalise(data) {
  return {
    lang: data?.lang === 'en' ? 'en' : 'sw',
    kind: typeof data?.kind === 'string' ? data.kind : 'answer',
    messages: strings(data?.messages, 4),
    sources: Array.isArray(data?.sources)
      ? data.sources
          .filter((s) => s && typeof s.label === 'string')
          .slice(0, 4)
          .map((s) => ({ label: s.label, url: s.url ? safeUrl(s.url) : null }))
      : [],
    suggestions: strings(data?.suggestions, 3),
    offline: false,
  }
}

export async function askDira({ message, session, lang, signal }) {
  if (Date.now() < offlineUntil) return offlineReply(message, lang)
  const ctrl = new AbortController()
  const timer = setTimeout(() => ctrl.abort(), TIMEOUT_MS)
  const onAbort = () => ctrl.abort()
  signal?.addEventListener('abort', onAbort, { once: true })
  try {
    const res = await fetch(`${BASE}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session, lang: lang || null }),
      signal: ctrl.signal,
    })
    if (res.ok || res.status === 429) {
      const reply = normalise(await res.json())
      if (reply.messages.length) return reply
    }
    throw new Error(`chat request failed (${res.status})`)
  } catch (err) {
    if (signal?.aborted) throw err
    offlineUntil = Date.now() + RETRY_MS
    return offlineReply(message, lang)
  } finally {
    clearTimeout(timer)
    signal?.removeEventListener('abort', onAbort)
  }
}
