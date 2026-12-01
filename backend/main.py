"""OsintX 3.0: local, privacy-first review workspace."""

from contextlib import asynccontextmanager
from pathlib import Path
import ipaddress

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from starlette.middleware.trustedhost import TrustedHostMiddleware

from review_store import ReviewBase
from routers import reviews


VERSION = "3.0.0-dev.1"
BASE_DIR = Path(__file__).resolve().parent


def create_app(database_url: str | None = None, *, testing: bool = False) -> FastAPI:
    database_url = database_url or f"sqlite:///{(BASE_DIR / 'osintx_v3.db').as_posix()}"
    engine = create_engine(database_url, connect_args={"check_same_thread": False})

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        ReviewBase.metadata.create_all(engine)
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="OsintX", version=VERSION, lifespan=lifespan, docs_url=None, redoc_url=None)
    app.state.review_sessions = sessionmaker(bind=engine)
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "127.0.0.1"] + (["testserver"] if testing else []),
    )

    @app.middleware("http")
    async def local_workspace(request: Request, call_next):
        client_host = request.client.host if request.client else ""
        try:
            local = ipaddress.ip_address(client_host).is_loopback
        except ValueError:
            local = testing and client_host == "testclient"
        if not local:
            return JSONResponse({"detail": "El espacio de trabajo es local."}, status_code=403)

        # Solo se aceptan cambios desde el mismo origen. Sin CORS ni credenciales remotas.
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            origin = request.headers.get("Origin")
            if origin and origin != str(request.base_url).rstrip("/"):
                return JSONResponse({"detail": "Origen no permitido."}, status_code=403)

        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, exc: RequestValidationError):
        # Evita repetir texto potencialmente sensible de una solicitud inválida.
        return JSONResponse({"detail": "Solicitud no válida."}, status_code=422)

    @app.get("/api/status")
    def status():
        return {"version": VERSION, "mode": "local", "external_requests": False}

    # Los conectores de v2 permanecen en el código, pero no se publican en esta fase.
    app.include_router(reviews.router)
    app.mount("/", StaticFiles(directory=BASE_DIR / "static", html=True), name="static")
    return app


app = create_app()
