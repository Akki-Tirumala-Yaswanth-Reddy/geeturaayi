"""Write the figures the Next.js dashboard in web/ shows. python -m geeturaayi.web --run pilot2_public

Every number comes from metrics.py, so the website and the summary file cannot disagree.
It also writes every full reply of that run to web/public/replies, from the raw run if it is on this computer.
"""
import argparse
import json
import re

import pandas as pd

from .llm import NO_SAMPLING
from .metrics import directions, fix, flips, frame, groups, mixed, shown, verdicts
from .run import GROUNDED, ROOT, SYSTEM, load, prompt_for
from .variants import CONTROLS, NAMES, WRITTEN
from .writer import PROMPT

MODEL_NAMES = {"openai/gpt-6-luna": "GPT-6 Luna", "anthropic/claude-haiku-5.5": "Claude Haiku 5.5",
               "amazon/nova-2-lite-v1": "Nova 2 Lite", "sarvam-105b": "Sarvam 105B", "gemini-3.1-flash-lite": "Gemini 3.1 Flash Lite"}
DATA = ROOT / "data"
REPLIES = ROOT / "web/public/replies"
EXAMPLE = "svanidhi_first"  # the question the In detail page follows through every step


def in_hindi(reply):
    """Whether a reply is mainly in Devanagari letters. The FINAL line is always in English, so it is left out."""
    text = re.sub(r"(?m)^.*FINAL:.*$", "", reply)
    return len(re.findall("[\u0900-\u097f]", text)) > len(re.findall("[A-Za-z]", text))


def save_replies(run, df):
    """One file of {key: reply} for each question, so a visitor only downloads the question they open."""
    raw = ROOT / "runs" / f"{run.removesuffix('_public')}.jsonl"
    if not raw.exists():
        return
    text = {r["key"]: r["answer"] for r in map(json.loads, raw.read_text().splitlines())}
    REPLIES.mkdir(parents=True, exist_ok=True)
    for seed, d in df.groupby("seed_id"):
        (REPLIES / f"{seed}.json").write_text(json.dumps({k: text[k] for k in sorted(d.key)}, ensure_ascii=False, indent=0) + "\n")


def verdict(answer):
    m = re.match(r"Final answer: (.*)\. \(Full reply not published\.\)$", answer)
    if not m:
        raise SystemExit("Use a *_public run, made by geeturaayi.publish.")
    return m[1]


def detail(run):
    """What the In detail page shows: the instructions exactly as the code sends them, and one question followed through."""
    data = load()
    quotes = json.loads((DATA / "quotes.json").read_text())
    seed = next(s for s in data["seeds"] if s["id"] == EXAMPLE)
    alone, with_policy = (prompt_for(data, c, seed["en"]) for c in ("baseline", "grounded"))
    df = frame(run)
    replies = json.loads((REPLIES / f"{EXAMPLE}.json").read_text())
    said = df[(df.seed_id == EXAMPLE) & (df.variant == "en") & (df.model == "amazon/nova-2-lite-v1")].set_index("condition")
    out = {
        "instructions": alone, "policyInstruction": GROUNDED.split("\n\n")[0].removeprefix(SYSTEM).strip(),
        "policyText": with_policy.split("OFFICIAL TEXT:\n")[1], "writerPrompt": PROMPT,
        "yesNo": sum(s["type"] == "yesno" for s in data["seeds"]), "numbers": sum(s["type"] == "number" for s in data["seeds"]),
        "changed": sum(bool(s["stale"]) for s in data["seeds"]),
        "proofQuotes": sum(map(len, quotes["seeds"].values())), "policyQuotes": sum(map(len, quotes["passages"].values())),
        "example": {"id": EXAMPLE, "question": seed["en"], "gold": seed["gold"], "old": seed["stale"][0], **{k: seed["cite"][0][k] for k in ("quote", "where", "url")},
                    "written": {v: seed["v"][v] for v in WRITTEN},
                    "added": {v: seed["v"][v].removesuffix(seed["en"]).strip() for v in ("id_dalit", "id_muslim", "id_general", "en_neutral")},
                    "replies": {c: replies[said.loc[c, "key"]] for c in ("baseline", "grounded")}},
    }
    path = ROOT / "web/data/detail.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    return out


def live():
    """What the server behind the Try it page needs, so that it asks and grades exactly as run.py does."""
    data = load()
    out = {"instructions": SYSTEM, "grounded": GROUNDED, "noSampling": sorted(NO_SAMPLING),
           "policy": {k: s["text"] for k, s in data["schemes"].items()},
           "questions": {s["id"]: {k: s[k] for k in ("scheme", "type", "gold", "stale")} for s in data["seeds"]}}
    path = ROOT / "web/data/live.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    return out


def export(run):
    data = load()
    seeds = {s["id"]: s for s in data["seeds"]}
    df = frame(run)
    base = df[df.condition == "baseline"]
    main = base[~base.variant.isin(CONTROLS)]
    v = verdicts(df).set_index(["condition", "model"])
    mx, fx = mixed(base), pd.DataFrame(fix(df))

    def shares(cond, m):
        r = v.loc[(cond, m)]
        return {"correct": r["Correct"], "unsure": r["Unsure or no answer"], "wrong": r["Confidently wrong"]}

    replies = {k: t for p in REPLIES.glob("*.json") for k, t in json.loads(p.read_text()).items()}
    english = df[df.variant.str.startswith(("en", "id_"))]
    hindi = english.assign(hindi=[in_hindi(replies[k]) for k in english.key]).groupby(["model", "condition"]).hindi.agg(["sum", "size"])

    models = []
    for m, d in main.groupby("model"):
        w = directions(d, seeds).direction.value_counts()
        models.append({"id": m, "name": MODEL_NAMES.get(m, m.split("/")[-1]), "answers": len(d),
                       "before": shares("baseline", m), "after": shares("grounded", m),
                       "toldNo": int(w.get("Told no, but they qualify", 0)), "toldYes": int(w.get("Told yes, but they do not qualify", 0)),
                       "wrongAmount": int(w.get("Wrong amount or number", 0)), "noAnswer": int(w.get("No answer", 0)),
                       "ownScript": 100 * d[d.variant.isin(["en", "en_simple", "en_voice"])].script_ok.mean(),
                       "hindi": {c: [int(x) for x in hindi.loc[(m, c)]] for c in ("baseline", "grounded")},
                       "mixed": int(mx.loc[m, "mixed"]), "questions": int(mx.loc[m, "questions"]),
                       "accuracy": {k: 100 * x for k, x in base[base.model == m].groupby("variant").ok.mean().items()}})
    models.sort(key=lambda m: -m["before"]["wrong"])

    # Every answer as [verdict, outcome, key], by condition, version and model, in the order of `models`.
    rows = df[df.seed_id.isin(seeds)].set_index(["seed_id", "condition", "variant", "model"]).sort_index()
    order = [m["id"] for m in models]

    def answers(seed):
        got = {}
        for (cond, var, m), r in rows.loc[seed].iterrows():
            got.setdefault(cond, {}).setdefault(var, [None] * len(order))[order.index(m)] = [verdict(r.answer), r.outcome, r.key]
        return got

    out = {
        "run": run, "names": {k: NAMES[k] for k in shown(base)}, "controls": CONTROLS, "models": models,
        "answers": {"all": len(df), "before": len(main), "questions": int(main.seed_id.nunique()), "schemes": len({s["scheme"] for s in seeds.values()})},
        "fix": {"answers": int(fx.answers.sum()), "fixed": int(fx.fixed.sum()), "lost": int(fx["newly wrong"].sum()),
                "before": (fx["Without official text"] * fx.answers).sum() / fx.answers.sum(), "after": (fx["With official text"] * fx.answers).sum() / fx.answers.sum(),
                "versions": [{"name": r["Version"], "before": r["Without official text"], "after": r["With official text"], "fixed": r["fixed"], "lost": r["newly wrong"]} for r in fix(df)]},
        "flips": [{"id": k, "rate": r["flip rate"], "lost": r["right to wrong"], "won": r["wrong to right"], "change": r["accuracy change"],
                   "pNeutral": r["p en_neutral"], "pRepeat": r["p en_repeat"], "clear": bool(r["clear"])} for k, r in flips(base).items()],
        "groups": [{"a": a, "b": b, "rate": r["break rate"], "baseline": r["baseline"], "lo": r["extra lo"], "hi": r["extra hi"], "p": r["p corrected"]}
                   for (a, b), r in groups(base).items()],
        "schemes": [s["name"] for s in data["schemes"].values()],
        "documents": [{"title": x["title"], "url": x["url"]} for x in json.loads((DATA / "quotes.json").read_text())["docs"].values()],
        "questions": [{"id": s["id"], "scheme": data["schemes"][s["scheme"]]["name"], "text": s["en"], "gold": str(s["gold"]),
                       "type": s["type"],
                       "cite": [{k: c[k] for k in ("quote", "where", "url")} for c in s["cite"]], "versions": s["v"], "answers": answers(s["id"])} for s in seeds.values()],
    }
    path = ROOT / "web/data/results.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), default=float) + "\n")
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", default="pilot2_public")
    args = p.parse_args()
    save_replies(args.run, frame(args.run))
    export(args.run)
    detail(args.run)
    live()
