"""
llm.py — ONE interface, four providers behind it.   (task w03.7)

THE GOAL, in one sentence:
    every script you write from now on calls llm.chat(...), and choosing
    Gemini vs Groq vs OpenRouter vs Ollama is ONE argument, not a rewrite.

WHY IT WORKS AT ALL:
    all four providers accept the SAME request body at /chat/completions.
    They differ only in base_url + api_key + model name. So there is one
    adapter here, not four.

RUN IT:
    uv run --env-file .env python llm.py
"""

import json
import os

import httpx
from pydantic import ValidationError

# ──────────────────────────────────────────────────────────────────────
# The whole "four providers" thing is this dict. Nothing more.
#   base_url, env var holding the key, default model
# ──────────────────────────────────────────────────────────────────────
PROVIDERS = {
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "GEMINI_API_KEY",
        "gemini-3.6-flash",          # whatever worked for you in 03structured_output.py
    ),
    "groq": (
        "https://api.groq.com/openai/v1",
        "GROQ_API_KEY",              # free key: https://console.groq.com
        "llama-3.3-70b-versatile",
    ),
    "openrouter": (
        "https://openrouter.ai/api/v1",
        "OPENROUTER_API_KEY",
        "meta-llama/llama-3.3-70b-instruct",
    ),
    "ollama": (
        "http://localhost:11434/v1",
        None,                        # local, no key
        "llama3.2",
    ),
}


def _request(messages, provider, model, temperature, stream, extra=None):
    """Build the POST that every provider shares. The heart of the module."""
    base_url, key_env, default_model = PROVIDERS[provider]
    api_key = os.getenv(key_env) if key_env else "ollama"

    if key_env and not api_key:
        raise RuntimeError(f"{provider}: set {key_env} in your .env")

    body = {
        "model": model or default_model,
        "messages": messages,
        "temperature": temperature,
        "stream": stream,
    }
    if extra:
        body.update(extra)

    return (
        f"{base_url}/chat/completions",
        {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        body,
    )


# ──────────────────────────────────────────────────────────────────────
# STEP 1 — DONE for you. Read it, then run the file.
# ──────────────────────────────────────────────────────────────────────
def chat(messages, *, provider="gemini", model=None, temperature=0.7) -> str:
    """Send a messages array, get a string back. One POST, no SDK."""
    url, headers, body = _request(messages, provider, model, temperature, stream=False)

    r = httpx.post(url, headers=headers, json=body, timeout=60)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


# ──────────────────────────────────────────────────────────────────────
# STEP 2 — YOURS. ~40 min.
#
# Same POST, but "stream": True, and the response arrives as SSE:
#     data: {"choices":[{"delta":{"content":"Hello"}}]}
#     data: {"choices":[{"delta":{"content":" there"}}]}
#     data: [DONE]
#
# You already parsed this shape in 03httpx and SERVED it in 04fast_api.
# Hints:
#   - with httpx.stream("POST", url, headers=..., json=body) as r:
#   - for line in r.iter_lines():
#   - skip empty lines; strip the leading "data: "
#   - break when the payload is "[DONE]"
#   - json.loads(payload)["choices"][0]["delta"].get("content")  may be None
#   - yield the text chunks (make this a generator)
# ──────────────────────────────────────────────────────────────────────
async def stream(messages, *, provider="gemini", model=None, temperature=0.7):
    url, headers, body = _request(messages, provider, model, temperature, stream=True)
    async with httpx.AsyncClient(timeout=None) as client: # stream connection 
        async with client.stream("POST" ,url, headers=headers, json=body) as response: # model connection 
            response.raise_for_status()

            async for line in response.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                payload = line[len("data: "):]
                if payload.strip() == "[DONE]":
                    break
                delta = json.loads(payload)["choices"][0].get("delta", {})
                if token := delta.get("content"):
                    yield token


# ──────────────────────────────────────────────────────────────────────
# STEP 3 — YOURS. ~40 min.
#
# Goal: structured(msgs, Recipe) -> a validated Recipe, on ALL FOUR
# providers. Native schema support varies, so the PORTABLE way is:
#   1. append the JSON schema to the prompt (schema.model_json_schema())
#   2. temperature=0
#   3. schema.model_validate_json(text)
#   4. on pydantic.ValidationError, retry up to `retries` times, feeding
#      the error message back into the conversation
#
# That retry loop is what makes the interface identical across providers,
# and it is the answer to this week's checkpoint question.
# ──────────────────────────────────────────────────────────────────────
def structured(messages, schema, *, provider="gemini", model=None, retries=2):
    """Return a validated `schema` instance, portably, from any provider.

    Strategy (works even where the provider has no native JSON mode):
      1. tell the model the exact shape by putting the schema in the prompt
      2. temperature=0 so it is as deterministic as possible
      3. parse + validate with pydantic
      4. if that fails, hand the model its own bad output and the error,
         and ask again — up to `retries` extra attempts
    """
    schema_text = json.dumps(schema.model_json_schema(), indent=2)

    # Copy the caller's messages so we never mutate their list, then append
    # the instruction that pins down the output shape.
    convo = messages + [
        {
            "role": "user",
            "content": (
                "Reply with ONLY a JSON object matching this schema. "
                "No prose, no markdown fences.\n\n" + schema_text
            ),
        }
    ]

    last_error = None
    for _ in range(retries + 1):
        text = chat(convo, provider=provider, model=model, temperature=0)
        try:
            return schema.model_validate_json(text)
        except ValidationError as e:
            last_error = e
            # Show the model what it produced and exactly why it was rejected,
            # so the next attempt is a correction, not a blind retry.
            convo = convo + [
                {"role": "assistant", "content": text},
                {
                    "role": "user",
                    "content": (
                        f"That did not validate:\n{e}\n"
                        "Return corrected JSON only."
                    ),
                },
            ]

    raise ValueError(
        f"{provider}: still invalid after {retries} retries"
    ) from last_error


import asyncio
async def main():
    async for token in stream(msgs, provider="gemini"):
        print(token, end="", flush=True)

if __name__ == "__main__":
    msgs = [{"role": "user", "content": "Please tell me why sky is blues?."}]
    # print("gemini ->", chat(msgs, provider="openrouter"))
    asyncio.run(main())
    # print("gemini ->", stream(msgs, provider="openrouter"))
