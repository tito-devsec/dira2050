/* Kiswahili or English? A small mirror of the backend's detect_language, used when the
   chatbot answers offline. Online, the server decides and sends the language back. */

const SW = new Set(
  (
    'ni na ya wa za la kwa katika kuhusu nini gani vipi lini wapi nani je ndio ndiyo hapana sana tu pia au lakini ' +
    'kwamba hii hizi huu hayo hiyo yake yao yetu mimi wewe sisi ninyi wao habari mambo sasa poa shikamoo hujambo ' +
    'asante karibu tafadhali kwaheri naomba nataka ningependa naweza nawezaje vijana kijana ajira kazi malengo lengo ' +
    'nguzo sekta uchumi elimu afya kilimo taifa maendeleo serikali fursa mikopo zipi yapi ipi lipi upi kipi ngapi'
  ).split(' '),
)
const EN = new Set(
  (
    'the is are was what which who how when where why does do did can could would should will about of to in on for ' +
    'and or with this that these those my me you your we our they their it its please tell explain give want know ' +
    'main goals goal pillars pillar jobs job young people youth sector sectors priority priorities economy plan ' +
    'vision hello hi hey thanks thank yes'
  ).split(' '),
)
const SW_VERB = /^(?:ni|u|a|tu|m|wa|i|li|ki|vi|zi|ya|ku)(?:na|li|ta|me|nge|ka|sha)[a-z]{2,}[aeiou]$/
const EN_SUFFIX = /[a-z]{3,}(?:ing|tion|sion|ment|ness|ed|ly)$/

export function detectLanguage(text, fallback = 'sw') {
  const words = String(text)
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[^a-z0-9\s']/g, ' ')
    .split(/\s+/)
    .filter(Boolean)
  let sw = 0
  let en = 0
  for (const w of words) {
    if (SW.has(w)) sw += 2
    else if (EN.has(w)) en += 2
    else if (w.length >= 6 && SW_VERB.test(w)) sw += 2
    else if (EN_SUFFIX.test(w)) en += 1
  }
  const long = words.filter((w) => w.length >= 3 && /^[a-z]+$/.test(w))
  if (long.length >= 2) {
    const vowelEnds = long.filter((w) => /[aeiou]$/.test(w)).length / long.length
    sw += 1.5 * vowelEnds
    en += 1.5 * (1 - vowelEnds)
  }
  if (Math.abs(sw - en) < 0.5) return fallback
  return sw > en ? 'sw' : 'en'
}
