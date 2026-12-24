"""Everything the bot says, in warm everyday Kiswahili.

Most messages have several variants; `pick()` avoids repeating the variant a
user saw last time, so the bot never sounds like a recording.
"""

from __future__ import annotations

import random
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Africa/Dar_es_Salaam")

V: dict[str, list[str]] = {
    # ------------------------------------------------------------ greetings
    "hello_reply.habari": ["Nzuri sana, asante!", "Salama kabisa, asante!", "Njema, asante sana!"],
    "hello_reply.mambo": ["Poa sana! 😄", "Safi kabisa!", "Poa! Niko fiti 😎"],
    "hello_reply.vipi": ["Poa sana!", "Safi tu!", "Niko poa kabisa!"],
    "hello_reply.niaje": ["Poa sana! 😎", "Freshi kabisa!"],
    "hello_reply.shikamoo": ["Marahaba! 😊", "Marahaba, karibu sana!"],
    "hello_reply.hujambo": ["Sijambo, asante!", "Sijambo kabisa!"],
    "hello_reply.salam": ["Waaleikum salaam! 😊", "Waaleikum salaam, karibu!"],
    "hello_reply.en": ["Hello! 👋", "Hi there! 👋"],
    "hello_reply.default": ["Habari! 👋", "Karibu! 👋"],
    "welcome": [
        "{hello} Karibu *Sauti 2050* 🇹🇿\n\nMimi ni msaidizi wako wa kidijitali wa *Dira 2050* — mpango wa maendeleo wa Tanzania hadi mwaka 2050. Nitakusaidia kuielewa, kuona fursa zilizomo, na kutoa maoni yako.",
        "{hello} Karibu sana *Sauti 2050* 🇹🇿\n\nHapa unaweza kuuliza chochote kuhusu *Dira 2050*, kufuatilia malengo ya sekta, na kutoa sauti yako kwenye kura ya kila wiki.",
    ],
    "returning": [
        "Karibu tena{name_comma}! 👋",
        "Umerudi{name_comma}! 😊",
        "Nimefurahi kukuona tena{name_comma} 😊",
    ],
    # --------------------------------------------------------- onboarding
    "consent": [
        "Kabla hatujaanza, jambo moja dogo 🔒\n\nNitahifadhi *mkoa* wako, *kundi la umri* na majibu yako ya kura, ili kuboresha huduma. Hatuuzi wala kushiriki taarifa zako na mtu yeyote.\n\nUnaweza kusimamisha vikumbusho kwa kuandika *STOP*, au kufuta taarifa zako kwa kuandika *FUTA*.\n\nSoma zaidi: {privacy}\n\nJe, unakubali?",
    ],
    "consent_nudge": [
        "Naomba ridhaa yako kwanza 🙏 Gusa kitufe kimoja hapa chini.",
        "Bado nasubiri jibu lako hapa 🙂 Unakubali tuendelee?",
    ],
    "consent_hold_question": [
        "Swali zuri! Nitakujibu punde tu 😊 Kwanza naomba ridhaa yako fupi.",
        "Nimeliona swali lako 👀 Nitalijibu sasa hivi — kwanza naomba ridhaa yako.",
    ],
    "consent_thanks": ["Asante sana! 🙏", "Safi, asante! 🙌", "Asante kwa kuniamini! 🙏"],
    "consent_declined": [
        "Sawa kabisa, hakuna shida 🙂 Sitahifadhi mkoa wala umri wako.\n\nBado unaweza kuniuliza maswali kuhusu Dira 2050 na kutazama Dira Tracker. Ukibadili mawazo, andika *ANZA*.",
    ],
    "ask_region": [
        "Swali la kwanza: unaishi mkoa gani? 🌍",
        "Tuanze: uko mkoa gani? 🌍",
    ],
    "ask_region_in_zone": ["Sawa! Ni mkoa upi kati ya hii? 👇", "Poa! Chagua mkoa wako hapa 👇"],
    "region_unknown": [
        "Sijaupata mkoa huo 🤔 Chagua kanda yako kwenye orodha, au andika jina la mkoa (kwa mfano _Mwanza_).",
    ],
    "ask_age": [
        "Safi, *{region}*! 👌 Na una umri gani?",
        "*{region}* — vizuri sana! 😊 Sasa, uko kundi gani la umri?",
    ],
    "age_unknown": ["Sijapata umri vizuri 🙂 Chagua kundi lako kwenye orodha, au andika umri wako kwa namba (mf. _22_)."],
    "onboarded": [
        "Tumemaliza! 🎉 Asante{name_comma}.",
        "Kila kitu kiko tayari! 🎉",
        "Umekamilisha usajili! 🎉",
    ],
    # --------------------------------------------------------------- menu
    "menu": [
        "Ningependa kukusaidiaje leo? Chagua huduma hapa chini 👇\n\nAu niandikie swali lolote kuhusu Dira 2050 moja kwa moja.",
        "Chagua unachotaka hapa chini 👇 — au uliza swali lako kuhusu Dira 2050 moja kwa moja.",
        "Ungependa nini sasa? 👇\n\nUnaweza pia kuniandikia swali lako moja kwa moja.",
    ],
    "menu_footer": ["Andika *menyu* wakati wowote"],
    # ------------------------------------------------------------ Dira AI
    "ai_intro": [
        "Karibu *Dira AI* 🤖 Niulize chochote kuhusu Dira 2050, kwa mfano:\n\n• _{ex1}_\n• _{ex2}_\n\nAndika swali lako 👇",
        "Uko tayari! 🤖 Niandikie swali lako kuhusu Dira 2050 — mfano: _{ex1}_",
    ],
    "ai_examples": [
        "Dira 2050 inasema nini kuhusu ajira za vijana?",
        "Nguzo kuu za Dira 2050 ni zipi?",
        "Kilimo kitabadilikaje ifikapo 2050?",
        "Lengo la pato la mtu mmoja ni kiasi gani?",
        "Dira 2050 itatekelezwa vipi?",
        "Sekta zipi zimepewa kipaumbele?",
        "Ni fursa zipi zipo kwa vijana kwenye TEHAMA?",
    ],
    "off_topic": [
        "Samahani 🙏 hilo liko nje ya ninachoweza kusaidia. Mimi ninajibu maswali kuhusu Dira 2050 na fursa za vijana tu.",
        "Hilo siwezi kulisaidia, samahani 🙂 Ninachojua vizuri ni Dira 2050 na fursa za vijana zilizomo.",
    ],
    "off_topic_menu": ["Haya ndiyo ninayoweza kukusaidia 👇", "Tuendelee na mojawapo ya haya? 👇"],
    "follow_up": ["💡 _Unaweza pia kuuliza: {q}_"],
    "more_hint": ["_Andika *zaidi* niendelee…_"],
    "no_more": ["Hapo ndipo jibu linaishia 🙂 Una swali jingine?", "Nimemaliza maelezo hayo 😊 Uliza swali jingine lolote."],
    "ai_limit": [
        "Umeuliza maswali mengi leo 🙌 Kwa leo tumefika kikomo — tuendelee kesho! Kwa sasa unaweza kutazama *Dira Tracker* au *Sauti Yangu*.",
    ],
    "politics": [
        "Mimi siegemei upande wowote wa kisiasa 🙂 Siwezi kuzungumzia vyama, wagombea wala uchaguzi.\n\nIla naweza kukueleza Dira 2050 inasema nini kuhusu jambo lolote la maendeleo — niulize!",
    ],
    "self_harm": [
        "Pole sana kwa unachopitia 💛 Hauko peke yako.\n\nTafadhali ongea na mtu unayemwamini sasa hivi — rafiki, mzazi, mwalimu au mhudumu wa afya. Kama uko chini ya miaka 18, piga *116* (Huduma ya Simu kwa Mtoto — bure, saa 24, kwa Kiswahili).\n\nKama uko hatarini sasa hivi, nenda kituo cha afya kilicho karibu nawe.",
    ],
    "abuse": [
        "Naelewa huenda umechukizwa na jambo 🙏 Niko hapa kukusaidia kuhusu Dira 2050 — tuendelee kwa heshima?",
    ],
    "flagged": ["Samahani, siwezi kusaidia na hilo 🙏 Niulize kuhusu Dira 2050 au fursa za vijana."],
    "ai_error": [
        "Samahani 🙏 kuna hitilafu ndogo upande wetu. Tafadhali jaribu tena baada ya muda mfupi.",
        "Oops, kuna tatizo kidogo kwenye mfumo 😅 Nipe dakika moja, kisha uulize tena.",
    ],
    # ------------------------------------------------------- Dira Tracker
    "tracker_intro": [
        "📈 *Dira Tracker*\n\nChagua sekta uone malengo yake ya 2050 na hali ilivyo sasa 👇",
        "📈 *Dira Tracker* — sekta ipi ungependa kuiona? 👇",
    ],
    "tracker_next": ["Ungependa nini sasa? 👇", "Tuendelee? 👇"],
    # --------------------------------------------------------- Sauti Yangu
    "poll_intro": ["🗳️ *Kura ya wiki*\n\n{question}", "🗳️ *Sauti Yangu — kura ya wiki hii*\n\n{question}"],
    "poll_none": [
        "Hakuna kura inayoendelea kwa sasa 🙂 Nitakujulisha kura mpya ikianza 🔔",
        "Kura ya wiki hii bado haijafunguliwa. Nitakutumia taarifa ikianza 🔔",
    ],
    "poll_thanks": ["Asante kwa kura yako{name_comma}! 🙌", "Kura yako imehesabiwa ✅ Asante{name_comma}!", "Safi! Sauti yako imesikika 🙌"],
    "poll_already": ["Umeshapiga kura wiki hii ✅ Ulichagua *{option}*.", "Kura yako ya wiki hii tayari ipo ✅ (*{option}*)."],
    "poll_results_region": ["Hivi ndivyo vijana wa *{region}* wanavyoona hadi sasa:"],
    "poll_results_national": ["Matokeo ya kitaifa hadi sasa:"],
    "poll_needs_consent": ["Kura zinahitaji ridhaa yako ili tuhesabu mkoa wako 🙂 Ungependa kukubali sasa?"],
    "poll_unknown_option": ["Sijaelewa chaguo lako 🤔 Gusa jibu moja kwenye orodha."],
    # ------------------------------------------------------- small talk
    "thanks": ["Karibu sana! 😊", "Usijali, karibu! 🙌", "Karibu sana — niko hapa wakati wowote 🙂", "Ni furaha yangu! 😊"],
    "bye": ["Kwaheri! 👋 Ukihitaji chochote, niko hapa.", "Haya, tutaonana! 👋", "Kwaheri ya kuonana! 😊"],
    "ack": ["👍", "Sawa! 🙂", "Poa! 👌"],
    "laugh": ["😄", "😂 Haha!", "😄 Safi!"],
    "who_am_i": [
        "Mimi ni *Dira AI*, msaidizi wa kidijitali wa Sauti 2050 🤖 Si binadamu — ila ninajibu kwa kutumia nyaraka rasmi za Dira 2050, na timu ya Sauti hukagua majibu yangu.",
    ],
    "unclear": ["Sijakuelewa vizuri 🤔 Unaweza kuandika swali lako tena kwa maneno mengine?", "Hmm, sijalipata hilo 🤔 Jaribu kuuliza tena, au chagua kwenye menyu."],
    "help": [
        "Hivi ndivyo unavyoweza kunitumia 👇\n\n• Andika swali lolote kuhusu *Dira 2050*\n• *menyu* — rudi kwenye huduma\n• *zaidi* — endelea na jibu refu\n• *STOP* — simamisha vikumbusho\n• *ANZA* — washa vikumbusho tena\n• *FUTA* — futa taarifa zako",
    ],
    "voice": [
        "Samahani, bado siwezi kusikiliza ujumbe wa sauti 🎧 Tafadhali niandikie kwa maandishi, nami nitakujibu haraka.",
    ],
    "media": [
        "Nimeiona 👀 Lakini kwa sasa ninasoma ujumbe wa maandishi tu. Niandikie swali lako kuhusu Dira 2050.",
    ],
    "sticker": ["😄", "😊👍", "😂"],
    "location": ["Asante kwa location 📍 Lakini kwa sasa naomba uandike jina la mkoa wako."],
    "rate_limited": ["Pole kidogo 😅 Umetuma ujumbe mwingi kwa muda mfupi. Nipe sekunde chache, kisha tuendelee."],
    # ------------------------------------------------------- reminders
    "stop": [
        "Sawa ✅ Sitakutumia tena vikumbusho vya kura. Bado unaweza kuniandikia wakati wowote.\n\nUkibadili mawazo, andika *ANZA*.",
    ],
    "start": ["Karibu tena! 🔔 Nitakukumbusha kura mpya kila wiki. Andika *STOP* wakati wowote kusimamisha.", "Imewashwa ✅ Utapata kikumbusho cha kura ya wiki 🔔"],
    "reminder_text": ["🗳️ Kura ya wiki hii iko tayari{name_comma}!\n\n*{question}*\n\nGusa jibu lako hapa chini 👇"],
    # ------------------------------------------------------------ delete
    "delete_confirm": ["Una uhakika unataka nifute taarifa zako zote (mkoa, umri, kura na mazungumzo)? Hili haliwezi kurudishwa."],
    "delete_cancel": ["Sawa, sijafuta chochote 🙂", "Hakuna kilichofutwa 👍"],
    "deleted": ["Taarifa zako zimefutwa ✅ Asante kwa kutumia Sauti 2050. Ukiandika tena, tutaanza upya 👋"],
}

BUTTONS = {
    "consent_yes": "✅ Nakubali",
    "consent_no": "Sikubali",
    "ai": "🤖 Dira AI",
    "tracker": "📈 Dira Tracker",
    "poll": "🗳️ Sauti Yangu",
    "menu": "🏠 Menyu",
    "other_sector": "📊 Sekta nyingine",
    "ask_ai": "🤖 Uliza Dira AI",
    "delete_yes": "🗑️ Ndiyo, futa",
    "delete_no": "Hapana",
    "consent_now": "✅ Nakubali sasa",
}


def local_now() -> datetime:
    return datetime.now(TZ)


def daytime_greeting(now: datetime | None = None) -> str:
    hour = (now or local_now()).astimezone(TZ).hour
    if 4 <= hour < 11:
        return "Habari za asubuhi"
    if 11 <= hour < 15:
        return "Habari za mchana"
    if 15 <= hour < 19:
        return "Habari za jioni"
    return "Habari za usiku"


def pick(key: str, state: dict | None = None, rng: random.Random | None = None, **fmt: str) -> str:
    """A variant of message `key`, avoiding the one this user saw last."""
    variants = V[key]
    rng = rng or random
    index = 0
    if len(variants) > 1:
        last = (state or {}).get("_last", {}).get(key)
        choices = [i for i in range(len(variants)) if i != last] or list(range(len(variants)))
        index = rng.choice(choices)
    if state is not None:
        state.setdefault("_last", {})[key] = index
    return variants[index].format_map(_Blank(fmt))


class _Blank(dict):
    """format_map helper: unknown placeholders become empty strings."""

    def __missing__(self, key: str) -> str:
        return ""


def name_comma(name: str | None) -> str:
    return f", {name}" if name else ""
