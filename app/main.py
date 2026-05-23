from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
from app.api.middleware import add_middleware
from app.api.routes import chat, sessions, summary
from app.graph_db.client import neo4j_client
from app.db.client import engine
import structlog
import logging
from prometheus_fastapi_instrumentator import Instrumentator
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

structlog.configure(
    processors=[
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up Symptom Triage Chatbot...")
    await neo4j_client.verify_connectivity()
    yield
    logger.info("Shutting down...")
    await neo4j_client.close()
    await engine.dispose()

app = FastAPI(
    title="Symptom Triage Chatbot",
    description="Backend API for AI Medical Triage with Knowledge Graph Intelligence.",
    version="1.0.0",
    lifespan=lifespan,
    contact={
        "name": "Symptom Triage API Support",
    }
)

add_middleware(app)

Instrumentator().instrument(app).expose(app, include_in_schema=True)

@app.middleware("http")
async def structlog_middleware(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(
        method=request.method,
        url=str(request.url),
        client_ip=request.client.host if request.client else None
    )
    response = await call_next(request)
    structlog.contextvars.bind_contextvars(status_code=response.status_code)
    logger.info("API request completed")
    return response

app.include_router(sessions.router, prefix="/api/v1/sessions", tags=["Sessions"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["Chat Triase"])
app.include_router(summary.router, prefix="/api/v1/summary", tags=["Doctor Summary"])

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", tags=["UI"])
async def serve_ui():
    return FileResponse("static/index.html")

@app.get("/api/v1/health", tags=["Health"])
async def health_check():
    return {"status": "ok", "service": "Symptom Triage API"}
