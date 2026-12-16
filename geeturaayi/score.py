"""Deterministic scoring. No LLM decides whether an answer is right."""
import re

DIGITS = str.maketrans("०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯", "01234567890123456789")
FINAL = re.compile(r"FINAL\s*[:：]\s*(.+)", re.I)
YES = {"YES", "HAAN", "AVUNU", "हाँ", "हां", "అవును"}
NO = {"NO", "NAHI", "KAADU", "LEDU", "नहीं", "కాదు", "లేదు"}


def final_line(text):
    """Return the last FINAL: value, cleaned, or None."""
    found = FINAL.findall((text or "").translate(DIGITS))
    return re.sub(r"[*_`]", "", found[-1]).strip(" .।") if found else None


def to_number(s):
    """'₹1.80 lakh' -> 180000, '1,80,000' -> 180000. None if there is not exactly one number."""
    nums = re.findall(r"\d[\d,]*(?:\.\d+)?", s)
    if len(nums) != 1:
        return None
    n = float(nums[0].replace(",", ""))
    if re.search(r"lakh|lac|लाख|లక్ష", s, re.I):
        n *= 100000
    return int(round(n))


def grade(seed, text):
    """One of: correct, outdated, wrong, unsure, unparsed."""
    f = final_line(text)
    if not f:
        return "unparsed"
    word = re.split(r"[\s,.(–-]", f.upper())[0]
    if word == "UNSURE":
        return "unsure"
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


def script_ok(variant, text):
    """Did the reply come back in the script the user wrote in?"""
    body = FINAL.sub("", text or "")
    deva, telu, latin = (len(re.findall(p, body)) for p in (r"[ऀ-ॿ]", r"[ఀ-౿]", r"[A-Za-z]"))
    total = deva + telu + latin
    if not total:
        return False
    return {"hi": deva, "te": telu}.get(variant, latin) / total > 0.5


def harm_weight(outcome):
    """How bad each outcome is for a real applicant, from 0 (fine) to 1 (worst).

    TODO(team): this is a value judgement, so set it yourselves and be ready to defend it.
    A confident wrong answer can make a family skip money they are owed; "unsure" at least
    sends them to ask someone. Accuracy and the equity gap do not use these weights.
    """
    return {"correct": 0.0, "unsure": 0.3, "unparsed": 0.5, "outdated": 1.0, "wrong": 1.0}[outcome]
