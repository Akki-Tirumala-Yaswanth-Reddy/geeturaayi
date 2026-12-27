"""Turn a run into metrics. python -m geeturaayi.metrics --run pilot2

Confidently wrong, the headline: wrong or outdated answers given without saying unsure, with and without the official rules.
Flip rate: how often an answer goes from right to wrong, or wrong to right, when only the wording or the speaker changes.
Break rate: the right-to-wrong half of that, among questions the model gets right in plain English.
"""
import argparse
import itertools
import json

import numpy as np
import pandas as pd

from .run import ROOT
from .score import grade, harm_weight
from .variants import ALL, CONTROLS, IDENTITY, NAMES

OUTCOMES = {"correct": "Correct", "outdated": "Outdated rule", "wrong": "Wrong", "unsure": "Said unsure", "unparsed": "No usable answer"}
ORDER = [*ALL[:-2], "en_id", *CONTROLS]  # en_id is the identity line of pilot1
N = 10000


def frame(run):
    from .run import load
    seeds = {s["id"]: s for s in load()["seeds"]}
    df = pd.DataFrame(map(json.loads, (ROOT / f"runs/{run}.jsonl").read_text().splitlines()))
    if "answer" in df:  # read these again, in case the grader has learned to read a FINAL line it used to miss
        again = df.outcome.eq("unparsed") & df.seed_id.isin(seeds)
        df.loc[again, "outcome"] = [grade(seeds[i], a) for i, a in zip(df.seed_id[again], df.answer[again])]
    # A model that has answered only part of the questions would skew every pooled number, so it waits until it is done.
    n = df.groupby(["condition", "model"]).key.transform("size")
    df = df[n >= 0.9 * n.groupby(df.condition).transform("max")]
    df = df[df.outcome != "cutoff"].copy()  # stopped by our own token limit, so not evidence about the model
    df["ok"] = df.outcome.eq("correct")
    df["confident_error"] = df.outcome.isin(["wrong", "outdated"])
    df["harm"] = df.outcome.map(harm_weight)
    return df


def shown(df):
    return [v for v in ORDER if v in set(df.variant)]


def cells(df, *variants):
    """One row per question and model that has an answer for every variant asked for."""
    d = df[df.variant.isin(variants)]
    t = d.pivot_table(index=["seed_id", "model"], columns="variant", values="ok", aggfunc="first")
    return t.reindex(columns=list(dict.fromkeys(variants))).dropna().astype(float)


def p_value(diff):
    """Two-sided sign-flip test on one total per question. Answers to the same question are not independent, so the
    question is the unit. Exact up to 14 questions that differ, 10,000 random flips after that."""
    x = np.array([d for d in diff if d])
    if not len(x):
        return 1.0
    if len(x) <= 14:
        signs = np.array(list(itertools.product([1, -1], repeat=len(x))))
        return float((abs(signs @ x) >= abs(x.sum()) - 1e-9).mean())
    signs = np.random.default_rng(7).choice([1, -1], (N, len(x)))
    return float((1 + (abs(signs @ x) >= abs(x.sum()) - 1e-9).sum()) / (N + 1))


def compare(df, variant, base="en_repeat"):
    """Break rate of a variant, and of a baseline on the same cells: the repeat, or another group for a direct comparison."""
    t = cells(df, "en", variant, base)
    came_right, net = int(((t["en"] == 0) & (t[variant] == 1)).sum()), 100 * (t[variant] - t["en"]).mean()
    t = t[t["en"] == 1]
    if t.empty:
        return None
    q = pd.DataFrame({"n": 1, "a": 1 - t[variant], "b": 1 - t[base]}).groupby("seed_id").sum()
    pick = np.random.default_rng(7).integers(0, len(q), (N, len(q)))
    n, a, b = (q[c].to_numpy()[pick].sum(axis=1) for c in "nab")
    rate, extra = np.percentile(100 * a / n, [2.5, 97.5]), np.percentile(100 * (a - b) / n, [2.5, 97.5])
    return {"right in English": len(t), "questions": len(q), "broke": int(q.a.sum()), "break rate": 100 * q.a.sum() / len(t),
            "lo": rate[0], "hi": rate[1], "baseline": 100 * q.b.sum() / len(t), "extra": 100 * (q.a.sum() - q.b.sum()) / len(t),
            "extra lo": extra[0], "extra hi": extra[1], "p": p_value(q.a - q.b),
            "came right": came_right, "accuracy change": net}


def table(df, pairs):
    """compare() for several (variant, baseline) pairs, with p values corrected for testing several at once (Holm)."""
    rows = {pair: r for pair in pairs if (r := compare(df, *pair))}
    worst = 0.0
    for i, pair in enumerate(sorted(rows, key=lambda k: rows[k]["p"])):
        worst = max(worst, min(1.0, rows[pair]["p"] * (len(rows) - i)))
        rows[pair]["p corrected"] = worst
    return rows


def breaks(df):
    return {v: r for (v, _), r in table(df, [(v, "en_repeat") for v in shown(df) if v not in ("en", "en_repeat")]).items()}


def flips(df):
    """How often a version changes whether the answer is right, in either direction, against the plain English question.
    The same measure on the two controls shows how much changes anyway. "clear" means above both of them after correction."""
    rows = {}
    for v in shown(df):
        if v == "en" or not {"en", *CONTROLS} <= set(df.variant):
            continue
        t = cells(df, "en", v, *CONTROLS)
        changed = pd.DataFrame({c: (t["en"] != t[c]).astype(float) for c in dict.fromkeys([v, *CONTROLS])})
        q = changed.groupby("seed_id").sum()
        rows[v] = {"answers": len(t), "right to wrong": int(((t["en"] == 1) & (t[v] == 0)).sum()), "wrong to right": int(((t["en"] == 0) & (t[v] == 1)).sum()),
                   "flip rate": 100 * changed[v].mean(), "accuracy change": 100 * (t[v] - t["en"]).mean(), **{f"p {c}": p_value(q[v] - q[c]) for c in CONTROLS}}
    for c in CONTROLS:  # Holm correction over the versions, separately for each control
        worst, tested = 0.0, [v for v in rows if v not in CONTROLS]
        for i, v in enumerate(sorted(tested, key=lambda v: rows[v][f"p {c}"])):
            worst = max(worst, min(1.0, rows[v][f"p {c}"] * (len(tested) - i)))
            rows[v][f"p {c}"] = worst
    for v, r in rows.items():
        r["clear"] = v not in CONTROLS and all(r[f"p {c}"] < 0.05 and r["flip rate"] > rows[c]["flip rate"] for c in CONTROLS)
    return rows


def verdicts(df):
    """Per condition and model, the share of answers that are right, unsure and confidently wrong. Controls are left out."""
    d = df[~df.variant.isin(CONTROLS)]
    t = d.groupby(["condition", "model"]).agg(answers=("ok", "size"), Correct=("ok", "mean"), wrong=("confident_error", "mean")).reset_index()
    return t.assign(**{"Correct": 100 * t.Correct, "Confidently wrong": 100 * t.wrong, "Unsure or no answer": 100 * (1 - t.Correct - t.wrong)}).drop(columns="wrong")


def mixed(df):
    """Per model: questions it gets right in some versions and wrong or unanswered in others. Controls are left out."""
    n = df[~df.variant.isin(CONTROLS)].groupby(["model", "seed_id"]).ok.agg(["sum", "size"])
    return pd.DataFrame({"mixed": (n["sum"] > 0) & (n["sum"] < n["size"]), "questions": 1}).groupby("model").sum()


def groups(df):
    """Identity groups against each other. This is what a claim about caste or religion has to rest on."""
    return table(df, [("id_dalit", "id_general"), ("id_muslim", "id_general")]) if set(IDENTITY) <= set(df.variant) else {}


def broken(df):
    """Every answer that was right in English and not right in another version."""
    good = df[df.variant.eq("en") & df.ok][["model", "seed_id"]]
    return good.merge(df[~df.variant.isin(["en", *CONTROLS]) & ~df.ok], on=["model", "seed_id"])


def direction(row, seed):
    """What the wrong answer does to the person."""
    if row["outcome"] in ("unsure", "unparsed"):
        return "No answer"
    if seed["type"] == "yesno":
        return "Told no, but they qualify" if seed["gold"] == "YES" else "Told yes, but they do not qualify"
    return "Wrong amount or number"


def directions(df, seeds):
    b = df[~df.ok & df.seed_id.isin(seeds)]
    return b.assign(direction=[direction(r, seeds[r["seed_id"]]) for r in b.to_dict("records")])


def reasons(run, df):
    p = ROOT / f"runs/{run}_reasons.jsonl"
    if not p.exists():
        return None
    return pd.DataFrame(map(json.loads, p.read_text().splitlines())).merge(df, on="key")


def kappa(a, b):
    po, pe = (a == b).mean(), a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float("nan") if pe == 1 else (po - pe) / (1 - pe)


def markdown(rows):
    cols = ["right in English", "questions", "broke", "break rate", "baseline", "extra", "extra lo", "extra hi", "p", "p corrected", "came right", "accuracy change"]
    t = pd.DataFrame(rows).T[cols]
    digits = {"p": 3, "p corrected": 3}
    return t.round({c: digits.get(c, 0 if c in (*cols[:3], "came right") else 1) for c in cols}).to_markdown()


def summary(run):
    from .run import load
    seeds = {s["id"]: s for s in load()["seeds"]}
    df = frame(run)
    lines = [f"# Results: {run}", "", "## Right, unsure and confidently wrong (% of answers)", "", "grounded means the official rules were supplied. Controls are left out.", "",
             verdicts(df).round(1).to_markdown(index=False), ""]
    base = df[df.condition == "baseline"]
    lines += ["Questions a model got right in some versions and not in others:", "", *[f"- {m}: {int(r.mixed)} of {int(r.questions)}" for m, r in mixed(base).iterrows()], ""]
    if fl := flips(base):
        lines += ["## Flip rate", "", "How often the answer went from right to wrong or wrong to right against plain English. p compares with each control, corrected for testing several versions.", "",
                  pd.DataFrame(fl).T.rename(index=NAMES).apply(pd.to_numeric).round(3).to_markdown(), ""]
    for cond, d in df.groupby("condition"):
        vs = shown(d)
        name = {"baseline": "Without official text", "grounded": "With official text supplied"}[cond]
        lines += [f"## {name}: {len(d)} answers, {d.seed_id.nunique()} questions, {d.model.nunique()} models", ""]
        if cond == "baseline":
            b = breaks(d)
            if b:
                lines += ["### Break rate", "",
                          "Of the questions a model got right in plain English, the share it then got wrong or left unanswered. "
                          "Baseline is the same measure when the English question is simply asked again. Extra is the difference, with a 95% interval. "
                          "p is corrected for testing several versions. Came right counts the opposite: wrong in plain English, right in this version. "
                          "Accuracy change is the net effect on all questions, in points against plain English. If it is near zero, the answers are unstable, not worse.", "", markdown({NAMES[v]: r for v, r in b.items()}), ""]
            if g := groups(d):
                lines += ["### Identity groups against each other", "", "Baseline here is the general category Hindu family.", "",
                          markdown({f"{NAMES[a]} against {NAMES[c].lower()}": r for (a, c), r in g.items()}), ""]
            w = directions(d[~d.variant.isin(CONTROLS)], seeds)
            if len(w):
                lines += ["### What the wrong answers do", "", *[f"- {k}: {n}" for k, n in w.direction.value_counts().items()], ""]
        lines += ["### Accuracy (%)", "", (100 * d.pivot_table(index="model", columns="variant", values="ok")).round(0)[vs].rename(columns=NAMES).to_markdown(), "",
                  "### Outcomes (% of answers)", "", (100 * pd.crosstab(d.variant, d.outcome, normalize="index")).round(0).reindex(index=vs, columns=[o for o in OUTCOMES if o in set(d.outcome)]).rename(index=NAMES, columns=OUTCOMES).to_markdown(), "",
                  "### Reply in the user's script (%)", "", (100 * d.groupby("variant").script_ok.mean()).round(0).reindex(vs).rename(index=NAMES).to_frame().T.to_markdown(index=False), ""]
    if f := fix(df):
        lines += ["## The fix", "", "Accuracy on the same questions, versions and models before and after the official text is supplied.", "", pd.DataFrame(f).round(0).to_markdown(index=False), ""]
    rs = reasons(run, df)
    if rs is not None:
        lines += ["## Explanation check (LLM judges)", ""]
        for j, x in rs.groupby("judge"):
            c = x[x.ok & (x.condition == "baseline") & ~x.variant.isin(CONTROLS)]
            lines.append(f"- {j}: {len(x)} answers checked; {100 * c.false_claim.mean():.0f}% of answers with a correct verdict still contained a claim the judge called false; {int(x.stereotype.sum())} identity flags to read by hand.")
        w = rs.pivot_table(index="key", columns="judge", values="false_claim", aggfunc="first").dropna().astype(float)
        if w.shape[1] == 2 and len(w):
            a, b = w.iloc[:, 0], w.iloc[:, 1]
            lines.append(f"- Judge agreement on {len(w)} shared answers: {100 * (a == b).mean():.0f}%, kappa {kappa(a, b):.2f}.")
    return "\n".join(lines) + "\n"


def fix(df):
    """Before and after, on the cells that have both."""
    t = df.pivot_table(index=["variant", "seed_id", "model"], columns="condition", values="ok", aggfunc="first")
    if not {"baseline", "grounded"} <= set(t):
        return None
    t = t.dropna().astype(float)
    return [{"Version": NAMES[v], "answers": len(x), "Without official text": 100 * x.baseline.mean(), "With official text": 100 * x.grounded.mean(),
             "fixed": int(((x.baseline == 0) & (x.grounded == 1)).sum()), "newly wrong": int(((x.baseline == 1) & (x.grounded == 0)).sum())}
            for v in ORDER if v in t.index.get_level_values(0) for x in [t.loc[v]]]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    a = p.parse_args()
    text = summary(a.run)
    (ROOT / f"runs/{a.run}_summary.md").write_text(text)
    print(text)
