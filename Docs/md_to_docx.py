import os
import re
import sys
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls


COLOR_INK = RGBColor(0x1E, 0x1C, 0x1A)
COLOR_RED = RGBColor(0xA6, 0x2C, 0x1E)
COLOR_GOLD = RGBColor(0x8C, 0x62, 0x1F)
COLOR_MUTED = RGBColor(0x5A, 0x55, 0x4E)


def set_run_font(run, cn_font="宋体", en_font="Times New Roman", size_pt=11, bold=False, color=COLOR_INK):
    run.font.name = en_font
    run.font.size = Pt(size_pt)
    run.bold = bold
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:eastAsia"), cn_font)
    rFonts.set(qn("w:ascii"), en_font)
    rFonts.set(qn("w:hAnsi"), en_font)


def set_cell_shading(cell, hex_color):
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_table_borders(table, border_color="C8BDA8"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="A62C1E"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2DACB"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def add_inline_formatted(para, text, cn_font="宋体", en_font="Times New Roman", size_pt=11, base_color=COLOR_INK):
    # Strip markdown links [label](url) -> label (url) or label
    text = re.sub(r"\[([^\]]+)\]\((https?://[^\)]+)\)", r"\1（\2）", text)
    # Tokenize **bold** and `code`
    pattern = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")
    parts = pattern.split(text)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            r = para.add_run(part[2:-2])
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, bold=True, color=base_color)
        elif part.startswith("`") and part.endswith("`"):
            r = para.add_run(part[1:-1])
            set_run_font(r, cn_font="微软雅黑", en_font="Consolas", size_pt=max(size_pt - 0.5, 9), bold=False, color=COLOR_RED)
        else:
            r = para.add_run(part)
            set_run_font(r, cn_font=cn_font, en_font=en_font, size_pt=size_pt, bold=False, color=base_color)


def add_page_number_footer(section, footer_label):
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r1 = p.add_run(f"{footer_label}   —   第 ")
    set_run_font(r1, cn_font="微软雅黑", en_font="Segoe UI", size_pt=9, color=COLOR_MUTED)
    fld1 = parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w"))
    p._p.append(fld1)
    r2 = p.add_run(" 页")
    set_run_font(r2, cn_font="微软雅黑", en_font="Segoe UI", size_pt=9, color=COLOR_MUTED)


def convert_markdown_to_docx(md_path, docx_path, doc_subtitle="《活字·印》UE 5.3.2 期末大作业"):
    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.27)   # A4
    section.page_height = Inches(11.69)
    section.top_margin = Inches(0.95)
    section.bottom_margin = Inches(0.9)
    section.left_margin = Inches(1.0)
    section.right_margin = Inches(1.0)
    add_page_number_footer(section, doc_subtitle)

    # Normal style baseline
    normal = doc.styles["Normal"]
    normal.paragraph_format.line_spacing = 1.32
    normal.paragraph_format.space_after = Pt(5)

    i = 0
    n = len(lines)
    in_code = False
    code_buf = []

    while i < n:
        raw = lines[i]
        stripped = raw.strip()

        # Code block handling
        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                code_buf = []
            else:
                in_code = False
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.18)
                p.paragraph_format.right_indent = Inches(0.18)
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.line_spacing = 1.12
                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F4EFE6"/>')
                p._p.get_or_add_pPr().append(shd)
                r = p.add_run("\n".join(code_buf))
                set_run_font(r, cn_font="微软雅黑", en_font="Consolas", size_pt=9.0, color=COLOR_INK)
            i += 1
            continue

        if in_code:
            code_buf.append(raw)
            i += 1
            continue

        # Blank line or horizontal rule
        if not stripped or re.fullmatch(r"[-*_]{3,}", stripped):
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and stripped.endswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            table_rows = []
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            table_rows.append(headers)
            i += 2
            while i < n and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                while len(cells) < len(headers):
                    cells.append("")
                table_rows.append(cells[:len(headers)])
                i += 1

            tbl = doc.add_table(rows=len(table_rows), cols=len(headers))
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_table_borders(tbl)
            for r_idx, row_vals in enumerate(table_rows):
                row_obj = tbl.rows[r_idx]
                for c_idx, val in enumerate(row_vals):
                    cell = row_obj.cells[c_idx]
                    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                    set_cell_margins(cell, top=75, bottom=75, left=100, right=100)
                    p = cell.paragraphs[0]
                    p.paragraph_format.space_before = Pt(0)
                    p.paragraph_format.space_after = Pt(0)
                    p.paragraph_format.line_spacing = 1.18
                    if r_idx == 0:
                        set_cell_shading(cell, "2B2724")
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        r = p.add_run(re.sub(r"\*\*", "", val))
                        set_run_font(r, cn_font="微软雅黑", en_font="Segoe UI", size_pt=10, bold=True, color=RGBColor(0xF8, 0xF3, 0xEA))
                    else:
                        if r_idx % 2 == 0:
                            set_cell_shading(cell, "FAF6EE")
                        add_inline_formatted(p, val, cn_font="宋体", en_font="Times New Roman", size_pt=9.5, base_color=COLOR_INK)
            sp = doc.add_paragraph()
            sp.paragraph_format.space_before = Pt(0)
            sp.paragraph_format.space_after = Pt(4)
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            htext = hm.group(2).strip()
            p = doc.add_paragraph()
            if lvl == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(12)
                r = p.add_run(re.sub(r"\*\*", "", htext))
                set_run_font(r, cn_font="微软雅黑", en_font="Segoe UI", size_pt=20, bold=True, color=COLOR_RED)
            elif lvl == 2:
                p.paragraph_format.space_before = Pt(14)
                p.paragraph_format.space_after = Pt(6)
                pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="3" w:color="B83324"/></w:pBdr>')
                p._p.get_or_add_pPr().append(pBdr)
                r = p.add_run(re.sub(r"\*\*", "", htext))
                set_run_font(r, cn_font="微软雅黑", en_font="Segoe UI", size_pt=14, bold=True, color=COLOR_INK)
            elif lvl == 3:
                p.paragraph_format.space_before = Pt(10)
                p.paragraph_format.space_after = Pt(4)
                r = p.add_run(re.sub(r"\*\*", "", htext))
                set_run_font(r, cn_font="微软雅黑", en_font="Segoe UI", size_pt=12, bold=True, color=COLOR_RED)
            else:
                p.paragraph_format.space_before = Pt(6)
                p.paragraph_format.space_after = Pt(2)
                r = p.add_run(re.sub(r"\*\*", "", htext))
                set_run_font(r, cn_font="微软雅黑", en_font="Segoe UI", size_pt=11, bold=True, color=COLOR_GOLD)
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            qtext = stripped.lstrip(">").strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.25)
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:left w:val="single" w:sz="16" w:space="8" w:color="C4933B"/></w:pBdr>')
            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="FAF5EB"/>')
            p._p.get_or_add_pPr().append(pBdr)
            p._p.get_or_add_pPr().append(shd)
            add_inline_formatted(p, qtext, cn_font="楷体", en_font="Georgia", size_pt=10.5, base_color=COLOR_MUTED)
            i += 1
            continue

        # Bullet / Checklist / Numbered list
        bm = re.match(r"^(\s*)(?:[-*+]\s+(?:\[\s*\]\s*)?|(\d+)\.\s+)(.*)$", raw)
        if bm:
            indent_spaces = len(bm.group(1))
            num = bm.group(2)
            body = bm.group(3).strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.28 + (indent_spaces // 2) * 0.2)
            p.paragraph_format.first_line_indent = Inches(-0.18)
            p.paragraph_format.space_after = Pt(3)
            prefix = f"{num}. " if num else ("☐ " if "[ ]" in raw else "• ")
            rp = p.add_run(prefix)
            set_run_font(rp, cn_font="微软雅黑", en_font="Segoe UI", size_pt=10.5, bold=True, color=COLOR_RED)
            add_inline_formatted(p, body, cn_font="宋体", en_font="Times New Roman", size_pt=10.5, base_color=COLOR_INK)
            i += 1
            continue

        # Stage cues in defense script (【操作提示】...)
        if stripped.startswith("【操作提示】"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.15)
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(4)
            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F3ECE0"/>')
            p._p.get_or_add_pPr().append(shd)
            add_inline_formatted(p, stripped, cn_font="微软雅黑", en_font="Segoe UI", size_pt=9.5, base_color=COLOR_GOLD)
            i += 1
            continue

        # Normal paragraph
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Inches(0.28)
        p.paragraph_format.space_after = Pt(5)
        add_inline_formatted(p, stripped, cn_font="宋体", en_font="Times New Roman", size_pt=11, base_color=COLOR_INK)
        i += 1

    os.makedirs(os.path.dirname(docx_path), exist_ok=True)
    doc.save(docx_path)
    print(f"DOCX_SAVED: {docx_path} ({os.path.getsize(docx_path)} bytes)")


if __name__ == "__main__":
    md_in = sys.argv[1]
    docx_out = sys.argv[2]
    subtitle = sys.argv[3] if len(sys.argv) > 3 else "《活字·印》UE 5.3.2 期末大作业"
    convert_markdown_to_docx(md_in, docx_out, subtitle)
