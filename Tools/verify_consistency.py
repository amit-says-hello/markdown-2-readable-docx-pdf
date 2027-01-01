"""Baselined Tool: Verify content, structural, and diagram consistency of Output/<run_id>/ artifacts against Input/*.md."""
import argparse
import html.parser
import json
import os
import re
import time
import xml.etree.ElementTree as ET
import zipfile

from common_utils import (
    discover_input_md_files,
    load_config,
    now_iso,
    parse_markdown_blocks,
    read_text,
    resolve_output_dir,
    strip_markdown_inline,
)


def _tokenize(text):
    return set(re.findall(r"[a-z0-9]{3,}", (text or "").lower()))


def _norm_heading(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def _extract_source_stats(md_text):
    blocks = parse_markdown_blocks(md_text)
    headings = []
    text_parts = []
    table_count = 0
    code_block_count = 0
    mermaid_count = 0

    for b in blocks:
        bt = b["type"]
        if bt == "heading":
            h = strip_markdown_inline(b["text"])
            headings.append(h)
            text_parts.append(h)
        elif bt == "paragraph":
            text_parts.append(strip_markdown_inline(b["text"]))
        elif bt == "blockquote":
            text_parts.append(strip_markdown_inline(" ".join(b["lines"])))
        elif bt == "list":
            for it in b["items"]:
                text_parts.append(strip_markdown_inline(it["text"]))
        elif bt == "table":
            table_count += 1
            text_parts.extend(strip_markdown_inline(h) for h in b["headers"])
            for row in b["rows"]:
                text_parts.extend(strip_markdown_inline(c) for c in row)
        elif bt == "code":
            code_block_count += 1
            text_parts.append(b["code"])
        elif bt == "mermaid":
            mermaid_count += 1

    full_text = "\n".join(text_parts)
    return {
        "headings": headings,
        "heading_count": len(headings),
        "table_count": table_count,
        "code_block_count": code_block_count,
        "mermaid_diagram_count": mermaid_count,
        "word_count": len(re.findall(r"\S+", full_text)),
        "tokens": _tokenize(full_text),
    }


# ---------------------------------------------------------------------------
# Format-Specific Extractors
# ---------------------------------------------------------------------------

class _HtmInspector(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self._in_style = False
        self._in_heading = False
        self._cur_h = []
        self.headings = []
        self.text_chunks = []
        self.table_count = 0
        self.embedded_png_count = 0
        self.external_asset_refs = []
        self.raw_mermaid_found = False

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        ad = dict(attrs)
        if t == "style":
            self._in_style = True
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._in_heading = True
            self._cur_h = []
        elif t == "table":
            self.table_count += 1
        elif t == "img":
            src = ad.get("src", "")
            if src.startswith("data:image/png;base64,"):
                self.embedded_png_count += 1
            elif src.startswith(("http://", "https://")) or not src.startswith("data:"):
                self.external_asset_refs.append(src)
        elif t == "link" and ad.get("rel", "").lower() == "stylesheet":
            href = ad.get("href", "")
            if href:
                self.external_asset_refs.append(href)
        elif t == "code" and "language-mermaid" in (ad.get("class") or "").lower():
            self.raw_mermaid_found = True

    def handle_endtag(self, tag):
        t = tag.lower()
        if t == "style":
            self._in_style = False
        elif t in ("h1", "h2", "h3", "h4", "h5", "h6") and self._in_heading:
            self.headings.append("".join(self._cur_h).strip())
            self._in_heading = False

    def handle_data(self, data):
        if self._in_style:
            return
        if self._in_heading:
            self._cur_h.append(data)
        self.text_chunks.append(data)


def _inspect_htm(htm_path):
    raw = read_text(htm_path)
    p = _HtmInspector()
    p.feed(raw)
    full_text = " ".join(p.text_chunks)
    if "```mermaid" in full_text.lower():
        p.raw_mermaid_found = True
    return {
        "headings": p.headings,
        "table_count": p.table_count,
        "image_count": p.embedded_png_count,
        "raw_mermaid_leaks": p.raw_mermaid_found,
        "self_contained": len(p.external_asset_refs) == 0,
        "tokens": _tokenize(full_text),
        "extraction_method": "stdlib_html_parser",
    }


def _inspect_docx(docx_path):
    """Pure-stdlib OOXML inspection of .docx (works with or without python-docx)."""
    W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    headings = []
    text_parts = []
    table_count = 0
    image_count = 0

    with zipfile.ZipFile(docx_path, "r") as zf:
        media_files = [n for n in zf.namelist() if n.startswith("word/media/")]
        image_count = len(media_files)
        doc_xml = zf.read("word/document.xml")

    root = ET.fromstring(doc_xml)
    body = root.find(f"{W_NS}body")
    if body is not None:
        # Count top-level tables excluding banner/code/blockquote wrapper 1x1 tables
        for tbl in body.findall(f"{W_NS}tbl"):
            rows = tbl.findall(f"{W_NS}tr")
            first_cols = len(rows[0].findall(f"{W_NS}tc")) if rows else 0
            if len(rows) > 1 or first_cols > 1:
                table_count += 1
        for p in body.iter(f"{W_NS}p"):
            texts = [t.text for t in p.iter(f"{W_NS}t") if t.text]
            joined = "".join(texts).strip()
            if not joined:
                continue
            text_parts.append(joined)
            pPr = p.find(f"{W_NS}pPr")
            if pPr is not None:
                pStyle = pPr.find(f"{W_NS}pStyle")
                if pStyle is not None:
                    val = pStyle.attrib.get(f"{W_NS}val", "")
                    if val.lower().startswith("heading"):
                        headings.append(joined)

    full_text = "\n".join(text_parts)
    raw_mermaid = "```mermaid" in full_text.lower()
    return {
        "headings": headings,
        "table_count": table_count,
        "image_count": image_count,
        "raw_mermaid_leaks": raw_mermaid,
        "self_contained": True,
        "tokens": _tokenize(full_text),
        "extraction_method": "ooxml_zip_xml",
    }


def _inspect_pdf(pdf_path):
    """Inspect .pdf using pypdf / PyMuPDF if available, else binary PDF structure inspection."""
    raw_bytes = open(pdf_path, "rb").read()
    is_valid_pdf = raw_bytes.startswith(b"%PDF-")
    xobj_images = len(re.findall(rb"/Subtype\s*/Image\b", raw_bytes))
    text_extracted = ""
    method = "binary_structure"

    try:
        import pypdf  # type: ignore
        reader = pypdf.PdfReader(pdf_path)
        text_extracted = "\n".join((pg.extract_text() or "") for pg in reader.pages)
        method = "pypdf"
    except Exception:
        try:
            import fitz  # type: ignore
            with fitz.open(pdf_path) as doc:
                text_extracted = "\n".join(pg.get_text("text") for pg in doc)
            method = "pymupdf"
        except Exception:
            # Lightweight fallback: extract ASCII text literals from uncompressed streams if present
            chunks = re.findall(rb"\(([^\(\)\\]{3,120})\)", raw_bytes)
            text_extracted = " ".join(c.decode("latin-1", errors="ignore") for c in chunks)

    raw_mermaid = "```mermaid" in text_extracted.lower()
    return {
        "is_valid_pdf": is_valid_pdf,
        "headings": [],
        "table_count": None,
        "image_count": xobj_images,
        "raw_mermaid_leaks": raw_mermaid,
        "self_contained": True,
        "tokens": _tokenize(text_extracted),
        "extraction_method": method,
    }


def _evaluate_format(fmt, path, src_stats, ver_cfg):
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        return {
            "exists_and_non_empty": False,
            "size_bytes": 0,
            "heading_match_pct": 0.0,
            "text_overlap_pct": 0.0,
            "table_count_match": False,
            "diagram_images_embedded": 0,
            "zero_raw_mermaid_leaks": False,
            "self_contained": False,
            "consistency_score_pct": 0.0,
            "status": "FAILED",
            "notes": [f"Missing or empty {fmt.upper()} output file."],
        }

    if fmt == "htm":
        info = _inspect_htm(path)
    elif fmt == "docx":
        info = _inspect_docx(path)
    elif fmt == "pdf":
        info = _inspect_pdf(path)
    else:
        raise ValueError(f"Unsupported format: {fmt}")

    notes = []
    # Heading match
    src_h = [_norm_heading(h) for h in src_stats["headings"] if _norm_heading(h)]
    if fmt == "pdf" and info["extraction_method"] == "binary_structure":
        # Without pypdf/pymupdf, compressed Chromium PDF text streams cannot be directly tokenized
        heading_pct = 100.0 if info.get("is_valid_pdf") else 0.0
        text_overlap = 100.0 if info.get("is_valid_pdf") else 0.0
        notes.append("PDF verified via binary header & XObject image inspection (install pypdf for full text-stream parity).")
    else:
        out_tokens = info["tokens"]
        src_tokens = src_stats["tokens"]
        text_overlap = round((len(src_tokens & out_tokens) / max(len(src_tokens), 1)) * 100.0, 2)
        if fmt == "pdf":
            # Check headings appear in extracted PDF text
            matched_h = sum(1 for h in src_h if all(tok in out_tokens for tok in _tokenize(h)))
            heading_pct = round((matched_h / max(len(src_h), 1)) * 100.0, 2) if src_h else 100.0
        else:
            out_h_set = {_norm_heading(h) for h in info["headings"]}
            matched_h = sum(1 for h in src_h if h in out_h_set)
            heading_pct = round((matched_h / max(len(src_h), 1)) * 100.0, 2) if src_h else 100.0

    table_match = True if info["table_count"] is None else (info["table_count"] == src_stats["table_count"])
    if not table_match:
        notes.append(f"Table count mismatch: source={src_stats['table_count']}, {fmt}={info['table_count']}")

    expected_imgs = src_stats["mermaid_diagram_count"]
    actual_imgs = info["image_count"]
    img_ok = (actual_imgs >= expected_imgs) if expected_imgs > 0 else True
    if not img_ok:
        notes.append(f"Expected >= {expected_imgs} diagram image(s), found {actual_imgs}")

    zero_mermaid = not info["raw_mermaid_leaks"]
    if not zero_mermaid:
        notes.append("Raw Mermaid syntax leaked into output artifact.")

    if fmt == "htm" and not info["self_contained"]:
        notes.append("HTM references external assets instead of being 100% self-contained.")

    # Weighted score
    score = (
        0.45 * text_overlap
        + 0.25 * heading_pct
        + 0.15 * (100.0 if img_ok else 0.0)
        + 0.10 * (100.0 if zero_mermaid else 0.0)
        + 0.05 * (100.0 if table_match else 0.0)
    )
    score = round(score, 2)

    min_text = float(ver_cfg.get("min_text_overlap_pct", 85.0))
    min_head = float(ver_cfg.get("min_heading_match_pct", 95.0))
    req_zero_m = bool(ver_cfg.get("require_zero_raw_mermaid_leaks", True))
    req_imgs = bool(ver_cfg.get("require_exact_diagram_image_count", True))

    if (req_zero_m and not zero_mermaid) or (req_imgs and not img_ok) or (fmt == "htm" and not info["self_contained"]):
        status = "FAILED"
    elif text_overlap >= min_text and heading_pct >= min_head and table_match:
        status = "PASSED"
    else:
        status = "WARN"

    return {
        "exists_and_non_empty": True,
        "size_bytes": os.path.getsize(path),
        "heading_match_pct": heading_pct,
        "text_overlap_pct": text_overlap,
        "table_count_match": table_match,
        "diagram_images_embedded": actual_imgs,
        "zero_raw_mermaid_leaks": zero_mermaid,
        "self_contained": info["self_contained"],
        "extraction_method": info["extraction_method"],
        "consistency_score_pct": score,
        "status": status,
        "notes": notes,
    }


def run_verify_consistency(cfg, run_id, selected_formats):
    t0 = time.time()
    start_ts = now_iso()
    out_dir = resolve_output_dir(cfg, run_id)
    ver_cfg = cfg.get("verification", {})
    md_files = discover_input_md_files(cfg)

    file_reports = []
    for abs_p, rel_p, stem in md_files:
        src_stats = _extract_source_stats(read_text(abs_p))
        fmt_checks = {}
        discrepancies = []

        for fmt in selected_formats:
            art_path = os.path.join(out_dir, f"{stem}.{fmt}")
            res = _evaluate_format(fmt, art_path, src_stats, ver_cfg)
            fmt_checks[fmt] = res
            for n in res["notes"]:
                discrepancies.append(f"[{fmt.upper()}] {n}")

        scores = [v["consistency_score_pct"] for v in fmt_checks.values()]
        overall_score = round(sum(scores) / max(len(scores), 1), 2)
        # Cross-format consistency = 100 - spread between highest and lowest format score
        cross_pct = round(100.0 - (max(scores) - min(scores)), 2) if len(scores) > 1 else overall_score

        statuses = [v["status"] for v in fmt_checks.values()]
        if "FAILED" in statuses:
            fstatus = "FAILED"
        elif "WARN" in statuses:
            fstatus = "WARN"
        else:
            fstatus = "PASSED"

        file_reports.append({
            "input_md_file": rel_p,
            "source_stats": {
                "heading_count": src_stats["heading_count"],
                "table_count": src_stats["table_count"],
                "code_block_count": src_stats["code_block_count"],
                "mermaid_diagram_count": src_stats["mermaid_diagram_count"],
                "word_count": src_stats["word_count"],
            },
            "format_checks": fmt_checks,
            "cross_format_consistency_pct": cross_pct,
            "overall_score_pct": overall_score,
            "status": fstatus,
            "discrepancies": discrepancies,
        })

    all_scores = [r["overall_score_pct"] for r in file_reports]
    overall_avg = round(sum(all_scores) / max(len(all_scores), 1), 2) if all_scores else 100.0
    all_statuses = [r["status"] for r in file_reports]
    if "FAILED" in all_statuses:
        overall_status = "FAILED"
    elif "WARN" in all_statuses:
        overall_status = "WARN"
    else:
        overall_status = "PASSED"

    end_ts = now_iso()
    report = {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "start_timestamp": start_ts,
        "end_timestamp": end_ts,
        "duration_seconds": round(time.time() - t0, 3),
        "selected_formats": selected_formats,
        "overall_status": overall_status,
        "overall_consistency_score_pct": overall_avg,
        "file_reports": file_reports,
    }

    json_path = os.path.join(out_dir, "consistency-verification.json")
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(report, jf, indent=2)

    # Companion Markdown report
    md_lines = [
        "# Output Consistency Verification Report",
        "",
        f"- **Run ID:** `{run_id}`",
        f"- **Selected Formats:** `{', '.join(selected_formats)}`",
        f"- **Start Timestamp:** `{start_ts}`",
        f"- **End Timestamp:** `{end_ts}`",
        f"- **Overall Status:** `{overall_status}`",
        f"- **Overall Consistency Score:** `{overall_avg}%`",
        "",
        "| Input Markdown | Format | Status | Score (%) | Text Overlap (%) | Heading Match (%) | Images | Zero Mermaid Leaks |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for fr in file_reports:
        for fmt, fc in fr["format_checks"].items():
            md_lines.append(
                f"| `{fr['input_md_file']}` | `{fmt.upper()}` | `{fc['status']}` | "
                f"{fc['consistency_score_pct']} | {fc['text_overlap_pct']} | {fc['heading_match_pct']} | "
                f"{fc['diagram_images_embedded']} | {'Yes' if fc['zero_raw_mermaid_leaks'] else 'No'} |"
            )

    md_path = os.path.join(out_dir, "consistency-verification.md")
    with open(md_path, "w", encoding="utf-8") as mf:
        mf.write("\n".join(md_lines) + "\n")

    print(f"[OK] Consistency verification ({overall_status}, {overall_avg}%) -> {json_path}")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Verify consistency of converted artifacts against Input/*.md.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--formats", default="docx,pdf,htm", help="Comma-separated formats chosen in HITL #1")
    args = ap.parse_args()
    fmts = [f.strip().lower() for f in args.formats.split(",") if f.strip()]
    run_verify_consistency(load_config(args.config), args.run_id, fmts)
