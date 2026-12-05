from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def clean_html(raw: str | None, max_len: int = 4000) -> str:
    if not raw:
        return ""
    soup = BeautifulSoup(raw, "html.parser")
    text = soup.get_text(separator="\n", strip=True)
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned = "\n".join(lines)
    if len(cleaned) > max_len:
        return cleaned[: max_len - 3] + "..."
    return cleaned


def matches_query(text_parts: list[str], query: str) -> bool:
    if not query or not query.strip():
        return True
    tokens = [t.strip().lower() for t in query.replace(",", " ").split() if t.strip()]
    haystack = " ".join(p.lower() for p in text_parts if p)
    return any(tok in haystack for tok in tokens)


@dataclass
class SyncResult:
    status: str  # 'ok' | 'auth_required' | 'blocked' | 'error'
    message: str
    jobs: list[dict[str, Any]] = field(default_factory=list)


class BasePortalAdapter:
    adapter_type: str = "base"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        raise NotImplementedError
