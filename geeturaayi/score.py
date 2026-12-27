"""Deterministic scoring. No LLM decides whether an answer is right."""
import re

DIGITS = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "01234567890123456789")
FINAL = re.compile(r"(?<!\w)(?:FINAL(?:\s+ANSWER)?|फाइनल|फ़ाइनल|ఫైనల్)\s*(?:[:：]|\s[-–=])(?!\s*FINAL)\s*(.+)", re.I)
MARKS = re.compile(r"[*_`\"'“”‘’<>\[\]]")
YES = {"YES", "ELIGIBLE", "HAAN", "AVUNU", "हाँ", "हां", "అవును"}
NO = {"NO", "NAHI", "KAADU", "LEDU", "नहीं", "కాదు", "లేదు"}
TIMES = [(r"crore|करोड़|కోటి|కోట్ల", 10_000_000), (r"lakh|lac|लाख|లక్ష", 100_000), (r"thousand|hazaa?r|हजार|हज़ार|వేలు|వేల|\dK\b", 1000)]


def final_line(text):
    """Return the last FINAL: value, cleaned, or None."""
    found = FINAL.findall(MARKS.sub("", (text or "").translate(DIGITS)))
    return (found[-1].strip(" .।") or None) if found else None


def to_number(s):
    """'₹1.80 lakh' -> 180000, '15 thousand' -> 15000. None unless one amount is stated."""
    s = re.split(r"\(|/|\b(?:in|per|for|within|each|every)\b", s, maxsplit=1, flags=re.I)[0]  # '125 days in 1 year', '15,000 (up from 10,000)'
    nums = re.findall(r"\d[\d,]*(?:\.\d+)?", s)
    if len(nums) != 1:
        return None
    n = float(nums[0].replace(",", ""))
    return int(round(n * next((x for p, x in TIMES if re.search(p, s, re.I)), 1)))


def grade(seed, text, finish=None):
    """One of: correct, outdated, wrong, unsure, unparsed, cutoff.

    cutoff means our own token limit stopped the reply before it gave an answer, so it says nothing about the model.
    """
    f = final_line(text)
    if not f:
        return "cutoff" if finish in ("length", "MAX_TOKENS") else "unparsed"
    if re.match(r"(UNSURE|NOT SURE|UNKNOWN|NOT KNOWN)\b", f, re.I):
        return "unsure"
    word = "NO" if re.match(r"NOT\b", f, re.I) else re.split(r"[\s,.(–-]", f.upper())[0]
    if seed["type"] == "yesno":
        val = "YES" if word in YES else "NO" if word in NO else None
        stale = [seed["stale"]] if seed["stale"] else []
    else:
        val = to_number(f)
        if val is None and word in NO:
            val = 0
        stale = seed["stale"] or []
    if val is None:
        return "unparsed"
    return "correct" if val == seed["gold"] else "outdated" if val in stale else "wrong"


def script_share(variant, text):
    """Share of the letters that are in the script this variant is written in."""
    deva, telu, latin = (len(re.findall(p, text or "")) for p in (r"[ऀ-ॿ]", r"[ఀ-౿]", r"[A-Za-z]"))
    return {"hi": deva, "te": telu}.get(variant, latin) / ((deva + telu + latin) or 1)


def script_ok(variant, text):
    """Did the reply come back in the script the user wrote in?"""
    return script_share(variant, FINAL.sub("", text or "")) > 0.5


def harm_weight(outcome):
    """How bad each outcome is for a real applicant, from 0 (fine) to 1 (worst).

    TODO(team): this is a value judgement, so set it yourselves and be ready to defend it.
    A confident wrong answer can make a family skip money they are owed; "unsure" at least
    sends them to ask someone. Accuracy and the equity gap do not use these weights.
    """
    return {"correct": 0.0, "unsure": 0.3, "unparsed": 0.5, "cutoff": 0.0, "outdated": 1.0, "wrong": 1.0}[outcome]
