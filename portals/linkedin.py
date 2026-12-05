from __future__ import annotations

import re
from typing import Any
from bs4 import BeautifulSoup
import httpx

from .base import BasePortalAdapter, DEFAULT_HEADERS, SyncResult


class LinkedInAdapter(BasePortalAdapter):
    adapter_type = "linkedin"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        extra = portal.get("extra_config") or {}
        limit = int(extra.get("limit", 25))
        keywords = portal.get("search_query", "python") or "python"
        location = portal.get("location", "Remote")
        session_token = (portal.get("session_token") or "").strip()

        guest_url = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
        params = {
            "keywords": keywords,
            "location": location,
            "start": 0,
        }

        cookies = {}
        if session_token:
            cookies["li_at"] = session_token

        try:
            async with httpx.AsyncClient(
                timeout=20.0,
                headers=DEFAULT_HEADERS,
                cookies=cookies,
                follow_redirects=True,
            ) as client:
                resp = await client.get(guest_url, params=params)
        except Exception as exc:
            return SyncResult(status="error", message=f"LinkedIn request failed: {exc}")

        if resp.status_code in (401, 403, 429, 999):
            return SyncResult(
                status="blocked",
                message=(
                    f"LinkedIn returned HTTP {resp.status_code} (rate limit or verification wall). "
                    "Add a valid 'li_at' session cookie in Portal Settings or retry later."
                ),
            )

        lower_text = resp.text.lower()
        if "captcha" in lower_text or "security verification" in lower_text or "authwall" in lower_text:
            return SyncResult(
                status="blocked",
                message=(
                    "LinkedIn requested human verification / authwall. "
                    "Please log in directly in your browser or provide a valid 'li_at' session cookie."
                ),
            )

        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select("li")
        jobs: list[dict[str, Any]] = []

        for card in cards:
            title_el = card.select_one(".base-search-card__title") or card.select_one("h3")
            company_el = card.select_one(".base-search-card__subtitle") or card.select_one("h4")
            loc_el = card.select_one(".job-search-card__location")
            link_el = card.select_one("a.base-card__full-link") or card.select_one("a[href*='/jobs/view/']")
            time_el = card.select_one("time")

            title = title_el.get_text(strip=True) if title_el else ""
            if not title:
                continue

            url = link_el.get("href", "").split("?")[0] if link_el else ""
            ext_id = ""
            if url:
                m = re.search(r"-(\d+)/?$", url) or re.search(r"/view/(\d+)", url)
                ext_id = m.group(1) if m else url
            else:
                ext_id = f"li-{len(jobs)}-{title[:30]}"

            loc_text = loc_el.get_text(strip=True) if loc_el else location
            is_remote = "remote" in loc_text.lower() or "remote" in title.lower()

            jobs.append(
                {
                    "external_id": ext_id,
                    "title": title,
                    "company": company_el.get_text(strip=True) if company_el else "LinkedIn Employer",
                    "location": loc_text,
                    "job_type": "",
                    "salary": "",
                    "is_remote": is_remote,
                    "url": url or portal.get("base_url", "https://www.linkedin.com/jobs"),
                    "apply_url": url or portal.get("base_url", "https://www.linkedin.com/jobs"),
                    "description": f"LinkedIn job posting for {title}. Click 'Apply on Portal' to view full description and apply.",
                    "tags": [t.strip() for t in keywords.split(",") if t.strip()][:5],
                    "posted_at": time_el.get("datetime", "") if time_el else "",
                }
            )
            if len(jobs) >= limit:
                break

        if not jobs:
            return SyncResult(
                status="ok",
                message="LinkedIn returned 0 matching guest listings for this query.",
                jobs=[],
            )

        return SyncResult(
            status="ok",
            message=f"Fetched {len(jobs)} jobs from LinkedIn.",
            jobs=jobs,
        )
