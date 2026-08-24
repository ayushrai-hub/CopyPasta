"""Local inference providers. No paid APIs."""

from __future__ import annotations

import os
import time
from typing import Protocol

import httpx


class InferenceProvider(Protocol):
    name: str

    def generate(self, system: str, prompt: str, *, temperature: float = 0.7) -> str: ...
    def available(self) -> bool: ...


class OllamaProvider:
    name = "ollama"

    # ponytail: qwen3:4b thinks endlessly at ~12 tok/s on 8GB M2; prefer a fast
    # non-thinking instruct model when installed. Override with OLLAMA_MODEL.
    PREFERENCE: tuple[str, ...] = ("llama3.2:3b", "qwen3:4b", "qwen3:8b", "qwen3:14b")

    def __init__(self, model: str | None = None, host: str | None = None):
        self.host = host or os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
        self.timeout = float(os.getenv("OLLAMA_TIMEOUT", "600"))
        if model:
            self.model = model
        elif env := os.getenv("OLLAMA_MODEL"):
            self.model = env
        else:
            installed = {m.split(":")[0] for m in self._tags()}
            self.model = next(
                (m for m in self.PREFERENCE if m.split(":")[0] in installed),
                "llama3.2:3b",
            )

    def _tags(self) -> list[str]:
        try:
            r = httpx.get(f"{self.host}/api/tags", timeout=3)
            return [m["name"] for m in r.json().get("models", [])]
        except (httpx.HTTPError, ValueError):
            return []

    def available(self) -> bool:
        try:
            r = httpx.get(f"{self.host}/api/tags", timeout=3)
            return r.status_code == 200
        except httpx.HTTPError:
            return False

    def installed_models(self) -> list[str]:
        return self._tags()

    def generate(self, system: str, prompt: str, *, temperature: float = 0.7) -> str:
        payload: dict = {
            "model": self.model,
            "system": system,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
                # ponytail: hard token cap so a rambling model can't stall a request
                "num_predict": int(os.getenv("OLLAMA_NUM_PREDICT", "2048")),
            },
        }
        if self.model.startswith("qwen3"):
            # ponytail: qwen3 ships with thinking mode on; ~10x slower for no gain here
            payload["think"] = os.getenv("OLLAMA_THINK", "false").lower() != "true"
        r = httpx.post(
            f"{self.host}/api/generate",
            json=payload,
            timeout=self.timeout,
        )
        r.raise_for_status()
        return r.json()["response"]

    def embed(self, texts: list[str]) -> list[list[float]] | None:
        """Optional; requires nomic-embed-text. Returns None if unavailable."""
        try:
            r = httpx.post(
                f"{self.host}/api/embed",
                json={"model": "nomic-embed-text", "input": texts},
                timeout=60,
            )
            if r.status_code != 200:
                return None
            embs = r.json().get("embeddings")
            return embs if embs and len(embs) == len(texts) else None
        except httpx.HTTPError:
            return None


class MockProvider:
    """Tests only: echoes the document unchanged so plumbing is exercised."""

    name = "mock"

    def __init__(self, response_override: str | None = None):
        self.response_override = response_override

    def available(self) -> bool:
        return True

    def generate(self, system: str, prompt: str, *, temperature: float = 0.7) -> str:
        del system, temperature
        if self.response_override is not None:
            return self.response_override
        marker = "<DOCUMENT_CONTENT>"
        if marker in prompt and "</DOCUMENT_CONTENT>" in prompt:
            body = prompt.split(marker, 1)[1].rsplit("</DOCUMENT_CONTENT>", 1)[0]
            return body.strip()
        return ""


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    return dot / (na * nb) if na and nb else 0.0


def semantic_similarity(provider, original: str, transformed: str) -> float | None:
    """Null when embedding model missing. Never fabricated."""
    if not isinstance(provider, OllamaProvider):
        return None
    t0 = time.perf_counter()
    embs = provider.embed([original[:8000], transformed[:8000]])
    del t0
    if not embs:
        return None
    return round(cosine(embs[0], embs[1]), 4)
