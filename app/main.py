# app/main.py

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import resume, jobs, matcher, agent
from app.core.database import Base, engine
from app.middleware.rate_limiter import RateLimitMiddleware
from app.services.cache_service import embedding_cache, match_cache, skills_cache
from sqlalchemy import text, inspect

import app.models.resume  # noqa: F401
import app.models.job  # noqa: F401
import app.models.chat_session  # noqa: F401
import app.models.agent_memory  # noqa: F401

Base.metadata.create_all(bind=engine)


def run_migrations():
    """Apply incremental schema changes without Alembic."""
    conn = engine.connect()
    try:
        inspector = inspect(engine)
        columns = [col["name"] for col in inspector.get_columns("resumes")]
        if "email" not in columns:
            conn.execute(text("ALTER TABLE resumes ADD COLUMN email VARCHAR(255)"))
            print("[Migration] Added 'email' column to resumes table")

        conn.execute(
            text("CREATE UNIQUE INDEX IF NOT EXISTS uq_resume_email ON resumes (email)")
        )
        print("[Migration] Ensured unique index uq_resume_email")

        conn.commit()
    except Exception as e:
        print(f"[Migration error] {e}")
    finally:
        conn.close()


run_migrations()

app = FastAPI(
    title="AI Resume Matcher API",
    version="1.0.0",
    description="Backend API for Resume ↔ Job Description Matching"
)

app.add_middleware(
    RateLimitMiddleware,
    requests_per_minute=60,
    agent_requests_per_minute=15,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resume.router, prefix="/api/v1/resume", tags=["Resume"])
app.include_router(jobs.router, prefix="/api/v1/jobs", tags=["Jobs"])
app.include_router(matcher.router, prefix="/api/v1/matcher", tags=["Matcher"])
app.include_router(agent.router, prefix="/api/v1/query", tags=["agent"])


@app.get("/")
def root():
    return {
        "message": "AI Resume Matcher API Running",
        "docs": "/docs",
        "version": "1.0.0",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "caches": {
            "embeddings": embedding_cache.stats,
            "matches": match_cache.stats,
            "skills": skills_cache.stats,
        },
    }