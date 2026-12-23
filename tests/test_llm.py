"""Runs the real LangChain clients against a local fake server, so no quota is used."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from geeturaayi import llm

GROQ, GEMINI, BEDROCK = "openai/gpt-oss-20b", "gemini-3.1-flash-lite", "bedrock/openai.gpt-oss-20b-1:0"
OK = {
    GROQ: {"id": "x", "object": "chat.completion", "created": 1, "model": GROQ,
           "choices": [{"index": 0, "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "<think>hmm</think>Hi\nFINAL: NO"}}],
           "usage": {"prompt_tokens": 3, "completion_tokens": 4, "total_tokens": 7}},
    GEMINI: {"candidates": [{"content": {"role": "model", "parts": [{"text": "secret", "thought": True},
                                                                   {"text": "Hi\nFINAL: NO"}]},
                             "finishReason": "STOP"}],
             "modelVersion": GEMINI,
             "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 4, "totalTokenCount": 7}},
    BEDROCK: {"output": {"message": {"role": "assistant", "content": [
                  {"reasoningContent": {"reasoningText": {"text": "secret"}}}, {"text": "Hi\nFINAL: NO"}]}},
              "stopReason": "end_turn", "usage": {"inputTokens": 3, "outputTokens": 4, "totalTokens": 7},
              "metrics": {"latencyMs": 1}},
}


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
    for name, value in {"GROQ_API_KEY": "test", "GEMINI_API_KEY": "test", "GROQ_API_BASE": url,
                        "GOOGLE_GEMINI_BASE_URL": url, "LANGSMITH_TRACING": "false",
                        "AWS_ENDPOINT_URL_BEDROCK_RUNTIME": url, "AWS_REGION": "ap-south-1",
                        "AWS_ACCESS_KEY_ID": "test", "AWS_SECRET_ACCESS_KEY": "test"}.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)
    llm.get_model.cache_clear()
    yield replies, seen, sleeps
    llm.get_model.cache_clear()
    httpd.shutdown()
    httpd.server_close()


@pytest.mark.parametrize("model", [GROQ, GEMINI, BEDROCK])
def test_answer_hides_thinking(server, model):
    server[0].append((200, {}, OK[model]))
    out = llm.chat(model, "sys", "hello")
    assert out["text"] == "Hi\nFINAL: NO"
    assert out["finish"].lower() in ("stop", "end_turn")
    assert out["usage"]["total_tokens"] == 7


def test_request_settings_are_the_ones_the_pilot_used(server):
    replies, seen, _ = server
    replies += [(200, {}, OK[GROQ]), (200, {}, OK[GEMINI])]
    llm.chat(GROQ, "sys", "hello")
    llm.chat(GEMINI, "sys", "hello")
    groq, gemini = seen[0][1], seen[1][1]
    assert (groq["model"], groq["temperature"], groq["seed"], groq["max_completion_tokens"]) == (GROQ, 0, 7, 2000)
    assert groq["messages"] == [{"role": "system", "content": "sys"}, {"role": "user", "content": "hello"}]
    assert GEMINI in seen[1][0]
    config = gemini["generationConfig"]
    assert (config["temperature"], config["seed"], config["maxOutputTokens"]) == (0, 7, 2000)
    assert gemini["systemInstruction"]["parts"] == [{"text": "sys"}]
    assert gemini["contents"] == [{"role": "user", "parts": [{"text": "hello"}]}]


def test_bedrock_request(server):
    replies, seen, _ = server
    replies.append((200, {}, OK[BEDROCK]))
    llm.chat(BEDROCK, "sys", "hello")
    path, body = seen[0]
    assert "gpt-oss-20b-1" in path and "bedrock/" not in path
    assert body["inferenceConfig"] == {"maxTokens": 2000, "temperature": 0.0}
    assert body["system"] == [{"text": "sys"}]
    assert body["messages"] == [{"role": "user", "content": [{"text": "hello"}]}]


@pytest.mark.parametrize("model, text", [
    (GROQ, "Rate limit reached on requests per day (RPD): Limit 100"),
    (GEMINI, "Quota exceeded: GenerateRequestsPerDayPerProjectPerModel-FreeTier"),
    (BEDROCK, "Too many tokens per day, please wait before trying again.")])
def test_daily_quota_stops_after_one_request(server, model, text):
    replies, seen, _ = server
    replies.append((429, {}, {"message": text, "error": {"code": 429, "message": text, "status": "RESOURCE_EXHAUSTED"}}))
    with pytest.raises(llm.QuotaExhausted):
        llm.chat(model, "sys", "hello")
    assert len(seen) == 1


@pytest.mark.parametrize("model", [GROQ, GEMINI, BEDROCK])
def test_short_limits_and_server_errors_are_retried(server, model):
    replies, seen, sleeps = server
    error = {"error": {"code": 429, "message": "slow down", "status": "X"}}
    replies += [(429, {"retry-after": "3"}, error), (503, {}, error), (200, {}, OK[model])]
    assert llm.chat(model, "sys", "hello")["text"].endswith("FINAL: NO")
    assert len(seen) == 3
    assert sleeps == [4, 10]


@pytest.mark.parametrize("model", [GROQ, GEMINI, BEDROCK])
def test_bad_request_is_not_retried(server, model):
    replies, seen, _ = server
    replies.append((400, {}, {"error": {"code": 400, "message": "bad", "status": "INVALID_ARGUMENT"}}))
    with pytest.raises(RuntimeError, match="HTTP 400"):
        llm.chat(model, "sys", "hello")
    assert len(seen) == 1


@pytest.mark.parametrize("model", [GROQ, GEMINI, BEDROCK])
def test_unreachable_server_is_retried(server, monkeypatch, model):
    for name in ("GROQ_API_BASE", "GOOGLE_GEMINI_BASE_URL", "AWS_ENDPOINT_URL_BEDROCK_RUNTIME"):
        monkeypatch.setenv(name, "http://127.0.0.1:1")
    with pytest.raises(RuntimeError, match="gave up after 2"):
        llm.chat(model, "sys", "hello", retries=2)
    assert server[2] == [5, 10]
