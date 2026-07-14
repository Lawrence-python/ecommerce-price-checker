import asyncio
import os
from playwright.async_api import Browser
from .models import PlatformResult, ProductInput, ProductResult, ResultStatus
from .platforms.momo import MomoScraper
from .platforms.pchome import PChomeScraper
from .platforms.shopee import ShopeeScraper


TIMEOUT = int(os.getenv("REQUEST_TIMEOUT_MS", "30000"))
RESULT_LIMIT = int(os.getenv("SEARCH_RESULT_LIMIT", "8"))
MAX_CONCURRENCY = int(os.getenv("MAX_CONCURRENCY", "2"))


class PriceCheckService:
    def __init__(self, browser: Browser):
        self.browser = browser
        self.semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
        self.scrapers = [
            MomoScraper(TIMEOUT, RESULT_LIMIT),
            PChomeScraper(TIMEOUT, RESULT_LIMIT),
            ShopeeScraper(TIMEOUT, RESULT_LIMIT),
        ]

    async def check_product(self, product: ProductInput) -> ProductResult:
        # Incognito context per product: no cookies, cache, page, candidates, or state can leak to the next row.
        async with self.semaphore:
            context = await self.browser.new_context(
                locale="zh-TW",
                timezone_id="Asia/Taipei",
                user_agent=("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"),
            )
            try:
                results = []
                for scraper in self.scrapers:
                    # Sequential within a row avoids bursty bot-like traffic and keeps audit order deterministic.
                    results.append(await scraper.search(context, product))
                return ProductResult(product=product, momo=results[0], pchome=results[1], shopee=results[2])
            finally:
                await context.close()

    async def check_all(self, products: list[ProductInput]) -> list[ProductResult]:
        tasks = [asyncio.create_task(self.check_product(product)) for product in products]
        output = []
        for product, task in zip(products, tasks):
            try:
                output.append(await task)
            except Exception as exc:
                fallback = lambda platform: PlatformResult(
                    platform=platform, status=ResultStatus.UNCONFIRMED,
                    reason=f"批次處理失敗: {type(exc).__name__}",
                )
                output.append(ProductResult(
                    product=product, momo=fallback("MOMO"),
                    pchome=fallback("PChome 24h"), shopee=fallback("蝦皮"),
                ))
        return output

