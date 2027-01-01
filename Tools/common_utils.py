"""Shared utilities for the Markdown-to-Readable-DOCX-PDF-HTM Agentic Converter Framework."""
import base64
import fnmatch
import html
import json
import os
import re
import shutil
from datetime import datetime, timezone


def now_iso():
    """Return current UTC ISO-8601 timestamp."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_run_id():
    return "run-" + datetime.now().strftime("%Y%m%d-%H%M%S")


def load_config(config_path):
    with open(config_path, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    # Normalize base_dir relative to config file if configured path does not exist on this OS
    base_dir = cfg.get("framework", {}).get("base_dir", "")
    if not base_dir or not os.path.isdir(base_dir):
        cfg.setdefault("framework", {})["base_dir"] = os.path.abspath(
            os.path.join(os.path.dirname(os.path.abspath(config_path)), os.pardir)
        )
    return cfg


def resolve_input_dir(cfg):
    base = cfg["framework"]["base_dir"]
    return os.path.join(base, cfg["paths"].get("input_dir", "Input"))


def resolve_output_dir(cfg, run_id):
    base = cfg["framework"]["base_dir"]
    path = os.path.join(base, cfg["paths"].get("output_dir", "Output"), run_id)
    os.makedirs(path, exist_ok=True)
    return path


def resolve_assets_dir(cfg, run_id):
    out_dir = resolve_output_dir(cfg, run_id)
    assets_dir = os.path.join(out_dir, cfg["paths"].get("assets_subdir", "Assets"))
    os.makedirs(assets_dir, exist_ok=True)
    return assets_dir


def resolve_reports_dir(cfg, run_id):
    base = cfg["framework"]["base_dir"]
    path = os.path.join(base, cfg["paths"].get("reports_dir", "Reports"), run_id)
    os.makedirs(path, exist_ok=True)
    return path


def discover_input_md_files(cfg):
    """Return sorted list of (abs_path, rel_path, stem) for all matching .md files in Input/."""
    input_dir = resolve_input_dir(cfg)
    glob_pat = cfg.get("execution", {}).get("input_file_glob", "*.md")
    recursive = cfg.get("execution", {}).get("recursive_input_scan", False)
    if not os.path.isdir(input_dir):
        return []

    found = []
    if recursive:
        for dp, _, filenames in os.walk(input_dir):
            for fn in filenames:
                if fnmatch.fnmatch(fn.lower(), glob_pat.lower()):
                    abs_p = os.path.join(dp, fn)
                    rel_p = os.path.relpath(abs_p, input_dir).replace("\\", "/")
                    stem = os.path.splitext(rel_p)[0].replace("/", "__")
                    found.append((abs_p, rel_p, stem))
    else:
        for fn in os.listdir(input_dir):
            abs_p = os.path.join(input_dir, fn)
            if os.path.isfile(abs_p) and fnmatch.fnmatch(fn.lower(), glob_pat.lower()):
                stem = os.path.splitext(fn)[0]
                found.append((abs_p, fn, stem))
    return sorted(found, key=lambda x: x[1].lower())


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def slugify(text, max_len=48):
    s = re.sub(r"[^a-zA-Z0-9]+", "_", (text or "").strip().lower()).strip("_")
    if len(s) > max_len:
        s = s[:max_len].rstrip("_")
    return s or "diagram"


def find_drawio_cli(cfg):
    """Locate the open-source draw.io Desktop CLI binary across Windows, macOS, and Linux."""
    candidates = [
        cfg.get("diagrams", {}).get("drawio_cli_path", ""),
        shutil.which("drawio") or "",
        shutil.which("draw.io") or "",
        r"C:\Program Files\draw.io\draw.io.exe",
        r"C:\Program Files (x86)\draw.io\draw.io.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\draw.io\draw.io.exe"),
        "/Applications/draw.io.app/Contents/MacOS/draw.io",
        "/usr/bin/drawio",
        "/usr/local/bin/drawio",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def find_headless_browser(cfg):
    """Locate Google Chrome or Microsoft Edge for headless HTML-to-PDF conversion."""
    custom = cfg.get("conversion", {}).get("pdf", {}).get("chrome_or_edge_cli_path", "")
    candidates = [
        custom,
        shutil.which("chrome") or "",
        shutil.which("google-chrome") or "",
        shutil.which("msedge") or "",
        shutil.which("chromium") or "",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    return None


def load_diagrams_manifest(cfg, run_id):
    """Load Output/<run_id>/Assets/diagrams-manifest.json if it exists."""
    assets_dir = resolve_assets_dir(cfg, run_id)
    manifest_path = os.path.join(assets_dir, "diagrams-manifest.json")
    if not os.path.isfile(manifest_path):
        return None
    with open(manifest_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_diagram_png_map(cfg, run_id, input_md_rel):
    """Return dict mapping 1-based diagram_index -> {png_abs_path, tab_name, caption, exported}."""
    manifest = load_diagrams_manifest(cfg, run_id)
    assets_dir = resolve_assets_dir(cfg, run_id)
    result = {}
    if not manifest:
        return result
    norm_rel = input_md_rel.replace("\\", "/")
    for entry in manifest.get("files", []):
        if entry.get("input_md_file", "").replace("\\", "/") == norm_rel:
            for d in entry.get("diagrams", []):
                idx = d["diagram_index"]
                png_name = d.get("png_file", "")
                png_abs = os.path.join(assets_dir, png_name) if png_name else ""
                result[idx] = {
                    "png_file": png_name,
                    "png_abs_path": png_abs,
                    "tab_name": d.get("tab_name", f"Diagram {idx}"),
                    "heading_context": d.get("heading_context", ""),
                    "exported": bool(png_abs and os.path.isfile(png_abs) and os.path.getsize(png_abs) > 0),
                }
            break
    return result


# ---------------------------------------------------------------------------
# Pure-Python Markdown AST Parser
# ---------------------------------------------------------------------------

_TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE_RE = re.compile(r"^(`{3,}|~{3,})\s*([^\s`~]*)\s*$")
_UL_RE = re.compile(r"^(\s*)([-*+])\s+(.*)$")
_OL_RE = re.compile(r"^(\s*)(\d+)[.)]\s+(.*)$")
_HR_RE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")


def _split_table_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def parse_markdown_blocks(md_text):
    """Parse Markdown text into an ordered list of structured block dicts.

    Block types:
      - heading:    {type, level, text}
      - mermaid:    {type, diagram_index, code, heading_context}
      - code:       {type, lang, code}
      - table:      {type, headers, rows}
      - list:       {type, ordered, items: [{indent, text}]}
      - blockquote: {type, lines}
      - hr:         {type}
      - paragraph:  {type, text}
    """
    lines = md_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks = []
    i = 0
    n = len(lines)
    mermaid_idx = 0
    current_heading = ""

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # Fenced code block (including mermaid)
        fm = _FENCE_RE.match(stripped)
        if fm:
            fence_char = fm.group(1)[0]
            fence_len = len(fm.group(1))
            lang = fm.group(2).strip().lower()
            code_lines = []
            i += 1
            while i < n:
                if re.match(rf"^\s*{re.escape(fence_char)}{{{fence_len},}}\s*$", lines[i]):
                    i += 1
                    break
                code_lines.append(lines[i])
                i += 1
            code_str = "\n".join(code_lines)
            if lang == "mermaid":
                mermaid_idx += 1
                blocks.append({
                    "type": "mermaid",
                    "diagram_index": mermaid_idx,
                    "code": code_str,
                    "heading_context": current_heading,
                })
            else:
                blocks.append({"type": "code", "lang": lang, "code": code_str})
            continue

        # Heading
        hm = _HEADING_RE.match(line)
        if hm:
            level = len(hm.group(1))
            text = hm.group(2).strip()
            current_heading = text
            blocks.append({"type": "heading", "level": level, "text": text})
            i += 1
            continue

        # Horizontal rule
        if _HR_RE.match(line):
            blocks.append({"type": "hr"})
            i += 1
            continue

        # GFM Table
        if "|" in line and i + 1 < n and _TABLE_SEP_RE.match(lines[i + 1]):
            headers = _split_table_row(line)
            i += 2
            rows = []
            while i < n and lines[i].strip() and "|" in lines[i]:
                row = _split_table_row(lines[i])
                while len(row) < len(headers):
                    row.append("")
                rows.append(row[:len(headers)])
                i += 1
            blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append({"type": "blockquote", "lines": bq_lines})
            continue

        # Unordered or Ordered List
        ul_m = _UL_RE.match(line)
        ol_m = _OL_RE.match(line)
        if ul_m or ol_m:
            ordered = bool(ol_m)
            items = []
            while i < n:
                cur = lines[i]
                m = _OL_RE.match(cur) if ordered else _UL_RE.match(cur)
                if m:
                    indent = len(m.group(1).replace("\t", "    ")) // 2
                    items.append({"indent": indent, "text": m.group(3).strip()})
                    i += 1
                elif cur.startswith("  ") and items and cur.strip():
                    items[-1]["text"] += " " + cur.strip()
                    i += 1
                else:
                    break
            blocks.append({"type": "list", "ordered": ordered, "items": items})
            continue

        # Paragraph (collect consecutive non-special lines)
        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i]
            nxt_s = nxt.strip()
            if (
                not nxt_s
                or _HEADING_RE.match(nxt)
                or _FENCE_RE.match(nxt_s)
                or _HR_RE.match(nxt)
                or nxt_s.startswith(">")
                or _UL_RE.match(nxt)
                or _OL_RE.match(nxt)
                or ("|" in nxt and i + 1 < n and _TABLE_SEP_RE.match(lines[i + 1]))
            ):
                break
            para_lines.append(nxt_s)
            i += 1
        blocks.append({"type": "paragraph", "text": " ".join(para_lines)})

    return blocks


# ---------------------------------------------------------------------------
# Inline Markdown Helpers
# ---------------------------------------------------------------------------

_INLINE_TOKEN_RE = re.compile(
    r"(`[^`]+`)"                          # inline code
    r"|(!\[[^\]]*\]\([^)]+\))"            # image
    r"|(\[[^\]]+\]\([^)]+\))"             # link
    r"|(\*\*[^*]+\*\*|__[^_]+__)"         # bold
    r"|(\*[^*]+\*|_[^_]+_)"               # italic
    r"|(~~[^~]+~~)"                       # strikethrough
)


def parse_inline_runs(text):
    """Split inline markdown into a list of run dicts: {text, bold, italic, code, strike, href}."""
    runs = []
    pos = 0
    for m in _INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            runs.append({"text": text[pos:m.start()], "bold": False, "italic": False, "code": False, "strike": False, "href": None})
        tok = m.group(0)
        if tok.startswith("`"):
            runs.append({"text": tok[1:-1], "bold": False, "italic": False, "code": True, "strike": False, "href": None})
        elif tok.startswith("!["):
            im = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", tok)
            alt = im.group(1) if im else tok
            runs.append({"text": f"[Image: {alt}]" if alt else "[Image]", "bold": False, "italic": True, "code": False, "strike": False, "href": None})
        elif tok.startswith("["):
            lm = re.match(r"\[([^\]]+)\]\(([^)]+)\)", tok)
            if lm:
                runs.append({"text": lm.group(1), "bold": False, "italic": False, "code": False, "strike": False, "href": lm.group(2)})
        elif tok.startswith("**") or tok.startswith("__"):
            runs.append({"text": tok[2:-2], "bold": True, "italic": False, "code": False, "strike": False, "href": None})
        elif tok.startswith("~~"):
            runs.append({"text": tok[2:-2], "bold": False, "italic": False, "code": False, "strike": True, "href": None})
        elif tok.startswith("*") or tok.startswith("_"):
            runs.append({"text": tok[1:-1], "bold": False, "italic": True, "code": False, "strike": False, "href": None})
        pos = m.end()
    if pos < len(text):
        runs.append({"text": text[pos:], "bold": False, "italic": False, "code": False, "strike": False, "href": None})
    return runs


def strip_markdown_inline(text):
    """Return plain text with inline markdown syntax stripped."""
    return "".join(r["text"] for r in parse_inline_runs(text))


def render_inline_html(text):
    """Render inline markdown to safe HTML."""
    out = []
    for r in parse_inline_runs(text):
        esc = html.escape(r["text"])
        if r["code"]:
            out.append(f"<code>{esc}</code>")
        elif r["href"]:
            href = html.escape(r["href"], quote=True)
            out.append(f'<a href="{href}">{esc}</a>')
        elif r["bold"]:
            out.append(f"<strong>{esc}</strong>")
        elif r["italic"]:
            out.append(f"<em>{esc}</em>")
        elif r["strike"]:
            out.append(f"<del>{esc}</del>")
        else:
            out.append(esc)
    return "".join(out)


# ---------------------------------------------------------------------------
# Self-Contained HTML Renderer (shared by convert_to_htm.py & convert_to_pdf.py)
# ---------------------------------------------------------------------------

_DEFAULT_CSS = """
:root {
  --navy: #1B365D;
  --slate: #334E68;
  --text: #1F2937;
  --muted: #6B7280;
  --border: #D1D5DB;
  --bg-soft: #F8FAFC;
  --bg-code: #F1F5F9;
  --accent: #2563EB;
}
* { box-sizing: border-box; }
body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Calibri, Helvetica, Arial, sans-serif;
  color: var(--text);
  line-height: 1.65;
  margin: 0;
  padding: 28px 20px;
  background: #FFFFFF;
}
.doc-container {
  max-width: __MAX_WIDTH__px;
  margin: 0 auto;
}
.doc-meta-banner {
  background: var(--navy);
  color: #FFFFFF;
  padding: 18px 24px;
  border-radius: 8px;
  margin-bottom: 24px;
}
.doc-meta-banner .doc-kicker {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: #93C5FD;
  font-weight: 600;
}
.doc-meta-banner .doc-title {
  font-size: 24px;
  font-weight: 700;
  margin: 4px 0 6px 0;
}
.doc-meta-banner .doc-sub {
  font-size: 12px;
  color: #E2E8F0;
}
h1, h2, h3, h4, h5, h6 {
  color: var(--navy);
  margin-top: 1.4em;
  margin-bottom: 0.5em;
  line-height: 1.3;
  page-break-after: avoid;
}
h1 { font-size: 1.85em; border-bottom: 2px solid var(--navy); padding-bottom: 6px; }
h2 { font-size: 1.45em; border-bottom: 1px solid var(--border); padding-bottom: 4px; }
h3 { font-size: 1.2em; color: var(--slate); }
h4 { font-size: 1.05em; color: var(--slate); }
p { margin: 0.6em 0; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
code {
  font-family: Consolas, "Cascadia Code", "Courier New", monospace;
  font-size: 0.9em;
  background: var(--bg-code);
  padding: 2px 5px;
  border-radius: 4px;
  color: #0F172A;
}
pre {
  background: var(--bg-code);
  border: 1px solid var(--border);
  border-left: 4px solid var(--navy);
  border-radius: 6px;
  padding: 12px 14px;
  overflow-x: auto;
  page-break-inside: avoid;
}
pre code {
  background: transparent;
  padding: 0;
  font-size: 0.86em;
  line-height: 1.45;
}
table {
  width: 100%;
  border-collapse: collapse;
  margin: 16px 0;
  font-size: 0.92em;
  page-break-inside: auto;
}
thead { display: table-header-group; }
tr { page-break-inside: avoid; }
th, td {
  border: 1px solid var(--border);
  padding: 8px 10px;
  text-align: left;
  vertical-align: top;
}
th {
  background: var(--navy);
  color: #FFFFFF;
  font-weight: 600;
}
tbody tr:nth-child(even) { background: var(--bg-soft); }
blockquote {
  border-left: 4px solid var(--accent);
  background: #EFF6FF;
  margin: 14px 0;
  padding: 10px 16px;
  color: #1E3A8A;
  border-radius: 0 6px 6px 0;
}
ul, ol { margin: 8px 0 12px 22px; padding: 0; }
li { margin: 4px 0; }
hr { border: none; border-top: 1px solid var(--border); margin: 22px 0; }
figure.diagram-figure {
  margin: 18px 0;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: #FFFFFF;
  text-align: center;
  page-break-inside: avoid;
}
figure.diagram-figure img {
  max-width: 100%;
  height: auto;
  display: block;
  margin: 0 auto;
}
figure.diagram-figure figcaption {
  margin-top: 8px;
  font-size: 0.85em;
  color: var(--muted);
  font-style: italic;
}
.diagram-missing {
  padding: 14px;
  background: #FEF3C7;
  border: 1px dashed #B45309;
  color: #78350F;
  border-radius: 6px;
  font-size: 0.9em;
}
.doc-footer {
  margin-top: 36px;
  padding-top: 12px;
  border-top: 1px solid var(--border);
  font-size: 11px;
  color: var(--muted);
  display: flex;
  justify-content: space-between;
}
@media print {
  body { padding: 0; }
  .doc-container { max-width: 100%; }
}
"""


def _png_to_data_uri(png_path):
    with open(png_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def render_markdown_to_html(md_text, title, cfg, run_id, png_map, generated_ts=None):
    """Render Markdown text to a 100% self-contained HTML string with embedded base64 PNGs."""
    blocks = parse_markdown_blocks(md_text)
    max_w = cfg.get("conversion", {}).get("htm", {}).get("max_content_width_px", 960)
    org = cfg.get("conversion", {}).get("organization_name", "Markdown Document Converter Framework")
    css = _DEFAULT_CSS.replace("__MAX_WIDTH__", str(max_w))
    ts = generated_ts or now_iso()

    body_parts = []
    # Use first H1 as banner title if present
    doc_title = title
    for b in blocks:
        if b["type"] == "heading" and b["level"] == 1:
            doc_title = strip_markdown_inline(b["text"])
            break

    body_parts.append(
        f'<div class="doc-meta-banner">'
        f'<div class="doc-kicker">{html.escape(org)}</div>'
        f'<div class="doc-title">{html.escape(doc_title)}</div>'
        f'<div class="doc-sub">Run ID: {html.escape(run_id)} &nbsp;|&nbsp; Generated: {html.escape(ts)}</div>'
        f'</div>'
    )

    for b in blocks:
        btype = b["type"]
        if btype == "heading":
            lvl = max(1, min(6, b["level"]))
            body_parts.append(f"<h{lvl}>{render_inline_html(b['text'])}</h{lvl}>")
        elif btype == "paragraph":
            body_parts.append(f"<p>{render_inline_html(b['text'])}</p>")
        elif btype == "hr":
            body_parts.append("<hr />")
        elif btype == "blockquote":
            inner = "<br />".join(render_inline_html(l) for l in b["lines"])
            body_parts.append(f"<blockquote>{inner}</blockquote>")
        elif btype == "code":
            lang_attr = f' class="language-{html.escape(b["lang"])}"' if b["lang"] else ""
            body_parts.append(f"<pre><code{lang_attr}>{html.escape(b['code'])}</code></pre>")
        elif btype == "list":
            tag = "ol" if b["ordered"] else "ul"
            lis = []
            for item in b["items"]:
                pad = f' style="margin-left:{item["indent"] * 18}px"' if item["indent"] > 0 else ""
                lis.append(f"<li{pad}>{render_inline_html(item['text'])}</li>")
            body_parts.append(f"<{tag}>{''.join(lis)}</{tag}>")
        elif btype == "table":
            ths = "".join(f"<th>{render_inline_html(h)}</th>" for h in b["headers"])
            trs = []
            for row in b["rows"]:
                tds = "".join(f"<td>{render_inline_html(c)}</td>" for c in row)
                trs.append(f"<tr>{tds}</tr>")
            body_parts.append(f"<table><thead><tr>{ths}</tr></thead><tbody>{''.join(trs)}</tbody></table>")
        elif btype == "mermaid":
            d_idx = b["diagram_index"]
            info = png_map.get(d_idx)
            if info and info.get("exported") and os.path.isfile(info["png_abs_path"]):
                data_uri = _png_to_data_uri(info["png_abs_path"])
                cap = info.get("tab_name") or f"Diagram {d_idx}"
                body_parts.append(
                    f'<figure class="diagram-figure">'
                    f'<img src="{data_uri}" alt="{html.escape(cap)}" />'
                    f'<figcaption>Figure {d_idx}: {html.escape(cap)}</figcaption>'
                    f'</figure>'
                )
            else:
                body_parts.append(
                    f'<div class="diagram-missing">'
                    f'Diagram {d_idx} PNG image not yet exported. Run draw.io PNG export for Run ID <code>{html.escape(run_id)}</code>.'
                    f'</div>'
                )

    body_parts.append(
        f'<footer class="doc-footer">'
        f'<span>{html.escape(org)}</span>'
        f'<span>Run ID: {html.escape(run_id)} | Generated: {html.escape(ts)}</span>'
        f'</footer>'
    )

    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8" />\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0" />\n'
        f"  <title>{html.escape(doc_title)}</title>\n"
        f"  <style>{css}</style>\n"
        "</head>\n"
        "<body>\n"
        '  <div class="doc-container">\n'
        + "\n".join(body_parts)
        + "\n  </div>\n"
        "</body>\n"
        "</html>\n"
    )
