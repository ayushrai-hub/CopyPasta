"""Latency smoke against live Ollama. Not a quality benchmark."""

from __future__ import annotations

import sys
import time

sys.path.insert(0, "apps/api")

from app.pipeline import transform  # noqa: E402
from app.provider import OllamaProvider  # noqa: E402

TEXT = (
    "Our quarterly revenue grew by 17.4 percent in Q2 2025 [12]. The growth was "
    "driven by strong enterprise demand and our new pricing model was well "
    "received. Visit https://example.com/report or email ops@acme.io for details. "
    "As Smith (2024) notes, predictable pricing builds trust."
)


def main() -> None:
    p = OllamaProvider()
    if not p.available():
        print("Ollama unavailable — start `ollama serve` first.")
        sys.exit(1)
    print(f"model={p.model}")
    t0 = time.perf_counter()
    out = transform(TEXT, mode="professional", provider=p)
    dt = time.perf_counter() - t0
    q = out["quality"]
    print(f"total={dt:.1f}s stages={' > '.join(out['stages'])}")
    print(
        "numbers:", q["numbers_preserved"],
        "citations:", q["citations_preserved"],
        "urls:", q["urls_preserved"],
    )
    print("output:", out["transformed"][:200], "...")


if __name__ == "__main__":
    main()
