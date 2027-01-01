"""Baselined Tool: Extract Mermaid diagrams from Input/*.md and build one multi-tab .drawio file per .md file in Output/<run_id>/Assets/."""
import argparse
import json
import os
import re
import time
import xml.etree.ElementTree as ET

from common_utils import (
    discover_input_md_files,
    load_config,
    now_iso,
    parse_markdown_blocks,
    read_text,
    resolve_assets_dir,
    slugify,
)


def _box(root, cid, label, x, y, w, h, fill="#EFF6FF", stroke="#1B365D", font_color="#111827", bold=False, shape="rounded=1"):
    b = "fontStyle=1;" if bold else ""
    style = (
        f"{shape};whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
        f"fontColor={font_color};{b}fontFamily=Helvetica;fontSize=11;arcSize=12;"
    )
    cell = ET.SubElement(root, "mxCell", id=cid, value=label, style=style, vertex="1", parent="1")
    ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})
    return cell


def _diamond(root, cid, label, x, y, w, h, fill="#FEF3C7", stroke="#B45309"):
    style = (
        f"rhombus;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={stroke};"
        f"fontColor=#78350F;fontStyle=1;fontFamily=Helvetica;fontSize=11;"
    )
    cell = ET.SubElement(root, "mxCell", id=cid, value=label, style=style, vertex="1", parent="1")
    ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), **{"as": "geometry"})
    return cell


def _edge(root, cid, src, tgt, label="", dashed=False, stroke="#334E68"):
    dash = "dashed=1;" if dashed else ""
    style = (
        f"edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;html=1;"
        f"{dash}strokeColor={stroke};strokeWidth=1.5;fontFamily=Helvetica;fontSize=10;"
        f"fontColor=#334E68;endArrow=block;endFill=1;labelBackgroundColor=#FFFFFF;"
    )
    cell = ET.SubElement(root, "mxCell", id=cid, value=label, style=style, edge="1", parent="1", source=src, target=tgt)
    ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
    return cell


def _detect_mermaid_type(code):
    for line in code.splitlines():
        s = line.strip()
        if not s or s.startswith("%%"):
            continue
        low = s.lower()
        if low.startswith("flowchart") or low.startswith("graph"):
            return "flowchart"
        if low.startswith("sequencediagram"):
            return "sequenceDiagram"
        if low.startswith("statediagram"):
            return "stateDiagram"
        if low.startswith("classdiagram"):
            return "classDiagram"
        if low.startswith("erdiagram"):
            return "erDiagram"
        return s.split()[0]
    return "unknown"


# ---------------------------------------------------------------------------
# Mermaid Flowchart -> draw.io mxGraphModel
# ---------------------------------------------------------------------------

_NODE_PATTERNS = [
    (re.compile(r'^([A-Za-z0-9_\-]+)\s*\{\s*"?([^"{}]+?)"?\s*\}$'), "diamond"),
    (re.compile(r'^([A-Za-z0-9_\-]+)\s*\[\(\s*"?([^"\[\]()]+?)"?\s*\)\]$'), "cylinder"),
    (re.compile(r'^([A-Za-z0-9_\-]+)\s*\(\(\s*"?([^"()]+?)"?\s*\)\)$'), "ellipse"),
    (re.compile(r'^([A-Za-z0-9_\-]+)\s*\(\s*"?([^"()]+?)"?\s*\)$'), "rounded"),
    (re.compile(r'^([A-Za-z0-9_\-]+)\s*\[\s*"?([^"\[\]]+?)"?\s*\]$'), "rect"),
    (re.compile(r'^([A-Za-z0-9_\-]+)$'), "rect"),
]

_EDGE_RE = re.compile(
    r"^(.*?)\s*(-->|-\.->|==>|---)\s*(?:\|([^|]+)\|\s*)?(.*)$"
)
_LABELED_EDGE_RE = re.compile(
    r"^(.*?)\s*--\s+([^-]+?)\s+-->\s*(.*)$"
)


def _parse_node_token(token):
    tok = token.strip().rstrip(";")
    for pat, shape in _NODE_PATTERNS:
        m = pat.match(tok)
        if m:
            nid = m.group(1)
            lbl = m.group(2).strip() if m.lastindex and m.lastindex >= 2 else nid
            lbl = lbl.replace("<br/>", "\n").replace("<br>", "\n").replace("\\n", "\n")
            return nid, lbl, shape
    clean_id = re.sub(r"[^A-Za-z0-9_]", "_", tok)[:24] or "node"
    return clean_id, tok, "rect"


def _build_flowchart_tab(tab_id, tab_name, code):
    lines = [l.strip() for l in code.splitlines() if l.strip() and not l.strip().startswith("%%")]
    direction = "TD"
    if lines:
        parts = lines[0].split()
        if len(parts) >= 2 and parts[1].upper() in ("TD", "TB", "LR", "RL", "BT"):
            direction = parts[1].upper()

    nodes = {}   # nid -> {label, shape}
    edges = []   # (src, tgt, label, dashed)
    order = []

    def reg_node(nid, lbl, shape):
        if nid not in nodes:
            nodes[nid] = {"label": lbl, "shape": shape}
            order.append(nid)
        else:
            if nodes[nid]["label"] == nid and lbl != nid:
                nodes[nid]["label"] = lbl
            if nodes[nid]["shape"] == "rect" and shape != "rect":
                nodes[nid]["shape"] = shape

    for line in lines[1:]:
        low = line.lower()
        if low.startswith(("subgraph ", "end", "classdef ", "class ", "style ", "linkstyle ", "click ")):
            continue
        m_lab = _LABELED_EDGE_RE.match(line)
        if m_lab:
            s_id, s_lbl, s_sh = _parse_node_token(m_lab.group(1))
            t_id, t_lbl, t_sh = _parse_node_token(m_lab.group(3))
            reg_node(s_id, s_lbl, s_sh)
            reg_node(t_id, t_lbl, t_sh)
            edges.append((s_id, t_id, m_lab.group(2).strip().strip('"'), False))
            continue
        m_e = _EDGE_RE.match(line)
        if m_e:
            s_id, s_lbl, s_sh = _parse_node_token(m_e.group(1))
            arrow = m_e.group(2)
            elbl = (m_e.group(3) or "").strip().strip('"')
            t_id, t_lbl, t_sh = _parse_node_token(m_e.group(4))
            reg_node(s_id, s_lbl, s_sh)
            reg_node(t_id, t_lbl, t_sh)
            edges.append((s_id, t_id, elbl, arrow == "-.->"))
            continue
        # Standalone node declaration
        nid, lbl, sh = _parse_node_token(line)
        if nid:
            reg_node(nid, lbl, sh)

    # Compute layered topological levels for clean layout
    indeg = {nid: 0 for nid in order}
    adj = {nid: [] for nid in order}
    for s, t, _, _ in edges:
        if s in adj and t in indeg:
            adj[s].append(t)
            indeg[t] += 1

    levels = {}
    queue = [nid for nid in order if indeg[nid] == 0] or (order[:1] if order else [])
    for q in queue:
        levels[q] = 0
    idx = 0
    while idx < len(queue):
        u = queue[idx]
        idx += 1
        for v in adj.get(u, []):
            new_lvl = levels[u] + 1
            if v not in levels or (new_lvl > levels[v] and new_lvl <= len(order)):
                levels[v] = new_lvl
                queue.append(v)
    for nid in order:
        if nid not in levels:
            levels[nid] = 0

    by_level = {}
    for nid in order:
        by_level.setdefault(levels[nid], []).append(nid)

    horiz = direction in ("LR", "RL")
    node_w, node_h = 200, 62
    gap_x, gap_y = 65, 65
    max_cols = max((len(v) for v in by_level.values()), default=1)
    num_lvls = max(len(by_level), 1)
    page_w = max(1100, (num_lvls if horiz else max_cols) * (node_w + gap_x) + 140)
    page_h = max(760, (max_cols if horiz else num_lvls) * (node_h + gap_y) + 160)

    diag = ET.Element("diagram", id=tab_id, name=tab_name)
    model = ET.SubElement(
        diag, "mxGraphModel", dx=str(page_w), dy=str(page_h), grid="1", gridSize="10",
        guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1",
        pageWidth=str(page_w), pageHeight=str(page_h), background="#FFFFFF",
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    _box(root, "title_banner", tab_name, 40, 16, min(page_w - 80, 960), 36, fill="#1B365D", stroke="#1B365D", font_color="#FFFFFF", bold=True)

    id_map = {}
    for lvl_idx, lvl in enumerate(sorted(by_level.keys())):
        grp = by_level[lvl]
        for pos, nid in enumerate(grp):
            cid = f"n_{nid}"
            id_map[nid] = cid
            if horiz:
                x = 60 + lvl_idx * (node_w + gap_x)
                y = 85 + pos * (node_h + gap_y)
            else:
                row_width = len(grp) * node_w + (len(grp) - 1) * gap_x
                start_x = max(60, (page_w - row_width) // 2)
                x = start_x + pos * (node_w + gap_x)
                y = 85 + lvl_idx * (node_h + gap_y)

            info = nodes[nid]
            sh = info["shape"]
            if sh == "diamond":
                _diamond(root, cid, info["label"], x, y - 8, node_w, node_h + 16)
            elif sh == "cylinder":
                _box(root, cid, info["label"], x, y, node_w, node_h, fill="#ECFDF5", stroke="#047857", shape="shape=cylinder3;boundedLbl=1;size=12")
            elif sh == "ellipse":
                _box(root, cid, info["label"], x, y, node_w, node_h, fill="#EDE9FE", stroke="#6D28D9", shape="ellipse")
            else:
                fill = "#DBEAFE" if lvl_idx == 0 else "#EFF6FF"
                _box(root, cid, info["label"], x, y, node_w, node_h, fill=fill, stroke="#1B365D", bold=(lvl_idx == 0))

    for eidx, (s, t, lbl, dashed) in enumerate(edges, 1):
        if s in id_map and t in id_map:
            _edge(root, f"e_{eidx}", id_map[s], id_map[t], label=lbl, dashed=dashed)

    return diag


# ---------------------------------------------------------------------------
# Mermaid Sequence Diagram -> draw.io mxGraphModel
# ---------------------------------------------------------------------------

_PARTICIPANT_RE = re.compile(r"^(?:participant|actor)\s+([A-Za-z0-9_]+)(?:\s+as\s+(.+))?$", re.I)
_SEQ_MSG_RE = re.compile(r"^([A-Za-z0-9_]+)\s*(-->>|->>|-->|->|--x|-x)\s*([A-Za-z0-9_]+)\s*:\s*(.*)$")


def _build_sequence_tab(tab_id, tab_name, code):
    participants = []  # list of (pid, label)
    seen = set()
    messages = []      # (src, tgt, label, dashed)

    def ensure_p(pid, lbl=None):
        if pid not in seen:
            seen.add(pid)
            participants.append((pid, (lbl or pid).strip()))

    for raw in code.splitlines()[1:]:
        s = raw.strip()
        if not s or s.startswith("%%"):
            continue
        pm = _PARTICIPANT_RE.match(s)
        if pm:
            ensure_p(pm.group(1), pm.group(2) or pm.group(1))
            continue
        mm = _SEQ_MSG_RE.match(s)
        if mm:
            src, arrow, tgt, lbl = mm.group(1), mm.group(2), mm.group(3), mm.group(4).strip()
            ensure_p(src)
            ensure_p(tgt)
            messages.append((src, tgt, lbl, arrow.startswith("--")))

    col_w = 185
    box_w = 155
    page_w = max(1080, len(participants) * col_w + 100)
    page_h = max(620, 170 + len(messages) * 48 + 80)

    diag = ET.Element("diagram", id=tab_id, name=tab_name)
    model = ET.SubElement(
        diag, "mxGraphModel", dx=str(page_w), dy=str(page_h), grid="1", gridSize="10",
        guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1",
        pageWidth=str(page_w), pageHeight=str(page_h), background="#FFFFFF",
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    _box(root, "s_title", tab_name, 40, 16, min(page_w - 80, 960), 36, fill="#1B365D", stroke="#1B365D", font_color="#FFFFFF", bold=True)

    centers = {}
    lifeline_end = 140 + max(len(messages), 1) * 48 + 30
    for idx, (pid, lbl) in enumerate(participants):
        x = 50 + idx * col_w
        cx = x + box_w // 2
        centers[pid] = cx
        _box(root, f"p_{pid}", lbl, x, 72, box_w, 46, fill="#DBEAFE", stroke="#1D4ED8", bold=True)
        lf = ET.SubElement(root, "mxCell", id=f"lf_{pid}", value="", style="endArrow=none;dashed=1;strokeColor=#94A3B8;strokeWidth=1.5;", edge="1", parent="1")
        g = ET.SubElement(lf, "mxGeometry", relative="1", **{"as": "geometry"})
        ET.SubElement(g, "mxPoint", x=str(cx), y="118", **{"as": "sourcePoint"})
        ET.SubElement(g, "mxPoint", x=str(cx), y=str(lifeline_end), **{"as": "targetPoint"})

    for midx, (src, tgt, lbl, dashed) in enumerate(messages, 1):
        y = 152 + (midx - 1) * 46
        x1 = centers[src]
        x2 = centers[tgt]
        d = "dashed=1;" if dashed else ""
        col = "#047857" if dashed else "#1B365D"
        if x1 == x2:
            st = (
                f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;{d}strokeColor={col};strokeWidth=1.6;"
                f"fontFamily=Helvetica;fontSize=10;fontStyle=1;fontColor={col};endArrow=block;endFill=1;"
                f"align=left;labelBackgroundColor=#FFFFFF;"
            )
            cell = ET.SubElement(root, "mxCell", id=f"m_{midx}", value=f"  {midx}. {lbl}", style=st, edge="1", parent="1")
            g = ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
            ET.SubElement(g, "mxPoint", x=str(x1), y=str(y - 8), **{"as": "sourcePoint"})
            ET.SubElement(g, "mxPoint", x=str(x1), y=str(y + 18), **{"as": "targetPoint"})
            arr = ET.SubElement(g, "Array", **{"as": "points"})
            ET.SubElement(arr, "mxPoint", x=str(x1 + 58), y=str(y - 8))
            ET.SubElement(arr, "mxPoint", x=str(x1 + 58), y=str(y + 18))
        else:
            st = (
                f"html=1;{d}strokeColor={col};strokeWidth=1.6;fontFamily=Helvetica;fontSize=10;"
                f"fontStyle=1;fontColor={col};endArrow=block;endFill=1;verticalAlign=bottom;labelBackgroundColor=#FFFFFF;"
            )
            cell = ET.SubElement(root, "mxCell", id=f"m_{midx}", value=f"{midx}. {lbl}", style=st, edge="1", parent="1")
            g = ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})
            ET.SubElement(g, "mxPoint", x=str(x1), y=str(y), **{"as": "sourcePoint"})
            ET.SubElement(g, "mxPoint", x=str(x2), y=str(y), **{"as": "targetPoint"})

    return diag


# ---------------------------------------------------------------------------
# Generic Fallback (stateDiagram, classDiagram, erDiagram, etc.)
# ---------------------------------------------------------------------------

def _build_generic_tab(tab_id, tab_name, diag_type, code):
    diag = ET.Element("diagram", id=tab_id, name=tab_name)
    model = ET.SubElement(
        diag, "mxGraphModel", dx="1080", dy="720", grid="1", gridSize="10",
        guides="1", tooltips="1", connect="1", arrows="1", fold="1", page="1", pageScale="1",
        pageWidth="1080", pageHeight="720", background="#FFFFFF",
    )
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    _box(root, "g_title", f"{tab_name} ({diag_type})", 40, 20, 960, 38, fill="#1B365D", stroke="#1B365D", font_color="#FFFFFF", bold=True)
    _box(root, "g_body", code.strip(), 40, 80, 960, 560, fill="#F8FAFC", stroke="#475569")
    return diag


def build_diagram_tab(tab_id, tab_name, code):
    dtype = _detect_mermaid_type(code)
    if dtype == "flowchart":
        return dtype, _build_flowchart_tab(tab_id, tab_name, code)
    if dtype == "sequenceDiagram":
        return dtype, _build_sequence_tab(tab_id, tab_name, code)
    return dtype, _build_generic_tab(tab_id, tab_name, dtype, code)


def run_generate_drawio(cfg, run_id):
    t0 = time.time()
    start_ts = now_iso()
    assets_dir = resolve_assets_dir(cfg, run_id)
    md_files = discover_input_md_files(cfg)

    manifest_files = []
    total_diagrams = 0

    for abs_path, rel_path, stem in md_files:
        md_text = read_text(abs_path)
        blocks = parse_markdown_blocks(md_text)
        mermaid_blocks = [b for b in blocks if b["type"] == "mermaid"]
        total_diagrams += len(mermaid_blocks)

        if not mermaid_blocks:
            manifest_files.append({
                "input_md_file": rel_path,
                "stem": stem,
                "mermaid_count": 0,
                "drawio_file": None,
                "diagrams": [],
            })
            print(f"[INFO] {rel_path}: 0 Mermaid diagrams (no .drawio generated)")
            continue

        drawio_name = f"{stem}.drawio"
        drawio_path = os.path.join(assets_dir, drawio_name)
        mxfile = ET.Element(
            "mxfile",
            host="Markdown-Converter-Agentic-Framework",
            modified=start_ts,
            agent="Tools/generate_drawio_from_md.py",
            version="1.0.0",
            type="device",
        )

        diagrams_meta = []
        for b in mermaid_blocks:
            d_idx = b["diagram_index"]
            ctx = b.get("heading_context") or f"Diagram {d_idx}"
            tab_slug = slugify(ctx, max_len=36)
            tab_name = f"{d_idx:02d}_{ctx}"
            tab_id = f"tab_{stem}_{d_idx:02d}"
            png_name = f"{stem}_{d_idx:02d}_{tab_slug}.png"

            dtype, tab_el = build_diagram_tab(tab_id, tab_name, b["code"])
            mxfile.append(tab_el)
            diagrams_meta.append({
                "diagram_index": d_idx,
                "tab_id": tab_id,
                "tab_name": tab_name,
                "diagram_type": dtype,
                "heading_context": ctx,
                "png_file": png_name,
                "png_exported": False,
                "png_size_bytes": 0,
            })

        tree = ET.ElementTree(mxfile)
        ET.indent(tree, space="  ")
        tree.write(drawio_path, encoding="utf-8", xml_declaration=True)
        print(f"[OK] {rel_path}: {len(mermaid_blocks)} Mermaid diagram(s) -> {drawio_path}")

        manifest_files.append({
            "input_md_file": rel_path,
            "stem": stem,
            "mermaid_count": len(mermaid_blocks),
            "drawio_file": drawio_name,
            "diagrams": diagrams_meta,
        })

    end_ts = now_iso()
    hitl_2_status = "PENDING_MANUAL_REVIEW" if total_diagrams > 0 else "SKIPPED_NO_DIAGRAMS"
    manifest = {
        "schema_version": "1.0.0",
        "run_id": run_id,
        "start_timestamp": start_ts,
        "end_timestamp": end_ts,
        "duration_seconds": round(time.time() - t0, 3),
        "png_export_start_timestamp": None,
        "png_export_end_timestamp": None,
        "png_export_duration_seconds": None,
        "drawio_cli": None,
        "hitl_2_status": hitl_2_status,
        "files": manifest_files,
    }
    manifest_path = os.path.join(assets_dir, "diagrams-manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)
    print(f"[OK] Wrote diagrams manifest -> {manifest_path} (total_diagrams={total_diagrams}, hitl_2_status={hitl_2_status})")
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Extract Mermaid diagrams from Input/*.md into multi-tab .drawio files.")
    ap.add_argument("--config", required=True, help="Path to Config/converter-config.json")
    ap.add_argument("--run-id", required=True, help="Execution run_id")
    args = ap.parse_args()
    run_generate_drawio(load_config(args.config), args.run_id)
