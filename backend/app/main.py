from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, env
from app.database import connect
from mcp_server.server import BearerGate, build_mcp_app, mcp
from routes import auth, chat, commerce
from seed.load_dataset import ensure_seeded
from services.errors import CommerceError


def create_app() -> FastAPI:
    mcp_app = build_mcp_app()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        connect()
        ensure_seeded()
        async with mcp.session_manager.run():
            yield

    app = FastAPI(title="Twiggy Genie API", version="1.0.0", lifespan=lifespan)
    app.add_middleware(BearerGate)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[env("FRONTEND_ORIGIN", "http://localhost:5173"), "http://127.0.0.1:5173"],
        allow_methods=["*"], allow_headers=["*"], expose_headers=["Mcp-Session-Id"])

    @app.exception_handler(CommerceError)
    async def commerce_error(request, error: CommerceError):
        status = 404 if error.code == "NOT_FOUND" else 409
        return JSONResponse({"detail": error.message, "code": error.code}, status_code=status)

    app.include_router(auth.router)
    app.include_router(commerce.router)
    app.include_router(chat.router)

    @app.get("/health")
    def health():
        return {"status": "ok", "service": "Twiggy Genie API"}

    app.router.routes.extend(mcp_app.routes)  # POST /mcp

    built = BASE_DIR.parent / "frontend" / "dist"
    if built.is_dir():  # one service in production
        app.mount("/", StaticFiles(directory=built, html=True), name="web")
    return app


app = create_app()
