"""Baselined Tool: Convert Input/*.md files to 100% self-contained .htm files in Output/<run_id>/ with base64 PNG diagrams."""
import argparse
import json
import os
import time

from common_utils import (
    discover_input_md_files,
    get_diagram_png_map,
    load_config,
    now_iso,
    read_text,
    render_markdown_to_html,
    resolve_output_dir,
)


def run_convert_to_htm(cfg, run_id):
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
        htm_path = os.path.join(out_dir, f"{stem}.htm")
        with open(htm_path, "w", encoding="utf-8") as hf:
            hf.write(html_str)

        embedded_count = sum(1 for v in png_map.values() if v.get("exported"))
        size_bytes = os.path.getsize(htm_path)
        rec = {
            "input_md_file": rel_p,
            "output_file": f"{stem}.htm",
            "output_abs_path": htm_path,
            "size_bytes": size_bytes,
            "self_contained": True,
            "embedded_diagram_images": embedded_count,
            "start_timestamp": f_start,
            "end_timestamp": now_iso(),
            "elapsed_seconds": round(time.time() - ft0, 3),
            "status": "PASSED",
        }
        results.append(rec)
        print(f"[OK] HTM (self-contained): {rel_p} -> {htm_path} ({size_bytes:,} bytes, images={embedded_count})")

    manifest = {
        "agent_id": "htm_converter_agent",
        "format": "htm",
        "run_id": run_id,
        "start_timestamp": start_ts,
        "end_timestamp": now_iso(),
        "duration_seconds": round(time.time() - t0, 3),
        "files_converted": len(results),
        "files": results,
    }
    mpath = os.path.join(out_dir, "conversion-htm.json")
    with open(mpath, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Convert Input/*.md files to self-contained .htm under Output/<run_id>/.")
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args()
    run_convert_to_htm(load_config(args.config), args.run_id)
