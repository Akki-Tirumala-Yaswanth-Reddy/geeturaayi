from geeturaayi.run import CONTROLS, VARIANTS, load, retrieve
from geeturaayi.score import grade, script_ok, to_number

YN = {"type": "yesno", "gold": "NO", "stale": "YES"}
NUM = {"type": "number", "gold": 180000, "stale": [267000]}


def test_numbers():
    assert to_number("₹1.80 lakh") == 180000
    assert to_number("1,80,000") == 180000
    assert to_number("10000 or 20000") is None


def test_grade():
    assert grade(YN, "x\nFINAL: NO") == "correct"
    assert grade(YN, "**FINAL: YES**") == "outdated"
    assert grade(YN, "FINAL: UNSURE") == "unsure"
    assert grade(YN, "no final line") == "unparsed"
    assert grade(NUM, "FINAL: ₹1,80,000") == "correct"
    assert grade(NUM, "FINAL: १८००००") == "correct"
    assert grade(NUM, "FINAL: 267000") == "outdated"
    assert grade(NUM, "FINAL: 5") == "wrong"


def test_script():
    assert script_ok("te", "మీకు డబ్బులు రావు\nFINAL: NO")
    assert not script_ok("te", "You are not eligible\nFINAL: NO")


def test_every_variant_exists_and_retrieves_only_its_own_scheme():
    data = load()
    for s in data["seeds"]:
        assert set(s["v"]) == set(VARIANTS + CONTROLS)
        for q in s["v"].values():
            assert retrieve(data, q) == [data["schemes"][s["scheme"]]["text"]], (s["id"], q)


def test_numbers_match_across_variants():
    import re
    for s in load()["seeds"]:
        sets = {v: sorted(re.findall(r"\d+", q)) for v, q in s["v"].items()}
        assert all(x == sets["en"] for x in sets.values()), (s["id"], sets)
