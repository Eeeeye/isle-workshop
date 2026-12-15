"""One local process, a single SQLite file and bundled browser dependencies."""

import os
import sqlite3
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import cinema, crm, desks, editions, festival, orders, rights, show, workbench
from .core import ROOT, Problem, init, unit


@asynccontextmanager
async def lifespan(app):
    if os.getenv("ISLE_LOCAL_PREVIEW") != "1":
        raise RuntimeError("仅限本机演练，请使用 README 中的启动命令")
    init()
    with unit(True) as conn:
        rights.seed(conn)
    yield


app = FastAPI(
    title="屿造 · 工艺工作站",
    version="4.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url="/openapi.json",
)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver", "workshop"]
)


def error(code, message, status):
    return JSONResponse(
        {"code": code, "message": message},
        status_code=status,
        headers={"Cache-Control": "no-store"},
    )


@app.exception_handler(Problem)
async def expected(request, exc):
    return error(exc.key, exc.detail, exc.status)


@app.exception_handler(HTTPException)
async def missing(request, exc):
    return error("http", "没有找到对应的路径或方法", exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation(request, exc):
    return error("shape", "请核对字段、格式及范围", 422)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method not in ("GET", "HEAD"):
        size = request.headers.get("content-length", "0")
        if (
            not size.isascii()
            or not size.isdigit()
            or len(size) > 7
            or int(size) > 65536
            or "transfer-encoding" in request.headers
        ):
            return error("size", "单次仅接受 64 KiB 以内的配置数据", 413)
        if (
            request.headers.get("sec-fetch-site") == "cross-site"
            or request.headers.get("content-type", "").split(";")[0] != "application/json"
        ):
            return error("json", "请从本机页面提交 JSON 数据", 415)
    try:
        response = await call_next(request)
    except sqlite3.OperationalError:
        return error("busy", "本地数据服务正忙，请重试", 503)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "Referrer-Policy": "no-referrer",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; worker-src 'self' blob:",
        }
    )
    return response


@app.get("/api/health")
def health():
    with unit() as c:
        return {
            "ready": c.execute("SELECT count(*) FROM equipment").fetchone()[0] >= 4,
            "stage": app.version,
        }


app.include_router(workbench.api)
app.include_router(rights.api)
app.include_router(editions.api)
app.include_router(orders.api)
app.include_router(desks.api)
app.include_router(show.api)
app.include_router(crm.api)
app.include_router(cinema.api)
app.include_router(festival.api)


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(ROOT / "atelier/index.html")


app.mount("/dist", StaticFiles(directory=ROOT / "dist", check_dir=False), name="dist")
app.mount("/assets", StaticFiles(directory=ROOT / "assets"), name="assets")
