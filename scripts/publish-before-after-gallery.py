#!/usr/bin/env python3
"""Publish a before/after composite to website gallery + Google Drive (social JPG).

Expects in GalleryImages/:
  {basename}.webp
  {basename}-640w.webp
  {basename}-social.jpg

Run after build-before-after-composite.py --also-jpeg.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from smm_paths import resolve_publish_smm_paths  # noqa: E402

ROOT = SCRIPT_DIR.parents[0]
GALLERY_DIR = ROOT / "GalleryImages"
SMM_ROOT: Path | None = None
DRIVE_UPLOAD: Path | None = None
BUILD_MANIFEST = ROOT / "scripts" / "build-gallery-manifest.py"
BUILD_CAROUSEL = ROOT / "scripts" / "build-homepage-job-carousel.py"
BUILD_SEO = ROOT / "scripts" / "build-seo-pages.py"
SYNC_GALLERY_HUB = ROOT / "scripts" / "sync-gallery-hub.py"
BUILD_SCHEMA = ROOT / "scripts" / "build-schema-graph.py"
BUILD_SITEMAP = ROOT / "scripts" / "build-sitemap.py"
OPTIMIZE_IMAGES = ROOT / "scripts" / "optimize-home-images.py"
KG_MEDIA_LIB: Path | None = None


def resolve_runtime_smm_paths(
    *,
    cli_root: str | None,
    need_drive: bool,
    need_media_lib: bool,
) -> tuple[Path | None, Path | None]:
    """Return (drive_upload, kg_media_lib) from CLI, overrides, env vars, or auto-detection."""
    try:
        return resolve_publish_smm_paths(
            cli_root=cli_root,
            repo_root=ROOT,
            need_drive=need_drive,
            need_media_lib=need_media_lib,
            smm_root_override=SMM_ROOT,
            drive_upload_override=DRIVE_UPLOAD,
            media_lib_override=KG_MEDIA_LIB,
        )
    except FileNotFoundError as exc:
        raise SystemExit(str(exc)) from exc


def run(cmd: list[str], *, cwd: Path | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(
        cmd,
        cwd=str(cwd or ROOT),
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def webp_basename(basename: str) -> str:
    return basename if basename.endswith(".webp") else f"{basename}.webp"


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish before/after gallery composite")
    parser.add_argument(
        "--basename",
        required=True,
        help="Base name without extension, e.g. before-after-ac-vent-filter-change",
    )
    parser.add_argument("--skip-drive", action="store_true", help="Skip Google Drive upload")
    parser.add_argument(
        "--skip-media-lib",
        action="store_true",
        help="Skip copying social JPG into Social-Media-Manager media_library/kg",
    )
    parser.add_argument(
        "--smm-root",
        default="",
        help="Path to Social-Media-Manager root (overrides KG_SMM_ROOT / SMM_ROOT / auto-detection)",
    )
    parser.add_argument("--deploy", action="store_true", help="Git commit and push to origin/main")
    parser.add_argument(
        "--commit-message",
        default="",
        help="Git commit message (default: auto from basename)",
    )
    args = parser.parse_args()

    base = re.sub(r"[^\w\-]+", "-", args.basename.strip()).strip("-").lower()
    if not base:
        raise SystemExit(f"Invalid or empty --basename: {args.basename!r}")
    webp = GALLERY_DIR / webp_basename(base)
    social = GALLERY_DIR / f"{base}-social.jpg"
    webp_640 = GALLERY_DIR / f"{base}-640w.webp"

    missing = [p for p in (webp, social) if not p.is_file()]
    if missing:
        raise SystemExit(f"Missing required files: {', '.join(str(p) for p in missing)}")

    run([sys.executable, str(BUILD_MANIFEST)])

    manifest_path = GALLERY_DIR / "gallery-manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"Missing gallery manifest: {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {manifest_path}: {exc}") from exc
    if not isinstance(manifest, dict) or not isinstance(manifest.get("groups"), list):
        raise SystemExit(f"Invalid gallery manifest shape in {manifest_path}: expected object with 'groups' list")
    groups = {g["id"]: g for g in manifest["groups"] if isinstance(g, dict) and g.get("id")}
    catalog_name = webp.name
    group_id = None
    for g in groups.values():
        for img in g.get("images", []):
            if img.get("filename") == catalog_name:
                group_id = g["id"]
                break
        if group_id:
            break
    if not group_id:
        raise SystemExit(
            f"{catalog_name} not in gallery-manifest.json — add IMAGE_CATALOG entry in "
            "build-gallery-manifest.py first, then re-run."
        )

    alt = ""
    for img in manifest.get("images", []):
        if img.get("filename") == catalog_name:
            alt = img.get("seoAlt") or img.get("title") or ""
            break

    drive_upload, media_lib = resolve_runtime_smm_paths(
        cli_root=args.smm_root or None,
        need_drive=not args.skip_drive,
        need_media_lib=not args.skip_media_lib,
    )

    if not args.skip_drive:
        if drive_upload is None or not drive_upload.is_file():
            raise SystemExit(
                f"Drive upload script missing: {drive_upload} "
                "(set KG_SMM_ROOT, pass --smm-root, or use --skip-drive)"
            )
        try:
            run(
                [
                    sys.executable,
                    str(drive_upload),
                    str(social),
                    "--brand",
                    "kg",
                    "--description",
                    alt[:500],
                ]
            )
        except subprocess.CalledProcessError:
            print(
                "WARNING: Google Drive upload failed (browser auth may be required). "
                "Re-run upload_to_gallery.py manually, or use --skip-drive.",
                file=sys.stderr,
            )

    if not args.skip_media_lib:
        assert media_lib is not None
        media_lib.mkdir(parents=True, exist_ok=True)
        dest = media_lib / social.name
        shutil.copy2(social, dest)
        print(f"Copied social JPG -> {dest}")

    if not SYNC_GALLERY_HUB.is_file():
        raise SystemExit(f"Required pipeline script missing: {SYNC_GALLERY_HUB}")

    if not webp_640.is_file():
        run([sys.executable, str(OPTIMIZE_IMAGES)])
    run([sys.executable, str(BUILD_CAROUSEL)])
    run([sys.executable, str(BUILD_SEO)])
    run([sys.executable, str(SYNC_GALLERY_HUB)])
    run([sys.executable, str(BUILD_SCHEMA)])
    run([sys.executable, str(SYNC_GALLERY_HUB), "--check"])
    run([sys.executable, str(BUILD_SITEMAP)])

    if args.deploy:
        msg = args.commit_message or f"Add gallery before/after: {group_id}"
        paths = [
            str(webp.relative_to(ROOT)),
            str(webp_640.relative_to(ROOT)) if webp_640.is_file() else "",
            str(social.relative_to(ROOT)),
            "GalleryImages/gallery-manifest.json",
            f"gallery/{group_id}.html",
            "galleries.html",
            "index.html",
            "sitemap.xml",
            "seo/page-manifest.json",
            "scripts/build-gallery-manifest.py",
            "scripts/build-homepage-job-carousel.py",
            "scripts/build-before-after-composite.py",
            "scripts/publish-before-after-gallery.py",
            "scripts/smm_paths.py",
            "scripts/gallery_detail_copy.py",
            "scripts/build-seo-pages.py",
            "scripts/serp_query_map.py",
            "scripts/optimize-home-images.py",
        ]
        paths = [p for p in paths if p]
        run(["git", "add", *paths], cwd=ROOT)
        run(["git", "status", "-sb"], cwd=ROOT)
        run(["git", "commit", "-m", msg], cwd=ROOT)
        run(["git", "push", "origin", "main"], cwd=ROOT)
        print("Deployed to origin/main")

    print(f"\nPublished {base}")
    print(f"  Gallery group: {group_id}")
    print(f"  Live URL: https://www.knightgroup.com/gallery/{group_id}")
    print(f"  Social JPG: {social}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
