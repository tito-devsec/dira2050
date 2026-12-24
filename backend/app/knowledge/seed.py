"""Starter content so the bot is useful on day one.

The passages below are short summaries written for Sauti 2050 from the
official documents (page numbers = printed pages of "Dira ya Taifa ya
Maendeleo 2050", Tume ya Taifa ya Mipango, Juni 2025). They are approved
"seed" documents; once the content lead uploads and approves the official
PDFs, the seed documents can be archived from the dashboard.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.models import CuratedAnswer, Document, Poll, Sector
from .ingest import create_document, sha256

DIRA_SUMMARY = """
=== uk. 1 ===
Tanzania ina eneo la kilomita za mraba 948,740, zikiwemo kilomita za mraba 61,500 za maziwa na mito. Sensa ya Watu na Makazi ya mwaka 2022 ilionyesha Tanzania ina watu milioni 61.7. Asilimia 43 ya watu wote walikuwa na umri usiozidi miaka 15, juu ya wastani wa Afrika wa asilimia 41.

=== uk. 4 ===
Mafanikio ya Dira 2025: Tanzania ilifikia hadhi ya nchi ya kipato cha kati ngazi ya chini mwezi Julai 2020. Mauzo ya nje ya bidhaa za viwandani yalipanda kutoka dola milioni 43.1 mwaka 2000 hadi dola bilioni 1.4 mwaka 2024. Hata hivyo wananchi wengi, hasa wanawake, vijana na watu wenye ulemavu, bado wako kwenye sekta isiyo rasmi, na elimu haijaendana kikamilifu na mahitaji ya soko la ajira.

=== uk. 6 ===
Kuelekea 2050, idadi kubwa ya vijana itaongeza mahitaji ya ajira mpya. Kwa kuwa Tanzania ina vijana wengi, Dira inasema kunahitajika mikakati madhubuti ya kuwaendeleza na kutumia vizuri nguvukazi hiyo. Tanzania itanufaika na nguvukazi ya vijana pamoja na utajiri wake wa asili.

=== uk. 7 ===
Kauli ya Dira 2050 ni “Taifa Jumuishi Lenye Ustawi, Haki na Linalojitegemea”. Lengo ni Tanzania iwe nchi ya uchumi wa viwanda yenye kipato cha kati ngazi ya juu, pato la taifa la dola za Marekani trilioni moja, na wastani wa pato la mtu mmoja la dola 7,000 kwa mwaka ifikapo 2050. Tanzania inalenga kuwa kitovu cha viwanda katika ukanda wa mashariki na kusini mwa Afrika. Dira inasisitiza haki za binadamu, usawa wa kijinsia, na kuwawezesha vijana pamoja na watu wenye ulemavu.

=== uk. 8 ===
Misingi mitano inayoongoza Dira 2050: demokrasia, haki na uhuru; utu; amani na umoja; utajiri na rasilimali asilia; na utamaduni na maadili ya taifa.
Lengo la kwanza ni uchumi wa kipato cha kati ngazi ya juu ulio mseto, himilivu, jumuishi na shindani. Shabaha zake: pato la taifa la dola trilioni moja na wastani wa pato la mtu dola 7,000 kwa mwaka; kutokomeza umaskini uliokithiri kwa makundi yote; na Tanzania kuwa mzalishaji mkuu wa chakula barani Afrika na miongoni mwa nchi kumi bora duniani.

=== uk. 9 ===
Lengo la pili ni maisha bora na ustawi kwa wote. Shabaha ni pamoja na umri wa kuishi wa wastani wa miaka 75; angalau asilimia 90 ya watoto kufikia hatua stahiki za ukuaji kufikia umri wa miaka mitano; huduma bora za afya kwa wote; angalau asilimia 25 ya Watanzania kupata elimu ya juu; hifadhi ya jamii kwa wote; maji safi, usafi wa mazingira na nishati safi kwa wote; na angalau asilimia 50 ya Watanzania kuwa na ajira zenye staha katika sekta rasmi.
Shabaha nyingine ni matumizi ya umeme kufikia wastani wa kWh 3,000 kwa kila mtu kwa mwaka, na Tanzania kuwa kinara barani Afrika na miongoni mwa nchi kumi bora duniani katika kupunguza pengo la kijinsia kwa angalau asilimia 85.
Lengo la tatu ni kuhifadhi na kutumia rasilimali za asili kwa ufanisi, na Tanzania kuwa kati ya nchi kumi bora barani Afrika kwa uhifadhi wa mazingira na uhimilivu wa mabadiliko ya tabianchi. Lengo la nne ni jamii yenye umahiri wa kidijitali: asilimia 70 ya wananchi wawe na ujuzi wa TEHAMA, na zaidi ya asilimia 50 ya huduma za serikali zitolewe kidijitali.

=== uk. 10 ===
Dira 2050 ina nguzo kuu tatu. Nguzo ya kwanza ni Uchumi Imara, Jumuishi na Shindani: uchumi tulivu, sera endelevu za kifedha, vyanzo mbadala vya mapato, mazingira bora ya biashara na uwekezaji, wajasiriamali wa ndani na ushirikiano wa kikanda. Nguzo ya pili ni Uwezo wa Watu na Maendeleo ya Jamii: elimu bora yenye msisitizo wa sayansi, teknolojia, uhandisi na hisabati, afya kwa wote, maji safi na jamii jumuishi. Nguzo ya tatu ni Uhifadhi wa Mazingira na Ustahimilivu dhidi ya Mabadiliko ya Tabianchi: kulinda bioanuai, ardhioevu na vyanzo vya maji, kudhibiti uchafuzi na kusimamia ardhi vizuri.
Dira ina vichocheo vitano vya kuharakisha utekelezaji: usafirishaji fungamanishi (reli, bandari na barabara zilizounganishwa ili Tanzania iwe kitovu cha biashara), nishati ya uhakika na nafuu, sayansi na teknolojia, utafiti na maendeleo, na mageuzi ya kidijitali.

=== uk. 11 ===
Dira 2050 inazipa kipaumbele sekta zenye uwezo mkubwa wa kuleta mageuzi, kukuza ajira na kuongeza mauzo ya nje. Baadhi yake ni kilimo, utalii, viwanda, ujenzi na mali isiyohamishika, madini, uchumi wa buluu, michezo na ubunifu, huduma za kifedha na sekta ya huduma.

=== uk. 12 ===
Msingi mkuu wa Dira 2050 ni utawala bora, amani, usalama na utulivu. Unajumuisha kuheshimu Katiba, utawala wa sheria, kulinda haki na uhuru wa msingi, utumishi wa umma wenye weledi, kupambana na rushwa, usawa wa kijinsia na umoja wa kitaifa. Maeneo yake ya kipaumbele ni utawala bora na haki, Serikali za Mitaa imara, utumishi wa umma unaowajibika, na amani, usalama na utulivu.

=== uk. 51–52 ===
Sekta za kipaumbele huchaguliwa kwa vigezo vitano: uwezo wa kuzalisha ajira kwa wingi; uwezo wa kuongeza mauzo ya nje; uwezo wa kukua na kuchochea ukuaji wa sekta nyingine; kuongeza thamani ya malighafi na bidhaa; na kukuza mapato ya muda mrefu.

=== uk. 52 ===
Kilimo (pamoja na uvuvi, mifugo na misitu) ni mhimili wa uchumi wa Tanzania: kinachangia asilimia 26.5 ya pato la taifa, kinaajiri asilimia 65 ya nguvukazi na kinazalisha asilimia 30 ya mapato ya mauzo ya nje. Kufikia 2050 kilimo kinatarajiwa kuwa cha kisasa, chenye tija na ushindani, na Tanzania iwe kitovu cha chakula Afrika. Ili kufika huko, kilimo kitahamia mazao yenye thamani ya juu, kitatumia teknolojia za kidijitali kuwaunganisha wakulima na masoko, na kitahitaji upatikanaji bora wa fedha, nishati nafuu na miundombinu inayostahimili tabianchi.
Utalii unachangia asilimia 25 ya mapato ya mauzo ya nje ya Tanzania na ni chanzo kikuu cha fedha za kigeni.

=== uk. 53 ===
Kufikia 2050 utalii unatarajiwa kuwa moja ya vyanzo vikuu vya ajira, kupitia ukarimu, kuongoza watalii, usafirishaji na biashara za ndani, pamoja na utalii wa utamaduni, mazingira, fukwe, meli na mikutano. Lengo ni Tanzania kuwa kitovu cha utalii barani Afrika ifikapo 2050.
Sekta ya viwanda inachangia asilimia 8.1 ya pato la taifa na inakua kwa asilimia 8 kwa mwaka. Tanzania inalenga kuwa kitovu cha viwanda chenye ushindani kimataifa ifikapo 2050, kwa kusindika mazao, kuongeza thamani ndani ya nchi na kupunguza uagizaji. Sekta ya ujenzi na mali isiyohamishika inatarajiwa kuzalisha mamilioni ya ajira katika ujenzi, usanifu, uhandisi na kazi za ufundi.

=== uk. 54 ===
Sekta ya madini (dhahabu, almasi, tanzanite, na madini ya kimkakati kama grafiti, lithiamu, urani na madini adimu) itachangia pato la taifa, ajira na mauzo ya nje, hasa kupitia viwanda vya kuongeza thamani ya madini.
Uchumi wa buluu unahusu matumizi endelevu ya bahari, maziwa na mito: uvuvi, utalii wa pwani na wa maziwa, usafiri wa majini na nishati mbadala kutoka baharini. Uwekezaji unahitajika katika gesi asilia, uhifadhi wa bahari, uvuvi endelevu na bandari.
Sekta ya michezo na ubunifu inatoa ajira, ujuzi na kipato, na inawawezesha vijana. Lengo ni Tanzania kuwa kitovu cha utamaduni, sanaa bunifu na michezo barani Afrika ifikapo 2050, katika muziki, filamu, mitindo na burudani, huku haki za uvumbuzi zikilindwa.

=== uk. 55 ===
Huduma za kifedha zitakuwa kichocheo muhimu: mfumo jumuishi wa fedha unaorahisisha mikopo, uwekezaji na akiba, kwa kupunguza gharama za mikopo na kuboresha miundombinu ya kidijitali. Sekta ya huduma (biashara, ukarimu na huduma nyingine) itakua kadri watu wa kipato cha kati wanavyoongezeka.

=== uk. 56 ===
Dira 2050 itatekelezwa kupitia Mpango Elekezi wa Maendeleo wa Muda Mrefu wa miaka 25, unaoongoza mipango ya maendeleo ya miaka mitano na mipango ya kila mwaka. Tume ya Taifa ya Mipango ndiyo inayoratibu utekelezaji, kwa kushirikiana na Tume ya Mipango Zanzibar, sekta binafsi, asasi za kiraia na wananchi. Mfumo wa ufuatiliaji, tathmini na uwajibikaji utatumia takwimu kupima maendeleo kila hatua.

=== uk. 57 ===
Ufuatiliaji wa Dira utatumia mfumo wa kidijitali wa ufuatiliaji, tathmini na kujifunza, viashiria vya utendaji, na mfumo wa motisha na adhabu. Dira inasema idadi kubwa ya vijana na nguvukazi yenye ujuzi ni hazina kubwa ya nchi, na kwamba kuwawezesha wanawake na vijana, ambao ni wengi katika jamii, kutaleta ukuaji jumuishi.
"""

VISION_EN_SUMMARY = """
=== uk. vi ===
Dibaji ya Vision 2050 (toleo la Kiingereza): chini ya Dira 2025, wastani wa pato la mtu mmoja uliongezeka karibu mara tatu, kutoka dola 453 mwaka 2000 hadi dola 1,277 mwaka 2023, na umri wa kuishi ulipanda kutoka miaka 51 mwaka 2000 hadi 68 mwaka 2024. Kufikia 2050 Tanzania inatarajiwa kuwa na zaidi ya watu milioni 118.

=== uk. viii ===
Uandaaji wa Dira 2050 ulianza Aprili 2023 kwa timu ya wataalamu 22 wa Kitanzania. Ukusanyaji wa maoni ya wananchi ulizinduliwa rasmi tarehe 9 Desemba 2023, kupitia tafiti za kaya, mahojiano kwa simu, mifumo ya mtandaoni, huduma za USSD, semina na mikutano ya hadhara nchi nzima. Rasimu ya kwanza ilizinduliwa Zanzibar tarehe 11 Desemba 2024. Baraza la Mawaziri liliidhinisha Dira 2050 tarehe 22 Juni 2025, na ikawasilishwa Bungeni tarehe 26 Juni 2025. Dira 2025 inahitimisha kipindi chake mwezi Juni 2026.

=== uk. ix ===
Toleo la Kiingereza linaongeza kuwa uwekezaji katika utafiti na maendeleo unalengwa kufikia angalau asilimia 1 ya pato la taifa, na kwamba lengo la muda mrefu la nishati ni Tanzania kuwa muuzaji wa nishati nje ifikapo 2050.
"""

SPEECH_SUMMARY = """
Rais Dkt. Samia Suluhu Hassan alizindua rasmi Dira ya Taifa ya Maendeleo 2050 tarehe 17 Julai 2025 jijini Dodoma. Katika hotuba yake alieleza kuwa zaidi ya asilimia 76 ya Watanzania wako chini ya umri wa miaka 36, hivyo nchi ina nguvukazi kubwa ya kusukuma maendeleo. Aliwataka vijana warudishe mijadala ya maendeleo na kujadili mipango ya nchi. Nakala za Dira 2050 zilitolewa pia kwa maandishi ya nukta nundu kwa wenye changamoto ya uoni.
"""

PROGRAMMES = """
Ajira Portal (portal.ajira.go.tz) ni mfumo wa Sekretarieti ya Ajira katika Utumishi wa Umma wa kutangaza na kuomba nafasi za kazi serikalini.
VETA (veta.go.tz), Mamlaka ya Elimu na Mafunzo ya Ufundi Stadi, inatoa kozi za ufundi stadi na za muda mfupi kote nchini.
BBT — Building a Better Tomorrow ni programu ya Wizara ya Kilimo (kilimo.go.tz) inayowawezesha vijana kuingia kwenye kilimo-biashara kwa mafunzo kwenye vituo atamizi na upatikanaji wa mashamba.
Mikopo ya asilimia 10: kwa mujibu wa sheria, halmashauri hutenga asilimia 10 ya mapato yake ya ndani kwa mikopo isiyo na riba kwa vikundi vya vijana, wanawake na watu wenye ulemavu. Uliza Afisa Maendeleo ya Jamii wa halmashauri yako jinsi ya kuomba.
NEEC (uwezeshaji.go.tz), Baraza la Taifa la Uwezeshaji Wananchi Kiuchumi, linatoa taarifa za mifuko ya uwezeshaji, mafunzo na fursa za biashara.
COSTECH (costech.or.tz), Tume ya Taifa ya Sayansi na Teknolojia, inasaidia ubunifu, utafiti na kuendeleza mawazo ya kiteknolojia.
Kabla ya kuomba programu yoyote, hakikisha masharti na tarehe za maombi kwenye tovuti rasmi husika.
"""

SEED_DOCUMENTS = [
    {"title": "Muhtasari wa Dira ya Taifa ya Maendeleo 2050 (maudhui ya awali)", "short_title": "Dira 2050",
     "text": DIRA_SUMMARY, "source_url": "https://www.planning.go.tz/publications/vision-2050"},
    {"title": "Muhtasari wa Tanzania Development Vision 2050 — toleo la Kiingereza", "short_title": "Vision 2050",
     "text": VISION_EN_SUMMARY, "source_url": "https://www.planning.go.tz/publications/vision-2050"},
    {"title": "Hotuba ya Rais — uzinduzi wa Dira 2050 (17 Julai 2025)", "short_title": "Hotuba ya Rais, 17 Jul 2025",
     "text": SPEECH_SUMMARY, "source_url": "https://www.ikulu.go.tz"},
    {"title": "Programu za vijana (tovuti rasmi)", "short_title": "Tovuti rasmi za programu", "text": PROGRAMMES},
]

SECTORS = [
    {
        "slug": "kilimo", "name": "Kilimo", "emoji": "🌾", "sort_order": 1,
        "summary": ("Kilimo (pamoja na uvuvi, mifugo na misitu) ndio mhimili wa uchumi. Dira 2050 inataka kilimo cha kisasa "
                    "chenye tija, kinachohamia mazao yenye thamani ya juu na kutumia teknolojia za kidijitali kuwaunganisha "
                    "wakulima na masoko."),
        "figures": [
            {"value": "26.5%", "label": "ya pato la taifa leo", "source": "Dira 2050, uk. 52"},
            {"value": "65%", "label": "ya nguvukazi inaajiriwa na kilimo", "source": "Dira 2050, uk. 52"},
            {"value": "30%", "label": "ya mapato ya mauzo ya nje", "source": "Dira 2050, uk. 52"},
            {"value": "Top 10", "label": "lengo: mzalishaji mkuu wa chakula Afrika, kumi bora duniani", "source": "Dira 2050, uk. 8"},
        ],
        "source_note": "Dira 2050, uk. 8 na 52",
    },
    {
        "slug": "tehama", "name": "TEHAMA na kidijitali", "emoji": "💻", "sort_order": 2,
        "summary": ("Mageuzi ya kidijitali ni moja ya vichocheo vitano vya Dira 2050: huduma bora, utawala bora na uchumi "
                    "unaokua, huku wananchi wengi zaidi wakishiriki kidijitali."),
        "figures": [
            {"value": "70%", "label": "ya wananchi wawe na ujuzi wa TEHAMA", "source": "Dira 2050, uk. 9"},
            {"value": "50%+", "label": "ya huduma za serikali zitolewe kidijitali", "source": "Dira 2050, uk. 9"},
            {"value": "1%", "label": "ya pato la taifa kwa utafiti na maendeleo (angalau)", "source": "Vision 2050, uk. ix"},
        ],
        "source_note": "Dira 2050, uk. 9 · Vision 2050, uk. ix",
    },
    {
        "slug": "buluu", "name": "Uchumi wa buluu", "emoji": "🌊", "sort_order": 3,
        "summary": ("Uchumi wa buluu ni matumizi endelevu ya bahari, maziwa na mito. Dira inaona fursa kubwa za ajira na "
                    "mapato, huku mazingira ya bahari yakihifadhiwa."),
        "figures": [
            {"value": "Uvuvi", "label": "endelevu, unaohifadhi bahari na maziwa", "source": "Dira 2050, uk. 54"},
            {"value": "Utalii", "label": "wa pwani na wa maziwa", "source": "Dira 2050, uk. 54"},
            {"value": "Usafiri", "label": "wa majini na uendelezaji wa bandari", "source": "Dira 2050, uk. 54"},
            {"value": "Nishati", "label": "mbadala kutoka baharini na gesi asilia", "source": "Dira 2050, uk. 54"},
        ],
        "source_note": "Dira 2050, uk. 54",
    },
    {
        "slug": "nishati", "name": "Nishati", "emoji": "⚡", "sort_order": 4,
        "summary": ("Nishati ya uhakika, nafuu na safi ni kichocheo cha viwanda na maisha bora. Dira inalenga kila mwananchi "
                    "apate nishati safi, na Tanzania iuze nishati nje ifikapo 2050."),
        "figures": [
            {"value": "3,000 kWh", "label": "matumizi ya umeme kwa mtu kwa mwaka", "source": "Dira 2050, uk. 9"},
            {"value": "Kwa wote", "label": "upatikanaji sawia wa nishati safi", "source": "Dira 2050, uk. 9"},
            {"value": "Kuuza nje", "label": "lengo la muda mrefu ifikapo 2050", "source": "Vision 2050, uk. ix"},
        ],
        "source_note": "Dira 2050, uk. 9 · Vision 2050, uk. ix",
    },
    {
        "slug": "michezo", "name": "Michezo na sanaa", "emoji": "🎨", "sort_order": 5,
        "summary": ("Michezo na ubunifu vinaweza kuzalisha ajira, kukuza vipaji na kuwawezesha vijana. Lengo ni Tanzania "
                    "kuwa kitovu cha utamaduni, sanaa bunifu na michezo barani Afrika ifikapo 2050."),
        "figures": [
            {"value": "Kitovu", "label": "cha sanaa bunifu na michezo Afrika ifikapo 2050", "source": "Dira 2050, uk. 54"},
            {"value": "Muziki", "label": "filamu, mitindo na burudani", "source": "Dira 2050, uk. 54"},
            {"value": "Hakimiliki", "label": "haki za uvumbuzi kulinda kazi bunifu", "source": "Dira 2050, uk. 54"},
        ],
        "source_note": "Dira 2050, uk. 54",
    },
]

DEMO_POLL = {
    "question": "Ni sekta ipi ya Dira 2050 unaamini itatengeneza ajira nyingi zaidi kwa vijana?",
    "options": [
        {"id": "a", "label": "Kilimo-biashara"},
        {"id": "b", "label": "TEHAMA na kidijitali"},
        {"id": "c", "label": "Uchumi wa buluu"},
        {"id": "d", "label": "Michezo na sanaa"},
    ],
}

CURATED = [
    {
        "question": "Sauti 2050 ni nini? Huduma hii inafanya nini?",
        "answer": ("Sauti 2050 ni huduma ya WhatsApp inayokusaidia kuielewa Dira ya Taifa ya Maendeleo 2050 kwa Kiswahili "
                   "rahisi 😊 Unaweza kuniuliza maswali (Dira AI), kuona malengo ya sekta (Dira Tracker), na kupiga kura "
                   "ya wiki kutoa maoni yako (Sauti Yangu)."),
        "source_note": "Sauti 2050",
    },
    {
        "question": "Wewe ni ChatGPT? Dira AI ni ChatGPT? Wewe ni binadamu au roboti?",
        "answer": ("Mimi ni Dira AI, msaidizi wa kidijitali wa Sauti 2050 🤖 Si binadamu. Ninatumia AI kuandika majibu, "
                   "lakini ninajibu kuhusu Dira 2050 na fursa za vijana tu, kwa kutumia nyaraka rasmi, na timu ya Sauti "
                   "hukagua majibu yangu."),
        "source_note": "Sauti 2050",
    },
    {
        "question": "Dira 2050 ilizinduliwa lini na nani? Nani alizindua Dira 2050?",
        "answer": ("Dira ya Taifa ya Maendeleo 2050 ilizinduliwa rasmi na Rais Dkt. Samia Suluhu Hassan tarehe *17 Julai 2025* "
                   "jijini Dodoma 🇹🇿 Kabla ya hapo, rasimu yake ilizinduliwa Zanzibar tarehe 11 Desemba 2024, na Baraza la "
                   "Mawaziri liliidhinisha Dira tarehe 22 Juni 2025."),
        "source_note": "Hotuba ya Rais, 17 Jul 2025; Vision 2050, uk. viii",
    },
    {
        "question": "Taarifa zangu ziko salama? Mnahifadhi data zangu?",
        "answer": ("Ndiyo 🔒 Tunahifadhi mkoa wako, kundi la umri na majibu ya kura tu, ili kuboresha huduma. Hatuuzi wala "
                   "kushiriki taarifa zako. Andika *STOP* kusimamisha vikumbusho, au *FUTA* kufuta taarifa zako zote."),
        "source_note": "Sauti 2050",
    },
]


async def seed_all(session: AsyncSession, *, demo_poll: bool = False) -> dict[str, int]:
    created = {"documents": 0, "sectors": 0, "polls": 0, "curated": 0}
    for spec in SEED_DOCUMENTS:
        data = spec["text"].strip().encode("utf-8")
        exists = (await session.execute(select(Document.id).where(Document.sha256 == sha256(data)))).scalar_one_or_none()
        if exists:
            continue
        await create_document(session, data=data, filename="seed.txt", title=spec["title"], short_title=spec["short_title"],
                              source_url=spec.get("source_url"), uploaded_by="seed", approve=True, is_seed=True)
        created["documents"] += 1

    for spec in SECTORS:
        sector = (await session.execute(select(Sector).where(Sector.slug == spec["slug"]))).scalar_one_or_none()
        if sector is None:
            session.add(Sector(**spec))
            created["sectors"] += 1

    if not (await session.execute(select(func.count(CuratedAnswer.id)))).scalar_one():
        for spec in CURATED:
            session.add(CuratedAnswer(created_by="seed", **spec))
            created["curated"] += 1

    if demo_poll and not (await session.execute(select(func.count(Poll.id)))).scalar_one():
        from ..db import utcnow

        session.add(Poll(question=DEMO_POLL["question"], options=DEMO_POLL["options"], status="active",
                         created_by="seed", approved_by="seed", activated_at=utcnow()))
        created["polls"] += 1
    await session.flush()
    return created
