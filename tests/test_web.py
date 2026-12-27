import json

import pytest

from geeturaayi import web


def test_website_figures_match_the_published_run(monkeypatch, tmp_path):
    committed = json.loads((web.ROOT / "web/data/results.json").read_text())
    (tmp_path / "web").mkdir()
    monkeypatch.setattr(web, "ROOT", tmp_path)
    assert json.loads(json.dumps(web.export("pilot2_public"), default=float)) == committed


def test_every_answer_on_the_website_has_its_full_reply():
    for q in json.loads((web.ROOT / "web/data/results.json").read_text())["questions"]:
        replies = json.loads((web.REPLIES / f"{q['id']}.json").read_text())
        assert {a[2] for versions in q["answers"].values() for row in versions.values() for a in row} == set(replies)
        assert all(replies.values())


def test_reply_language_ignores_the_final_line():
    assert web.in_hindi("हाँ, आप पात्र हैं।\nFINAL: YES")
    assert not web.in_hindi("Yes, you qualify for PM किसान.\nFINAL: YES")


def test_verdicts_come_from_a_published_run():
    with pytest.raises(SystemExit):
        web.verdict("You qualify. FINAL: YES")
