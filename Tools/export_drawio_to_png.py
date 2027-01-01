"""Baselined Tool: Export all tabs of every .drawio file in Output/<run_id>/Assets/ to PNG images via draw.io Desktop CLI."""
import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET

from common_utils import find_drawio_cli, load_config, now_iso, resolve_assets_dir, slugify


def run_export_pngs(cfg, run_id):
    t0 = time.time()
    start_ts = now_iso()
    assets_dir = resolve_assets_dir(cfg, run_id)
    manifest_path = os.path.join(assets_dir, "diagrams-manifest.json")

    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(
            f"diagrams-manifest.json not found at {manifest_path}. "
            "Run Tools/generate_drawio_from_md.py first."
        )

    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    files_with_drawio = [e for e in manifest.get("files", []) if e.get("drawio_file")]
    if not files_with_drawio:
        manifest["png_export_start_timestamp"] = start_ts
        manifest["png_export_end_timestamp"] = now_iso()
        manifest["png_export_duration_seconds"] = round(time.time() - t0, 3)
        manifest["hitl_2_status"] = "SKIPPED_NO_DIAGRAMS"
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)
        print("[INFO] No .drawio files to export for this run.")
        return manifest

    cli = find_drawio_cli(cfg)
    if not cli:
        raise RuntimeError(
            "draw.io Desktop CLI not found. Install open-source draw.io Desktop "
            "(Windows: 'winget install JGraph.Draw', macOS: 'brew install --cask drawio', "
            "or download from https://github.com/jgraph/drawio-desktop/releases) "
            "and configure diagrams.drawio_cli_path in Config/converter-config.json."
        )

    diag_cfg = cfg.get("diagrams", {})
    scale = str(diag_cfg.get("png_scale", 2))
    border = str(diag_cfg.get("png_border", 20))

    run_env = os.environ.copy()
    tmp_profile = tempfile.mkdtemp(prefix="drawio_cli_profile_")
    if os.name == "nt":
        run_env["APPDATA"] = tmp_profile
        run_env["LOCALAPPDATA"] = tmp_profile
        run_env["ELECTRON_DISABLE_SECURITY_WARNINGS"] = "1"
    else:
        run_env["HOME"] = tmp_profile

    exported_count = 0
    try:
        for entry in files_with_drawio:
            drawio_path = os.path.join(assets_dir, entry["drawio_file"])
            if not os.path.isfile(drawio_path):
                raise FileNotFoundError(f"Expected .drawio file missing: {drawio_path}")

            # Re-read actual tabs from the .drawio XML in case the user edited/renamed tabs during HITL #2
            tree = ET.parse(drawio_path)
            root = tree.getroot()
            xml_tabs = root.findall("diagram")
            stem = entry["stem"]
            diagrams_meta = entry.get("diagrams", [])

            for tab_idx, tab_el in enumerate(xml_tabs):
                tab_name = tab_el.attrib.get("name", f"Diagram {tab_idx + 1}")
                if tab_idx < len(diagrams_meta):
                    d_meta = diagrams_meta[tab_idx]
                    d_meta["tab_name"] = tab_name
                    png_name = d_meta["png_file"]
                else:
                    png_name = f"{stem}_{tab_idx + 1:02d}_{slugify(tab_name, 36)}.png"
                    d_meta = {
                        "diagram_index": tab_idx + 1,
                        "tab_id": tab_el.attrib.get("id", f"tab_{stem}_{tab_idx + 1:02d}"),
                        "tab_name": tab_name,
                        "diagram_type": "manual",
                        "heading_context": tab_name,
                        "png_file": png_name,
                        "png_exported": False,
                        "png_size_bytes": 0,
                    }
                    diagrams_meta.append(d_meta)

                png_path = os.path.join(assets_dir, png_name)
                # draw.io Desktop v27+ uses 1-based --page-index; fallback to 0-based for older builds
                electron_flags = ["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage", f"--user-data-dir={tmp_profile}"]
                cmd = [
                    cli,
                    *electron_flags,
                    "--export",
                    "--format", "png",
                    "--page-index", str(tab_idx + 1),
                    "--scale", scale,
                    "--border", border,
                    "--output", png_path,
                    drawio_path,
                ]
                res = subprocess.run(cmd, capture_output=True, text=True, env=run_env)
                if res.returncode != 0 or not os.path.isfile(png_path):
                    cmd[cmd.index("--page-index") + 1] = str(tab_idx)
                    res = subprocess.run(cmd, capture_output=True, text=True, env=run_env)
                if res.returncode != 0 or not os.path.isfile(png_path):
                    raise RuntimeError(
                        f"draw.io CLI export failed for {entry['drawio_file']} tab {tab_idx + 1} ({tab_name}): "
                        f"{res.stderr or res.stdout}"
                    )

                size_bytes = os.path.getsize(png_path)
                d_meta["png_exported"] = True
                d_meta["png_size_bytes"] = size_bytes
                exported_count += 1
                print(f"[OK] Exported {entry['drawio_file']} [Tab {tab_idx + 1}: {tab_name}] -> {png_path} ({size_bytes:,} bytes)")

            entry["diagrams"] = diagrams_meta
    finally:
        shutil.rmtree(tmp_profile, ignore_errors=True)

    end_ts = now_iso()
    manifest["png_export_start_timestamp"] = start_ts
    manifest["png_export_end_timestamp"] = end_ts
    manifest["png_export_duration_seconds"] = round(time.time() - t0, 3)
    manifest["drawio_cli"] = cli
    manifest["hitl_2_status"] = "APPROVED"

    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest, mf, indent=2)
    print(f"[OK] Updated diagrams manifest -> {manifest_path} (exported_pngs={exported_count})")
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Export .drawio tabs in Output/<run_id>/Assets/ to PNG images.")
    ap.add_argument("--config", required=True, help="Path to Config/converter-config.json")
    ap.add_argument("--run-id", required=True, help="Execution run_id")
    args = ap.parse_args()
    run_export_pngs(load_config(args.config), args.run_id)
