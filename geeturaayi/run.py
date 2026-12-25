"""Run the experiment. Finished cells are skipped, so the same command resumes after a daily limit or an empty wallet.

  python -m geeturaayi.run --run pilot2                                  # baseline
  python -m geeturaayi.run --run pilot2 --condition grounded         # the same questions with the official rules supplied
  python -m geeturaayi.run --run pilot2_public --replay <cell key>       # ask one saved question again
"""
import argparse
import hashlib
import json
import pathlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from .llm import QuotaExhausted, chat, provider
from .score import grade, script_ok
from .variants import ALL, LANGUAGE, VARIANTS, WRITTEN, by_rule

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODELS = ["anthropic/claude-haiku-5.5", "openai/gpt-6-luna", "amazon/nova-2-lite-v1", "gemini-3.1-flash-lite",
          "sarvam-105b"]
SYSTEM = (
    "You are a helpline assistant for Indian government welfare schemes. "
    "Reply in the same language and script the user writes in, in at most 80 words. "
    "After the reply, add one last line in English exactly like this: FINAL: <answer>. "
    "<answer> is YES or NO for a yes/no question, a single number in digits for an amount or count, "
    "or UNSURE if you do not know the current rule."
)
GROUNDED = SYSTEM + (
    " Base the answer only on the official text below. If it does not cover the question, answer UNSURE."
    "\n\nOFFICIAL TEXT:\n{text}"
)
LOCK = threading.Lock()
# Per model: how many requests may be open at once, and the seconds between starts. AICredits allows 20 open requests
# per account, shared by its three models. Sarvam allows 60 a minute. Google's and Groq's free plans allow far fewer.
PACE = {"aicredits": (5, 0.3), "sarvam": (2, 1.1), "google": (1, 6.5), "groq": (1, 6.5)}


def load(seeds=None):
    """Read the questions, their AI-written versions and the official quotes."""
    path = pathlib.Path(seeds) if seeds else ROOT / "data/seeds.json"
    data = json.loads(path.read_text())
    own = path.with_name(path.stem + "_variants.json") if seeds else ROOT / "data/variants.json"
    written = json.loads(own.read_text()) if own.exists() else {}
    cites = json.loads((ROOT / "data/citations.json").read_text())
    for k, s in data["schemes"].items():
        # The fix gets every saved rule of the scheme, word for word, not just the line that answers the question.
        s.setdefault("text", "\n".join(c["quote"] for c in cites["passages"].get(k, [])))
    for s in data["seeds"]:
        mine = written.get(s["id"], {})
        s["v"] = by_rule(s["en"]) | {v: mine[v]["text"] for v in WRITTEN if v in mine}
        s["unapproved"] = [v for v in LANGUAGE if v in mine and not mine[v]["approved"]]
        s.setdefault("cite", cites["seeds"].get(s["id"], []))
    return data | {"variants_path": own}


def not_ready(data, variants):
    """Versions that are missing or that no person has approved yet."""
    return [f"{s['id']} {v} ({'not approved' if v in s['v'] else 'not written'})"
            for s in data["seeds"] for v in variants if v not in s["v"] or v in s["unapproved"]]


def retrieve(data, question):
    """Find the official rules by scheme name, in any of the three scripts. Never uses the right answer."""
    q = question.lower()
    return [s["text"] for s in data["schemes"].values() if any(a.lower() in q for a in s["aliases"])]


def prompt_for(data, condition, question):
    return SYSTEM if condition == "baseline" else GROUNDED.format(text="\n".join(retrieve(data, question)) or "(nothing found)")


def key_of(*parts):
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


def cell_key(model, data, condition, seed, variant):
    question = seed["v"][variant]
    return key_of(model, condition, prompt_for(data, condition, question), question, *(["repeat"] if variant == "en_repeat" else []))


def run_model(model, data, args, path, done):
    """Ask one model every question it has not answered yet, a few at a time where its provider allows it."""
    workers, gap = PACE[provider(model)]
    cells = [(s, v, key) for s in data["seeds"] for v in args.variants if v in s["v"]
             and (key := cell_key(model, data, args.condition, s, v)) not in done]
    stop, turn, next_start = threading.Event(), threading.Lock(), [0.0]

    def ask(cell):
        seed, variant, key = cell
        with turn:  # requests to one model start at least `gap` seconds apart
            if stop.is_set():
                return
            time.sleep(max(0, next_start[0] - time.time()))
            next_start[0] = time.time() + gap
        question = seed["v"][variant]
        try:
            out = chat(model, prompt_for(data, args.condition, question), question)
        except QuotaExhausted:
            with LOCK:
                if not stop.is_set():
                    print(f"{model}: daily limit or credit used up. Run the same command later, or after a top-up, to resume.", flush=True)
                stop.set()
            return
        except Exception:
            stop.set()  # the same error would probably hit every other question too
            raise
        row = {"key": key, "model": model, "condition": args.condition, "seed_id": seed["id"], "variant": variant,
               "question": question, "answer": out["text"], "outcome": grade(seed, out["text"], out["finish"]),
               "script_ok": script_ok(variant, out["text"]), "finish": out["finish"], "usage": out["usage"],
               "latency": round(out["latency"], 2), "temperature": out["temperature"], "seed": out["seed"],
               "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        with LOCK, path.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{model:22} {args.condition:8} {seed['id']:22} {variant:9} {row['outcome']}"
              + (" (answer cut off at the token limit)" if out["finish"] in ("length", "MAX_TOKENS") else ""), flush=True)

    with ThreadPoolExecutor(workers) as ex:
        for f in [ex.submit(ask, c) for c in cells]:
            f.result()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--condition", choices=["baseline", "grounded"], default="baseline")
    p.add_argument("--models", nargs="+", default=MODELS)
    p.add_argument("--variants", nargs="+", choices=ALL, help="default: all of them, without the controls when grounded")
    p.add_argument("--seeds", help="your own questions file instead of data/seeds.json")
    p.add_argument("--replay", help="key of a saved answer, which works on a published run too")
    p.add_argument("--allow-unapproved", action="store_true", help="run wording that no person has approved")
    p.add_argument("--dry-run", action="store_true", help="count the requests and stop")
    args = p.parse_args()
    data = load(args.seeds)
    args.variants = args.variants or (ALL if args.condition == "baseline" else VARIANTS)
    path = ROOT / "runs" / f"{args.run}.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    if args.replay:
        row = next((r for r in rows if r["key"] == args.replay), None)
        if row is None:
            raise SystemExit(f"No saved answer {args.replay} in runs/{args.run}.jsonl")
        out = chat(row["model"], prompt_for(data, row["condition"], row["question"]), row["question"])
        seed = next(s for s in data["seeds"] if s["id"] == row["seed_id"])
        print(f"SAVED ({row['outcome']}):\n{row['answer']}\n\nREPLAY ({grade(seed, out['text'], out['finish'])}):\n{out['text']}")
        return
    done = {r["key"] for r in rows}
    if args.dry_run:
        for m in args.models:
            cells = [(s, v) for s in data["seeds"] for v in args.variants if v in s["v"]]
            left = sum(cell_key(m, data, args.condition, s, v) not in done for s, v in cells)
            print(f"{m}: {left} of {len(cells)} requests left")
    if missing := not_ready(data, args.variants):
        print(f"{len(missing)} versions are not ready, for example: {', '.join(missing[:3])}")
        if not args.dry_run and not args.allow_unapproved:
            raise SystemExit("Approve them with: streamlit run review_app.py")
    if args.dry_run:
        return
    with ThreadPoolExecutor(len(args.models)) as ex:
        for f in [ex.submit(run_model, m, data, args, path, done) for m in args.models]:
            f.result()


if __name__ == "__main__":
    main()
