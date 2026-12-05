from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import httpx

from .base import BasePortalAdapter, DEFAULT_HEADERS, SyncResult, clean_html, matches_query


def parse_rss_or_atom(xml_text: str, limit: int = 30, default_remote: bool = False) -> list[dict[str, Any]]:
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return []

    jobs: list[dict[str, Any]] = []

    # RSS 2.0 <channel><item>
    items = root.findall(".//item")
    for item in items[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        guid = (item.findtext("guid") or link or title).strip()
        desc = clean_html(item.findtext("description") or "")
        pub = (item.findtext("pubDate") or "").strip()
        company = (item.findtext("author") or "").strip()
        cats = [c.text.strip() for c in item.findall("category") if c.text]
        if not title:
            continue
        jobs.append(
            {
                "external_id": guid,
                "title": title,
                "company": company or "RSS Listing",
                "location": "Remote" if default_remote or "remote" in title.lower() else "",
                "job_type": "",
                "salary": "",
                "is_remote": default_remote or "remote" in (title + " " + desc).lower(),
                "url": link,
                "apply_url": link,
                "description": desc,
                "tags": cats[:8],
                "posted_at": pub,
            }
        )

    if jobs:
        return jobs

    # Atom <entry>
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    entries = root.findall(".//atom:entry", ns) or root.findall(".//entry")
    for entry in entries[:limit]:
        title = (entry.findtext("atom:title", namespaces=ns) or entry.findtext("title") or "").strip()
        link_el = entry.find("atom:link", ns) or entry.find("link")
        link = link_el.attrib.get("href", "").strip() if link_el is not None else ""
        guid = (entry.findtext("atom:id", namespaces=ns) or entry.findtext("id") or link or title).strip()
        desc_raw = (
            entry.findtext("atom:content", namespaces=ns)
            or entry.findtext("atom:summary", namespaces=ns)
            or entry.findtext("content")
            or entry.findtext("summary")
            or ""
        )
        pub = (entry.findtext("atom:updated", namespaces=ns) or entry.findtext("updated") or "").strip()
        if not title:
            continue
        desc = clean_html(desc_raw)
        jobs.append(
            {
                "external_id": guid,
                "title": title,
                "company": "Atom Feed Listing",
                "location": "Remote" if default_remote or "remote" in title.lower() else "",
                "job_type": "",
                "salary": "",
                "is_remote": default_remote or "remote" in (title + " " + desc).lower(),
                "url": link,
                "apply_url": link,
                "description": desc,
                "tags": [],
                "posted_at": pub,
            }
        )

    return jobs


def _build_auth_kwargs(portal: dict[str, Any]) -> tuple[dict[str, str], tuple[str, str] | None]:
    headers = dict(DEFAULT_HEADERS)
    token = (portal.get("session_token") or "").strip()
    username = (portal.get("username") or "").strip()
    password = (portal.get("password") or "").strip()

    if token:
        if "=" in token and not token.lower().startswith("bearer "):
            headers["Cookie"] = token
        else:
            headers["Authorization"] = token if token.lower().startswith("bearer ") else f"Bearer {token}"

    auth = (username, password) if (username and password) else None
    return headers, auth


class CustomRSSAdapter(BasePortalAdapter):
    adapter_type = "custom_rss"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        url = (portal.get("base_url") or "").strip()
        if not url:
            return SyncResult(status="error", message="Base URL (RSS/Atom feed URL) is required.")

        extra = portal.get("extra_config") or {}
        limit = int(extra.get("limit", 30))
        query = portal.get("search_query", "")
        headers, auth = _build_auth_kwargs(portal)

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=headers, auth=auth, follow_redirects=True) as client:
                resp = await client.get(url)
                resp.raise_for_status()
        except Exception as exc:
            return SyncResult(status="error", message=f"RSS fetch failed: {exc}")

        parsed = parse_rss_or_atom(resp.text, limit=limit * 2)
        jobs = [
            j
            for j in parsed
            if matches_query([j["title"], j["company"], j["description"], " ".join(j["tags"])], query)
        ][:limit]
        return SyncResult(status="ok", message=f"Fetched {len(jobs)} jobs from RSS feed.", jobs=jobs)


class CustomJSONAdapter(BasePortalAdapter):
    adapter_type = "custom_json"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        url = (portal.get("base_url") or "").strip()
        if not url:
            return SyncResult(status="error", message="Base URL (JSON API endpoint) is required.")

        extra = portal.get("extra_config") or {}
        limit = int(extra.get("limit", 30))
        query = portal.get("search_query", "")
        headers, auth = _build_auth_kwargs(portal)

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=headers, auth=auth, follow_redirects=True) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                payload = resp.json()
        except Exception as exc:
            return SyncResult(status="error", message=f"JSON API fetch failed: {exc}")

        items_path = extra.get("items_path", "")
        items = payload
        if items_path:
            for key in items_path.split("."):
                if isinstance(items, dict):
                    items = items.get(key, [])
        elif isinstance(payload, dict):
            for candidate in ("jobs", "data", "results", "items"):
                if isinstance(payload.get(candidate), list):
                    items = payload[candidate]
                    break

        if not isinstance(items, list):
            return SyncResult(status="error", message="Could not locate a JSON list of jobs in response.")

        title_f = extra.get("title_field", "title")
        company_f = extra.get("company_field", "company")
        url_f = extra.get("url_field", "url")
        loc_f = extra.get("location_field", "location")
        desc_f = extra.get("description_field", "description")
        id_f = extra.get("id_field", "id")

        jobs: list[dict[str, Any]] = []
        for idx, item in enumerate(items):
            if not isinstance(item, dict):
                continue
            title = str(item.get(title_f) or item.get("position") or item.get("name") or "").strip()
            if not title:
                continue
            company = str(item.get(company_f) or item.get("company_name") or "").strip()
            desc = clean_html(str(item.get(desc_f) or ""))
            loc = str(item.get(loc_f) or "").strip()
            link = str(item.get(url_f) or item.get("apply_url") or url).strip()
            ext_id = str(item.get(id_f) or link or f"json-{idx}")

            if not matches_query([title, company, desc, loc], query):
                continue

            jobs.append(
                {
                    "external_id": ext_id,
                    "title": title,
                    "company": company,
                    "location": loc,
                    "job_type": str(item.get("job_type") or ""),
                    "salary": str(item.get("salary") or ""),
                    "is_remote": "remote" in (title + " " + loc).lower(),
                    "url": link,
                    "apply_url": link,
                    "description": desc,
                    "tags": [],
                    "posted_at": str(item.get("posted_at") or item.get("created_at") or ""),
                }
            )
            if len(jobs) >= limit:
                break

        return SyncResult(status="ok", message=f"Fetched {len(jobs)} jobs from JSON API.", jobs=jobs)


class CustomHTMLAdapter(BasePortalAdapter):
    adapter_type = "custom_html"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        url = (portal.get("base_url") or "").strip()
        if not url:
            return SyncResult(status="error", message="Base URL is required for Custom HTML scraper.")

        extra = portal.get("extra_config") or {}
        item_sel = extra.get("item_selector", ".job, article, .job-card")
        title_sel = extra.get("title_selector", "h2, h3, .title, a")
        company_sel = extra.get("company_selector", ".company, .employer")
        loc_sel = extra.get("location_selector", ".location")
        link_sel = extra.get("link_selector", "a")
        limit = int(extra.get("limit", 30))
        query = portal.get("search_query", "")
        headers, auth = _build_auth_kwargs(portal)

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=headers, auth=auth, follow_redirects=True) as client:
                resp = await client.get(url)
                if resp.status_code in (401, 403, 429):
                    return SyncResult(
                        status="blocked",
                        message=f"Portal returned HTTP {resp.status_code}. Check credentials/session token.",
                    )
                resp.raise_for_status()
        except Exception as exc:
            return SyncResult(status="error", message=f"HTML fetch failed: {exc}")

        soup = BeautifulSoup(resp.text, "html.parser")
        cards = soup.select(item_sel)
        jobs: list[dict[str, Any]] = []

        for idx, card in enumerate(cards):
            t_el = card.select_one(title_sel)
            title = t_el.get_text(strip=True) if t_el else ""
            if not title:
                continue
            c_el = card.select_one(company_sel)
            l_el = card.select_one(loc_sel)
            a_el = card.select_one(link_sel)

            company = c_el.get_text(strip=True) if c_el else portal.get("name", "Portal")
            loc = l_el.get_text(strip=True) if l_el else ""
            href = a_el.get("href", "") if a_el else ""
            full_link = urljoin(url, href) if href else url

            if not matches_query([title, company, loc], query):
                continue

            jobs.append(
                {
                    "external_id": full_link if href else f"html-{idx}-{title[:30]}",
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

        return SyncResult(status="ok", message=f"Scraped {len(jobs)} jobs from HTML page.", jobs=jobs)
