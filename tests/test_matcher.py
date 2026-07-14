from app.matcher import contains_excluded_condition, exact_model_match, validate_product
from app.models import ProductInput


def test_model_normalizes_punctuation_and_case():
    assert exact_model_match("MZ-V9P2T0BW", "Samsung SSD 型號 mz v9p2t0bw")


def test_rejects_similar_but_wrong_model():
    assert not exact_model_match("WH-1000XM5", "Sony WH-1000XM4 黑色")


def test_rejects_refurbished():
    product = ProductInput(name="耳機", model="WH-1000XM5", brand="Sony", color="黑色")
    decision = validate_product(product, "Sony WH-1000XM5 福利品", "黑色")
    assert not decision.matched


def test_all_requested_fields_must_appear():
    product = ProductInput(name="SSD", model="MZ-V9P2T0BW", brand="Samsung", capacity="2TB")
    assert validate_product(product, "Samsung MZ-V9P2T0BW", "2TB PCIe 4.0").matched
    assert not validate_product(product, "Samsung MZ-V9P2T0BW", "1TB PCIe 4.0").matched


def test_excluded_conditions():
    assert contains_excluded_condition("展示品出清")
    assert not contains_excluded_condition("全新公司貨")

