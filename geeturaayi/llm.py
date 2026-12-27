"""LangChain access to every model the project uses.

  gemini-... and gemma-...   Google, with GEMINI_API_KEY
  sarvam-...                 Sarvam (https://sarvam.ai), with SARVAM_API_KEY
  names in GROQ_MODELS       Groq, with GROQ_API_KEY (an optional setting, empty by default)
  everything else            AICredits (https://aicredits.in, billed in rupees), with AICREDITS_API_KEY

chat() is what the experiment uses. For anything new (chains, structured output, a LangGraph node),
get_model() returns the ordinary LangChain chat model.
"""
import os
import re
import time
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()
AICREDITS_URL = "https://api.aicredits.in/v1"
SARVAM_URL = "https://api.sarvam.ai/v2"
GROQ_MODELS = set(os.environ.get("GROQ_MODELS", "").split())  # empty unless you list models to run on Groq's free plan
# These always reason, and their makers reject a temperature setting. chat() adds any other model that turns out to.
NO_SAMPLING = {"anthropic/claude-haiku-5.5", "openai/gpt-6-luna"}

# The dashboard imports this module through run.py but never calls a model, so the
# LangChain packages are imported inside the functions to keep its start-up fast.


class QuotaExhausted(Exception):
    pass


def provider(model):
    if model.startswith(("gemini", "gemma")):
        return "google"
    if model.startswith("sarvam-"):
        return "sarvam"
    return "groq" if model in GROQ_MODELS else "aicredits"


def _key(name):
    key = os.environ.get(name, "").strip()
    if not key:
        raise RuntimeError(f"{name} is empty. Add your key to .env.")
    return key


@lru_cache(maxsize=None)
def get_model(model, temperature=0.0, seed=7, max_tokens=2000):
    """Return the LangChain chat model for a model name. Client retries are off because chat() does them."""
    if provider(model) == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model, api_key=_key("GEMINI_API_KEY"), temperature=temperature, seed=seed,
            max_output_tokens=max_tokens, timeout=120, max_retries=1)  # 1 means one attempt; 0 means Google's default
    if provider(model) == "groq":
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            model=model, api_key=_key("GROQ_API_KEY"), temperature=temperature, timeout=120, max_retries=0,
            model_kwargs={"seed": seed, "max_completion_tokens": max_tokens})
        # ChatGroq turns 0 into 1e-8. Put 0 back so new answers use the same settings as the saved ones.
        llm.temperature = temperature
        return llm
    from langchain_openai import ChatOpenAI

    if provider(model) == "sarvam":
        # Sarvam names the limit max_tokens, which ChatOpenAI would rename. "none" turns thinking off (null does not):
        # with it on, one short question used all 4096 tokens a new account allows and gave no answer.
        return ChatOpenAI(
            model=model, base_url=SARVAM_URL, api_key=_key("SARVAM_API_KEY"), temperature=temperature, seed=seed,
            extra_body={"max_tokens": max_tokens, "reasoning_effort": "none"}, timeout=300, max_retries=0, use_responses_api=False)
    return ChatOpenAI(  # AICredits uses the OpenAI chat format for every model
        model=model, base_url=AICREDITS_URL, api_key=_key("AICREDITS_API_KEY"), temperature=temperature, seed=seed,
        max_completion_tokens=max_tokens, timeout=300, max_retries=0, use_responses_api=False)


def _http_error(e):
    """Return (status, message, headers) from a provider error, or None if it is not an HTTP error."""
    for x in (e, e.__cause__):  # LangChain wraps some provider errors, keeping the original as the cause
        for status in (getattr(x, "status_code", None), getattr(x, "code", None)):
            if isinstance(status, int):
                return status, str(x), getattr(getattr(x, "response", None), "headers", None) or {}
    return None


def chat(model, system, user, temperature=0.0, seed=7, max_tokens=None, retries=6):
    """Return {text, finish, usage, latency, temperature, seed}, where the last two are None if they were not sent.

    Raises QuotaExhausted when a daily limit is hit or the AICredits or Sarvam credit has run out.
    """
    import groq
    import httpx
    import httpx2  # the Google client uses this fork of httpx
    import openai

    # Reasoning counts towards the limit, so models that may reason get more room before the answer is cut off.
    max_tokens = max_tokens or {"aicredits": 8000, "sarvam": 4096}.get(provider(model), 2000)  # 4096 is the most a new Sarvam account allows
    for attempt in range(retries):
        if model in NO_SAMPLING:
            temperature = seed = None
        llm = get_model(model, temperature, seed, max_tokens)
        start = time.time()
        try:
            msg = llm.invoke([("system", system), ("human", user)])
        except (groq.APIConnectionError, openai.APIConnectionError, httpx.TransportError, httpx2.TransportError):
            time.sleep(5 * (attempt + 1))
            continue
        except Exception as e:
            error = _http_error(e)
            if error is None:
                raise
            status, message, headers = error
            if status == 402 or status == 429 and re.search(r"per day|RPD|TPD|PerDay", message):
                raise QuotaExhausted(model) from e
            if status == 429:
                time.sleep(min(60, float(headers.get("retry-after") or 15) + 1))
            elif status >= 500:
                time.sleep(5 * (attempt + 1))
            elif status == 400 and model not in NO_SAMPLING and re.search(r"temperature|seed", message, re.I):
                NO_SAMPLING.add(model)
            else:
                raise RuntimeError(f"{model} HTTP {status}: {message[:300]}") from e
            continue
        meta = msg.response_metadata
        return {"text": re.sub(r"(?s)<think>.*?</think>", "", msg.text).strip(), "finish": meta.get("finish_reason"),
                "usage": meta.get("token_usage") or msg.usage_metadata, "latency": time.time() - start,
                "temperature": temperature, "seed": seed}
    raise RuntimeError(f"{model}: gave up after {retries} attempts")
