/* Answers for when the Sauti 2050 server can't be reached (for example a static copy of the site).
   They are short summaries of the same seed documents the server answers from. */

import { COPY, SUGGESTIONS } from './copy'
import { detectLanguage } from './language'

const DIRA = 'https://www.planning.go.tz/publications/vision-2050'
const IKULU = 'https://www.ikulu.go.tz'

const FAQ = [
  {
    match: /\b(malengo|lengo|shabaha|goals?|targets?|aims?)\b/g,
    url: DIRA,
    sw: [
      'Dira 2050 ina malengo makuu manne: uchumi wa kipato cha kati ngazi ya juu ulio jumuishi na shindani; maisha bora na ustawi kwa wote; kuhifadhi na kutumia rasilimali za asili kwa ufanisi; na jamii yenye umahiri wa kidijitali.',
      'Dira 2050, uk. 8',
    ],
    en: [
      'Dira 2050 has four main goals: an upper-middle-income economy that is inclusive and competitive; a good life and wellbeing for all; protecting natural resources and using them efficiently; and a digitally skilled society.',
      'Dira 2050, p. 8',
    ],
  },
  {
    match: /\b(nguzo|pillars?)\b/g,
    url: DIRA,
    sw: [
      'Dira 2050 ina nguzo kuu tatu: Uchumi Imara, Jumuishi na Shindani; Uwezo wa Watu na Maendeleo ya Jamii; na Uhifadhi wa Mazingira na Ustahimilivu dhidi ya Mabadiliko ya Tabianchi.',
      'Dira 2050, uk. 10',
    ],
    en: [
      'Dira 2050 has three main pillars: a Strong, Inclusive and Competitive Economy; Human Capability and Social Development; and Environmental Conservation and Resilience to Climate Change.',
      'Dira 2050, p. 10',
    ],
  },
  {
    match: /\b(ajira|kazi|jobs?|employment|work)\b/g,
    url: DIRA,
    sw: [
      'Kuelekea 2050, idadi kubwa ya vijana itaongeza mahitaji ya ajira mpya. Kwa kuwa Tanzania ina vijana wengi, Dira inasema kunahitajika mikakati madhubuti ya kuwaendeleza na kutumia vizuri nguvukazi hiyo.',
      'Dira 2050, uk. 6',
    ],
    en: [
      'Towards 2050, the large number of young people will raise the demand for new jobs. Because Tanzania has so many young people, the Vision says strong strategies are needed to develop them and to make good use of this workforce.',
      'Dira 2050, p. 6',
    ],
  },
  {
    match: /\b(sekta|kipaumbele|sectors?|priority|priorities)\b/g,
    url: DIRA,
    sw: [
      'Dira 2050 inazipa kipaumbele sekta zenye uwezo mkubwa wa kuleta mageuzi, kukuza ajira na kuongeza mauzo ya nje. Baadhi yake ni kilimo, utalii, viwanda, ujenzi na mali isiyohamishika, madini, uchumi wa buluu, michezo na ubunifu, huduma za kifedha na sekta ya huduma.',
      'Dira 2050, uk. 11',
    ],
    en: [
      'Dira 2050 gives priority to sectors with a strong potential to transform the economy, create jobs and raise exports. Some of them are agriculture, tourism, manufacturing, construction and real estate, mining, the blue economy, sports and the creative industries, financial services and the services sector.',
      'Dira 2050, p. 11',
    ],
  },
  {
    match: /\b(ilizinduliwa|kuzinduliwa|uzinduzi|zinduliwa|launch|launched)\b/g,
    url: IKULU,
    sw: [
      'Dira ya Taifa ya Maendeleo 2050 ilizinduliwa rasmi na Rais Dkt. Samia Suluhu Hassan tarehe 17 Julai 2025 jijini Dodoma.',
      'Hotuba ya Rais, 17 Jul 2025',
    ],
    en: [
      'President Dr. Samia Suluhu Hassan officially launched the Tanzania Development Vision 2050 (Dira 2050) on 17 July 2025 in Dodoma.',
      "President's speech, 17 Jul 2025",
    ],
  },
  {
    match: /\b(buluu|bahari|uvuvi|blue|ocean|fishing|sea)\b/g,
    url: DIRA,
    sw: [
      'Uchumi wa buluu unahusu matumizi endelevu ya bahari, maziwa na mito: uvuvi, utalii wa pwani na wa maziwa, usafiri wa majini na nishati mbadala kutoka baharini.',
      'Dira 2050, uk. 54',
    ],
    en: [
      'The blue economy is the sustainable use of the ocean, lakes and rivers: fishing, coastal and lake tourism, water transport and renewable energy from the sea.',
      'Dira 2050, p. 54',
    ],
  },
]

const GREETING = /^(habari|mambo|hujambo|salama|shikamoo|niaje|hello|hi|hey|good (?:morning|afternoon|evening))\b/i
const THANKS = /\b(asante|shukrani|thanks|thank you)\b/i

let noted = false

export function offlineReply(message, lang) {
  const l = detectLanguage(message, lang || 'sw')
  const text = String(message).toLowerCase()
  const base = { lang: l, sources: [], offline: true }
  if (GREETING.test(text.trim()) && text.length < 40) {
    return { ...base, kind: 'greeting', messages: [COPY[l].greeting], suggestions: SUGGESTIONS[l].slice(0, 3) }
  }
  if (THANKS.test(text) && text.length < 40) {
    return { ...base, kind: 'smalltalk', messages: [COPY[l].thanks], suggestions: [] }
  }
  let best = -1
  let score = 0
  FAQ.forEach((f, i) => {
    const hits = text.match(f.match)?.length ?? 0
    if (hits > score) {
      best = i
      score = hits
    }
  })
  if (best < 0) {
    return { ...base, kind: 'offline', messages: [COPY[l].offlineMiss], suggestions: SUGGESTIONS[l].slice(0, 3) }
  }
  const [answer, label] = FAQ[best][l]
  const messages = noted ? [answer] : [COPY[l].offlineNote, answer]
  noted = true
  return {
    ...base,
    kind: 'answer',
    messages,
    sources: [{ label, url: FAQ[best].url }],
    suggestions: SUGGESTIONS[l].filter((_, i) => i !== best).slice(0, 3),
  }
}
