from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

from oe3_doc_blocks import BLOCKS
from oe3_doc_tables import FIGURES, TABLES

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "OE3_avance_parcial.docx"
FONT = "Times New Roman"


def set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "bottom"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "12")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "000000")
        borders.append(element)
    for edge in ("left", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "none")
        element.set(qn("w:sz"), "0")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "auto")
        borders.append(element)
    old = tbl_pr.find(qn("w:tblBorders"))
    if old is not None:
        tbl_pr.remove(old)
    tbl_pr.append(borders)


def set_bottom_border(cell) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), "000000")
    borders.append(bottom)


def set_cell_text(cell, text: str, *, bold: bool = False, size: float = 12,
                  center: bool = True) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(str(text))
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold


def add_caption(number: str, title: str) -> None:
    paragraph = DOC.add_paragraph(style="List Paragraph")
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.left_indent = Pt(0)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run(number)
    run.font.name = FONT
    run.font.size = Pt(12)
    run.font.bold = True
    paragraph2 = DOC.add_paragraph(style="List Paragraph")
    paragraph2.paragraph_format.keep_with_next = True
    paragraph2.paragraph_format.left_indent = Pt(0)
    paragraph2.paragraph_format.space_before = Pt(1)
    paragraph2.paragraph_format.space_after = Pt(3)
    paragraph2.paragraph_format.line_spacing = 1.0
    run = paragraph2.add_run(title)
    run.font.name = FONT
    run.font.size = Pt(12)
    run.font.italic = True


def add_source() -> None:
    paragraph = DOC.add_paragraph(style="List Paragraph")
    paragraph.paragraph_format.left_indent = Pt(0)
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    run = paragraph.add_run("Nota. Elaboración propia.")
    run.font.name = FONT
    run.font.size = Pt(12)


def add_figure_caption(number: str, title: str) -> None:
    paragraph = DOC.add_paragraph()
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(number)
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.bold = True
    paragraph2 = DOC.add_paragraph()
    paragraph2.paragraph_format.keep_with_next = True
    paragraph2.paragraph_format.space_before = Pt(0)
    paragraph2.paragraph_format.space_after = Pt(4)
    run = paragraph2.add_run(title)
    run.font.name = FONT
    run.font.size = Pt(10.5)
    run.font.italic = True


def add_figure_source() -> None:
    paragraph = DOC.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(8)
    run = paragraph.add_run("Fuente: elaboración propia.")
    run.font.name = FONT
    run.font.size = Pt(9)
    run.font.italic = True


def add_table(key: str) -> None:
    item = TABLES[key]
    add_caption(f"Tabla {item['number']}", item["title"])
    table = DOC.add_table(rows=1, cols=len(item["headers"]))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    set_table_borders(table)
    for index, width in enumerate(item["widths"]):
        table.columns[index].width = Cm(width)
    header = table.rows[0]
    tr_pr = header._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)
    for index, text in enumerate(item["headers"]):
        cell = header.cells[index]
        cell.width = Cm(item["widths"][index])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_bottom_border(cell)
        set_cell_text(cell, text, bold=True)
    for row in item["rows"]:
        cells = table.add_row().cells
        for index, text in enumerate(row):
            cells[index].width = Cm(item["widths"][index])
            cells[index].vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_text(cells[index], text)
    for row in table.rows:
        tr_pr = row._tr.get_or_add_trPr()
        if tr_pr.find(qn("w:cantSplit")) is None:
            tr_pr.insert(0, OxmlElement("w:cantSplit"))
    for cell in table.rows[-1].cells:
        for paragraph in cell.paragraphs:
            paragraph.paragraph_format.keep_with_next = True
    add_source()


def add_figure(key: str) -> None:
    item = FIGURES[key]
    picture = DOC.add_paragraph()
    picture.alignment = WD_ALIGN_PARAGRAPH.CENTER
    picture.paragraph_format.keep_with_next = True
    picture.paragraph_format.space_before = Pt(6)
    picture.paragraph_format.space_after = Pt(2)
    picture.add_run().add_picture(str(ROOT / item["path"]), width=Inches(6.2))
    add_figure_caption(f"Figura {item['number']}.", item["title"])
    add_figure_source()


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    prefix = paragraph.add_run("Página ")
    prefix.font.name = FONT
    prefix.font.size = Pt(9)
    run = paragraph.add_run()
    run.font.name = FONT
    run.font.size = Pt(9)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instruction)
    run._r.append(end)


def configure_document() -> None:
    section = DOC.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    normal = DOC.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)

    sizes = {"Heading 1": 15, "Heading 2": 13, "Heading 3": 12, "Heading 4": 12}
    for name, size in sizes.items():
        style = DOC.styles[name]
        style.font.name = FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)

    sub = DOC.styles.add_style("Subseccion", WD_STYLE_TYPE.PARAGRAPH)
    sub.base_style = DOC.styles["Normal"]
    sub.font.name = FONT
    sub.font.size = Pt(12)
    sub.font.bold = True
    sub.paragraph_format.keep_with_next = True
    sub.paragraph_format.space_before = Pt(10)
    sub.paragraph_format.space_after = Pt(4)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = header.add_run(
        "Sistema DFL para Grupo Cimenta | Objetivo específico 3 | Avance parcial 50 %"
    )
    run.font.name = FONT
    run.font.size = Pt(8.5)
    run.font.color.rgb = RGBColor(90, 90, 90)
    add_page_number(section.footer.paragraphs[0])


def build() -> None:
    global DOC
    DOC = Document()
    configure_document()
    DOC.core_properties.title = "Objetivo específico 3: avance parcial del 50 %"
    DOC.core_properties.subject = "Documentación de la implementación del OE3"
    DOC.core_properties.author = "Tesis DFL"
    for kind, value in BLOCKS:
        if kind in {"h1", "h2", "h3", "h4"}:
            DOC.add_heading(value, level=int(kind[1]))
        elif kind == "sub":
            DOC.add_paragraph(value, style="Subseccion")
        elif kind == "p":
            DOC.add_paragraph(value)
        elif kind == "lead":
            paragraph = DOC.add_paragraph()
            run = paragraph.add_run(value)
            run.font.name = FONT
            run.font.size = Pt(12)
            run.font.bold = True
        elif kind == "bullet":
            DOC.add_paragraph(value, style="List Bullet")
        elif kind == "table":
            add_table(value)
        elif kind == "figure":
            add_figure(value)
        elif kind == "page_break":
            DOC.add_page_break()
        else:
            raise ValueError(f"Bloque no reconocido: {kind}")
    DOC.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
