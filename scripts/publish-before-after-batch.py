#!/usr/bin/env python3
"""Rebuild gallery site assets after adding IMAGE_CATALOG entries (no per-item deploy)."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from smm_paths import resolve_publish_smm_paths  # noqa: E402

ROOT = SCRIPT_DIR.parents[0]
SMM_ROOT: Path | None = None
DRIVE_UPLOAD: Path | None = None
KG_MEDIA_LIB: Path | None = None
GALLERY_DIR = ROOT / "GalleryImages"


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

SCRIPTS = [
    "build-gallery-manifest.py",
    "optimize-home-images.py",
    "build-homepage-job-carousel.py",
    "build-seo-pages.py",
    "sync-gallery-hub.py",
    "build-schema-graph.py",
    "build-sitemap.py",
]


def run(cmd: list[str]) -> None:
    print("+", " ".join(cmd))
    subprocess.run(
        cmd,
        cwd=str(ROOT),
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-drive", action="store_true")
    parser.add_argument(
        "--skip-media-lib",
        action="store_true",
        help="Skip copying social JPGs into Social-Media-Manager media_library/kg",
    )
    parser.add_argument(
        "--smm-root",
        default="",
        help="Path to Social-Media-Manager root (overrides KG_SMM_ROOT / SMM_ROOT / auto-detection)",
    )
    parser.add_argument("--deploy", action="store_true")
    parser.add_argument("--commit-message", default="Add before/after gallery batch")
    args = parser.parse_args()

    for name in SCRIPTS:
        script_path = ROOT / "scripts" / name
        if not script_path.is_file():
            raise SystemExit(f"Required pipeline script missing: {script_path}")
        run([sys.executable, str(script_path)])

    sync_hub = ROOT / "scripts" / "sync-gallery-hub.py"
    run([sys.executable, str(sync_hub), "--check"])

    social_files = sorted(GALLERY_DIR.glob("before-after-*-social.jpg"))
    drive_upload, media_lib = resolve_runtime_smm_paths(
        cli_root=args.smm_root or None,
        need_drive=not args.skip_drive,
        need_media_lib=not args.skip_media_lib,
    )

    if not args.skip_media_lib:
        assert media_lib is not None
        media_lib.mkdir(parents=True, exist_ok=True)
        for src in social_files:
            dest = media_lib / src.name
            if not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime:
                shutil.copy2(src, dest)
                print(f"Copied {src.name} -> media_library/kg/")

    if not args.skip_drive:
        if drive_upload is None or not drive_upload.is_file():
            print(
                f"WARNING: Drive upload script missing: {drive_upload}; skipping Drive upload "
                "(set KG_SMM_ROOT, pass --smm-root, or use --skip-drive).",
                file=sys.stderr,
            )
        else:
            for src in social_files:
                try:
                    run(
                        [
                            sys.executable,
                            str(drive_upload),
                            str(src),
                            "--brand",
                            "kg",
                            "--description",
                            src.stem.replace("-social", "").replace("-", " ")[:500],
                        ]
                    )
                except subprocess.CalledProcessError:
                    print(f"WARNING: Drive upload failed for {src.name}", file=sys.stderr)

    if args.deploy:
        paths = [
            "GalleryImages/gallery-manifest.json",
            "galleries.html",
            "index.html",
            "sitemap.xml",
            "seo/page-manifest.json",
            "scripts/build-gallery-manifest.py",
            "scripts/gallery_detail_copy.py",
            "scripts/build-homepage-job-carousel.py",
            "scripts/build-seo-pages.py",
            "scripts/serp_query_map.py",
            "scripts/optimize-home-images.py",
            "scripts/publish-before-after-batch.py",
            "scripts/smm_paths.py",
        ]
        for webp in sorted(GALLERY_DIR.glob("before-after-*.webp")):
            if "-640w" in webp.name or "-social" in webp.name:
                continue
            paths.append(str(webp.relative_to(ROOT)))
            w640 = GALLERY_DIR / f"{webp.stem}-640w.webp"
            if w640.is_file():
                paths.append(str(w640.relative_to(ROOT)))
        for social in social_files:
            paths.append(str(social.relative_to(ROOT)))
        for slug in sorted({p.parent.name for p in (ROOT / "gallery").glob("*")}):
            pass
        for html in sorted((ROOT / "gallery").glob("*.html")):
            if html.stem.startswith(
                (
                    "door-lock",
                    "curtain-rod",
                    "stair-tape",
                    "smoke-alarm",
                    "filter-change",
                    "carpet-removal",
                    "fire-extinguisher",
                    "blind-repair",
                    "kitchen-sink",
                    "door-wedge",
                )
            ) or html.stem.endswith("-before-after"):
                paths.append(str(html.relative_to(ROOT)))

        paths = sorted(set(paths))
        run(["git", "add", *paths])
        run(["git", "status", "-sb"])
        run(["git", "commit", "-m", args.commit_message])
        run(["git", "push", "origin", "main"])
        print("Deployed to origin/main")

    if args.skip_media_lib:
        print(
            f"\nBatch publish complete ({len(social_files)} social JPGs found; "
            "media library sync skipped)."
        )
    else:
        print(f"\nBatch publish complete ({len(social_files)} social JPGs in media library).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
