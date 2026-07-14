from enum import Enum
from pydantic import BaseModel, Field, field_validator


class ResultStatus(str, Enum):
    AVAILABLE = "available"
    OUT_OF_STOCK = "out_of_stock"
    MODEL_NOT_FOUND = "model_not_found"
    UNCONFIRMED = "unconfirmed"


class ProductInput(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    model: str = Field(min_length=1, max_length=120)
    brand: str = Field(default="", max_length=100)
    spec: str = Field(default="", max_length=300)
    capacity: str = Field(default="", max_length=100)
    color: str = Field(default="", max_length=100)
    version: str = Field(default="", max_length=100)
    bundle: str = Field(default="", max_length=200)

    @field_validator("name", "model", "brand", "spec", "capacity", "color", "version", "bundle")
    @classmethod
    def trim(cls, value: str) -> str:
        return " ".join(value.strip().split())


class PlatformResult(BaseModel):
    platform: str
    status: ResultStatus
    price: int | None = None
    url: str | None = None
    title: str | None = None
    reason: str | None = None

    def excel_value(self) -> str:
        if self.status == ResultStatus.AVAILABLE and self.price is not None and self.url:
            return f"NT${self.price:,}＋{self.url}"
        if self.status == ResultStatus.OUT_OF_STOCK:
            return f"目前缺貨＋{self.url}" if self.url else "目前缺貨"
        if self.status == ResultStatus.MODEL_NOT_FOUND:
            return "查無此型號"
        return "無法確認"


class ProductResult(BaseModel):
    product: ProductInput
    momo: PlatformResult
    pchome: PlatformResult
    shopee: PlatformResult


class CheckRequest(BaseModel):
    products: list[ProductInput] = Field(min_length=1, max_length=100)

