"""Nearby pharmacy, hospital or clinic."""
from ... import geo
from ...rag.evidence import CATEGORIES, has_word
from ..core import Turn, handler
from ..messages import say, word

KIND_WORDS = {
    "pharmacy": ["pharmacy", "pharmacies", "medical store", "chemist", "drug store", "dawai ki dukaan",
                 "dawa ki dukan", "dawa khana", "فارمیسی", "میڈیکل اسٹور", "میڈیکل سٹور",
                 "फार्मेसी", "मेडिकल स्टोर", "दवाई की दुकान", "दवा की दुकान"],
    "hospital": ["hospital", "hospitaal", "haspatal", "aspatal", "اسپتال", "ہسپتال", "अस्पताल", "हॉस्पिटल"],
    "clinic": ["clinic", "کلینک", "क्लिनिक"],
}
FIND = [*CATEGORIES["nearby"], "find", "show", "where", "kahan", "dhoondo", "talash", "کہاں", "कहां", "ढूंढो"]


@handler(order=30)
async def nearby(turn: Turn):
    kind = next((k for k, words in KIND_WORDS.items() if has_word(turn.question, words)), None)
    if not kind or not has_word(turn.question, FIND):
        return None
    lang, label = turn.language, word(kind, turn.language)
    if (turn.lat is None or turn.lon is None) and not turn.city:
        return turn.reply(say("need_location", lang, kind=label), "nearby",
                          needs_location=True, place_kind=kind)
    try:
        found = await geo.nearby_places(kind, turn.lat, turn.lon, turn.city)
    except Exception:
        turn.log["failure_reason"] = "places_unavailable"
        return turn.reply(say("places_down", lang), "nearby", places=[], place_kind=kind)
    places, source = found.get("places", [])[:8], found.get("source", "OpenStreetMap")
    if places:
        near = places[0]
        text = say("places_found", lang, count=len(places), kind=label, source=source, name=near["name"],
                   km=near["distance_km"], far=say("places_far", lang) if near["distance_km"] > 15 else "")
    elif found.get("city_not_found"):
        text = say("city_unknown", lang, city=turn.city[:60])
    else:
        text = say("places_none", lang, kind=label)
    return turn.reply(text, "nearby", places=places, source=source, center=found.get("center"),
                      place_kind=kind)
