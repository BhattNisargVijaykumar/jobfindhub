from __future__ import annotations

from typing import Any
from urllib.parse import quote_plus, urljoin
from bs4 import BeautifulSoup
import httpx

from .base import BasePortalAdapter, DEFAULT_HEADERS, SyncResult, clean_html, matches_query


class ConfigurablePortalAdapter(BasePortalAdapter):
    """Adapter for portals that may expose HTML/JSON listings or require browser login/session cookies."""

    def __init__(self, adapter_type: str, display_name: str, default_search_url: str) -> None:
        self.adapter_type = adapter_type
        self.display_name = display_name
        self.default_search_url = default_search_url

    def _build_url(self, portal: dict[str, Any]) -> str:
        base = (portal.get("base_url") or self.default_search_url).strip()
        query = quote_plus((portal.get("search_query") or "python").strip())
        loc = quote_plus((portal.get("location") or "").strip())
        if "{query}" in base or "{location}" in base:
            return base.replace("{query}", query).replace("{location}", loc)
        sep = "&" if "?" in base else "?"
        if self.adapter_type == "fiverr":
            return f"https://www.fiverr.com/search/gigs?query={query}"
        if self.adapter_type == "ycombinator":
            return f"https://www.workatastartup.com/jobs?query={query}"
        if self.adapter_type == "instahyre":
            return f"https://www.instahyre.com/search-jobs/?job_functions=&skills={query}"
        if self.adapter_type == "foundit":
            return f"https://www.foundit.in/srp/results?query={query}&locations={loc}"
        if self.adapter_type == "wellfound":
            return f"https://wellfound.com/jobs?q={query}"
        if self.adapter_type == "hiringcafe":
            return f"https://hiring.cafe/?searchState=%7B%22searchQuery%22%3A%22{query}%22%7D"
        return f"{base}{sep}q={query}" if query else base

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        extra = portal.get("extra_config") or {}
        limit = int(extra.get("limit", 25))
        query = portal.get("search_query", "")
        target_url = self._build_url(portal)

        headers = dict(DEFAULT_HEADERS)
        token = (portal.get("session_token") or "").strip()
        if token:
            if "=" in token and not token.lower().startswith("bearer "):
                headers["Cookie"] = token
            else:
                headers["Authorization"] = token if token.lower().startswith("bearer ") else f"Bearer {token}"

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=headers, follow_redirects=True) as client:
                resp = await client.get(target_url)
        except Exception as exc:
            return SyncResult(status="error", message=f"{self.display_name} request failed: {exc}")

        if resp.status_code in (401, 403, 429):
            return SyncResult(
                status="blocked",
                message=(
                    f"{self.display_name} returned HTTP {resp.status_code} (login or anti-bot protection). "
                    "Add a valid session cookie in Edit/Credentials or click 'Open Portal' to apply directly."
                ),
            )

        lower = resp.text.lower()
        if any(marker in lower for marker in ("cf-browser-verification", "captcha", "verify you are human", "just a moment...")):
            return SyncResult(
                status="blocked",
                message=(
                    f"{self.display_name} presented anti-bot verification. "
                    "Use 'Open Portal' to browse & apply directly in your browser."
                ),
            )

        # If JSON response, try extracting job items
        content_type = resp.headers.get("content-type", "").lower()
        if "application/json" in content_type:
            try:
                payload = resp.json()
                items = payload if isinstance(payload, list) else (
                    payload.get("jobs") or payload.get("data") or payload.get("results") or payload.get("objects") or []
                )
                jobs = []
                for idx, item in enumerate(items[:limit]):
                    if not isinstance(item, dict):
                        continue
                    title = str(item.get("title") or item.get("name") or item.get("role") or "").strip()
                    if not title:
                        continue
                    company = str(item.get("company") or item.get("company_name") or self.display_name).strip()
                    loc = str(item.get("location") or portal.get("location") or "").strip()
                    link = str(item.get("url") or item.get("apply_url") or target_url).strip()
                    jobs.append(
                        {
                            "external_id": str(item.get("id") or link or f"{self.adapter_type}-{idx}"),
                            "title": title,
                            "company": company,
                            "location": loc,
                            "job_type": str(item.get("job_type") or ""),
                            "salary": str(item.get("salary") or ""),
                            "is_remote": "remote" in (title + " " + loc).lower(),
                            "url": link,
                            "apply_url": link,
                            "description": clean_html(str(item.get("description") or "")),
                            "tags": [],
                            "posted_at": str(item.get("posted_at") or item.get("created_at") or ""),
                        }
                    )
                if jobs:
                    return SyncResult(status="ok", message=f"Fetched {len(jobs)} jobs from {self.display_name}.", jobs=jobs)
            except Exception:
                pass

        # Parse HTML job cards if server-rendered
        soup = BeautifulSoup(resp.text, "html.parser")
        item_sel = extra.get("item_selector") or "article, .job-card, .job-listing, [class*='jobCard'], [class*='job-tuple'], .srp-jobtuple-wrapper"
        cards = soup.select(item_sel)
        jobs: list[dict[str, Any]] = []

        for idx, card in enumerate(cards):
            title_el = card.select_one("h2, h3, h4, a[class*='title'], .jobTitle, .title")
            title = title_el.get_text(strip=True) if title_el else ""
            if not title or len(title) < 3:
                continue
            comp_el = card.select_one("[class*='company'], .employer, .companyName")
            loc_el = card.select_one("[class*='location'], .loc")
            link_el = card.select_one("a[href]")

            company = comp_el.get_text(strip=True) if comp_el else self.display_name
            loc = loc_el.get_text(strip=True) if loc_el else (portal.get("location") or "")
            href = link_el.get("href", "") if link_el else ""
            full_link = urljoin(target_url, href) if href else target_url

            if not matches_query([title, company, loc], query):
                continue

            jobs.append(
                {
                    "external_id": full_link if href else f"{self.adapter_type}-{idx}-{title[:30]}",
                    "title": title,
                    "company": company,
                    "location": loc,
                    "job_type": "",
                    "salary": "",
                    "is_remote": "remote" in (title + " " + loc).lower(),
                    "url": full_link,
                    "apply_url": full_link,
                    "description": clean_html(str(card)),
                    "tags": [],
                    "posted_at": "",
                }
            )
            if len(jobs) >= limit:
                break

        if not jobs:
            return SyncResult(
                status="blocked",
                message=(
                    f"{self.display_name} uses client-side rendering or login gating for search results. "
                    "Add a session cookie / custom feed URL in Edit/Credentials, or click 'Open Portal' to view & apply."
                ),
            )

        return SyncResult(status="ok", message=f"Fetched {len(jobs)} jobs from {self.display_name}.", jobs=jobs)


FiverrAdapter = lambda: ConfigurablePortalAdapter("fiverr", "Fiverr", "https://www.fiverr.com/")
YCombinatorAdapter = lambda: ConfigurablePortalAdapter("ycombinator", "Y Combinator (Work at a Startup)", "https://www.workatastartup.com/jobs")
JobrightAdapter = lambda: ConfigurablePortalAdapter("jobright", "Jobright.ai", "https://jobright.ai/")
FounditAdapter = lambda: ConfigurablePortalAdapter("foundit", "Foundit", "https://www.foundit.in/")
KlickApplyAdapter = lambda: ConfigurablePortalAdapter("klickapply", "KlickApply", "https://klickapply.com/")
InstahyreAdapter = lambda: ConfigurablePortalAdapter("instahyre", "Instahyre", "https://www.instahyre.com/")
WellfoundAdapter = lambda: ConfigurablePortalAdapter("wellfound", "Wellfound", "https://wellfound.com/jobs")
HiringCafeAdapter = lambda: ConfigurablePortalAdapter("hiringcafe", "HiringCafe", "https://hiring.cafe/")
