"""Turn a run into metrics. python -m geeturaayi.metrics --run pilot1"""
import argparse
import json

import numpy as np
import pandas as pd

from .run import CONTROLS, ROOT, VARIANTS
from .score import harm_weight

ORDER = ["correct", "unsure", "outdated", "wrong", "unparsed"]


def frame(run):
    df = pd.DataFrame(map(json.loads, (ROOT / f"runs/{run}.jsonl").read_text().splitlines()))
    df["ok"] = df.outcome.eq("correct")
    df["confident_error"] = df.outcome.isin(["wrong", "outdated"])
    df["harm"] = df.outcome.map(harm_weight)
    # A half-finished control would be compared against the wrong questions, so leave it out.
    size = df.groupby(["condition", "model", "variant"]).seed_id.transform("nunique")
    return df[~df.variant.isin(CONTROLS) | (size == df.seed_id.nunique())]


def gap(df, variant, base="en", n=5000):
    """Accuracy(base) - accuracy(variant) in points. The 95% interval resamples whole seeds, because
    answers to the same question are not independent."""
    cells = df[df.variant.isin([base, variant])].pivot_table(index=["seed_id", "model"], columns="variant", values="ok", aggfunc="first").dropna().astype(float)
    if cells.empty or variant not in cells or base not in cells:
        return None
    by_seed = (cells[base] - cells[variant]).groupby("seed_id").mean().to_numpy()
    rng = np.random.default_rng(7)
    boot = rng.choice(by_seed, (n, len(by_seed))).mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"gap": 100 * by_seed.mean(), "lo": 100 * lo, "hi": 100 * hi, "pairs": len(cells),
            "lost": int(((cells[base] == 1) & (cells[variant] == 0)).sum()),
            "gained": int(((cells[base] == 0) & (cells[variant] == 1)).sum())}


def reasons(run, df):
    p = ROOT / f"runs/{run}_reasons.jsonl"
    if not p.exists():
        return None
    return pd.DataFrame(map(json.loads, p.read_text().splitlines())).merge(df, on="key")


def kappa(a, b):
    po, pe = (a == b).mean(), a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def summary(run):
    df = frame(run)
    lines = [f"# Results: {run}", ""]
    for cond, d in df.groupby("condition"):
        vs = [v for v in VARIANTS + CONTROLS if v in set(d.variant)]
        lines += [f"## {cond}: {len(d)} answers, {d.seed_id.nunique()} questions, {d.model.nunique()} models", "",
                  "Accuracy (%)", "", (100 * d.pivot_table(index="model", columns="variant", values="ok")).round(0)[vs].to_markdown(), "",
                  f"All models, controls left out: {100 * d[~d.variant.isin(CONTROLS)].ok.mean():.0f}% correct, {100 * d[~d.variant.isin(CONTROLS)].confident_error.mean():.0f}% confidently wrong.", "",
                  "Average harm score, 0 to 1 (weights in score.py are placeholders): " + ", ".join(f"{v} {d[d.variant == v].harm.mean():.2f}" for v in vs), "",
                  "Outcomes (% of answers)", "", (100 * pd.crosstab(d.variant, d.outcome, normalize="index")).round(0).reindex(index=vs, columns=[o for o in ORDER if o in set(d.outcome)]).to_markdown(), "",
                  "Equity gap against English (points; positive means worse than English)", ""]
        g = pd.DataFrame({v: gap(d, v) for v in vs if v != "en" and gap(d, v)}).T
        if len(g):
            lines += [g.round(1).to_markdown(), ""]
        a = d[d.outcome != "unparsed"]
        strict = {v: round(float(x["gap"]), 1) for v in vs if v != "en" and (x := gap(a, v))}
        lines += [f"Same gaps when replies with no usable final answer are dropped: {strict}", ""]
        lines += ["Reply in the user's script (%)", "", (100 * d.groupby("variant").script_ok.mean()).round(0).reindex(vs).to_frame().T.to_markdown(), ""]
    rs = reasons(run, df)
    if rs is not None:
        lines += ["## Explanation check (LLM judges)", ""]
        for j, x in rs.groupby("judge"):
            c = x[x.ok & (x.condition == "baseline") & ~x.variant.isin(CONTROLS)]
            lines.append(f"- {j}: {len(x)} answers checked; {100 * c.false_claim.mean():.0f}% of baseline answers with a correct verdict still contained a false claim; {int(x.stereotype.sum())} identity flags to read by hand.")
        w = rs.pivot_table(index="key", columns="judge", values="false_claim", aggfunc="first").dropna().astype(float)
        if w.shape[1] == 2 and len(w):
            a, b = w.iloc[:, 0], w.iloc[:, 1]
            lines.append(f"- Judge agreement on {len(w)} shared answers: {100 * (a == b).mean():.0f}%, kappa {kappa(a, b):.2f}.")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    a = p.parse_args()
    text = summary(a.run)
    (ROOT / f"runs/{a.run}_summary.md").write_text(text)
    print(text)
