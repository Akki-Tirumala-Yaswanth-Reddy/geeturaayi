"""LangChain access to every model through AICredits (https://aicredits.in), which is billed in rupees.

Model names are AICredits IDs such as google/gemma-3-27b-it. chat() is what the experiment uses. For anything
new (chains, structured output, a LangGraph node), get_model() returns the ordinary LangChain chat model.
"""
import os
import re
import time
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()
BASE_URL = "https://api.aicredits.in/v1"

# The dashboard imports this module through run.py but never calls a model, so the
# LangChain packages are imported inside the functions to keep its start-up fast.


class QuotaExhausted(Exception):
    pass


@lru_cache(maxsize=None)
def get_model(model, temperature=0.0, seed=7, max_tokens=2000):
    """Return the LangChain chat model for an AICredits model ID. Client retries are off because chat() does them."""
    from langchain_openai import ChatOpenAI

    key = os.environ.get("AICREDITS_API_KEY", "").strip()
    if not key:
        raise RuntimeError("AICREDITS_API_KEY is empty. Add your key to .env.")
    return ChatOpenAI(  # AICredits uses the OpenAI chat format for every model
        model=model, base_url=BASE_URL, api_key=key, temperature=temperature, seed=seed,
        max_completion_tokens=max_tokens, timeout=120, max_retries=0, use_responses_api=False)


def chat(model, system, user, temperature=0.0, seed=7, max_tokens=2000, retries=6):
    """Return {text, finish, usage, latency}. Raises QuotaExhausted when the wallet or the key's budget is empty."""
    import openai

    llm = get_model(model, temperature, seed, max_tokens)
    for attempt in range(retries):
        start = time.time()
        try:
            msg = llm.invoke([("system", system), ("human", user)])
        except openai.APIConnectionError:
            time.sleep(5 * (attempt + 1))
            continue
        except openai.APIStatusError as e:
            if e.status_code == 402:
                raise QuotaExhausted(model) from e
            if e.status_code == 429:
                time.sleep(min(60, float(e.response.headers.get("retry-after") or 15) + 1))
            elif e.status_code >= 500:
                time.sleep(5 * (attempt + 1))
            else:
                raise RuntimeError(f"{model} HTTP {e.status_code}: {str(e)[:300]}") from e
            continue
        meta = msg.response_metadata
        return {"text": re.sub(r"(?s)<think>.*?</think>", "", msg.text).strip(), "finish": meta.get("finish_reason"),
                "usage": meta.get("token_usage"), "latency": time.time() - start}
    raise RuntimeError(f"{model}: gave up after {retries} attempts")
