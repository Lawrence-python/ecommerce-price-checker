from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from .models import ProductResult


def build_excel(results: list[ProductResult]) -> BytesIO:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "價格查核結果"
    headers = ["品名", "MOMO價格", "PCHOME價格", "蝦皮價格"]
    sheet.append(headers)
    for result in results:
        label = f"{result.product.name} {result.product.model}".strip()
        sheet.append([
            label,
            result.momo.excel_value(),
            result.pchome.excel_value(),
            result.shopee.excel_value(),
        ])
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17324D")
        cell.alignment = Alignment(horizontal="center")
    widths = [32, 65, 65, 65]
    for i, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(i)].width = width
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    sheet.freeze_panes = "A2"
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return stream

