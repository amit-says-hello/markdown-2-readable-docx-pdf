"""Baselined Tool: Convert Input/*.md files to styled .docx files in Output/<run_id>/ with exported PNG diagrams."""
import argparse
import json
import os
import time

from common_utils import (
    discover_input_md_files,
    get_diagram_png_map,
    load_config,
    now_iso,
    parse_inline_runs,
    parse_markdown_blocks,
    read_text,
    resolve_output_dir,
    strip_markdown_inline,
)


def _import_docx():
    try:
        from docx import Document
        from docx.enum.table import WD_TABLE_ALIGNMENT
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.oxml import OxmlElement, parse_xml
        from docx.oxml.ns import nsdecls, qn
        from docx.shared import Inches, Pt, RGBColor
        return Document, WD_TABLE_ALIGNMENT, WD_ALIGN_PARAGRAPH, OxmlElement, parse_xml, nsdecls, qn, Inches, Pt, RGBColor
    except ImportError as exc:
        raise RuntimeError(
            "python-docx is required for .docx conversion. Install it with: python -m pip install python-docx"
        ) from exc


def _hex_to_rgb(RGBColor, hex_str):
    h = hex_str.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def convert_single_md_to_docx(abs_md, rel_md, stem, cfg, run_id, out_dir):
    Document, WD_TABLE_ALIGNMENT, WD_ALIGN_PARAGRAPH, OxmlElement, parse_xml, nsdecls, qn, Inches, Pt, RGBColor = _import_docx()

    t0 = time.time()
    start_ts = now_iso()
    md_text = read_text(abs_md)
    blocks = parse_markdown_blocks(md_text)
    png_map = get_diagram_png_map(cfg, run_id, rel_md)

    docx_cfg = cfg.get("conversion", {}).get("docx", {})
    font_name = docx_cfg.get("font_family", "Calibri")
    code_font = docx_cfg.get("code_font_family", "Consolas")
    margin_in = float(docx_cfg.get("page_margin_inches", 0.85))
    primary_hex = docx_cfg.get("primary_color_hex", "1B365D")
    accent_hex = docx_cfg.get("accent_color_hex", "334E68")
    max_img_w = float(docx_cfg.get("max_image_width_inches", 6.2))
    org = cfg.get("conversion", {}).get("organization_name", "Markdown Document Converter Framework")

    NAVY = _hex_to_rgb(RGBColor, primary_hex)
    SLATE = _hex_to_rgb(RGBColor, accent_hex)
    DARK = RGBColor(0x1F, 0x29, 0x37)
    MUTED = RGBColor(0x6B, 0x72, 0x80)

    def set_bg(cell, hex_color):
        cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))

    def set_margins(cell, top=70, bottom=70, left=110, right=110):
        tcMar = OxmlElement("w:tcMar")
        for k, v in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
            n = OxmlElement(f"w:{k}")
            n.set(qn("w:w"), str(v))
            n.set(qn("w:type"), "dxa")
            tcMar.append(n)
        cell._tc.get_or_add_tcPr().append(tcMar)

    def set_borders(table, color="D1D5DB", sz="4"):
        table._tbl.tblPr.append(parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideH w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'<w:insideV w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
            f'</w:tblBorders>'
        ))

    def add_inline_runs(paragraph, text, base_size=10.5, base_color=DARK):
        for rinfo in parse_inline_runs(text):
            r = paragraph.add_run(rinfo["text"])
            r.font.name = code_font if rinfo["code"] else font_name
            r.font.size = Pt(base_size - 1.0 if rinfo["code"] else base_size)
            r.font.bold = bool(rinfo["bold"])
            r.font.italic = bool(rinfo["italic"])
            r.font.strike = bool(rinfo["strike"])
            r.font.color.rgb = RGBColor(0x25, 0x63, 0xEB) if rinfo["href"] else base_color

    doc_title = stem
    for b in blocks:
        if b["type"] == "heading" and b["level"] == 1:
            doc_title = strip_markdown_inline(b["text"])
            break

    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Inches(margin_in)
        s.left_margin = s.right_margin = Inches(margin_in)
        s.different_first_page_header_footer = True
        hp = s.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hr = hp.add_run(doc_title)
        hr.font.name, hr.font.size, hr.font.color.rgb = font_name, Pt(8.5), MUTED
        fp = s.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        fr = fp.add_run(f"{org}  |  Run: {run_id}  |  Generated: {start_ts}")
        fr.font.name, fr.font.size, fr.font.color.rgb = font_name, Pt(8.5), MUTED

    # Title banner
    bt = doc.add_table(rows=1, cols=1)
    bt.alignment = WD_TABLE_ALIGNMENT.CENTER
    bc = bt.cell(0, 0)
    set_bg(bc, primary_hex)
    set_margins(bc, 200, 200, 220, 220)
    p1 = bc.paragraphs[0]
    r1 = p1.add_run(org.upper())
    r1.font.name, r1.font.size, r1.font.bold, r1.font.color.rgb = font_name, Pt(9), True, RGBColor(0x93, 0xC5, 0xFD)
    p2 = bc.add_paragraph()
    r2 = p2.add_run(doc_title)
    r2.font.name, r2.font.size, r2.font.bold, r2.font.color.rgb = font_name, Pt(18), True, RGBColor(0xFF, 0xFF, 0xFF)
    p3 = bc.add_paragraph()
    r3 = p3.add_run(f"Source: {rel_md}  |  Run ID: {run_id}  |  Generated: {start_ts}")
    r3.font.name, r3.font.size, r3.font.color.rgb = font_name, Pt(9.5), RGBColor(0xE2, 0xE8, 0xF0)
    doc.add_paragraph()

    embedded_images = 0
    heading_sizes = {1: 16, 2: 13.5, 3: 12, 4: 11, 5: 10.5, 6: 10}

    for b in blocks:
        btype = b["type"]
        if btype == "heading":
            lvl = max(1, min(6, b["level"]))
            p = doc.add_paragraph(style=f"Heading {lvl}")
            p.paragraph_format.space_before = Pt(12 if lvl <= 2 else 8)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            if lvl == 1:
                p._p.get_or_add_pPr().append(
                    parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="12" w:space="4" w:color="{primary_hex}"/></w:pBdr>')
                )
            r = p.add_run(strip_markdown_inline(b["text"]))
            r.font.name = font_name
            r.font.size = Pt(heading_sizes[lvl])
            r.font.bold = True
            r.font.color.rgb = NAVY if lvl <= 2 else SLATE

        elif btype == "paragraph":
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(5)
            add_inline_runs(p, b["text"])

        elif btype == "hr":
            p = doc.add_paragraph()
            p._p.get_or_add_pPr().append(
                parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="4" w:color="D1D5DB"/></w:pBdr>')
            )

        elif btype == "blockquote":
            t = doc.add_table(rows=1, cols=1)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            c = t.cell(0, 0)
            set_bg(c, "EFF6FF")
            set_margins(c, 90, 90, 160, 140)
            c._tc.get_or_add_tcPr().append(
                parse_xml(f'<w:tcBorders {nsdecls("w")}><w:left w:val="single" w:sz="18" w:space="0" w:color="2563EB"/></w:tcBorders>')
            )
            p = c.paragraphs[0]
            add_inline_runs(p, " ".join(b["lines"]), base_size=10, base_color=RGBColor(0x1E, 0x3A, 0x8A))
            doc.add_paragraph()

        elif btype == "code":
            t = doc.add_table(rows=1, cols=1)
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            c = t.cell(0, 0)
            set_bg(c, "F1F5F9")
            set_margins(c, 100, 100, 140, 140)
            set_borders(t, color="CBD5E1", sz="4")
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(b["code"])
            r.font.name = code_font
            r.font.size = Pt(8.5)
            r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            doc.add_paragraph()

        elif btype == "list":
            style_name = "List Number" if b["ordered"] else "List Bullet"
            for item in b["items"]:
                p = doc.add_paragraph(style=style_name)
                p.paragraph_format.space_after = Pt(2)
                if item["indent"] > 0:
                    p.paragraph_format.left_indent = Inches(0.25 * (item["indent"] + 1))
                add_inline_runs(p, item["text"])

        elif btype == "table":
            headers = b["headers"]
            rows = b["rows"]
            t = doc.add_table(rows=1 + len(rows), cols=len(headers))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            set_borders(t)
            t.rows[0]._tr.get_or_add_trPr().append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
            for ci, htext in enumerate(headers):
                c = t.rows[0].cells[ci]
                set_bg(c, primary_hex)
                set_margins(c)
                r = c.paragraphs[0].add_run(strip_markdown_inline(htext))
                r.font.name, r.font.size, r.font.bold = font_name, Pt(9.5), True
                r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            for ri, row in enumerate(rows):
                bg = "F8FAFC" if ri % 2 == 1 else "FFFFFF"
                for ci, val in enumerate(row):
                    c = t.rows[ri + 1].cells[ci]
                    set_bg(c, bg)
                    set_margins(c)
                    add_inline_runs(c.paragraphs[0], val, base_size=9.5)
            doc.add_paragraph()

        elif btype == "mermaid":
            d_idx = b["diagram_index"]
            info = png_map.get(d_idx)
            if info and info.get("exported") and os.path.isfile(info["png_abs_path"]):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(2)
                p.add_run().add_picture(info["png_abs_path"], width=Inches(max_img_w))
                cap = doc.add_paragraph()
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap.paragraph_format.space_after = Pt(10)
                rc = cap.add_run(f"Figure {d_idx}: {info.get('tab_name', f'Diagram {d_idx}')}")
                rc.font.name, rc.font.size, rc.font.italic, rc.font.color.rgb = font_name, Pt(9), True, MUTED
                embedded_images += 1
            else:
                p = doc.add_paragraph()
                r = p.add_run(f"[Diagram {d_idx} PNG not found in Output/{run_id}/Assets/]")
                r.font.name, r.font.size, r.font.italic, r.font.color.rgb = font_name, Pt(9.5), True, RGBColor(0xB4, 0x53, 0x09)

    out_path = os.path.join(out_dir, f"{stem}.docx")
    doc.save(out_path)
    end_ts = now_iso()
    return {
        "input_md_file": rel_md,
        "output_file": f"{stem}.docx",
        "output_abs_path": out_path,
        "size_bytes": os.path.getsize(out_path),
        "embedded_diagram_images": embedded_images,
        "start_timestamp": start_ts,
        "end_timestamp": end_ts,
        "elapsed_seconds": round(time.time() - t0, 3),
        "status": "PASSED",
    }


def run_convert_to_docx(cfg, run_id):
    t0 = time.time()
    start_ts = now_iso()
    out_dir = resolve_output_dir(cfg, run_id)
    md_files = discover_input_md_files(cfg)
    results = []
    for abs_p, rel_p, stem in md_files:
        rec = convert_single_md_to_docx(abs_p, rel_p, stem, cfg, run_id, out_dir)
        results.append(rec)
        print(f"[OK] DOCX: {rel_p} -> {rec['output_abs_path']} ({rec['size_bytes']:,} bytes, images={rec['embedded_diagram_images']})")

    manifest = {
        "agent_id": "docx_converter_agent",
        "format": "docx",
        "run_id": run_id,
        "start_timestamp": start_ts,
        "end_timestamp": now_iso(),
        "duration_seconds": round(time.time() - t0, 3),
        "files_converted": len(results),
        "files": results,
    }
    mpath = os.path.join(out_dir, "conversion-docx.json")
    with open(mpath, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Convert Input/*.md files to .docx under Output/<run_id>/.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args()
    run_convert_to_docx(load_config(args.config), args.run_id)
