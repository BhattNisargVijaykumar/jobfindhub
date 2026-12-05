from __future__ import annotations

from typing import Any
import httpx

from .base import BasePortalAdapter, DEFAULT_HEADERS, SyncResult, clean_html, matches_query


class HimalayasAdapter(BasePortalAdapter):
    adapter_type = "himalayas"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        url = portal.get("base_url") or "https://himalayas.app/jobs/api"
        extra = portal.get("extra_config") or {}
        limit = int(extra.get("limit", 30))
        query = portal.get("search_query", "")

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=DEFAULT_HEADERS, follow_redirects=True) as client:
                resp = await client.get(url, params={"limit": min(limit * 2, 100), "offset": 0})
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            return SyncResult(status="error", message=f"Himalayas fetch failed: {exc}")

        raw_jobs = data.get("jobs") or []
        jobs: list[dict[str, Any]] = []
        for item in raw_jobs:
            title = item.get("title") or ""
            company = item.get("companyName") or ""
            desc = clean_html(item.get("description") or item.get("excerpt") or "")
            cats = item.get("categories") or []
            if not matches_query([title, company, desc, " ".join(cats)], query):
                continue

            min_sal = item.get("minSalary")
            max_sal = item.get("maxSalary")
            curr = item.get("currency") or "USD"
            salary = ""
            if min_sal and max_sal:
                salary = f"{curr} {min_sal:,} - {max_sal:,}"
            elif min_sal:
                salary = f"{curr} {min_sal:,}+"

            locs = item.get("locationRestrictions") or []
            location = ", ".join(locs) if locs else "Remote (Worldwide)"
            guid = item.get("guid") or item.get("applicationLink") or title

            jobs.append(
                {
                    "external_id": str(guid),
                    "title": title,
                    "company": company,
                    "location": location,
                    "job_type": item.get("employmentType") or "Full-time",
                    "salary": salary,
                    "is_remote": True,
                    "url": item.get("guid") or item.get("applicationLink") or "",
                    "apply_url": item.get("applicationLink") or item.get("guid") or "",
                    "description": desc,
                    "tags": cats[:8],
                    "posted_at": str(item.get("pubDate") or ""),
                }
            )
            if len(jobs) >= limit:
                break

        return SyncResult(
            status="ok",
            message=f"Fetched {len(jobs)} matching jobs from Himalayas.",
            jobs=jobs,
        )


class RemotiveAdapter(BasePortalAdapter):
    adapter_type = "remotive"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        url = portal.get("base_url") or "https://remotive.com/api/remote-jobs"
        extra = portal.get("extra_config") or {}
        limit = int(extra.get("limit", 30))
        query = portal.get("search_query", "").strip()

        params: dict[str, Any] = {"limit": limit}
        if query:
            params["search"] = query

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=DEFAULT_HEADERS, follow_redirects=True) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            return SyncResult(status="error", message=f"Remotive fetch failed: {exc}")

        raw_jobs = data.get("jobs") or []
        jobs: list[dict[str, Any]] = []
        for item in raw_jobs[:limit]:
            jobs.append(
                {
                    "external_id": str(item.get("id") or item.get("url")),
                    "title": item.get("title") or "",
                    "company": item.get("company_name") or "",
                    "location": item.get("candidate_required_location") or "Remote",
                    "job_type": item.get("job_type") or "",
                    "salary": item.get("salary") or "",
                    "is_remote": True,
                    "url": item.get("url") or "",
                    "apply_url": item.get("url") or "",
                    "description": clean_html(item.get("description") or ""),
                    "tags": (item.get("tags") or [])[:8],
                    "posted_at": item.get("publication_date") or "",
                }
            )

        return SyncResult(
            status="ok",
            message=f"Fetched {len(jobs)} jobs from Remotive.",
            jobs=jobs,
        )


class ArbeitnowAdapter(BasePortalAdapter):
    adapter_type = "arbeitnow"

    async def fetch_jobs(self, portal: dict[str, Any]) -> SyncResult:
        url = portal.get("base_url") or "https://www.arbeitnow.com/api/job-board-api"
        extra = portal.get("extra_config") or {}
        limit = int(extra.get("limit", 30))
        query = portal.get("search_query", "")
        loc_filter = portal.get("location", "").strip().lower()

        try:
            async with httpx.AsyncClient(timeout=20.0, headers=DEFAULT_HEADERS, follow_redirects=True) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            return SyncResult(status="error", message=f"Arbeitnow fetch failed: {exc}")

        raw_jobs = data.get("data") or []
        jobs: list[dict[str, Any]] = []
        for item in raw_jobs:
            title = item.get("title") or ""
            company = item.get("company_name") or ""
            desc = clean_html(item.get("description") or "")
            tags = item.get("tags") or []
            location = item.get("location") or ""
            is_remote = bool(item.get("remote"))

            if not matches_query([title, company, desc, " ".join(tags)], query):
                continue
            if loc_filter and loc_filter not in location.lower() and not (loc_filter == "remote" and is_remote):
                continue

            jobs.append(
                {
                    "external_id": str(item.get("slug") or item.get("url")),
                    "title": title,
                    "company": company,
                    "location": location or ("Remote" if is_remote else ""),
                    "job_type": ", ".join(item.get("job_types") or []),
                    "salary": "",
                    "is_remote": is_remote,
                    "url": item.get("url") or "",
                    "apply_url": item.get("url") or "",
                    "description": desc,
                    "tags": tags[:8],
                    "posted_at": str(item.get("created_at") or ""),
                }
            )
            if len(jobs) >= limit:
                break

        return SyncResult(
            status="ok",
            message=f"Fetched {len(jobs)} matching jobs from Arbeitnow.",
            jobs=jobs,
        )
