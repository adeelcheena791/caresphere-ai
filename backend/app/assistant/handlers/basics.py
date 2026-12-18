"""Emergencies first, then greetings and help about the app."""
from ...rag.evidence import has_word
from ...rag.llm import active_providers, converse
from ...rag.safety import emergency_kind
from ...rag.text import normalize
from ..core import Turn, handler
from ..messages import say

GREETINGS = {normalize(g) for g in (
    "hi", "hello", "hey", "hi there", "hello there", "good morning", "good evening", "good afternoon",
    "salam", "salaam", "aoa", "assalam o alaikum", "assalamualaikum", "assalam u alaikum",
    "assalamu alaikum", "as salam o alaikum", "namaste", "namaskar", "hello caresphere", "hi caresphere",
    "start", "help", "سلام", "السلام علیکم", "اسلام علیکم", "ہیلو",
    "नमस्ते", "नमस्कार", "हैलो", "हेलो", "सलाम")}
THANKS = {normalize(t) for t in (
    "thanks", "thank you", "thank you so much", "thanks a lot", "ok thanks", "ok thank you", "shukriya",
    "bohat shukriya", "bahut shukriya", "dhanyavad", "jazakallah", "bye", "goodbye", "allah hafiz",
    "khuda hafiz", "شکریہ", "بہت شکریہ", "جزاک اللہ", "اللہ حافظ", "خدا حافظ", "धन्यवाद", "शुक्रिया")}
APP_PHRASES = [
    "what can caresphere", "caresphere do", "about caresphere", "what is caresphere", "use caresphere",
    "caresphere kya", "caresphere features", "which languages", "languages supported", "what can you do",
    "who are you", "how can you help", "how to use this app", "app features", "speak instead", "bol kar",
    "aap kya kar sakte", "tum kya kar sakte", "آپ کیا کر سکتے", "आप क्या कर सकते", "کیئر اسفیئر", "केयरस्फीयर"]


@handler(order=0)
async def emergency(turn: Turn):
    kind = emergency_kind(turn.question)
    if not kind:
        return None
    key = "self_harm" if kind == "self_harm" else "emergency"
    return {**turn.reply(say(key, turn.language), "emergency"), "abstained": True, "emergency": True}


@handler(order=10)
async def small_talk(turn: Turn):
    text = normalize(turn.question)
    if text in GREETINGS | THANKS and turn.history and active_providers():
        answer, provider = await converse(turn.question, turn.language, turn.history)
        if answer:
            return turn.reply(answer, provider)
    if text in GREETINGS:
        return turn.reply(say("greeting", turn.language), "greeting")
    if text in THANKS:
        return turn.reply(say("thanks", turn.language), "greeting")
    return None


@handler(order=50)
async def app_help(turn: Turn):
    if has_word(turn.question, APP_PHRASES):
        return turn.reply(say("app_help", turn.language), "app_help")
    return None
