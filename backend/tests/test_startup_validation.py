from __future__ import annotations

from api.startup_validation import startup_warnings


class _Settings:
    def __init__(self, values: dict[str, str]):
        self._values = values

    def get_settings(self) -> dict[str, str]:
        return dict(self._values)


class _Repository:
    def __init__(self, values: dict[str, str]):
        self.settings = _Settings(values)


def test_legacy_hiring_settings_do_not_emit_sales_workspace_warnings():
    repo = _Repository({
        "llm_provider": "ollama",
        "free_sources_enabled": "true",
        "free_source_targets": "",
        "job_boards": "hn-hiring",
        "x_enabled": "true",
        "x_bearer_token": "",
        "custom_connectors_enabled": "true",
        "custom_connectors": "",
    })

    assert startup_warnings(repo) == []


def test_selected_cloud_provider_without_key_still_warns(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    repo = _Repository({"llm_provider": "openai", "openai_api_key": ""})

    assert startup_warnings(repo) == [
        "LLM provider 'openai' is selected but no API key is configured."
    ]


def test_selected_cloud_provider_with_saved_key_is_ready():
    repo = _Repository({"llm_provider": "openai", "openai_api_key": "configured"})

    assert startup_warnings(repo) == []
