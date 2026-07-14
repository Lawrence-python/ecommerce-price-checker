import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from urllib.parse import quote_plus
from playwright.async_api import BrowserContext, Page, TimeoutError as PlaywrightTimeoutError
from ..matcher import contains_excluded_condition, exact_model_match, validate_product
from ..models import PlatformResult, ProductInput, ResultStatus


@dataclass(frozen=True)
class Candidate:
    title: str
    url: str


class PlatformScraper(ABC):
    name: str
    search_url: str
    result_links: str
    title_selectors: tuple[str, ...]
    price_selectors: tuple[str, ...]
    sold_out_markers: tuple[str, ...] = ("已售完", "缺貨", "補貨中", "暫無庫存", "目前無法購買")

    def __init__(self, timeout_ms: int = 30000, result_limit: int = 8):
        self.timeout_ms = timeout_ms
        self.result_limit = result_limit

    @abstractmethod
    def build_search_url(self, query: str) -> str:
        return self.search_url.format(query=quote_plus(query))

    async def search(self, context: BrowserContext, product: ProductInput) -> PlatformResult:
        # A fresh Page is created for every product/platform pair and always closed.
        page = await context.new_page()
        try:
            query = " ".join(filter(None, [product.brand, product.name, product.model]))
            await page.goto(self.build_search_url(query), wait_until="domcontentloaded", timeout=self.timeout_ms)
            await self.dismiss_popups(page)
            candidates = await self.collect_candidates(page)
            if not candidates:
                return self.result(ResultStatus.MODEL_NOT_FOUND, reason="搜尋結果沒有候選商品")

            found_exact_model = False
            last_unconfirmed = None
            for candidate in candidates[: self.result_limit]:
                if contains_excluded_condition(candidate.title):
                    continue
                if not exact_model_match(product.model, candidate.title):
                    continue
                found_exact_model = True
                checked = await self.inspect_candidate(page, product, candidate)
                if checked.status in (ResultStatus.AVAILABLE, ResultStatus.OUT_OF_STOCK):
                    return checked
                last_unconfirmed = checked
            if last_unconfirmed is not None:
                return last_unconfirmed
            return self.result(
                ResultStatus.UNCONFIRMED if found_exact_model else ResultStatus.MODEL_NOT_FOUND,
                reason="候選頁無法證明全部規格一致" if found_exact_model else "搜尋結果型號不一致",
            )
        except PlaywrightTimeoutError:
            return self.result(ResultStatus.UNCONFIRMED, reason="網站逾時")
        except Exception as exc:
            return self.result(ResultStatus.UNCONFIRMED, reason=f"{type(exc).__name__}: {str(exc)[:160]}")
        finally:
            await page.close()

    async def collect_candidates(self, page: Page) -> list[Candidate]:
        # Search pages render client-side. Wait, scroll, and allow lazy-loaded
        # cards to enter the DOM before deciding that no model exists.
        try:
            await page.wait_for_load_state("networkidle", timeout=min(self.timeout_ms, 10000))
        except Exception:
            pass
        await page.wait_for_timeout(2200)
        await page.mouse.wheel(0, 1000)
        await page.wait_for_timeout(1200)
        links = page.locator(self.result_links)
        count = min(await links.count(), self.result_limit * 2)
        candidates: list[Candidate] = []
        seen: set[str] = set()
        for i in range(count):
            link = links.nth(i)
            href = await link.get_attribute("href")
            title = (await link.get_attribute("title")) or (await link.inner_text())
            if not href or not title:
                continue
            url = self.absolute_url(href)
            if url in seen:
                continue
            seen.add(url)
            candidates.append(Candidate(" ".join(title.split()), url))
        return candidates

    async def inspect_candidate(self, page: Page, product: ProductInput, candidate: Candidate) -> PlatformResult:
        await page.goto(candidate.url, wait_until="domcontentloaded", timeout=self.timeout_ms)
        await self.dismiss_popups(page)
        await page.wait_for_timeout(900)
        title = await self.first_text(page, self.title_selectors) or candidate.title
        body = (await page.locator("body").inner_text())[:80000]
        decision = validate_product(product, title, body)
        if not decision.matched:
            return self.result(ResultStatus.UNCONFIRMED, url=page.url, title=title, reason=decision.reason)
        if any(marker in body for marker in self.sold_out_markers):
            return self.result(ResultStatus.OUT_OF_STOCK, url=page.url, title=title, reason="商品頁顯示缺貨")
        price_text = await self.first_text(page, self.price_selectors)
        price = self.parse_price(price_text or "")
        if price is None:
            return self.result(ResultStatus.UNCONFIRMED, url=page.url, title=title, reason="無法確認一般售價")
        return self.result(ResultStatus.AVAILABLE, price=price, url=page.url, title=title)

    async def first_text(self, page: Page, selectors: tuple[str, ...]) -> str | None:
        for selector in selectors:
            locator = page.locator(selector).first
            if await locator.count():
                if selector.startswith("meta"):
                    text = (await locator.get_attribute("content")) or ""
                else:
                    text = " ".join((await locator.inner_text()).split())
                if text:
                    return text
        return None

    async def dismiss_popups(self, page: Page) -> None:
        for label in ("關閉", "稍後再說", "取消", "我知道了"):
            button = page.get_by_text(label, exact=True).first
            if await button.count():
                try:
                    await button.click(timeout=800)
                except Exception:
                    pass

    @staticmethod
    def parse_price(text: str) -> int | None:
        # Only the selected ordinary price element is parsed; coupon/member/card text is never consulted.
        matches = re.findall(r"(?:NT\$|\$)?\s*([0-9][0-9,]{1,})", text.replace("元", ""))
        values = [int(v.replace(",", "")) for v in matches]
        return values[0] if values else None

    @abstractmethod
    def absolute_url(self, href: str) -> str:
        raise NotImplementedError

    def result(self, status: ResultStatus, **kwargs) -> PlatformResult:
        return PlatformResult(platform=self.name, status=status, **kwargs)
