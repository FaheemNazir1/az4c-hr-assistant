import pytest

from assistant import model


@pytest.fixture(autouse=True)
def no_real_model(monkeypatch):
    """Tests must give the same result with or without a model running. Model tests switch it on with a fake."""
    monkeypatch.setattr(model, "ENABLED", False)
    monkeypatch.setattr(model, "_failures", 0)
