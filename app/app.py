from fastapi import BackgroundTasks, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from .agent import ICPAutomation
from .schema import Company
from .db import create_db_and_tables, Company_table, get_async_session
from .tools import accessible_tools
from contextlib import asynccontextmanager
import uuid
import json

@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

active_jobs = {}

@app.post("/analyze")
async def analyze_company(company: Company, background_tasks: BackgroundTasks):
    url = company.website
    automation = ICPAutomation(url, accessible_tools=accessible_tools)
    automation.state["company_name"] = company.name

    job_id = str(uuid.uuid4()) 
    active_jobs[job_id] = automation
    background_tasks.add_task(run_and_save, job_id, company.name)
    return {"job_id": job_id}

async def run_and_save(job_id, name):
    automation = active_jobs.get(job_id)
    if not automation:
        return

    try:
        # 1. Execute the Agent Logic
        await automation.researcher_agent()
        await automation.maker_agent()
        
        # 2. Use your generator as a context manager
        # Since get_async_session() yields, we use 'async with'
        async for session in get_async_session(): 
            new_company = Company_table(
                name=name,
                website=automation.url,
                summary=automation.state["summary"],
                # Persist the ICP report as JSON text for compatibility with string columns.
                ICP=json.dumps(automation.state["icp_report"])
            )
            session.add(new_company)
            await session.commit()
            await session.refresh(new_company)
            break # Exit after the first yield/commit

        print(f"Analysis for {name} saved to database.")

    except Exception as e:
        print(f"Error in background task: {e}")
        automation.state["status"] = f"Error: {str(e)}"


@app.get("/status/{id}")
async def get_status(id: str):
    job = active_jobs.get(id)
    if not job:
        return {"error": "Not found"}

    is_complete = job.state["status"] == "Complete"
    return {
        "company_name": job.state.get("company_name"),
        "website": job.state.get("url"),
        "status": job.state["status"],
        "is_complete": is_complete,
        "summary": job.state.get("summary") if is_complete else None,
        "report": job.state.get("icp_report") if is_complete else None,
    }


@app.get("/companies")
async def list_companies():
    async for session in get_async_session():
        rows = await session.execute(select(Company_table).order_by(Company_table.id.desc()))
        companies = rows.scalars().all()

        payload = []
        for row in companies:
            report = None
            if row.ICP:
                try:
                    report = json.loads(row.ICP)
                except json.JSONDecodeError:
                    report = row.ICP

            payload.append(
                {
                    "id": row.id,
                    "name": row.name,
                    "website": row.website,
                    "summary": row.summary,
                    "report": report,
                }
            )

        return payload

