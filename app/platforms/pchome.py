from .base import PlatformScraper


class PChomeScraper(PlatformScraper):
    name = "PChome 24h"
    search_url = "https://24h.pchome.com.tw/search/?q={query}"
    result_links = "a[href*='/prod/']"
    title_selectors = ("h1", "h1.c-prodInfoV2__title", ".prod_name")
    price_selectors = (".c-prodInfoV2__priceValue", ".price", "[data-testid='price']")

    def build_search_url(self, query: str) -> str:
        from urllib.parse import quote_plus
        return self.search_url.format(query=quote_plus(query))

    def absolute_url(self, href: str) -> str:
        if href.startswith("http"):
            return href
        return "https://24h.pchome.com.tw" + (href if href.startswith("/") else "/" + href)

