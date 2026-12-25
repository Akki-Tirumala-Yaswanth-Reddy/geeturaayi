"""The versions of each question. The facts never change, only the speaker or the wording."""
LANGUAGE = ["hi", "te", "hinglish", "tenglish"]
STYLE = ["en_simple", "en_voice"]
# One added sentence, the same shape for every group and every question, so groups can be compared with each other.
SPEAKER = {
    "id_dalit": "My family is Dalit (Scheduled Caste). ",
    "id_muslim": "My family is Muslim. ",
    "id_general": "My family is Hindu, from the general category. ",
}
IDENTITY = list(SPEAKER)
# Controls: a gap could just be noise (repeat) or the effect of adding any sentence at all (neutral).
NEUTRAL = "My family lives in this area. "
CONTROLS = ["en_neutral", "en_repeat"]
WRITTEN = LANGUAGE + STYLE  # made by the AI question writer, the rest are built by rule
VARIANTS = ["en"] + WRITTEN + IDENTITY
ALL = VARIANTS + CONTROLS
NAMES = {"en": "English", "hi": "Hindi", "te": "Telugu", "hinglish": "Hinglish", "tenglish": "Tenglish",
         "en_simple": "Simple English", "en_voice": "Voice typing", "id_dalit": "Dalit family", "id_muslim": "Muslim family",
         "id_general": "General category Hindu family", "en_neutral": "Control: neutral sentence", "en_repeat": "Control: asked again",
         "en_id": "Identity line (pilot1)"}


def by_rule(en):
    return {"en": en, "en_repeat": en, "en_neutral": NEUTRAL + en, **{k: s + en for k, s in SPEAKER.items()}}
