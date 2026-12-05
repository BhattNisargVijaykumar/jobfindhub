from __future__ import annotations

from typing import Any
from urllib.parse import quote_plus
import httpx

from .base import BasePortalAdapter, DEFAULT_HEADERS, SyncResult
from .custom import parse_rss_or_atom


class UpworkAdapter(BasePortalAdapter):
    adapter_type = "upwork"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        extra = portal.get("extra_config") or {}
        rss_url = (extra.get("rss_url") or "").strip()
        query = (portal.get("search_query") or "python").strip()
        session_token = (portal.get("session_token") or "").strip()
        limit = int(extra.get("limit", 25))

        target_url = rss_url or (
            f"https://www.upwork.com/ab/feed/jobs/rss?q={quote_plus(query)}&sort=recency"
        )

        headers = dict(DEFAULT_HEADERS)
        if session_token:
            headers["Cookie"] = session_token

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=headers, follow_redirects=True) as client:
                resp = await client.get(target_url)
        except Exception as exc:
            return SyncResult(status="error", message=f"Upwork request failed: {exc}")

        if resp.status_code in (401, 403, 429) or "cf-browser-verification" in resp.text.lower():
            return SyncResult(
                status="blocked",
                message=(
                    f"Upwork returned HTTP {resp.status_code} (anti-bot / auth protection). "
                    "Configure a custom RSS/feed URL in Portal Settings or click 'Open Portal' to browse & apply directly."
                ),
            )

        if resp.status_code >= 400:
            return SyncResult(
                status="error",
                message=f"Upwork returned HTTP {resp.status_code}. Check your RSS URL or credentials.",
            )

        # Try parsing as RSS/Atom
        jobs = parse_rss_or_atom(resp.text, limit=limit, default_remote=True)
        if not jobs:
            return SyncResult(
                status="blocked",
                message=(
                    "Upwork did not return parsable RSS job items (Upwork retired public RSS for many accounts). "
                    "You can paste a custom feed/bridge URL in Extra Config or use the direct Upwork search link."
                ),
            )

        return SyncResult(
            status="ok",
            message=f"Fetched {len(jobs)} jobs from Upwork.",
            jobs=jobs,
        )
