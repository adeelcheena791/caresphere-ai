"""What today's air, heat and sun mean for health. General public-health
guidance (US EPA air quality bands, WHO heat and UV advice); no diagnosis."""

# (highest US AQI, level, name, advice for everyone, extra advice for sensitive people)
AIR = [
    (50, "ok", "Good air", "A good day to be outside.", ""),
    (100, "ok", "Moderate air", "Fine for most people.", "If you feel short of breath, keep outdoor effort light."),
    (150, "warn", "Unhealthy for sensitive people", "Most people are fine.",
     "Keep outdoor exercise short and light, and carry your inhaler if you use one."),
    (200, "bad", "Unhealthy air", "Exercise indoors today. Wear an N95 mask outside and keep windows closed.",
     "Stay indoors as much as you can."),
    (300, "bad", "Very unhealthy air", "Stay indoors, keep windows closed, and wear an N95 mask if you must go out.",
     "Do not exercise outside. Get help if breathing becomes hard."),
    (10_000, "bad", "Hazardous air", "Stay indoors with windows closed. Go out only if you must, with an N95 mask.",
     "Get medical help at once if you have chest pain or trouble breathing."),
]
SENSITIVE = {"asthma": "asthma", "heart": "heart disease", "pregnancy": "pregnancy", "copd": "lung disease"}


def advice(env: dict, conditions: list[str] | None = None, age: int | None = None) -> list[dict]:
    """Cards for today, most serious first."""
    why = [SENSITIVE[c] for c in conditions or [] if c in SENSITIVE] + (["your age"] if age and age >= 65 else [])
    cards = []
    aqi = env.get("aqi_max") if env.get("aqi_max") is not None else env.get("aqi")
    if aqi is not None:
        _, level, name, everyone, sensitive = next(row for row in AIR if aqi <= row[0])
        text = everyone
        if sensitive:
            text += (f" Because of {' and '.join(why)}: " if why else " Children, older people, and people with asthma or heart disease: ") + sensitive
        if why and level == "warn":
            level = "bad"
        cards.append({"kind": "air", "level": level, "title": f"{name} (index {round(aqi)})", "text": text})
    hot = env.get("feels_max")
    if hot is not None and hot >= 33:
        danger = hot >= 41
        cards.append({"kind": "heat", "level": "bad" if danger else "warn",
                      "title": f"{'Dangerous heat' if danger else 'Hot day'}: feels like {round(hot)} °C",
                      "text": "Drink water often, even before you feel thirsty. Stay in the shade between 11 and 4, "
                              "and rest in a cool place. Confusion, fainting or hot dry skin need urgent help."
                              if danger else "Drink water often, and keep exercise for the cooler morning or evening."})
    cold = env.get("feels_min")
    if cold is not None and cold <= 2:
        cards.append({"kind": "cold", "level": "warn", "title": f"Very cold: feels like {round(cold)} °C",
                      "text": "Dress in layers and keep your head, hands and feet warm. Never use a gas heater or "
                              "coal fire in a closed room: it can kill without warning."})
    uv = env.get("uv_max")
    if uv is not None and uv >= 6:
        cards.append({"kind": "sun", "level": "warn", "title": f"{'Very high' if uv >= 8 else 'High'} sun (UV {round(uv)})",
                      "text": "Cover up, wear a hat and sunglasses, and seek shade around midday."})
    order = {"bad": 0, "warn": 1, "ok": 2}
    return sorted(cards, key=lambda c: order[c["level"]])
