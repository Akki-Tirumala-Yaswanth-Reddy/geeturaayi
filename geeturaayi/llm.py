"""LangChain access to Groq, Gemini and Amazon Bedrock that respects quotas.

Bedrock models are written bedrock/<model ID>, such as bedrock/openai.gpt-oss-120b-1:0.

chat() is what the experiment uses. For anything new (chains, structured output, a LangGraph node),
get_model() returns the ordinary LangChain chat model.
"""
import os
import re
import time
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

# The dashboard imports this module through run.py but never calls a model, so the
# LangChain packages are imported inside the functions to keep its start-up fast.


class QuotaExhausted(Exception):
    pass


@lru_cache(maxsize=None)
def get_model(model, temperature=0.0, seed=7, max_tokens=2000):
    """Return the LangChain chat model for a model name. Client retries are off because chat() does them."""
    if model.startswith(("gemini", "gemma")):
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model, api_key=os.environ.get("GEMINI_API_KEY", "").strip(), temperature=temperature,
            seed=seed, max_output_tokens=max_tokens, timeout=120, max_retries=1)  # 1 means one attempt; 0 means Google's default
    if model.startswith("bedrock/"):
        from botocore.config import Config
        from langchain_aws import ChatBedrockConverse

        # AWS_PROFILE and AWS_REGION come from .env. Bedrock's Converse API has no seed setting, so seed is not sent.
        return ChatBedrockConverse(
            model=model.removeprefix("bedrock/"), region_name=os.environ.get("AWS_REGION") or None,
            temperature=temperature, max_tokens=max_tokens,
            config=Config(connect_timeout=10, read_timeout=120, retries={"total_max_attempts": 1}))
    from langchain_groq import ChatGroq

    llm = ChatGroq(
        model=model, api_key=os.environ.get("GROQ_API_KEY", "").strip(), temperature=temperature,
        timeout=120, max_retries=0, model_kwargs={"seed": seed, "max_completion_tokens": max_tokens})
    # ChatGroq turns 0 into 1e-8. Put 0 back so new answers use the same settings as the saved ones.
    llm.temperature = temperature
    return llm


def _http_error(e):
    """Return (status, message, headers) from a provider error, or None if it is not an HTTP error."""
    for x in (e, e.__cause__):  # LangChain wraps some provider errors, keeping the original as the cause
        if isinstance(getattr(x, "response", None), dict) and "ResponseMetadata" in x.response:  # AWS
            aws = x.response["ResponseMetadata"]
            # AWS reports a busy model as 424 or 408, which are worth another try like a server error.
            busy = x.response.get("Error", {}).get("Code") in ("ModelTimeoutException", "ModelNotReadyException")
            return 503 if busy else aws.get("HTTPStatusCode", 0), str(x), aws.get("HTTPHeaders") or {}
        for status in (getattr(x, "status_code", None), getattr(x, "code", None)):
            if isinstance(status, int):
                return status, str(x), getattr(getattr(x, "response", None), "headers", None) or {}
    return None


def chat(model, system, user, temperature=0.0, seed=7, max_tokens=2000, retries=6):
    """Return {text, finish, usage, latency}. Raises QuotaExhausted when the daily limit is hit."""
    import groq
    import httpx
    import httpx2  # the Google client uses this fork of httpx
    from botocore.exceptions import ConnectionError as AWSConnectionError, HTTPClientError

    llm = get_model(model, temperature, seed, max_tokens)
    for attempt in range(retries):
        start = time.time()
        try:
            msg = llm.invoke([("system", system), ("human", user)])
        except (groq.APIConnectionError, httpx.TransportError, httpx2.TransportError,
                AWSConnectionError, HTTPClientError):
            time.sleep(5 * (attempt + 1))
            continue
        except Exception as e:
            error = _http_error(e)
            if error is None:
                raise
            status, message, headers = error
            if status == 429:
                if re.search(r"per day|RPD|TPD|PerDay", message):
                    raise QuotaExhausted(model) from e
                time.sleep(min(60, float(headers.get("retry-after") or 15) + 1))
            elif status >= 500:
                time.sleep(5 * (attempt + 1))
            else:
                raise RuntimeError(f"{model} HTTP {status}: {message[:300]}") from e
            continue
        meta = msg.response_metadata
        return {"text": re.sub(r"(?s)<think>.*?</think>", "", msg.text).strip(),
                "finish": meta.get("finish_reason") or meta.get("stopReason"),
                "usage": meta.get("token_usage") or msg.usage_metadata, "latency": time.time() - start}
    raise RuntimeError(f"{model}: gave up after {retries} attempts")
