"""Baselined Tool: Convert Input/*.md files to print-ready .pdf files in Output/<run_id>/ with exported PNG diagrams."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import time

from common_utils import (
    discover_input_md_files,
    find_headless_browser,
    get_diagram_png_map,
    load_config,
    now_iso,
    read_text,
    render_markdown_to_html,
    resolve_output_dir,
)


def _html_to_pdf_browser(browser_exe, html_path, pdf_path):
    file_url = pathlib.Path(os.path.abspath(html_path)).as_uri()
    user_data_dir = tempfile.mkdtemp(prefix="md2pdf_browser_")
    try:
        cmd = [
            browser_exe,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            f"--user-data-dir={user_data_dir}",
            f"--print-to-pdf={os.path.abspath(pdf_path)}",
            "--no-pdf-header-footer",
            file_url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if res.returncode != 0 or not os.path.isfile(pdf_path) or os.path.getsize(pdf_path) == 0:
            # Fallback to legacy --headless flag for older Chromium builds
            cmd[1] = "--headless"
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if not os.path.isfile(pdf_path) or os.path.getsize(pdf_path) == 0:
            raise RuntimeError(f"Headless browser PDF export failed: {res.stderr or res.stdout}")
    finally:
        shutil.rmtree(user_data_dir, ignore_errors=True)


def _html_to_pdf_weasyprint(html_str, pdf_path):
    import weasyprint  # type: ignore
    weasyprint.HTML(string=html_str).write_pdf(pdf_path)


def _html_to_pdf_wkhtmltopdf(wk_exe, html_path, pdf_path):
    cmd = [wk_exe, "--quiet", "--enable-local-file-access", html_path, pdf_path]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if res.returncode != 0 or not os.path.isfile(pdf_path):
        raise RuntimeError(f"wkhtmltopdf failed: {res.stderr or res.stdout}")


def render_html_to_pdf(html_str, pdf_path, cfg):
    engine = cfg.get("conversion", {}).get("pdf", {}).get("engine", "auto").lower()

    if engine in ("auto", "browser", "chrome", "edge"):
        browser = find_headless_browser(cfg)
        if browser:
            with tempfile.NamedTemporaryFile("w", suffix=".htm", encoding="utf-8", delete=False) as tf:
                tf.write(html_str)
                tmp_html = tf.name
            try:
                _html_to_pdf_browser(browser, tmp_html, pdf_path)
                return f"headless_browser ({os.path.basename(browser)})"
            finally:
                if os.path.exists(tmp_html):
                    os.remove(tmp_html)
        elif engine != "auto":
            raise RuntimeError("No Chrome/Edge headless browser found for PDF conversion.")

    if engine in ("auto", "weasyprint"):
        try:
            _html_to_pdf_weasyprint(html_str, pdf_path)
            return "weasyprint"
        except ImportError:
            if engine == "weasyprint":
                raise RuntimeError("weasyprint is not installed. Run: python -m pip install weasyprint")

    if engine in ("auto", "wkhtmltopdf"):
        wk = shutil.which("wkhtmltopdf")
        if wk:
            with tempfile.NamedTemporaryFile("w", suffix=".htm", encoding="utf-8", delete=False) as tf:
                tf.write(html_str)
                tmp_html = tf.name
            try:
                _html_to_pdf_wkhtmltopdf(wk, tmp_html, pdf_path)
                return "wkhtmltopdf"
            finally:
                if os.path.exists(tmp_html):
                    os.remove(tmp_html)
        elif engine == "wkhtmltopdf":
            raise RuntimeError("wkhtmltopdf binary not found on PATH.")

    raise RuntimeError(
        "No PDF rendering engine available. Ensure Google Chrome or Microsoft Edge is installed, "
        "or install weasyprint / wkhtmltopdf and configure conversion.pdf.engine in Config/converter-config.json."
    )


def run_convert_to_pdf(cfg, run_id):
    t0 = time.time()
    start_ts = now_iso()
    out_dir = resolve_output_dir(cfg, run_id)
    md_files = discover_input_md_files(cfg)
    results = []

    for abs_p, rel_p, stem in md_files:
        ft0 = time.time()
        f_start = now_iso()
        md_text = read_text(abs_p)
        png_map = get_diagram_png_map(cfg, run_id, rel_p)
        html_str = render_markdown_to_html(md_text, stem, cfg, run_id, png_map, generated_ts=f_start)
        pdf_path = os.path.join(out_dir, f"{stem}.pdf")
        used_engine = render_html_to_pdf(html_str, pdf_path, cfg)
        embedded_count = sum(1 for v in png_map.values() if v.get("exported"))
        size_bytes = os.path.getsize(pdf_path)

        rec = {
            "input_md_file": rel_p,
            "output_file": f"{stem}.pdf",
            "output_abs_path": pdf_path,
            "size_bytes": size_bytes,
            "pdf_engine": used_engine,
            "embedded_diagram_images": embedded_count,
            "start_timestamp": f_start,
            "end_timestamp": now_iso(),
            "elapsed_seconds": round(time.time() - ft0, 3),
            "status": "PASSED",
        }
        results.append(rec)
        print(f"[OK] PDF ({used_engine}): {rel_p} -> {pdf_path} ({size_bytes:,} bytes, images={embedded_count})")

    manifest = {
        "agent_id": "pdf_converter_agent",
        "format": "pdf",
        "run_id": run_id,
        "start_timestamp": start_ts,
        "end_timestamp": now_iso(),
        "duration_seconds": round(time.time() - t0, 3),
        "files_converted": len(results),
        "files": results,
    }
    mpath = os.path.join(out_dir, "conversion-pdf.json")
    with open(mpath, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Convert Input/*.md files to .pdf under Output/<run_id>/.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args()
    run_convert_to_pdf(load_config(args.config), args.run_id)
