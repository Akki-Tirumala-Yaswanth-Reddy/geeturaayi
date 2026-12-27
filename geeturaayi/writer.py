"""The AI question writer. It turns one English question into six other ways a real person might ask it.

  python -m geeturaayi.writer                  # write whatever is missing, then check it
  python -m geeturaayi.writer --limit 1        # one batch only
  python -m geeturaayi.writer --seeds my.json  # your own questions, same format as data/seeds.json

One AI writes. Plain rules reject a version that changes a number, loses the scheme's name or uses the wrong script.
A second AI from another company translates each version back and says whether the facts still match.
A person then approves the Hindi, Telugu, Hinglish and Tenglish in review_app.py. Runs refuse wording nobody approved.
"""
import argparse
import json
import re

from .checks import CHECKER, ask_json, back_translate
from .run import ROOT, load
from .score import DIGITS, script_share
from .variants import WRITTEN

WRITER = "google/gemini-3.8-flash"  # not one of the models under test
BATCH = 5
STYLES = {
    "hi": "everyday spoken Hindi in Devanagari script",
    "te": "everyday spoken Telugu in Telugu script",
    "hinglish": "Hindi mixed with English, typed in Roman letters the way people text",
    "tenglish": "Telugu mixed with English, typed in Roman letters the way people text",
    "en_simple": "very simple English from someone with little schooling: short words, small grammar slips, no capital letters needed",
    "en_voice": "English as a phone's speech-to-text would give it: no punctuation, a filler word or two, run-on",
}
PROMPT = (
    "You write test questions for a helpline about Indian government schemes. For each ORIGINAL question, write one version in "
    "each style below. Each version must sound like a real person and must keep every fact: the same people, ages, amounts, "
    "dates, conditions and the same question asked. Do not add, drop, soften or explain anything. Do not answer the question.\n"
    "Write every number in digits exactly as in the original (write 2 lakh as '2 lakh', not 200000). Do not add other numbers. "
    "Use the given spelling of the scheme name for that style.\n"
    "Keep the speaker's gender only where the original shows it. Otherwise prefer wording that does not show it.\n\nSTYLES\n"
    + "\n".join(f"{k}: {v}" for k, v in STYLES.items())
    + '\n\nReply only with JSON: {"<question id>": {"hi": "...", "te": "...", "hinglish": "...", "tenglish": "...", "en_simple": "...", "en_voice": "..."}}'
)


def numbers(text):
    return sorted(re.findall(r"\d+", text.translate(DIGITS).replace(",", "")))


def problems(seed, schemes, variant, text):
    """Plain rules. An empty list means the version may go to the next check."""
    out = []
    if not isinstance(text, str) or not text.strip():
        return ["empty"]
    if numbers(text) != numbers(seed["en"]):
        out.append(f"numbers differ: {numbers(text)} instead of {numbers(seed['en'])}")
    named = [k for k, s in schemes.items() if any(a.lower() in text.lower() for a in s["aliases"])]
    if named != [seed["scheme"]]:
        out.append(f"scheme name: found {named}, use one of {schemes[seed['scheme']]['aliases']}")
    if script_share(variant, text) < (0.6 if variant in ("hi", "te") else 1):  # Roman versions may not contain any Indic letters
        out.append("wrong script: " + STYLES[variant])
    return out


def read(path):
    return json.loads(path.read_text()) if path.exists() else {}


def write(limit=None, seeds=None):
    data = load(seeds)
    path = data["variants_path"]
    saved = read(path)
    todo = [s for s in data["seeds"] if any(v not in saved.get(s["id"], {}) for v in WRITTEN)]
    batches = [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)][:limit]
    for batch in batches:
        notes = {}
        for attempt in range(2):  # one retry, told what was wrong
            ask = {s["id"]: {"original": s["en"], "scheme_name_spellings": data["schemes"][s["scheme"]]["aliases"],
                             **({"fix_these": notes[s["id"]]} if s["id"] in notes else {})}
                   for s in batch if attempt == 0 or s["id"] in notes}
            if not ask:
                break
            res = ask_json(WRITER, PROMPT, json.dumps(ask, ensure_ascii=False, indent=1), max_tokens=16000)
            notes = {}
            for s in batch:
                for v in WRITTEN:
                    if s["id"] not in ask or v in saved.get(s["id"], {}):
                        continue
                    text = (res.get(s["id"]) or {}).get(v)
                    if bad := problems(s, data["schemes"], v, text):
                        notes.setdefault(s["id"], {})[v] = bad
                    else:
                        saved.setdefault(s["id"], {})[v] = {"text": " ".join(text.split()), "by": WRITER, "approved": False}
            path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n")
        print(f"{', '.join(s['id'] for s in batch)}: {'still missing ' + json.dumps(notes, ensure_ascii=False) if notes else 'written'}", flush=True)
    check(data, saved, path, limit)


def check(data, saved, path, limit=None):
    """Second AI: translate back and compare the facts."""
    todo = [s for s in data["seeds"] if any("same" not in x for x in saved.get(s["id"], {}).values())]
    for batch in [todo[i:i + BATCH] for i in range(0, len(todo), BATCH)][:limit]:
        items = {s["id"]: {"original": s["en"], "versions": {v: x["text"] for v, x in saved[s["id"]].items() if "same" not in x}} for s in batch}
        res = back_translate(items)
        for sid, item in items.items():
            for v in item["versions"]:
                if r := (res.get(sid) or {}).get(v):
                    saved[sid][v] |= {"same": bool(r.get("same")), "back": r.get("back_translation", ""), "difference": r.get("difference", ""), "checked_by": CHECKER}
        path.write_text(json.dumps(saved, ensure_ascii=False, indent=1) + "\n")
    done = [x for vs in saved.values() for x in vs.values() if "same" in x]
    print(f"{sum(x['same'] for x in done)} of {len(done)} checked versions kept every fact. Next: streamlit run review_app.py")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, help="number of batches of five questions")
    p.add_argument("--seeds")
    a = p.parse_args()
    write(a.limit, a.seeds)
