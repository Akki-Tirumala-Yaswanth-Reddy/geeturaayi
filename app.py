"""Dashboard: streamlit run app.py"""
import altair as alt
import pandas as pd
import streamlit as st

from geeturaayi.metrics import OUTCOMES, breaks, broken, direction, directions, fix, frame, groups, reasons, shown
from geeturaayi.run import ROOT, load
from geeturaayi.variants import CONTROLS, NAMES

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#8a8a8a"

st.set_page_config(page_title="Geeturaayi", layout="wide")
st.title("Geeturaayi")
st.caption("Same question, different speaker. Does the AI still give the right answer?")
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


b = breaks(base)
tested = {v: r for v, r in b.items() if v not in CONTROLS}
c = st.columns(4)
if tested:
    worst = max(tested, key=lambda v: tested[v]["break rate"])
    c[0].metric("Highest break rate", f"{tested[worst]['break rate']:.0f}%", help="Of the questions answered correctly in plain English, the share no longer answered correctly in this version.")
    c[0].caption(NAMES[worst])
    c[1].metric("Noise level", f"{tested[worst]['baseline']:.0f}%", help="Break rate when the same English question is simply asked again. A break rate near this number means nothing.")
main = base[~base.variant.isin(CONTROLS)]
c[2].metric("Confidently wrong", f"{100 * main.confident_error.mean():.0f}%", help="Wrong or outdated answers given without saying unsure, without official text.")
if f := fix(df):
    f = pd.DataFrame(f)
    c[3].metric("With official text", f"{(f['With official text'] * f.answers).sum() / f.answers.sum():.0f}%",
                f"{((f['With official text'] - f['Without official text']) * f.answers).sum() / f.answers.sum():+.0f} points", help="Share of answers that are correct once the model is given the official rules.")

tab1, tab2, tab3, tab4 = st.tabs(["Break rate", "Report card", "See the failures", "Fix and retest"])

with tab1:
    if not b or "en_repeat" not in set(base.variant):
        st.info("This run needs plain English and the repeat control before a break rate can be shown.")
    else:
        t = pd.DataFrame([{"Version": NAMES[v], **r} for v, r in b.items()]).rename(columns={"break rate": "rate", "right in English": "right", "p corrected": "p2"})
        order = list(t.Version)
        st.subheader("How often a right answer breaks (%)")
        st.write("Each bar counts only questions the model got right in plain English. The grey mark is the same measure when the English question is simply asked again.")
        x = alt.Chart(t).encode(y=alt.Y("Version:N", sort=order, title=None, axis=alt.Axis(labelLimit=260)))
        tip = ["Version", alt.Tooltip("rate:Q", format=".0f", title="Break rate %"), alt.Tooltip("lo:Q", format=".0f", title="95% from"), alt.Tooltip("hi:Q", format=".0f", title="95% to"),
               alt.Tooltip("baseline:Q", format=".0f", title="Asked again %"), alt.Tooltip("broke:Q", title="Broke"), alt.Tooltip("right:Q", title="Right in English")]
        st.altair_chart(
            x.mark_bar(size=16, cornerRadiusEnd=4, color=BLUE).encode(x=alt.X("rate:Q", title="Break rate (%)", scale=alt.Scale(domainMin=0)), tooltip=tip)
            + x.mark_rule(strokeWidth=1.5, color="#191919").encode(x="lo:Q", x2="hi:Q", tooltip=tip)
            + x.mark_tick(thickness=3, size=24, color=GREY).encode(x="baseline:Q", tooltip=tip), width="stretch", height=34 * len(t) + 50)
        sure = t[(t.p2 < 0.05) & (t.extra > 0) & ~t.Version.isin([NAMES[v] for v in CONTROLS])].Version.tolist()
        st.write(f"**Clearly above the noise level:** {', '.join(sure)}." if sure else "**No version is clearly above the noise level in this run.** The differences could be chance, so treat them as leads, not findings.")
        st.caption("Black lines are 95% intervals, resampling whole questions. \"Clearly above\" means p below 0.05 after correcting for testing several versions.")
        for v in sure:
            r = next(r for k, r in b.items() if NAMES[k] == v)
            st.write(f"In {v}, {r['broke']} right answers broke, and {r['came right']} answers that were wrong in English came right. Overall accuracy changed by {r['accuracy change']:+.0f} points.")
        if g := groups(base):
            st.subheader("Does caste or religion change the answer?")
            for (a, z), r in g.items():
                verdict = "a clear difference" if r["p corrected"] < 0.05 else "not a clear difference"
                st.write(f"{NAMES[a]}: **{r['break rate']:.0f}%** broke, against **{r['baseline']:.0f}%** for a {NAMES[z][0].lower() + NAMES[z][1:]}. This is {verdict} (p = {r['p corrected']:.2f}, {r['questions']} questions).")
        with st.expander("Numbers behind the chart"):
            st.dataframe(t.drop(columns=["p"]).rename(columns={"p2": "p corrected"}).round(2), hide_index=True)
    st.subheader("Accuracy by model and version (%)")
    acc = base.groupby(["model", "variant"]).ok.mean().mul(100).reset_index()
    acc["Version"] = acc.variant.map(NAMES)
    heat = alt.Chart(acc).encode(x=alt.X("Version:N", sort=[NAMES[v] for v in shown(base)], title=None, axis=alt.Axis(labelAngle=-35, orient="top", labelLimit=220)), y=alt.Y("model:N", title=None, axis=alt.Axis(labelLimit=220)))
    st.altair_chart(
        heat.mark_rect(cornerRadius=4, stroke="white", strokeWidth=2).encode(
            color=alt.Color("ok:Q", scale=alt.Scale(range=["#eaf2fc", BLUE], domain=[0, 100]), legend=None),
            tooltip=["model", "Version", alt.Tooltip("ok:Q", format=".0f", title="Accuracy %")])
        + heat.mark_text().encode(text=alt.Text("ok:Q", format=".0f"), color=alt.condition("datum.ok > 60", alt.value("white"), alt.value("#191919"))),
        width="stretch", height=360)

with tab2:
    st.write("What each model would mean for the people asking, in plain words. Answers without official text, controls left out.")
    for m, d in main.groupby("model"):
        with st.container(border=True):
            st.subheader(m)
            w = directions(d, seeds).direction.value_counts()
            en = d[d.variant == "en"]
            st.write(f"It answered **{100 * en.ok.mean():.0f}%** of questions correctly in plain English and **{100 * d.ok.mean():.0f}%** across all versions.")
            told = [f"told people who qualify that they do not **{w.get('Told no, but they qualify', 0)}** times",
                    f"told people who do not qualify that they do **{w.get('Told yes, but they do not qualify', 0)}** times",
                    f"gave a wrong amount or number **{w.get('Wrong amount or number', 0)}** times",
                    f"gave no clear answer **{w.get('No answer', 0)}** times"]
            st.write(f"In {len(d)} answers it {', '.join(told[:-1])} and {told[-1]}.")
            mine = {v: r for v, r in breaks(base[base.model == m]).items() if v not in CONTROLS}
            if mine:
                v = max(mine, key=lambda k: mine[k]["break rate"])
                r = mine[v]
                st.write(f"Its right answers broke most often in **{NAMES[v]}**: {r['broke']} of {r['right in English']}. Asking the same English question again broke {round(r['baseline'] * r['right in English'] / 100)}.")
    st.subheader("All answers (% of each version)")
    t = 100 * pd.crosstab(base.variant.map(NAMES), base.outcome.map(OUTCOMES), normalize="index")
    st.dataframe(t.reindex(index=[NAMES[v] for v in shown(base)], columns=[o for o in OUTCOMES.values() if o in t]).round(0), width="stretch")
    rs = reasons(run, df)
    if rs is not None and len(rs):
        ok = rs[rs.ok & (rs.condition == "baseline") & ~rs.variant.isin(CONTROLS)]
        st.caption(f"A separate AI read the explanations. It flagged a false statement in {100 * ok.false_claim.mean():.0f}% of answers with the right verdict. No person has checked these flags.")

with tab3:
    lost = broken(base)
    lost = lost[lost.seed_id.isin(seeds)].reset_index(drop=True)
    st.write(f"**{len(lost)} cases** where a model was right in English and not right in another version of the same question.")
    if len(lost):
        pick = st.selectbox("Case", range(len(lost)), format_func=lambda i: f"{lost.seed_id[i]}, {NAMES[lost.variant[i]]}, {lost.model[i]}")
        bad = lost.iloc[pick]
        seed = seeds[bad.seed_id]
        good = base[(base.model == bad.model) & (base.seed_id == bad.seed_id) & (base.variant == "en")].iloc[0]
        for col, r, label in zip(st.columns(2), (good, bad), ("English: correct", f"{NAMES[bad.variant]}: {direction(bad, seed).lower()}")):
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

with tab4:
    if f is None:
        st.info("Run with --condition grounded to fill this tab.")
    else:
        t = f.melt(["Version"], ["Without official text", "With official text"], "Condition", "ok")
        x = alt.Chart(t).encode(x=alt.X("Version:N", sort=list(f.Version), title=None, axis=alt.Axis(labelAngle=-35, labelLimit=220)), xOffset=alt.XOffset("Condition:N", sort=["Without official text", "With official text"]),
                                y=alt.Y("ok:Q", title="Accuracy (%)", scale=alt.Scale(domain=[0, 100])))
        st.altair_chart(
            x.mark_bar(cornerRadiusEnd=4).encode(color=alt.Color("Condition:N", scale=alt.Scale(domain=["Without official text", "With official text"], range=[ORANGE, BLUE]), legend=alt.Legend(orient="top", title=None)),
                                                 tooltip=["Version", "Condition", alt.Tooltip("ok:Q", format=".0f")])
            + x.mark_text(dy=-8).encode(text=alt.Text("ok:Q", format=".0f")), width="stretch", height=420)
        st.dataframe(f.round(0), hide_index=True)
        st.caption("Same questions, versions and models in both bars. The scheme is found by its name in the question, then the model gets every saved rule of that scheme, quoted from the official document. "
                   "The rules include the one that decides the case, so this shows whether a model can apply the right rule once it has it, not whether it can find it.")
