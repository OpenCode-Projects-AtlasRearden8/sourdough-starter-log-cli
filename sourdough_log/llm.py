"""Optional OpenAI-compatible summarizer.

Defaults to a local Ollama server, so nothing leaves the machine unless the
user points SOURDOUGH_LLM_BASE_URL at another endpoint. No keys are stored by
this package; an optional key is read from the environment if a remote host
requires one.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict

from .analysis import changes_summary, suggest_timing


DEFAULT_BASE_URL = "http://localhost:11434/v1"
DEFAULT_MODEL = "llama3.2"


def build_prompt(data: Dict[str, Any]) -> str:
    bakes = data.get("bakes", [])
    feedings = data.get("feedings", [])
    suggestion_lines = "\n".join(f"- {line}" for line in suggest_timing(data))
    return (
        "You are a calm, plain-English sourdough coach. Using ONLY the notes "
        "below, summarize what changed recently and give one concrete next "
        "adjustment. Do not invent data. Keep it under 120 words.\n\n"
        f"Records: {len(feedings)} feedings, {len(bakes)} bakes.\n\n"
        f"Recent changes:\n{changes_summary(data)}\n\n"
        f"Computed suggestions:\n{suggestion_lines}\n"
    )


def summarize(
    data: Dict[str, Any],
    *,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    timeout: float = 30.0,
) -> str:
    """Call an OpenAI-compatible chat endpoint and return the summary text."""
    base = (base_url or os.environ.get("SOURDOUGH_LLM_BASE_URL") or DEFAULT_BASE_URL)
    model_name = model or os.environ.get("SOURDOUGH_LLM_MODEL") or DEFAULT_MODEL
    key = api_key if api_key is not None else os.environ.get("SOURDOUGH_LLM_API_KEY", "")

    url = base.rstrip("/") + "/chat/completions"
    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": "You give short, practical sourdough timing advice.",
            },
            {"role": "user", "content": build_prompt(data)},
        ],
        "temperature": 0.3,
        "stream": False,
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    if key:
        request.add_header("Authorization", f"Bearer {key}")

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(
            f"Could not reach the LLM endpoint at {url}: {exc.reason}. "
            "Start Ollama or set SOURDOUGH_LLM_BASE_URL."
        ) from exc
    except (ValueError, KeyError) as exc:
        raise RuntimeError(f"The LLM endpoint returned an unexpected response: {exc}") from exc

    try:
        content = body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(
            "The LLM response did not include choices[0].message.content."
        ) from exc
    return str(content).strip()
