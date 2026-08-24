"""Shared fixtures."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from app.provider import MockProvider


@pytest.fixture(autouse=True)
def isolated_db(tmp_path, monkeypatch):
    """Never touch the user's real database from tests."""
    from app import db

    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()


@pytest.fixture()
def mock_provider():
    return MockProvider()


SAMPLE = """Revenue increased 17.4% in Q2 [12], according to Smith (2024).
Visit https://example.com/report or email ops@acme.io for details.

## Results

The system processed 1,240 requests per second at $3.50 per million tokens.
As of March 15, 2025, latency fell to 42 ms.

```python
print("immutable")
```
"""


@pytest.fixture()
def sample_text():
    return SAMPLE
