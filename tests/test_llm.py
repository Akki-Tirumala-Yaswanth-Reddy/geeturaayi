"""Runs the real LangChain clients against a local fake server, so no quota or credit is used."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from geeturaayi import llm

GROQ, GEMINI, NOVA = "qwen/qwen3.8-27b", "gemini-3.1-flash-lite", "amazon/nova-2-lite-v1"
CLAUDE = "anthropic/claude-haiku-5.5"
SARVAM = "sarvam-105b"
MODELS = [GROQ, GEMINI, NOVA, CLAUDE, SARVAM]
OPENAI_STYLE = {"id": "x", "object": "chat.completion", "created": 1, "model": "x",
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": "<think>hmm</think>Hi\nFINAL: NO"}}],
                "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7}}
GOOGLE_STYLE = {"candidates": [{"content": {"role": "model", "parts": [{"text": "secret", "thought": True},
                                                                     {"text": "Hi\nFINAL: NO"}]},
                                "finishReason": "STOP"}],
                "modelVersion": GEMINI,
                "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 4, "totalTokenCount": 7}}
OK = {GROQ: OPENAI_STYLE, GEMINI: GOOGLE_STYLE, NOVA: OPENAI_STYLE, CLAUDE: OPENAI_STYLE, SARVAM: OPENAI_STYLE}


def error(status, message="something went wrong"):
    return {"error": {"code": status, "type": "some_error", "status": "SOME_ERROR", "message": message}}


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
    url = f"http://127.0.0.1:{httpd.server_port}"
    for name, value in {"GROQ_API_KEY": "test", "GEMINI_API_KEY": "test", "AICREDITS_API_KEY": "test", "SARVAM_API_KEY": "test",
                        "GROQ_API_BASE": url + "/groq", "GOOGLE_GEMINI_BASE_URL": url + "/google",
                        "LANGSMITH_TRACING": "false"}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setattr(llm, "AICREDITS_URL", url + "/aicredits")
    monkeypatch.setattr(llm, "SARVAM_URL", url + "/sarvam")
    monkeypatch.setattr(llm, "GROQ_MODELS", {GROQ})
    monkeypatch.setattr(llm, "NO_SAMPLING", set(llm.NO_SAMPLING))
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)
    llm.get_model.cache_clear()
    yield replies, seen, sleeps
    llm.get_model.cache_clear()
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize("model", MODELS)
def test_answer_hides_thinking(server, model):
    server[0].append((200, {}, OK[model]))
    out = llm.chat(model, "sys", "hello")
    assert out["text"] == "Hi\nFINAL: NO"
    assert out["finish"].lower() == "stop"
    assert out["usage"]["total_tokens"] == 7


@pytest.mark.parametrize("model, path, limit", [(GROQ, "/groq/", 2000), (NOVA, "/aicredits/", 8000)])
def test_request_goes_to_the_right_provider(server, model, path, limit):
    replies, seen, _ = server
    replies.append((200, {}, OK[model]))
    out = llm.chat(model, "sys", "hello")
    assert seen[0][0].startswith(path)
    body = seen[0][1]
    assert (body["model"], body["temperature"], body["seed"], body["max_completion_tokens"]) == (model, 0, 7, limit)
    assert body["messages"] == [{"role": "system", "content": "sys"}, {"role": "user", "content": "hello"}]
    assert (out["temperature"], out["seed"]) == (0, 7)


def test_sarvam_request(server):
    replies, seen, _ = server
    replies.append((200, {}, OK[SARVAM]))
    llm.chat(SARVAM, "sys", "hello")
    path, body = seen[0]
    assert path == "/sarvam/chat/completions"
    assert (body["model"], body["temperature"], body["seed"], body["max_tokens"]) == (SARVAM, 0, 7, 4096)
    assert body["reasoning_effort"] == "none"
    assert "max_completion_tokens" not in body


def test_qwen_goes_to_aicredits_by_default(server, monkeypatch):
    monkeypatch.setattr(llm, "GROQ_MODELS", set())
    server[0].append((200, {}, OK[GROQ]))
    llm.chat(GROQ, "sys", "hello")
    assert server[1][0][0].startswith("/aicredits/")


def test_gemini_request(server):
    replies, seen, _ = server
    replies.append((200, {}, OK[GEMINI]))
    llm.chat(GEMINI, "sys", "hello")
    path, body = seen[0]
    assert path.startswith("/google/") and GEMINI in path
    config = body["generationConfig"]
    assert (config["temperature"], config["seed"], config["maxOutputTokens"]) == (0, 7, 2000)
    assert body["systemInstruction"]["parts"] == [{"text": "sys"}]
    assert body["contents"] == [{"role": "user", "parts": [{"text": "hello"}]}]


@pytest.mark.parametrize("model", [CLAUDE, "openai/gpt-6-luna"])
def test_reasoning_models_get_no_temperature_or_seed(server, model):
    replies, seen, _ = server
    replies.append((200, {}, OPENAI_STYLE))
    out = llm.chat(model, "sys", "hello")
    assert seen[0][0].startswith("/aicredits/")
    assert "temperature" not in seen[0][1] and "seed" not in seen[0][1]
    assert out["temperature"] is None and out["seed"] is None


def test_rejected_temperature_is_dropped_and_remembered(server):
    replies, seen, _ = server
    replies += [(400, {}, error(400, "temperature is not supported")), (200, {}, OK[NOVA]), (200, {}, OK[NOVA])]
    assert llm.chat(NOVA, "sys", "hello")["temperature"] is None
    llm.chat(NOVA, "sys", "again")
    assert ["temperature" in body for _, body in seen] == [True, False, False]


@pytest.mark.parametrize("model, status, text", [
    (GROQ, 429, "Rate limit reached on requests per day (RPD): Limit 100"),
    (GEMINI, 429, "Quota exceeded: GenerateRequestsPerDayPerProjectPerModel-FreeTier"),
    (CLAUDE, 402, "Insufficient balance"), (SARVAM, 402, "insufficient_quota_error")])
def test_daily_quota_or_empty_wallet_stops_after_one_request(server, model, status, text):
    replies, seen, _ = server
    replies.append((status, {}, error(status, text)))
    with pytest.raises(llm.QuotaExhausted):
        llm.chat(model, "sys", "hello")
    assert len(seen) == 1


@pytest.mark.parametrize("model", MODELS)
def test_short_limits_and_server_errors_are_retried(server, model):
    replies, seen, sleeps = server
    replies += [(429, {"retry-after": "3"}, error(429)), (503, {}, error(503)), (200, {}, OK[model])]
    assert llm.chat(model, "sys", "hello")["text"].endswith("FINAL: NO")
    assert len(seen) == 3
    assert sleeps == [4, 10]


@pytest.mark.parametrize("model", MODELS)
@pytest.mark.parametrize("status", [400, 401])
def test_errors_that_need_a_person_are_not_retried(server, model, status):
    replies, seen, _ = server
    replies.append((status, {}, error(status)))
    with pytest.raises(RuntimeError, match=f"HTTP {status}"):
        llm.chat(model, "sys", "hello")
    assert len(seen) == 1


@pytest.mark.parametrize("model", MODELS)
def test_unreachable_server_is_retried(server, monkeypatch, model):
    monkeypatch.setenv("GROQ_API_BASE", "http://127.0.0.1:1")
    monkeypatch.setenv("GOOGLE_GEMINI_BASE_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(llm, "AICREDITS_URL", "http://127.0.0.1:1")
    monkeypatch.setattr(llm, "SARVAM_URL", "http://127.0.0.1:1")
    with pytest.raises(RuntimeError, match="gave up after 2"):
        llm.chat(model, "sys", "hello", retries=2)
    assert server[2] == [5, 10]


@pytest.mark.parametrize("model, name", [(GROQ, "GROQ_API_KEY"), (GEMINI, "GEMINI_API_KEY"), (NOVA, "AICREDITS_API_KEY"), (SARVAM, "SARVAM_API_KEY")])
def test_missing_key_is_explained(server, monkeypatch, model, name):
    monkeypatch.setenv(name, "")
    with pytest.raises(RuntimeError, match=f"{name} is empty"):
        llm.chat(model, "sys", "hello")
    assert server[1] == []
