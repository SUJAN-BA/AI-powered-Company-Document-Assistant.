from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.core.database import close_mongo_client
from app.routers import auth, chat, documents
from app.schemas.common import ApiResponse


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    close_mongo_client()


app = FastAPI(
    title="AI-Powered Company Document Assistant",
    description="Backend API foundation for authenticated document RAG workflows.",
    version="0.4.0",
    lifespan=lifespan,
)
logger = logging.getLogger(__name__)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    message = exc.detail if isinstance(exc.detail, str) else "Request could not be completed."
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "message": message, "data": None},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(request: Request, exc: RequestValidationError):
    issues = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"] if part != "body")
        issues.append(f"{location}: {error['msg']}" if location else error["msg"])
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": "Validation failed: " + "; ".join(issues),
            "data": None,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled request error", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": "An unexpected server error occurred.",
            "data": None,
        },
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get(
    "/health",
    tags=["System"],
    summary="Application health",
    response_model=ApiResponse[dict[str, str]],
)
async def health():
    return {"success": True, "message": "Application is healthy.", "data": {"status": "ok"}}

