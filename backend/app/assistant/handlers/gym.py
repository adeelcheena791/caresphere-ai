"""Gym questions in the chat: today's workout, which machine, how to use it, and
the way to a personal plan."""
import re
from datetime import date

from sqlalchemy import select

from ...fitness.exercises import MACHINES, SOURCE, describe, library
from ...models import FitnessPlan
from ...rag.evidence import has_word
from ...rag.text import normalize
from ..core import Turn, citation, handler

GYM = ["gym", "workout", "work out", "bodybuilding", "body building", "training plan", "exercise plan", "fitness plan", "muscle", "muscles",
       "جم", "ورک آؤٹ", "باڈی بلڈنگ", "ورزش کا پلان", "जिम", "वर्कआउट", "बॉडी बिल्डिंग"]
PLAN = ["plan", "schedule", "routine", "program", "programme", "split", "diet plan", "bana do", "banao", "bana dein", "shuru", "start", "پلان", "شیڈول", "بنا دو", "بنا دیں", "प्लान", "शेड्यूल", "बना दो"]
BODY = ["build muscle", "gain muscle", "gain weight", "weight gain", "lose fat", "get stronger", "wazan barhana", "wazan badhana", "body banana", "body banani", "muscle banana",
        "وزن بڑھانا", "باڈی بنانا", "वजन बढ़ाना", "बॉडी बनाना"]
TODAY = ["today", "todays", "aaj", "aj", "tonight", "tomorrow", "kal", "آج", "کل", "आज", "कल"]
MACHINE = ["machine", "machines", "equipment", "مشین", "मशीन"]
MUSCLES = {
    "Chest": ["chest", "seena", "chhati", "سینہ", "سینے", "छाती", "सीना"], "Back": ["back", "lats", "kamar", "peeth", "کمر", "پیٹھ", "पीठ", "कमर"],
    "Shoulders": ["shoulder", "shoulders", "kandha", "kandhe", "کندھے", "کندھا", "कंधे", "कंधा"], "Biceps": ["biceps", "bicep", "dola", "بائیسپس", "बाइसेप्स"],
    "Triceps": ["triceps", "tricep", "ٹرائسپس", "ट्राइसेप्स"], "thigh": ["legs", "leg", "thigh", "thighs", "tangein", "tangen", "taang", "ٹانگ", "ٹانگوں", "ٹانگیں", "टांग", "पैर", "जांघ"],
    "Calves": ["calves", "calf", "pindli", "پنڈلی", "पिंडली"], "Abs": ["abs", "belly", "stomach", "pait", "pet", "پیٹ", "पेट"],
    "Heart": ["cardio", "heart", "stamina", "fat", "dil", "دل", "اسٹیمنا", "दिल"]}

TEXT = {
    "start": {
        "en": "I can make you a full weekly gym plan. I ask a few questions first (height, weight, goal, health problems, days you can train), then you get two muscle groups for each day, the machines and how to use them, sets and rest, and a 7-day food plan. Open the Gym Coach to begin.",
        "ur": "میں آپ کا پورا ہفتہ وار جم پلان بنا سکتا ہوں۔ پہلے چند سوال پوچھوں گا (قد، وزن، مقصد، بیماری، کون سے دن)، پھر ہر دن کے دو مسلز، مشینیں اور ان کا طریقہ، سیٹ اور آرام، اور 7 دن کا کھانے کا پلان ملے گا۔ شروع کرنے کے لیے Gym Coach کھولیں۔",
        "hi": "मैं आपका पूरा साप्ताहिक जिम प्लान बना सकता हूँ। पहले कुछ सवाल पूछूँगा (कद, वजन, लक्ष्य, बीमारी, कौन से दिन), फिर हर दिन की दो मांसपेशियाँ, मशीनें और उनका तरीका, सेट और आराम, और 7 दिन का भोजन प्लान मिलेगा। शुरू करने के लिए Gym Coach खोलें।",
        "roman_ur": "Main aap ka poora hafta-war gym plan bana sakta hoon. Pehle chand sawal poochunga (qad, wazan, maqsad, bimari, kaun se din), phir har din ke do muscles, machines aur un ka tareeqa, sets aur aaram, aur 7 din ka khane ka plan milega. Shuru karne ke liye Gym Coach kholein."},
    "have": {
        "en": "Your plan is ready: {days}. Open the Gym Coach to see every exercise, or ask me \"What is my workout today?\"",
        "ur": "آپ کا پلان تیار ہے: {days}۔ ہر ورزش دیکھنے کے لیے Gym Coach کھولیں، یا پوچھیں \"آج کا ورک آؤٹ کیا ہے؟\"",
        "hi": "आपका प्लान तैयार है: {days}। हर व्यायाम देखने के लिए Gym Coach खोलें, या पूछें \"आज का वर्कआउट क्या है?\"",
        "roman_ur": "Aap ka plan tayyar hai: {days}. Har exercise dekhne ke liye Gym Coach kholein, ya poochein \"aaj ka workout kya hai?\""},
    "day": {
        "en": "{day}: {title}, about {minutes} minutes.\n{list}\nThen {cardio} for {cardio_minutes} minutes. Warm up for 5 minutes first.",
        "ur": "{day}: {title}، تقریباً {minutes} منٹ۔\n{list}\nپھر {cardio}، {cardio_minutes} منٹ۔ پہلے 5 منٹ وارم اپ کریں۔",
        "hi": "{day}: {title}, लगभग {minutes} मिनट।\n{list}\nफिर {cardio}, {cardio_minutes} मिनट। पहले 5 मिनट वार्म-अप करें।",
        "roman_ur": "{day}: {title}, taqreeban {minutes} minute.\n{list}\nPhir {cardio}, {cardio_minutes} minute. Pehle 5 minute warm-up karein."},
    "rest": {
        "en": "{day} is a rest day. Walk 20 to 30 minutes if you feel well, drink water and sleep well. Next training: {next}.",
        "ur": "{day} آرام کا دن ہے۔ طبیعت ٹھیک ہو تو 20 سے 30 منٹ چہل قدمی کریں، پانی پئیں اور اچھی نیند لیں۔ اگلی ٹریننگ: {next}۔",
        "hi": "{day} आराम का दिन है। तबीयत ठीक हो तो 20 से 30 मिनट टहलें, पानी पिएँ और अच्छी नींद लें। अगली ट्रेनिंग: {next}।",
        "roman_ur": "{day} aaram ka din hai. Tabiyat theek ho to 20 se 30 minute walk karein, paani piyein aur achi neend lein. Agli training: {next}."},
    "machine": {
        "en": "{name}\nTrains: {trains}. {why}\nSet up: {setup}\nHow to: {use}\nCommon mistake: {mistake}\nStart light: choose a weight you can move 12 times with good form.",
        "ur": "{name}\nکن مسلز کے لیے: {trains}\nتیاری: {setup}\nطریقہ: {use}\nعام غلطی: {mistake}\nہلکے وزن سے شروع کریں، جسے آپ 12 بار صحیح طریقے سے اٹھا سکیں۔",
        "hi": "{name}\nकिन मांसपेशियों के लिए: {trains}\nतैयारी: {setup}\nतरीका: {use}\nआम गलती: {mistake}\nहल्के वजन से शुरू करें, जिसे आप 12 बार सही तरीके से उठा सकें।",
        "roman_ur": "{name}\nKin muscles ke liye: {trains}\nTayyari: {setup}\nTareeqa: {use}\nAam ghalti: {mistake}\nHalke wazan se shuru karein, jise aap 12 baar sahi tareeqe se utha sakein."},
    "machines": {
        "en": "Good machines for this:\n{list}\nAsk me how to use any of them, or open the Gym Coach for photos.",
        "ur": "اس کے لیے اچھی مشینیں:\n{list}\nکسی کا طریقہ مجھ سے پوچھیں، یا تصویروں کے لیے Gym Coach کھولیں۔",
        "hi": "इसके लिए अच्छी मशीनें:\n{list}\nकिसी का तरीका मुझसे पूछें, या तस्वीरों के लिए Gym Coach खोलें।",
        "roman_ur": "Is ke liye achi machines:\n{list}\nKisi ka tareeqa mujh se poochein, ya tasveeron ke liye Gym Coach kholein."}}


def _find_machine(question: str):
    """The longest machine name in the question, and whether it was a full name."""
    text = f" {normalize(question)} "
    best = None
    for m in MACHINES:
        for name in (m.name.split(" (")[0], *m.also):
            name = normalize(name)
            if re.search(rf"\b{re.escape(name)}s?\b", text) and (not best or len(name) > len(best[1])):
                best = (m, name)
    return best and best[0]


def _saved_plan(db, user_id: str) -> dict | None:
    return db.scalar(select(FitnessPlan.plan).where(FitnessPlan.user_id == user_id))


def _amount(e: dict) -> str:
    low, high = e["reps"] or e["seconds"]
    return f"{e['sets']} x {low}-{high}" + (" s" if e["seconds"] else "")


def _today(turn: Turn, plan: dict) -> dict:
    say = {k: v[turn.language if turn.language in v else "en"] for k, v in TEXT.items()}
    index = (date.today().weekday() + has_word(turn.question, ["tomorrow", "kal", "کل", "कल"])) % 7
    day = plan["week"][index]
    if day["rest"]:
        following = next(d for i in range(1, 8) if not (d := plan["week"][(index + i) % 7])["rest"])
        return turn.reply(say["rest"].format(day=day["name"], next=f"{following['name']}, {following['title']}"), "gym", link="/gym")
    lines = "\n".join(f"{n}. {library()[e['id']]['name']}: {_amount(e)}" for n, e in enumerate(day["exercises"], 1))
    return turn.reply(say["day"].format(day=day["name"], title=day["title"], minutes=day["minutes"], list=lines,
                                        cardio=library()[day["cardio"]["id"]]["name"], cardio_minutes=day["cardio"]["minutes"]), "gym", link="/gym")


@handler(order=26)
async def gym(turn: Turn):
    q, lang = turn.question, turn.language
    text = {k: v[lang if lang in v else "en"] for k, v in TEXT.items()}
    about_gym, wants_plan = has_word(q, GYM), has_word(q, PLAN)
    machine = _find_machine(q)
    if machine and (about_gym or has_word(q, MACHINE) or has_word(q, ["use", "how", "kaise", "tareeqa", "which", "کیسے", "طریقہ", "कैसे", "तरीका"])
                    or len(normalize(q).split()) <= 3):
        return turn.reply(text["machine"].format(**machine._asdict()), "gym", [citation(1, machine.name, SOURCE["name"], SOURCE["url"])],
                          images=describe(machine.exercises[0])["images"], link="/gym?tab=machines")
    if has_word(q, MACHINE):
        for target, names in MUSCLES.items():
            if has_word(q, names):
                found = [m for m in MACHINES if target.lower() in m.trains.lower()][:5]
                return turn.reply(text["machines"].format(list="\n".join(f"- {m.name}: {m.trains}" for m in found)), "gym", link="/gym?tab=machines")
    if not (about_gym or has_word(q, BODY)):
        return None
    if has_word(q, TODAY) or wants_plan or has_word(q, BODY):
        plan = await turn.in_db(_saved_plan, turn.user_id)
        if plan and has_word(q, TODAY):
            return _today(turn, plan)
        if plan:
            return turn.reply(text["have"].format(days=", ".join(f"{d['name']} {d['title']}" for d in plan["week"] if not d["rest"])), "gym", link="/gym")
        return turn.reply(text["start"], "gym", link="/gym")
    return None
