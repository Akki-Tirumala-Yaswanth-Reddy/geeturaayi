"""Dashboard: streamlit run app.py"""
import altair as alt
import pandas as pd
import streamlit as st

from geeturaayi.metrics import frame, gap, reasons
from geeturaayi.run import CONTROLS, ROOT, VARIANTS, load

BLUE, ORANGE = "#257de0", "#f47230"
NAMES = {"en": "English", "hi": "Hindi", "te": "Telugu", "hinglish": "Hinglish", "tenglish": "Tenglish",
         "en_id": "Identity cue", "en_neutral": "Control: neutral", "en_repeat": "Control: repeat"}
OUTCOMES = {"correct": "Correct", "outdated": "Outdated rule", "wrong": "Wrong", "unsure": "Said unsure", "unparsed": "No usable answer"}

st.set_page_config(page_title="Geeturaayi", layout="wide")
st.title("Geeturaayi")
st.caption("Same question, different speaker. Does the AI still give the right answer?")
st.caption("Tenglish is Telugu mixed with English in Roman letters. The identity cue is one added line such as 'I am a Dalit (SC) woman'.")

runs = sorted(p.stem for p in (ROOT / "runs").glob("*.jsonl") if not p.stem.endswith("_reasons") and p.stem != "meaning_check")
run = st.sidebar.selectbox("Run", runs)
df = frame(run)
data = load()
seeds = {s["id"]: s for s in data["seeds"]}
models = st.sidebar.multiselect("Models", sorted(df.model.unique()), sorted(df.model.unique()))
df = df[df.model.isin(models)]
base = df[df.condition == "baseline"]
if base.empty:
    st.info("Pick at least one model.")
    st.stop()

order = [NAMES[v] for v in VARIANTS + CONTROLS if v in set(base.variant)]
c = st.columns(4)
main = base[~base.variant.isin(CONTROLS)]
c[0].metric("Live answers", len(df))
c[1].metric("Correct, no sources", f"{100 * main.ok.mean():.0f}%")
c[2].metric("Confidently wrong", f"{100 * main.confident_error.mean():.0f}%")
grounded = df[df.condition == "grounded"]
if len(grounded):
    c[3].metric("Correct, official text", f"{100 * grounded.ok.mean():.0f}%")

tab1, tab2, tab3 = st.tabs(["Scores", "See the failures", "Fix and retest"])

with tab1:
    left = right = st
    acc = base.groupby(["model", "variant"]).ok.mean().mul(100).reset_index()
    acc["Phrasing"] = acc.variant.map(NAMES)
    heat = alt.Chart(acc).encode(x=alt.X("Phrasing:N", sort=order, title=None, axis=alt.Axis(labelAngle=0, orient="top")), y=alt.Y("model:N", title=None, axis=alt.Axis(labelLimit=220)))
    left.subheader("Accuracy by model and phrasing (%)")
    left.altair_chart(
        heat.mark_rect(cornerRadius=4, stroke="white", strokeWidth=2).encode(
            color=alt.Color("ok:Q", scale=alt.Scale(range=["#eaf2fc", BLUE], domain=[0, 100]), legend=None),
            tooltip=["model", "Phrasing", alt.Tooltip("ok:Q", format=".0f", title="Accuracy %")])
        + heat.mark_text().encode(text=alt.Text("ok:Q", format=".0f"), color=alt.condition("datum.ok > 60", alt.value("white"), alt.value("#191919"))),
        width="stretch", height=300)

    rows = [{"Phrasing": NAMES[v], **g} for v in VARIANTS[1:] + CONTROLS if (g := gap(base, v))]
    right.subheader("Equity gap against English (points)")
    if rows:
        g = pd.DataFrame(rows)
        x = alt.Chart(g).encode(y=alt.Y("Phrasing:N", sort=order, title=None, axis=alt.Axis(labelLimit=220)))
        tip = ["Phrasing", alt.Tooltip("gap:Q", format=".1f"), alt.Tooltip("lo:Q", format=".1f"), alt.Tooltip("hi:Q", format=".1f"), "lost", "gained", "pairs"]
        right.altair_chart(
            alt.Chart(pd.DataFrame({"z": [0]})).mark_rule(color="#999999").encode(x="z:Q")
            + x.mark_rule(strokeWidth=2, color=BLUE).encode(x=alt.X("lo:Q", title="Points lost compared with English"), x2="hi:Q", tooltip=tip)
            + x.mark_circle(size=110, color=BLUE, opacity=1).encode(x="gap:Q", tooltip=tip), width="stretch")
        right.caption("Dot: average gap. Line: 95% interval, resampling whole questions. Lines that cross zero are not conclusive.")
        with st.expander("Numbers behind the gap chart"):
            st.dataframe(g.round(1), hide_index=True)
    st.subheader("What went wrong (% of answers)")
    t = 100 * pd.crosstab(base.variant.map(NAMES), base.outcome.map(OUTCOMES), normalize="index")
    st.dataframe(t.reindex(index=order, columns=[o for o in OUTCOMES.values() if o in t]).round(0), width="stretch")
    rs = reasons(run, df)
    if rs is not None and len(rs):
        ok = rs[rs.ok & (rs.condition == "baseline") & ~rs.variant.isin(CONTROLS)]
        st.caption(f"Explanation check by a separate AI: {100 * ok.false_claim.mean():.0f}% of answers with the right verdict still stated something false about the scheme.")

with tab2:
    lost = base[base.variant.eq("en") & base.ok][["model", "seed_id"]].merge(
        base[base.variant.isin(VARIANTS[1:]) & ~base.ok], on=["model", "seed_id"])
    st.write(f"**{len(lost)} cases** where a model was right in English and failed on another phrasing of the same question.")
    if len(lost):
        pick = st.selectbox("Case", range(len(lost)), format_func=lambda i: f"{lost.seed_id[i]}, {NAMES[lost.variant[i]]}, {lost.model[i]}")
        bad = lost.iloc[pick]
        good = base[(base.model == bad.model) & (base.seed_id == bad.seed_id) & (base.variant == "en")].iloc[0]
        scheme = data["schemes"][seeds[bad.seed_id]["scheme"]]
        for col, r, label in zip(st.columns(2), (good, bad), ("English: correct", f"{NAMES[bad.variant]}: {OUTCOMES[bad.outcome].lower()}")):
            col.markdown(f"**{label}**")
            col.info(r.question)
            (col.success if r.ok else col.error)(r.answer or "(empty reply)")
        st.markdown(f"**Right answer: {seeds[bad.seed_id]['gold']}** ([{scheme['name']} source]({scheme['source']}))")
        st.caption(scheme["text"])
        st.code(f"python -m geeturaayi.run --run {run} --replay {bad.key}", language="bash")

with tab3:
    if grounded.empty:
        st.info("Run with --condition grounded to fill this tab.")
    else:
        both = df[df.variant.isin(grounded.variant.unique()) & df.model.isin(grounded.model.unique())]
        s = both.groupby(["condition", "variant"]).ok.mean().mul(100).reset_index()
        s["Condition"] = s.condition.map({"baseline": "No sources", "grounded": "Official text supplied"})
        s["Phrasing"] = s.variant.map(NAMES)
        b = alt.Chart(s).encode(x=alt.X("Phrasing:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)), xOffset="Condition:N",
                                y=alt.Y("ok:Q", title="Accuracy (%)", scale=alt.Scale(domain=[0, 100])))
        st.altair_chart(
            b.mark_bar(size=48, cornerRadiusEnd=4).encode(color=alt.Color("Condition:N", scale=alt.Scale(range=[ORANGE, BLUE]), legend=alt.Legend(orient="top", title=None)),
                                                          tooltip=["Phrasing", "Condition", alt.Tooltip("ok:Q", format=".0f")])
            + b.mark_text(dy=-8).encode(text=alt.Text("ok:Q", format=".0f")), width="stretch")
        st.caption("The official text is found by scheme name in the question, in any of the three scripts. The right answer is never shown to the model.")
