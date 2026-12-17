from __future__ import annotations

import io

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

ORDERS_HEADERS = [
    "OC",
    "CLIENTE",
    "RUBRO",
    "PROVEEDOR",
    "MATERIAL",
    "FECHA O/C",
    "FECHA ENTREGA",
    "LEAD TIME",
    "TOTAL COMPRA",
    "TOTAL VENTA + IGV",
    "UTILIDAD",
    "TIPO DE COMPRA",
    "DIAS_DIFERIDOS",
    "CANTIDAD",
    "UM",
]
CASH_HEADERS = [
    "FECHA",
    "DINERO EN CUENTA",
    "CUENTAS POR COBRAR",
    "CUENTAS POR PAGAR",
]


def build_weekly_template() -> bytes:
    workbook = Workbook()
    orders_sheet = workbook.active
    orders_sheet.title = "PEDIDOS"
    cash_sheet = workbook.create_sheet("CAJA")
    for sheet, headers in ((orders_sheet, ORDERS_HEADERS), (cash_sheet, CASH_HEADERS)):
        sheet.append(headers)
        for cell in sheet[1]:
            cell.font = Font(bold=True)
        sheet.freeze_panes = "A2"
        for index, header in enumerate(headers, start=1):
            sheet.column_dimensions[get_column_letter(index)].width = max(
                14, min(28, len(header) + 4)
            )
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
