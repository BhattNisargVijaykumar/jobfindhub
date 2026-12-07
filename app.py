from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import db
import resume_builder
from portals import ADAPTER_METADATA, get_adapter

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


@asynccontextmanager
async def lifespan(_: FastAPI):
    db.init_db()
    yield


# Also initialize eagerly for serverless runtimes (e.g. Vercel) where lifespan may not fire on cold start
db.init_db()

app = FastAPI(title="JobFind Hub", version="1.0.0", lifespan=lifespan)
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class PortalCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    adapter_type: str
    base_url: str = ""
    enabled: bool = True
    search_query: str = ""
    location: str = ""
    extra_config: dict[str, Any] = Field(default_factory=dict)


class PortalUpdate(BaseModel):
    name: str | None = None
    adapter_type: str | None = None
    base_url: str | None = None
    enabled: bool | None = None
    search_query: str | None = None
    location: str | None = None
    extra_config: dict[str, Any] | None = None


class SyncCredentials(BaseModel):
    username: str = ""
    password: str = ""
    session_token: str = ""


class SyncAllRequest(BaseModel):
    credentials: dict[str, SyncCredentials] = Field(default_factory=dict)


class JobStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(new|saved|applied|interview|rejected|archived)$")
    notes: str | None = None


class ProfileUpdate(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    linkedin_url: str = ""
    portfolio_url: str = ""
    skills: str = ""
    cover_letter_template: str = ""
    default_keywords: str = ""


@app.get("/")
@app.get("/api/index")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.get("/api/adapters")
async def list_adapters():
    return {"adapters": ADAPTER_METADATA}


@app.get("/api/portals")
async def list_portals():
    return {"portals": db.list_portals()}


@app.post("/api/portals")
async def create_portal(payload: PortalCreate):
    if get_adapter(payload.adapter_type) is None:
        raise HTTPException(status_code=400, detail=f"Unsupported adapter_type: {payload.adapter_type}")
    portal = db.create_portal(payload.model_dump())
    return {"portal": portal}


@app.put("/api/portals/{portal_id}")
async def update_portal(portal_id: int, payload: PortalUpdate):
    if payload.adapter_type is not None and get_adapter(payload.adapter_type) is None:
        raise HTTPException(status_code=400, detail=f"Unsupported adapter_type: {payload.adapter_type}")
    data = {k: v for k, v in payload.model_dump().items() if v is not None}
    portal = db.update_portal(portal_id, data)
    if portal is None:
        raise HTTPException(status_code=404, detail="Portal not found")
    return {"portal": portal}


@app.delete("/api/portals/{portal_id}")
async def delete_portal(portal_id: int):
    if not db.delete_portal(portal_id):
        raise HTTPException(status_code=404, detail="Portal not found")
    return {"deleted": True}


async def _sync_single_portal(
    portal_id: int,
    creds: SyncCredentials | None = None,
) -> dict[str, Any]:
    portal = db.get_portal(portal_id)
    if portal is None:
        return {"portal_id": portal_id, "status": "error", "message": "Portal not found", "inserted": 0, "updated": 0}

    # Inject device-local credentials only in memory for this sync call (never persisted on server)
    if creds is not None:
        portal["username"] = creds.username
        portal["password"] = creds.password
        portal["session_token"] = creds.session_token

    adapter = get_adapter(portal["adapter_type"])
    if adapter is None:
        msg = f"No adapter found for {portal['adapter_type']}"
        db.record_portal_sync(portal_id, "error", msg)
        return {"portal_id": portal_id, "name": portal["name"], "status": "error", "message": msg, "inserted": 0, "updated": 0}

    result = await adapter.fetch_jobs(portal)
    inserted, updated = (0, 0)
    if result.jobs:
        inserted, updated = db.upsert_jobs(portal_id, result.jobs)

    db.record_portal_sync(portal_id, result.status, result.message)
    return {
        "portal_id": portal_id,
        "name": portal["name"],
        "status": result.status,
        "message": result.message,
        "fetched": len(result.jobs),
        "inserted": inserted,
        "updated": updated,
    }


@app.post("/api/portals/{portal_id}/sync")
async def sync_portal(portal_id: int, creds: SyncCredentials | None = None):
    portal = db.get_portal(portal_id)
    if portal is None:
        raise HTTPException(status_code=404, detail="Portal not found")
    summary = await _sync_single_portal(portal_id, creds)
    return {"sync": summary, "portal": db.get_portal(portal_id)}


@app.post("/api/sync-all")
async def sync_all_portals(payload: SyncAllRequest | None = None):
    portals = [p for p in db.list_portals() if p["enabled"]]
    if not portals:
        return {"results": [], "message": "No enabled portals to sync."}
    cred_map = payload.credentials if payload else {}
    results = await asyncio.gather(
        *[_sync_single_portal(p["id"], cred_map.get(str(p["id"]))) for p in portals]
    )
    return {"results": results}


@app.get("/api/jobs")
async def list_jobs(
    portal_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    remote_only: bool = Query(default=False),
    limit: int = Query(default=200, ge=1, le=500),
):
    jobs = db.list_jobs(portal_id=portal_id, status=status, q=q, remote_only=remote_only, limit=limit)
    return {"jobs": jobs, "count": len(jobs)}


@app.patch("/api/jobs/{job_id}")
async def update_job(job_id: int, payload: JobStatusUpdate):
    job = db.update_job_status(job_id, payload.status, payload.notes)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"job": job}


@app.get("/api/jobs/{job_id}/resume-analysis")
async def get_job_resume_analysis(job_id: int):
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"analysis": resume_builder.analyze_resume_for_job(job)}


@app.get("/api/jobs/{job_id}/resume.pdf")
async def download_job_resume(job_id: int):
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    pdf_bytes = resume_builder.build_ats_pdf_bytes(job)
    safe_company = "".join(c if c.isalnum() else "_" for c in (job.get("company") or "Role")).strip("_")[:30] or "Role"
    filename = f"Nisarg_Bhatt_CV_{safe_company}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/jobs/{job_id}/resume.docx")
async def download_job_resume_docx(job_id: int):
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    docx_bytes = resume_builder.build_ats_docx_bytes(job)
    safe_company = "".join(c if c.isalnum() else "_" for c in (job.get("company") or "Role")).strip("_")[:30] or "Role"
    filename = f"Nisarg_Bhatt_CV_{safe_company}.docx"
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/stats")
async def get_stats():
    return db.get_job_stats()


@app.get("/api/profile")
async def get_profile():
    return {"profile": db.get_profile()}


@app.put("/api/profile")
async def update_profile(payload: ProfileUpdate):
    return {"profile": db.update_profile(payload.model_dump())}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
