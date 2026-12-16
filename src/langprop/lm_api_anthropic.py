"""Claude (Anthropic API) backend for LangProp's LLM calls.

Selected with LLM_PROVIDER=anthropic (environment variable or .env); LangAPI.call_llm in lm_api.py dispatches here.
Settings (environment variable first, then .env):
  ANTHROPIC_API_KEY     the API key (put it in .env, which git ignores; never commit it)
  ANTHROPIC_MODEL       e.g. claude-opus-5-5, claude-haiku-5-5 (default: claude-opus-5-5)
  ANTHROPIC_EFFORT      low | medium | high | xhigh | max (default: medium, the API default of both models above).
                        Thinking can't be turned off on these models; effort sets how much they think.
  ANTHROPIC_MAX_TOKENS  cap on thinking + reply tokens per response (default: 32000)
  LLM_USAGE_LOG         JSONL file that gets one line per API call: tokens, latency, stop reason
                        (default: $SAVE_PATH/llm_usage.jsonl, or ./llm_usage.jsonl)
  LLM_MAX_CALLS         stop the process once this many API calls were made (a cost cap for trial runs; default: none)

The API returns one response per request, so LangProp's n responses per query are n concurrent requests.
A response cut off by max_tokens or declined (stop_reason "refusal") is returned as it is (possibly without code),
so LangProp scores it like any other bad candidate instead of retrying the same prompt forever.
"""
import hashlib
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import List

import anthropic

_client = None
_lock = threading.Lock()
_n_calls = 0


def _setting(config, name, default=None):
    return os.environ.get(name) or config.get(name) or default


def _get_client(config):
    global _client
    with _lock:
        if _client is None:
            _client = anthropic.Anthropic(api_key=_setting(config, "ANTHROPIC_API_KEY"), timeout=600.0, max_retries=2)
    return _client


def _split_system(messages):
    system = "".join(m["content"] for m in messages if m["role"] == "system").strip()
    turns = [{"role": m["role"], "content": m["content"]} for m in messages if m["role"] != "system"]
    return system, turns


def _count_call(config):
    global _n_calls
    max_calls = _setting(config, "LLM_MAX_CALLS")
    with _lock:
        if max_calls and _n_calls >= int(max_calls):
            print(f"LLM_MAX_CALLS={max_calls} reached. Stopping the run. Current time: {datetime.now()}", flush=True)
            sys.stdout.flush()
            os._exit(3)
        _n_calls += 1
        return _n_calls


def _log_usage(config, record):
    path = _setting(config, "LLM_USAGE_LOG") or os.path.join(os.environ.get("SAVE_PATH", "."), "llm_usage.jsonl")
    with _lock:
        with open(path, "a") as f:
            f.write(json.dumps(record) + "\n")


def _call_once(config, system, turns, prompt_sha1, prompt_chars, index, n):
    model = _setting(config, "ANTHROPIC_MODEL", "claude-opus-5-5")
    effort = _setting(config, "ANTHROPIC_EFFORT", "medium")
    max_tokens = int(_setting(config, "ANTHROPIC_MAX_TOKENS", 32000))
    call_id = _count_call(config)
    client = _get_client(config)

    kwargs = dict(model=model, max_tokens=max_tokens, messages=turns, output_config={"effort": effort})
    if system:
        kwargs["system"] = system

    started = datetime.now()
    t0 = time.time()
    if model.startswith("claude-haiku"):
        # Claude Haiku 5.5 has no server-side fallback for declined requests
        with client.messages.stream(**kwargs) as stream:
            message = stream.get_final_message()
    else:
        # A declined request is re-run on the model Anthropic recommends for that case (served model is logged)
        with client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs) as stream:
            message = stream.get_final_message()
    latency = time.time() - t0

    text = "".join(block.text for block in message.content if block.type == "text")
    usage = message.usage
    iterations = getattr(usage, "iterations", None) or []
    record = {
        "call_id": call_id,
        "started": started.isoformat(timespec="seconds"),
        "latency_s": round(latency, 2),
        "model": model,
        "served_model": message.model,
        "fallback_ran": any(getattr(it, "type", None) == "fallback_message" for it in iterations),
        "effort": effort,
        "max_tokens": max_tokens,
        "stop_reason": message.stop_reason,
        "refusal_category": getattr(getattr(message, "stop_details", None), "category", None),
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "cache_creation_input_tokens": getattr(usage, "cache_creation_input_tokens", None),
        "cache_read_input_tokens": getattr(usage, "cache_read_input_tokens", None),
        "prompt_chars": prompt_chars,
        "response_chars": len(text),
        "prompt_sha1": prompt_sha1,
        "response_index": index,
        "responses_per_query": n,
        "request_id": getattr(message, "_request_id", None),
    }
    _log_usage(config, record)
    if message.stop_reason != "end_turn":
        print(f"Claude response {call_id} stopped with {message.stop_reason} "
              f"(category: {record['refusal_category']}). It is used as it is.", flush=True)
    return text


def call_claude(messages: List[dict], n: int = 1, config=None) -> List[str]:
    config = config or {}
    system, turns = _split_system(messages)
    prompt = "\n".join(m["content"] for m in messages)
    prompt_sha1 = hashlib.sha1(prompt.encode("utf-8")).hexdigest()
    with ThreadPoolExecutor(max_workers=n) as pool:
        futures = [pool.submit(_call_once, config, system, turns, prompt_sha1, len(prompt), i, n) for i in range(n)]
        return [future.result() for future in futures]
