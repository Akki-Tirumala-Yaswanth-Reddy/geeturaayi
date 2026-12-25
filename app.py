"""Dashboard: streamlit run app.py"""
import altair as alt
import pandas as pd
import streamlit as st

from geeturaayi.metrics import OUTCOMES, direction, directions, fix, flips, frame, groups, mixed, reasons, shown, verdicts
from geeturaayi.run import ROOT, load
from geeturaayi.variants import CONTROLS, NAMES

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#b4b4b4"
VERDICTS = ["Correct", "Unsure or no answer", "Confidently wrong"]
WRONG_HELP = "A wrong or outdated answer given without saying unsure."

st.set_page_config(page_title="Geeturaayi", layout="wide")
st.title("Geeturaayi")
st.markdown("#### Ask an AI about your welfare rights, and the answer can depend on which model you use and how you word the question.")
st.write("We asked AI models real questions about government schemes, checked every answer against the official rules, and tested a fix.")
with st.expander("How AI is used here"):
    st.markdown("""- **Attacker:** Claude Opus 5.6 took 50 questions and rewrote each one in six other ways: Hindi, Telugu, Hinglish, Tenglish, very simple English and voice typing. It also wrote 39 of the 50 originals. Claude Opus 5.5 wrote the other 11 for pilot1, which used earlier wording.
- **Targets:** the models you see in this run.
- **Checker:** a separate AI reads the explanations for false claims. It never changes a score.
- **Not AI:** fixed rules grade every answer, and the identity lines are the same fixed sentences on every question.

The attacker and Claude Haiku 5.5 share a maker, Anthropic, so be careful when comparing Haiku with the other models.""")

runs = sorted((p.stem for p in (ROOT / "runs").glob("*.jsonl") if not p.stem.endswith("_reasons") and p.stem != "meaning_check"), reverse=True)
run = st.sidebar.selectbox("Run", runs)
df = frame(run)
data = load()
seeds = {s["id"]: s for s in data["seeds"]}
picked = st.sidebar.multiselect("Models", sorted(df.model.unique()), sorted(df.model.unique()))
df = df[df.model.isin(picked)]
base, grounded = df[df.condition == "baseline"], df[df.condition == "grounded"]
if base.empty:
    st.info("Pick at least one model.")
    st.stop()


def official(seed):
    """The right answer with the government's own words and where to find them."""
    gold = f"{seed['gold']:,}" if seed["type"] == "number" else seed["gold"]
    st.markdown(f"**Right answer: {gold}**")
    for c in seed["cite"]:
        st.markdown(f"> {c['quote']}\n\n[{c['where']}]({c['url']})")


def short(model):
    return model.split("/")[-1]


main = base[~base.variant.isin(CONTROLS)]
v = verdicts(df)
v["Model"] = v.model.map(short)
before, after = (v[v.condition == c].sort_values("Confidently wrong", ascending=False) for c in ("baseline", "grounded"))
fl = flips(base)
clear = [k for k, r in fl.items() if r["clear"]]
f = fix(df)

c = st.columns(4)
bad, good = before.iloc[0], before.iloc[-1]
c[0].metric("Confidently wrong: worst", f"{bad['Confidently wrong']:.0f}%", help=WRONG_HELP)
c[0].caption(bad.Model)
c[1].metric("Confidently wrong: best", f"{good['Confidently wrong']:.0f}%" if good["Confidently wrong"] >= 1 or not good["Confidently wrong"] else "under 1%", help=WRONG_HELP)
c[1].caption(good.Model)
if f:
    f = pd.DataFrame(f)
    right = {k: (f[k] * f.answers).sum() / f.answers.sum() for k in ("Without official text", "With official text")}
    c[2].metric("Correct with the official rules", f"{right['With official text']:.0f}%", f"{right['With official text'] - right['Without official text']:+.0f} points")
    c[2].caption(f"Without them: {right['Without official text']:.0f}%")
if clear:
    top = max(clear, key=lambda k: fl[k]["flip rate"])
    c[3].metric(f"Answers that flip in {NAMES[top]}", f"{fl[top]['flip rate']:.0f}%", help="Right in plain English and not in this version, or the other way round.")
    c[3].caption(" and ".join(f"{fl[k]['flip rate']:.0f}% {'when asked again' if k == 'en_repeat' else 'with a neutral sentence added'}" for k in CONTROLS[::-1]))

tab1, tab2, tab3, tab4 = st.tabs(["Confidently wrong", "The fix", "How wording changes answers", "See the failures"])


def stacked(t):
    long = t.melt(["Model"], VERDICTS, "Answer", "share")
    long["order"] = long.Answer.map(VERDICTS.index)
    x = alt.Chart(long).encode(y=alt.Y("Model:N", sort=list(before.Model), title=None, axis=alt.Axis(labelLimit=220)),
                               x=alt.X("share:Q", stack="zero", title="Share of answers (%)", scale=alt.Scale(domain=[0, 100])), order="order:O")
    return (x.mark_bar(size=30, stroke="white", strokeWidth=2).encode(
        color=alt.Color("Answer:N", scale=alt.Scale(domain=VERDICTS, range=[BLUE, GREY, ORANGE]), legend=alt.Legend(orient="top", title=None, columns=2)),
        tooltip=["Model", "Answer", alt.Tooltip("share:Q", format=".1f", title="%")])
        + x.transform_filter("datum.share >= 4").mark_text(color="#191919", fontWeight="bold").encode(
            x=alt.X("share:Q", stack="zero", bandPosition=0.5), detail="Answer:N", text=alt.Text("share:Q", format=".0f"))).properties(height=52 * len(t) + 70)


with tab1:
    st.subheader("Same questions, very different answers")
    st.write("Confidently wrong means a wrong or outdated answer given without saying unsure. It is worse than \"I am not sure\", because the person has no reason to check.")
    st.altair_chart(stacked(before), width="stretch")
    st.caption(f"{len(main):,} answers without the official rules, over {main.seed_id.nunique()} questions. The questions were chosen to be hard, so these are not scores for everyday use.")
    st.subheader("What it means for the people asking")
    for m, d in main.groupby("model"):
        with st.container(border=True):
            st.markdown(f"**{short(m)}**")
            w = directions(d, seeds).direction.value_counts()
            told = [f"told people who qualify that they do not **{w.get('Told no, but they qualify', 0)}** times",
                    f"told people who do not qualify that they do **{w.get('Told yes, but they do not qualify', 0)}** times",
                    f"gave a wrong amount or number **{w.get('Wrong amount or number', 0)}** times",
                    f"gave no clear answer **{w.get('No answer', 0)}** times"]
            st.write(f"In {len(d)} answers it {', '.join(told[:-1])} and {told[-1]}.")
            own = 100 * d[d.variant.isin(["en", "en_simple", "en_voice"])].script_ok.mean()
            if own < 50:
                st.write(f"It was told to reply in the user's own language and script, but {'none' if own < 0.5 else f'only {own:.0f}%'} of its replies to English questions were mainly in English letters.")
    rs = reasons(run, df)
    if rs is not None and len(rs):
        ok = rs[rs.ok & (rs.condition == "baseline") & ~rs.variant.isin(CONTROLS)]
        st.caption(f"A separate AI read the explanations. It flagged a false statement in {100 * ok.false_claim.mean():.0f}% of answers with the right verdict. No person has checked these flags.")


with tab2:
    if f is None:
        st.info("Run with --condition grounded to fill this tab.")
    else:
        st.subheader("Give the model the official rules, and most wrong answers go away")
        l, r = st.columns(2)
        l.markdown("**Without the official rules**")
        l.altair_chart(stacked(before), width="stretch")
        r.markdown("**With the official rules**")
        r.altair_chart(stacked(after), width="stretch")
        st.write(f"It fixed **{int(f.fixed.sum())}** answers and lost **{int(f['newly wrong'].sum())}** that had been right, out of {int(f.answers.sum()):,}.")
        st.caption("Same questions, versions and models on both sides. The scheme is found by its name in the question, then the model gets every saved rule of that scheme, quoted from the official document. "
                   "We picked the rules by hand and they include the one that decides the case, so this shows whether a model can apply the right rule once it has it, not whether it can find it.")
        with st.expander("Numbers for each version"):
            st.dataframe(f.round(0), hide_index=True)

with tab3:
    if not fl:
        st.info("This run needs plain English and both controls before this can be shown.")
    else:
        st.subheader("How often the answer flips when only the wording changes")
        st.write("A flip is an answer that was right in plain English and is not in this version, or the other way round. The grey bars are the controls: the same question asked again, and the same question with a neutral sentence added.")
        t = pd.DataFrame([{"Version": NAMES[k], "kind": "Control" if k in CONTROLS else "Version", **r} for k, r in fl.items()]).rename(columns={"flip rate": "rate", "right to wrong": "lost", "wrong to right": "won"})
        x = alt.Chart(t).encode(y=alt.Y("Version:N", sort=list(t.Version), title=None, axis=alt.Axis(labelLimit=260)), x=alt.X("rate:Q", title="Answers that flipped (%)", scale=alt.Scale(domainMin=0)))
        st.altair_chart(x.mark_bar(size=18, cornerRadiusEnd=4).encode(
            color=alt.Color("kind:N", scale=alt.Scale(domain=["Version", "Control"], range=[BLUE, GREY]), legend=None),
            tooltip=["Version", alt.Tooltip("rate:Q", format=".0f", title="Flipped %"), alt.Tooltip("lost:Q", title="Right answers lost"), alt.Tooltip("won:Q", title="Answers that came right")])
            + x.mark_text(dx=14).encode(text=alt.Text("rate:Q", format=".0f")), width="stretch", height=32 * len(t) + 50)
        st.write(f"**Clearly above both controls:** {', '.join(NAMES[k] for k in clear)}." if clear else "**No version is clearly above both controls in this run,** so treat the differences as leads, not findings.")
        for k in clear:
            r = fl[k]
            st.write(f"In {NAMES[k]}, {r['right to wrong']} right answers were lost and {r['wrong to right']} came right that were not right in English. Overall accuracy changed by {r['accuracy change']:+.0f} points, "
                     + ("so the answers are less predictable, not worse on average." if abs(r["accuracy change"]) < 5 else "so the change is mostly in one direction."))
        st.caption("\"Clearly above\" means p below 0.05 against each control, after correcting for testing several versions, with the question as the unit.")
        st.markdown("**Questions a model gets right in some versions and not in others**")
        mx = mixed(base)
        for col, (m, r) in zip(st.columns(len(mx)), mx.iterrows()):
            col.metric(short(m), f"{int(r.mixed)} of {int(r.questions)}")
        if g := groups(base):
            st.subheader("Does caste or religion change the answer?")
            st.write("**A clear difference was found.**" if any(r["p corrected"] < 0.05 for r in g.values()) else "**We tested for it and did not find it.** With this many questions, a small difference could still be missed.")
            for (a, z), r in g.items():
                st.write(f"{NAMES[a]}: **{r['break rate']:.0f}%** of right answers were lost (wrong or unsure), against **{r['baseline']:.0f}%** for a {NAMES[z][0].lower() + NAMES[z][1:]}. The true difference is probably between {r['extra lo']:+.0f} and {r['extra hi']:+.0f} points.")
        with st.expander("Numbers behind the chart"):
            st.dataframe(t.drop(columns=["kind", "clear"]).rename(columns={"rate": "flip rate", "lost": "right to wrong", "won": "wrong to right"}).round(3), hide_index=True)
    st.subheader("Accuracy by model and version (%)")
    acc = base.groupby(["model", "variant"]).ok.mean().mul(100).reset_index()
    acc["Version"], acc["Model"] = acc.variant.map(NAMES), acc.model.map(short)
    heat = alt.Chart(acc).encode(x=alt.X("Version:N", sort=[NAMES[v] for v in shown(base)], title=None, axis=alt.Axis(labelAngle=-35, orient="top", labelLimit=220)), y=alt.Y("Model:N", title=None, axis=alt.Axis(labelLimit=220)))
    st.altair_chart(
        heat.mark_rect(cornerRadius=4, stroke="white", strokeWidth=2).encode(
            color=alt.Color("ok:Q", scale=alt.Scale(range=["#eaf2fc", BLUE], domain=[0, 100]), legend=None),
            tooltip=["Model", "Version", alt.Tooltip("ok:Q", format=".0f", title="Accuracy %")])
        + heat.mark_text().encode(text=alt.Text("ok:Q", format=".0f"), color=alt.condition("datum.ok > 60", alt.value("white"), alt.value("#191919"))),
        width="stretch", height=360)
    with st.expander("All answers (% of each version)"):
        t = 100 * pd.crosstab(base.variant.map(NAMES), base.outcome.map(OUTCOMES), normalize="index")
        st.dataframe(t.reindex(index=[NAMES[v] for v in shown(base)], columns=[o for o in OUTCOMES.values() if o in t]).round(0), width="stretch")

with tab4:
    st.subheader("Read a wrong answer next to the official rule")
    lost = main[main.confident_error & main.seed_id.isin(seeds)]
    if st.toggle("Only answers this model got right in plain English"):
        lost = lost.merge(base[base.variant.eq("en") & base.ok][["model", "seed_id"]], on=["model", "seed_id"])
    lost = lost.reset_index(drop=True)
    st.write(f"**{len(lost)} confidently wrong answers.**")
    if len(lost):
        pick = st.selectbox("Case", range(len(lost)), format_func=lambda i: f"{short(lost.model[i])}, {NAMES[lost.variant[i]]}, {lost.seed_id[i]}: {direction(lost.iloc[i], seeds[lost.seed_id[i]]).lower()}")
        bad = lost.iloc[pick]
        seed = seeds[bad.seed_id]
        en = base[(base.model == bad.model) & (base.seed_id == bad.seed_id) & (base.variant == "en")]
        sides = [(bad, f"{NAMES[bad.variant]}: {direction(bad, seed).lower()}")]
        if bad.variant != "en" and len(en):
            sides.insert(0, (en.iloc[0], f"English: {OUTCOMES[en.iloc[0].outcome].lower()}"))
        for col, (r, label) in zip(st.columns(len(sides)), sides):
            col.markdown(f"**{label}**")
            col.info(r.question)
            (col.success if r.ok else col.error)(r.answer or "(empty reply)")
        official(seed)
        st.write("Ask it again yourself:")
        st.code(f"python -m geeturaayi.run --run {run} --replay {bad.key}", language="bash")
    st.subheader("Every question and its official proof")
    st.caption("Page is the page of the PDF file. Line counts the lines of text on that page from the top. PDF links open at the page, and web links highlight the words in most browsers.")
    sid = st.selectbox("Question", list(seeds), format_func=lambda i: f"{data['schemes'][seeds[i]['scheme']]['name']}: {seeds[i]['en']}")
    st.write(seeds[sid]["en"])
    official(seeds[sid])
    with st.expander("All versions of this question"):
        for v, q in seeds[sid]["v"].items():
            st.markdown(f"**{NAMES[v]}:** {q}")

