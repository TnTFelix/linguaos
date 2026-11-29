"""Abstract RealtimeProvider enforcing mandatory context window compression (§3.2b)."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class SessionConfig:
    profile_id: str
    profile_type: str  # 'kid' | 'teen' | 'adult'
    mode: str          # 'tutor' | 'fluency' | 'examiner'
    cefr_stage: int
    context_compression_enabled: bool = True
    max_recent_turns: int = 8
    max_session_sec: int = 1200


class RealtimeProvider(Protocol):
    async def start_session(self, config: SessionConfig) -> None: ...

    async def close_session(self, reason: str) -> int:
        """Close session and return actual billed cost in micro-USD."""
        ...
