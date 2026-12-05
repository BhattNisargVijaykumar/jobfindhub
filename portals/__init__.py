from __future__ import annotations

from .base import BasePortalAdapter, SyncResult
from .public_apis import HimalayasAdapter, RemotiveAdapter, ArbeitnowAdapter
from .linkedin import LinkedInAdapter
from .upwork import UpworkAdapter
from .custom import CustomRSSAdapter, CustomJSONAdapter, CustomHTMLAdapter
from .extra_portals import (
    FiverrAdapter,
    YCombinatorAdapter,
    JobrightAdapter,
    FounditAdapter,
    KlickApplyAdapter,
    InstahyreAdapter,
    WellfoundAdapter,
    HiringCafeAdapter,
)

ADAPTERS: dict[str, BasePortalAdapter] = {
    "himalayas": HimalayasAdapter(),
    "remotive": RemotiveAdapter(),
    "arbeitnow": ArbeitnowAdapter(),
    "linkedin": LinkedInAdapter(),
    "upwork": UpworkAdapter(),
    "fiverr": FiverrAdapter(),
    "ycombinator": YCombinatorAdapter(),
    "jobright": JobrightAdapter(),
    "foundit": FounditAdapter(),
    "klickapply": KlickApplyAdapter(),
    "instahyre": InstahyreAdapter(),
    "wellfound": WellfoundAdapter(),
    "hiringcafe": HiringCafeAdapter(),
    "custom_rss": CustomRSSAdapter(),
    "custom_json": CustomJSONAdapter(),
    "custom_html": CustomHTMLAdapter(),
}

ADAPTER_METADATA = [
    {
        "type": "himalayas",
        "label": "Himalayas (Public API)",
        "default_url": "https://himalayas.app/jobs/api",
        "supports_credentials": False,
        "hint": "Fetches live remote jobs directly from Himalayas API.",
    },
    {
        "type": "remotive",
        "label": "Remotive (Public API)",
        "default_url": "https://remotive.com/api/remote-jobs",
        "supports_credentials": False,
        "hint": "Fetches live remote tech jobs from Remotive API.",
    },
    {
        "type": "arbeitnow",
        "label": "Arbeitnow (Public API)",
        "default_url": "https://www.arbeitnow.com/api/job-board-api",
        "supports_credentials": False,
        "hint": "Fetches live tech & remote jobs from Arbeitnow API.",
    },
    {
        "type": "linkedin",
        "label": "LinkedIn Jobs",
        "default_url": "https://www.linkedin.com/jobs/search",
        "supports_credentials": True,
        "hint": "Uses LinkedIn guest search or your encrypted li_at session cookie / ID & Password.",
    },
    {
        "type": "upwork",
        "label": "Upwork",
        "default_url": "https://www.upwork.com/nx/search/jobs/",
        "supports_credentials": True,
        "hint": "Supports custom RSS/bridge URL in Extra Config, session cookie, and ID/Pass storage.",
    },
    {
        "type": "fiverr",
        "label": "Fiverr",
        "default_url": "https://www.fiverr.com/",
        "supports_credentials": True,
        "hint": "Configure search keywords and optional encrypted credentials/session cookie.",
    },
    {
        "type": "ycombinator",
        "label": "Y Combinator (Work at a Startup)",
        "default_url": "https://www.workatastartup.com/jobs",
        "supports_credentials": True,
        "hint": "YC startup jobs. Add session cookie or ID/Pass if login is required.",
    },
    {
        "type": "jobright",
        "label": "Jobright.ai",
        "default_url": "https://jobright.ai/",
        "supports_credentials": True,
        "hint": "AI job matching portal. Configure credentials/session token and keywords.",
    },
    {
        "type": "foundit",
        "label": "Foundit",
        "default_url": "https://www.foundit.in/",
        "supports_credentials": True,
        "hint": "Foundit job search. Supports keywords, location, and encrypted credentials.",
    },
    {
        "type": "klickapply",
        "label": "KlickApply",
        "default_url": "https://klickapply.com/",
        "supports_credentials": True,
        "hint": "KlickApply portal. Supports encrypted credentials/session token and keywords.",
    },
    {
        "type": "instahyre",
        "label": "Instahyre",
        "default_url": "https://www.instahyre.com/",
        "supports_credentials": True,
        "hint": "Instahyre tech jobs. Supports encrypted credentials/session cookie and skills.",
    },
    {
        "type": "wellfound",
        "label": "Wellfound (AngelList)",
        "default_url": "https://wellfound.com/jobs",
        "supports_credentials": True,
        "hint": "Wellfound startup jobs. Supports encrypted credentials/session cookie and keywords.",
    },
    {
        "type": "hiringcafe",
        "label": "HiringCafe",
        "default_url": "https://hiring.cafe/",
        "supports_credentials": True,
        "hint": "HiringCafe job search. Supports keywords, location, and optional credentials.",
    },
    {
        "type": "custom_rss",
        "label": "Custom RSS / Atom Feed",
        "default_url": "",
        "supports_credentials": True,
        "hint": "Any RSS/Atom job feed URL (e.g. WeWorkRemotely, Jobicy, company feeds). Supports Basic Auth / Bearer.",
    },
    {
        "type": "custom_json",
        "label": "Custom JSON API",
        "default_url": "",
        "supports_credentials": True,
        "hint": "Any JSON job API. Configure field mapping in Extra Config JSON.",
    },
    {
        "type": "custom_html",
        "label": "Custom HTML Scraper",
        "default_url": "",
        "supports_credentials": True,
        "hint": "Scrape any job board page using CSS selectors in Extra Config JSON.",
    },
]


def get_adapter(adapter_type: str) -> BasePortalAdapter | None:
    return ADAPTERS.get(adapter_type)
