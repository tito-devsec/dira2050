/*
 * Dira 2050 content — every fact below is taken from official sources:
 *   [D]  Dira ya Taifa ya Maendeleo 2050 (Kiswahili), Tume ya Taifa ya Mipango, Juni 2025
 *        https://www.planning.go.tz/publications/vision-2050   (page numbers = printed page)
 *   [E]  Tanzania Development Vision 2050 (English edition), National Planning Commission, 2025
 *   [H]  Hotuba ya Rais Dkt. Samia Suluhu Hassan — uzinduzi wa Dira 2050, 17 Julai 2025, Dodoma (ikulu.go.tz)
 * Youth programme links point to the programmes' official government websites.
 */
import { img } from './images'

export const links = {
  visionDoc: 'https://www.planning.go.tz/publications/vision-2050',
  diraPortal: 'https://dira2050.planning.go.tz/',
  footerPrograms: [
    { label: 'Tovuti rasmi ya Dira 2050', href: 'https://dira2050.planning.go.tz/' },
    { label: 'Ajira Portal', href: 'https://portal.ajira.go.tz' },
    { label: 'VETA', href: 'https://www.veta.go.tz' },
  ],
}

/* hero wheel chat card — [D] p. 9 */
export const heroChat = {
  question: 'Dira 2050 inasema nini kuhusu ajira?',
  answer: 'Inalenga angalau asilimia 50 ya Watanzania wawe na ajira zenye staha katika sekta rasmi.',
  source: 'Dira 2050, uk. 9',
}

/* ---------------------------------------------------------------- Dira 2050 at a glance */

export const stats = {
  eyebrow: 'Dira 2050 · Elimu ya sera na dira',
  title: 'Tanzania tunayoitaka *ifikapo 2050*',
  lead: 'Dira ya Taifa ya Maendeleo 2050 ni ramani ya miaka 25 ijayo. Kauli yake: “Taifa Jumuishi Lenye Ustawi, Haki na Linalojitegemea.” Haya ni baadhi ya malengo yake makuu.',
  cta: 'Jifunze nguzo za Dira',
  items: [
    // [D] p. 7–8 · [E] foreword: GDP per capita US$1,277 in 2023
    { value: '$1T', label: 'Pato la taifa linalolengwa: uchumi wa dola za Marekani trilioni moja.' },
    { value: '$7,000', label: 'Wastani wa pato la mtu mmoja kwa mwaka (lilikuwa $1,277 mwaka 2023).' },
    // [D] p. 9
    { value: '50%', label: 'Ya Watanzania wawe na ajira zenye staha katika sekta rasmi.' },
    { value: '70%', label: 'Ya wananchi wawe na ujuzi wa TEHAMA, na zaidi ya nusu ya huduma za Serikali ziwe za kidijitali.' },
  ],
  source: 'Chanzo: Dira ya Taifa ya Maendeleo 2050, Tume ya Taifa ya Mipango (Juni 2025), uk. 7–9.',
  // [E] preface p. viii · [H] · [D] p. 4
  timeline: [
    { date: 'Apr 2023', text: 'Uandaaji unaanza chini ya timu ya wataalamu 22' },
    { date: '9 Des 2023', text: 'Ukusanyaji wa maoni ya wananchi unazinduliwa' },
    { date: '11 Des 2024', text: 'Rasimu ya kwanza inazinduliwa Zanzibar' },
    { date: '22 Jun 2025', text: 'Baraza la Mawaziri linaidhinisha Dira 2050' },
    { date: '17 Jul 2025', text: 'Uzinduzi rasmi jijini Dodoma' },
    { date: 'Jun 2026', text: 'Dira 2025 inakamilika — Dira 2050 inachukua usukani' },
  ],
}

/* ---------------------------------------------------------------- what to know (card strip) */

export const pillars = {
  eyebrow: 'Elimu ya sera na dira',
  title: 'Mambo ya msingi ya *kujua* kuhusu Dira 2050',
  lead: 'Dira 2050 imejengwa juu ya msingi mkuu mmoja, nguzo kuu tatu na vichocheo vitano. Kila kadi inaonyesha chanzo chake rasmi.',
  cards: [
    {
      icon: 'sparkle',
      tone: 'green',
      title: 'Kauli ya Dira',
      sub: 'Taifa tunalolijenga',
      text: '“Taifa Jumuishi Lenye Ustawi, Haki na Linalojitegemea” — nchi ya uchumi wa viwanda, ya kipato cha kati ngazi ya juu ifikapo 2050.',
      label: 'Dira 2050 · uk. 7',
    },
    {
      icon: 'shield',
      tone: 'yellow',
      title: 'Msingi mkuu',
      sub: 'Utawala, amani, usalama na utulivu',
      text: 'Utawala bora na haki, Serikali za Mitaa imara, utumishi wa umma unaowajibika, pamoja na amani, usalama na utulivu.',
      label: 'Dira 2050 · uk. 12',
    },
    {
      icon: 'trend',
      tone: 'black',
      title: 'Nguzo ya kwanza',
      sub: 'Uchumi Imara, Jumuishi na Shindani',
      text: 'Kuifanya Tanzania kinara wa uchumi Afrika Mashariki kupitia uchumi tulivu, mazingira wezeshi ya biashara na sekta binafsi imara.',
      label: 'Dira 2050 · uk. 10',
    },
    {
      icon: 'users',
      tone: 'blue',
      title: 'Nguzo ya pili',
      sub: 'Uwezo wa Watu na Maendeleo ya Jamii',
      text: 'Elimu bora yenye msisitizo wa sayansi, teknolojia, uhandisi na hisabati; afya kwa wote; maji safi na nguvukazi yenye ujuzi.',
      label: 'Dira 2050 · uk. 10',
    },
    {
      icon: 'leaf',
      tone: 'green',
      title: 'Nguzo ya tatu',
      sub: 'Uhifadhi wa Mazingira na Ustahimilivu wa Tabianchi',
      text: 'Kulinda bioanuai, ardhioevu na vyanzo vya maji, kudhibiti uchafuzi na kujenga uhimilivu dhidi ya mabadiliko ya tabianchi.',
      label: 'Dira 2050 · uk. 10',
    },
    {
      icon: 'bolt',
      tone: 'yellow',
      title: 'Vichocheo vitano',
      sub: 'Vinavyoharakisha utekelezaji',
      text: 'Usafirishaji fungamanishi, nishati, sayansi na teknolojia, utafiti na maendeleo, na mageuzi ya kidijitali.',
      label: 'Dira 2050 · uk. 10–11',
    },
    {
      icon: 'book',
      tone: 'black',
      title: 'Misingi mitano',
      sub: 'Maadili yanayoongoza Dira',
      text: 'Demokrasia, haki na uhuru; utu; amani na umoja; utajiri na rasilimali asilia; na utamaduni na maadili ya taifa.',
      label: 'Dira 2050 · uk. 8',
    },
    {
      icon: 'chart',
      tone: 'blue',
      title: 'Utekelezaji',
      sub: 'Kutoka mpango hadi matokeo',
      text: 'Mpango elekezi wa miaka 25 utaongoza mipango ya miaka mitano na ya kila mwaka, chini ya uratibu wa Tume ya Taifa ya Mipango.',
      label: 'Dira 2050 · uk. 56',
    },
    {
      icon: 'chat',
      tone: 'green',
      title: 'Sauti za Watanzania',
      sub: 'Chimbuko la Dira',
      text: 'Maoni yalikusanywa kwa tafiti za kaya, mahojiano kwa simu, mifumo ya mtandaoni, USSD, semina na mikutano ya hadhara.',
      label: 'Vision 2050 · Preface',
    },
    {
      icon: 'users',
      tone: 'yellow',
      title: 'Vijana ni hazina',
      sub: 'Nguvukazi ya taifa',
      text: 'Zaidi ya asilimia 76 ya Watanzania wako chini ya miaka 36. Dira inaitaja idadi kubwa ya vijana kuwa hazina kubwa ya nchi.',
      label: 'Hotuba ya Rais · 17 Jul 2025',
    },
  ],
}

/* ---------------------------------------------------------------- opportunities */

export const opportunities = {
  eyebrow: 'Fursa kwa vijana',
  title: 'Ajira, mafunzo na fursa katika *sekta za Dira 2050*',
  lead: 'Dira 2050 inazipa kipaumbele sekta zenye uwezo mkubwa wa kuzalisha ajira, kuongeza mauzo ya nje na kuongeza thamani. Takwimu kwenye kila kadi zinatoka kwenye Dira yenyewe.',
  cta: 'Fuatilia sekta kwenye WhatsApp',
  sectors: [
    {
      title: 'Kilimo-biashara',
      icon: 'leaf',
      image: img.bananas,
      alt: 'Kijana akiwa ameshika mkungu wa ndizi shambani',
      height: '36rem',
      tags: ['Sekta ya kimageuzi', 'Ajira', 'Kilimo cha kidijitali'],
      highlights: [
        { v: '26.5%', l: 'ya pato la taifa' },
        { v: '65%', l: 'ya nguvukazi imeajiriwa' },
        { v: '30%', l: 'ya mapato ya mauzo ya nje' },
      ],
      source: 'Dira 2050, uk. 52',
    },
    {
      title: 'Uchumi wa buluu',
      icon: 'wave',
      image: img.dhow,
      alt: 'Ngalawa ikisafiri baharini',
      height: '46rem',
      tags: ['Sekta ya kimageuzi', 'Uvuvi', 'Usafiri wa majini'],
      highlights: [
        { v: 'Bahari na maziwa', l: 'uvuvi, utalii wa pwani na usafiri wa majini' },
        { v: 'Nishati ya baharini', l: 'nishati mbadala, gesi asilia na bandari' },
      ],
      source: 'Dira 2050, uk. 54',
    },
    {
      title: 'Utalii',
      icon: 'mountain',
      image: img.kilimanjaro,
      alt: 'Mlima Kilimanjaro ukionekana juu ya mawingu',
      height: '40rem',
      tags: ['Sekta ya kimageuzi', 'Ukarimu', 'Kuongoza watalii'],
      highlights: [
        { v: '25%', l: 'ya mapato ya mauzo ya nje' },
        { v: 'Lengo 2050', l: 'kitovu cha utalii barani Afrika' },
      ],
      source: 'Dira 2050, uk. 52–53',
    },
    {
      title: 'Michezo na ubunifu',
      icon: 'ball',
      image: img.soccerMatch,
      alt: 'Vijana wakicheza mpira wa miguu uwanjani',
      height: '34rem',
      tags: ['Sekta ya kimageuzi', 'Muziki', 'Filamu', 'Michezo'],
      highlights: [
        { v: 'Lengo 2050', l: 'kitovu cha utamaduni, sanaa bunifu na michezo Afrika' },
        { v: 'Hakimiliki', l: 'mifumo ya haki za uvumbuzi kulinda kazi bunifu' },
      ],
      source: 'Dira 2050, uk. 54',
    },
    {
      title: 'TEHAMA na kidijitali',
      icon: 'chip',
      image: img.laptopMan,
      alt: 'Kijana akitumia kompyuta mpakato',
      height: '40rem',
      tags: ['Kichocheo cha Dira', 'Ujuzi wa kidijitali'],
      highlights: [
        { v: '70%', l: 'ya wananchi wawe na ujuzi wa TEHAMA' },
        { v: '50%+', l: 'ya huduma za Serikali zitolewe kidijitali' },
      ],
      source: 'Dira 2050, uk. 9 na 11',
    },
    {
      title: 'Nishati',
      icon: 'bolt',
      image: img.solarRural,
      alt: 'Paneli za sola juu ya jengo vijijini',
      height: '32rem',
      tags: ['Kichocheo cha Dira', 'Nishati safi'],
      highlights: [
        { v: '3,000 kWh', l: 'matumizi ya umeme kwa mtu kwa mwaka' },
        { v: 'Nishati safi', l: 'ya uhakika na nafuu kwa viwanda na jamii' },
      ],
      source: 'Dira 2050, uk. 9–10',
    },
  ],
  programsTitle: 'Programu za vijana unazoweza *kuanza nazo*',
  programsNote: 'Viungo hivi vinakupeleka kwenye tovuti rasmi. Hakikisha masharti na tarehe za maombi kwenye tovuti husika kabla ya kuomba.',
  programs: [
    {
      kind: 'Ajira',
      icon: 'briefcase',
      tone: 'yellow',
      name: 'Ajira Portal',
      text: 'Matangazo na maombi ya nafasi za kazi serikalini kupitia Sekretarieti ya Ajira katika Utumishi wa Umma.',
      url: 'https://portal.ajira.go.tz',
      host: 'portal.ajira.go.tz',
    },
    {
      kind: 'Mafunzo',
      icon: 'cap',
      tone: 'blue',
      name: 'VETA',
      text: 'Mamlaka ya Elimu na Mafunzo ya Ufundi Stadi: kozi za ufundi stadi na za muda mfupi kote nchini.',
      url: 'https://www.veta.go.tz',
      host: 'veta.go.tz',
    },
    {
      kind: 'Kilimo',
      icon: 'leaf',
      tone: 'green',
      name: 'BBT — Building a Better Tomorrow',
      text: 'Programu ya Wizara ya Kilimo inayowawezesha vijana kuingia kwenye kilimo-biashara kwa mafunzo na mashamba.',
      url: 'https://www.kilimo.go.tz',
      host: 'kilimo.go.tz',
    },
    {
      kind: 'Mitaji',
      icon: 'coins',
      tone: 'yellow',
      name: 'Mikopo ya asilimia 10',
      text: 'Halmashauri hutenga asilimia 10 ya mapato ya ndani kwa mikopo isiyo na riba kwa vikundi vya vijana, wanawake na watu wenye ulemavu.',
      url: 'https://www.tamisemi.go.tz',
      host: 'tamisemi.go.tz',
    },
    {
      kind: 'Uwezeshaji',
      icon: 'users',
      tone: 'blue',
      name: 'NEEC',
      text: 'Baraza la Taifa la Uwezeshaji Wananchi Kiuchumi: taarifa za mifuko ya uwezeshaji, mafunzo na fursa za biashara.',
      url: 'https://www.uwezeshaji.go.tz',
      host: 'uwezeshaji.go.tz',
    },
    {
      kind: 'Ubunifu',
      icon: 'bulb',
      tone: 'green',
      name: 'COSTECH',
      text: 'Tume ya Taifa ya Sayansi na Teknolojia: fursa za ubunifu, utafiti na kuendeleza mawazo ya kiteknolojia.',
      url: 'https://www.costech.or.tz',
      host: 'costech.or.tz',
    },
  ],
}

/* ---------------------------------------------------------------- Dira AI demo answers */

export const ai = {
  eyebrow: 'Dira AI',
  title: 'Uliza *Dira AI* chochote kuhusu Dira 2050',
  lead: 'Dira AI inatafuta vifungu husika kwenye nyaraka rasmi za Dira 2050 na FYDP IV, kisha inakujibu kwa ufupi, kwa Kiswahili rahisi, ikitaja chanzo. Majibu ya mfano hapa chini yametoka kwenye Dira yenyewe.',
  cta: 'Uliza Dira AI kwenye WhatsApp',
  rules: [
    'Majibu mafupi kwa Kiswahili rahisi',
    'Kila jibu linataja chanzo rasmi',
    'Maswali yasiyohusu Dira 2050 na fursa za vijana yanakataliwa kwa adabu',
  ],
  demoLabel: 'Mfano wa mazungumzo',
  sourceLabel: 'Chanzo:',
  tryLabel: 'Jaribu swali jingine:',
  docsLabel: 'Majibu yanatoka kwenye:',
  docs: ['Dira 2050 · Kiswahili', 'Vision 2050 · English', 'FYDP IV'],
  demo: [
    {
      short: 'Lengo kuu',
      q: 'Lengo kuu la Dira 2050 ni nini?',
      a: 'Kuifanya Tanzania kuwa taifa jumuishi lenye ustawi, haki na linalojitegemea: nchi ya viwanda ya kipato cha kati ngazi ya juu, yenye pato la taifa la dola za Marekani trilioni moja na wastani wa pato la mtu mmoja la dola 7,000 kwa mwaka ifikapo 2050.',
      source: 'Dira 2050, uk. 7–8',
    },
    {
      short: 'Ajira za vijana',
      q: 'Dira 2050 inasema nini kuhusu ajira za vijana?',
      a: 'Inalenga angalau asilimia 50 ya Watanzania kuwa na ajira zenye staha katika sekta rasmi. Sekta kama kilimo, utalii, viwanda, uchumi wa buluu, na michezo na ubunifu zimepewa kipaumbele kwa sababu ya uwezo wake wa kuzalisha ajira nyingi.',
      source: 'Dira 2050, uk. 9 na 51–52',
    },
    {
      short: 'Mtaji wa kilimo',
      q: 'Dira 2050 inanisaidiaje kupata mtaji wa kilimo?',
      a: 'Dira inataka kilimo kihamie kwenye mazao yenye thamani ya juu, kitumie teknolojia za kidijitali kuwaunganisha wakulima na masoko, na kiwe na upatikanaji bora wa fedha. Kwa mtaji leo, uliza halmashauri yako kuhusu mikopo ya asilimia 10 kwa vikundi vya vijana.',
      source: 'Dira 2050, uk. 52 · TAMISEMI',
    },
    {
      short: 'Utekelezaji',
      q: 'Dira 2050 itatekelezwa vipi?',
      a: 'Kupitia Mpango Elekezi wa Maendeleo wa Muda Mrefu wa miaka 25, unaoongoza mipango ya maendeleo ya miaka mitano na mipango ya kila mwaka. Tume ya Taifa ya Mipango inaratibu, na maendeleo yanapimwa kwa mfumo wa kidijitali wa ufuatiliaji na tathmini.',
      source: 'Dira 2050, uk. 56–57',
    },
  ],
}
