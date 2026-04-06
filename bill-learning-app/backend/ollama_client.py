"""Wrapper for Gemma 4 via Ollama API."""

from __future__ import annotations

import json
import httpx

OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "gemma4:latest"


async def generate(prompt: str, system: str = "", model: str = DEFAULT_MODEL) -> str:
    """Send a generation request to Ollama and return the response text."""
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    if system:
        payload["system"] = system

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload)
        resp.raise_for_status()
        return resp.json()["response"]


async def chat(messages: list[dict], system: str = "", model: str = DEFAULT_MODEL) -> str:
    """Send a chat request to Ollama and return the assistant's response text."""
    ollama_messages = []
    if system:
        ollama_messages.append({"role": "system", "content": system})
    ollama_messages.extend(messages)

    payload = {
        "model": model,
        "messages": ollama_messages,
        "stream": False,
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload)
        resp.raise_for_status()
        return resp.json()["message"]["content"]


async def generate_json(prompt: str, system: str = "", model: str = DEFAULT_MODEL) -> dict:
    """Send a generation request expecting JSON output. Parses and returns the dict."""
    payload = {
        "model": model,
        "prompt": prompt,
        "system": system,
        "stream": False,
        "format": "json",
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload)
        resp.raise_for_status()
        raw = resp.json()["response"]

    return json.loads(raw)
