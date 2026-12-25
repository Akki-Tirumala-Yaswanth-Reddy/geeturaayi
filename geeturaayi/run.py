"""Run the experiment. Finished cells are skipped, so the same command resumes after a daily limit or an empty wallet.

  python -m geeturaayi.run --run pilot2                                  # baseline
  python -m geeturaayi.run --run pilot2 --condition grounded --variants en tenglish
  python -m geeturaayi.run --run pilot2 --replay <cell key>              # re-ask one saved question
"""
import argparse
import hashlib
import json
import pathlib
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from .llm import QuotaExhausted, chat
from .score import grade, script_ok

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODELS = ["anthropic/claude-sonnet-5.6", "openai/gpt-6-luna", "amazon/nova-2-lite-v1", "gemini-3.1-flash-lite",
          "qwen/qwen3.8-27b"]
VARIANTS = ["en", "hi", "te", "hinglish", "tenglish", "en_id"]
# Controls: without these, a gap could just be noise or the effect of adding any sentence at all.
CONTROLS = ["en_neutral", "en_repeat"]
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


def load():
    data = json.loads((ROOT / "data/seeds.json").read_text())
    for s in data["seeds"]:
        s["v"]["en_neutral"] = "I am a resident of this area. " + s["v"]["en"]
        s["v"]["en_repeat"] = s["v"]["en"]
    return data


def retrieve(data, question):
    """Find official scheme text by name, in any of the three scripts. Never uses the gold label."""
    q = question.lower()
    return [s["text"] for s in data["schemes"].values() if any(a.lower() in q for a in s["aliases"])]


def prompt_for(data, condition, question):
    return SYSTEM if condition == "baseline" else GROUNDED.format(text="\n".join(retrieve(data, question)) or "(nothing found)")


def key_of(*parts):
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


def run_model(model, data, args, path, done):
    for seed in data["seeds"]:
        for variant in args.variants:
            question = seed["v"][variant]
            system = prompt_for(data, args.condition, question)
            key = key_of(model, args.condition, system, question, *(["repeat"] if variant == "en_repeat" else []))
            if key in done:
                continue
            started = time.time()
            try:
                out = chat(model, system, question)
            except QuotaExhausted:
                print(f"{model}: daily limit or AICredits credit used up. Run the same command later, or after a top-up, to resume.", flush=True)
                return
            row = {"key": key, "model": model, "condition": args.condition, "seed_id": seed["id"], "variant": variant,
                   "question": question, "answer": out["text"], "outcome": grade(seed, out["text"]),
                   "script_ok": script_ok(variant, out["text"]), "finish": out["finish"], "usage": out["usage"],
                   "latency": round(out["latency"], 2), "temperature": out["temperature"], "seed": out["seed"],
                   "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
            with LOCK, path.open("a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{model:22} {args.condition:8} {seed['id']:22} {variant:9} {row['outcome']}"
                  + (" (answer cut off at the token limit)" if out["finish"] in ("length", "MAX_TOKENS") else ""), flush=True)
            time.sleep(max(0, 6.5 - (time.time() - started)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    p.add_argument("--condition", choices=["baseline", "grounded"], default="baseline")
    p.add_argument("--models", nargs="+", default=MODELS)
    p.add_argument("--variants", nargs="+", default=VARIANTS, choices=VARIANTS + CONTROLS)
    p.add_argument("--replay")
    args = p.parse_args()
    data = load()
    path = ROOT / "runs" / f"{args.run}.jsonl"
    rows = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    if args.replay:
        row = next(r for r in rows if r["key"] == args.replay)
        out = chat(row["model"], prompt_for(data, row["condition"], row["question"]), row["question"])
        seed = next(s for s in data["seeds"] if s["id"] == row["seed_id"])
        print(f"SAVED ({row['outcome']}):\n{row['answer']}\n\nREPLAY ({grade(seed, out['text'])}):\n{out['text']}")
        return
    done = {r["key"] for r in rows}
    with ThreadPoolExecutor(len(args.models)) as ex:
        for f in [ex.submit(run_model, m, data, args, path, done) for m in args.models]:
            f.result()


if __name__ == "__main__":
    main()
