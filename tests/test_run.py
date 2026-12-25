"""Checks the runner with a fake model, so nothing is sent."""
import json
import threading
import time
from types import SimpleNamespace

import pytest

from geeturaayi import run

MODEL = "amazon/nova-2-lite-v1"
ARGS = SimpleNamespace(condition="baseline", variants=["en", "hi", "te"])


@pytest.fixture
def go(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "PACE", {"aicredits": (5, 0)})
    path = tmp_path / "r.jsonl"

    def start(chat, done=()):
        monkeypatch.setattr(run, "chat", chat)
        run.run_model(MODEL, run.load(), ARGS, path, set(done))

    return start, lambda: [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def answer(*_):
    return {"text": "ok\nFINAL: NO", "finish": "stop", "usage": {}, "latency": 0.1, "temperature": 0, "seed": 7}


def test_every_question_is_asked_once_with_up_to_five_open(go):
    start, rows = go
    lock, open_now, most = threading.Lock(), [0], [0]

    def slow(*a):
        with lock:
            open_now[0] += 1
            most[0] = max(most[0], open_now[0])
        time.sleep(0.005)
        with lock:
            open_now[0] -= 1
        return answer()

    start(slow)
    keys = [r["key"] for r in rows()]
    assert len(keys) == len(set(keys)) == 150
    assert 1 < most[0] <= 5
    before = len(keys)
    start(slow, done=keys)
    assert len(rows()) == before


@pytest.mark.parametrize("error, raises", [(run.QuotaExhausted("x"), False), (RuntimeError("HTTP 401"), True)])
def test_quota_or_an_error_stops_the_model(go, error, raises):
    start, rows = go
    calls = []

    def chat(*a):
        calls.append(1)
        if len(calls) > 20:
            raise error
        return answer()

    if raises:
        with pytest.raises(RuntimeError):
            start(chat)
    else:
        start(chat)
    assert len(rows()) == 20 and len(calls) <= 25


def test_requests_are_spaced(go, monkeypatch):
    start, _ = go
    monkeypatch.setattr(run, "PACE", {"aicredits": (5, 0.01)})
    times = []
    start(lambda *a: times.append(time.time()) or answer())
    assert max(times) - min(times) >= 149 * 0.01 * 0.95
