import re
import unicodedata
from dataclasses import dataclass
from .models import ProductInput


EXCLUDED_CONDITIONS = (
    "福利品", "二手", "二手機", "整新品", "展示品", "拆封品", "樣品機",
    "refurbished", "renewed", "used", "display unit",
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").upper()
    return re.sub(r"[^A-Z0-9\u4e00-\u9fff]+", "", text)


def model_tokens(model: str) -> list[str]:
    raw = unicodedata.normalize("NFKC", model or "").upper()
    tokens = re.findall(r"[A-Z0-9]+", raw)
    return [t for t in tokens if len(t) >= 2]


def contains_excluded_condition(text: str) -> bool:
    normalized = (text or "").lower()
    return any(word.lower() in normalized for word in EXCLUDED_CONDITIONS)


def exact_model_match(expected: str, page_text: str) -> bool:
    # Prefer the complete normalized model. This prevents NH-70G-L from being
    # confused with another model that merely contains NH and 70G separately.
    whole_model = normalize(expected)
    haystack = normalize(page_text)
    return bool(whole_model and whole_model in haystack)


def field_match(expected: str, page_text: str) -> bool:
    if not expected:
        return True
    return normalize(expected) in normalize(page_text)


@dataclass(frozen=True)
class MatchDecision:
    matched: bool
    reason: str


def validate_product(product: ProductInput, title: str, detail_text: str) -> MatchDecision:
    combined = f"{title} {detail_text}"
    # Related/recommended products elsewhere in the page may say 福利品 or
    # 展示品. Only the actual product title is authoritative for condition.
    if contains_excluded_condition(title):
        return MatchDecision(False, "排除福利品、二手、整新、展示或拆封商品")
    if not exact_model_match(product.model, combined):
        return MatchDecision(False, "型號不一致")
    checks = {
        "品牌": product.brand,
        "規格": product.spec,
        "容量": product.capacity,
        "顏色": product.color,
        "版本": product.version,
        "組合內容": product.bundle,
    }
    mismatched = [label for label, value in checks.items() if value and not field_match(value, combined)]
    if mismatched:
        return MatchDecision(False, f"{','.join(mismatched)}不一致或頁面未明載")
    return MatchDecision(True, "型號與指定規格一致")
