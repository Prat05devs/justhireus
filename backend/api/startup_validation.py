from __future__ import annotations

import os

from data.repository import Repository


def startup_warnings(repo: Repository) -> list[str]:
    cfg = repo.settings.get_settings()
    warnings: list[str] = []

    provider = str(cfg.get("llm_provider") or "ollama").strip().lower()
    if provider and provider != "ollama":
        from llm import _ENV_NAMES, _KEY_NAMES

        key_name = _KEY_NAMES.get(provider, "")
        env_name = _ENV_NAMES.get(provider, "")
        if not (cfg.get(key_name) or os.environ.get(env_name or "")):
            warnings.append(f"LLM provider '{provider}' is selected but no API key is configured.")

    return warnings


def log_startup_warnings(repo: Repository, logger) -> list[str]:
    warnings = startup_warnings(repo)
    for warning in warnings:
        logger.warning("startup config: %s", warning)
    return warnings
