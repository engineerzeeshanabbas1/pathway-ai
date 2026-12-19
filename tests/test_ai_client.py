import sys
import types
from core import ai_client


def test_groq_default_model_is_current_and_configurable(monkeypatch):
    calls = {}
    class Completions:
        def create(self, **kwargs):
            calls.update(kwargs)
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="draft"))])
    fake_client = types.SimpleNamespace(chat=types.SimpleNamespace(completions=Completions()))
    class FakeGroq:
        def __init__(self, **kwargs):
            calls["client"] = kwargs
            self.chat = fake_client.chat
    monkeypatch.setitem(sys.modules, "groq", types.SimpleNamespace(Groq=FakeGroq))
    monkeypatch.setattr(ai_client, "secret", lambda key, default=None: "test-key" if key == "GROQ_API_KEY" else default)
    assert ai_client.chat("system", "user") == "draft"
    assert calls["model"] == "openai/gpt-oss-20b"
    assert calls["client"]["timeout"] == 20.0
