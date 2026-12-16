"""Write a copy of a run that is safe to share: verdicts stay, the models' own wording goes.

python -m geeturaayi.publish --run pilot1
"""
import argparse
import json

from .run import ROOT
from .score import final_line

KEEP = ["key", "model", "condition", "seed_id", "variant", "question", "outcome", "script_ok"]


def publish(run):
    out = ROOT / "runs" / f"{run}_public.jsonl"
    with out.open("w") as f:
        for r in map(json.loads, (ROOT / f"runs/{run}.jsonl").read_text().splitlines()):
            verdict = (final_line(r["answer"]) or "none given")[:40]
            row = {k: r[k] for k in KEEP} | {"answer": f"Final answer: {verdict}. (Full reply not published.)"}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    src = ROOT / f"runs/{run}_reasons.jsonl"
    if src.exists():
        with (ROOT / f"runs/{run}_public_reasons.jsonl").open("w") as f:
            for r in map(json.loads, src.read_text().splitlines()):
                f.write(json.dumps({k: r[k] for k in ("key", "judge", "false_claim", "stereotype")}) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    publish(p.parse_args().run)
