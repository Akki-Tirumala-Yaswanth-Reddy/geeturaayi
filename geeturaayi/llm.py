"""Thin HTTP client for Groq and Gemini that respects quotas."""
import os
import re
import time

import httpx
from dotenv import load_dotenv

load_dotenv()


class QuotaExhausted(Exception):
    pass


def _seconds(s):
    units = {"h": 3600, "m": 60, "s": 1, "ms": 0.001}
    return sum(float(n) * units[u] for n, u in re.findall(r"([\d.]+)(ms|h|m|s)", s or ""))


def _request(model, system, user, temperature, seed, max_tokens):
    if model.startswith(("gemini", "gemma")):
        return (f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                {"x-goog-api-key": os.environ.get("GEMINI_API_KEY", "").strip()},
                {"systemInstruction": {"parts": [{"text": system}]},
                 "contents": [{"role": "user", "parts": [{"text": user}]}],
                 "generationConfig": {"temperature": temperature, "seed": seed, "maxOutputTokens": max_tokens}})
    return ("https://api.groq.com/openai/v1/chat/completions",
            {"Authorization": "Bearer " + os.environ.get("GROQ_API_KEY", "").strip()},
            {"model": model, "temperature": temperature, "seed": seed, "max_completion_tokens": max_tokens,
             "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})


def chat(model, system, user, temperature=0.0, seed=7, max_tokens=2000, retries=6):
    """Return {text, finish, usage, latency}. Raises QuotaExhausted when the daily limit is hit."""
    url, headers, body = _request(model, system, user, temperature, seed, max_tokens)
    for attempt in range(retries):
        start = time.time()
        try:
            r = httpx.post(url, headers=headers, json=body, timeout=120)
        except httpx.TransportError:
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code == 200:
            d = r.json()
            if model.startswith(("gemini", "gemma")):
                c = d["candidates"][0]
                text = "".join(p.get("text", "") for p in c.get("content", {}).get("parts", []) if not p.get("thought"))
                return {"text": text, "finish": c.get("finishReason"), "usage": d.get("usageMetadata"), "latency": time.time() - start}
            c = d["choices"][0]
            text = re.sub(r"(?s)<think>.*?</think>", "", c["message"].get("content") or "").strip()
            return {"text": text, "finish": c["finish_reason"], "usage": d["usage"], "latency": time.time() - start}
        if r.status_code == 429:
            if re.search(r"per day|RPD|TPD|PerDay", r.text):
                raise QuotaExhausted(model)
            time.sleep(min(60, float(r.headers.get("retry-after") or 15) + 1))
        elif r.status_code >= 500:
            time.sleep(5 * (attempt + 1))
        else:
            raise RuntimeError(f"{model} HTTP {r.status_code}: {r.text[:300]}")
    raise RuntimeError(f"{model}: gave up after {retries} attempts")
