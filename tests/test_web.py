import json
import shutil
import subprocess

import pytest

from geeturaayi import web
from geeturaayi.run import load, prompt_for
from geeturaayi.score import final_line, grade
from geeturaayi.variants import VARIANTS


def test_website_figures_match_the_published_run(monkeypatch, tmp_path):
    committed = json.loads((web.ROOT / "web/data/results.json").read_text())
    (tmp_path / "web").mkdir()
    monkeypatch.setattr(web, "ROOT", tmp_path)
    assert json.loads(json.dumps(web.export("pilot2_public"), default=float)) == committed


def test_in_detail_page_shows_the_instructions_the_code_sends(monkeypatch, tmp_path):
    committed = json.loads((web.ROOT / "web/data/detail.json").read_text())
    monkeypatch.setattr(web, "ROOT", tmp_path)
    assert web.detail("pilot2_public") == committed
    assert committed["instructions"] == web.SYSTEM and committed["policyInstruction"] in web.GROUNDED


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


def test_try_it_sends_the_same_prompts_as_the_test(monkeypatch, tmp_path):
    committed = json.loads((web.ROOT / "web/data/live.json").read_text())
    data = load()
    monkeypatch.setattr(web, "ROOT", tmp_path)
    assert web.live() == committed
    for s in data["seeds"]:
        policy = committed["policy"][committed["questions"][s["id"]]["scheme"]]
        for v in VARIANTS:
            assert prompt_for(data, "baseline", s["v"][v]) == committed["instructions"]
            assert prompt_for(data, "grounded", s["v"][v]) == committed["grounded"].replace("{text}", policy)


ODD = ["", "FINAL: ", "**FINAL:** ₹1.80 lakh", "FINAL: १५,००० रुपये", "फाइनल: नहीं", "ఫైనల్: అవును", "FINAL ANSWER: 15 thousand", "FINAL: 15,000 (up from 10,000)",
       "FINAL: 125 days in 1 year", "FINAL: 10K", "FINAL: 10Kg", "FINAL: 5 or 6", "FINAL: Not eligible", "FINAL: NOTHING", "FINAL: UNSURE.", "FINAL: UNSUREक", "FINAL: YES\nFINAL: NO",
       "SEMIFINAL: YES", "FINAL - NO", "FINAL: FINAL: 250", "FINAL: <YES>", "FINAL: YES, because", "FINAL: २ लाख", "FINAL: 2.5 करोड़", "FINAL: 0", "FINAL: no money", "final: haan", "FINAL： 436।"]


def test_live_grading_matches_the_test():
    if not (node := shutil.which("node")):
        pytest.skip("Node.js is not installed")
    seeds = {s["id"]: s for s in load()["seeds"]}
    cells = [(q, text) for q in seeds for text in [*json.loads((web.REPLIES / f"{q}.json").read_text()).values(), *ODD]]
    cases = [[{k: seeds[q][k] for k in ("type", "gold", "stale")}, text, finish] for q, text in cells for finish in ("stop", "length")]
    script = ("import {readFileSync} from 'node:fs'; import {finalLine, grade} from './web/lib/score.ts';"
              "console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(([q, t, f]) => [finalLine(t), grade(q, t, f)])))")
    run = subprocess.run([node, "--experimental-strip-types", "--input-type=module", "-e", script],
                         input=json.dumps(cases), capture_output=True, text=True, cwd=web.ROOT)
    if "bad option" in run.stderr:
        pytest.skip("Needs Node.js 22.6 or later")
    assert run.returncode == 0, run.stderr
    assert json.loads(run.stdout) == [[final_line(t), grade(q, t, f)] for q, t, f in cases]
