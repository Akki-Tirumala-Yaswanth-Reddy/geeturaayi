import json

import pytest

from geeturaayi import web


def test_website_figures_match_the_published_run(monkeypatch, tmp_path):
    committed = json.loads((web.ROOT / "web/data/results.json").read_text())
    (tmp_path / "web").mkdir()
    monkeypatch.setattr(web, "ROOT", tmp_path)
    assert json.loads(json.dumps(web.export("pilot2_public"), default=float)) == committed


def test_website_refuses_raw_replies():
    with pytest.raises(SystemExit):
        web.verdict("You qualify. FINAL: YES")
