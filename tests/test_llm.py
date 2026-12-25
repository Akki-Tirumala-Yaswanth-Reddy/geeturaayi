"""Runs the real LangChain client against a local fake server, so no credit is used."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from geeturaayi import llm

MODEL = "google/gemma-3-27b-it"
OK = {"id": "x", "object": "chat.completion", "created": 1, "model": MODEL,
      "choices": [{"index": 0, "finish_reason": "stop",
                   "message": {"role": "assistant", "content": "<think>hmm</think>Hi\nFINAL: NO"}}],
      "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7}}


def error(status):
    return {"error": {"code": status, "type": "some_error", "message": "something went wrong"}}


@pytest.fixture
def server(monkeypatch):
    """Answers with the queued (status, headers, body) replies and records what was sent."""
    replies, seen, sleeps = [], [], []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            seen.append((self.path, json.loads(self.rfile.read(int(self.headers["content-length"])))))
            status, headers, body = replies.pop(0)
            data = json.dumps(body).encode()
            self.send_response(status)
            for k, v in {"content-type": "application/json", "content-length": str(len(data)), **headers}.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    monkeypatch.setenv("AICREDITS_API_KEY", "test")
    monkeypatch.setenv("LANGSMITH_TRACING", "false")
    monkeypatch.setattr(llm, "BASE_URL", f"http://127.0.0.1:{httpd.server_port}/v1")
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)
    llm.get_model.cache_clear()
    yield replies, seen, sleeps
    llm.get_model.cache_clear()
    httpd.shutdown()
    httpd.server_close()


def test_answer_hides_thinking(server):
    server[0].append((200, {}, OK))
    out = llm.chat(MODEL, "sys", "hello")
    assert (out["text"], out["finish"], out["usage"]["total_tokens"]) == ("Hi\nFINAL: NO", "stop", 7)


def test_request_settings_are_the_ones_the_pilot_used(server):
    replies, seen, _ = server
    replies.append((200, {}, OK))
    llm.chat(MODEL, "sys", "hello")
    path, body = seen[0]
    assert path == "/v1/chat/completions"
    assert (body["model"], body["temperature"], body["seed"], body["max_completion_tokens"]) == (MODEL, 0, 7, 2000)
    assert body["messages"] == [{"role": "system", "content": "sys"}, {"role": "user", "content": "hello"}]


def test_empty_wallet_stops_after_one_request(server):
    replies, seen, _ = server
    replies.append((402, {}, error(402)))
    with pytest.raises(llm.QuotaExhausted):
        llm.chat(MODEL, "sys", "hello")
    assert len(seen) == 1


def test_rate_limits_and_server_errors_are_retried(server):
    replies, seen, sleeps = server
    replies += [(429, {"retry-after": "3"}, error(429)), (502, {}, error(502)), (200, {}, OK)]
    assert llm.chat(MODEL, "sys", "hello")["text"].endswith("FINAL: NO")
    assert len(seen) == 3
    assert sleeps == [4, 10]


@pytest.mark.parametrize("status", [400, 401, 403])
def test_errors_that_need_a_person_are_not_retried(server, status):
    replies, seen, _ = server
    replies.append((status, {}, error(status)))
    with pytest.raises(RuntimeError, match=f"HTTP {status}"):
        llm.chat(MODEL, "sys", "hello")
    assert len(seen) == 1


def test_unreachable_server_is_retried(server, monkeypatch):
    monkeypatch.setattr(llm, "BASE_URL", "http://127.0.0.1:1")
    with pytest.raises(RuntimeError, match="gave up after 2"):
        llm.chat(MODEL, "sys", "hello", retries=2)
    assert server[2] == [5, 10]


def test_missing_key_is_explained(server, monkeypatch):
    monkeypatch.setenv("AICREDITS_API_KEY", "")
    with pytest.raises(RuntimeError, match="Add your key to .env"):
        llm.chat(MODEL, "sys", "hello")
    assert server[1] == []
