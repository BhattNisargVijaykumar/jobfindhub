# JobFind Hub

A Python + FastAPI web application to aggregate, review, track, and apply to jobs across multiple portals from a single UI.

## Features

- **Unified Job Feed & Review UI**: Browse jobs from all configured portals in a split-pane dashboard, filter by portal/status/keyword/remote, inspect descriptions, add notes, and track applications (`new`, `saved`, `applied`, `interview`, `rejected`, `archived`).
- **Dynamic Portal Configuration**: Add, edit, enable/disable, or delete job portals directly in the UI:
  - **Built-in Public APIs**: Himalayas, Remotive, Arbeitnow (work out of the box)
  - **LinkedIn**: Public guest job search + optional encrypted `li_at` session cookie or credentials
  - **Upwork**: Supports custom RSS/bridge URL + optional encrypted session cookie/credentials
  - **Custom Portals**: Add any **Custom RSS / Atom Feed**, **Custom JSON API**, or **Custom HTML Scraper** with CSS selectors
- **Encrypted Credential Storage**: Portal usernames/IDs, passwords, and session cookies are encrypted locally with Fernet (`cryptography`) in `jobs.db` using `.secret.key`.
- **Quick-Apply Profile**: Store your contact details, links, skills, and a cover letter template (`{{title}}`, `{{company}}`, `{{skills}}`, `{{full_name}}`) for 1-click copy when applying across portals.

## Run Locally

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:8000** in your browser.
