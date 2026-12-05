"""Independent FastAPI entry point for requirement traceability APIs."""

from contextlib import asynccontextmanager
import logging
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse

from .config import get_settings, validate_settings
from .database import get_engine, verify_database_connection
from .routers import auth, projects, requirements, source, traceability

from .routers import ai_analysis


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("requirement_traceability")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    validate_settings(settings)
    verify_database_connection()
    logger.info("Traceability API connected to configured PostgreSQL database")
    yield
    get_engine().dispose()


app = FastAPI(
    title="Requirement Traceability and Change History API",
    description=(
        "REST backend for requirements, version history, static Python structure, test inventory, "
        "and manually curated traceability links. No source is executed and no AI matching is performed."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request.state.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))[:100]
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={"error": {"code": f"HTTP_{exc.status_code}", "message": str(exc.detail), "request_id": getattr(request.state, "request_id", "")}},
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = [
        {"field": ".".join(str(part) for part in error.get("loc", ())), "message": error.get("msg", "Invalid value.")}
        for error in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "VALIDATION_ERROR", "message": "Request validation failed.", "details": errors, "request_id": getattr(request.state, "request_id", "")}},
    )


@app.exception_handler(Exception)
async def internal_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled API error request_id=%s", getattr(request.state, "request_id", ""))
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "INTERNAL_ERROR", "message": "An internal error occurred.", "request_id": getattr(request.state, "request_id", "")}},
    )


@app.get("/health", tags=["system"])
def health():
    verify_database_connection()
    return {"status": "ok", "database": "postgresql", "service": "requirement-traceability"}


settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)

api_prefix = "/api/v1"
app.include_router(auth.router, prefix=api_prefix)
app.include_router(projects.router, prefix=api_prefix)
app.include_router(requirements.router, prefix=api_prefix)
app.include_router(source.router, prefix=api_prefix)
app.include_router(traceability.router, prefix=api_prefix)
app.include_router(ai_analysis.router, prefix="/api/v1")


def custom_openapi() -> dict:
    if app.openapi_schema:
        return app.openapi_schema
    document = get_openapi(title=app.title, version=app.version, description=app.description, routes=app.routes)
    schemas = document.setdefault("components", {}).setdefault("schemas", {})
    schemas["APIErrorDetail"] = {
        "type": "object",
        "properties": {
            "code": {"type": "string"},
            "message": {"type": "string"},
            "request_id": {"type": "string"},
            "details": {"type": "array", "items": {"type": "object", "additionalProperties": {"type": "string"}}},
        },
        "required": ["code", "message", "request_id"],
    }
    schemas["APIError"] = {
        "type": "object",
        "properties": {"error": {"$ref": "#/components/schemas/APIErrorDetail"}},
        "required": ["error"],
    }
    error_response = {
        "description": "Structured API error.",
        "content": {"application/json": {"schema": {"$ref": "#/components/schemas/APIError"}}},
    }
    for path, path_item in document["paths"].items():
        for method, operation in path_item.items():
            if not isinstance(operation, dict) or "responses" not in operation:
                continue
            codes = {"422", "500"}
            if operation.get("security"):
                codes.add("401")
                if path.startswith(("/api/v1/projects/", "/api/v1/requirements/", "/api/v1/source-snapshots/", "/api/v1/test-cases/")):
                    codes.add("404")
            if "upload" in path:
                codes.add("413")
            if path.endswith("/auth/register") or (path.endswith("/projects") and method == "post") or (method == "patch" and path.endswith("/{project_id}")):
                codes.add("409")
            for code in codes:
                operation["responses"][code] = error_response
    app.openapi_schema = document
    return document


app.openapi = custom_openapi
