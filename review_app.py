"""Check the Hindi, Telugu, Hinglish and Tenglish wording: streamlit run review_app.py"""
import json

import streamlit as st

from geeturaayi.run import load
from geeturaayi.variants import LANGUAGE, NAMES
from geeturaayi.writer import problems

st.set_page_config(page_title="Check the wording", layout="wide")
st.title("Check the wording")
data = load()
path = data["variants_path"]
saved = json.loads(path.read_text())
lang = st.segmented_control("Language", LANGUAGE, default="hi", format_func=NAMES.get) or "hi"
rows = [s for s in data["seeds"] if lang in saved.get(s["id"], {})]
left = [s for s in rows if not saved[s["id"]][lang]["approved"]]
st.progress(1 - len(left) / max(1, len(rows)), f"{NAMES[lang]}: {len(rows) - len(left)} of {len(rows)} approved")
st.write("Check that each one says the same thing as the English and sounds like a real person. Edit it if not, then approve. It saves as you go, so you can stop at any time.")
everything = st.toggle("Show approved ones too")


def save(seed, box, approved):
    text = " ".join(st.session_state[box].split())
    if bad := problems(seed, data["schemes"], lang, text):
        st.session_state["error"] = f"Not saved. {seed['id']}: {'; '.join(bad)}"
        return
    now = json.loads(path.read_text())
    item = now[seed["id"]][lang]
    if text != item["text"]:
        item |= {"text": text, "edited": True}
        for k in ("same", "back", "difference", "checked_by"):  # these described the old wording
            item.pop(k, None)
    item["approved"] = approved
    path.write_text(json.dumps(now, ensure_ascii=False, indent=1) + "\n")


if msg := st.session_state.pop("error", None):
    st.error(msg)
for s in rows if everything else left:
    item = saved[s["id"]][lang]
    with st.container(border=True):
        a, b = st.columns(2)
        a.write(s["en"])
        if item.get("same") is False:
            a.warning(f"The second AI thinks the meaning changed: {item['difference']}")
        if item.get("back"):
            a.caption(f"Translated back: {item['back']}")
        box = f"{lang}_{s['id']}"
        b.text_area(s["id"], item["text"], key=box, height=130)
        b.button("Approved" if item["approved"] else "Approve", key=box + "_ok", disabled=item["approved"], on_click=save, args=(s, box, True), type="primary")
