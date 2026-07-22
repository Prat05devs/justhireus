from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


IntentRecord = dict[str, Any]


@dataclass(frozen=True, slots=True)
class IntentDiscoveryBatch:
    """Provider-neutral result returned by every automated intent source."""

    provider: str
    records: list[IntentRecord]
    errors: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def api_metadata(self) -> dict[str, Any]:
        """Return provider diagnostics without duplicating normalized records."""

        provider_metadata = {
            key: value
            for key, value in self.metadata.items()
            if key not in {"provider", "records", "errors"}
        }
        return {
            **provider_metadata,
            "provider": self.provider,
            "errors": list(self.errors),
        }


@dataclass(frozen=True, slots=True)
class IntentSourceImportSpec:
    """Persistence and event metadata for an automated discovery source."""

    source_name: str
    source_description: str
    completion_event: str
