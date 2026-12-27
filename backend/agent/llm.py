# """Streaming chat completions for any OpenAI-compatible API."""
# import json

# import httpx

# from app.config import env


# async def stream_completion(messages: list, tools: list):
#     """Yields ("token", text) while streaming, then ("done", {content, tool_calls, usage})."""
#     key = env("LLM_API_KEY")
#     if not key:
#         raise RuntimeError("Set LLM_API_KEY in backend/.env to use Genie")
#     body = {"model": env("LLM_MODEL", "llama-3.3-70b-versatile"), "messages": messages, "tools": tools,
#             "temperature": 0.2, "stream": True, "stream_options": {"include_usage": True}}
#     url = env("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/") + "/chat/completions"
#     content, calls, usage = "", {}, {}
#     async with httpx.AsyncClient(timeout=60) as client:
#         async with client.stream("POST", url, json=body, headers={"Authorization": f"Bearer {key}"}) as response:
#             if response.status_code != 200:
#                 detail = (await response.aread()).decode(errors="replace")[:300]
#                 raise RuntimeError(f"LLM error {response.status_code}: {detail}")
#             async for line in response.aiter_lines():
#                 if not line.startswith("data:") or line.endswith("[DONE]"):
#                     continue
#                 chunk = json.loads(line[5:])
#                 usage = chunk.get("usage") or usage
#                 for choice in chunk.get("choices") or []:
#                     delta = choice.get("delta") or {}
#                     if delta.get("content"):
#                         content += delta["content"]
#                         yield "token", delta["content"]
#                     for position, part in enumerate(delta.get("tool_calls") or []):
#                         index = part.get("index", position)
#                         call = calls.setdefault(index, {"id": "", "type": "function",
#                                                         "function": {"name": "", "arguments": ""}})
#                         call["id"] = part.get("id") or call["id"] or f"call_{index}"
#                         function = part.get("function") or {}
#                         call["function"]["name"] = function.get("name") or call["function"]["name"]
#                         call["function"]["arguments"] += function.get("arguments") or ""
#                         # Gemini sends extra fields that must be echoed back.
#                         if part.get("extra_content"):
#                             call["extra_content"] = part["extra_content"]
#     yield "done", {"content": content, "tool_calls": [calls[i] for i in sorted(calls)], "usage": usage}


"""Streaming chat completions for any OpenAI-compatible API."""
import asyncio
import json
import re

import httpx

from app.config import env


MAX_RETRIES = 3
MAX_WAIT_SECONDS = 30


def retry_delay(headers, detail: str) -> float:
    """Seconds the provider asks us to wait after a rate limit."""
    found = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", detail)
    if headers.get("retry-after", "").replace(".", "", 1).isdigit():
        return float(headers["retry-after"]) + 0.5
    if found:
        return int(found.group(1) or 0) * 60 + float(found.group(2)) + 0.5
    return 5.0


async def stream_completion(messages: list, tools: list):
    """Yields ("token", text) while streaming, then ("done", {content, tool_calls, usage})."""
    key = env("LLM_API_KEY")
    if not key:
        raise RuntimeError("Set LLM_API_KEY in backend/.env to use Genie")
    body = {"model": env("LLM_MODEL", "openai/gpt-oss-120b"), "messages": messages, "tools": tools,
            "temperature": 0.2, "stream": True, "stream_options": {"include_usage": True}}
    url = env("LLM_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/") + "/chat/completions"
    content, calls, usage = "", {}, {}
    if "gpt-oss" in body["model"]:
        body["reasoning_effort"] = "low"  # fewer tokens against the per-minute limit
    async with httpx.AsyncClient(timeout=60) as client:
        for attempt in range(MAX_RETRIES + 1):
            async with client.stream("POST", url, json=body, headers={"Authorization": f"Bearer {key}"}) as response:
                if response.status_code != 200:
                    detail = (await response.aread()).decode(errors="replace")
                    if response.status_code == 429:
                        delay = retry_delay(response.headers, detail)
                        if attempt < MAX_RETRIES and delay <= MAX_WAIT_SECONDS:
                            await asyncio.sleep(delay)
                            continue
                        raise RuntimeError("Genie is busy (the AI provider's free limit). Wait a minute and try again.")
                    raise RuntimeError(f"LLM error {response.status_code}: {detail[:300]}")
                async for line in response.aiter_lines():
                    if not line.startswith("data:") or line.endswith("[DONE]"):
                        continue
                    chunk = json.loads(line[5:])
                    usage = chunk.get("usage") or usage
                    for choice in chunk.get("choices") or []:
                        delta = choice.get("delta") or {}
                        if delta.get("content"):
                            content += delta["content"]
                            yield "token", delta["content"]
                        for position, part in enumerate(delta.get("tool_calls") or []):
                            index = part.get("index", position)
                            call = calls.setdefault(index, {"id": "", "type": "function",
                                                            "function": {"name": "", "arguments": ""}})
                            call["id"] = part.get("id") or call["id"] or f"call_{index}"
                            function = part.get("function") or {}
                            call["function"]["name"] = function.get("name") or call["function"]["name"]
                            call["function"]["arguments"] += function.get("arguments") or ""
                            # Gemini sends extra fields that must be echoed back.
                            if part.get("extra_content"):
                                call["extra_content"] = part["extra_content"]
            break
    yield "done", {"content": content, "tool_calls": [calls[i] for i in sorted(calls)], "usage": usage}