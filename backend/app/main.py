"""
FastAPI Application Entry Point for Candidate Deployment System
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from sqlalchemy import create_engine, text

from app.config import settings
from app.database import engine, Base
from app.api import candidates, courses, postings, deployments, recommendations, weight_config, location_slots

# Configure logging for Docker/production
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    force=True  # Override any existing configuration
)


def create_database_if_not_exists():
    """
    Create the database if it doesn't exist.
    Connects to postgres default database to check/create.
    """
    # Extract connection parameters
    db_url = settings.DATABASE_URL
    # Replace database name with 'postgres' to connect to default db
    if "candidate_deployment" in db_url:
        postgres_url = db_url.replace("/candidate_deployment", "/postgres")
    else:
        postgres_url = db_url

    # Create engine for postgres database
    postgres_engine = create_engine(postgres_url, echo=False, pool_pre_ping=True)

    try:
        # Check if database exists
        with postgres_engine.connect() as conn:
            result = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = 'candidate_deployment'")
            )
            exists = result.fetchone() is not None

            if not exists:
                # Create database
                conn.execute(text("COMMIT"))
                conn.execute(text("CREATE DATABASE candidate_deployment"))
                conn.execute(text("COMMIT"))
                print("✅ Database 'candidate_deployment' created successfully!")
            else:
                print("✅ Database 'candidate_deployment' already exists!")
    except Exception as e:
        print(f"⚠️  Warning: Could not create database: {e}")
        print("   Make sure PostgreSQL is running and accessible.")
    finally:
        postgres_engine.dispose()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan events - create database and tables on startup"""
    # Startup
    logger = logging.getLogger(__name__)
    logger.info("🚀 Starting Candidate Deployment System...")
    print("🚀 Starting Candidate Deployment System...")

    # Create database if not exists
    create_database_if_not_exists()

    # Create all tables
    Base.metadata.create_all(engine)
    print("✅ Database tables created successfully!")
    logger.info("✅ Database tables created successfully!")

    print("✅ Candidate Deployment System is ready!")
    logger.info("✅ Candidate Deployment System is ready!")
    yield
    # Shutdown
    print("👋 Shutting down Candidate Deployment System...")
    logger.info("👋 Shutting down Candidate Deployment System...")


# Initialize FastAPI app
app = FastAPI(
    title="Candidate Deployment System API",
    description="Army candidate deployment management and recommendation system",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Include Routers
app.include_router(candidates.router, prefix="/api/candidates", tags=["Candidates"])
app.include_router(courses.router, prefix="/api/courses", tags=["Courses"])
app.include_router(postings.router, prefix="/api/postings", tags=["Postings"])
app.include_router(deployments.router, prefix="/api/deployment-requests", tags=["Deployment Requests"])
app.include_router(recommendations.router, prefix="/api/recommendations", tags=["Recommendations"])
app.include_router(weight_config.router, prefix="/api", tags=["Weight Configuration"])
app.include_router(location_slots.router, prefix="/api/location-slots", tags=["Location Slots"])


# Health Check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Candidate Deployment System",
        "version": "1.0.0"
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Candidate Deployment System API",
        "docs": "/docs",
        "health": "/health"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8002,
        reload=True
    )
