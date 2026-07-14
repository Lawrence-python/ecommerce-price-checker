import json
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from playwright.async_api import async_playwright
from .excel import build_excel
from .models import CheckRequest, ProductResult
from .service import PriceCheckService


@asynccontextmanager
async def lifespan(app: FastAPI):
    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(headless=os.getenv("HEADLESS", "true").lower() == "true")
    app.state.browser = browser
    yield
    await browser.close()
    await playwright.stop()


app = FastAPI(title="電商價格查核工具 API", version="1.0.0", lifespan=lifespan)
origins = [v.strip() for v in os.getenv("ALLOWED_ORIGINS", "http://localhost:8000").split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST"], allow_headers=["*"])


@app.get("/api/health")
async def health():
    return {"ok": True}


@app.post("/api/check", response_model=list[ProductResult])
async def check(request: CheckRequest):
    service = PriceCheckService(app.state.browser)
    return await service.check_all(request.products)


@app.post("/api/export")
async def export(results: list[ProductResult]):
    if not results:
        raise HTTPException(400, "沒有可匯出的結果")
    stream = build_excel(results)
    return StreamingResponse(
        stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=price-check-results.xlsx"},
    )


app.mount("/", StaticFiles(directory="web", html=True), name="web")

