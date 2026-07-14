from .base import PlatformScraper


class ShopeeScraper(PlatformScraper):
    name = "蝦皮"
    search_url = "https://shopee.tw/search?keyword={query}"
    result_links = "a[href*='-i.'], a[data-sqe='link']"
    title_selectors = ("h1", "div[data-testid='pdp-product-title']", "[class*='product-title']")
    price_selectors = ("meta[itemprop='price']", "div[data-testid='pdp-product-price']", ".pqTWkA", "[class*='product-price']")
    sold_out_markers = PlatformScraper.sold_out_markers + ("商品已下架", "售完")

    def build_search_url(self, query: str) -> str:
        from urllib.parse import quote_plus
        return self.search_url.format(query=quote_plus(query))

    def absolute_url(self, href: str) -> str:
        if href.startswith("http"):
            return href
        return "https://shopee.tw" + (href if href.startswith("/") else "/" + href)
