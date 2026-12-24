/*
 * All copy for the Sauti 2050 landing page (Kiswahili).
 * Project facts come from "Sauti 2050 kwenye WhatsApp — Mpango Kazi wa Wiki 3".
 * Dira 2050 facts live in ./dira.js with their official sources.
 * Markup: *words* = italic serif accent, \n = forced line break.
 */
import { img, thumb } from './images'
import { links, stats, pillars, opportunities, ai, heroChat } from './dira'

export { stats, pillars, opportunities, ai }

export const site = {
  name: 'Sauti 2050',
  handle: '@sauti2050',
  // TODO before launch: replace with the approved WhatsApp Business number / wa.me link.
  whatsappUrl: 'https://wa.me/255000000000?text=Habari',
  visionDocUrl: links.visionDoc,
}

/* ---------------------------------------------------------------- nav */

/* Mega dropdowns: a header link ("… zote →") over four image cards, as on the inspo site. */
export const nav = {
  dropdowns: [
    {
      id: 'dira',
      label: 'Dira 2050',
      all: { label: 'Dira 2050 kwa ufupi', href: '#dira' },
      cards: [
        {
          image: thumb(img.darCity, 760),
          title: 'Malengo makuu ya 2050',
          desc: 'Uchumi, ajira na ustawi ambao Tanzania inaulenga ifikapo 2050.',
          href: '#dira',
        },
        {
          image: thumb(img.youthBench, 760),
          title: 'Nguzo na misingi',
          desc: 'Mambo ya msingi ya kujua kuhusu Dira, kwa lugha rahisi.',
          href: '#nguzo',
        },
        {
          image: thumb(img.dhow, 760),
          title: 'Sekta za kimkakati',
          desc: 'Kilimo, uchumi wa buluu, TEHAMA, nishati, utalii na sanaa.',
          href: '#fursa',
        },
        {
          image: thumb(img.kilimanjaro, 760),
          title: 'Soma Dira 2050',
          desc: 'Nyaraka rasmi za Serikali — toleo kamili la Dira.',
          href: links.visionDoc,
          external: true,
        },
      ],
    },
    {
      id: 'fursa',
      label: 'Fursa',
      all: { label: 'Fursa zote kwa vijana', href: '#fursa' },
      cards: [
        {
          image: thumb(img.proPhone, 760),
          title: 'Ajira',
          desc: 'Sekta zinazokua na mahali pa kutafuta nafasi za kazi.',
          href: '#fursa',
        },
        {
          image: thumb(img.laptopMan, 760),
          title: 'Mafunzo',
          desc: 'Ufundi stadi, uanagenzi na mafunzo kazini.',
          href: '#programu',
        },
        {
          image: thumb(img.bananas, 760),
          title: 'Mitaji na mikopo',
          desc: 'Mikopo na mifuko ya uwezeshaji wa vijana.',
          href: '#programu',
        },
        {
          image: thumb(img.groupLaptops, 760),
          title: 'Ubunifu na TEHAMA',
          desc: 'Vituo vya ubunifu na uchumi wa kidijitali.',
          href: '#programu',
        },
      ],
    },
    {
      id: 'huduma',
      label: 'Huduma',
      all: { label: 'Huduma zote za Sauti 2050', href: '#huduma' },
      cards: [
        {
          image: thumb(img.gradPhone, 760),
          title: 'Dira AI',
          desc: 'Maswali na majibu kwa Kiswahili rahisi, yenye chanzo rasmi.',
          href: '#dira-ai',
        },
        {
          image: thumb(img.solarRural, 760),
          title: 'Dira Tracker',
          desc: 'Michoro ya maendeleo ya sekta za kimkakati.',
          href: '#fursa',
        },
        {
          image: thumb(img.youthPark, 760),
          title: 'Sauti Yangu',
          desc: 'Kura ya wiki na matokeo ya jumla ya mkoa wako.',
          href: '#toa-sauti',
        },
        {
          image: thumb(img.womanLaptop, 760),
          title: 'Jinsi inavyofanya kazi',
          desc: 'Kutoka “Habari” hadi jibu lenye chanzo, ndani ya sekunde.',
          href: '#jinsi',
        },
      ],
    },
  ],
  links: [
    { label: 'Kuhusu', href: '#kuhusu' },
    { label: 'Toa Sauti', href: '#toa-sauti' },
    { label: 'Dira AI', href: '#dira-ai' },
  ],
  cta: { label: 'Wasiliana', href: '#wasiliana' },
}

export const banner = {
  href: '#jinsi',
  items: [
    'Inakuja hivi karibuni → Sauti 2050 kwenye WhatsApp',
    'Majaribio: vyuo vikuu 5 — Dar es Salaam, Dodoma na Mwanza',
    'Uliza Dira AI kwa Kiswahili rahisi',
    'Kura ya wiki: toa sauti yako kuhusu Dira 2050',
  ],
}

/* ---------------------------------------------------------------- home */

export const hero = {
  eyebrow: 'Jukwaa la vijana la Dira 2050',
  title: 'Sauti ya vijana, *Dira ya Taifa*',
  lead: 'Uliza, fuatilia na toa maoni kuhusu Dira ya Maendeleo ya Taifa 2050 — moja kwa moja kwenye WhatsApp, kwa Kiswahili rahisi na majibu yenye chanzo rasmi.',
  cta: 'Anza kwenye WhatsApp',
  cta2: 'Jinsi inavyofanya kazi',
  badge: { top: 'Tafuta kwenye WhatsApp', handle: '@sauti2050' },
  cards: [
    { type: 'photo', src: thumb(img.darCity, 760), label: 'Dar es Salaam', alt: 'Mandhari ya jiji la Dar es Salaam' },
    { type: 'chat', ...heroChat },
    { type: 'photo', src: thumb(img.womanLaptop, 760), label: 'TEHAMA', alt: 'Msichana akifanya kazi kwenye kompyuta' },
    { type: 'tracker', sector: 'Nishati', note: 'Mfano wa mchoro wa Dira Tracker' },
    { type: 'photo', src: thumb(img.dhow, 760), label: 'Uchumi wa buluu', alt: 'Ngalawa baharini' },
    {
      type: 'menu',
      text: 'Karibu Sauti 2050! Chagua huduma:',
      buttons: ['Dira AI', 'Dira Tracker', 'Sauti Yangu'],
    },
    { type: 'photo', src: thumb(img.gradPhone, 760), label: 'Vijana', alt: 'Mhitimu akiongea na simu' },
    {
      type: 'poll',
      question: 'Sekta ipi itaongeza ajira zaidi kwa vijana?',
      options: [
        { label: 'Kilimo-biashara', value: 38 },
        { label: 'TEHAMA', value: 34 },
        { label: 'Uchumi wa buluu', value: 28 },
      ],
    },
  ],
}

export const sources = {
  heading: 'Majibu ya Sauti 2050 yanatokana na nyaraka rasmi',
  items: [
    { icon: 'book', name: 'Dira 2050', sub: 'Toleo la Kiswahili' },
    { icon: 'book', name: 'Vision 2050', sub: 'English edition' },
    { icon: 'doc', name: 'FYDP IV', sub: 'Mpango wa Maendeleo wa Miaka 5' },
    { icon: 'target', name: 'Tume ya Mipango', sub: 'Planning Commission' },
  ],
}

/* ---------------------------------------------------------------- about */

export const about = {
  eyebrow: 'Kuhusu Sauti 2050',
  title: 'Jukwaa lililojengwa kwa *vijana*, ndani ya WhatsApp',
  intro:
    'Sauti 2050 ni huduma ya WhatsApp inayowasaidia vijana wa Tanzania kuelewa Dira ya Maendeleo ya Taifa 2050, kuona fursa zilizomo na kutoa maoni yao. Huhitaji kupakua programu mpya wala kuhifadhi namba — tafuta tu sauti2050 na uanze mazungumzo.',
  facts: [
    { icon: 'globe', label: 'Kiswahili rahisi' },
    { icon: 'doc', label: 'Majibu yenye chanzo' },
    { icon: 'shield', label: 'Ridhaa na faragha kwanza' },
    { icon: 'check', label: 'Bila kupakua programu' },
  ],
  cards: [
    {
      image: img.gradPhone,
      alt: 'Mhitimu wa chuo akiongea na simu',
      tag: 'Dira AI',
      icon: 'chat',
      title: '*Elewa* Dira 2050 kwa lugha yako',
      text: 'Uliza swali lolote kuhusu Dira 2050 — kuanzia ajira hadi kilimo. Dira AI inatafuta vifungu husika kwenye nyaraka rasmi na kukujibu kwa ufupi, kwa Kiswahili rahisi, ikitaja chanzo.',
      cta: 'Jaribu Dira AI',
      href: '#dira-ai',
    },
    {
      image: img.youthPark,
      alt: 'Kundi la marafiki vijana nje',
      tag: 'Sauti Yangu',
      icon: 'vote',
      title: '*Shiriki* kujenga Tanzania ya 2050',
      text: 'Kila wiki unapokea swali moja la kura. Gusa jibu lako, upate shukrani na matokeo ya jumla ya mkoa wako — sauti za vijana zinakusanywa na kuonekana.',
      cta: 'Toa sauti yako',
      href: '#toa-sauti',
    },
  ],
}

/* ---------------------------------------------------------------- services (cursor trail) */

export const trail = {
  eyebrow: 'Huduma za Sauti 2050',
  title: 'Huduma *tatu*, mazungumzo *moja*',
  lead: 'Kila kitu kinatokea ndani ya chat moja ya WhatsApp: uliza maswali kuhusu Dira 2050, fuatilia maendeleo ya sekta, na piga kura ya wiki — bila kubadilisha programu.',
  cta: 'Fungua WhatsApp',
  services: [
    { name: 'Dira AI', text: 'Maswali na majibu', icon: 'chat', tone: 'blue', href: '#dira-ai' },
    { name: 'Dira Tracker', text: 'Maendeleo ya sekta', icon: 'chart', tone: 'green', href: '#fursa' },
    { name: 'Sauti Yangu', text: 'Kura ya wiki', icon: 'vote', tone: 'yellow', href: '#toa-sauti' },
  ],
  images: [
    { src: thumb(img.grainHands, 560), label: 'Kilimo' },
    { src: thumb(img.laptopMan, 560), label: 'TEHAMA' },
    { src: thumb(img.fishBeach, 560), label: 'Uchumi wa buluu' },
    { src: thumb(img.footballer, 560), label: 'Michezo' },
    { src: thumb(img.solarRural, 560), label: 'Nishati' },
    { src: thumb(img.drummer, 560), label: 'Sanaa' },
    { src: thumb(img.kilimanjaro, 560), label: 'Utalii' },
    { src: thumb(img.groupLaptops, 560), label: 'Dira AI' },
    { src: thumb(img.darWaterfront, 560), label: 'Dar es Salaam' },
    { src: thumb(img.youthBench, 560), label: 'Sauti Yangu' },
  ],
}

/* ---------------------------------------------------------------- how it works (bento) */

export const how = {
  eyebrow: 'Jinsi inavyofanya kazi',
  title: 'Kutoka *“Habari”* hadi jibu lenye chanzo',
  lead: 'Kila swali linafuata njia ileile salama: ujumbe wako unapita kwa Meta, unafika kwenye seva ya Sauti, majibu yanatafutwa kwenye nyaraka rasmi za Dira 2050, na unajibiwa ndani ya sekunde chache.',
  cta: 'Anza mazungumzo',
  steps: [
    {
      num: 'Hatua 01',
      title: 'Tafuta *sauti2050*',
      text: 'Fungua WhatsApp na utafute jina la mtumiaji sauti2050 — au bofya kiungo cha wa.me au msimbo wa QR kwenye video ya TikTok, bango au tangazo la redio. Tuma ujumbe wowote, kwa mfano “Habari”.',
    },
    {
      num: 'Hatua 02',
      title: 'Karibu na *ridhaa*',
      text: 'Mtumiaji mpya anapokea ujumbe wa kukaribisha na tangazo fupi la faragha, kisha anachagua mkoa na kundi la umri kwa kugusa vitufe.',
    },
    {
      num: 'Hatua 03',
      title: 'Chagua *huduma*',
      text: 'Menyu ina vitufe vitatu: Dira AI, Dira Tracker na Sauti Yangu. Swali lisilohusu Dira 2050 linakataliwa kwa adabu na menyu inarudi.',
    },
    {
      num: 'Hatua 04',
      title: 'Jibu lenye *chanzo*, kwa sekunde',
      text: 'Seva ya Sauti inathibitisha ujumbe, inatafuta vifungu husika kwenye maktaba ya Dira 2050, na modeli ya OpenAI inaandika jibu fupi linalotaja chanzo.',
    },
  ],
  flow: [
    { name: 'Wewe', text: 'Unauliza kwenye WhatsApp', icon: 'chat' },
    { name: 'Meta', text: 'Inapeleka ujumbe kwa usalama', icon: 'shield' },
    { name: 'Seva ya Sauti', text: 'Inapokea na kupanga kazi', icon: 'chip' },
    { name: 'Maktaba ya Dira', text: 'Vifungu vya nyaraka rasmi', icon: 'book' },
    { name: 'OpenAI', text: 'Inaandika jibu fupi', icon: 'sparkle' },
  ],
}

/* ---------------------------------------------------------------- toa sauti yako (polls) */

export const voice = {
  eyebrow: 'Toa sauti yako',
  title: 'Maoni yako *yanahesabika*',
  lead: 'Sauti Yangu inakuletea swali moja la kura kila wiki kuhusu Dira 2050. Unagusa jibu, unapokea shukrani na kuona matokeo ya jumla ya mkoa wako — na timu ya Sauti inafuatilia matokeo kwa kila mkoa.',
  features: [
    { icon: 'vote', title: 'Kura moja kwa kila mtu', text: 'Kila swali la wiki linapokea jibu moja tu kutoka kwa kila mtumiaji.' },
    { icon: 'pin', title: 'Matokeo kwa mkoa', text: 'Ona jinsi vijana wa mkoa wako wanavyofikiri.' },
    { icon: 'bell', title: 'Vikumbusho kwa waliokubali tu', text: 'Andika STOP wakati wowote kusimamisha vikumbusho.' },
  ],
  poll: {
    label: 'Sauti Yangu',
    week: 'Kura ya wiki · mfano',
    question: 'Ni sekta ipi ya Dira 2050 unaamini itatengeneza ajira nyingi zaidi kwa vijana?',
    options: ['Kilimo-biashara', 'TEHAMA na uchumi wa kidijitali', 'Uchumi wa buluu', 'Michezo na sanaa'],
    regions: [
      { name: 'Dar es Salaam', results: [22, 41, 18, 19] },
      { name: 'Dodoma', results: [38, 27, 9, 26] },
      { name: 'Mwanza', results: [31, 24, 29, 16] },
    ],
    hint: 'Gusa jibu moja kuona matokeo ya mfano ya mkoa uliouchagua.',
    thanks: 'Asante kwa sauti yako!',
    thanksNote: 'Haya ni matokeo ya mfano ya {region}.',
    cta: 'Piga kura halisi kwenye WhatsApp',
    reset: 'Chagua tena',
    disclaimer: 'Hii ni kura ya mfano inayoonyesha jinsi huduma inavyofanya kazi — asilimia si takwimu halisi. Kura halisi zinapigwa kwenye WhatsApp.',
  },
}

/* ---------------------------------------------------------------- faq */

export const faq = {
  eyebrow: 'Maswali',
  title: 'Unachohitaji kujua kuhusu *Sauti 2050*',
  items: [
    {
      q: 'Sauti 2050 ni nini?',
      a: 'Ni huduma ya WhatsApp inayowasaidia vijana kuelewa Dira ya Maendeleo ya Taifa 2050, kufuatilia maendeleo ya sekta kupitia Dira Tracker, na kutoa maoni kupitia kura za kila wiki (Sauti Yangu).',
    },
    {
      q: 'Nitaipataje Sauti 2050 kwenye WhatsApp?',
      a: 'Tafuta jina la mtumiaji sauti2050 ndani ya WhatsApp, au bofya kiungo cha wa.me au msimbo wa QR utakaouona kwenye video za TikTok, mabango na matangazo ya redio. Tuma “Habari” na menyu itakufikia ndani ya sekunde chache.',
    },
    {
      q: 'Je, ni lazima nihifadhi namba ya simu?',
      a: 'Hapana. Unaweza kuanza mazungumzo moja kwa moja kwa kutafuta jina la mtumiaji, bila kuhifadhi namba yoyote kwenye simu yako.',
    },
    {
      q: 'Dira AI inapata wapi majibu yake?',
      a: 'Kutoka kwenye nyaraka rasmi za Dira 2050 (Kiswahili na Kiingereza) na Mpango wa Nne wa Maendeleo wa Miaka Mitano (FYDP IV), zilizoidhinishwa na kiongozi wa maudhui. Mfumo unatafuta vifungu husika, kisha modeli ya OpenAI inaandika jibu fupi linalotaja chanzo.',
    },
    {
      q: 'Je, Dira AI ni ChatGPT?',
      a: 'Hapana. Tangu 15 Januari 2026 Meta hairuhusu chatbot za AI za matumizi ya jumla kwenye WhatsApp ya biashara. Dira AI inatumia OpenAI API — modeli za kampuni inayotengeneza ChatGPT — ndani ya huduma mahususi ya Dira 2050 pekee.',
    },
    {
      q: 'Nikiuliza swali nje ya Dira 2050 itakuwaje?',
      a: 'Sauti itakataa kwa adabu na kukurudishia menyu. Huduma imejikita kwenye Dira 2050 na fursa za vijana pekee, ili majibu yabaki sahihi na yenye chanzo.',
    },
    {
      q: 'Taarifa zangu zinalindwaje?',
      a: 'Kabla ya kuanza unapokea tangazo fupi la faragha na kuombwa ridhaa. Vikumbusho vya kura vinatumwa kwa waliokubali tu kupitia kiolezo kilichoidhinishwa na Meta, na ukiandika STOP vinasimama. Sauti inafuata taratibu za usajili wa Tume ya Ulinzi wa Taarifa Binafsi (PDPC).',
    },
    {
      q: 'Taasisi yangu inawezaje kushirikiana nanyi?',
      a: 'Baada ya uzinduzi, majaribio (pilot) yataanzia vyuo vikuu 5 katika Dar es Salaam, Dodoma na Mwanza. Vyuo, mashirika ya vijana, vyombo vya habari na wadau wa maendeleo wanakaribishwa — jaza fomu ya ushirikiano hapa chini.',
    },
  ],
}

/* ---------------------------------------------------------------- contact */

export const contact = {
  eyebrow: 'Wasiliana nasi',
  title: 'Kesho ya Tanzania inahitaji *sauti yako*',
  lead: 'Anza mazungumzo na Sauti 2050 kwenye WhatsApp, au wasiliana nasi kwa ushirikiano. Tunashirikiana na vyuo, mashirika ya vijana na wadau wa maendeleo kufikisha Dira 2050 kwa kila kijana.',
  cta: 'Anza kwenye WhatsApp',
  cta2: 'Soma Dira 2050',
  image: img.groupCouchLaptop,
  partners: [
    { icon: 'cap', title: 'Vyuo na taasisi', text: 'Kuwa sehemu ya majaribio ya vyuo vikuu.' },
    { icon: 'users', title: 'Mashirika ya vijana', text: 'Fikisha Sauti kwa wanachama wako.' },
    { icon: 'globe', title: 'Wadau wa maendeleo', text: 'Saidia maudhui, utafiti na usambazaji.' },
  ],
  form: {
    title: 'Tushirikiane',
    sub: 'Tuachie ujumbe na timu ya Sauti 2050 itawasiliana nawe.',
    name: 'Jina kamili',
    email: 'Barua pepe',
    org: 'Taasisi / shirika',
    type: 'Aina ya ushirikiano',
    typePlaceholder: 'Chagua…',
    types: ['Chuo au taasisi ya elimu', 'Shirika la vijana', 'Mdau wa maendeleo', 'Vyombo vya habari', 'Mengineyo'],
    message: 'Ujumbe',
    submit: 'Tuma ujumbe',
    privacy: 'Kwa kutuma, unakubali taarifa zako zitumike kujibu ujumbe huu tu.',
    doneTitle: 'Asante! Ujumbe wako umepokelewa.',
    doneText: 'Timu ya Sauti 2050 itawasiliana nawe hivi karibuni.',
    again: 'Tuma ujumbe mwingine',
  },
}

/* ---------------------------------------------------------------- footer */

export const footer = {
  tagline: 'Sauti ya vijana kuhusu Dira ya Maendeleo ya Taifa 2050 — kwenye WhatsApp, kwa Kiswahili rahisi.',
  columns: [
    {
      title: 'Sauti 2050',
      links: [
        { label: 'Mwanzo', href: '#top' },
        { label: 'Kuhusu', href: '#kuhusu' },
        { label: 'Jinsi inavyofanya kazi', href: '#jinsi' },
        { label: 'Maswali', href: '#maswali' },
        { label: 'Wasiliana', href: '#wasiliana' },
      ],
    },
    {
      title: 'Huduma',
      links: [
        { label: 'Dira AI', href: '#dira-ai' },
        { label: 'Dira Tracker', href: '#fursa' },
        { label: 'Sauti Yangu', href: '#toa-sauti' },
      ],
    },
    {
      title: 'Dira 2050',
      links: [
        { label: 'Malengo makuu', href: '#dira' },
        { label: 'Nguzo na misingi', href: '#nguzo' },
        { label: 'Sekta za kimkakati', href: '#fursa' },
        { label: 'Soma Dira 2050', href: links.visionDoc },
      ],
    },
    {
      title: 'Fursa',
      links: [
        { label: 'Fursa kwa sekta', href: '#fursa' },
        { label: 'Programu za vijana', href: '#programu' },
        ...links.footerPrograms,
      ],
    },
  ],
  info: [
    { icon: 'whatsapp', title: 'WhatsApp', text: '@sauti2050 · inakuja hivi karibuni' },
    { icon: 'pin', title: 'Majaribio', text: 'Vyuo vikuu 5 · Dar es Salaam, Dodoma na Mwanza' },
    { icon: 'shield', title: 'Faragha', text: 'Ridhaa kwanza · andika STOP kusimamisha vikumbusho' },
  ],
  legal: '© {year} Sauti 2050. Maudhui ya Dira 2050 yanatokana na nyaraka rasmi za Serikali ya Jamhuri ya Muungano wa Tanzania.',
  credit: { label: 'Uicons by Flaticon', href: 'https://www.flaticon.com/uicons' },
  legalLinks: [
    { label: 'Sera ya faragha', href: '#' },
    { label: 'Masharti ya matumizi', href: '#' },
    { label: 'Ridhaa', href: '#' },
  ],
  social: [
    { name: 'TikTok', icon: 'tiktok', href: '#' },
    { name: 'Instagram', icon: 'instagram', href: '#' },
    { name: 'X', icon: 'x', href: '#' },
    { name: 'YouTube', icon: 'youtube', href: '#' },
  ],
}
