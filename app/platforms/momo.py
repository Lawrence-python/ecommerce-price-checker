from .base import PlatformScraper


class MomoScraper(PlatformScraper):
    name = "MOMO"
    search_url = "https://www.momoshop.com.tw/search/searchShop.jsp?keyword={query}"
    result_links = ("a[href*='/product/'], a[href*='/goods/GoodsDetail.jsp'], "
                    "a[href*='goods.momo.com.tw/goodsDetail.jsp']")
    title_selectors = ("h1", "[data-testid='product-name']", ".prdName", ".goodsName", ".productName")
    price_selectors = ("meta[itemprop='price']", "[data-testid='product-price']", ".priceTxt .special", ".prdPrice", ".specialPrice")

    def build_search_url(self, query: str) -> str:
        from urllib.parse import quote_plus
        return self.search_url.format(query=quote_plus(query))

    def absolute_url(self, href: str) -> str:
        if href.startswith("http"):
            return href
        return "https://www.momoshop.com.tw" + (href if href.startswith("/") else "/" + href)
