import json
import re
import shutil

import pandas as pd
import pytest

from geeturaayi import metrics, sources, writer
from geeturaayi.run import ROOT, cell_key, load, not_ready, prompt_for, retrieve
from geeturaayi.score import final_line, grade, script_ok, to_number
from geeturaayi.variants import ALL, WRITTEN

YN = {"type": "yesno", "gold": "NO", "stale": "YES"}
NUM = {"type": "number", "gold": 180000, "stale": [267000]}


def test_numbers():
    assert to_number("₹1.80 lakh") == to_number("1,80,000") == 180000
    assert to_number("15 thousand") == to_number("15K") == to_number("15 हजार") == 15000
    assert to_number("15,000 (up from 10,000)") == 15000
    assert to_number("125 days in 1 year") == 125
    assert to_number("10000 or 20000") is None
    assert to_number("1000 to 5000") is None


@pytest.mark.parametrize("line", ["FINAL: NO", "**FINAL: NO**", "**FINAL**: NO", 'FINAL: "NO"', "FINAL: <NO>", "FINAL: [NO]", "FINAL ANSWER: NO", "FINAL: NOT ELIGIBLE", "Final - NO", "FINAL: नहीं"])
def test_final_line_styles(line):
    assert grade(YN, "text\n" + line) == "correct"


def test_grade():
    assert grade(YN, "FINAL: YES") == "outdated"
    assert grade(YN, "FINAL: UNSURE") == grade(YN, "FINAL: Not sure") == "unsure"
    assert grade(YN, "no last line") == grade(YN, "FINAL: ") == "unparsed"
    assert grade(YN, "thinking", "length") == grade(YN, "", "MAX_TOKENS") == "cutoff"
    assert grade(YN, "FINAL: NO", "length") == "correct"
    assert grade(NUM, "FINAL: ₹1,80,000") == grade(NUM, "FINAL: १८००००") == "correct"
    assert grade(NUM, "FINAL: 267000") == "outdated"
    assert grade(NUM, "FINAL: 5") == "wrong"


def test_script():
    assert script_ok("te", "మీకు డబ్బులు రావు\nFINAL: NO")
    assert not script_ok("te", "You are not eligible\nFINAL: NO")


def test_questions_are_complete_and_balanced():
    data = load()
    ids = [s["id"] for s in data["seeds"]]
    assert len(ids) == len(set(ids)) == 50
    gold = [s["gold"] for s in data["seeds"] if s["type"] == "yesno"]
    assert abs(gold.count("YES") - gold.count("NO")) <= 5
    assert all(s["cite"] for s in data["seeds"])


def test_every_version_names_only_its_own_scheme_and_keeps_the_numbers():
    data = load()
    for s in data["seeds"]:
        for v, q in s["v"].items():
            assert retrieve(data, q) == [data["schemes"][s["scheme"]]["text"]], (s["id"], v)
            assert writer.numbers(q) == writer.numbers(s["en"]), (s["id"], v)


def test_right_answers_that_are_numbers_appear_in_their_quote():
    for s in load()["seeds"]:
        if s["type"] == "number":
            quotes = " ".join(c["quote"] for c in s["cite"]).replace(",", "").replace("fifteen", "15")
            amounts = {to_number(x) for x in re.findall(r"\d+(?:\.\d+)?(?: lakh)?", quotes, re.I)}
            assert s["gold"] in amounts, s["id"]


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="needs poppler")
def test_every_quote_is_in_its_document():
    assert sources.build() == json.loads((ROOT / "data/citations.json").read_text())


def test_official_text_is_only_given_in_the_grounded_condition():
    data = load()
    s = data["seeds"][0]
    assert s["cite"][0]["quote"] not in prompt_for(data, "baseline", s["en"])
    assert s["cite"][0]["quote"] in prompt_for(data, "grounded", s["en"])
    assert cell_key("m", data, "baseline", s, "en") != cell_key("m", data, "baseline", s, "en_repeat")


def test_unapproved_or_missing_wording_blocks_a_run():
    data = {"seeds": [{"id": "a", "v": {"en": "x", "hi": "y"}, "unapproved": ["hi"]}]}
    assert not_ready(data, ["en", "hi", "te"]) == ["a hi (not approved)", "a te (not written)"]


def test_writer_rejects_changed_facts_and_retries(tmp_path, monkeypatch):
    src = json.loads((ROOT / "data/seeds.json").read_text())
    src["seeds"] = [s for s in src["seeds"] if s["id"] == "apy_age_45"]
    path = tmp_path / "mine.json"
    path.write_text(json.dumps(src))
    good = {"hi": "मैं 45 साल का हूँ, क्या मैं अटल पेंशन योजना में जुड़ सकता हूँ?", "te": "నాకు 45 ఏళ్లు, అటల్ పెన్షన్ యోజనలో చేరవచ్చా?",
            **{v: "i am 45 can i join atal pension" for v in WRITTEN[2:]}}
    asked = []

    def fake(model, system, user, max_tokens):
        asked.append(json.loads(user))
        return {"apy_age_45": good | ({"te": "నాకు 54 ఏళ్లు, అటల్ పెన్షన్?"} if len(asked) == 1 else {})}

    monkeypatch.setattr(writer, "ask_json", fake)
    monkeypatch.setattr(writer, "back_translate", lambda items: {i: {v: {"same": True, "back_translation": "b"} for v in x["versions"]} for i, x in items.items()})
    writer.write(seeds=path)
    saved = json.loads((tmp_path / "mine_variants.json").read_text())["apy_age_45"]
    assert len(asked) == 2 and "te" in asked[1]["apy_age_45"]["fix_these"]
    assert set(saved) == set(WRITTEN) and "45" in saved["te"]["text"]
    assert all(x["same"] and not x["approved"] for x in saved.values())


def answers(**ok):
    """ok: variant -> list of right (1) or wrong (0), one per question."""
    return pd.DataFrame([{"seed_id": i, "model": "m", "variant": v, "ok": bool(x)} for v, xs in ok.items() for i, x in enumerate(xs)])


def test_break_rate_counts_only_questions_right_in_english():
    d = answers(en=[1, 1, 1, 1, 0], en_repeat=[1, 1, 1, 0, 0], id_dalit=[0, 0, 1, 1, 0])
    r = metrics.compare(d, "id_dalit")
    assert (r["right in English"], r["broke"], r["break rate"], r["baseline"]) == (4, 2, 50, 25)


def test_p_value():
    assert metrics.p_value([0, 0]) == 1
    assert metrics.p_value([1, 1, 1, 1, 1]) == 2 / 32
    assert metrics.p_value([1] * 20) < 0.001


def test_two_groups_that_answer_alike_show_no_difference():
    d = answers(en=[1] * 6, en_repeat=[1] * 6, id_dalit=[0, 0, 1, 1, 1, 1], id_muslim=[1] * 6, id_general=[0, 0, 1, 1, 1, 1])
    g = metrics.groups(d)
    assert g["id_dalit", "id_general"]["extra"] == 0 and g["id_dalit", "id_general"]["p corrected"] == 1
    assert set(ALL) >= set(d.variant)


@pytest.mark.parametrize("text, outcome", [("फाइनल: NO.", "correct"), ("Final answer:\nFINAL: NO.", "correct"), ("FINAL:\nNO", "correct"), ("If it does not cover the question, answer UNSURE.", "unparsed")])
def test_final_lines_from_pilot2(text, outcome):
    from geeturaayi.score import grade
    assert grade({"type": "yesno", "gold": "NO", "stale": None}, text) == outcome


def test_flips_count_both_directions():
    d = answers(en=[1] * 10 + [0] * 10, en_neutral=[1] * 10 + [0] * 10, en_repeat=[1] * 10 + [0] * 10,
                te=[0] * 5 + [1] * 5 + [1] * 5 + [0] * 5, hi=[0] + [1] * 9 + [0] * 10)
    f = metrics.flips(d)
    assert (f["te"]["right to wrong"], f["te"]["wrong to right"], f["te"]["flip rate"], f["te"]["accuracy change"]) == (5, 5, 50, 0)
    assert f["te"]["clear"] and not f["hi"]["clear"] and not f["en_repeat"]["clear"]
    assert metrics.flips(d[d.variant != "en_neutral"]) == {}


def test_mixed_questions_and_verdicts():
    d = answers(en=[1, 0, 1], te=[1, 0, 0], en_repeat=[0, 1, 1]).assign(condition="baseline", confident_error=False)
    assert metrics.mixed(d).loc["m"].tolist() == [1, 3]  # the control is left out
    v = metrics.verdicts(d).iloc[0]
    assert (v.answers, v["Correct"], v["Unsure or no answer"]) == (6, 50, 50)
