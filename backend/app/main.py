from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import auth, chat, documents


settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    if hasattr(app.state, "mongo_client"):
        app.state.mongo_client.close()


app = FastAPI(
    title="AI-Powered Company Document Assistant",
    description="Backend API foundation for authenticated document RAG workflows.",
    version="0.4.0",
    lifespan=lifespan,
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


@app.get("/health", tags=["System"], summary="Application health")
async def health():
    return {"status": "ok"}

